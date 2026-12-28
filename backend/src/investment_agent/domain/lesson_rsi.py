"""The RSI rules of the advanced course's Bài 01 (spec 2026-12-28-rsi-theo-bai-design.md) for Kiểm chứng quy tắc kỹ thuật: 40 holds in a rise, 60 caps a
fall, past 80 stop buying, past 20 stop selling, a divergence warns and its Confirm level decides. Each session is one it was known at."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from .divergence import BESIDE, WEAKER, divergences

LOW, HIGH, ROUND = 40, 60, 3   # the lesson's levels; "near" is this many points around them
ARMED_UP, ARMED_DOWN = 55, 45  # RSI has been this high (low) before a return to 40 (60) is a pullback (a recovery)


def level_moments(at: Sequence[int], strength: Sequence[float | None], trend: Callable[[int], str | None]) -> dict[str, list[int]]:
    """at: the session each bar ends at. turn40: the first turn up of a pullback, from near 40, in a rise; lost40: a close of RSI under 40 in a
    rise; turn60: the first turn down of a recovery, from near 60, in a fall."""
    out: dict[str, list[int]] = {"turn40": [], "lost40": [], "turn60": []}
    high = low = False
    for i, was, now in zip(at[1:], strength, strength[1:]):
        if now is None:
            continue
        high, low = high or now >= ARMED_UP, low or now <= ARMED_DOWN
        if was is None:
            continue
        way = trend(i)
        if high and was <= LOW + ROUND and now > was:
            if way == "up" and was >= LOW - ROUND:
                out["turn40"].append(i)
            high = now >= ARMED_UP
        if was >= LOW > now and way == "up":
            out["lost40"].append(i)
        if low and was >= HIGH - ROUND and now < was:
            if way == "down" and was <= HIGH + ROUND:
                out["turn60"].append(i)
            low = now <= ARMED_DOWN
    return out


def rising_lows(strength: Sequence[float | None], pivots: Sequence[dict]) -> list[int]:
    """The session the third of three rising lows is known, when RSI's lows beside them rise by more than WEAKER each time."""
    lows = [p for p in pivots if p["kind"] == "low"]

    def floor(p: dict) -> float | None:
        return min((v for v in strength[max(0, p["at"] - BESIDE):min(p["at"] + BESIDE, p["known"]) + 1] if v is not None), default=None)
    out = []
    for three in zip(lows, lows[1:], lows[2:]):
        a, b, c = (floor(p) for p in three)
        if None not in (a, b, c) and three[0]["price"] < three[1]["price"] < three[2]["price"] and a + WEAKER < b and b + WEAKER < c:
            out.append(three[2]["known"])
    return out


def rsi_moments(closes: Sequence[float], strength: Sequence[float | None], ends: Sequence[int], weekly: Sequence[float | None], pivots: Sequence[dict],
                trend: Callable[[int], str | None]) -> dict[str, list[int]]:
    """strength: daily RSI; ends, weekly: the last session of each finished week and its RSI."""
    day, week, pairs = level_moments(range(len(closes)), strength, trend), level_moments(ends, weekly, trend), divergences(closes, strength, pivots)
    return {"rsi_w40_turn": week["turn40"], "rsi_w40_lost": week["lost40"], "rsi_w60_turn": week["turn60"], "rsi_d40_lost": day["lost40"], "rsi_div": [d["known"] for d in pairs],
            "rsi_div_broken": [max(d["broken"], d["known"]) for d in pairs if d["broken"] is not None], "rsi_lows": rising_lows(strength, pivots)}
