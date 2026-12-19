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
