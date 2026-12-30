"""Sóng Elliott, Bài 16 (spec 2026-12-28-song-elliott-design.md), the "Cường độ Xu hướng" and "Hỗ trợ Kháng cự Trung bình" charts: chase a close over MA30 or
wait, the breakout in three steps, a break while the other frame is overbought, and the bounce of a fall. Events only; measured, not followed."""

from __future__ import annotations

from collections.abc import Sequence

from .donchian import big_body, edges, first_outs
from .elliott_breaks import LONG, place, smooth
from .elliott_frames import known
from .pullback import BASE, averages, bounces, heiken

HOT = 80      # RSI and Stochastic over it are the lesson's overbought
UNDER = 5     # sessions under MA30 that make the next close over it a first one
WAIT = 40     # sessions the two short averages are given to follow


def _slow(bars: dict) -> list[float | None]:
    return smooth(place(bars["high"], bars["low"], bars["close"], LONG[0]), LONG[1])


def hot_at(day: dict, ends: Sequence[int], week: dict, k: int, *, weekly: bool) -> bool | None:
    """Whether the other frame's Stochastic was over HOT when bar k ended: for a session the newest finished week's, for a week (weekly) its last session's.
    None when that frame has too few bars."""
    v = _slow(day)[ends[k]] if weekly else known(_slow(week), ends, len(day["close"]))[k]
    return None if v is None else v > HOT


def chases(close: Sequence[float]) -> list[int]:
    """The first closes over MA30 while EMA6 and MA10 are not both over it."""
    fast, middle, base = averages(close)
    return [k for k in range(BASE - 1 + UNDER, len(close)) if close[k] > base[k] and min(fast[k], middle[k]) <= base[k] and all(close[j] <= base[j] for j in range(k - UNDER, k))]


def strength_moments(day: dict, ends: Sequence[int], week: dict, strength: Sequence[float | None]) -> dict[str, list[int]]:
    """day, week: {"open", "high", "low", "close"}, "open" None when a session has none; ends: the last session of each finished week; strength: the day's
    RSI. Without opens the rules on candle bodies and Heiken Ashi are not told."""
    close, n = day["close"], len(day["close"])
    daily, weekly, chased = _slow(day), known(_slow(week), ends, n), chases(close)
    outs = [k for k, way in first_outs(edges(day["high"], day["low"]), close) if way == "up"]
    hot = lambda v: v is not None and v > HOT  # noqa: E731
    out = {"ell_chase": chased, "ell_chase_cross": [], "ell_three_steps": [], "ell_hot_week": [k for k in outs if hot(weekly[k])],
           "ell_hot_day": [ends[k] for k, way in first_outs(edges(week["high"], week["low"]), week["close"]) if way == "up" and hot(daily[ends[k]])], "ell_bounce_near": [], "ell_bounce_base": []}
    if day["open"] is None:
        return out
    whole = [day[k] for k in ("open", "high", "low", "close")]
    (starts, stops), (fast, middle, base) = heiken(*whole), averages(close)
    ready = [b is not None and z > a and min(f, m) > b for a, z, f, m, b in zip(starts, stops, fast, middle, base)]
    crossed = {next((j for j in range(k + 1, min(n, k + WAIT + 1)) if ready[j]), None) for k in chased} - {None}
    calm = lambda k: strength[k] is not None and strength[k] < HOT and daily[k] is not None and daily[k] < HOT  # noqa: E731
    ended = [b for b in bounces(*whole) if b["end"] is not None]
    return out | {"ell_chase_cross": sorted(crossed),
                  "ell_three_steps": [k for k in outs if ready[k] and stops[k] > max(fast[k], middle[k]) and calm(k) and big_body(day["open"], close, k, "up")],
                  "ell_bounce_near": [b["end"] for b in ended if b["depth"] == "near"], "ell_bounce_base": [b["end"] for b in ended if b["depth"] == "base"]}
