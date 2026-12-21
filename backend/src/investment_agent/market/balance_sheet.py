"""Bảng cân đối rút gọn (owner, 21/12/2026; docs/superpowers/specs/2026-12-21-bang-can-doi-rut-gon-design.md): the stored VNDirect
year-end balance sheet in the four blocks of the lesson "Bảng cân đối kế toán" (Đọc BCTC, Long Phan): current assets (vốn lưu động, for
OPEX), long-term assets (công suất, from CAPEX), liabilities (D) and equity (E), each line with its share of total assets and its change
on the year before. A block's "khác" line is what is left of it, only when every part is there; nothing is estimated."""

from decimal import ROUND_HALF_UP, Decimal

NOTE = ("Bài Bảng cân đối kế toán (Đọc BCTC, Long Phan): tài sản ngắn hạn là vốn lưu động quay vòng cho vận hành (OPEX), tài sản dài hạn là "
        "công suất do CAPEX tạo ra; hai khối được tài trợ bằng nợ phải trả (D) và vốn chủ (E). Bảng là ảnh chụp cuối năm: đọc cùng các năm "
        "trước, Kết quả kinh doanh và Lưu chuyển tiền tệ.")
# (side, key, label, level: 0 total, 1 block, 2 part)
ROWS = (
    ("tai_san", "current_assets", "Tài sản ngắn hạn (vốn lưu động)", 1),
    ("tai_san", "cash", "Tiền và tương đương tiền", 2), ("tai_san", "st_investments", "Đầu tư tài chính ngắn hạn", 2),
    ("tai_san", "receivables", "Phải thu ngắn hạn", 2), ("tai_san", "inventory", "Hàng tồn kho", 2),
    ("tai_san", "other_current", "Tài sản ngắn hạn khác", 2),
    ("tai_san", "long_assets", "Tài sản dài hạn (công suất)", 1),
    ("tai_san", "fixed_assets", "Tài sản cố định (hữu hình, thuê tài chính, vô hình)", 2), ("tai_san", "cip", "Chi phí XDCB dở dang", 2),
    ("tai_san", "property_net", "Bất động sản đầu tư", 2), ("tai_san", "lt_investments", "Đầu tư tài chính dài hạn", 2),
    ("tai_san", "goodwill", "Lợi thế thương mại", 2), ("tai_san", "other_long", "Tài sản dài hạn khác", 2),
    ("tai_san", "total_assets", "Tổng cộng tài sản", 0),
    ("nguon_von", "current_liabilities", "Nợ ngắn hạn", 1),
    ("nguon_von", "st_debt", "Vay và nợ thuê tài chính ngắn hạn", 2), ("nguon_von", "payables_st", "Phải trả người bán ngắn hạn", 2),
    ("nguon_von", "advances_st", "Người mua trả tiền trước ngắn hạn", 2), ("nguon_von", "other_current_liabilities", "Nợ ngắn hạn khác", 2),
    ("nguon_von", "long_liabilities", "Nợ dài hạn", 1),
    ("nguon_von", "lt_debt", "Vay và nợ thuê tài chính dài hạn", 2), ("nguon_von", "other_long_liabilities", "Nợ dài hạn khác", 2),
    ("nguon_von", "equity_all", "Vốn chủ sở hữu (gồm lợi ích cổ đông không kiểm soát)", 1),
    ("nguon_von", "charter_capital", "Vốn góp của chủ sở hữu", 2), ("nguon_von", "share_premium", "Thặng dư vốn cổ phần", 2),
    ("nguon_von", "retained", "LNST chưa phân phối", 2), ("nguon_von", "minority", "Lợi ích cổ đông không kiểm soát", 2),
    ("nguon_von", "other_equity", "Quỹ và vốn chủ khác", 2),
    ("nguon_von", "total_sources", "Tổng cộng nguồn vốn", 0),
)
# a block's last part: the block less its other parts
REST = {"other_current": ("current_assets", ("cash", "st_investments", "receivables", "inventory")),
        "other_long": ("long_assets", ("fixed_assets", "cip", "property_net", "lt_investments", "goodwill")),
        "other_current_liabilities": ("current_liabilities", ("st_debt", "payables_st", "advances_st")),
        "other_long_liabilities": ("long_liabilities", ("lt_debt",)),
        "other_equity": ("equity_all", ("charter_capital", "share_premium", "retained", "minority"))}
_Q1 = Decimal("0.1")


def _d(v) -> Decimal | None:
    try:
        return None if v in (None, "") else Decimal(str(v))
    except ArithmeticError:
        return None


def _sum(*parts: Decimal | None) -> Decimal | None:
    return None if any(p is None for p in parts) else sum(parts, Decimal(0))


def _less(total: Decimal | None, *parts: Decimal | None) -> Decimal | None:
    rest = _sum(*parts)
    return None if total is None or rest is None else total - rest


def year_lines(f: dict) -> dict[str, Decimal | None]:
    """Every line of ROWS for one year end. Non-controlling interests: inside equity from 2015, beside it before; an absent line is none."""
    g = {k: _d(v) for k, v in f.items()}
    out = {k: g.get(k) for k in ("total_assets", "current_assets", "cash", "st_investments", "receivables", "inventory", "property_net",
                                 "lt_investments", "goodwill", "current_liabilities", "st_debt", "payables_st", "advances_st",
                                 "long_liabilities", "lt_debt", "charter_capital", "share_premium", "retained")}
    out["long_assets"] = _less(g.get("total_assets"), g.get("current_assets"))
    out["fixed_assets"] = _sum(g.get("ppe_net"), g.get("ppe_lease_net"), g.get("intangible_net"))
    out["cip"] = g.get("cip") if g.get("cip") is not None else g.get("cip_old")
    outside = g.get("minority_equity_outside") or Decimal(0)
    out["minority"] = (g.get("minority_equity") or Decimal(0)) + outside
    out["equity_all"] = None if g.get("equity") is None else g["equity"] + outside
    out["total_sources"] = _sum(g.get("liabilities"), out["equity_all"])
    for key, (block, parts) in REST.items():
        out[key] = _less(out[block], *(out[p] for p in parts))
    return out


def _int(v: Decimal | None) -> int | None:
    return None if v is None else int(v)


def _pct(a: Decimal | None, b: Decimal | None) -> float | None:
    return None if a is None or b is None or b <= 0 else float((a / b * 100).quantize(_Q1, ROUND_HALF_UP))


def balance_summary(record: dict | None, so_nam: int = 5) -> dict:
    """The latest `so_nam` year ends (oldest first): each line's figure, share of total assets and change on the year before (that year
    read even when not shown); the years whose total assets differ from total sources, with the gap; thieu with the reason."""
    years = {y: r for y, r in ((record or {}).get("years") or {}).items() if str(y).isdigit() and _d((r or {}).get("current_assets")) is not None}
    if not years:
        return {"thieu": True, "ly_do": "Chưa có bảng cân đối năm có tài sản ngắn hạn (ngân hàng, công ty chứng khoán, bảo hiểm dùng mẫu bảng "
                                        "cân đối riêng, chưa dựng bảng rút gọn)."}
    shown = sorted(years, key=int)[-max(1, so_nam):]
    lines = {y: year_lines(years[y]) for y in years}
    rows = []
    for side, key, label, level in ROWS:
        so, share, change, change_pct = [], [], [], []
        for y in shown:
            v, prior = lines[y][key], (lines.get(str(int(y) - 1)) or {}).get(key)
            so.append(_int(v))
            share.append(_pct(v, lines[y]["total_assets"]))
            change.append(_int(v - prior) if v is not None and prior is not None else None)
            change_pct.append(_pct(v - prior, prior) if v is not None and prior is not None and prior > 0 else None)
        rows.append({"ben": side, "khoa": key, "nhan": label, "cap": level, "so": so, "ty_trong": share, "thay_doi": change, "thay_doi_pt": change_pct})
    gaps = []
    for y in shown:
        a, s = lines[y]["total_assets"], lines[y]["total_sources"]
        if a is not None and s is not None and a != s:
            gaps.append({"nam": y, "so": int(a - s)})
    return {"thieu": False, "nam": shown, "don_vi": "đồng", "dong": rows, "lech": gaps, "ghi_chu": NOTE}
