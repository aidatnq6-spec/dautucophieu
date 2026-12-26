"""Hai câu hỏi trước khi mua, và mã đã chạm mức định giá (My Portfolio buổi 4): where the whole market stands and whether the price is under the app's own valuation, gathered
from what other pages already work out. Personal data stays here; never sent to a model."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from investment_agent.domain.dividend_deposit import dividend_row
from investment_agent.domain.market_phase import market_phase
from investment_agent.domain.market_rules import load_market_rules
from investment_agent.domain.portfolio_links import snapshot, twins_of
from investment_agent.domain.rate_cycle import US, VIETNAM, rate_cycle
from investment_agent.market.beta import BetaStore
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.index_valuation import series_key
from investment_agent.market.leading import MacroStore
from investment_agent.market.sector_closes import read_sectors
from investment_agent.market.series import SeriesStore
from investment_agent.services.holdings_view import fair_value_board
from investment_agent.services.portfolio_links import held_values, read_moves

FX, FX_SPAN = "usd_vnd_vcb", timedelta(days=92)
SHOWN = ("symbol", "price", "fair", "low", "high", "gap", "verdict", "reason", "own_history")


def _ratio(v: Decimal) -> str:
    return format(v.quantize(Decimal("0.0001"), ROUND_HALF_UP), "f")


def _multiple(data_dir: Path) -> dict | None:
    """VN-Index's P/E now, and the share of the stored sessions when it was lower."""
    points = [(t.date().isoformat(), Decimal(str(v))) for t, v in SeriesStore(data_dir / "index-valuation").read(series_key("VNINDEX", "pe"))]
    if not points:
        return None
    day, now = points[-1]
    return {"date": day, "value": format(now.quantize(Decimal("0.1"), ROUND_HALF_UP), "f"), "lower": _ratio(Decimal(sum(v < now for _, v in points)) / len(points)), "since": points[0][0]}


def _fx(macro: MacroStore, today: date) -> dict | None:
    """The dollar at Vietcombank against three months ago, or against the first day kept when that is later."""
    rows = [r for r in macro.read(FX) if r["date"] <= today.isoformat()]
    if len(rows) < 2:
        return None
    before = [r for r in rows if r["date"] <= (today - FX_SPAN).isoformat()]
    start, end = (before or rows[:1])[-1], rows[-1]
    return {"value": end["value"], "date": end["date"], "from": start["date"], "change": _ratio(Decimal(end["value"]) / Decimal(start["value"]) - 1)}


def market_view(data_dir: Path, *, today: date) -> dict:
    macro = MacroStore(data_dir)
    cycle = rate_cycle({i: [(date.fromisoformat(o["date"]), o["value"]) for o in macro.read(i)] for i in (*VIETNAM, *US)}, today=today)
    phase = market_phase(SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d"), cycle=cycle, today=today)
    return {"phase": None if phase.get("status") == "missing" else phase, "pe": _multiple(data_dir), "fx": _fx(macro, today)}


def buy_context(repo, owner, symbol: str, *, data_dir: Path, market, today: date) -> dict:
    board = fair_value_board(data_dir, market, repo, owner, held=set(), today=today)
    row = next((r for r in board["rows"] if r["symbol"] == symbol), None)
    return {"symbol": symbol, "market": market_view(Path(data_dir), today=today), "stock": {k: row.get(k) for k in SHOWN} if row else None}


def at_fair_value(repo, owner, holdings: list[dict], *, data_dir: Path, market, today: date) -> dict:
    """The holdings priced at the app's valuation or over it, each with the part it plays in the whole; judged: holdings with a valuation at all."""
    data_dir, values = Path(data_dir), {s: v for s, v in held_values(holdings).items() if v}
    if not values:
        return {"rows": [], "judged": 0, "unjudged": []}
    board = {r["symbol"]: r for r in fair_value_board(data_dir, market, repo, owner, held=set(values), today=today)["rows"]}
    judged = [s for s in values if s in board and board[s]["gap"] is not None]
    reached = [s for s in judged if Decimal(board[s]["gap"]) >= 0]
    rows = []
    if reached:
        m, store = read_moves(data_dir, values), FundamentalsStore(data_dir / "fundamentals")
        betas = {s: b["beta"] for s, b in BetaStore(data_dir).read().get("values", {}).items() if b.get("beta")}
        parts = {r["symbol"]: r for r in snapshot(values, m, sectors=read_sectors(data_dir), betas=betas)["beta"]["rows"]}
        rates, tax = MacroStore(data_dir).read("deposit_12m"), Decimal(load_market_rules().dividend_tax_rate)
        for s in sorted(reached, key=lambda s: -Decimal(board[s]["gap"])):
            paid = dividend_row(s, store.read(s) or {}, price=Decimal(board[s]["price"]), tax=tax, deposit=Decimal(rates[-1]["value"]) / 100 if rates else None, today=today, since_year=today.year)
            rows.append({**{k: board[s][k] for k in ("symbol", "price", "fair", "gap")}, "weight": parts[s]["weight"], "beta": parts[s]["beta"], "dividend": paid["net"], "over_deposit": paid["over"],
                         "twins": twins_of(s, [x for x in values if x != s], m)})
    return {"rows": rows, "judged": len(judged), "unjudged": sorted(s for s in values if s not in judged)}
