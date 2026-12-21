"""Xuất nhập khẩu theo tháng (Hải quan) on Vĩ mô (owner, 21/12/2026): every customs series by month as stored, the three-month reading
Chuỗi giá trị uses (the last three months against the same three a year before) and the chains that use it. Nothing is estimated: a
month a series lacks reads blank."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from investment_agent.domain.value_chain import read_indicator
from investment_agent.market.customs_imports import MAX_AGE_DAYS as CUSTOMS_MAX_AGE, SERIES

MONTHS = 6
MAX_AGE_DAYS = CUSTOMS_MAX_AGE  # as Chuỗi giá trị reads these series: a month's table comes out early the next month
TABLES = {"n": "Nhập khẩu", "x": "Xuất khẩu"}
UNITS = {"value": "USD", "tonnes": "tấn", "price": "USD/tấn"}
MEASURES = {"value": "Trị giá", "tonnes": "Lượng", "price": "Giá bình quân (trị giá ÷ lượng)"}
NOTE = ("Số sơ bộ của Cục Hải quan, mỗi tháng đọc một lần từ bảng \"Nhập khẩu/Xuất khẩu hàng hóa theo tháng\" và không đọc lại khi có số "
        "chính thức. Cột 3 tháng là tổng 3 tháng gần nhất so với cùng 3 tháng năm trước, phép so mà Chuỗi giá trị dùng; giá bình quân "
        "so bình quân giá ba tháng. Ô trống là tháng chưa có trong kho.")


def chains_by_series(config) -> dict[str, list[str]]:
    """The names of the chains whose factors read each customs series, from the value chain config."""
    out: dict[str, list[str]] = {}
    for chain in config.chains:
        for f in chain.factors:
            if f.indicator in SERIES and chain.name not in out.setdefault(f.indicator, []):
                out[f.indicator].append(chain.name)
    return out


def customs_table(points: dict[str, list[dict]], chains: dict[str, list[str]], *, today: date, months: int = MONTHS) -> dict:
    """points: each series' stored points (date, value, source_url); chains: the names of the chains whose factors read each series."""
    shown = sorted({p["date"] for k in SERIES for p in points.get(k, [])})[-months:]
    rows = []
    for key, (table, name, measure) in SERIES.items():
        have = sorted(points.get(key, []), key=lambda p: p["date"])
        by_date = {p["date"]: p["value"] for p in have}
        row = {"id": key, "bang": TABLES[table], "ten": name, "do": MEASURES[measure], "don_vi": UNITS[measure],
               "so": [by_date.get(d) for d in shown] if have else [], "ba_thang": None, "cu": False,
               "nguon": have[-1].get("source_url") if have else None, "chuoi": sorted(chains.get(key, [])), "ly_do": None}
        if not have:
            row["ly_do"] = "chưa có số trong kho"
        else:
            r = read_indicator(key, [(date.fromisoformat(p["date"]), Decimal(p["value"])) for p in have], today=today,
                               max_age_days=MAX_AGE_DAYS)
            row["cu"] = r["stale"]
            if r["direction"] is None:
                row["ly_do"] = "chưa có số cùng kỳ năm trước"
            else:
                row["ba_thang"] = {"thay_doi": r["change"], "tu": r["from"], "den": r["date"]}
        rows.append(row)
    return {"thang": shown, "dong": rows, "nguon": "Cục Hải quan (customs.gov.vn), bảng theo tháng, sơ bộ", "luu_y": NOTE}
