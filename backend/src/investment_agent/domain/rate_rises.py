"""Lãi suất đạt đỉnh và chứng khoán tạo đáy on Vĩ mô (spec 2026-12-26 dự đoán 2027): each run of years the 12-month deposit rate rose, beside the day
VN-Index was lowest. Year-end rates only, so the peak is known to the year, never to the quarter. Pure: public figures, no forecast."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

Points = list[tuple[date, Decimal]]


def rises(years: list[tuple[int, Decimal]]) -> list[dict]:
    """Runs of consecutive years with no fall and some rise: from the last year at the low to the first year at the high. `open`: the newest year is
    still rising, so its peak is not known."""
    runs, run = [], []
    for year, value in sorted(years):
        if run and (year != run[-1][0] + 1 or value < run[-1][1]):
            runs.append(run)
            run = []
        run.append((year, value))
    runs.append(run)
    out = []
    for i, r in enumerate(runs):
        if not r or r[-1][1] == r[0][1]:
            continue
        low, high = r[0][1], r[-1][1]
        start, peak = max(y for y, v in r if v == low), min(y for y, v in r if v == high)
        out.append({"start": start, "peak": peak, "years": peak - start, "low": format(low, "f"), "high": format(high, "f"), "rise": format(high - low, "f"), "open": i == len(runs) - 1})
    return out


def with_lows(spells: list[dict], closes: Points) -> list[dict]:
    """The bottom of VN-Index's deepest fall between the end of the start year and the end of the year after the peak (the newest close while still
    rising), and whether it came before, in or after the peak year. Not the lowest close: over a long run the index was lower at the outset."""
    out = []
    for s in spells:
        first, last = date(s["start"], 12, 31), date(9999, 12, 31) if s["open"] else date(s["peak"] + 1, 12, 31)
        earlier = [p for p in closes if p[0] <= first][-1:]
        high, worst = None, None
        for p in [*earlier, *(p for p in closes if first < p[0] <= last)] if earlier else []:
            if high is None or p[1] >= high[1]:
                high = p
            elif worst is None or p[1] / high[1] < worst[1][1] / worst[0][1]:
                worst = (high, p)
        if worst is None:
            out.append({**s, "index": None})
            continue
        top, low = worst
        when = None if s["open"] else "before" if low[0].year < s["peak"] else "same" if low[0].year == s["peak"] else "after"
        out.append({**s, "index": {"date": low[0].isoformat(), "close": format(low[1], "f"), "high_date": top[0].isoformat(),
                                   "fall": str((low[1] / top[1] - 1).quantize(Decimal("0.0001"), ROUND_HALF_UP)), "when": when}})
    return out


def moved(points: Points) -> dict | None:
    """A daily rate now and at the start of its own stored figures."""
    if not points:
        return None
    (d0, v0), (d1, v1) = points[0], points[-1]
    return {"date": d1.isoformat(), "value": format(v1, "f"), "since": d0.isoformat(), "then": format(v0, "f"), "change": format(v1 - v0, "f")}
