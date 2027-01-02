"""MCP dữ liệu công khai: read-only views of the public market files under data/, for Claude.

Nothing here touches Firestore or any personal record (ledger, holdings, cost, watchlist, theses, the owner's valuations): only
market files fetched from public sources. Figures are returned as stored, with their source and time; a missing file or a bad
argument comes back as {"thieu": true, "ly_do": ...}, never as a guess. There is deliberately no listing of the tickers that have
company or event files, since that list follows what the app tracks.
"""

import json
import os
import re
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as _Decimal
from pathlib import Path

from investment_agent.market.filings import FilingStore, reading, snippets
from investment_agent.market.indirect_notes import DOCUMENTS, indirect_view, legal_matters
from investment_agent.market.balance_sheet import balance_summary, sources_uses, uses_note
from investment_agent.market.gold_price import gold_prices, shop_of
from investment_agent.market.goodwill_notes import with_goodwill
from investment_agent.market.loan_notes import told_loans
from investment_agent.market.segments import segment_view
from investment_agent.market.statements import UNSPLIT, UNSPLIT_SINCE, as_read
from investment_agent.market.price_history import read_index_sessions
from investment_agent.market.company_notes import NOTE_GROUPS, NOTE_LABELS
from investment_agent.market.insider_deals import InsiderStore
from investment_agent.market.insider_docs import DocStore, fill_from_docs, own_kind
from investment_agent.market.prices import PriceStore
from investment_agent.market.valuation_history import own_history
from investment_agent.market.sector_compare import bcg_cash, compare_sector, sector_trend
from investment_agent.market.audit_opinions import eps_same_basis
from investment_agent.valuation.statement_table import activity_by_year, capital_by_year, cash_pattern, dividends_by_year, ebit_split_by_year, net_debt_by_year, liquidity_by_year, dupont_by_year, growth_chain, profitability_by_year
from investment_agent.market.general_ratios import RATIO_GROUPS, group_of
from investment_agent.market.ratio_benchmarks import BENCHMARKS, CASH, IMMEDIATE, NOTE as BENCHMARK_NOTE, QUICK, QUICK_LABEL, app_ratios, mark, quick_ratios
from investment_agent.market.report_flags import EPS_JUMP, eps_jumps, outside_sales_flag

REPO_ROOT = Path(__file__).resolve().parents[3]
_SYMBOL = re.compile(r"^[A-Z0-9]{3,10}$")
_SERIES = re.compile(r"^[a-z][a-z0-9_]{0,63}$")  # _status, _gaps… are run bookkeeping, not series
INDEXES = ("VNINDEX", "VN30")
MAX_DAILY = 800  # daily adjusted closes per answer
GENERAL_RATIO_NOTE = ("Số do VNDirect tự tính, giữ nguyên. Tỷ lệ, biên và tăng trưởng ở dạng thập phân (0,08 là 8%); DSO, DIO, DPO và chu kỳ "
                      "vận động vốn là số ngày; EPS_TR, BVPS_AQ là đồng; các hệ số thanh toán và DEBT_EBITDA là số lần. Quý có doanh thu rất "
                      "nhỏ làm số ngày và biên lệch rất xa: nói rõ khi gặp, không bỏ đi. EPS_TR, BVPS_AQ và các chỉ số trên mỗi cổ phiếu dùng số cổ phiếu cuối quý "
                      "của VNDirect: có đợt thưởng hay phát hành sau quý đó thì không so trực tiếp với giá hiện tại mà nói rõ hai số cổ phiếu.")

# Khối ngoại xả tập trung (owner, 15/12/2026): the same 10% as the Dòng tiền board (domain/flow_board.FOCUS); this server never
# imports domain code, a test keeps the two equal
FOREIGN_FOCUS = _Decimal("0.10")

def _sessions(start: date, end: date, data_dir: Path) -> tuple[set[date], str | None]:
    """HOSE sessions between start and end from the official calendar files in config/ (the years that exist); before the first of them,
    the days VN-Index traded at VNDirect (owner, 26/11/2026), said to be no official calendar. What was read, named."""
    from investment_agent.market.calendar import TradingCalendar
    found, named = set(), []
    for path in sorted((REPO_ROOT / "config").glob("trading-calendar-hose-*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        first, last = date.fromisoformat(data["first"]), date.fromisoformat(data["last"])
        lo, hi = max(start, first), min(end, last)
        if lo > hi:
            continue
        cal = TradingCalendar(version=data["version"], source=data["source"], first=first, last=last,
                              holidays=frozenset(date.fromisoformat(d) for d in data["holidays"]))
        found |= set(cal.sessions(lo, hi))
        named.append(f"config/{path.name} ({data['first']}–{data['last']})")
    official_from = min((date.fromisoformat(json.loads(p.read_text(encoding="utf-8"))["first"])
                         for p in (REPO_ROOT / "config").glob("trading-calendar-hose-*.json")), default=None)
    before = end if official_from is None else min(end, official_from - timedelta(days=1))
    if start <= before:
        index = read_index_sessions(data_dir)
        if index and index.get("dates"):
            days = {date.fromisoformat(d) for d in index["dates"] if start.isoformat() <= d <= before.isoformat()}
            found |= days
            named.append(f"phiên VN-Index của VNDirect đến {before.isoformat()} (không phải lịch chính thức; ngày cả nguồn thiếu không bắt được)")
    return found, "; ".join(named) or None


UNSPLIT_NOTE = ("Từ 2026 (Thông tư 99) VNDirect không tách riêng lợi thế thương mại (goodwill, nằm trong tài sản dài hạn khác) và phải thu về cho vay "
                "(st_loans_receivable, lt_loans_receivable, nằm trong đầu tư nắm giữ đến ngày đáo hạn): kỳ không có các dòng này là thiếu số, không phải "
                "bằng 0; phải thu giảm so với 2025 có thể chỉ do chuyển dòng, và đầu tư ngắn hạn có thể gồm cả khoản cho vay.")
LINE_NAMES = REPO_ROOT / "config" / "statement-line-names.json"  # each stored line's own name in VNDirect's financial_models
# What the stored lines cover (statements.py: equity includes non-controlling interests in every layout)
SCOPE = {"npat": "LNST của cả doanh nghiệp, gồm phần của cổ đông không kiểm soát",
         "npat_parent": "LNST thuộc cổ đông công ty mẹ; dùng dòng này cho EPS và P/E",
         "equity": "Vốn chủ sở hữu GỒM lợi ích cổ đông không kiểm soát (minority_equity); vốn chủ của công ty mẹ = equity − minority_equity",
         "minority_equity": "Lợi ích cổ đông không kiểm soát, một phần của equity",
         "dividends_paid": "Tiền cổ tức, lợi nhuận đã trả cho chủ sở hữu trong kỳ trên báo cáo lưu chuyển tiền tệ hợp nhất (số âm); có thể gồm "
                           "phần công ty con trả cho cổ đông không kiểm soát, nên không phải cổ tức cổ đông công ty nhận. Cổ tức theo từng đợt "
                           "cho cổ đông công ty: eps_co_tuc (dividends)",
         "don_vi": "đồng; eps là đồng/cổ phiếu; chi phí, dòng tiền chi ra và dự phòng giữ dấu như VNDirect"}
FUNDAMENTAL_NOTES = {"npat": "LNST thuộc cổ đông công ty mẹ (dòng npat_parent của BCTC)",
                     "eps": "Lãi cơ bản trên cổ phiếu do VNDirect công bố, đồng/cổ phiếu",
                     "equity": "Vốn chủ sở hữu GỒM lợi ích cổ đông không kiểm soát; trừ loi_ich_thieu_so cùng kỳ để ra vốn chủ của công ty mẹ",
                     "annual": "Các dòng năm của BCTC, đồng; selling và admin mang dấu âm"}
VALUATION_FIELDS = (("ngay", "date"), ("lay_luc", "fetched_at"), ("von_hoa", "market_cap"), ("pe", "pe"), ("pb", "pb"),
                    ("so_co_phieu", "shares"), ("quy_loi_nhuan", "profit_quarter"))
RATIOS = ("pe", "pb")


def default_data_dir() -> Path:
    return Path(os.environ.get("INVESTMENT_DATA_DIR") or REPO_ROOT / "data").resolve()


TIME_KEYS = frozenset({"lay_luc", "fetched_at", "tep_cap_nhat_luc", "danh_muc_lay_luc", "recorded_at", "read_at", "as_of", "at", "first_seen"})
VN_TZ = timezone(timedelta(hours=7))


def vn_times(value):
    """Every time a tool gives, in Vietnam time (owner, 26/11/2026): the stores keep UTC or +07:00 as each source wrote them."""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            if k in TIME_KEYS and isinstance(v, str) and "T" in v:
                try:
                    when = datetime.fromisoformat(v)
                except ValueError:
                    when = None
                out[k] = when.astimezone(VN_TZ).isoformat(timespec="seconds") if when and when.tzinfo else v
            else:
                out[k] = vn_times(v)
        return out
    if isinstance(value, list):
        return [vn_times(v) for v in value]
    return value


def _missing(reason: str) -> dict:
    return {"thieu": True, "ly_do": reason}


def _count(value, default: int, cap: int) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return max(1, min(n, cap))


def _newest(periods: dict | None, n: int) -> dict:
    return {k: (periods or {})[k] for k in sorted(periods or {})[-n:]}


def _interest_stress(quarters: dict) -> dict:
    """Sức chịu đựng trả lãi of the ticker's page (domain/balance_watch.interest_stress) under Vietnamese names, with why it is missing."""
    from investment_agent.domain.balance_watch import interest_stress
    s = interest_stress(quarters)
    why = ("Chưa có báo cáo quý." if s["quarter"] is None else f"Thiếu LNTT, lãi vay hoặc nợ vay của {', '.join(s['missing'])}." if s["missing"] else
           {"no_debt": "Không có nợ vay và lãi vay.", "no_interest": "Có nợ vay nhưng bốn quý không ghi chi phí lãi vay (có thể đã vốn hóa).",
            "loss": "EBIT bốn quý không dương: không có lợi nhuận để trả lãi vay."}.get(s["kind"]))
    return {"quy": s["quarter"], "ebit_4_quy": s["ebit"], "lai_vay_4_quy": s["interest"], "no_vay": s["debt"], "lai_vay_tren_no": s["cost"],
            "so_lan": s["cover"], "ebit_giam_con_4_lan": s["fall_to_4"], "ebit_giam_vua_du_tra_lai": s["fall_to_1"],
            "bang": [{"ebit_giam": f"{g['fall']}%", **{f"lai_suat_tang_{r}": c for r, c in zip(s["rates"], g["cover"])}} for g in s["grid"]],
            "ly_do": why, "cach_tinh": "Số lần EBIT (LNTT + lãi vay, 4 quý) trả được lãi vay khi EBIT giảm và lãi suất tăng 0–3 điểm % cả năm trên toàn bộ nợ "
                                       "vay cuối quý; phép thử giả định, không phải dự báo. ebit_giam_con_4_lan trống khi đã không quá 4 lần."}


class PublicData:
    def __init__(self, data_dir: Path | str, config_dir: Path | str | None = None):
        self.root = Path(data_dir)
        self.config = Path(config_dir) if config_dir is not None else None  # None: the repository's config/ (calendar_dir)

    def _json(self, *parts: str):
        path = self.root.joinpath(*parts)
        record = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
        if parts[0] == "insider" and record:  # as InsiderStore.read: rights sold are not shares sold (31/12/2026)
            return {**record, "deals": [own_kind(d) for d in record.get("deals") or []]}
        if parts[0] == "statements":  # Thông tư 99 (29/12/2026): as StatementStore.read and FundamentalsStore.read
            return as_read(record, self.root, parts[-1].removesuffix(".json"))
        return with_goodwill(record, self.root, parts[-1].removesuffix(".json"), {"annual": "years"}) if parts[0] == "fundamentals" else record

    def _written_at(self, *parts: str) -> str | None:
        """When the file was last written, for files that keep no fetch time of their own; a write time, not a source's publish time."""
        path = self.root.joinpath(*parts)
        return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat() if path.is_file() else None

    @staticmethod
    def _symbol(value) -> str | None:
        s = str(value or "").strip().upper()
        return s if _SYMBOL.fullmatch(s) else None

    def _per_symbol(self, folder: str, value, what: str):
        symbol = self._symbol(value)
        if symbol is None:
            return None, _missing("Mã không hợp lệ.")
        record = self._json(folder, f"{symbol}.json")
        if record is None:
            return None, _missing(f"Chưa có {what} của {symbol} trong kho.")
        return record, None

    # Giá và chỉ số
    def thong_tin_ma(self, ma) -> dict:
        symbol = self._symbol(ma)
        if symbol is None:
            return _missing("Mã không hợp lệ.")
        listing = self._json("hose-listing.json") or {}
        industries = self._json("industries.json") or {}
        groups = self._json("index-groups.json") or {}
        return {"ma": symbol, "niem_yet_hose": symbol in (listing.get("listing") or {}).get("symbols", []),
                "nganh_icb": (industries.get("sectors") or {}).get(symbol),
                "nhom_chi_so": [g for g, members in (groups.get("groups") or {}).items() if symbol in members],
                "nguon": {"niem_yet": listing.get("at"), "nganh": industries.get("as_of"), "nhom": groups.get("as_of")}}

    def gia_ngay(self, ma, tu_ngay=None, den_ngay=None, so_phien=60) -> dict:
        symbol = self._symbol(ma)
        if symbol is None:
            return _missing("Mã không hợp lệ.")
        try:
            start = date.fromisoformat(tu_ngay) if tu_ngay else None
            end = date.fromisoformat(den_ngay) if den_ngay else None
        except (TypeError, ValueError):
            return _missing("Ngày phải theo dạng YYYY-MM-DD.")
        view = PriceStore(self.root).latest(symbol)
        if not view:
            return _missing(f"Chưa có giá ngày của {symbol} trong kho.")
        days = [d for d in sorted(view) if (start is None or d >= start) and (end is None or d <= end)][-_count(so_phien, 60, 500):]
        if not days:
            return _missing(f"Không có phiên nào của {symbol} trong khoảng ngày này.")
        last = view[days[-1]][0]
        window_start, window_end = start or days[0], end or days[-1]
        sessions, calendars = _sessions(window_start, window_end, self.root)
        absent = sorted(d.isoformat() for d in sessions if d not in view)
        rows = [{"ngay": d.isoformat(), "mo": str(b.open), "cao": str(b.high), "thap": str(b.low), "dong": str(b.close), "khoi_luong": b.volume}
                for d, b in ((d, view[d][0]) for d in days)]
        return {"ma": symbol, "don_vi": last.currency, "co_so_gia": last.price_basis, "nguon": last.source_id,
                "lay_luc": last.observed_at.isoformat(), "phien_moi_nhat_trong_kho": max(view).isoformat(), "phien": rows,
                "phien_thieu": absent, "lich_kiem": calendars or "Chưa có lịch HOSE trong config cho khoảng này; không kiểm phiên thiếu.",
                **({"luu_y": f"Kho giá ngày chỉ có từ {min(view).isoformat()}, nên trả {len(rows)} phiên thay vì {_count(so_phien, 60, 500)}. "
                             "Phiên xa hơn: lich_su_gia với mat_do \"ngay\" (giá đóng cửa đã điều chỉnh từ 2013)."}
                   if start is None and len(rows) < _count(so_phien, 60, 500) else {})}

    def lich_su_gia(self, ma, tu_ngay=None, den_ngay=None, mat_do="thang") -> dict:
        """VNDirect's adjusted daily closes since 2013 (price_history.py) when stored, each month's last close by default; otherwise the
        long closes kept for VN-Index P/E before 2018 (index_history.py): unadjusted, daily 2013–2017 and the month's last close from 2018.
        The ticker's share events in the range come along either way."""
        if mat_do not in ("thang", "ngay"):
            return _missing("mat_do phải là thang hoặc ngay.")
        symbol = self._symbol(ma)
        if symbol is None:
            return _missing("Mã không hợp lệ.")
        try:
            start = (date.fromisoformat(tu_ngay) if tu_ngay else date.min).isoformat()
            end = (date.fromisoformat(den_ngay) if den_ngay else date.max).isoformat()
        except (TypeError, ValueError):
            return _missing("Ngày phải theo dạng YYYY-MM-DD.")
        issues = [i for i in ((self._json("fundamentals", f"{symbol}.json") or {}).get("share_issues") or []) if start <= str(i.get("date")) <= end]
        adjusted = self._json("price-history", f"{symbol}.json")
        if adjusted and adjusted.get("closes"):
            rows = [list(c) for c in adjusted["closes"] if start <= str(c[0]) <= end]
            if mat_do == "thang":
                last = {}
                for c in rows:
                    last[c[0][:7]] = c
                rows = [last[m] for m in sorted(last)]
            else:
                rows = rows[-MAX_DAILY:]
            out = {"ma": symbol, "nguon": adjusted.get("source"), "lay_luc": adjusted.get("topped_at") or adjusted.get("fetched_at"), "don_vi": "nghìn đồng",
                    "dieu_chinh": True,
                    "mat_do": "Cuối tháng: phiên cuối của mỗi tháng trong khoảng" if mat_do == "thang"
                    else f"Từng phiên, tối đa {MAX_DAILY} phiên gần nhất trong khoảng",
                    "luu_y": "Giá đã điều chỉnh của VNDirect (adClose): VNDirect tính lại cả chuỗi sau mỗi đợt thưởng hay cổ tức cổ phiếu, "
                             "nên so được giá qua các năm; số có thể khác giá khớp lệnh thực tế ngày đó.",
                    "ngay_cuoi": adjusted["closes"][-1][0], "diem": rows, "su_kien_co_phieu": issues}
            if mat_do == "ngay" and rows:
                have = {r[0] for r in rows}
                sessions, calendars = _sessions(date.fromisoformat(rows[0][0]), date.fromisoformat(rows[-1][0]), self.root)
                out["phien_thieu"] = sorted(d.isoformat() for d in sessions if d.isoformat() not in have)
                out["lich_kiem"] = calendars or "Chưa có lịch hay phiên VN-Index cho khoảng này; không kiểm phiên thiếu."
            return out
        record, missing = self._per_symbol("index-history", ma, "lịch sử giá dài hạn")
        if missing:
            return missing
        closes = [list(c) for c in record.get("closes") or [] if start <= str(c[0]) <= end]
        return {"ma": self._symbol(ma), "nguon": record.get("source"), "lay_luc": record.get("fetched_at"), "don_vi": "nghìn đồng",
                "dieu_chinh": False, "mat_do": "Từng phiên 2013–2017; từ 2018 chỉ giá đóng cửa cuối tháng (phiên cuối của tháng, và phiên mới nhất khi lấy)",
                "luu_y": "Giá chưa điều chỉnh: mỗi đợt thưởng, cổ tức bằng cổ phiếu, phát hành thêm làm giá gãy xuống; không tính lợi nhuận qua "
                         "các mốc trong su_kien_co_phieu như thể giá liền mạch. Giá ngày đã điều chỉnh gần đây: gia_ngay.",
                "ngay_cuoi": (record.get("closes") or [[None]])[-1][0], "diem": closes,
                "su_kien_co_phieu": issues}

    def lich_giao_dich(self, ngay=None, den_ngay=None) -> dict:
        """Lịch giao dịch HOSE cho Claude (owner, 28/11/2026)."""
        from investment_agent.market.calendar import calendar_dir, calendar_view
        try:
            day = date.fromisoformat(str(ngay).strip()) if ngay else datetime.now(VN_TZ).date()
            until = date.fromisoformat(str(den_ngay).strip()) if den_ngay else None
        except ValueError:
            return _missing("Ngày không hợp lệ (cần YYYY-MM-DD).")
        return calendar_view(self.config or calendar_dir(), day, until)

    def chuoi_gia_tri(self, ma, *, today: date | None = None, config_path: Path | None = None) -> dict:
        """Chuỗi giá trị cho Claude (owner, 28/11/2026): every chain of the ticker's ICB sector, no member named."""
        from investment_agent.market.value_chains import VALUE_CHAINS_PATH
        from investment_agent.market.value_chain_public import chains_for_sector
        symbol = self._symbol(ma)
        if not symbol:
            return _missing("Mã không hợp lệ.")
        today = today or datetime.now(VN_TZ).date()
        return chains_for_sector(self.root, symbol, today=today, config_path=config_path or VALUE_CHAINS_PATH)

    def su_kien_vi_mo(self, nhom=None, *, today: date | None = None, config_path: Path | None = None) -> dict:
        """Sự kiện vĩ mô → ngành (MAI buổi 5 mục 8, owner 21/12/2026): one group of macro variables or all, every value chain it
        reaches, as Chuỗi giá trị scores it; chain and factor text with tickers and listed companies hidden."""
        from investment_agent.market.macro_impact import GROUPS, OTHER, macro_impact
        from investment_agent.market.value_chain_public import name_hider, read_listing
        from investment_agent.market.value_chain_scores import scored_chains
        from investment_agent.market.value_chains import VALUE_CHAINS_PATH, load_value_chains
        ids = [g[0] for g in GROUPS] + [OTHER[0]]
        wanted = str(nhom).strip() if nhom not in (None, "") else None
        if wanted is not None and wanted not in ids:
            return _missing(f"nhom cần là một trong: {', '.join(ids)}.")
        today = today or datetime.now(VN_TZ).date()
        chains = scored_chains(self.root, load_value_chains(config_path or VALUE_CHAINS_PATH), today=today, held=set())
        out = macro_impact(chains)
        text = name_hider(read_listing(self.root))
        groups = [g for g in out["nhom"] if wanted is None or g["id"] == wanted]
        for g in groups:
            for row in g["dong"]:
                for k in ("chuoi", "yeu_to", "chi_bao"):
                    row[k] = text(row[k])
        return {"ngay": today.isoformat(), "nhom": groups, "nguon": "config/value-chains.json; chuỗi vĩ mô trong kho", "luu_y": out["luu_y"]}

    def xuat_nhap_khau(self, so_thang=6, *, today: date | None = None, config_path: Path | None = None) -> dict:
        """Xuất nhập khẩu theo tháng (Hải quan), owner 21/12/2026: the Vĩ mô table, each customs series by month as stored, its three-month
        change and the chains that read it, chain names with tickers and listed companies hidden."""
        from investment_agent.domain.customs_table import chains_by_series, customs_table
        from investment_agent.market.customs_imports import SERIES
        from investment_agent.market.value_chain_public import name_hider, read_listing
        from investment_agent.market.value_chains import VALUE_CHAINS_PATH, load_value_chains
        points = {k: (self._json("macro", f"{k}.json") or {}).get("observations") or [] for k in SERIES}
        if not any(points.values()):
            return _missing("Chưa có số Hải quan trong kho (lượt 20:00 đọc bảng nhập khẩu, xuất khẩu theo tháng).")
        today = today or datetime.now(VN_TZ).date()
        out = customs_table(points, chains_by_series(load_value_chains(config_path or VALUE_CHAINS_PATH)), today=today,
                            months=_count(so_thang, 6, 24))
        text = name_hider(read_listing(self.root))
        for row in out["dong"]:
            row["chuoi"] = [text(c) for c in row["chuoi"]]
        return {"ngay": today.isoformat(), **out}

    FILINGS_NOTE = ("ban_quet khác 'không' là chữ đọc từ bản quét bằng OCR trên máy: số, ngày và dấu có thể sai. Con số lấy từ đó phải nói rõ là số "
                    "đọc từ bản quét và cần đối chiếu với PDF gốc (nguon) ở trang ghi kèm. trang_chua_doc là các trang OCR không đọc ra chữ; "
                    "trang_kho_doc là các trang gần như không có từ thông dụng mà OCR cũng không chắc (chữ nhiễu, hoặc bảng tên quét mờ): không dùng số của trang đó. "
                    "Không tìm thấy không có nghĩa là văn bản không nói tới khi còn các trang này.")

    def van_ban_cong_bo(self, ma, tu_khoa=None, loai=None, tu_ngay=None, bo_qua=0, van_ban_id=None, trang=None) -> dict:
        """Văn bản công bố cho Claude (owner, 28/11/2026): the stored filings of a ticker, or passages matching a keyword. The same
        reason for every ticker without filings, so the answer never tells which tickers the app reads filings for."""
        symbol = self._symbol(ma)
        if not symbol:
            return _missing("Mã không hợp lệ.")
        if loai not in (None, "", "bctc", "nghi_quyet"):
            return _missing("loai cần là bctc hoặc nghi_quyet.")
        try:
            since = date.fromisoformat(str(tu_ngay).strip()).isoformat() if tu_ngay else None
        except ValueError:
            return _missing("Ngày không hợp lệ (cần YYYY-MM-DD).")
        if bo_qua is None or bo_qua == "":
            skip = 0
        elif isinstance(bo_qua, int) and not isinstance(bo_qua, bool):
            skip = bo_qua
        else:
            skip = int(bo_qua) if isinstance(bo_qua, str) and bo_qua.strip().isdigit() else -1
        if skip < 0:
            return _missing("bo_qua cần là số nguyên từ 0.")
        records = FilingStore(self.root / "filings").records(symbol)
        if not records:
            return _missing(f"Chưa có văn bản công bố của {symbol} trong kho.")
        if van_ban_id or trang is not None:
            return self._filing_page(symbol, records, van_ban_id, trang)
        records = [r for r in records if (not loai or r.get("loai") == loai) and (not since or (r.get("ngay") or "") >= since)]
        if tu_khoa and str(tu_khoa).strip():
            found, more = snippets(records, str(tu_khoa), skip=skip)
            unseen = [{**{k: r.get(k) for k in ("tieu_de", "ngay", "nguon")}, "trang_chua_doc": q["trang_chua_doc"], "trang_kho_doc": q["trang_kho_doc"]}
                      for r in records if (q := reading(r))["trang_chua_doc"] or q["trang_kho_doc"]]
            return {"ma": symbol, "tu_khoa": str(tu_khoa).strip(), "doan": found, "con_nua": more,
                    **({"bo_qua_tiep": skip + len(found)} if more else {}), **({"chua_tim_het": unseen} if unseen else {}), "luu_y": self.FILINGS_NOTE}
        listed = [{"van_ban_id": r.get("id"), **{k: r.get(k) for k in ("tieu_de", "loai", "ngay", "so_trang", "ocr")}, **reading(r), **{k: r.get(k) for k in ("nguon", "lay_luc")}}
                  for r in records[:40]]
        return {"ma": symbol, "van_ban": listed, **({"con_nua": True} if len(records) > 40 else {}), "luu_y": self.FILINGS_NOTE}

    def _filing_page(self, symbol: str, records: list[dict], doc, page) -> dict:
        """Đọc trọn một trang (owner, 20/12/2026): a passage can stop before the sentence that turns it around."""
        if not doc:
            return _missing("Đọc trọn trang cần cả van_ban_id và trang.")
        record = next((r for r in records if r.get("id") == doc), None)
        if record is None:
            return _missing(f"Không có văn bản này của {symbol} trong kho; lấy van_ban_id từ kết quả tìm.")
        pages = record.get("trang") or []
        number = int(page) if isinstance(page, str) and page.strip().isdecimal() else page
        if not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= len(pages):
            return _missing(f"trang cần là số nguyên từ 1 đến {len(pages)}.")
        how = reading(record)
        return {"ma": symbol, "van_ban_id": doc, **{k: record.get(k) for k in ("tieu_de", "loai", "ngay", "nguon")}, "trang": number, "so_trang": len(pages),
                "con_trang_sau": number < len(pages), "chu": pages[number - 1].replace("\r\n", "\n"), "ban_quet": how["ban_quet"],
                **{k: True for k in ("trang_chua_doc", "trang_kho_doc") if number in how[k]}, "luu_y": self.FILINGS_NOTE}

    INDIRECT_TOPICS = {"commitments": "cam_ket", "related": "ben_lien_quan"}

    def bao_cao_bo_phan(self, ma) -> dict:
        """Thuyết minh Báo cáo bộ phận cho Claude (owner, 21/12/2026): the segment note of the ticker's latest annual statements kept
        whole (market/segments.py), as read, and the rows whose segments add up to the Tổng column."""
        symbol = self._symbol(ma)
        if not symbol:
            return _missing("Mã không hợp lệ.")
        out = segment_view(self.root, symbol)
        if out.get("thieu"):
            return out
        return {**out, "luu_y": "Chữ đọc trọn từ BCTC năm (thường là bản quét, OCR trên máy) nên có thể sai số: trích nguyên văn, ghi trang. Bảng chỉ "
                                "nhận dòng mà các mảng (cùng cột loại trừ) cộng khớp cột Tổng; khong_khop là dòng OCR đọc lệch, không có số. ky: nay "
                                "(cuối năm, năm nay) hoặc truoc (đầu năm, năm trước). ty_trong: % của cột Tổng; tai_san_thuan: tài sản bộ phận trừ nợ "
                                "phải trả bộ phận; ty_suat: LNTT (hoặc lợi nhuận bộ phận) năm nay trên tài sản thuần cuối năm; so_sanh: % đổi so năm "
                                "trước. Phần không phân bổ không chia cho mảng nào. mot_bo_phan: câu công ty nói chỉ có một bộ phận. bang_hai_ky: bảng "
                                "theo khu vực hai cột Năm nay, Năm trước, mỗi năm chỉ có số khi các dòng cộng đúng dòng tổng (null là OCR lệch)."}

    def thuyet_minh_gian_tiep(self, ma, chu_de=None, so_bao_cao=1) -> dict:
        """Thuyết minh gián tiếp cho Claude (owner, 11/12/2026): the commitments and contingencies and the related-party notes of the
        ticker's newest stored statements (market/indirect_notes), as read with their pages, and the dispute sentences of the newest one
        with a commitments note. Found by their numbered headings, never summarised."""
        symbol = self._symbol(ma)
        if not symbol:
            return _missing("Mã không hợp lệ.")
        if chu_de not in (None, "", *self.INDIRECT_TOPICS.values()):
            return _missing("chu_de cần là cam_ket hoặc ben_lien_quan.")
        count = so_bao_cao if isinstance(so_bao_cao, int) and not isinstance(so_bao_cao, bool) else (
            int(so_bao_cao) if isinstance(so_bao_cao, str) and so_bao_cao.strip().isdigit() else 0)
        if count < 1:
            return _missing("so_bao_cao cần là số nguyên từ 1 đến 3.")
        records = FilingStore(self.root / "filings").records(symbol)
        view = indirect_view(records)["documents"][:min(count, DOCUMENTS)]
        if not view:
            return _missing(f"Chưa có BCTC của {symbol} trong kho văn bản.")
        wanted = [k for k, v in self.INDIRECT_TOPICS.items() if not chu_de or v == chu_de]
        reports = [{"tieu_de": d["tieu_de"], "ngay": d["ngay"], "nguon": d["source"],
                    "muc": [{"chu_de": self.INDIRECT_TOPICS[s["topic"]], "tieu_de_muc": s["heading"], "trang": s["pages"], "noi_dung": s["text"],
                             "bi_cat": s["truncated"]} for s in d["sections"] if s["topic"] in wanted],
                    "khong_thay": [self.INDIRECT_TOPICS[t] for t in d["missing"] if t in wanted], **d["reading"]} for d in view]
        legal = legal_matters(records)
        disputes = ({"tieu_de": legal["document"]["tieu_de"], "ngay": legal["document"]["ngay"], "trang": legal["document"]["pages"],
                     "cau": legal["matches"]} if legal["document"] and legal["matches"] else None)
        return {"ma": symbol, "bao_cao": reports, "tranh_chap": disputes,
                "luu_y": self.FILINGS_NOTE + " Mục tìm theo tiêu đề có đánh số; báo cáo quý thường lược mục cam kết, nợ tiềm tàng, có trong "
                         "báo cáo năm hoặc bán niên (so_bao_cao đến 3). tranh_chap là câu nêu tranh chấp, kiện tụng trong mục cam kết của BCTC "
                         "mới nhất có mục đó; công ty có thể là bên kiện hoặc bị kiện, đọc câu trích."}

    def so_sanh_nganh(self, ma, so_quy=4) -> dict:
        symbol = self._symbol(ma)
        if not symbol:
            return _missing("Mã không hợp lệ.")
        out = compare_sector(self.root, symbol)
        if out.get("thieu"):
            return out
        bcg = (out.get("thi_phan") or {}).get("bcg")
        if bcg:  # Ma trận BCG with Dòng tiền khớp ô BCG, as on Định giá (owner, 15/12/2026)
            bcg["dong_tien"] = bcg_cash(bcg, (self._json("statements", f"{symbol}.json") or {}).get("quarters") or {})
        if "dinh_vi" in out:  # a general company: Quy ước chuẩn apart from the sector, and each ratio's lesson group (owner, 22/12/2026)
            for c in out["chi_so"]:
                c["nhom"] = group_of(c["ma_chi_so"])
            out["quy_uoc_chuan"] = self._benchmarks(symbol, out)
        trend = sector_trend(self.root, symbol, _count(so_quy, 4, 8))  # theo quý (owner, 27/11/2026)
        if trend:
            out["theo_quy"] = trend
            out["luu_y"] += (" theo_quy: giá trị của mã và trung vị ngành từng quý (các mã cùng nhóm có số ở đúng quý đó, không gồm mã này, "
                             "cần ít nhất 3, không thì null); thứ hạng và tứ phân vị chỉ có ở quý mới nhất.")
        return out

    def _app_ratios(self, symbol: str, ky: dict) -> dict:
        """Thanh toán nhanh and Thanh toán bằng tiền (owner, 22/12/2026), the app's own from the statements, at the tool's quarters."""
        own = app_ratios((self._json("statements", f"{symbol}.json") or {}).get("quarters") or {})
        return {code: {"ten": label, "nhom": group_of(code), "ky": {q: values[q] for q in ky if values.get(q) is not None}}
                for code, (label, values) in own.items()}

    def _benchmarks(self, symbol: str, out: dict) -> dict:
        """The owner's safety thresholds at the comparison's quarter: VNDirect's ratios, and the app's quick ratio from the statements."""
        own = {c["ma_chi_so"]: c for c in out["chi_so"]}
        quick = quick_ratios((self._json("statements", f"{symbol}.json") or {}).get("quarters") or {}).get(out["quy"])
        rows = []
        for code in BENCHMARKS:
            value = quick if code == QUICK else (own.get(code) or {}).get("gia_tri")
            name = QUICK_LABEL if code == QUICK else (own.get(code) or {}).get("ten", code)
            rows.append({"ma_chi_so": code, "ten": name, "gia_tri": value, **mark(code, value)})
        return {"quy": out["quy"], "chi_so": rows, "luu_y": BENCHMARK_NOTE}

    def dinh_gia_lich_su(self, ma) -> dict:
        symbol = self._symbol(ma)
        return own_history(self.root, symbol) if symbol else _missing("Mã không hợp lệ.")

    def tu_doanh(self, so_phien=60, ma=None, now: datetime | None = None) -> dict:
        """Tự doanh HOSE (market.proprietary_history) over the so_phien sessions ending at the newest stored one (owner, 27/11/2026)."""
        from investment_agent.market.proprietary_history import ProprietaryStore
        return self._session_flows(ProprietaryStore(self.root), so_phien, ma, now, by_index=True, nguon="VNDirect (proprietary_trading, công khai)",
                                   empty="Chưa có số tự doanh trong kho (proprietary-sync chạy ở lượt 20:00).",
                                   total_note="toan_san lấy từ dòng VNINDEX, danh sách mã lấy từ từng mã: ở phien_khong_khop hai số này không "
                                              "khớp nhau, nêu rõ khi dùng. ")

    def khoi_ngoai(self, so_phien=60, ma=None, now: datetime | None = None) -> dict:
        """Khối ngoại HOSE (market.foreign_history), as tu_doanh; the market total is the sum of the stocks (owner, 27/11/2026)."""
        from investment_agent.market.foreign_history import ForeignStore
        return self._session_flows(ForeignStore(self.root), so_phien, ma, now, by_index=False, nguon="VNDirect (foreigns, công khai)",
                                   empty="Chưa có số khối ngoại trong kho (foreign-sync chạy ở lượt 20:00).",
                                   total_note="toan_san là tổng các mã cổ phiếu (như dòng Khối ngoại của bản tin), khác số HOSE công bố gồm cả "
                                              "thỏa thuận và chứng chỉ quỹ. phien_thieu gồm cả phiên VNDirect trả mọi mã bằng 0. ")

    def cung_chieu(self, so_phien=20, so_ma=5, now: datetime | None = None) -> dict:
        """Khối ngoại và tự doanh cùng chiều (brief.flows.same_direction_raw, owner 27/11/2026): no watched tickers marked here."""
        from investment_agent.market.flow_compare import same_direction_raw
        from investment_agent.market.proprietary_history import CLOSED_AT, VN
        n, top = _count(so_phien, 20, 250), _count(so_ma, 5, 20)
        local = (now or datetime.now(timezone.utc)).astimezone(VN)
        sessions, calendars = _sessions(local.date() - timedelta(days=n * 2 + 60), local.date(), self.root)
        closed = sorted(d for d in sessions if d < local.date() or local.time() >= CLOSED_AT)
        if not closed:
            return _missing("Chưa có lịch phiên HOSE cho khoảng này.")
        raw = same_direction_raw(self.root, closed[-1], closed, n, top)
        if raw["status"] != "ok":
            return _missing(raw["reason"])
        plain = lambda d: format(d.normalize(), "f") if d else "0"  # noqa: E731
        rows = lambda xs: [{"ma": s, "ngoai_rong_gt": plain(f), "tu_doanh_rong_gt": plain(p)} for s, f, p in xs]  # noqa: E731
        return {"nguon": "VNDirect (foreigns và proprietary_trading, công khai)", "don_vi": "đồng (giá trị ròng)", "lich_kiem": calendars,
                "khoang": {"so_phien_hoi": n, "tu": raw["from"], "den": raw["to"], "phien_bo": raw["dropped"], "cham_phien": raw["lag_sessions"]},
                "cung_mua_rong": rows(raw["buy"]), "cung_ban_rong": rows(raw["sell"]),
                "luu_y": "Khoảng kết thúc ở phiên mới nhất cả khối ngoại và tự doanh đều có số; phiên một bên thiếu số bị bỏ ở cả hai bên "
                         "(phien_bo). Khối ngoại ròng là tổng các mã cổ phiếu của mã đó; tự doanh ròng theo từng mã của VNDirect. Xếp theo tổng "
                         "ròng hai bên. Cùng chiều không nói lên ý định hay tốt xấu."}

    def _session_flows(self, store, so_phien, ma, now, *, by_index: bool, nguon: str, empty: str, total_note: str) -> dict:
        """One store of HOSE sessions (tự doanh or khối ngoại) over the so_phien sessions ending at the newest one with figures."""
        from decimal import Decimal
        from investment_agent.market.proprietary_history import CLOSED_AT, VN
        _plain = lambda d: format(d.normalize(), "f") if d else "0"  # noqa: E731
        n = _count(so_phien, 60, 250)
        symbol = None
        if ma is not None:
            symbol = self._symbol(ma)
            if not symbol:
                return _missing("Mã không hợp lệ.")
        _FIG = ("buy_value", "sell_value", "buy_volume", "sell_volume")

        def usable(r) -> bool:  # a damaged file (bad JSON, fields missing) is named in phien_hong, never the whole answer
            if not isinstance(r, dict):
                return False
            if r.get("thieu"):
                return True
            rows = list((r.get("stocks") or {}).values()) + ([r.get("index")] if by_index else [])
            try:
                return isinstance(r.get("stocks"), dict) and all(isinstance(x, dict) and all(Decimal(str(x[k])).is_finite() for k in _FIG) for x in rows)
            except (KeyError, TypeError, ArithmeticError):
                return False
        records, damaged = {}, []
        for d in store.days():
            try:
                r = store.read(d)
            except (OSError, ValueError):
                r = None
            if usable(r):
                records[d] = r
            else:
                damaged.append(d)
        with_figures = sorted(d for d, r in records.items() if r and not r.get("thieu"))
        if not with_figures:
            return _missing(empty)
        newest = date.fromisoformat(with_figures[-1])
        local = (now or datetime.now(timezone.utc)).astimezone(VN)
        sessions, calendars = _sessions(newest - timedelta(days=n * 2 + 30), local.date(), self.root)
        window = sorted(d for d in sessions if d <= newest)[-n:]
        closed_after = [d for d in sessions if d > newest and (d < local.date() or local.time() >= CLOSED_AT)]
        z = Decimal(0)

        def flow(rows: list[dict]) -> dict:
            got = {k: sum((Decimal(r[k]) for r in rows), z) for k in ("buy_value", "sell_value", "buy_volume", "sell_volume")}
            return {"mua_gt": _plain(got["buy_value"]), "ban_gt": _plain(got["sell_value"]), "rong_gt": _plain(got["buy_value"] - got["sell_value"]),
                    "mua_kl": _plain(got["buy_volume"]), "ban_kl": _plain(got["sell_volume"]), "rong_kl": _plain(got["buy_volume"] - got["sell_volume"])}
        kept = [records.get(d.isoformat()) for d in window]
        present = [r for r in kept if r and not r.get("thieu")]
        span = {"so_phien": len(window), "so_phien_hoi": n, "tu": window[0].isoformat() if window else None, "den": newest.isoformat(),
                "phien_co_so": len(present), "phien_thieu": [d.isoformat() for d, r in zip(window, kept) if r and r.get("thieu")],
                "chua_hoi": [d.isoformat() for d, r in zip(window, kept) if not r and d.isoformat() not in damaged],
                "phien_hong": [d for d in damaged if window and d >= window[0].isoformat()], "cham_phien": len(closed_after)}
        head = {"nguon": nguon, "lay_luc": max((r.get("fetched_at") or "" for r in present), default=None),
                "don_vi": "đồng (giá trị), cổ phiếu (khối lượng)", "khoang": span, "lich_kiem": calendars,
                "luu_y": "Số VNDirect công bố theo phiên, giữ nguyên; phiên thiếu không được thay bằng phiên khác. phien_thieu: VNDirect không có "
                         "số; chua_hoi: kho chưa tải phiên đó (ngoài khoảng lưu hoặc lượt tải lỗi); phien_bo_qua: mã VNDirect để trống số ở phiên đó, "
                         "không có trong tổng hay danh sách; phien_hong: tệp trong kho của phiên đó bị hỏng, bỏ ra ngoài, "
                         "không có trong tổng hay danh sách, nêu rõ khi dùng. VNDirect đăng chậm vài phiên (cham_phien). "
                         + total_note + "so_phien là số phiên thật của khoảng, có thể ít hơn so_phien_hoi khi lịch không đủ. Mua, bán ròng không nói lên "
                         "ý định hay tốt xấu."}
        # Khối ngoại xả tập trung (owner, 15/12/2026; CGBA buổi 3 mục 2.1): a net-sold ticker's share of every net-sold ticker's sales
        net_of: dict[str, Decimal] = {}
        for r in present:
            for sym, figures in r["stocks"].items():
                net_of[sym] = net_of.get(sym, z) + Decimal(figures["buy_value"]) - Decimal(figures["sell_value"])
        sold = sum((-v for v in net_of.values() if v < 0), z)
        skipped = {s for r in present for s in r.get("bo_qua") or []}

        def share(sym: str) -> dict:
            v = net_of.get(sym)
            if sym in skipped or v is None or v >= 0 or sold <= 0:
                return {"ty_trong_ban_rong": None, "xa_tap_trung": None if sym in skipped else False if v is not None and v >= 0 else None}
            s = (-v / sold).quantize(Decimal("0.0001"))
            return {"ty_trong_ban_rong": _plain(s), "xa_tap_trung": s >= FOREIGN_FOCUS}
        if not by_index:
            head["tong_ban_rong_gt"] = _plain(sold)
            head["luu_y"] += (" ty_trong_ban_rong: phần bán ròng của mã trong tong_ban_rong_gt (tổng bán ròng của mọi mã bị khối ngoại bán ròng "
                              "trong khoảng); xa_tap_trung khi từ 10% (CGBA buổi 3: HPG từng chiếm 1/3 khi quỹ ESG rút); bảng Dòng tiền của "
                              "ứng dụng tính trên 20 phiên có số (bỏ phiên VNDirect thiếu số), còn ở đây khoảng là so_phien phiên theo lịch "
                              "HOSE kể cả phiên thiếu số, nên tỷ trọng có thể lệch đôi chút. Mã VNDirect để trống số ở một phiên trong khoảng thì không có tỷ trọng.")
        if symbol:
            rows, mine = [], []
            for d, r in zip(window, kept):
                if not r or r.get("thieu") or symbol in (r.get("bo_qua") or []):  # VNDirect left its figure empty: missing, not no trading
                    rows.append({"ngay": d.isoformat(), "thieu": True})
                elif symbol in r["stocks"]:
                    mine.append(r["stocks"][symbol])
                    rows.append({"ngay": d.isoformat(), **flow([r["stocks"][symbol]])})
                else:
                    rows.append({"ngay": d.isoformat(), "khong_giao_dich": True})
            return {"ma": symbol, **head, "phien": rows, "tong": {**flow(mine), "so_phien": len(mine), **({} if by_index else share(symbol))}}
        by_symbol: dict[str, list[dict]] = {}
        for r in present:
            for sym, figures in r["stocks"].items():
                by_symbol.setdefault(sym, []).append(figures)
        totals = [{"ma": sym, **flow(rows), "so_phien": len(rows)} for sym, rows in by_symbol.items()]
        buys = sorted((t for t in totals if Decimal(t["rong_gt"]) > 0), key=lambda t: (-Decimal(t["rong_gt"]), t["ma"]))[:10]
        sells = sorted((t for t in totals if Decimal(t["rong_gt"]) < 0), key=lambda t: (Decimal(t["rong_gt"]), t["ma"]))[:10]
        if not by_index:
            sells = [{**t, **share(t["ma"])} for t in sells]
        head["phien_bo_qua"] = [{"ngay": r["date"], "ma": r["bo_qua"]} for r in present if r.get("bo_qua")]  # left out of every sum
        if not by_index:
            return {**head, "toan_san": flow([f for r in present for f in r["stocks"].values()]), "mua_rong_manh": buys, "ban_rong_manh": sells}
        return {**head, "toan_san": flow([r["index"] for r in present]), "mua_rong_manh": buys, "ban_rong_manh": sells,
                "phien_khong_khop": [r["date"] for r in present if not r.get("khop")]}

    def dinh_gia_chi_so(self, chi_so="VNINDEX", ty_le="pe", so_diem=60) -> dict:
        index, ratio = str(chi_so or "").upper(), str(ty_le or "").lower()
        if index not in INDEXES or ratio not in RATIOS:
            return _missing("Chỉ có VNINDEX hoặc VN30, tỷ lệ pe hoặc pb.")
        series = self._json("index-valuation", f"{index}-{ratio}-1d.json")
        if not series:
            return _missing(f"Chưa có {ratio.upper()} của {index} trong kho.")
        return {"chi_so": index, "ty_le": ratio, "nguon": "VNDirect", "tep_cap_nhat_luc": self._written_at("index-valuation", f"{index}-{ratio}-1d.json"),
                "diem": series.get("points", [])[-_count(so_diem, 60, 1000):]}

    # Báo cáo tài chính
    def bao_cao_tai_chinh(self, ma, ky="quy", so_ky=8) -> dict:
        symbol = self._symbol(ma)
        if symbol is None:
            return _missing("Mã không hợp lệ.")
        if ky not in ("quy", "nam", "nam_tai_chinh"):
            return _missing("Kỳ phải là quy, nam hoặc nam_tai_chinh.")
        record = self._json("statements-financial", f"{symbol}.json") or self._json("statements", f"{symbol}.json")
        if record is None:
            return _missing(f"Chưa có BCTC của {symbol} trong kho.")
        fiscal = None
        if ky == "nam_tai_chinh":  # Chế độ Năm tài chính (owner, 23/12/2026): the company's own years, four quarters each
            from investment_agent.market.audit_opinions import stored_fiscal_year_end
            from investment_agent.valuation.statement_table import fiscal_year_figures
            end = stored_fiscal_year_end(self.root, symbol)
            if end is None:
                return _missing(f"Chưa đọc được ngày kết thúc năm tài chính của {symbol}.")
            if (end["ngay"], end["thang"]) == (31, 12):
                return _missing(f"Năm tài chính của {symbol} kết thúc 31/12: dùng ky nam.")
            if record.get("kind") is not None or end["thang"] % 3:
                return _missing(f"Năm tài chính của {symbol} chỉ dựng được cho doanh nghiệp có năm kết thúc cuối quý.")
            fiscal = end
            record = {**record, "years": fiscal_year_figures(record.get("quarters") or {}, end)}
        kept = _newest(record.get("quarters" if ky == "quy" else "years"), _count(so_ky, 8, 80))
        names = (json.loads(LINE_NAMES.read_text(encoding="utf-8")) if LINE_NAMES.is_file() else {}).get(record.get("kind") or "general") or {}
        lines = {line for row in kept.values() for line in row}
        out = {"ma": symbol, "loai": record.get("kind"), "nguon": record.get("source"), "lay_luc": record.get("fetched_at"),
               "don_vi": "đồng", "pham_vi": SCOPE, "ten_dong": {k: names[k] for k in sorted(lines) if k in names}, "ky": kept}
        if record.get("kind") is None and any(int(p[:4]) >= UNSPLIT_SINCE and not all(k in row for k in UNSPLIT) for p, row in kept.items()):
            out["khong_tach"] = UNSPLIT_NOTE  # Thông tư 99 (owner, 29/12/2026): missing lines are said, with the reason
        if named := {p: n for p, n in (record.get("goodwill_bctc") or {}).items() if p in kept}:
            out["loi_the_thuong_mai_bctc"] = named  # the periods whose goodwill comes from the company's own statement, with the page
        # Bài Báo cáo lưu chuyển tiền tệ (owner, 22/12/2026): the CFO · CFI · CFF sign pattern of Bảng số tài chính, so Claude need not read it
        patterns = {p: text for p, row in kept.items() if (text := cash_pattern(row))}
        if patterns:
            out["mau_dau_dong_tien"] = patterns
        if ky in ("nam", "nam_tai_chinh") and record.get("kind") is None:  # Phân tích DuPont (owner, 22/12/2026): as in Bảng số tài chính
            dupont = dupont_by_year(record.get("years") or {})
            out["dupont"] = {y: dupont[y] for y in kept if y in dupont}
            ladder = profitability_by_year({y: record["years"][y] for y in kept})  # Bộ chỉ số sinh lợi (owner, 22/12/2026)
            out["sinh_loi"] = ladder
            # Chuỗi tăng trưởng (owner, 22/12/2026): revenue → LNST → EPS on the company's own share basis from the audited income statement
            years = record.get("years") or {}
            eps = {y: f["eps"] for y, f in years.items() if f.get("eps") is not None}
            chain = growth_chain(years, {} if fiscal else eps_same_basis(self._json("audit-opinions", f"{symbol}.json"), eps))
            out["chuoi_tang_truong"] = {y: chain[y] for y in kept if y in chain}
            cycle = activity_by_year(years)  # Bộ chỉ số hoạt động (owner, 22/12/2026): the days of Bảng số tài chính
            out["chu_ky_tien"] = {y: cycle[y] for y in kept if y in cycle}
            liquid = liquidity_by_year(years)  # Chỉ số thanh khoản HPG (owner, 22/12/2026): Khả năng thanh toán of Bảng số tài chính
            out["thanh_khoan"] = {y: liquid[y] for y in kept if y in liquid}
            capital = capital_by_year(years)  # Chỉ số cấu trúc vốn HPG (owner, 23/12/2026): Cấu trúc vốn of Bảng số tài chính
            out["cau_truc_von"] = {y: capital[y] for y in kept if y in capital}
            paid = dividends_by_year(years)  # Bài Cấu trúc vốn, tỷ lệ trả cổ tức (owner, 23/12/2026): Cổ tức tiền of Bảng số tài chính
            out["co_tuc"] = {y: paid[y] for y in kept if y in paid}
            split = ebit_split_by_year(years)  # EBIT chia cho ai, Sức chịu đựng trả lãi (owner, 25/12/2026), as on the ticker's page
            out["chia_ebit"] = {y: split[y] for y in kept if y in split}
            moved = net_debt_by_year(years)  # Vì sao nợ vay ròng đổi (owner, 25/12/2026), as in Bảng số tài chính
            out["no_rong_doi"] = {y: moved[y] for y in kept if y in moved}
            out["suc_chiu_dung_tra_lai"] = _interest_stress(record.get("quarters") or {})
        if ky == "nam":  # Ghi chú năm tài chính (owner, 23/12/2026): the company's own year ending elsewhere than 31/12
            from investment_agent.market.audit_opinions import fiscal_note, stored_fiscal_year_end
            out["ghi_chu_nam_tai_chinh"] = fiscal_note(stored_fiscal_year_end(self.root, symbol))
        if fiscal:  # each year named by its end; the yearly fields keyed the same way
            name = lambda y: f"NTC {fiscal['thang']:02d}/{y}"  # noqa: E731
            for key in ("ky", "mau_dau_dong_tien", "dupont", "sinh_loi", "chuoi_tang_truong", "chu_ky_tien", "thanh_khoan", "cau_truc_von", "co_tuc", "chia_ebit", "no_rong_doi"):
                if isinstance(out.get(key), dict):
                    out[key] = {name(y): v for y, v in out[key].items()}
            out["ket_thuc"] = f"{fiscal['ngay']:02d}/{fiscal['thang']:02d}"
            out["cach_tinh"] = (f"Năm tài chính của công ty, kết thúc {out['ket_thuc']}, dựng từ 4 quý VNDirect: dòng kết quả kinh doanh và lưu chuyển "
                                "tiền tệ cộng 4 quý, dòng cân đối kế toán và tiền cuối kỳ lấy ở quý cuối, tiền đầu kỳ ở quý đầu; chỉ năm đủ 4 quý; "
                                "không có EPS (EPS từng quý tính trên số cổ phiếu khác nhau, không cộng được).")
        quarters = record.get("quarters") or {}
        if ky == "quy" and record.get("kind") is None and quarters:
            out["canh_bao_loi_nhuan_ngoai_ban_hang"] = outside_sales_flag(quarters)
        return out

    def can_doi_ke_toan(self, ma, so_nam=5) -> dict:
        """Bảng cân đối rút gọn cho Claude (owner, 21/12/2026): the four blocks of the lesson, year by year (market/balance_sheet.py)."""
        symbol = self._symbol(ma)
        if symbol is None:
            return _missing("Mã không hợp lệ.")
        record = self._json("statements", f"{symbol}.json") or self._json("statements-financial", f"{symbol}.json")
        if record is None:
            return _missing(f"Chưa có BCTC của {symbol} trong kho.")
        out = balance_summary(record, _count(so_nam, 5, 20))
        if out.get("thieu"):
            return {"ma": symbol, **out}
        return {"ma": symbol, "nguon": record.get("source"), "lay_luc": record.get("fetched_at"), **out,
                "nguon_su_dung": sources_uses(record, min(_count(so_nam, 5, 20), 5), events=(self._json("events", f"{symbol}.json") or {}).get("events")),
                "ghi_chu_nguon_su_dung": uses_note(record),
                **({"cho_vay_thuyet_minh": told_loans(self.root, symbol)} if out["mau"] == "chung" else {}),  # a bank or broker has its own loan lines
                "luu_y": "Số cuối năm VNDirect (đồng). mau: chung, ngan_hang (mẫu TT49, không chia ngắn hạn, dài hạn) hoặc chung_khoan (mẫu TT334). cap 1 là khối, cap 2 là dòng trong khối, cap 0 là tổng; ty_trong: % tổng tài sản; thay_doi, "
                         "thay_doi_pt: so với cuối năm trước. Dòng khác là phần còn lại của khối, null khi thiếu một dòng con. lech: năm tổng tài sản "
                         "khác tổng nguồn vốn trong số nguồn, giữ nguyên không sửa. nguon_su_dung: mỗi năm so cuối năm trước, su_dung là "
                         "tài sản tăng hay nợ giảm, nguon là tài sản giảm hay nợ, vốn chủ tăng; tong_hop: thay đổi vốn lưu động, công suất (tài sản "
                         "dài hạn), nợ vay, chiếm dụng (phải trả người bán, người mua trả trước), lợi nhuận giữ lại, góp vốn; thieu: dòng không có số "
                         "ở một trong hai năm (khi đó không có tổng). co_phieu_tu_von_chu: cổ tức, thưởng bằng cổ phiếu trong năm (sự kiện VNDirect); "
                         "khop=true khi vốn góp tăng đúng tỷ lệ (sai lệch tới 1%), khi đó tong_hop đã trừ phần này khỏi góp vốn (cổ tức thì cộng lại vào "
                         "lợi nhuận giữ lại); khop=false thì giữ nguyên số, ghi_chu nói vì sao."}

    def chi_so_tai_chinh(self, ma, so_ky=8) -> dict:
        record, missing = self._per_symbol("financial-ratios", ma, "chỉ số tài chính")
        if missing:
            general, _ = self._per_symbol("financial-ratios-general", ma, "chỉ số tài chính")
            if general is None:
                return missing
            ky = _newest(general.get("quarters"), _count(so_ky, 8, 80))
            return {"ma": general.get("symbol"), "loai": "general", "nguon": general.get("source"), "lay_luc": general.get("fetched_at"),
                    "ten_chi_so": general.get("names") or {}, "luu_y": GENERAL_RATIO_NOTE,
                    # the lesson's groups (Các phương pháp phân tích BCTC, 22/12/2026), VNDirect's codes only
                    "nhom_chi_so": {g: [c for c in codes if c not in (QUICK, CASH, IMMEDIATE)] for g, codes in RATIO_GROUPS},
                    "ky": ky, "chi_so_ung_dung": self._app_ratios(general.get("symbol"), ky)}
        return {"ma": record.get("symbol"), "loai": record.get("kind"), "nguon": record.get("source"), "lay_luc": record.get("fetched_at"),
                "ky": _newest(record.get("quarters"), _count(so_ky, 8, 80))}

    def eps_co_tuc(self, ma, so_ky=8) -> dict:
        record, missing = self._per_symbol("fundamentals", ma, "dữ liệu cơ bản")
        if missing:
            return missing
        n = _count(so_ky, 8, 80)
        eps_flags = eps_jumps(record.get("years") or {})
        out = {**record, **{k: _newest(record.get(k), n) for k in ("years", "quarters", "annual") if k in record}}
        statements = self._json("statements-financial", f"{record.get('symbol')}.json") or self._json("statements", f"{record.get('symbol')}.json") or {}
        minority = {kind: {p: (statements.get(kind) or {}).get(p, {}).get("minority_equity") for p in out.get(kind) or {}
                           if (statements.get(kind) or {}).get(p, {}).get("minority_equity") is not None}
                    for kind in ("years", "quarters")}
        return {**out, "chu_thich": FUNDAMENTAL_NOTES, "loi_ich_thieu_so": minority,
                "canh_bao_eps": {"nguong": format(EPS_JUMP, "f"), "cong_thuc": "(eps / eps_nam_truoc) / (npat / npat_nam_truoc)",
                                 "y_nghia": "EPS năm đổi khác hẳn LNST công ty mẹ (hơn 3 lần theo chiều nào cũng vậy): có thể là lỗi của nguồn hoặc "
                                            "phát hành nhiều cổ phiếu. Số giữ nguyên như nguồn; nói rõ năm bị gắn cờ, không tự sửa.",
                                 "nam": eps_flags}}

    def dinh_gia_ma(self, ma) -> dict:
        record, missing = self._per_symbol("valuation-check", ma, "định giá VNDirect công bố")
        if missing:
            return missing
        symbol = self._symbol(ma)
        out = {"ma": symbol, "nguon": "VNDirect", **{name: record.get(src) for name, src in VALUATION_FIELDS}}
        # Which price the published figures rest on, and how far the latest stored close has moved since (owner, 26/11/2026)
        from decimal import Decimal, InvalidOperation
        try:
            then = Decimal(str(record["market_cap"])) / Decimal(str(record["shares"]))
        except (KeyError, InvalidOperation, ZeroDivisionError, TypeError):
            then = None
        view = PriceStore(self.root).latest(symbol)
        latest = view[max(view)][0] if view else None
        out["gia_ngay_dinh_gia"] = format(then.quantize(Decimal("0.01")).normalize(), "f") if then else None
        out["gia_moi_nhat"] = {"ngay": latest.session_date.isoformat(), "gia": format(latest.close.normalize(), "f")} if latest else None
        out["lech_gia"] = format(((latest.close - then) / then).quantize(Decimal("0.001")).normalize(), "f") if then and latest else None
        out["luu_y"] = ("gia_ngay_dinh_gia = von_hoa ÷ so_co_phieu, giá VNDirect dùng cho P/E, P/B ở ngày đó (đồng). Nếu lech_gia so với giá mới nhất "
                        "trong kho quá 5% thì nói rõ; muốn quy P/E, P/B về giá mới nhất thì nhân với gia_moi_nhat ÷ gia_ngay_dinh_gia và ghi là tự tính.")
        # Chi phí vốn (CGBA bài 3.2, owner 16/12/2026): Ke, WACC and ROIC against WACC as on the ticker page, but on Damodaran's premium only
        from investment_agent.market.cost_of_capital import damodaran_erp, ticker_cost
        erp = damodaran_erp(self.root)
        published = (self._json("erp.json") or {}).get("published")
        out["chi_phi_von"] = {**ticker_cost(self.root, symbol, erp=erp),
                              "nguon_erp": f"Damodaran (Việt Nam), bảng ngày {published}" if erp else None}
        # Beta theo nhiều khung and its liquidity check (CGBA buổi 6, owner 19/12/2026), as on the ticker page: public closes and volumes only
        from investment_agent.market.series import SeriesStore
        from investment_agent.valuation.beta_profile import beta_profile, liquidity, with_dlom
        closes = SeriesStore(self.root / "trend-sources")
        out["chi_phi_von"]["beta_khung"] = beta_profile(closes.read(f"{symbol}-1d"), closes.read("VNINDEX-1d"), closes.read("VN30-1d"))
        bars = sorted((bar for bar, _ in PriceStore(self.root).latest(symbol).values()), key=lambda b: b.session_date)
        out["chi_phi_von"]["thanh_khoan"] = with_dlom(liquidity([b.volume for b in bars]), (out["chi_phi_von"].get("wacc") or {}).get("ke"))
        # Đường SML (CGBA buổi 6, owner 19/12/2026) for the ticker asked about only: never the watchlist, never the ledger
        from investment_agent.market.leading import MacroStore
        from investment_agent.valuation.sml import sml_board
        points = MacroStore(self.root).read("vn10y")
        board = sml_board({symbol: closes.read(f"{symbol}-1d")}, closes.read("VNINDEX-1d"),
                          rf={"value": points[-1]["value"], "date": points[-1]["date"]} if points else None)
        out["chi_phi_von"]["sml"] = {**{k: v for k, v in board.items() if k != "rows"}, "ma": board["rows"][0] if board["rows"] else None}
        # Định giá công ty (CGBA bài 4.1, owner 16/12/2026): peers' P/E, P/B across HOSE with outliers out, and the own EV/EBITDA history
        from investment_agent.market.sector_compare import reference_multiples
        out["boi_so_tham_chieu"] = reference_multiples(self.root, symbol)
        return out

    def _year_end_pb(self, record: dict, symbol: str) -> dict:
        """The Định giá board's year-end P/B of the ticker (reference.metrics on the stored closes), {} when it has none."""
        from datetime import datetime, timedelta, timezone

        from investment_agent.market.series import SeriesStore
        from investment_agent.valuation.reference import metrics, year_end_prices
        if not isinstance(record.get("years"), dict) or not isinstance(record.get("quarters"), dict):
            return {}
        today = datetime.now(timezone(timedelta(hours=7))).date()
        m = metrics(record, today=today, year_end_prices=year_end_prices(SeriesStore(self.root / "trend-sources").read(f"{symbol}-1d"), today=today))
        return (m or {}).get("pb_history") or {}

    def chat_luong_bao_cao(self, ma) -> dict:
        """Chất lượng báo cáo (12/12/2026), as on the ticker's page: Piotroski's F-Score (banks, securities firms, insurers: the sector health
        score) and the warning signs, M-Score (Beneish) and F-Score (Dechow) among them, from the stored annual lines and sector ratios only."""
        from investment_agent.valuation.quality import report_quality
        record, missing = self._per_symbol("fundamentals", ma, "dữ liệu cơ bản")
        if missing:
            return missing
        symbol = self._symbol(ma)
        sector = ((self._json("industries.json") or {}).get("sectors") or {}).get(symbol)
        from investment_agent.market.audit_opinions import stored_audit_view
        from investment_agent.market.statement_revisions import read_revisions
        from investment_agent.market.bank_notes import bank_ratio_rows
        from investment_agent.market.scope_changes import stored_scope_changes
        notes = (self._json("bank-notes", f"{symbol}.json") or {}).get("quarters") or {}
        bank = bank_ratio_rows({}, notes) if notes else None  # Vietcap's public notes only, never the owner's entered figures (Hộp bánh dự phòng)
        # statements-financial: a bank's off-balance and reserve lines, a securities firm's FVTPL and AFS revaluation (Lãi đánh giá lại, 14/12/2026)
        q = report_quality(record, sector, self._json("financial-ratios", f"{symbol}.json"), bank, self._json("statements-financial", f"{symbol}.json"),
                           audit=stored_audit_view(self.root, symbol),  # Ý kiến kiểm toán (13/12/2026)
                           quarters=self._json("statements", f"{symbol}.json"),  # Doanh thu dồn vào quý 4, Quý 4 cứu cả năm
                           people=self._json("company", f"{symbol}.json"),  # cổ đông lớn công bố (VNDirect): cô đặc sở hữu (15/12/2026)
                           insider=InsiderStore(self.root).filled(symbol),  # tin HOSE, cả số từ văn bản: bán quanh đợt ESOP (15/12/2026)
                           esop_news=(self._json("esop-news", f"{symbol}.json") or {}).get("tin") or [],
                           leadership=self._json("personnel-news", f"{symbol}.json"),  # đổi Chủ tịch, TGĐ: báo công, tắm lớn (15/12/2026)
                           revisions=read_revisions(self.root, symbol),  # Số đã công bố bị sửa (21/12/2026)
                           scope=stored_scope_changes(self.root, symbol),  # Đổi phạm vi hợp nhất (26/12/2026)
                           pb_history=self._year_end_pb(record, symbol))  # P/B tính lại theo vốn chủ đã sửa (21/12/2026)
        return {"ma": symbol, "nganh": sector, "nguon": record.get("source"), "lay_luc": record.get("fetched_at"), "diem": q["f_score"],
                "ly_do": q["reason"], "dau_hieu": q["signs"], "quy_trinh": q["steps"], "ghi_chu_nganh": q["note"],
                "ghi_chu_nam_tai_chinh": q["fiscal_note"],
                "luu_y": "diem: F-Score Piotroski (9 tiêu chí, 8–9 mạnh, 0–2 yếu) hoặc Điểm sức khỏe cho ngân hàng, chứng khoán, bảo hiểm. dau_hieu: flag true là "
                         "cần xem kỹ, false là không, null là không đánh giá được (thiếu số, nói rõ lý do ở detail); rule là quy tắc của ứng dụng; value là điểm "
                         "M-Score, F-Score Dechow (hệ số ước lượng trên doanh nghiệp Mỹ). Chỉ là dấu hiệu cần đọc kỹ báo cáo, không kết luận gian lận, "
                         "không phải khuyến nghị. quy_trinh: các dấu hiệu xếp theo quy trình điều tra 5 bước (động cơ, khoanh vùng, dồn tích, biến đổi tài sản, "
                         "chất lượng lợi nhuận); ids là id dấu hiệu của bước, flagged số dấu hiệu bật, evaluated số đánh giá được; bước 5 cộng bốn bước trên. "
                         "Số ngân hàng chủ sở hữu tự nhập (CASA, nợ nhóm 2 nhập tay) không có ở đây."}

    def thuyet_minh(self, ma, ky="quy", so_ky=4) -> dict:
        record, missing = self._per_symbol("company-notes", ma, "thuyết minh BCTC")
        if missing:
            asked = (self._json("company-notes", "_absent.json") or {}).get(self._symbol(ma) or "")
            return _missing(f"Vietcap không có thuyết minh BCTC của {self._symbol(ma)} (hỏi lúc {asked}).") if asked else missing
        if ky not in ("quy", "nam"):
            return _missing("Kỳ phải là quy hoặc nam.")
        periods = _newest(record.get("quarters" if ky == "quy" else "years"), _count(so_ky, 4, 40))
        ky_out = {p: {g: {k: row[k] for k in keys if k in row} for g, keys in NOTE_GROUPS.items() if any(k in row for k in keys)}
                  for p, row in periods.items()}
        return {"ma": self._symbol(ma), "nguon": record.get("source"), "lay_luc": record.get("fetched_at"), "don_vi": "đồng",
                "ten_dong": NOTE_LABELS, "ky": ky_out,
                "luu_y": "Thuyết minh BCTC từ API công khai của Vietcap, giữ nguyên số. Dòng không có trong kỳ là nguồn không ghi, không phải 0."}

    # Doanh nghiệp
    def su_kien_doanh_nghiep(self, ma) -> dict:
        record, missing = self._per_symbol("events", ma, "sự kiện doanh nghiệp")
        if missing:
            return missing
        from investment_agent.market.corporate_events import named
        record = {**record, "events": [named(e) for e in record.get("events") or []]}
        return {**record, "luu_y": "key_date của sự kiện niêm yết bổ sung (kind listing) là ngày được giao dịch của cổ phiếu niêm yết thêm, không phải "
                                   "ngày niêm yết có hiệu lực: cổ phiếu ESOP hạn chế chuyển nhượng chỉ hiện khi hết hạn chế (KDH: ESOP 2025 niêm yết "
                                   "13/08/2025, hiện ngày 24/07/2026), nên số cổ phiếu lưu hành có thể đã gồm phần chưa tới ngày giao dịch. Sự kiện niêm yết bổ sung không có "
                                   "ngày (code updateListed) là bản trùng của cùng đợt. Cổ tức và "
                                   "phát hành: key_date là ngày giao dịch không hưởng quyền; họp ĐHCĐ: ngày họp."}

    def co_dong_ban_lanh_dao(self, ma) -> dict:
        record, missing = self._per_symbol("company", ma, "cổ đông và ban lãnh đạo")
        return missing or record

    def giao_dich_noi_bo(self, ma) -> dict:
        record, missing = self._per_symbol("insider", ma, "giao dịch nội bộ")
        if missing:
            return missing
        deals = []
        for d in fill_from_docs(record.get("deals") or [], DocStore(self.root)):
            if d.get("khong_giao_dich"):
                d = {**d, "van_ban": d.get("doc_url") or d.get("url")}
            elif d.get("kind") is None or d.get("shares") is None:
                d = {**d, "thieu_so_luong": True, "van_ban": d.get("doc_url") or d.get("url")}
            deals.append(d)
        return {**record, "deals": deals,
                "luu_y": "Báo cáo có thieu_so_luong: nguồn VNDirect không có chiều mua bán và số lượng; số lượng nằm trong văn bản công bố ở van_ban. "
                         "Không suy ra chiều hay số lượng từ tiêu đề. Báo cáo có khong_giao_dich: văn bản HOSE ghi người đăng ký không giao dịch "
                         "cổ phiếu nào, nên không phải thiếu số. Báo cáo có tu_van_ban: loại và số lượng đọc từ văn bản HOSE đính kèm (nhận dạng "
                         "chữ trên máy), chỉ nhận khi số nắm giữ trước ± số đã giao dịch = số sau; rong=true là số ròng của cả nhóm cổ đông lớn; "
                         "tach=true là một báo cáo có nhiều loại giao dịch, tách mỗi loại một dòng (cùng ngày, cùng tiêu đề); "
                         "du_kien=true là văn bản chỉ ghi số nắm giữ sau dự kiến (sau_du_kien), chưa phải số thực tế, nên sau để trống; "
                         "loại ESOP là cổ phiếu mua trực tiếp từ công ty, Thực hiện quyền mua là cổ đông hiện hữu mua cổ phiếu chào bán thêm, "
                         "Bán quyền mua và Đăng kí bán quyền mua tính bằng số quyền mua, không phải số cổ phiếu, số cổ phiếu nắm giữ không đổi; Công ty mua lại là công ty mua cổ phiếu của chính mình (cổ phiếu quỹ, ESOP), không phải người nội bộ mua; Cho tặng và Nhận tặng là chuyển cổ phiếu giữa các cá nhân, "
                         "Chuyển nhượng và Nhận chuyển nhượng là chuyển nhượng thỏa thuận giữa hai bên qua VSDC; các loại này không phải "
                         "mua bán khớp lệnh trên thị trường và không cộng vào số mua, bán 12 tháng."}

    # Vĩ mô và thế giới
    def _series_names(self) -> list[str]:
        folder = self.root / "macro"
        return sorted(p.stem for p in folder.glob("*.json") if _SERIES.fullmatch(p.stem)) if folder.is_dir() else []

    def _retired(self, name: str) -> dict | None:
        """The stop note of a series config names as no longer read (its file kept), with the date of its last stored point."""
        from investment_agent.market.leading import INDICATORS_PATH, load_retired
        entry = next((r for r in load_retired(self.config / INDICATORS_PATH.name if self.config else INDICATORS_PATH) if r["id"] == name), None)
        if entry is None:
            return None
        last = ((self._json("macro", f"{name}.json") or {}).get("observations") or [{}])[-1].get("date")
        return {"tu_ngay": entry["since"], "thay_bang": entry.get("replaced_by"), "so_cuoi": last,
                "ghi_chu": f"{entry['reason']} Số trong kho dừng ở {last}, không phải số hiện hành"
                           + (f"; dùng {entry['replaced_by']}." if entry.get("replaced_by") else ".")}

    def danh_sach_vi_mo(self) -> dict:
        status, rows = self._json("macro", "_status.json") or {}, []
        for s in self._series_names():
            row = {"ma": s, "trang_thai": (status.get(s) or {}).get("status"), "cap_nhat": (status.get(s) or {}).get("at")}
            if stopped := self._retired(s):  # its last status was from when it was still read: never shown as current
                row |= {"trang_thai": "da_ngung", "da_ngung": stopped}
            rows.append(row)
        return {"chi_bao": rows}

    def chi_bao_vi_mo(self, ma, so_diem=24) -> dict:
        name = str(ma or "")
        if name not in self._series_names():
            return _missing("Không có chỉ báo này; xem danh_sach_vi_mo.")
        record = self._json("macro", f"{name}.json") or {}
        out = {"ma": name, "quan_sat": (record.get("observations") or [])[-_count(so_diem, 24, 1000):]}
        return out | ({"da_ngung": stopped} if (stopped := self._retired(name)) else {})

    # Vĩ mô chu kỳ (specs 2026-12-11): the Fed's projections, the World Bank's yearly GDP, VN-Index's fall beside the rate direction.
    def _points(self, name: str) -> list[tuple[date, str]]:
        record = self._json("macro", f"{name}.json") or {}
        return [(date.fromisoformat(o["date"]), o["value"]) for o in record.get("observations") or []]

    def lo_trinh_fed(self) -> dict:
        from investment_agent.market.fed_path import FILE, fed_path_view
        view = fed_path_view(self._json(*FILE) or {}, effr=self._points("fed_effr"))
        if view.get("status") == "missing":
            return _missing("Chưa có dự báo của Fed trong kho (lượt chạy hằng ngày sẽ đọc).")
        return {**view, "nguon": "FRED, Summary of Economic Projections của FOMC (kỳ trước qua ALFRED)",
                "ghi_chu": "steps là quy đổi (trung vị − điểm giữa biên độ hiện hành) / 0,25, làm tròn; không phải dự báo."}

    def gdp_viet_nam(self, so_nam=10) -> dict:
        from investment_agent.domain.golden_rule import golden_rule
        from investment_agent.market.vn_gdp import FILE, SOURCE, gdp_view
        saved = self._json(*FILE) or {}
        if not saved.get("years"):
            return _missing("Chưa có số GDP của World Bank trong kho (lượt chạy hằng ngày sẽ đọc).")
        view = gdp_view(saved, [], cpi_latest=None)
        return {"nam_moi_nhat": view["latest"], "cao_nhat_tu_1996": view["highest"], "cac_nam": saved["years"][-_count(so_nam, 10, 100):],
                "nguon": SOURCE, "nguon_cap_nhat": view["lastupdated"], "doc_ngay": view["updated_on"], "loi": view["errors"],
                "ghi_chu": "GDP thực, % so với năm trước; chỉ số thực tế, API World Bank không có dự báo.",
                "nguyen_tac_vang": golden_rule(saved["years"], self._points("wb_vn_cpi_yoy")),  # MAI buổi 1 (19/12/2026)
                "lam_phat_binh_quan": self._inflation_avg()}

    def _inflation_avg(self) -> dict:
        """Cục Thống kê's year-to-date average CPI and core inflation by year (MAI buổi 1); the owner's inflation targets stay on the machine."""
        from investment_agent.domain.inflation_target import inflation_vs_target
        out = inflation_vs_target(self._points("vn_cpi_avg_ytd"), self._points("vn_core_cpi_avg_ytd"), [])
        keep = ("nam", "so_thang", "ngay", "cpi_binh_quan", "lam_phat_co_ban")
        return {"nam": [{k: r[k] for k in keep} for r in out["nam"]], "ly_do": out["ly_do"],
                "luu_y": "Số Cục Thống kê công bố trong bài Chỉ số giá tiêu dùng hằng tháng (tháng 12 là bình quân cả năm), không tự tính từ các tháng."}

    def nhom_chi_bao_vi_mo(self) -> dict:
        """Chỉ báo Dẫn dắt / Trùng / Trễ (MAI buổi 1, owner 19/12/2026): stored public series only, never the owner's forecasts."""
        from investment_agent.domain.indicator_groups import SERIES, indicator_groups
        gdp = (self._json("macro", "vn-gdp.json") or {}).get("years") or []
        return {**indicator_groups({n: self._points(n) for n in SERIES}, gdp),
                "nguon": "Cục Thống kê, NHNN, S&P Global (qua CafeF), World Bank, Stockbiz (TPCP 10 năm); mỗi chỉ báo kèm ngày của số"}

    def truyen_dan_tien_te(self) -> dict:
        """Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, bước 4 và 5, owner 19/12/2026): public series and OMO sessions only."""
        from investment_agent.domain.monetary_transmission import rate_spread, transmission
        from investment_agent.domain.money_demand import credit_and_cash
        m2 = self._points("m2_vn")
        on, m1 = self._points("vn_interbank_on"), self._points("vn_interbank_1m")
        spread = rate_spread(self._points("vn10y"), on, m1)
        return {"lai_suat_ngan_dai": {**spread, "ngay": spread["ngay"][-60:]},
                "truyen_dan": transmission(m2=m2, on=on, m1=m1, omo=(self._json("omo.json") or {}).get("sessions", []),
                                           today=datetime.now(VN_TZ).date()),
                # MAI buổi 3 (19/12/2026); the Fisher reference stays on the page: it is built on the owner's targets
                "tin_dung_tien_mat": credit_and_cash(self._points("vn_credit_ytd"), m2, self._points("vn_cash_m2")),
                "nguon": "NHNN (liên ngân hàng, M2, OMO, tín dụng, tiền mặt), Stockbiz (TPCP 10 năm); số giữ nguyên như trong kho"}

    def hanh_lang_lai_suat(self) -> dict:
        """Hành lang lãi suất điều hành (MAI buổi 3, owner 19/12/2026): interbank rates against NHNN's refinancing rate."""
        from investment_agent.domain.rate_corridor import corridor
        rates = self._json("policy-rates.json") or {}
        out = corridor(**{k: rates.get(k, []) for k in ("refinancing", "discount", "reserve")}, omo=(self._json("omo.json") or {}).get("sessions", []),
                       on=self._points("vn_interbank_on"), w1=self._points("vn_interbank_1w"), m1=self._points("vn_interbank_1m"))
        if "ly_do" in out:
            return _missing(f"{out['ly_do']}.")
        return {**out, "nguon": "NHNN (lãi suất điều hành, dự trữ bắt buộc, liên ngân hàng, OMO); số giữ nguyên như công bố"}

    def ap_luc_ty_gia(self) -> dict:
        """Áp lực tỷ giá và cán cân thanh toán (MAI buổi 4, owner 20/12/2026): public series only; a part missing says why, the others stay."""
        from investment_agent.domain.fx_pressure import bop_view, fx_pressure, rate_gap
        from investment_agent.domain.inflation_gap import inflation_gap
        from investment_agent.domain.liquidity import central_view
        saved = self._json("bop.json") or {}
        gap = rate_gap(on=self._points("vn_interbank_on"), w1=self._points("vn_interbank_1w"), m1=self._points("vn_interbank_1m"), sofr=self._points("sofr"))
        central, vcb = ([(d, _Decimal(v)) for d, v in self._points(i)] for i in ("usd_vnd_central", "usd_vnd_vcb"))
        balance = bop_view(saved.get("quarters", {}), saved.get("reserves", {}))
        pressure = fx_pressure(gap, central_view(central, vcb=vcb, today=datetime.now(VN_TZ).date()), balance)
        inflation = inflation_gap(nso=self._points("vn_cpi_yoy"), wb=self._points("wb_vn_cpi_yoy"), us=self._points("us_cpi_yoy"),
                                  usdvnd=self._points("wb_vn_usdvnd"))
        out = {"ap_luc": pressure, "chenh_lai_suat": gap, "can_can": balance, "lam_phat": inflation,
               "don_vi": "cán cân và dự trữ: tỷ USD; lãi suất: %/năm; CPI và USD/VND so cùng kỳ: %; chênh lệch: điểm %"}
        if "ly_do" in balance and not gap["cac_phien"]:
            return {**_missing(f"{balance['ly_do']}."), **out}
        return {**out, "nguon": "NHNN (cán cân quý mới nhất, liên ngân hàng, tỷ giá trung tâm), IMF (cán cân các quý trước; dự trữ theo tháng, không gồm vàng), "
                                "SOFR của Fed New York qua FRED, Vietcombank (tỷ giá bán); lạm phát: Cục Thống kê, World Bank (các tháng trước và USD/VND "
                                "bình quân tháng), CPI Mỹ của BLS qua FRED"}

    def tai_khoa(self) -> dict:
        """Tài khóa và phối hợp chính sách (MAI buổi 3, owner 19/12/2026): Cục Thống kê's budget figures beside the monetary label, and Nợ công
        (20/12/2026) as on Vĩ mô; the debt is given even when the budget figures are missing."""
        from investment_agent.domain.fiscal_stance import fiscal_view, policy_mix
        from investment_agent.domain.monetary_transmission import transmission
        from investment_agent.domain.public_debt import public_debt_view
        from investment_agent.market.public_debt import load_public_debt, read_external
        today = datetime.now(VN_TZ).date()
        debt = public_debt_view(load_public_debt(), read_external(self.root), today=today)
        view = fiscal_view((self._json("fiscal.json") or {}).get("months") or {})
        if "ly_do" in view:
            return {**_missing(f"{view['ly_do']}."), "no_cong": debt}
        money = transmission(m2=[], on=[], m1=self._points("vn_interbank_1m"), omo=[], today=today)
        return {"tai_khoa": view, "phoi_hop": policy_mix(money["nhan"], view["nhan"]), "no_cong": debt, "don_vi": "nghìn tỷ đồng; các tỷ lệ là %",
                "tep_cap_nhat_luc": self._written_at("fiscal.json"),
                "nguon": "Cục Thống kê (Báo cáo tình hình kinh tế – xã hội hằng tháng); nhãn tiền tệ từ lãi suất liên ngân hàng của NHNN; "
                         "nợ công của Bộ Tài chính và World Bank, nguồn từng số ghi trong no_cong"}

    def _shocks(self) -> dict:
        from investment_agent.domain.golden_rule import golden_rule
        from investment_agent.domain.macro_shock import shocks
        gdp = (self._json("macro", "vn-gdp.json") or {}).get("years") or []
        return shocks(golden_rule(gdp, self._points("wb_vn_cpi_yoy"))["nam"], (self._json("quarterly.json") or {}).get("quarters") or {})

    def tuong_quan_nganh(self) -> dict:
        """Tương quan ngành với VN-Index (MAI buổi 5, owner 20/12/2026): HOSE's sectors by name, as the Thị trường page shows them."""
        from investment_agent.market.sector_closes import read_sector_closes
        from investment_agent.market.series import SeriesStore
        from investment_agent.valuation.sector_correlation import WINDOWS, sector_board
        index = dict([(t.date().isoformat(), v) for t, v in SeriesStore(self.root / "trend-sources").read("VNINDEX-1d")][-(max(WINDOWS) + 60):])
        rows, sectors = read_sector_closes(self.root)
        out = sector_board({s: {d: float(v) for d, v in c if d in index} for s, c in rows.items()}, sectors, index)
        if "nganh" not in out:
            return _missing(out["ly_do"] + ".")
        return {**out, "luu_y": out["luu_y"].replace("ngưỡng bạn đặt", "ngưỡng chủ sở hữu đặt"),
                "nguon": "Giá đóng cửa đã điều chỉnh và VN-Index của VNDirect; ngành ICB cấp 2 theo danh sách HOSE"}

    def dong_ho_dau_tu(self, *, today: date | None = None, config_path: Path | None = None) -> dict:
        """Đồng hồ đầu tư (MAI buổi 5, owner 20/12/2026): the lesson's phases beside what HOSE's sectors did in those years, and each
        phase's lesson sectors with their value chains as Chuỗi giá trị reads them now (owner 21/12/2026), names of tickers hidden."""
        from investment_agent.domain.investment_clock import clock, year_returns
        from investment_agent.market.clock_chains import clock_chains
        from investment_agent.market.sector_closes import read_sector_closes
        from investment_agent.market.value_chain_public import name_hider, read_listing
        from investment_agent.market.value_chain_scores import scored_chains
        from investment_agent.market.value_chains import VALUE_CHAINS_PATH, load_value_chains
        periods = self._shocks()
        if not periods["quy"] and not periods["nam"]:
            return _missing("Chưa có GDP và CPI theo quý hay theo năm trong kho.")
        closes, sectors = read_sector_closes(self.root)
        out = clock(periods, {s: year_returns(c) for s, c in closes.items()}, sectors)
        if not out["nganh"]:
            out["ly_do_nganh"] = "Chưa có giá của các mã HOSE trong kho"
        today = today or datetime.now(VN_TZ).date()
        part = clock_chains(out, scored_chains(self.root, load_value_chains(config_path or VALUE_CHAINS_PATH), today=today, held=set()))
        text = name_hider(read_listing(self.root))
        for rows in part["pha"].values():
            for row in rows:
                for c in row["chuoi"]:
                    c["ten"], c["dang_tot"], c["dang_xau"] = text(c["ten"]), [text(x) for x in c["dang_tot"]], [text(x) for x in c["dang_xau"]]
        out["chuoi_theo_pha"] = {**part, "ngay": today.isoformat()}
        return {**out, "nguon": "Cục Thống kê (GDP và CPI từng quý), World Bank (theo năm); giá đã điều chỉnh của VNDirect; tài sản và ngành theo pha là của bài MAI buổi 5"}

    def bon_cu_soc(self) -> dict:
        """Bốn cú sốc cung – cầu (MAI buổi 3, owner 19/12/2026): directions of published GDP and CPI only."""
        out = self._shocks()
        if not out["quy"] and not out["nam"]:
            return _missing("Chưa có GDP và CPI theo quý hay theo năm trong kho.")
        return {**out, "nguon": "Cục Thống kê (GDP và CPI bình quân từng quý, so cùng kỳ); World Bank (theo năm)"}

    def dieu_chinh_hay_dao_chieu(self, *, today: date | None = None) -> dict:
        from investment_agent.domain.market_phase import market_phase
        from investment_agent.domain.rate_cycle import US, VIETNAM, rate_cycle
        from investment_agent.market.series import SeriesStore
        today = today or datetime.now(VN_TZ).date()
        closes = SeriesStore(self.root / "trend-sources").read("VNINDEX-1d")
        out = market_phase(closes, cycle=rate_cycle({i: self._points(i) for i in (*VIETNAM, *US)}, today=today), today=today)
        if out.get("status") == "missing":
            return _missing("Chưa có giá đóng cửa VN-Index trong kho.")
        return {**out, "nguon": "Giá đóng cửa VN-Index (VNDirect) và chiều lãi suất 6 tháng (Mốc chu kỳ lãi suất)",
                "ghi_chu": ("Vùng giảm theo quy ước: dưới 10% nhịp giảm, 10% đến dưới 20% điều chỉnh, từ 20% thị trường giá xuống. "
                            "Chỉ mô tả số liệu, không kết luận điều chỉnh hay đảo chiều.")}

    def du_no_cho_vay(self, so_quy=8) -> dict:
        """Dư nợ cho vay của công ty chứng khoán (owner, 01/01/2027): the Thị trường block's totals by quarter; no firm is named."""
        from investment_agent.market.margin_loans import FILE, margin_loans, read_margin_loans
        from investment_agent.market.series import SeriesStore
        index = [(t.date(), _Decimal(str(v))) for t, v in SeriesStore(self.root / "trend-sources").read("VNINDEX-1d") if v]
        v = margin_loans(read_margin_loans(self.root), index)
        if v["reason"]:
            return _missing("Chưa có dư nợ cho vay của công ty chứng khoán trong kho.")
        peak, waiting = v["peak"], v["waiting"]
        return {"nguon": "VNDirect (báo cáo quý của các công ty chứng khoán)", "lay_luc": v["read_on"], "tep_cap_nhat_luc": self._written_at(FILE),
                "don_vi": "cho_vay: đồng; cho_vay_tren_von_chu: số lần; doi_so_quy_truoc, vnindex_trong_quy, muc_giam: thập phân (0,08 là 8%)",
                "quy": [{"cuoi_quy": r["quarter"], "so_cong_ty": r["firms"], "cho_vay": r["loans"], "cho_vay_tren_von_chu": r["ratio"],
                         "doi_so_quy_truoc": r["change"], "vnindex_trong_quy": r["vnindex"]} for r in v["rows"][:_count(so_quy, 8, 60)]],
                "cho_vay_cao_nhat_tu_2021": v["record"], "dinh_ty_le": peak and {"cuoi_quy": peak["quarter"], "cho_vay_tren_von_chu": peak["ratio"]},
                "quy_dang_cho": waiting and {"cuoi_quy": waiting["quarter"], "so_cong_ty": waiting["firms"]}, "so_lech_khong_tinh": v["conflicts"],
                "dot_giam_tu_15": [{"dinh": f["top"], "day": f["low"], "muc_giam": f["fall"], "da_ket_thuc": f["over"],
                                    "ty_le_da_biet_luc_o_dinh": f["known"] and {"cuoi_quy": f["known"]["quarter"], "cho_vay_tren_von_chu": f["known"]["ratio"]}}
                                   for f in v["falls"]],
                "luu_y": ("Gồm cả ứng trước tiền bán vì nguồn không tách riêng. Mức đổi chỉ tính các công ty có số ở cả hai quý; tỷ lệ chỉ tính các công ty có cả "
                          "cho vay và vốn chủ. Quý đang chờ là quý chưa đủ công ty có số (dưới 90% dư nợ quý trước) nên chưa tính. Số chỉ có vào cuối quý, không cho "
                          "biết áp lực bán giải chấp từng phiên; từ 2021 mới có một đợt giảm mạnh (2022), chưa đủ để rút ra quy tắc. "
                          "dot_giam_tu_15: các đợt VN-Index giảm từ 15% kể từ 2021, kết thúc khi tăng lại 15% từ đáy (chưa kết thúc thì đáy là mức thấp nhất đến nay); "
                          "số của một quý được coi là đã biết từ 30 ngày sau khi hết quý. Đo ngày 01/01/2027 trên 23 quý: chưa thấy tỷ lệ cao báo trước các đợt giảm sâu, "
                          "cũng chưa đủ số để nói margin cao là an toàn.")}

    def day_mot_nam(self) -> dict:
        """VN-Index ở đáy 1 năm (owner, 01/01/2027): the Thống kê lịch sử block, arithmetic on the stored closes."""
        from investment_agent.domain.index_year_low import year_low
        from investment_agent.market.series import SeriesStore
        v = year_low([(t.date(), float(x)) for t, x in SeriesStore(self.root / "trend-sources").read("VNINDEX-1d") if x])
        if v is None:
            return _missing("Chưa đủ một năm (250 phiên) giá đóng cửa VN-Index trong kho.")
        told = lambda g: {"so_lan": g["counted"], "so_lan_tang": g["up"], "trung_vi": g["median"]}  # noqa: E731
        return {"nguon": "Giá đóng cửa VN-Index (VNDirect); ứng dụng tính", "tinh_tu": v["from"], "ngay": v["date"], "dong_cua": v["close"],
                "day_1_nam": {"ngay": v["low"]["date"], "dong_cua": v["low"]["close"]}, "cao_hon_day": v["above_low"], "so_voi_dinh_1_nam": v["off_high"],
                "lan_nay_tu": v["open"],
                "bang": [{"so_phien": r["sessions"], "sau_day_1_nam": told(r["low"]), "ngay_thuong": told(r["usual"]),
                          "dang_giam_chua_thung_day": told(r["falling"])} for r in v["table"]],
                "so_lan_du_250_phien": v["finished"], "so_lan_giam_them_hon_10": v["deeper"], "tu_2013_sau_60_phien": told(v["recent"]),
                "tung_lan": [{"ngay": r["date"], "dong_cua": r["close"], "so_voi_dinh_1_nam": r["off_high"], "giam_them_sau_nhat": r["further"],
                              "giam_them_sau_bao_nhieu_phien": r["further_after"], "du_250_phien": r["finished"], "sau_60_phien": r["after60"],
                              "sau_250_phien": r["after250"]} for r in v["rows"]],
                "luu_y": ("Mức đổi ở dạng thập phân (0,08 là 8%). Đáy 1 năm là giá đóng cửa thấp nhất trong 250 phiên; mỗi lần là phiên đáy đầu tiên sau ít nhất 60 phiên "
                          "không có. lan_nay_tu trống khi chỉ số không ở trong một lần như vậy. Đang giảm, chưa thủng đáy: thấp hơn đỉnh 1 năm từ 12% đến 25% nhưng không "
                          "phải đáy 1 năm. Các mốc của hai nhóm so sánh gối lên nhau nên không phải các lần độc lập; số lần ít, trước 2013 thị trường còn nhỏ. "
                          "Mô tả quá khứ, không phải dự báo.")}

    def _floor(self, today: date | None) -> dict:
        from investment_agent.market.floor_closes import read_floor
        return read_floor(self.root, today=today or datetime.now(VN_TZ).date())

    def muc_roi_ca_san(self, *, today: date | None = None) -> dict:
        """Mức rơi của cả sàn (owner, 01/01/2027): the Độ rộng thị trường part, counts over the whole floor; no ticker is named."""
        from investment_agent.domain.market_falls import market_falls
        floor = self._floor(today)
        v = None if floor["reason"] else market_falls(floor["index"], floor["closes"])
        if v is None:
            return _missing("Kho giá cả sàn chưa có đủ 150 mã với 200 phiên giá trong năm gần nhất.")
        level = lambda r: {"ngay": r["date"], "vnindex_so_voi_dinh_1_nam": r["index"], "so_ma": r["tickers"], "ma_dung_giua": r["median"],  # noqa: E731
                           "ty_le_giam_tu_30": r["from30"], "ty_le_giam_tu_50": r["from50"], "ty_le_giam_tu_70": r["from70"]}
        session = lambda s: {"ngay": s["date"], "so_ma": s["floor"], "tren_tong": s["counted"]}  # noqa: E731
        f = v["floor"]
        return {"nguon": "Giá đóng cửa đã điều chỉnh của các mã HOSE và VN-Index (VNDirect); ứng dụng tính", "phien_gan_nhat": level(v["now"]),
                "cac_day": [{**level(r), "dot_giam_da_ket_thuc": r["over"]} for r in v["lows"]], "so_ma_chua_du_phien": v["waiting"],
                "giam_sat_san": f and {"phien_gan_nhat": session(f["last"]), "nhieu_nhat_60_phien": session(f["most"]),
                                       "so_phien_tu_10_phan_tram_theo_nam": [{"nam": y["year"], "so_phien": y["sessions"]} for y in f["years"]]},
                "luu_y": ("Số thập phân (-0,3 là giảm 30%). Mức rơi của một mã là giá đóng cửa so với mức cao nhất 250 phiên của chính nó, chỉ tính mã có từ 200 phiên trên HOSE; "
                          "mã chuyển từ HNX ngày 28/12/2026 tính từ ngày vào HOSE. cac_day: phiên thấp nhất của mỗi đợt VN-Index giảm từ 15% kể từ 2018; đợt chưa kết thúc thì là "
                          "mức thấp nhất đến nay. Giảm sát sàn là giảm từ 6,5% trong một phiên; theo năm là số phiên có từ 10% số mã như vậy. Thiếu mã đã hủy niêm yết nên năm cũ có "
                          "thể còn tệ hơn; mỗi mã tính như nhau. Nhiều mã giảm sàn không cho biết thị trường sắp hồi.")}

    def ma_roi_sau(self, ma=None, *, today: date | None = None) -> dict:
        """Mã đã rơi sâu thì sau đó ra sao (owner, 01/01/2027): the Thống kê lịch sử block; with ma, that one ticker's fall and group too."""
        from investment_agent.domain.deep_stocks import deep_stocks, ticker_fall
        symbol = self._symbol(ma) if ma else None
        if ma and symbol is None:
            return _missing("Mã cổ phiếu không hợp lệ.")
        floor = self._floor(today)
        v = None if floor["reason"] else deep_stocks(floor["index"], floor["closes"])
        if v is None or not v["once"]["days"]:
            return _missing("Kho giá cả sàn chưa có đợt giảm nào đủ 150 mã và đủ 250 phiên sau đó.")
        names = {"under30": "giam_duoi_30", "from30": "giam_30_den_duoi_50", "from50": "giam_tu_50"}
        groups = lambda gs: [{"nhom": names[g["group"]], "so_luot": g["buys"], "trung_vi": g["median"], "ty_le_tang_tu_50": g["up50"],  # noqa: E731
                              "ty_le_co_luc_mat_them_tu_30": g["loss30"]} for g in gs]
        out = {"nguon": "Giá đóng cửa đã điều chỉnh của các mã HOSE và VN-Index (VNDirect); ứng dụng tính", "tinh_tu": v["from"], "ngay": v["date"], "vnindex_so_voi_dinh_1_nam": v["index"],
               "mua_mot_lan": {"so_dot": v["once"]["days"], "nhom": groups(v["once"]["groups"])}, "mua_rai": {"so_lan_mua": v["spread"]["days"], "nhom": groups(v["spread"]["groups"])},
               "roi_sau_hon_thi_hay_mat_them_hon": v["deeper_loses_more"],
               "tung_dot": [{"ngay_mua": f["date"], "vnindex_so_voi_dinh_1_nam": f["index"], "nhom": groups(f["groups"])} for f in v["falls"]], "dot_chua_du_250_phien": v["waiting"],
               "luu_y": ("Số thập phân (0,55 là 55%). Nhóm theo mức giảm so với đỉnh 250 phiên của chính mã lúc mua; kết quả sau 250 phiên. Mua một lần: phiên đầu tiên VN-Index thấp hơn đỉnh "
                         "1 năm từ 15% trong mỗi đợt. Mua rải: mỗi 20 phiên khi VN-Index còn thấp hơn đỉnh từ 15%, các lượt gối lên nhau nên không độc lập. roi_sau_hon_thi_hay_mat_them_hon: "
                         "nhóm sâu hơn có tỷ lệ mất thêm từ 30% cao hơn ở cả hai cách mua hay không. Trung vị lời có thể trái chiều giữa hai cách: nêu cả hai. Thiếu mã đã hủy niêm yết nên nhóm "
                         "giảm từ 50% thực tế có thể còn xấu hơn; chưa trừ phí, thuế. Đo một lần ngày 01/01/2027, mã đã giảm từ 30%, mua một lần: ROE từ 15% có 38% số lượt có lúc "
                         "mất thêm từ 30%, còn lại 31%; nợ vay dưới nửa vốn chủ (phi tài chính) 35%, còn lại 31%; nên chưa thấy ROE cao hay ít nợ giúp tránh mất thêm. Mô tả quá khứ, không phải dự báo.")}
        if symbol:
            t = ticker_fall(floor["index"], floor["closes"].get(symbol, {}), v["once"]["groups"])
            out["ma"] = {"ma": symbol, **({"ngay": t["date"], "so_voi_dinh_1_nam": t["fall"], "nhom": names[t["group"]], "vnindex_so_voi_dinh_1_nam": t["index"],
                                           "ty_le_co_luc_mat_them_tu_30": t["loss30"]} if t else _missing("Mã chưa đủ 200 phiên trên HOSE trong năm gần nhất, hoặc kho chưa có giá phiên gần nhất."))}
        return out

    def chien_su(self, so_tin=15, *, now: datetime | None = None) -> dict:
        """Chiến sự Trung Đông (owner, 02/01/2027): the block of Vĩ mô → Thế giới from the stored files, gold and Bitcoin live from
        Coinbase as on the page (owner, same day): the one call to an outside source here; no answer leaves the last stored day."""
        from investment_agent.market.war_board import live_get, war_view
        moment = now or datetime.now(VN_TZ)
        v = war_view(self.root, get=live_get(moment), now=moment)
        oil = v["oil_group"]
        if v["read_at"] is None and not v["headlines"] and not oil and all(p["value"] is None for p in v["prices"]):
            return _missing("Chưa có tin chiến sự, giá hay phép đo nhóm dầu khí trong kho.")
        price = lambda p: {"ten": p["label"], "don_vi": p["unit"],  # noqa: E731
                           "truoc_01_01_2027": p["before"] and {"ngay": p["before"]["date"], "gia": p["before"]["value"]},
                           "moi_nhat": None if p["value"] is None else {"ngay": p["at"], "gia": p["value"], "truc_tiep": p["live"]}, "thay_doi": p["change_pct"],
                           **({"ly_do": p["reason"]} if p["reason"] else {})}
        measure = lambda m: m and {"so_lan": m["n"], "chenh_so_voi_san": m["excess"], "so_lan_hon_san": m["above"], "ro": m["clear"]}  # noqa: E731
        way = lambda w: {"so_lan": w["shocks"], "dong": [{"ten": "Ngành Dầu khí" if r["id"] == "sector" else r["id"],  # noqa: E731
                                                          "tuan_dau_chay": measure(r["week"]), "den_20_phien_sau": measure(r["month"])} for r in w["rows"]]}
        return {"nguon": "Tiêu đề RSS của 5 báo, lọc bằng từ khóa trên máy; giá trong kho vĩ mô, vàng (PAXG) và Bitcoin trực tiếp từ Coinbase; giá HOSE (VNDirect) và Brent (FRED) cho nhóm dầu khí",
                "doc_tin_luc": v["read_at"], "qua_30_phut_chua_doc": v["late"], "bao_khong_doc_duoc": v["unread"], "tong_so_tin": len(v["headlines"]),
                **({} if v["headlines"] else {"ly_do_khong_co_tin": "Chưa đọc tin lần nào." if v["read_at"] is None else "Không có tiêu đề nào lọt bộ lọc trong 90 ngày."}),
                "tin": [{"tieu_de": h["title"], "bao": h["source"], "dang_luc": h["published"], "link": h["url"],
                         "loai": [{"ten": k["label"], "so_bao": k["papers"]} for k in h["kinds"]]} for h in v["headlines"][:_count(so_tin, 15, 100)]],
                "gia": [price(p) for p in v["prices"]],
                "nhom_dau_khi": {"so_den": oil["to"], "dau_tang_manh": way(oil["up"]), "dau_giam_manh": way(oil["down"]),
                                 "nganh_khac": {"so_phep_do": oil["others"]["tests"], "so_phep_do_ro": oil["others"]["beyond"],
                                                "ty_le_ngau_nhien_cung_co": oil["others"]["as_many"]}} if oil else _missing("Chưa tính: lượt 08:30 tính mỗi tháng một lần."),
                "luu_y": ("Số thập phân (0,05 là 5%, hoặc 5 điểm % với chenh_so_voi_san). so_bao: số báo cùng đưa loại diễn biến đó trong 6 giờ; 1 là mới một báo, và hai báo có thể cùng "
                          "dẫn một hãng tin nên không phải kiểm chứng độc lập. Tiêu đề là nguyên văn của báo, chỉ để đọc. Giá có truc_tiep là true thì đọc ngay lúc hỏi (vàng, Bitcoin), còn lại là số của ngày đã lưu; mốc là số cuối cùng "
                          "từ 25 đến 31/12/2026, dầu đã tăng mạnh ngay 31/12 nên một phần có thể nằm trong mốc; chênh lệch giá không chứng minh chiến sự là nguyên nhân. Nhóm dầu khí: mức "
                          "chênh so với mức giữa của cả sàn khi Brent đổi từ 10% trong 5 phiên, đã trừ ngày thường, mọi cú sốc dầu từ 2012 chứ không riêng chiến tranh; ro là dưới 5% cách dời "
                          "ngày cho mức chênh lớn như vậy; trống là dưới 8 lần. Các ngành khác: ty_le_ngau_nhien_cung_co từ 0,05 là chưa đủ để nói ngành nào phản ứng riêng với dầu. Phản ứng "
                          "xảy ra cùng lúc dầu chạy nên khi nhận tin thì một phần đã qua; không phải dự báo hay khuyến nghị.")}

    def chi_so_chau_a(self) -> dict:
        return self._json("macro", "asia-indices.json") or _missing("Chưa có chỉ số châu Á trong kho.")

    def gia_vang(self) -> dict:
        return gold_prices(self.root) or _missing("Chưa có giá vàng trong kho.")

    def gia_vang_lich_su(self, loai=None, so_ngay=30) -> dict:
        history = self._json("gold-price-history.json")
        if not history:
            return _missing("Chưa có lịch sử giá vàng trong kho.")
        if not loai:
            return {"nguon": ", ".join(sorted({shop_of(k) for k in history}, reverse=True)), "tep_cap_nhat_luc": self._written_at("gold-price-history.json"), "loai": sorted(history)}
        if loai not in history:
            return _missing("Không có loại vàng này; gọi không kèm loai để xem danh sách.")
        points = sorted(history[loai].items())[-_count(so_ngay, 30, 1000):]
        return {"loai": loai, "gia": "mua", "don_vi": "đồng/chỉ", "nguon": shop_of(loai), "tep_cap_nhat_luc": self._written_at("gold-price-history.json"),
                "diem": [list(p) for p in points]}

    # Quỹ mở (Fmarket, toàn thị trường). fund-scores.json is the app's own scoring and stays out.
    def quy_mo(self, ma=None, so_ngay=30) -> dict:
        navs = self._json("fund-nav.json")
        if not navs:
            return _missing("Chưa có NAV quỹ mở trong kho.")
        funds, profiles = navs.get("funds") or {}, navs.get("profiles") or {}
        if not ma:
            return {"nguon": navs.get("source"), "lay_luc": navs.get("fetched_at"),
                    "quy": [{"ma": code, "ten": f.get("name"), "loai": (profiles.get(code) or {}).get("kind"), "nav": f.get("nav"), "ngay": f.get("date")}
                            for code, f in sorted(funds.items())]}
        code = str(ma).strip().upper()
        if code not in funds:
            return _missing("Không có quỹ này; gọi không kèm ma để xem danh sách.")
        history = (self._json("fund-nav-history.json") or {}).get(code) or {}
        holdings = self._json("fund-holdings.json") or {}
        return {"ma": code, "nguon": navs.get("source"), "lay_luc": navs.get("fetched_at"), "nav": funds[code], "ho_so": profiles.get(code),
                "lich_su_nav": _newest(history, _count(so_ngay, 30, 1000)),
                "danh_muc_cong_bo": (holdings.get("funds") or {}).get(code), "danh_muc_lay_luc": holdings.get("fetched_at")}

    def omo(self, so_phien=5) -> dict:
        record = self._json("omo.json")
        if not record:
            return _missing("Chưa có số OMO trong kho.")
        return {"tep_cap_nhat_luc": self._written_at("omo.json"), "sessions": sorted(record.get("sessions", []), key=lambda s: s.get("date", ""))[-_count(so_phien, 5, 60):]}
