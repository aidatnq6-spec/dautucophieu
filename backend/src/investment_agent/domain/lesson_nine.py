"""The moments DHE Bài 09 speaks of, for Kiểm chứng quy tắc kỹ thuật (spec 2026-12-27-kiem-chung-quy-tac-design.md): the lesson's strategies read
from the week and its MACD, the four signs of Sáu bước, a market going nowhere, a week closed under MA10 or only dipped there, a steep rise and
leaving it on MA10, and a deep low at a level more than a year old. Every moment uses only what was known on that session."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from investment_agent.market.indicators import macd

from .bad_signs import signs
from .moving_averages import sma, week_states, weeks
from .price_room import levels_around
from .sideways import FLAT, kept_share

CLEAR = 0.25                  # kept this share of the way walked in 60 sessions: a clear rise
NEAR_TOP = 0.05               # an old high this near over the price keeps the lesson from buying at once
MANY_SIGNS = 3
STEEP, STEEP_BACK, APART = 0.30, 20, 20   # rise and sessions in place of the lesson's angle, which changes with the chart's shape
DEEP, YEAR, AT_LEVEL = -0.25, 250, 0.05   # under the high of a year; sessions; this near an old turn


def _places(days: list[str], close: list[float], pivots: list[dict], sessions: range, out: dict) -> None:
    done = weeks([(date.fromisoformat(d), c) for d, c in zip(days, close)])
    weekly = [c for *_, c in done]
    states, average = week_states(weekly), sma(close, 50)
    place = [None if s is None else a > 0 for a, s in zip(*macd(weekly))]
    k, known = 0, 0
    for i in sessions:
        while k < len(done) and done[k][0] <= i:
            k += 1
        while known < len(pivots) and pivots[known]["known"] <= i:
            known += 1
        state, over = (states[k - 1], place[k - 1]) if k else (None, None)
        above, below = levels_around(pivots[:known], close[i])
        found = signs(close[i], average=average[i], above=above, below=below, week=state)
        if None not in found.values() and sum(found.values()) >= MANY_SIGNS:
            out["signs_three"].append(i)
        share = kept_share(close, i)
        if share is not None and abs(share) < FLAT:
            out["flat60"].append(i)
        elif share is not None and share >= CLEAR:
            out["clear_rise"].append(i)
        if state is None or over is None:
            continue
        if over and state == "up" and (above is None or above["price"] / close[i] - 1 >= NEAR_TOP):
            out["steps_buy"].append(i)
        elif over and state == "down":
            out["steps_dip"].append(i)
        elif not over:
            out["steps_sell" if state == "down" else "steps_bounce"].append(i)


def _weekly_line(days: list[str], low: list[float], close: list[float], out: dict) -> None:
    done = weeks([(date.fromisoformat(d), c) for d, c in zip(days, close)])
    line = sma([c for *_, c in done], 10)
    for k in range(1, len(done)):
        if line[k - 1] is None or done[k - 1][2] <= line[k - 1]:
            continue
        i = done[k][0]
        if done[k][2] < line[k]:
            out["week_ma10_lost"].append(i)
        elif min(low[done[k - 1][0] + 1:i + 1]) < line[k]:
            out["week_ma10_wick"].append(i)


def _steep(close: list[float], out: dict) -> None:
    line, last = sma(close, 10), -APART
    for i in range(STEEP_BACK, len(close)):
        if i - last < APART or close[i] / close[i - STEEP_BACK] - 1 < STEEP:
            continue
        last = i
        out["steep_rise"].append(i)
        left = next((j for j in range(i + 1, min(len(close), i + 120)) if line[j] is not None and close[j] < line[j]), None)
        if left is not None and left not in out["steep_ma10_lost"]:
            out["steep_ma10_lost"].append(left)


def _old_support(close: list[float], pivots: list[dict], out: dict) -> None:
    """A low known today, 25% under the year's high, within 5% of a turn over a year older, and the third of a falling run of lows."""
    for x, p in enumerate(pivots):
        i = p["known"]
        if p["kind"] != "low" or i < YEAR or p["price"] / max(close[i - YEAR:i + 1]) - 1 > DEEP:
            continue
        lows = [q["price"] for q in pivots[:x + 1] if q["kind"] == "low"][-3:]
        if len(lows) == 3 and lows[0] > lows[1] > lows[2] and any(q["at"] < p["at"] - YEAR and abs(q["price"] / p["price"] - 1) <= AT_LEVEL for q in pivots[:x]):
            out["old_support"].append(i)


def step_moments(days: list[str], low: list[float], close: list[float], pivots: list[dict], sessions: range) -> dict[str, list[int]]:
    out: dict[str, list[int]] = defaultdict(list)
    _places(days, close, pivots, sessions, out)
    _weekly_line(days, low, close, out)
    _steep(close, out)
    _old_support(close, pivots, out)
    return dict(out)
