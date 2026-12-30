"""Sóng Elliott, Bài 15 (spec 2026-12-28-song-elliott-design.md): the lesson's safest buy, the daily MACD turning over its signal while the monthly and the
weekly one rise. Told beside what was measured, never as a reminder to buy."""

from __future__ import annotations

from collections.abc import Sequence

from investment_agent.market.indicators import macd


def known(values: Sequence, ends: Sequence[int], n: int) -> list:
    """For each of n sessions the value of the newest longer bar that has ended by it; ends: the last session of each bar."""
    out, k = [], -1
    for i in range(n):
        while k + 1 < len(ends) and ends[k + 1] <= i:
            k += 1
        out.append(values[k] if k >= 0 else None)
    return out


def golden(closes: Sequence[float], week_ends: Sequence[int], month_ends: Sequence[int]) -> list[int]:
    """A month rises with its MACD over zero or over its signal, a week with it over its signal, as the lesson says; finished ones only."""
    line, signal = macd(list(closes))
    month = known([None if s is None else a > 0 or a > s for a, s in zip(*macd([closes[i] for i in month_ends]))], month_ends, len(closes))
    week = known([None if s is None else a > s for a, s in zip(*macd([closes[i] for i in week_ends]))], week_ends, len(closes))
    return [i for i in range(1, len(closes)) if month[i] and week[i] and signal[i - 1] is not None and line[i - 1] <= signal[i - 1] and line[i] > signal[i]]


def gold_now(closes: Sequence[float], week_ends: Sequence[int], month_ends: Sequence[int]) -> int | None:
    """The session of the newest one while the daily MACD has stayed over its signal since, or None."""
    line, signal = macd(list(closes))
    found = golden(closes, week_ends, month_ends)
    return found[-1] if found and all(line[i] > signal[i] for i in range(found[-1], len(closes))) else None
