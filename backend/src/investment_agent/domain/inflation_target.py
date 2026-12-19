"""CPI bình quân so với chỉ tiêu (MAI buổi 1, owner 19/12/2026): Cục Thống kê's own year-to-date average CPI (vn_cpi_avg_ytd) and core
inflation (vn_core_cpi_avg_ytd), never computed from the months, against the inflation target the owner types with its source
(vn-gdp-forecasts.json, indicator cpi_target). A year without a target gets no verdict. Pure: no I/O."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

NOTE = ("CPI bình quân và lạm phát cơ bản là số Cục Thống kê công bố trong bài Chỉ số giá tiêu dùng hằng tháng (tháng 12 là bình quân cả năm), "
        "không tự tính từ các tháng. Chỉ tiêu do bạn nhập kèm nguồn; năm chưa có chỉ tiêu thì không so.")


def _plain(value: Decimal) -> str:
    return format(value.normalize(), "f") if value else "0"


def inflation_vs_target(avg: list[tuple[date, str]], core: list[tuple[date, str]], targets: list[dict]) -> dict:
    latest: dict[int, tuple[date, str]] = {}
    for d, v in sorted(avg):
        latest[d.year] = (d, v)
    core_on = dict(core)
    chosen: dict[int, dict] = {}
    for t in sorted((t for t in targets if t.get("indicator") == "cpi_target"), key=lambda t: t.get("published") or ""):
        chosen[t["year"]] = t  # the latest published target of the year wins
    rows = []
    for year in sorted(latest, reverse=True):
        d, v = latest[year]
        t = chosen.get(year)
        gap = Decimal(v) - Decimal(t["value"]) if t else None
        rows.append({"nam": year, "so_thang": d.month, "ngay": d.isoformat(), "cpi_binh_quan": v, "lam_phat_co_ban": core_on.get(d),
                     "chi_tieu": t["value"] if t else None, "nguon_chi_tieu": t["source_name"] if t else None,
                     "link_chi_tieu": t.get("source_url") if t else None, "ngay_chi_tieu": t.get("published") if t else None,
                     "chenh": _plain(gap) if gap is not None else None, "vuot": gap > 0 if gap is not None else None,
                     "ly_do": None if t else f"Chưa nhập chỉ tiêu lạm phát năm {year} (kèm nguồn)"})
    return {"nam": rows, "ly_do": None if rows else "Chưa có CPI bình quân từ đầu năm của Cục Thống kê trong kho", "luu_y": NOTE}
