"""Mã đang đi ngang (DHE Bài 09, spec 2026-12-27-di-ngang-design.md): how much of the way a price walked in 60 sessions it kept, and how often its
weekly close changed side of MA10. The lesson leaves such a market alone: averages and channels give no clean signal there."""

from __future__ import annotations

from collections.abc import Sequence

from .moving_averages import sma

BACK = 60       # sessions; with 40 or 120 the difference measured was weaker
FLAT = 0.10     # kept less than this share of the way walked, up or down
WEEKS_BACK = 12


def kept_share(closes: Sequence[float], i: int) -> float | None:
    """The change over BACK sessions to i against the sum of the daily moves, sign included; None with fewer sessions or no move at all."""
    if i < BACK:
        return None
    walked = sum(abs(closes[j] - closes[j - 1]) for j in range(i - BACK + 1, i + 1))
    return (closes[i] - closes[i - BACK]) / walked if walked else None


def is_flat(closes: Sequence[float], i: int) -> bool | None:
    share = kept_share(closes, i)
    return None if share is None else abs(share) < FLAT


def week_changes(weekly: Sequence[float], back: int = WEEKS_BACK) -> int | None:
    """How many of the last `back` finished weeks closed on the other side of MA10 than the week before. None without enough weeks."""
    line = sma(weekly, 10)
    if len(weekly) < back + 10:
        return None
    side = [c > m for c, m in zip(weekly[-back - 1:], line[-back - 1:])]
    return sum(a != b for a, b in zip(side, side[1:]))


def flat_now(closes: Sequence[float], weekly: Sequence[float]) -> dict | None:
    """The state of the last close. None with too few sessions."""
    n = len(closes) - 1
    share = kept_share(closes, n) if closes else None
    if share is None:
        return None
    first = n
    while first - 1 >= BACK and is_flat(closes, first - 1):
        first -= 1
    window = closes[-BACK - 1:]
    return {"flat": abs(share) < FLAT, "kept": round(share, 4), "change": round(closes[-1] / closes[-BACK - 1] - 1, 4), "low": min(window), "high": max(window),
            "sessions": n - first + 1 if abs(share) < FLAT else 0, "week_changes": week_changes(weekly)}
