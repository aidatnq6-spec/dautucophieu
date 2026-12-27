"""Nến bản lề tuần (DHE Bài 07, spec 2026-12-27-nen-ban-le-tuan-design.md): a large weekly candle whose range holds the weeks after it, and
where the price is against that range. Finished weeks only; a level to look at, never a signal."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime

from .moving_averages import weeks

WIDE, BASE = 1.5, 10  # the candle's range against the mean range of the BASE weeks before it
LEAST = 3             # weeks right after it that must lie wholly inside, wicks included
RECENT = 4            # weeks a break stays worth telling


def week_candles(rows: Sequence[tuple[date, float, float, float]], now: datetime | None = None) -> list[tuple[int, date, float, float, float]]:
    """rows: (day, high, low, close), oldest first -> (index of the week's last row, its Monday, high, low, close) of each finished week."""
    out, start = [], 0
    for end, monday, close in weeks([(r[0], r[3]) for r in rows], now):
        part = rows[start:end + 1]
        out.append((end, monday, max(r[1] for r in part), min(r[2] for r in part), close))
        start = end + 1
    return out


def hinges(high: Sequence[float], low: Sequence[float], close: Sequence[float], *, least: int = LEAST) -> list[dict]:
    """Each hinge: at (its candle), out (the first close outside its range, None while there is none), way ("up", "down" or None). After the
    first `least` weeks a wick may leave the range; only a close ends it."""
    n, found, i = len(close), [], BASE
    span = [(h - l) / c for h, l, c in zip(high, low, close)]
    while i < n:
        inside = i + 1
        while inside < n and high[inside] <= high[i] and low[inside] >= low[i]:
            inside += 1
        if span[i] <= 0 or span[i] < WIDE * sum(span[i - BASE:i]) / BASE or inside - i - 1 < least:
            i += 1
            continue
        out = next((k for k in range(inside, n) if not low[i] <= close[k] <= high[i]), None)
        found.append({"at": i, "out": out, "way": None if out is None else "up" if close[out] > high[i] else "down"})
        if out is None:
            break
        i = out
    return found


def hinge_now(candles: Sequence[tuple[int, date, float, float, float]]) -> dict | None:
    """The hinge the newest finished week is in, or left within the last RECENT weeks. candles: week_candles()."""
    seen = hinges(*([c[k] for c in candles] for k in (2, 3, 4)))
    if not seen or (seen[-1]["out"] is not None and len(candles) - 1 - seen[-1]["out"] >= RECENT):
        return None
    at, out = seen[-1]["at"], seen[-1]["out"]
    high, low = candles[at][2], candles[at][3]
    return {"state": seen[-1]["way"] or "inside", "from": candles[at][1].isoformat(), "high": round(high, 4), "low": round(low, 4), "range": round(high / low - 1, 4),
            "weeks": (len(candles) if out is None else out) - at - 1, "out": None if out is None else candles[out][1].isoformat()}
