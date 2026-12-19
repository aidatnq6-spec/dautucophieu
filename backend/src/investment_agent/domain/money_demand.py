"""Tín dụng, tiền mặt và thước đo Fisher (MAI buổi 3, owner 19/12/2026). Credit growth against M2 growth, both since the last year end, with a
warning once credit is ahead by the owner's 3 points; cash's share of M2; and the lesson's %ΔM2 = target CPI + real GDP growth with the targets
the owner typed. The Fisher label (±3 points) needs a year-on-year M2 figure: a year-to-date one is shown beside the reference, never
spread over the months. Descriptive, pure: no I/O, no recommendation."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from investment_agent.domain.golden_rule import latest_target
from investment_agent.domain.monetary_transmission import direction, m2_growth, plain

CREDIT_GAP = Decimal("3")  # owner 19/12/2026: credit ahead of M2 by this many points warns
FISHER_BAND = Decimal("3")  # owner 19/12/2026: M2 this many points from the reference is "far"
ROWS = 13
NOTE_CREDIT = ("Tín dụng và M2 đều là mức tăng so với cuối năm trước theo NHNN. Tín dụng chạy nhanh hơn M2 nghĩa là cho vay tăng nhanh hơn lượng tiền "
               "trong nền kinh tế. Tiền mặt chiếm tỷ lệ thấp hơn trong M2 thì số nhân tiền cao hơn, các yếu tố khác không đổi.")
NOTE_FISHER = ("Theo bài MAI buổi 3: M2 cần tăng mỗi năm ≈ chỉ tiêu lạm phát + chỉ tiêu tăng trưởng GDP thực, giả định vòng quay tiền không đổi. "
               "M2 vượt xa mức này thì tiền dư dễ đẩy lạm phát hoặc giá tài sản. Chỉ tiêu do bạn nhập; chỉ mô tả, không khuyến nghị.")


def credit_and_cash(credit: list[tuple[date, str]], m2: list[tuple[date, str]], cash: list[tuple[date, str]]) -> dict:
    """One row a month (credit and M2 since the last year end, their gap, cash in M2), then the latest of each."""
    credit_at, cash_at = dict(sorted(credit)), dict(sorted(cash))
    rows = []
    for d in sorted(credit_at.keys() | cash_at.keys())[-ROWS:]:
        grow = m2_growth([p for p in m2 if p[0] <= d])
        money = grow.get("tang_so_cuoi_nam") if grow.get("thang") == d.isoformat() else None
        lent = credit_at.get(d)
        rows.append({"thang": d.isoformat(), "tin_dung": lent, "m2": money,
                     "chenh": plain(Decimal(lent) - Decimal(money)) if lent is not None and money is not None else None, "tien_mat": cash_at.get(d)})
    return {"cac_thang": rows, "tin_dung": _credit(credit_at, rows), "tien_mat": _cash(cash_at), "nguong": plain(CREDIT_GAP), "luu_y": NOTE_CREDIT}


def _year_before(points: dict[date, str], d: date) -> str | None:
    return next((v for k, v in points.items() if (k.year, k.month) == (d.year - 1, d.month)), None)


def _credit(points: dict[date, str], rows: list[dict]) -> dict:
    if not points:
        return {"ly_do": "Chưa có tăng trưởng tín dụng trong kho"}
    d = max(points)
    both = next((r for r in reversed(rows) if r["chenh"] is not None), None)
    warn = None
    if both and Decimal(both["chenh"]) >= CREDIT_GAP:
        gap = both["chenh"].replace(".", ",")
        warn = (f"Đến tháng {both['thang'][5:7]}/{both['thang'][:4]} tín dụng tăng nhanh hơn M2 {gap} điểm % so với cuối năm trước "
                f"(ngưỡng {plain(CREDIT_GAP)} điểm)")
    return {"thang": d.isoformat(), "tang_so_cuoi_nam": points[d], "cung_thang_nam_truoc": _year_before(points, d),
            "so_sanh": {k: both[k] for k in ("thang", "tin_dung", "m2", "chenh")} if both else None, "canh_bao": warn,
            "ly_do_so_sanh": None if both else "Chưa có tháng nào có cả tín dụng và M2 so với cuối năm trước"}


def _cash(points: dict[date, str]) -> dict:
    if not points:
        return {"ly_do": "Chưa có tỷ lệ tiền mặt trên M2 trong kho"}
    d = max(points)
    earlier = max((k for k in points if k < d), default=None)
    change = Decimal(points[d]) - Decimal(points[earlier]) if earlier else None
    return {"thang": d.isoformat(), "ty_le": points[d], "thang_truoc": earlier.isoformat() if earlier else None,
            "truoc": points[earlier] if earlier else None, "thay_doi": plain(change) if change is not None else None,
            "huong": direction(change) if change is not None else None, "cung_ky": _year_before(points, d)}


def fisher(m2: list[tuple[date, str]], targets: list[dict]) -> dict:
    """M2's growth against the GDP target plus the inflation target of the same year, each the latest published."""
    grow = m2_growth(m2)
    if "ly_do" in grow:
        return {"ly_do": grow["ly_do"]}
    month = date.fromisoformat(grow["thang"])
    gdp, cpi = (latest_target(targets, kind, month.year) for kind in ("gdp_target", "cpi_target"))
    missing = [name for t, name in ((gdp, "GDP"), (cpi, "lạm phát")) if t is None]
    if missing:
        text = "; ".join(f"chưa nhập chỉ tiêu {name} năm {month.year}" for name in missing)
        return {"ly_do": text[0].upper() + text[1:]}
    need = Decimal(gdp["value"]) + Decimal(cpi["value"])
    yoy, gap, label, reason = grow["tang_so_cung_ky"], None, None, None
    if yoy is None:
        reason = f"M2 {month.month} tháng không so thẳng được với mức cả năm. {grow['ly_do_cung_ky']}"
    else:
        gap = Decimal(yoy) - need
        label = "vượt xa" if gap >= FISHER_BAND else "thấp hơn xa" if gap <= -FISHER_BAND else "gần mức tham chiếu"
    return {"nam": month.year, "gdp_chi_tieu": gdp["value"], "cpi_chi_tieu": cpi["value"], "nguon_gdp": gdp["source_name"],
            "nguon_cpi": cpi["source_name"], "muc_tham_chieu": plain(need), "thang": grow["thang"], "so_thang": month.month,
            "tang_so_cuoi_nam": grow["tang_so_cuoi_nam"], "tang_so_cung_ky": yoy, "chenh": plain(gap) if gap is not None else None, "nhan": label,
            "ly_do_nhan": reason, "nguong": plain(FISHER_BAND), "luu_y": NOTE_FISHER}
