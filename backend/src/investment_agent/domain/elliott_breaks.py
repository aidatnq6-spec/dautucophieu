"""Sóng Elliott, Bài 14 (spec 2026-12-28-song-elliott-design.md): the lesson's four steps before a buy, Williams %R of 20 sessions over its middle, the short
Stochastic crossing up in phase, and a flat lower edge of the Donchian channel lost; from the Donchian lesson, a flat upper edge passed while RSI is overbought. Events only, each known on its day; they are measured, not followed."""

from __future__ import annotations

from collections.abc import Sequence

from investment_agent.market.indicators import macd, rsi

from .donchian import LEVEL, SPAN, big_body, edges, first_outs, level_for
from .lesson_rsi_filter import is_hot
from .moving_averages import sma

MIDDLE = 50
SHORT, LONG = (7, 3, 5), (13, 8)   # %K, its smoothing (and the signal's); the lesson writes "3, 7, 5" and "8, 13" without saying which is which
RECENT = 5                         # sessions in which the short one "has just" crossed up


def place(high: Sequence[float], low: Sequence[float], close: Sequence[float], span: int) -> list[float | None]:
    """Where the close stands in the range of `span` sessions, 0 to 100: Stochastic %K, and Williams %R + 100."""
    out: list[float | None] = [None] * min(span - 1, len(close))
    for i in range(span - 1, len(close)):
        top, bottom = max(high[i - span + 1:i + 1]), min(low[i - span + 1:i + 1])
        out.append(50.0 if top == bottom else (close[i] - bottom) / (top - bottom) * 100)
    return out


def smooth(line: Sequence[float | None], n: int) -> list[float | None]:
    """The mean of n values, from the first that has them all."""
    skip = next((i for i, v in enumerate(line) if v is not None), len(line))
    return [None] * skip + list(sma(list(line[skip:]), n))


def rising(line: Sequence[float | None], i: int) -> bool:
    return i > 0 and line[i - 1] is not None and line[i] > line[i - 1]


def crosses_up(line: Sequence[float | None], signal: Sequence[float | None]) -> list[int]:
    return [i for i in range(1, len(line)) if signal[i - 1] is not None and line[i - 1] <= signal[i - 1] and line[i] > signal[i]]


def break_moments(opens: Sequence[float] | None, high: Sequence[float], low: Sequence[float], closes: Sequence[float]) -> dict[str, list[int]]:
    """Without opens the rules that need the candle's body are not told."""
    line, signal = macd(list(closes))
    strength = rsi(list(closes))
    fast, slow = place(high, low, closes, 5), place(high, low, closes, SPAN)
    short, long_ = smooth(place(high, low, closes, SHORT[0]), SHORT[1]), smooth(place(high, low, closes, LONG[0]), LONG[1])
    lines, crossed = edges(high, low), crosses_up(short, smooth(short, SHORT[2]))
    outs, recent = first_outs(lines, closes), set(crossed)
    flat = [(i, way) for i, way in outs if level_for(lines, i - 1, way) >= LEVEL]
    in_phase = lambda i, over: signal[i] is not None and over and rising(long_, i)  # noqa: E731

    def four(i: int) -> bool:
        return (bool(big_body(opens, closes, i, "up")) and all(w[i] > MIDDLE and rising(w, i) for w in (fast, slow))
                and in_phase(i, signal[i] is not None and (line[i] > 0 or line[i] > signal[i])) and any(k in recent for k in range(i - RECENT + 1, i + 1)))
    return {"ell_four_steps": [i for i, way in flat if way == "up" and four(i)] if opens else [],
            "ell_edge_hot": [i for i, way in flat if way == "up" and is_hot(strength[i]) and big_body(opens, closes, i, "up")] if opens else [],
            "ell_wr_middle": [i for i in range(SPAN - 1 + SPAN, len(closes)) if slow[i] > MIDDLE and all(v <= MIDDLE for v in slow[i - SPAN:i])],
            "ell_sto_phase": [i for i in crossed if in_phase(i, signal[i] is not None and line[i] > signal[i])],
            "ell_flat_lost": [i for i, way in flat if way == "down"]}
