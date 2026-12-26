"""Cổ phiếu trả hơn trái phiếu bao nhiêu (owner, 26/12/2026): VN-Index's E/P (100 over its P/E) less the ten-year government yield, today and at each month end since
2013, and what VN-Index did in the year after a wide or a narrow gap. Wide: not under the middle of the last sixty month ends up to that one, the very way P × Q
calls the P/E cheap, so nothing later than the month is used. The P/E alone is counted the same way beside it, to show whether the yield adds anything. Describes;
never an order or a forecast."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

from .yield_rule import AFTER, _number, _row

WINDOW = 60  # month ends
NEAR = timedelta(days=10)  # a yield older than this is not that day's
ROWS = {"wide": lambda r: r["wide"], "narrow": lambda r: not r["wide"], "cheap": lambda r: r["cheap"], "dear": lambda r: not r["cheap"],
        "dear_wide": lambda r: r["wide"] and not r["cheap"], "all": lambda r: True}


def _q(v: float) -> str:
    return format(Decimal(str(v)).quantize(Decimal("0.01"), ROUND_HALF_UP), "f")


def _months(pe: dict[date, float], points: list[tuple[date, str]]) -> list[dict]:
    """points: the yield at each month's end. The last P/E of the same month; a month short of it is left out."""
    last = {_number(d): v for d, v in sorted(pe.items()) if v > 0}
    return [{"month": _number(d), "date": d, "pe": last[_number(d)], "gap": 100 / last[_number(d)] - float(y)} for d, y in points if _number(d) in last]


def _month_ends(points: list[tuple[date, str]], before: date) -> list[tuple[date, str]]:
    ends = {_number(d): (d, y) for d, y in sorted(points) if _number(d) < _number(before)}
    return list(ends.values())


def gap_now(pe: dict[date, float], points: list[tuple[date, str]]) -> dict | None:
    """points: the yield by the day, month ends before the days began."""
    day = max((d for d, v in pe.items() if v > 0), default=None)
    held = max((p for p in points if day - NEAR <= p[0] <= day), default=None) if day else None
    if held is None:
        return None
    earned = 100 / pe[day]
    gap, past = earned - float(held[1]), _months(pe, _month_ends(points, day))[-WINDOW:]
    middle = median(m["gap"] for m in past) if len(past) == WINDOW else None
    return {"date": day.isoformat(), "pe": _q(pe[day]), "earnings": _q(earned), "yield": _q(float(held[1])), "yield_date": held[0].isoformat(), "gap": _q(gap),
            "middle": _q(middle) if middle is not None else None, "wide": gap >= middle if middle is not None else None}


def parts(good: dict, bad: dict) -> bool | None:
    """Whether the good side was followed by both a higher middle change and more rises; None when either side has no month."""
    if good["median"] is None or bad["median"] is None:
        return None
    return Decimal(good["median"]) > Decimal(bad["median"]) and Decimal(good["rose"]) > Decimal(bad["rose"])


def gap_record(pe: dict[date, float], points: list[tuple[date, str]], closes: dict[date, float]) -> dict:
    """points: the yield at each ended month. closes: VN-Index by the session, dividends not in."""
    months, index = _months(pe, points), {_number(d): v for d, v in sorted(closes.items()) if v}
    ended = months[-1]["month"] if months else 0
    judged = []
    for i in range(WINDOW - 1, len(months)):
        m, behind = months[i], months[i - WINDOW + 1:i + 1]
        judged.append({**m, "wide": m["gap"] >= median(b["gap"] for b in behind), "cheap": m["pe"] <= median(b["pe"] for b in behind)})
    moves = [(j, index[j["month"] + AFTER] / index[j["month"]] - 1) for j in judged if j["month"] in index and j["month"] + AFTER in index and j["month"] + AFTER <= ended]
    rows = {k: _row([(j["month"], v) for j, v in moves if test(j)]) for k, test in ROWS.items()}
    return {"from": judged[0]["date"].isoformat() if judged else None, "rows": [{"id": k, **r} for k, r in rows.items()],
            "gap_parts": parts(rows["wide"], rows["narrow"]), "pe_parts": parts(rows["cheap"], rows["dear"])}
