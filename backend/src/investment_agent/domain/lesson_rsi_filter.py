"""The RSI rules of the advanced course's Bài 04 (spec 2026-12-28-rsi-pha-dinh-design.md) for Kiểm chứng quy tắc kỹ thuật: 40 to 60 is the contested
zone, a weekly MACD cross inside it is noise, a break of an old high is not chased while RSI is overbought and counts only when RSI breaks its own
high too. Closes only; each session is one it was known at."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable, Iterable, Sequence

from investment_agent.market.indicators import macd

from .divergence import BESIDE
from .lesson_rsi import HIGH, LOW

HOT, COOL, WAIT = 70, 60, 40   # daily RSI on the whole number shown; the level it cools under; sessions waited for that


def is_hot(strength: float | None) -> bool:
    return strength is not None and int(strength + 0.5) >= HOT


def break_moments(strength: Sequence[float | None], breaks: Sequence[dict], trend: Callable[[int], str | None]) -> dict[str, list[int]]:
    """breaks: of domain.breakouts. A session that passes several highs is one moment, set against the farthest."""
    far: dict[int, dict] = {}
    for p in breaks:
        i = p["closed"]
        if p["kind"] == "high" and i is not None and strength[i] is not None and (i not in far or p["price"] > far[i]["price"]):
            far[i] = p
    out: dict[str, list[int]] = {"rsi_break_hot": [], "rsi_break_cool": [], "rsi_break_wait": [], "rsi_break_weak": []}
    waited = set()
    for i, p in sorted(far.items()):
        if is_hot(strength[i]):
            out["rsi_break_hot"].append(i)
            waited.add(next((j for j in range(i + 1, min(len(strength), i + WAIT + 1)) if strength[j] < COOL), None))
        else:
            out["rsi_break_cool"].append(i)
        top = max((v for v in strength[max(0, p["at"] - BESIDE):p["at"] + BESIDE + 1] if v is not None), default=None)
        if top is not None and strength[i] <= top and trend(i) == "down":
            out["rsi_break_weak"].append(i)
    out["rsi_break_wait"] = sorted(waited - {None})
    return out


def filter_moments(strength: Sequence[float | None], ends: Sequence[int], weekly: Sequence[float], weekly_rsi: Sequence[float | None], breaks: Sequence[dict],
                   trend: Callable[[int], str | None], grid: Iterable[int]) -> dict[str, list[int]]:
    """strength: daily RSI; ends, weekly, weekly_rsi: the last session, close and RSI of each finished week; grid: the sessions a state is read at."""
    contested = lambda v: v is not None and LOW <= v < HIGH  # noqa: E731
    line, signal = macd(weekly)
    grid = list(grid)
    return break_moments(strength, breaks, trend) | {
        "rsi_d_mid": [i for i in grid if contested(strength[i])],
        "rsi_w_mid": [i for i in grid if (k := bisect_right(ends, i)) and contested(weekly_rsi[k - 1])],
        "rsi_d40_cross": [i for i in range(1, len(strength)) if strength[i - 1] is not None and strength[i - 1] >= LOW > strength[i]],
        "rsi_w_macd_mid": [ends[k] for k in range(1, len(ends)) if signal[k - 1] is not None and line[k - 1] >= signal[k - 1] and line[k] < signal[k] and contested(weekly_rsi[k])]}
