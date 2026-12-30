"""Sóng Elliott, Bài 16 (spec 2026-12-28-song-elliott-design.md): chasing a close over MA30 or waiting, the "perfect" breakout, a hot longer or shorter frame
at a break, and the bounce of a fall that turns red again."""

import random
from datetime import date, timedelta

from investment_agent.domain.donchian import big_body, edges, first_outs
from investment_agent.domain.elliott_breaks import place, smooth
from investment_agent.domain.elliott_strength import hot_at, strength_moments
from investment_agent.domain.pullback import averages, bounces, dips, heiken
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE
from investment_agent.market.indicators import rsi

IDS = {"ell_chase": "worse", "ell_chase_cross": "better", "ell_three_steps": "better", "ell_hot_week": "worse", "ell_hot_day": "worse", "ell_bounce_near": "worse", "ell_bounce_base": "worse"}


def candles(closes, wick=0.2):
    opens = [closes[0], *closes[:-1]]
    return {"open": opens, "high": [max(o, c) + wick for o, c in zip(opens, closes)], "low": [min(o, c) - wick for o, c in zip(opens, closes)], "close": closes}


def weeks_of(day):
    ends = list(range(4, len(day["close"]), 5))
    return ends, {"open": [day["open"][e - 4] for e in ends], "high": [max(day["high"][e - 4:e + 1]) for e in ends], "low": [min(day["low"][e - 4:e + 1]) for e in ends], "close": [day["close"][e] for e in ends]}


def told(day):
    return strength_moments(day, *weeks_of(day), rsi(day["close"]))


def walk(n=2500, seed=8):
    rng, c = random.Random(seed), [100.0]
    for _ in range(n - 1):
        c.append(c[-1] * (1 + rng.gauss(0.0003, 0.018)))
    return candles(c, 0.4)


def test_the_sixteenth_lessons_rules_are_events():
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 16"} == IDS
    assert set(told(walk(200))) == set(IDS) and not set(IDS) & STATES
    assert set(IDS) - BY_CANDLE == {"ell_chase"}


FALL, UP = [200 - 0.5 * k for k in range(80)], [161 + 1.5 * k for k in range(1, 16)]


def test_a_chase_is_the_first_close_over_the_base_before_the_short_averages_and_the_wait_ends_at_their_cross():
    day = candles(FALL + UP)
    got, (fast, middle, base), c = told(day), averages(day["close"]), day["close"]
    chase, = got["ell_chase"]
    assert c[chase] > base[chase] and c[chase - 1] <= base[chase - 1] and min(fast[chase], middle[chase]) <= base[chase]
    cross, = got["ell_chase_cross"]
    assert cross > chase and min(fast[cross], middle[cross]) > base[cross] and min(fast[cross - 1], middle[cross - 1]) <= base[cross - 1]
    assert told(candles(FALL))["ell_chase"] == []


def test_a_bounce_is_a_dip_turned_over():
    rise = [50 + 0.5 * i for i in range(80)]
    near, base = rise + [87.5, 86.0, 86.0, 87.5, 89.5, 91.0], rise + [86.0, 82.0, 79.0, 80.0, 84.0, 88.0, 91.0]
    for closes, depth, rule in ((near, "near", "ell_bounce_near"), (base, "base", "ell_bounce_base")):
        up, down = candles(closes), candles([200 - x for x in closes])
        got = bounces(*(down[k] for k in ("open", "high", "low", "close")))
        assert got == dips(*(up[k] for k in ("open", "high", "low", "close"))) and got[-1]["depth"] == depth
        assert told(down)[rule] == [d["end"] for d in got if d["depth"] == depth and d["end"] is not None]


def test_the_breaks_read_the_other_frame_only_when_finished():
    day = walk()
    got, (ends, week), c, h, low = told(day), weeks_of(day), day["close"], day["high"], day["low"]
    daily, weekly = smooth(place(h, low, c, 13), 8), smooth(place(week["high"], week["low"], week["close"], 13), 8)
    outs = [k for k, way in first_outs(edges(h, low), c) if way == "up"]
    seen = lambda k: weekly[(k + 1) // 5 - 1]  # noqa: E731
    assert got["ell_hot_week"] and got["ell_hot_week"] == [k for k in outs if k >= 4 and seen(k) is not None and seen(k) > 80]
    assert got["ell_hot_day"] and got["ell_hot_day"] == [ends[k] for k, way in first_outs(edges(week["high"], week["low"]), week["close"]) if way == "up" and daily[ends[k]] > 80]
    (fast, middle, base), (a, z), strong = averages(c), heiken(day["open"], h, low, c), rsi(c)
    assert got["ell_three_steps"] and got["ell_three_steps"] == [
        k for k in outs if k >= 30 and big_body(day["open"], c, k, "up") and z[k] > a[k] and z[k] > max(fast[k], middle[k]) and min(fast[k], middle[k]) > base[k] and strong[k] < 80 and daily[k] < 80]


def test_the_chart_reads_the_other_frame_as_the_rules_do():
    day = walk()
    got, (ends, week) = told(day), weeks_of(day)
    outs = {way_of: [k for k, way in first_outs(edges(b["high"], b["low"]), b["close"]) if way == "up"] for way_of, b in (("day", day), ("week", week))}
    assert [k for k in outs["day"] if hot_at(day, ends, week, k, weekly=False)] == got["ell_hot_week"]
    assert [ends[k] for k in outs["week"] if hot_at(day, ends, week, k, weekly=True)] == got["ell_hot_day"]
    assert hot_at(day, ends, week, 60, weekly=False) is None and hot_at(day, ends, week, 2, weekly=True) is None   # too few bars to say


def test_without_opens_only_what_needs_no_candle_body_is_told():
    day = walk()
    bare = told(day) | strength_moments(day | {"open": None}, *weeks_of(day), rsi(day["close"]))
    assert {k for k, v in bare.items() if v} == {"ell_chase", "ell_hot_week", "ell_hot_day"}


def test_the_check_tells_them_on_real_days():
    day = walk()
    days, d = [], date(2016, 1, 4)
    while len(days) < len(day["close"]):
        days += [d.isoformat()] if d.weekday() < 5 else []
        d += timedelta(days=1)
    got = _moments({"days": days, **day, "volume": [1e6] * len(days), "value": [5e10] * len(days)})
    assert all(got[rule] for rule in IDS)
