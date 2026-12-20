"""Chênh lệch lạm phát Việt Nam – Mỹ (MAI buổi 4, bước 4, owner 20/12/2026): purchasing-power parity as background for Áp lực tỷ giá. Vietnam's
CPI on the year less America's, month by month. It does not lead the exchange rate (the link measured since 2013 is close to nothing), so it never
enters the pressure label. A month without both figures stays a hole with its reason. Pure: no I/O, no recommendation."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from statistics import StatisticsError, correlation

Points = list[tuple[date, str]]
WINDOW, NEED, HIGHER_FROM, LOWER_TO = 12, 10, 9, 3  # owner 20/12/2026: higher in 9 of the last 12 months, or in 3 at most
LINK_FROM = "2013-01"  # after the double-digit inflation of 2010-2012
AGAINST, FOR, UNCLEAR = "bất lợi cho VND về dài hạn", "thuận lợi cho VND về dài hạn", "không rõ xu hướng"
NEVER_PUBLISHED = "2025-10"  # the US shutdown
NOTE = ("CPI Việt Nam trừ CPI Mỹ, đều so cùng kỳ, tính bằng điểm %. Theo ngang giá sức mua, nước có lạm phát cao hơn thì đồng tiền yếu dần trong dài hạn. "
        "Đây là bối cảnh, không báo trước tỷ giá và không nằm trong nhãn Áp lực tỷ giá. Nhãn theo ngưỡng bạn đặt, tính trên 12 tháng gần nhất: Việt Nam cao "
        "hơn từ 9 tháng là bất lợi cho VND, tối đa 3 tháng là thuận lợi, còn lại không rõ; cần ít nhất 10 tháng có cả hai số.")


def _cents(v: Decimal) -> str:
    v = v.quantize(Decimal("0.01"), ROUND_HALF_UP)
    return format(v.normalize(), "f") if v else "0"


def _by_month(points: Points) -> dict[str, str]:
    return {f"{d.year}-{d.month:02d}": v for d, v in sorted(points)}


def _before(month: str, n: int) -> str:
    t = int(month[:4]) * 12 + int(month[5:]) - 1 - n
    return f"{t // 12}-{t % 12 + 1:02d}"


def _why(month: str, vn: str | None, us: str | None) -> str | None:
    if us is None and NEVER_PUBLISHED in (month, _before(month, 12)):
        return "Mỹ không công bố CPI tháng 10/2025" + ("" if month == NEVER_PUBLISHED else " nên không có mức so cùng kỳ")
    lacking = [f"CPI {name}" for name, v in (("Việt Nam", vn), ("Mỹ", us)) if v is None]
    return f"chưa có {' và '.join(lacking)} so cùng kỳ" if lacking else None


def _link(gaps: dict[str, Decimal], dollar: dict[str, Decimal]) -> dict | None:
    months = sorted(m for m in gaps if m in dollar and m >= LINK_FROM)
    if len(months) < WINDOW:
        return None
    try:
        r = correlation([float(gaps[m]) for m in months], [float(dollar[m]) for m in months])
    except StatisticsError:  # one of the two never moved
        return None
    return {"tu": months[0], "den": months[-1], "so_thang": len(months), "he_so": _cents(Decimal(str(r)))}


def inflation_gap(*, nso: Points, wb: Points, us: Points, usdvnd: Points) -> dict:
    """nso, wb: Vietnam's CPI on the year from Cục Thống kê and the World Bank (the first goes before); us: America's; usdvnd: the month's average rate."""
    office, bank, america, rate = (_by_month(p) for p in (nso, wb, us, usdvnd))
    vietnam = {**bank, **office}
    gaps = {m: Decimal(vietnam[m]) - Decimal(america[m]) for m in vietnam if m in america}
    if not gaps:
        return {"ly_do": "Chưa có tháng nào có cả CPI Việt Nam và CPI Mỹ trong kho"}
    dollar = {m: (Decimal(v) / Decimal(rate[_before(m, 12)]) - 1) * 100 for m, v in rate.items() if _before(m, 12) in rate}
    newest = max(gaps)
    rows = []
    for m in (_before(newest, i) for i in range(WINDOW)):
        vn, am = vietnam.get(m), america.get(m)
        rows.append({"thang": m, "viet_nam": vn, "my": am, "chenh": _cents(gaps[m]) if m in gaps else None, "usd_vnd": _cents(dollar[m]) if m in dollar else None,
                     "nguon": None if vn is None else "Cục Thống kê" if m in office else "World Bank", "ly_do": _why(m, vn, am)})
    known = [gaps[r["thang"]] for r in rows if r["thang"] in gaps]
    higher, enough = sum(g > 0 for g in known), len(known) >= NEED
    label = AGAINST if higher >= HIGHER_FROM else FOR if higher <= LOWER_TO else UNCLEAR
    return {"nhan": label if enough else None, "ly_do_nhan": None if enough else f"Cần ít nhất {NEED} trong {WINDOW} tháng có cả hai số, kho có {len(known)}",
            "moi_nhat": rows[0], "binh_quan": _cents(sum(known) / len(known)), "so_thang": len(known), "so_thang_cao_hon": higher, "cac_thang": rows,
            "lien_he": _link(gaps, dollar), "luu_y": NOTE}
