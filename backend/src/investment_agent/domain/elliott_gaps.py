"""Sóng Elliott, Bài 19 (spec 2026-12-28-song-elliott-design.md): gaps between sessions. A hard gap leaves the whole candle before it, a soft one only its close;
an island has a hard gap on each side. Measured only; never a reminder to buy or sell."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

LEAST = 0.001  # a smaller gap can come from rounding an adjusted price
ISLAND = 20    # sessions an island may last
REACH = 60     # sessions a gap is followed
TOLD = 20      # sessions an island is told after it was left
BASE, NARROW = 20, 0.10       # the range a break leaves
RISE_IN, RISE = 60, 0.30      # the rise a tired gap comes after


def hard_gaps(high: Sequence[float], low: Sequence[float]) -> tuple[list[int], list[int]]:
    """(up, down): the sessions whose whole candle is over, or under, the one before."""
    span = range(1, len(high))
    return [i for i in span if low[i] > high[i - 1] * (1 + LEAST)], [i for i in span if high[i] < low[i - 1] * (1 - LEAST)]


def island_from(high: Sequence[float], low: Sequence[float], out: int, side: int) -> int | None:
    """out: the session that left by a hard gap, down (side 1, an island at a top) or up (-1). The island's first session, or None when it is not one."""
    near, far = (low, high) if side == 1 else (high, low)
    edge = near[out - 1]
    for i in range(out - 1, max(0, out - 1 - ISLAND), -1):
        edge = min(edge, near[i]) if side == 1 else max(edge, near[i])
        if side * (edge - far[out]) <= 0:
            return None
        if side * (edge / far[i - 1] - 1) > LEAST:
            return i
    return None


def islands(high: Sequence[float], low: Sequence[float]) -> tuple[list[int], list[int]]:
    """(tops, lows): the sessions that left an island."""
    up, down = hard_gaps(high, low)
    return [i for i in down if island_from(high, low, i, 1) is not None], [i for i in up if island_from(high, low, i, -1) is not None]


def lost_gaps(high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> list[int]:
    """The first close under a hard gap up, within REACH sessions; a wick through it does not count."""
    found = (next((j for j in range(i + 1, min(len(close), i + 1 + REACH)) if close[j] < high[i - 1]), None) for i in hard_gaps(high, low)[0])
    return sorted({j for j in found if j is not None})


def gap_rules(opens: Sequence[float] | None, high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> dict[str, list[int]]:
    up, down = hard_gaps(high, low)
    tops, lows = islands(high, low)

    def leaves(i: int) -> bool:
        top, base = max(high[i - BASE:i]), min(low[i - BASE:i])
        return close[i] > top and top / base - 1 < NARROW
    soft = [] if opens is None else [i for i in range(RISE_IN, len(close)) if opens[i] > close[i - 1] * (1 + LEAST) and low[i] <= high[i - 1] * (1 + LEAST)]
    return {"ell_island_top": tops, "ell_island_low": lows, "ell_gap_out": [i for i in up if i >= BASE and leaves(i)],
            "ell_gap_tired": [i for i in soft if close[i - 1] >= min(close[i - RISE_IN:i]) * (1 + RISE)], "ell_gap_fall": down, "ell_gap_lost": lost_gaps(high, low, close)}


def gap_now(rows: Sequence[tuple[date, float, float, float, float]]) -> dict | None:
    """rows: (day, open, high, low, close) of finished sessions, oldest first. gap: the newest hard gap of the last REACH sessions that no close has gone
    through, low and high its two edges. island: the newest one left within TOLD sessions, back the first close over its edge again. None with neither."""
    if len(rows) < 2:
        return None
    _, _, high, low, close = zip(*rows)
    day, last = lambda i: rows[i][0].isoformat(), len(rows) - 1
    up, down = hard_gaps(high, low)
    open_up = [(i, "up", high[i - 1], low[i]) for i in up if last - i < REACH and min(close[i:]) >= high[i - 1]]
    open_down = [(i, "down", high[i], low[i - 1]) for i in down if last - i < REACH and max(close[i:]) <= low[i - 1]]
    gap = max(open_up + open_down, default=None)
    left = [(i, side, a) for side, outs in ((1, down), (-1, up)) for i in outs if last - i < TOLD and (a := island_from(high, low, i, side)) is not None]
    island = None
    if left:
        i, side, a = max(left)
        edge = min(low[a:i]) if side == 1 else max(high[a:i])
        back = next((j for j in range(i + 1, last + 1) if side * (close[j] - edge) > 0), None)
        island = {"kind": "top" if side == 1 else "low", "from": day(a), "to": day(i - 1), "on": day(i), "sessions": last - i, "back": None if back is None else day(back)}
    if gap is None and island is None:
        return None
    return {"close": close[-1], "gap": gap and {"way": gap[1], "on": day(gap[0]), "low": round(gap[2], 2), "high": round(gap[3], 2), "sessions": last - gap[0]}, "island": island}
