"""Local views shared by the web routes and scheduled commands: held tickers and the Định giá board.

These read personal data and stay on the owner's machine; nothing here is ever sent to a model.
"""

import pickle
from collections import OrderedDict
from datetime import date
from pathlib import Path
from threading import Lock

from investment_agent.domain.ledger import replay
from investment_agent.market.data_stamp import data_stamp
from investment_agent.market.financial_ratios import FinancialRatioStore
from investment_agent.market.index_valuation import INDICES, series_key
from investment_agent.market.sector_compare import market_peers
from investment_agent.valuation.statement_table import ev_ebitda_history
from investment_agent.market.audit_opinions import stored_audit_view
from investment_agent.market.statement_revisions import read_revisions
from investment_agent.market.company_people import PeopleStore
from investment_agent.market.esop_news import stored_esop_news
from investment_agent.market.personnel_news import stored_personnel_news
from investment_agent.market.scope_changes import stored_scope_changes
from investment_agent.market.insider_deals import InsiderStore
from investment_agent.valuation.quality import FINANCIAL
from investment_agent.market.indirect_notes import stored_legal_matters
from investment_agent.market.sectors import load_sectors
from investment_agent.market.statements import StatementStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.valuation_history import cached_history_summary
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import prefetch
from investment_agent.valuation.sources import merged_fundamentals
from investment_agent.services.records import LedgerBook, read_version, valuation_settings
from investment_agent.valuation.index_reference import value_index
from investment_agent.valuation.reference import Settings, reference_board, year_end_prices


def held_from_repo(repo, owner) -> set[str]:
    """Tickers with shares in the owner's ledger; raises RepositoryUnavailable."""
    book = LedgerBook(read_version(repo, owner, "ledger_events", "main", None))
    return {p.security_id for p in replay(list(book.effective().events)).positions if p.quantity + p.pending_quantity > 0}


def _bank_figures(repo, owner, data_dir: Path, symbols, sectors) -> dict[str, dict]:
    """Each watched bank's CASA and group-2 share by quarter for its health score: Vietcap's notes (data/bank-notes), with the
    quarters the owner entered (Số liệu ngân hàng) on top."""
    from investment_agent.market.bank_notes import BankNoteStore, bank_ratio_rows
    notes = BankNoteStore(Path(data_dir) / "bank-notes")
    out = {}
    banks = [s for s in symbols if sectors.get(s) == "Ngân hàng"]
    if repo is not None:  # one Firestore transaction each: read one after another they were more than half of the board's time
        prefetch(getattr(repo, "authoritative", repo), owner, [("settings", f"bank_figures_{s}") for s in banks])
    for s in banks:
        record = read_version(repo, owner, "settings", f"bank_figures_{s}", None) if repo is not None else None
        entered = {q: v["values"] for q, v in record.payload.get("quarters", {}).items()} if record else {}
        if rows := bank_ratio_rows(entered, (notes.read(s) or {}).get("quarters") or {}):
            out[s] = rows
    return out


def _esop_books(repo, owner, symbols) -> dict[str, list[dict]]:
    """The ESOP issues the owner entered for each watched ticker (Sổ ESOP nhập tay, 13/12/2026), for the ESOP cost sign."""
    if repo is None:
        return {}
    prefetch(getattr(repo, "authoritative", repo), owner, [("settings", f"esop_{s}") for s in symbols])
    out = {}
    for s in symbols:
        record = read_version(repo, owner, "settings", f"esop_{s}", None)
        if record and record.payload.get("entries"):
            out[s] = record.payload["entries"]
    return out


def _esop_hints(data_dir: Path, symbols, books: dict[str, list[dict]]) -> dict[str, list[dict]]:
    """Years with an ESOP result report on VNDirect (data/esop-news) but no issue in the owner's Sổ ESOP."""
    from investment_agent.market.esop_news import esop_hints, stored_esop_news
    out = {}
    for s in symbols:
        if hints := esop_hints((stored_esop_news(data_dir, s) or {}).get("tin") or [], books.get(s, [])):
            out[s] = hints
    return out


def _quarter_records(data_dir: Path, symbols, sectors: dict) -> dict:
    """Each ticker's stored VNDirect quarters: data/statements for a non-financial one (the fourth-quarter signs), data/statements-financial
    for a bank, securities firm or insurer, whose parent profit Đổi lãnh đạo reads (15/12/2026); the fourth-quarter signs leave those out."""
    general, fin = StatementStore(Path(data_dir) / "statements"), StatementStore(Path(data_dir) / "statements-financial")
    return {t: (fin if sectors.get(t) in FINANCIAL else general).read(t) for t in symbols}


def _market_peers(data_dir: Path, symbols: list[str]) -> dict:
    """Each ticker's HOSE-wide peer P/E and P/B (CGBA bài 4.1.3, owner 16/12/2026); a ticker without a group gets none."""
    out = {}
    for t in symbols:
        try:
            out[t] = market_peers(data_dir, t)
        except (OSError, ValueError):
            out[t] = None
    return out


def _ev_history(data_dir: Path, symbols: list[str]) -> dict:
    """Each ticker's own EV/EBITDA history from its quarterly statements (CGBA bài 4.1.3, owner 16/12/2026)."""
    store = StatementStore(Path(data_dir) / "statements")
    return {t: ev_ebitda_history(store.read(t)) for t in symbols}


_BOARDS: OrderedDict[tuple, bytes] = OrderedDict()  # everything the board is made from -> the board, before anyone's held tickers are marked
_BOARDS_KEPT = 2
_BOARD_LOCK = Lock()  # blocks that ask at once wait for one board instead of each working it out


def fair_value_board(data_dir: Path, market, repo, owner, *, held: set[str], today: date) -> dict:
    """Reference valuation of the watched tickers; raises RepositoryUnavailable. Luận điểm, Lượt xem hằng tháng and Định giá each ask for it, so it is
    kept in memory and worked out again once the day, a price, a setting, an entry of the owner's or any file in the data folder changes
    (owner, 02/01/2027). Each caller gets its own copy, with its own held tickers marked."""
    data_dir = Path(data_dir)
    settings, _ = valuation_settings(repo, owner)
    symbols = list(load_watchlist(data_dir).symbols)
    sectors = load_sectors(data_dir)[0]
    prices = {s: p.price for s in symbols if (p := market.price(s)) is not None}
    bank, books = _bank_figures(repo, owner, data_dir, symbols, sectors), _esop_books(repo, owner, symbols)
    entered = repr((settings, symbols, sorted(prices.items()), bank, books))
    with _BOARD_LOCK:
        key = (str(data_dir.resolve()), today, entered, data_stamp(data_dir))  # taken before the files are read: a write in between is seen next time
        kept = _BOARDS.get(key)
        if kept is None:
            kept = pickle.dumps(_work_out_board(data_dir, settings, symbols, sectors, prices, bank, books, today))
            _BOARDS[key] = kept
            while len(_BOARDS) > _BOARDS_KEPT:
                _BOARDS.popitem(last=False)
    board = pickle.loads(kept)
    for row in board["rows"]:
        row["held"] = row["symbol"] in held
    return board


def _work_out_board(data_dir: Path, settings, symbols: list[str], sectors: dict, prices: dict, bank: dict, books: dict, today: date) -> dict:
    series = SeriesStore(data_dir / "trend-sources")
    records = {s: merged_fundamentals(data_dir, s)[0] for s in symbols}  # VNDirect's parent figures when the ticker has them
    s = Settings(settings.required_return, settings.long_term_growth, settings.threshold)
    ratio_store = FinancialRatioStore(data_dir / "financial-ratios")
    fin = StatementStore(data_dir / "statements-financial")  # banks' VNDirect statements: the off-balance sign (29/11/2026)
    board = reference_board(symbols, sectors=sectors, records=records, prices=prices,
                            year_end={t: year_end_prices(series.read(f"{t}-1d"), today=today) for t in symbols}, settings=s, today=today, held=set(),
                            ratios={t: ratio_store.read(t) for t in symbols}, bank=bank,
                            statements={t: fin.read(t) for t in symbols if sectors.get(t) == "Ngân hàng"},
                            legal={t: stored_legal_matters(data_dir / "filings", t) for t in symbols},  # disputes in the notes (11/12/2026)
                            audit={t: stored_audit_view(data_dir, t) for t in symbols},  # Ý kiến kiểm toán (13/12/2026)
                            quarters=_quarter_records(data_dir, symbols, sectors),  # quý 4 (13/12/2026); đổi lãnh đạo, mọi ngành (15/12/2026)
                            esop=books,  # Sổ ESOP nhập tay (13/12/2026)
                            esop_hints=_esop_hints(data_dir, symbols, books),  # gợi ý đợt ESOP từ tin công bố (13/12/2026)
                            people={t: PeopleStore(data_dir).read(t) for t in symbols},  # cổ đông lớn đã lưu: cô đặc sở hữu (15/12/2026)
                            insider={t: InsiderStore(data_dir).filled(t) for t in symbols},  # tin giao dịch nội bộ, cả số từ văn bản HOSE: bán quanh đợt ESOP (15, 31/12/2026)
                            esop_news={t: (stored_esop_news(data_dir, t) or {}).get("tin") or [] for t in symbols},
                            leadership={t: stored_personnel_news(data_dir, t) for t in symbols},  # đổi Chủ tịch, TGĐ: báo công, tắm lớn (15/12/2026)
                            revisions={t: read_revisions(data_dir, t) for t in symbols},  # Số đã công bố bị sửa (21/12/2026)
                            scope={t: stored_scope_changes(data_dir, t) for t in symbols},  # Đổi phạm vi hợp nhất (26/12/2026)
                            market_peers=_market_peers(data_dir, symbols),  # P/E, P/B cùng ngành toàn sàn, bỏ outlier (16/12/2026)
                            ev_history=_ev_history(data_dir, symbols))  # EV/EBITDA lịch sử (16/12/2026)
    for row in board["rows"]:  # P/E, P/B against the ticker's own five years, as the indices show theirs (owner, 11/12/2026)
        row["own_history"] = cached_history_summary(data_dir, row["symbol"])
    multiples = SeriesStore(data_dir / "index-valuation")
    board["indices"] = [value_index(i, pe=multiples.read(series_key(i, "pe")), pb=multiples.read(series_key(i, "pb")),
                                    closes=series.read(f"{i}-1d"), settings=s, today=today) for i in INDICES]
    return board
