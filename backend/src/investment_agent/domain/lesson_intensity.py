"""The rules of the advanced course's Bài 03 (spec 2026-12-28-nhip-chinh-design.md) for Kiểm chứng quy tắc kỹ thuật: EMA6, MA10 and MA30 in order
with a Heiken Ashi candle beyond them, the dips of a rise, and the month's RSI and Stochastic. Each session is one it was known at."""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Sequence

from investment_agent.market.indicators import rsi

from .pullback import BASE, averages, dips, heiken
from .moving_averages import sma

APART = 4               # weeks without the order before it is told again
STRONG, HOT = 60, 85    # the month's RSI that lets a week's rise run; the month's Stochastic with no room left
SPAN, SMOOTH = 14, 3


def stochastic(high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> list[float | None]:
    """%K of SPAN bars, averaged over SMOOTH; a range of nothing is its middle."""
    place = []
    for i in range(SPAN - 1, len(close)):
        top, bottom = max(high[i - SPAN + 1:i + 1]), min(low[i - SPAN + 1:i + 1])
        place.append(50.0 if top == bottom else (close[i] - bottom) / (top - bottom) * 100)
    return ([None] * (SPAN - 1) + sma(place, SMOOTH))[:len(close)]


def stacks(opens: Sequence[float], high: Sequence[float], low: Sequence[float], close: Sequence[float]) -> tuple[list[int], list[int]]:
    """The bars at which the whole order first holds, up and down: a green candle over EMA6 > MA10 > MA30, or a red one under them the other way."""
    (starts, ends), (fast, middle, base) = heiken(opens, high, low, close), averages(close)
    up = [b is not None and z > a and min(a, z) > f > m > b for a, z, f, m, b in zip(starts, ends, fast, middle, base)]
    down = [b is not None and z < a and max(a, z) < f < m < b for a, z, f, m, b in zip(starts, ends, fast, middle, base)]
    first = lambda held: [k for k in range(BASE, len(held)) if held[k] and not any(held[k - APART:k])]  # noqa: E731
    return first(up), first(down)


def first_crosses(close: Sequence[float]) -> list[int]:
    """The bars at which EMA6 passes over MA10 while both are still under MA30: the lesson's first wave."""
    fast, middle, base = averages(close)
    return [k for k in range(BASE, len(close)) if fast[k - 1] <= middle[k - 1] and fast[k] > middle[k] and middle[k] < base[k] and fast[k] < base[k]]


def intensity_moments(day: dict, ends: Sequence[int], week: dict, months: Sequence[int], month: dict) -> dict[str, list[int]]:
    """day, week, month: {"open", "high", "low", "close"}, "open" None when a session has none; ends, months: the last session of each finished
    week and month. Without opens only the rules on closes, highs and lows are told."""
    hot = stochastic(month["high"], month["low"], month["close"])
    out = {"ti_day_wave1": first_crosses(day["close"]), "month_sto85": [i for i, v in zip(months, hot) if v is not None and v >= HOT]}
    if day["open"] is None:
        return out
    strength = rsi(month["close"])
    of_month = lambda i: strength[k - 1] if (k := bisect_right(months, i)) else None  # noqa: E731
    up, down = stacks(*(week[k] for k in ("open", "high", "low", "close")))
    (starts, stops), (fast, middle, base) = heiken(*(week[k] for k in ("open", "high", "low", "close"))), averages(week["close"])
    over = [b is not None and min(f, m) > b for f, m, b in zip(fast, middle, base)]
    ended = [d for d in dips(*(day[k] for k in ("open", "high", "low", "close"))) if d["end"] is not None]
    return out | {"ti_week_up": [ends[k] for k in up], "ti_week_down": [ends[k] for k in down],
                  "ti_week_month": [ends[k] for k in up if (of_month(ends[k]) or 0) > STRONG],
                  "ti_week_wave3": [ends[k] for k in range(BASE, len(ends)) if over[k] and not over[k - 1] and stops[k] > starts[k]],
                  "ti_dip_near": [d["end"] for d in ended if d["depth"] == "near"], "ti_dip_base": [d["end"] for d in ended if d["depth"] == "base"]}
