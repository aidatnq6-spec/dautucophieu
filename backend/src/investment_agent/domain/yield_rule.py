"""Lợi suất 10 năm tăng thì giảm cổ phiếu? (My Portfolio buổi 2, mục 2.2; owner, 26/12/2026): the lesson moves the mix by the ten-year yield; this counts what
VN-Index did in the year after each month end, by where the yield had gone over the months before, and sets it beside every month alike. The months overlap, so
the separate spells are told too. The same quarter point of Mốc chu kỳ lãi suất parts a move from none. Describes; never an order or a forecast."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

from .rate_cycle import BAND

DIRECTIONS, BACK, AFTER = ("up", "flat", "down"), 6, 12  # months
WINDOWS = (6, 3)  # the lesson names no span, so a second one is told beside the first
_Q2, _Q4 = Decimal("0.01"), Decimal("0.0001")


def _number(d: date) -> int:
    return d.year * 12 + d.month


def _row(moves: list[tuple[int, float]]) -> dict:
    q = lambda v: format(Decimal(str(v)).quantize(_Q4, ROUND_HALF_UP), "f")  # noqa: E731
    at, found = [m for m, _ in moves], [v for _, v in moves]
    return {"months": len(at), "spells": sum(1 for k, m in enumerate(at) if k == 0 or m - at[k - 1] > 1), "median": q(median(found)) if found else None,
            "rose": q(sum(v > 0 for v in found) / len(found)) if found else None}


def leans(record: dict) -> bool | None:
    """Whether a rise was followed by both a lower middle change and fewer rises than any month; None without months to count."""
    up = next((r for r in record["rows"] if r["direction"] == "up"), None)
    if up is None or up["median"] is None:
        return None
    return Decimal(up["median"]) < Decimal(record["all"]["median"]) and Decimal(up["rose"]) < Decimal(record["all"]["rose"])


def yield_record(points: list[tuple[date, str]], closes: dict[date, float], *, back: int = BACK) -> dict:
    """points: the yield at each month's end. closes: VN-Index by the session, dividends not in."""
    value = {_number(d): Decimal(v) for d, v in points}
    index = {_number(d): v for d, v in sorted(closes.items()) if v}
    turned = {m: v - value[m - back] for m, v in value.items() if m - back in value}
    way = lambda c: "up" if c > BAND else "down" if c < -BAND else "flat"  # noqa: E731
    if not points:
        return {"from": None, "now": None, "rows": [], "all": None}
    ended = max(value)  # the month under way has no end yet, so its index figure is not one
    after = [(m, index[m + AFTER] / index[m] - 1) for m in sorted(turned) if m in index and m + AFTER in index and m + AFTER <= ended]
    last, at = points[-1], _number(points[-1][0])
    firsts = [d for d, _ in points if _number(d) in turned]
    return {"from": firsts[0].isoformat() if firsts else None,
            "now": {"direction": way(turned[at]), "date": last[0].isoformat(), "value": last[1], "change": format(turned[at].quantize(_Q2, ROUND_HALF_UP), "f")} if at in turned else None,
            "rows": [{"direction": w, **_row([(m, v) for m, v in after if way(turned[m]) == w])} for w in DIRECTIONS], "all": _row(after)}


def yield_rule(points: list[tuple[date, str]], closes: dict[date, float]) -> dict:
    """supported: every span leans the lesson's way."""
    spans = [{"back": w, **yield_record(points, closes, back=w)} for w in WINDOWS]
    lean = [leans(s) for s in spans]
    return {"spans": spans, "supported": None if None in lean else all(lean)}
