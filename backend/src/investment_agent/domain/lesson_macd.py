"""The rules of the advanced course's Bài 02 (spec 2026-12-28-phan-ky-macd-tuan-design.md) for Kiểm chứng quy tắc kỹ thuật: weekly MACD divergences
and their Confirm level, and the 20-week Donchian channel. Each session is one it was known at."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from investment_agent.market.indicators import macd

from .donchian import SPAN, edges, narrower, size
from .macd_divergence import moments

LOUD = 1.5   # a week's volume against the mean of the SPAN weeks before it
HOT = 70     # daily RSI, on the whole number shown


def channel_moments(ends: Sequence[int], high: Sequence[float], low: Sequence[float], closes: Sequence[float], volume: Sequence[float], strength: Sequence[float | None],
                    trend: Callable[[int], str | None]) -> dict[str, list[int]]:
    """high, low, closes, volume: by finished week, each ended by session `ends`; strength: daily RSI. A break is the first weekly close over the
    channel of the weeks before it in SPAN weeks. dc_mid: in a rise the week touches the middle line, after a close above it."""
    out: dict[str, list[int]] = {"dc_narrow_up": [], "dc_loud_up": [], "dc_hot": [], "dc_mid": []}
    lines, last = edges(high, low), -SPAN
    for k in range(SPAN, len(ends)):
        up, down = lines[k - 1]
        if (older := lines[k - 2]) and closes[k - 1] > sum(older) / 2 and low[k] <= (up + down) / 2 and trend(ends[k]) == "up":
            out["dc_mid"].append(ends[k])
        if closes[k] <= up or k - last < SPAN:
            continue
        last, rsi = k, strength[ends[k]]
        if size(narrower(lines, k - 1)) == "narrow":
            out["dc_narrow_up"].append(ends[k])
        if (usual := sum(volume[k - SPAN:k]) / SPAN) > 0 and volume[k] >= LOUD * usual:
            out["dc_loud_up"].append(ends[k])
        if rsi is not None and int(rsi + 0.5) >= HOT:
            out["dc_hot"].append(ends[k])
    return out


def macd_moments(closes: Sequence[float], ends: Sequence[int], weekly: Sequence[float], pivots: Sequence[dict]) -> dict[str, list[int]]:
    """closes: daily; ends, weekly: the last session of each finished week and its close."""
    got = moments(closes, ends, macd(weekly)[0], pivots)
    return {"macd_div_high": got["high"], "macd_div_high_lost": got["high_passed"], "macd_div_low": got["low"], "macd_div_low_ok": got["low_passed"]}
