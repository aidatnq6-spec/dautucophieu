"""Chuyên đề Donchian (spec 2026-12-28-song-elliott-design.md): the lesson reads a bearish engulfing by its place in the channel of 20 sessions. Events only,
each known on its day; they are measured, not followed."""

from __future__ import annotations

from collections.abc import Sequence

from .donchian import LEVEL, edges, level_for
from .moving_averages import sma

AT_TOP, LOW = 0.97, 0.6   # the higher top of the two candles, 0 at the lower edge and 1 at the upper; up to LOW is near the middle line or under it


def engulf_moments(opens: Sequence[float] | None, high: Sequence[float], low: Sequence[float], closes: Sequence[float]) -> dict[str, list[int]]:
    """While MA50 is over MA200, a red body that swallows the green one before it: at an upper edge LEVEL sessions flat, and near the middle line or under it."""
    out: dict[str, list[int]] = {"ell_engulf_top": [], "ell_engulf_low": []}
    if not opens:
        return out
    lines, fast, slow = edges(high, low), sma(list(closes), 50), sma(list(closes), 200)
    for i in range(1, len(closes)):
        if slow[i] is None or fast[i] <= slow[i] or lines[i - 1] is None:
            continue
        was, now = closes[i - 1] - opens[i - 1], opens[i] - closes[i]
        if not (now > was > 0 and opens[i] >= closes[i - 1] and closes[i] <= opens[i - 1]):
            continue
        upper, lower = lines[i - 1]
        place = (max(high[i], high[i - 1]) - lower) / (upper - lower) if upper > lower else None
        if place is not None and place >= AT_TOP and level_for(lines, i - 1, "up") >= LEVEL:
            out["ell_engulf_top"].append(i)
        elif place is not None and place <= LOW:
            out["ell_engulf_low"].append(i)
    return out
