"""The moments DHE Bài 05 speaks of, for Kiểm chứng quy tắc kỹ thuật (spec 2026-12-27-kiem-chung-quy-tac-design.md): the room between two old
levels, being right at one, small or large candles there, leaving a weekly channel over or under its Key Level, falling short of a daily channel,
and a third leg. Every moment uses only what was known on that session."""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from investment_agent.market.channels import find_bases, hull, line_at
from investment_agent.market.indicators import macd

from .price_room import CLOSE_BY, NARROW, levels_around

SMALL, LARGE = 0.8, 1.25   # the day's range over three sessions against the 20 before
SHORT = 0.67               # a turn this share of the way across a channel fell short of its far side
ZERO = timedelta(days=5 * 365 + 1)  # point 0 of a weekly channel is looked for this far back, as the app's default


def room_moments(c: list[float], high: list[float], low: list[float], pivots: list[dict], *, warm: int, grid: int) -> dict[str, list[int]]:
    out, near, known = defaultdict(list), set(), 0
    spread = [(h - lo) / v for h, lo, v in zip(high, low, c)]
    for i in range(warm, len(c)):
        while known < len(pivots) and pivots[known]["known"] <= i:
            known += 1
        above, below = levels_around(pivots[:known], c[i])
        if i % grid == warm % grid:
            if above and below and above["price"] / below["price"] - 1 < NARROW:
                out["room_narrow"].append(i)
            if below and c[i] / below["price"] - 1 <= CLOSE_BY:
                out["low_near"].append(i)
            if above and above["price"] / c[i] - 1 <= CLOSE_BY:
                out["high_near"].append(i)
        if above and above["price"] / c[i] - 1 <= CLOSE_BY and above["at"] not in near:  # the first time near each high
            near.add(above["at"])
            usual = statistics.fmean(spread[i - 20:i])
            size = statistics.fmean(spread[i - 2:i + 1]) / usual if usual else None
            if size is not None and (size < SMALL or size > LARGE):
                out["high_small" if size < SMALL else "high_large"].append(i)
    return out


def channel_moments(days: list[str], c: list[float], high: list[float], low: list[float]) -> dict[str, list[int]]:
    """Weekly channels as Đáy nhịp và kênh tăng draws them, rebuilt at each week from the bases confirmed by then."""
    week, out = [], defaultdict(list)
    exact = lambda v: Decimal(str(v))  # noqa: E731
    for i, d in enumerate(days):
        day = date.fromisoformat(d)
        monday = day - timedelta(days=day.weekday())
        if not week or week[-1]["on"] != monday:
            week.append({"on": monday, "t": monday.isoformat(), "h": high[i], "l": low[i], "c": c[i], "end": i})
        else:
            week[-1] |= {"h": max(week[-1]["h"], high[i]), "l": min(week[-1]["l"], low[i]), "c": c[i], "end": i}
    week = [{**w, **{k: exact(w[k]) for k in "hlc"}} for w in week[:-1]]  # the last week may still be running
    line, signal = macd([float(w["c"]) for w in week]) if week else ([], [])
    bases = find_bases(week, line, signal)
    lines: dict[tuple, list] = {}
    was, left = False, None
    for i, w in enumerate(week):
        known = [b for b in bases if b["cross"] <= i and week[b["low_i"]]["on"] >= w["on"] - ZERO]
        chain = known[min(range(len(known)), key=lambda k: known[k]["low"]):] if known else []
        if left is not None and w["c"] < left[0]:
            out["key_lost"].append(w["end"])
            left = None
        elif left is not None and w["c"] > left[1]:
            left = None
        if len(chain) < 2:
            was = False
            continue
        ends = (chain[0]["low_i"], chain[-1]["low_i"])
        if ends not in lines:
            lines[ends] = hull(chain)
        joined = lines[ends]
        if len(joined) < 2 or i <= joined[-1][0]:
            was = False
            continue
        below = w["c"] < line_at(joined[-2], joined[-1], i)
        if below and not was:
            key = chain[-1]["low"]
            if w["c"] < key:
                out["key_lost"].append(w["end"])
            else:
                out["key_held"].append(w["end"])
                left = (key, max(b["c"] for b in week[chain[-1]["low_i"]:i + 1]))
        was = below
    return {k: sorted(set(v)) for k, v in out.items()}


def turn_moments(pivots: list[dict]) -> dict[str, list[int]]:
    """A turn short of the far side of the channel through the three turns before it, and the third rising high in a row; told once it is known."""
    out, legs = defaultdict(list), 0
    for k, p in enumerate(pivots):
        if k >= 2:
            before = pivots[k - 2]
            if p["price"] > before["price"]:
                legs = (legs + 1 if legs else 2) if p["kind"] == "high" else legs
                if p["kind"] == "high" and legs == 3:
                    out["third_leg"].append(p["known"])
            else:
                legs = 0
        if k >= 3:
            a, b, z = pivots[k - 3:k]
            rising = a["kind"] == "low"
            if (z["price"] > a["price"]) if rising else (z["price"] < a["price"]):
                side = lambda at: a["price"] + (z["price"] - a["price"]) / (z["at"] - a["at"]) * (at - a["at"])  # noqa: E731,B023
                if (p["price"] - side(p["at"])) / (b["price"] - side(b["at"])) < SHORT:
                    out["short_high" if rising else "short_low"].append(p["known"])
    return out
