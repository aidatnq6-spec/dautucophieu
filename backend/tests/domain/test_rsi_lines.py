"""RSI with its MA9 and EMA45 (Elliott, Bài 22; spec 2026-12-28-song-elliott-design.md)."""

import random

import pytest

from investment_agent.domain.moving_averages import sma
from investment_agent.domain.pullback import averages, heiken, layers
from investment_agent.domain.rsi_lines import agreement_moments, base_returns, lines, sides
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE
from investment_agent.market.indicators import ema, rsi

IDS = {"ell_agree_up": "better", "ell_agree_down": "worse", "ell_agree_week_up": "better", "ell_agree_week_down": "worse", "ell_rsi_base": "better", "ell_rsi_under": "worse"}


def candles(closes, wick=0.4):
    opens = [closes[0], *closes[:-1]]
    return {"open": opens, "high": [max(o, c) + wick for o, c in zip(opens, closes)], "low": [min(o, c) - wick for o, c in zip(opens, closes)], "close": closes}


def weeks_of(day):
    ends = list(range(4, len(day["close"]), 5))
    return ends, {"open": [day["open"][e - 4] for e in ends], "high": [max(day["high"][e - 4:e + 1]) for e in ends], "low": [min(day["low"][e - 4:e + 1]) for e in ends], "close": [day["close"][e] for e in ends]}


def walk(n=2500, seed=8):
    rng, c = random.Random(seed), [100.0]
    for _ in range(n - 1):
        c.append(c[-1] * (1 + rng.gauss(0.0003, 0.018)))
    return candles(c)


def told(day):
    ends, week = weeks_of(day)
    return agreement_moments(day, ends, week, rsi(day["close"]), rsi(week["close"]))


def test_the_two_averages_are_of_the_rsi_itself_and_start_once_they_have_their_bars():
    strength = rsi(walk(200)["close"])
    fast, base = lines(strength)
    assert len(fast) == len(base) == 200
    assert fast[21] is None and fast[22] == pytest.approx(sum(strength[14:23]) / 9)
    assert base[57] is None and base[58] == pytest.approx(sum(strength[14:59]) / 45) and base[-1] == pytest.approx(ema(strength[14:], 45)[-1])
    assert lines([None] * 14) == ([None] * 14, [None] * 14) and lines([]) == ([], [])


def test_a_side_needs_the_whole_order():
    assert sides([60, 60, 40, 40, 50, None], [55, 65, 45, 35, 50, 1], [50, 50, 50, 50, 50, 1]) == ["up", None, "down", None, None, None]


def test_the_layers_are_a_candle_of_the_colour_wholly_beyond_the_three_averages():
    day = walk(400)
    got, (starts, ends), (fast, middle, base) = layers(*day.values()), heiken(*day.values()), averages(day["close"])
    assert got[:29] == [None] * 29 and {"up", "down", None} == set(got)
    for k in range(29, 400):
        assert (got[k] == "up") == (ends[k] > starts[k] > fast[k] > middle[k] > base[k])
        assert (got[k] == "down") == (ends[k] < starts[k] < fast[k] < middle[k] < base[k])


def test_the_return_to_the_base_line_is_the_cross_back_over_the_short_one():
    base = [50.0] * 20
    strength = [62, 63, 64, 62, 58, 54, 52, 51, 53, 57, 60, 61]
    fast = [60, 61, 62, 62, 61, 60, 58, 56, 55, 54, 55, 56]
    assert base_returns(strength, fast, base[:12]) == []            # twelve bars must have been read before it
    pad = [55.0] * 12
    more = lambda s=strength, f=fast: base_returns(pad + s, [56.0] * 12 + f, [50.0] * 24)  # noqa: E731
    assert more() == [12 + 9]
    assert more([v if v > 55 else 56 for v in strength]) == []       # it never came near the base line
    assert more([40 if v == 51 else v for v in strength]) == []      # it fell far through it
    assert more([min(v, 59) for v in strength]) == []                # it had not been strong


def test_the_rules_of_the_lesson_are_events():
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 22"} == IDS
    assert not set(IDS) & STATES and set(IDS) - BY_CANDLE == {"ell_rsi_base"}


def test_agreement_is_told_when_it_first_holds_and_a_bounce_only_under_the_base_in_a_falling_week():
    day = walk()
    got, (ends, week), strength = told(day), weeks_of(day), rsi(day["close"])
    assert set(got) == set(IDS) and all(got.values())
    side, order = sides(strength, *lines(strength)), layers(*day.values())
    whole = [a if a == b else None for a, b in zip(side, order)]
    for way in ("up", "down"):
        assert got[f"ell_agree_{way}"] == [k for k in range(30, 2500) if whole[k] == way and way not in whole[max(0, k - 10):k]]
        weekly = [a if a == b else None for a, b in zip(sides(rsi(week["close"]), *lines(rsi(week["close"]))), layers(*week.values()))]
        assert got[f"ell_agree_week_{way}"] == [ends[k] for k in range(30, 500) if weekly[k] == way and way not in weekly[max(0, k - 4):k]]
    base, under = lines(strength)[1], sma(day["close"], 30)
    for k in got["ell_rsi_under"]:
        assert strength[k - 1] <= base[k - 1] and strength[k] > base[k] and day["close"][k] < under[k]


def test_without_opening_prices_only_the_rule_on_closes_is_told():
    day = walk()
    ends, week = weeks_of(day)
    got = agreement_moments(day | {"open": None}, ends, week | {"open": None}, rsi(day["close"]), rsi(week["close"]))
    assert got == {"ell_rsi_base": told(day)["ell_rsi_base"]}


def test_the_rules_reach_the_checks():
    from datetime import date, timedelta
    day = walk()
    days = [d.isoformat() for i in range(3600) if (d := date(2015, 1, 5) + timedelta(days=i)).weekday() < 5][:2500]
    out = _moments(day | {"days": days, "volume": [1e6] * 2500, "value": [5e10] * 2500})
    assert out["ell_agree_up"] == [i for i in told(day)["ell_agree_up"] if i >= 120] and out["ell_agree_week_down"]


def test_now_reads_the_last_finished_day_and_week_and_waits_for_the_long_average():
    from datetime import date, datetime, timedelta

    from investment_agent.domain.rsi_lines import strength_now
    day = walk(700)
    days = [d for i in range(1100) if (d := date(2024, 1, 1) + timedelta(days=i)).weekday() < 5][:700]
    rows = list(zip(days, *day.values()))
    wednesday = next(i for i in range(690, 700) if days[i].weekday() == 2)
    rows, at = rows[:wednesday + 1], datetime.combine(days[wednesday], datetime.min.time()).replace(hour=16)
    out = strength_now(rows, at)
    closes = [r[4] for r in rows]
    fast, base = lines(rsi(closes))
    assert (out["day"]["rsi"], out["day"]["fast"], out["day"]["base"]) == tuple(round(v[-1], 1) for v in (rsi(closes), fast, base))
    assert out["day"]["side"] == sides(rsi(closes), fast, base)[-1] and out["day"]["layers"] == layers(*([r[k] for r in rows] for k in range(1, 5)))[-1]
    ends, week = weeks_of(day)                      # the walk starts on a Monday, so each five sessions are a week
    done = [k for k, e in enumerate(ends) if e < wednesday - 2]
    weekly = rsi([week["close"][k] for k in done])
    assert out["week"]["rsi"] == round(weekly[-1], 1) and out["week"]["bar"] == days[ends[done[-1]] - 4].isoformat()
    assert out["week"]["layers"] == layers(*(v[:len(done)] for v in week.values()))[-1]
    assert strength_now(rows[:58], at)["day"] is None and strength_now(rows[:59], at)["day"] is not None and strength_now(rows[:200], at)["week"] is None
    assert strength_now([], at) == {"day": None, "week": None}
