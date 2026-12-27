"""The moments DHE Bài 08 speaks of, for Kiểm chứng quy tắc kỹ thuật (spec 2026-12-27-kiem-chung-quy-tac-design.md): a quiet retest of a deep low
that passes the rebound, a break on heavy volume, the medium-term filters and entries, distribution candles, and breaks of large and middling
tickers. Every moment uses only what was known on that session."""

from __future__ import annotations

from bisect import bisect_right
from collections import defaultdict
from datetime import date

from investment_agent.market.indicators import macd

from .moving_averages import sma, weeks
from .retest import QUIET, setups, volume_share

BASE = 20                       # sessions the volume is set beside
LOUD, STRONG = 2.0, 1.5         # times the usual volume: a break, a strong day or a distribution candle
DAY, DAY_MOST = 0.05, 0.075     # a strong day's rise; over HOSE's limit it is no session of trading
APART = 5                       # sessions between two strong days; the reach of two distribution candles
SIZE_BACK, FEW = 60, 30         # sessions the traded value is summed over; tickers a day needs before a third is named


def _up(closes: list[float]) -> list[bool | None]:
    return [None if s is None else a > s for a, s in zip(*macd(closes))]


def _usual(volume: list[float], i: int) -> float:
    return sum(volume[i - BASE:i]) / BASE if i >= BASE else 0.0


def retest_passed(close: list[float], volume: list[float], pivots: list[dict]) -> list[int]:
    out = set()
    for s in setups(close, pivots):
        share = volume_share(volume, s["low"]["at"], s["test"]["at"], s["out"]) if s["how"] == "passed" else None
        if share is not None and share < QUIET:
            out.add(s["out"])
    return sorted(out)


def loud(volume: list[float], sessions: list[int]) -> list[int]:
    return [i for i in sessions if (u := _usual(volume, i)) and volume[i] >= LOUD * u]


def medium_term(days: list[str], close: list[float], sessions: range) -> dict[str, list[int]]:
    """month_filter: monthly MACD over its signal, close over MA50 over MA200, at the sessions given; week_turn: a finished week turning the weekly
    MACD up; week_second: the second and later such weeks inside one rising spell of the finished months."""
    rows = [(date.fromisoformat(d), c) for d, c in zip(days, close)]
    done = weeks(rows)
    months = [i for i in range(len(rows) - 1) if (rows[i + 1][0].year, rows[i + 1][0].month) != (rows[i][0].year, rows[i][0].month)]
    monthly, weekly = _up([close[i] for i in months]), _up([c for *_, c in done])
    rising = lambda i: bool((k := bisect_right(months, i)) and monthly[k - 1])  # noqa: E731
    fast, slow = sma(close, 50), sma(close, 200)
    out = defaultdict(list)
    out["month_filter"] = [i for i in sessions if slow[i] is not None and close[i] > fast[i] > slow[i] and rising(i)]
    turns, was = 0, False
    for k in range(1, len(done)):
        i = done[k][0]
        here, turned = rising(i), weekly[k] is True and weekly[k - 1] is False
        turns = 0 if not here else turns if was else int(weekly[k] is True)
        if turned:
            out["week_turn"].append(i)
            if here and was:
                turns += 1
                if turns >= 2:
                    out["week_second"].append(i)
        was = here
    return dict(out)


def strong_days(close: list[float], volume: list[float]) -> list[int]:
    out = []
    for i in range(BASE, len(close)):
        if DAY <= close[i] / close[i - 1] - 1 <= DAY_MOST and volume[i] >= STRONG * _usual(volume, i) and (not out or i - out[-1] >= APART):
            out.append(i)
    return out


def distribution(high: list[float], low: list[float], close: list[float], volume: list[float]) -> list[int]:
    """The second of two sessions within APART that ran up over 1%, closed in the lower two fifths of a range of 2% or more, on STRONG volume."""
    out, last = [], None
    for i in range(BASE, len(close)):
        span = high[i] - low[i]
        if span / close[i] >= 0.02 and (high[i] - close[i]) / span >= 0.6 and high[i] > close[i - 1] * 1.01 and volume[i] >= STRONG * _usual(volume, i):
            if last is not None and i - last <= APART:
                out.append(i)
            last = i
    return out


def size_thirds(stocks: dict[str, dict], wanted: dict[str, set[int]]) -> dict[str, dict[int, str]]:
    """Ticker -> session -> "large", "middle" or "small": its third by value traded over the SIZE_BACK sessions before, among the tickers of the day."""
    needed = {stocks[s]["days"][i] for s, at in wanted.items() for i in at}
    days: dict[str, list[tuple[float, str, int]]] = defaultdict(list)
    for s, b in stocks.items():
        total = 0.0
        for i, v in enumerate(b["value"]):
            if i >= SIZE_BACK and b["days"][i] in needed:
                days[b["days"][i]].append((total, s, i))
            total += v - (b["value"][i - SIZE_BACK] if i >= SIZE_BACK else 0)
    out: dict[str, dict[int, str]] = defaultdict(dict)
    for rows in days.values():
        if len(rows) < FEW:
            continue
        rows.sort()
        third = len(rows) // 3
        for k, (_, s, i) in enumerate(rows):
            out[s][i] = "small" if k < third else "large" if k >= len(rows) - third else "middle"
    return out
