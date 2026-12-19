"""Nguyên tắc vàng (MAI buổi 1, owner 19/12/2026): real GDP growth should beat inflation, or real income erodes. Year by year from the
World Bank's real GDP growth and the average of its twelve monthly year-on-year CPI figures; a year without both, or short of twelve
months, is left out (the current year is shown apart, with its month count). Pure: the figures come in.
"""

from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

NOTE = ("Nguyên tắc vàng (bài MAI buổi 1): tăng trưởng GDP thực phải cao hơn lạm phát CPI thì thu nhập thực mới tăng; năm CPI không thấp hơn "
        "GDP gắn nhãn thu nhập thực bị bào mòn. GDP thực theo năm của World Bank; CPI năm là bình quân 12 tháng CPI so cùng kỳ của World Bank "
        "(lệch số bình quân chính thức của Cục Thống kê khoảng 0,1 điểm). Năm chưa đủ 12 tháng không xếp loại.")


def _d(v) -> Decimal | None:
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _q(d: Decimal) -> str:
    s = format(d.quantize(Decimal("0.01"), ROUND_HALF_UP).normalize(), "f")
    return "0" if s in ("-0", "0") else s


def golden_rule(gdp_years: list[dict], cpi_monthly: list[tuple[date, str]]) -> dict:
    months: dict[int, list[Decimal]] = defaultdict(list)
    for day, value in cpi_monthly:
        if (v := _d(value)) is not None:
            months[day.year].append(v)
    gdp = {int(y["year"]): _d(y.get("value")) for y in gdp_years if _d(y.get("value")) is not None}
    rows = []
    for year in sorted(gdp):
        if len(months.get(year, [])) < 12:
            continue
        cpi = sum(months[year]) / len(months[year])
        rows.append({"nam": year, "gdp": _q(gdp[year]), "cpi": _q(cpi), "chenh": _q(gdp[year] - cpi), "bao_mon": cpi >= gdp[year]})
    last = max(months) if months else None
    partial = ({"nam": last, "so_thang": len(months[last]), "cpi": _q(sum(months[last]) / len(months[last]))}
               if last is not None and len(months[last]) < 12 else None)
    eroded = [r["nam"] for r in rows if r["bao_mon"]]
    return {"nam": rows, "so_nam": len(rows), "so_nam_bao_mon": len(eroded), "nam_bao_mon": eroded, "nam_chua_du": partial,
            "ly_do": None if rows else "Chưa có năm nào đủ cả GDP và 12 tháng CPI trong kho", "luu_y": NOTE}


def _latest_target(targets: list[dict], kind: str, year: int | None = None) -> dict | None:
    rows = [t for t in targets if t.get("indicator") == kind and (year is None or t.get("year") == year)]
    return max(rows, key=lambda t: (t["year"], t.get("published") or "")) if rows else None


def target_row(targets: list[dict], cpi_avg_ytd: list[tuple[date, str]]) -> dict | None:
    """Dòng chỉ tiêu (owner 19/12/2026): the latest year with a GDP target the owner typed, against that year's inflation target and
    Cục Thống kê's year-to-date average CPI. Targets, not results: never counted among the years. None without a GDP target."""
    gdp = _latest_target(targets, "gdp_target")
    if gdp is None:
        return None
    year, g = gdp["year"], Decimal(gdp["value"])
    cpi = _latest_target(targets, "cpi_target", year)
    avg = max((p for p in cpi_avg_ytd if p[0].year == year), default=None)
    missing = ([] if cpi else [f"Chưa nhập chỉ tiêu lạm phát năm {year}"]) + ([] if avg else [f"{'chưa' if cpi is None else 'Chưa'} có CPI bình quân năm {year} của Cục Thống kê"])
    gap_target = g - Decimal(cpi["value"]) if cpi else None
    gap_actual = g - Decimal(avg[1]) if avg else None
    return {"nam": year, "gdp_chi_tieu": gdp["value"], "cpi_chi_tieu": cpi["value"] if cpi else None,
            "chenh_chi_tieu": _q(gap_target) if gap_target is not None else None,
            "bao_mon_chi_tieu": gap_target <= 0 if gap_target is not None else None,
            "cpi_binh_quan": avg[1] if avg else None, "so_thang": avg[0].month if avg else None,
            "chenh_thuc_te": _q(gap_actual) if gap_actual is not None else None,
            "bao_mon_thuc_te": gap_actual <= 0 if gap_actual is not None else None,
            "nguon_gdp": gdp["source_name"], "nguon_cpi": cpi["source_name"] if cpi else None,
            "ly_do": "; ".join(missing) if missing else None}
