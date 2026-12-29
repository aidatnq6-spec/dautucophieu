"""Bảng cân đối rút gọn (owner, 21/12/2026; docs/superpowers/specs/2026-12-21-bang-can-doi-rut-gon-design.md): the stored VNDirect
year-end balance sheet in the four blocks of the lesson "Bảng cân đối kế toán" (Đọc BCTC, Long Phan): current assets (vốn lưu động, for
OPEX), long-term assets (công suất, from CAPEX), liabilities (D) and equity (E), each line with its share of total assets and its change
on the year before. A block's "khác" line is what is left of it, only when every part is there; nothing is estimated."""

import re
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
# Banks (owner, 21/12/2026; TT49 layout, VNDirect model 101): no current and long-term split; the earning assets and the money behind them
BANK_NOTE = ("Ngân hàng (mẫu TT49, không chia ngắn hạn và dài hạn): tài sản sinh lãi chính là cho vay khách hàng, chứng khoán và tiền gửi, cho vay "
             "các tổ chức tín dụng khác; nguồn chính là tiền gửi của khách hàng, vốn liên ngân hàng, giấy tờ có giá và vốn chủ.")
BANK_ROWS = (
    ("tai_san", "bank_cash", "Tiền mặt, vàng bạc, đá quý", 2), ("tai_san", "sbv_deposits", "Tiền gửi tại NHNN", 2),
    ("tai_san", "interbank_assets", "Tiền gửi và cho vay các TCTD khác", 2),
    ("tai_san", "securities", "Chứng khoán kinh doanh và đầu tư", 2), ("tai_san", "loans_net", "Cho vay khách hàng (sau dự phòng)", 2),
    ("tai_san", "bank_long", "Góp vốn đầu tư dài hạn, TSCĐ, BĐS đầu tư", 2), ("tai_san", "bank_other_all", "Tài sản khác", 2),
    ("tai_san", "total_assets", "Tổng cộng tài sản", 0),
    ("nguon_von", "liabilities", "Nợ phải trả", 1),
    ("nguon_von", "gov_sbv_debt", "Nợ Chính phủ và NHNN", 2), ("nguon_von", "interbank_liabilities", "Tiền gửi và vay các TCTD khác", 2),
    ("nguon_von", "customer_deposits", "Tiền gửi của khách hàng", 2), ("nguon_von", "valuable_papers", "Phát hành giấy tờ có giá", 2),
    ("nguon_von", "bank_other_liab_all", "Nợ khác", 2),
    ("nguon_von", "equity_all", "Vốn chủ sở hữu (gồm lợi ích cổ đông không kiểm soát)", 1),
    ("nguon_von", "charter_capital", "Vốn góp của chủ sở hữu", 2), ("nguon_von", "share_premium", "Thặng dư vốn cổ phần", 2),
    ("nguon_von", "bank_funds", "Các quỹ", 2), ("nguon_von", "retained", "LNST chưa phân phối", 2),
    ("nguon_von", "minority", "Lợi ích cổ đông không kiểm soát", 2), ("nguon_von", "other_equity", "Vốn chủ khác", 2),
    ("nguon_von", "total_sources", "Tổng cộng nguồn vốn", 0),
)
BANK_REST = {"bank_other_all": ("total_assets", ("bank_cash", "sbv_deposits", "interbank_assets", "securities", "loans_net", "bank_long")),
             "bank_other_liab_all": ("liabilities", ("gov_sbv_debt", "interbank_liabilities", "customer_deposits", "valuable_papers")),
             "other_equity": ("equity_all", ("charter_capital", "share_premium", "bank_funds", "retained", "minority"))}
# Securities firms (owner, 21/12/2026; TT334, VNDirect model 89): the financial assets by how they are measured, the loans to clients,
# the borrowing behind them; retained profit split into realised and not yet realised (the revaluation of FVTPL)
SEC_NOTE = ("Công ty chứng khoán (mẫu TT334): tài sản chủ yếu là tài sản tài chính (FVTPL theo giá thị trường, HTM, AFS) và cho vay ký quỹ, ứng "
            "trước, tài trợ phần lớn bằng vay ngắn hạn; lợi nhuận chưa thực hiện là phần đánh giá lại FVTPL chưa bán.")
SEC_ROWS = (
    ("tai_san", "current_assets", "Tài sản ngắn hạn", 1),
    ("tai_san", "cash", "Tiền và tương đương tiền", 2), ("tai_san", "fvtpl", "Tài sản tài chính FVTPL (VNDirect ghi Đầu tư ngắn hạn)", 2),
    ("tai_san", "htm", "Đầu tư giữ đến ngày đáo hạn (HTM)", 2), ("tai_san", "sec_loans", "Cho vay (ký quỹ, ứng trước)", 2),
    ("tai_san", "afs", "Tài sản tài chính sẵn sàng để bán (AFS)", 2), ("tai_san", "receivables", "Phải thu ngắn hạn", 2),
    ("tai_san", "sec_other_current", "Tài sản ngắn hạn khác (gồm dự phòng)", 2),
    ("tai_san", "long_assets", "Tài sản dài hạn", 1),
    ("tai_san", "lt_investments", "Đầu tư tài chính dài hạn", 2), ("tai_san", "sec_other_long", "Tài sản dài hạn khác", 2),
    ("tai_san", "total_assets", "Tổng cộng tài sản", 0),
    ("nguon_von", "current_liabilities", "Nợ ngắn hạn", 1),
    ("nguon_von", "st_debt", "Vay ngắn hạn", 2), ("nguon_von", "sec_trade_payables", "Phải trả hoạt động giao dịch chứng khoán", 2),
    ("nguon_von", "sec_other_current_liabilities", "Nợ ngắn hạn khác", 2),
    ("nguon_von", "long_liabilities", "Nợ dài hạn", 1),
    ("nguon_von", "lt_debt", "Vay dài hạn", 2), ("nguon_von", "sec_other_long_liabilities", "Nợ dài hạn khác", 2),
    ("nguon_von", "equity_all", "Vốn chủ sở hữu (gồm lợi ích cổ đông không kiểm soát)", 1),
    ("nguon_von", "charter_capital", "Vốn góp của chủ sở hữu", 2), ("nguon_von", "share_premium", "Thặng dư vốn cổ phần", 2),
    ("nguon_von", "realized_profit", "LNST đã thực hiện", 2), ("nguon_von", "unrealized_profit", "LNST chưa thực hiện", 2),
    ("nguon_von", "minority", "Lợi ích cổ đông không kiểm soát", 2), ("nguon_von", "sec_other_equity", "Quỹ và vốn chủ khác", 2),
    ("nguon_von", "total_sources", "Tổng cộng nguồn vốn", 0),
)
SEC_REST = {"sec_other_current": ("current_assets", ("cash", "fvtpl", "htm", "sec_loans", "afs", "receivables")),
            "sec_other_long": ("long_assets", ("lt_investments",)),
            "sec_other_current_liabilities": ("current_liabilities", ("st_debt", "sec_trade_payables")),
            "sec_other_long_liabilities": ("long_liabilities", ("lt_debt",)),
            "sec_other_equity": ("equity_all", ("charter_capital", "share_premium", "realized_profit", "unrealized_profit", "minority"))}
_Q1 = Decimal("0.1")
# Thông tư 99 (owner, 29/12/2026): from 2026 the source no longer splits out goodwill, which sits in the other long-term assets
GOODWILL_IN_OTHER_SINCE = 2026
GOODWILL_NOTE = (" Từ 2026 (Thông tư 99) VNDirect không tách riêng lợi thế thương mại: số đó nằm trong Tài sản dài hạn khác, và thay đổi so với năm "
                 "trước đã cộng lợi thế thương mại của năm trước vào cùng dòng.")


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


def year_lines(f: dict, year: str | None = None) -> dict[str, Decimal | None]:
    """Every line of ROWS for one year end. Non-controlling interests: inside equity from 2015, beside it before; an absent line is none.
    From 2026 the other long-term assets hold the goodwill the source does not split out."""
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
    folded = out["goodwill"] is None and year is not None and int(year) >= GOODWILL_IN_OTHER_SINCE
    for key, (block, parts) in REST.items():
        out[key] = _less(out[block], *(out[p] for p in parts if not (folded and p == "goodwill")))
    return out


def _holds_goodwill(lines: dict) -> bool:
    return "goodwill" in lines and lines["goodwill"] is None and lines["other_long"] is not None


def _like(now: dict, then: dict) -> dict:
    """The year before on this year's lines: its goodwill added to its other long-term assets when this year's holds goodwill."""
    if not _holds_goodwill(now) or then.get("goodwill") is None:
        return then
    return {**then, "goodwill": None, "other_long": _sum(then["other_long"], then["goodwill"])}


def bank_year_lines(f: dict, year: str | None = None) -> dict[str, Decimal | None]:
    """Every line of BANK_ROWS for one year end of a bank."""
    g = {k: _d(v) for k, v in f.items()}
    out = {k: g.get(k) for k in ("total_assets", "bank_cash", "sbv_deposits", "interbank_assets", "loans_net", "liabilities", "gov_sbv_debt",
                                 "interbank_liabilities", "customer_deposits", "valuable_papers", "charter_capital", "share_premium",
                                 "bank_funds", "retained")}
    out["securities"] = _sum(g.get("trading_securities"), g.get("investment_securities"))
    out["bank_long"] = _sum(g.get("bank_lt_investments"), g.get("bank_fixed_assets"), g.get("bank_property"))
    outside = g.get("minority_equity_outside") or Decimal(0)
    out["minority"] = (g.get("minority_equity") or Decimal(0)) + outside
    out["equity_all"] = None if g.get("equity") is None else g["equity"] + outside
    out["total_sources"] = _sum(g.get("liabilities"), out["equity_all"])
    for key, (block, parts) in BANK_REST.items():
        out[key] = _less(out[block], *(out[p] for p in parts))
    return out


def sec_year_lines(f: dict, year: str | None = None) -> dict[str, Decimal | None]:
    """Every line of SEC_ROWS for one year end of a securities firm."""
    g = {k: _d(v) for k, v in f.items()}
    out = {k: g.get(k) for k in ("total_assets", "current_assets", "cash", "fvtpl", "htm", "sec_loans", "afs", "receivables", "lt_investments",
                                 "liabilities", "current_liabilities", "st_debt", "sec_trade_payables", "long_liabilities", "lt_debt",
                                 "charter_capital", "share_premium", "realized_profit", "unrealized_profit")}
    out["long_assets"] = _less(g.get("total_assets"), g.get("current_assets"))
    outside = g.get("minority_equity_outside") or Decimal(0)
    out["minority"] = (g.get("minority_equity") or Decimal(0)) + outside
    out["equity_all"] = None if g.get("equity") is None else g["equity"] + outside
    out["total_sources"] = _sum(g.get("liabilities"), out["equity_all"])
    for key, (block, parts) in SEC_REST.items():
        out[key] = _less(out[block], *(out[p] for p in parts))
    return out


def _layout(record: dict | None) -> dict:
    """The rows, the year reader and the parts of the record's layout: a bank's (kind "bank") or the general one."""
    if (record or {}).get("kind") == "bank":
        return {"rows": BANK_ROWS, "lines": bank_year_lines, "needs": "customer_deposits", "note": BANK_NOTE, "parts": BANK_PARTS,
                "summary": BANK_SUMMARY, "uses_note": BANK_USES_NOTE}
    if (record or {}).get("kind") == "securities":
        return {"rows": SEC_ROWS, "lines": sec_year_lines, "needs": "sec_loans", "note": SEC_NOTE, "parts": SEC_PARTS,
                "summary": SEC_SUMMARY, "uses_note": SEC_USES_NOTE}
    return {"rows": ROWS, "lines": year_lines, "needs": "current_assets", "note": NOTE, "parts": PARTS, "summary": SUMMARY, "uses_note": USES_NOTE}


def _years(record: dict | None, needs: str) -> dict:
    return {y: r for y, r in ((record or {}).get("years") or {}).items() if str(y).isdigit() and _d((r or {}).get(needs)) is not None}


def _int(v: Decimal | None) -> int | None:
    return None if v is None else int(v)


def _pct(a: Decimal | None, b: Decimal | None) -> float | None:
    return None if a is None or b is None or b <= 0 else float((a / b * 100).quantize(_Q1, ROUND_HALF_UP))


def balance_summary(record: dict | None, so_nam: int = 5) -> dict:
    """The latest `so_nam` year ends (oldest first): each line's figure, share of total assets and change on the year before (that year
    read even when not shown); the years whose total assets differ from total sources, with the gap; thieu with the reason."""
    layout = _layout(record)
    years = _years(record, layout["needs"])
    if not years:
        if layout["rows"] is BANK_ROWS:
            return {"thieu": True, "ly_do": "Chưa có bảng cân đối năm của ngân hàng có tiền gửi khách hàng (có sau lượt cập nhật báo cáo tới)."}
        if layout["rows"] is SEC_ROWS:
            return {"thieu": True, "ly_do": "Chưa có bảng cân đối năm của công ty chứng khoán có các khoản cho vay (có sau lượt cập nhật báo cáo tới)."}
        return {"thieu": True, "ly_do": "Chưa có bảng cân đối năm có tài sản ngắn hạn (công ty bảo hiểm dùng mẫu bảng cân đối riêng, chưa dựng "
                                        "bảng rút gọn)."}
    shown = sorted(years, key=int)[-max(1, so_nam):]
    lines = {y: layout["lines"](years[y], y) for y in years}
    folded = [y for y in shown if _holds_goodwill(lines[y])]
    rows = []
    for side, key, label, level in layout["rows"]:
        so, share, change, change_pct = [], [], [], []
        for y in shown:
            v, prior = lines[y][key], _like(lines[y], lines.get(str(int(y) - 1)) or {}).get(key)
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
    return {"thieu": False, "mau": {BANK_ROWS: "ngan_hang", SEC_ROWS: "chung_khoan"}.get(layout["rows"], "chung"), "nam": shown, "don_vi": "đồng", "dong": rows,
            "lech": gaps, "gop_loi_the": folded, "ghi_chu": layout["note"] + (GOODWILL_NOTE if folded else "")}


# Nguồn và sử dụng vốn (owner, 21/12/2026, bước 2): each part of ROWS and the kind of money it is
PARTS = {"cash": "von_luu_dong", "st_investments": "von_luu_dong", "receivables": "von_luu_dong", "inventory": "von_luu_dong",
         "other_current": "von_luu_dong", "fixed_assets": "cong_suat", "cip": "cong_suat", "property_net": "cong_suat",
         "lt_investments": "cong_suat", "goodwill": "cong_suat", "other_long": "cong_suat",
         "st_debt": "no_vay", "lt_debt": "no_vay", "payables_st": "chiem_dung", "advances_st": "chiem_dung",
         "other_current_liabilities": "no_khac", "other_long_liabilities": "no_khac", "charter_capital": "gop_von", "share_premium": "gop_von",
         "retained": "loi_nhuan_giu_lai", "minority": "von_chu_khac", "other_equity": "von_chu_khac"}
# (key, label, what it is: dung where money went, tai_tro where it came from, its lines)
SUMMARY = (("von_luu_dong", "vốn lưu động", "dung", ("current_assets",)), ("cong_suat", "tài sản dài hạn", "dung", ("long_assets",)),
           ("no_vay", "nợ vay", "tai_tro", ("st_debt", "lt_debt")),
           ("chiem_dung", "chiếm dụng (phải trả người bán, người mua trả trước)", "tai_tro", ("payables_st", "advances_st")),
           ("loi_nhuan_giu_lai", "lợi nhuận giữ lại", "tai_tro", ("retained",)),
           ("gop_von", "góp vốn và thặng dư", "tai_tro", ("charter_capital", "share_premium")))
BANK_PARTS = {"bank_cash": "thanh_khoan", "sbv_deposits": "thanh_khoan", "interbank_assets": "thanh_khoan", "securities": "chung_khoan",
              "loans_net": "cho_vay", "bank_long": "tai_san_khac", "bank_other_all": "tai_san_khac", "gov_sbv_debt": "lien_ngan_hang",
              "interbank_liabilities": "lien_ngan_hang", "customer_deposits": "tien_gui", "valuable_papers": "giay_to_co_gia",
              "bank_other_liab_all": "no_khac", "charter_capital": "gop_von", "share_premium": "gop_von", "bank_funds": "loi_nhuan_giu_lai",
              "retained": "loi_nhuan_giu_lai", "minority": "von_chu_khac", "other_equity": "von_chu_khac"}
BANK_SUMMARY = (("cho_vay", "cho vay khách hàng", "dung", ("loans_net",)), ("chung_khoan", "chứng khoán", "dung", ("securities",)),
                ("tien_gui", "tiền gửi khách hàng", "tai_tro", ("customer_deposits",)),
                ("lien_ngan_hang", "tiền gửi và vay của NHNN, TCTD khác", "tai_tro", ("gov_sbv_debt", "interbank_liabilities")),
                ("giay_to_co_gia", "giấy tờ có giá", "tai_tro", ("valuable_papers",)),
                # các quỹ of a bank (dự trữ bổ sung vốn, dự phòng tài chính, đầu tư phát triển) are set aside from its profit (owner, 22/12/2026)
                ("loi_nhuan_giu_lai", "lợi nhuận giữ lại (gồm các quỹ)", "tai_tro", ("bank_funds", "retained")),
                ("gop_von", "góp vốn và thặng dư", "tai_tro", ("charter_capital", "share_premium")))
USES_NOTE = ("Tài sản tăng hay nợ giảm là dùng tiền; tài sản giảm, nợ hay vốn chủ tăng là nguồn tiền; hai bên bằng nhau khi bảng cân đối cân. "
             "Thay đổi số dư cuối năm, không phải dòng tiền: TSCĐ tăng là sau khấu hao; cổ tức bằng cổ phiếu chỉ chuyển LNST chưa phân phối "
             "sang vốn góp. Phải trả người bán dài hạn nằm trong Nợ dài hạn khác.")
SEC_PARTS = {"cash": "thanh_khoan", "fvtpl": "tai_san_tai_chinh", "htm": "tai_san_tai_chinh", "afs": "tai_san_tai_chinh",
             "sec_loans": "cho_vay", "receivables": "tai_san_khac", "sec_other_current": "tai_san_khac", "lt_investments": "tai_san_khac",
             "sec_other_long": "tai_san_khac", "st_debt": "no_vay", "lt_debt": "no_vay", "sec_trade_payables": "no_khac",
             "sec_other_current_liabilities": "no_khac", "sec_other_long_liabilities": "no_khac", "charter_capital": "gop_von",
             "share_premium": "gop_von", "realized_profit": "loi_nhuan_giu_lai", "unrealized_profit": "loi_nhuan_giu_lai",
             "minority": "von_chu_khac", "sec_other_equity": "von_chu_khac"}
SEC_SUMMARY = (("tai_san_tai_chinh", "tài sản tài chính (FVTPL, HTM, AFS)", "dung", ("fvtpl", "htm", "afs")),
               ("cho_vay", "cho vay ký quỹ, ứng trước", "dung", ("sec_loans",)),
               ("no_vay", "nợ vay", "tai_tro", ("st_debt", "lt_debt")),
               ("loi_nhuan_giu_lai", "lợi nhuận giữ lại (đã và chưa thực hiện)", "tai_tro", ("realized_profit", "unrealized_profit")),
               ("gop_von", "góp vốn và thặng dư", "tai_tro", ("charter_capital", "share_premium")))
SEC_USES_NOTE = ("Tài sản tăng hay nợ giảm là dùng tiền; tài sản giảm, nợ hay vốn chủ tăng là nguồn tiền; hai bên bằng nhau khi bảng cân đối cân. "
                 "Thay đổi số dư cuối năm, không phải dòng tiền: FVTPL đổi cả vì giá thị trường (phần chưa thực hiện ở vốn chủ), không chỉ vì mua bán.")
BANK_USES_NOTE = ("Tài sản tăng hay nợ giảm là dùng tiền; tài sản giảm, nợ hay vốn chủ tăng là nguồn tiền; hai bên bằng nhau khi bảng cân đối cân. "
                  "Thay đổi số dư cuối năm, không phải dòng tiền: cho vay khách hàng là sau dự phòng; cổ tức bằng cổ phiếu chỉ chuyển LNST chưa "
                  "phân phối sang vốn góp. Lợi nhuận giữ lại ở phần tóm tắt gồm các quỹ (trích từ lợi nhuận).")


_FROM_EQUITY = re.compile(r"cổ tức bằng cổ phiếu|thưởng cổ phiếu|cổ phiếu thưởng", re.I)
MATCH = Decimal("0.01")  # vốn góp up by the events' ratio within 1% (treasury shares, odd lots)


def _billions(value) -> str:
    return f"{int(round(Decimal(value) / 10**9)):,}".replace(",", ".")


def _shares_from_equity(events: list[dict] | None, y: str, now: dict, then: dict, funds_in_profit: bool = False) -> dict | None:
    """Stock dividends and bonus shares of year y (VNDirect corporate events, ex-right date in the year), owner 22/12/2026: when vốn góp rose
    by their ratio, the rise is equity moved into shares, not a contribution; otherwise left as it is and said why."""
    found = [e for e in events or [] if isinstance(e, dict) and e.get("kind") == "issue" and _FROM_EQUITY.search(e.get("title") or "")
             and e.get("ratio") and str(e.get("exright") or e.get("key_date") or "")[:4] == y]
    if not found:
        return None
    found.sort(key=lambda e: e.get("exright") or e.get("key_date"))
    listed = [{"ten": e["title"], "ngay": e.get("exright") or e.get("key_date"), "ty_le": e["ratio"]} for e in found]
    base, rise_now = then.get("charter_capital"), now.get("charter_capital")
    if base is None or rise_now is None or base <= 0:
        return {"so": None, "co_tuc": None, "thuong": None, "thuong_tu": None, "khop": False, "su_kien": listed,
                "ghi_chu": "Thiếu vốn góp của một trong hai năm: không tách cổ phiếu từ vốn chủ."}
    # issues of one day are on the same base (a 30% dividend and a 31.5% bonus: 61.5%); days apart, the later one on the grown base
    shares, parts = base, {True: Decimal(0), False: Decimal(0)}  # True: cổ tức, False: thưởng
    for day in sorted({e["ngay"] for e in listed}):
        grown = Decimal(0)
        for e in (e for e in found if (e.get("exright") or e.get("key_date")) == day):
            part = shares * Decimal(str(e["ratio"]))
            parts["cổ tức" in e["title"].lower()] += part
            grown += part
        shares += grown
    expected, rise = shares - base, rise_now - base
    empty = {"so": None, "co_tuc": None, "thuong": None, "thuong_tu": None, "khop": False, "su_kien": listed}
    if abs(rise / expected - 1) > MATCH:
        return {**empty, "ghi_chu": f"Vốn góp tăng {_billions(rise)} tỷ, khác tỷ lệ {float(expected / base * 100):.4g}% của cổ tức, thưởng bằng cổ phiếu "
                                    "trong năm (cùng năm có đợt phát hành khác hoặc đợt chưa ghi vào vốn góp): giữ nguyên, không tách."}
    dividend = int(rise * parts[True] / expected)  # the real rise, split by each issue's share of what the ratios give
    bonus = int(rise) - dividend
    from_premium = bonus > 0 and then.get("share_premium") is not None and now.get("share_premium") is not None and \
        then["share_premium"] - now["share_premium"] >= bonus * (1 - MATCH)
    said = []
    if dividend:
        said.append(f"cổ tức bằng cổ phiếu {_billions(dividend)} tỷ (chuyển từ LNST, không phải tiền góp mới: tính lại vào lợi nhuận giữ lại)")
    if bonus:
        said.append(f"thưởng cổ phiếu {_billions(bonus)} tỷ " + ("(từ thặng dư vốn: chuyển trong cùng nhóm góp vốn và thặng dư, không đổi)" if from_premium
                                                                else "(từ quỹ hoặc LNST, BCTC không tách nguồn: không tính là góp vốn"
                                                                + (", tính lại vào lợi nhuận giữ lại)" if funds_in_profit else ")")))
    return {**empty, "so": int(rise), "co_tuc": dividend, "thuong": bonus, "thuong_tu": ("thang_du" if from_premium else "quy") if bonus else None,
            "khop": True, "ghi_chu": f"Vốn góp tăng {_billions(rise)} tỷ là " + " và ".join(said) + "."}


def uses_note(record: dict | None) -> str:
    return _layout(record)["uses_note"]


def sources_uses(record: dict | None, so_nam: int = 3, events: list[dict] | None = None) -> list[dict]:
    """For each of the latest `so_nam` years with the year before: the change of every part, as a use (an asset up, a liability or
    equity down) or a source (the other way round), largest first, with its share of its side; the totals only when no part is missing."""
    layout = _layout(record)
    years = _years(record, layout["needs"])
    labels = {key: (side, label) for side, key, label, _ in layout["rows"]}
    out = []
    for y in sorted(years, key=int)[-max(1, so_nam):]:
        before = str(int(y) - 1)
        if before not in years:
            continue
        now = layout["lines"](years[y], y)
        then = _like(now, layout["lines"](years[before], before))
        uses, sources, missing = [], [], []
        for key, kind in layout["parts"].items():
            side, label = labels[key]
            if _holds_goodwill(now) and key in ("goodwill", "other_long"):
                if key == "goodwill":
                    continue  # in the other long-term assets of both years
                label += " (gồm lợi thế thương mại)"
            if now[key] is None or then[key] is None:
                missing.append(label)
                continue
            change = now[key] - then[key]
            if change == 0:
                continue
            asset = side == "tai_san"
            use = (change > 0) == asset
            (uses if use else sources).append({"khoa": key, "nhom": kind, "nhan": f"{'Tăng' if change > 0 else 'Giảm'} {label}", "so": int(abs(change))})
        total_uses = None if missing else sum(i["so"] for i in uses)
        total_sources = None if missing else sum(i["so"] for i in sources)
        for side in (uses, sources):
            side.sort(key=lambda i: -i["so"])
            whole = sum(i["so"] for i in side)
            for i in side:
                i["ty_trong"] = _pct(Decimal(i["so"]), Decimal(whole)) if whole else None
        summary = {}
        for name, _, _, keys in layout["summary"]:
            parts = [(now[k], then[k]) for k in keys]
            summary[name] = None if any(a is None or b is None for a, b in parts) else int(sum(a - b for a, b in parts))
        moved = _shares_from_equity(events, y, now, then, funds_in_profit=layout["rows"] is BANK_ROWS)
        if moved and moved["khop"] and summary.get("gop_von") is not None:
            summary["gop_von"] -= moved["co_tuc"] + (moved["thuong"] if moved["thuong_tu"] == "quy" else 0)
            if summary.get("loi_nhuan_giu_lai") is not None:  # a bank's funds are in it, so bonus shares from them go back too
                funds = moved["thuong_tu"] == "quy" and layout["rows"] is BANK_ROWS
                summary["loi_nhuan_giu_lai"] += moved["co_tuc"] + (moved["thuong"] if funds else 0)
        out.append({"nam": y, "so_voi": before, "su_dung": uses, "nguon": sources, "tong_su_dung": total_uses, "tong_nguon": total_sources,
                    "thieu": missing, "tong_hop": summary, "tong_hop_nhan": [[k, n, g] for k, n, g, _ in layout["summary"]],
                    "co_phieu_tu_von_chu": moved})
    return out
