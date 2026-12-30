"""Sóng Elliott, Bài 14 (spec 2026-12-28-song-elliott-design.md): the four steps before a buy, Williams %R over its middle, the short Stochastic in phase and a
flat lower edge lost."""

import random
from datetime import date, timedelta

from investment_agent.domain.donchian import edges
from investment_agent.domain.elliott_breaks import break_moments, crosses_up, place, rising, smooth
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE

IDS = {"ell_four_steps": "better", "ell_wr_middle": "better", "ell_sto_phase": "better", "ell_flat_lost": "worse"}
TOPIC = {"ell_edge_hot": "worse"}   # the Donchian lesson


def candles(closes, wick=0.5):
    opens = [closes[0], *closes[:-1]]
    return opens, [max(a, z) + wick for a, z in zip(opens, closes)], [min(a, z) - wick for a, z in zip(opens, closes)], closes


def test_the_fourteenth_lessons_four_rules_are_events_that_need_the_candles():
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 14"} == IDS
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Donchian"} == TOPIC and set(TOPIC) <= BY_CANDLE and not set(TOPIC) & STATES
    assert set(IDS | TOPIC) == set(break_moments([1.0], [1.0], [1.0], [1.0])) and not set(IDS) & STATES and set(IDS) <= BY_CANDLE


def test_the_place_in_the_range_is_percent_r_and_over_the_middle_line_of_the_channel():
    assert place([10.0, 12.0], [8.0, 9.0], [9.0, 11.0], 2) == [None, 75.0]
    assert place([5.0] * 3, [5.0] * 3, [5.0] * 3, 2) == [None, 50.0, 50.0] and place([1.0], [1.0], [1.0], 5) == [None]
    rng, c = random.Random(3), [100.0]
    for _ in range(200):
        c.append(c[-1] * (1 + rng.uniform(-0.03, 0.03)))
    _, high, low, close = candles(c)
    at, lines = place(high, low, close, 20), edges(high, low)
    assert all((v > 50) == (z > sum(e) / 2) for v, z, e in zip(at, close, lines) if v is not None)


def test_a_mean_starts_when_it_has_all_its_values_and_a_cross_is_told_once():
    assert smooth([None, 1.0, 3.0, 5.0], 2) == [None, None, 2.0, 4.0] and smooth([None], 2) == [None]
    assert crosses_up([1.0, 1.0, 3.0, 4.0], [None, 2.0, 2.0, 2.0]) == [2]
    assert rising([None, 1.0, 2.0], 2) and not rising([None, 1.0], 1)


# a rise, a rest between 119 and 121 that levels both edges, a dip inside it, then the break
RISE = [100 + k / 3 for k in range(60)]
REST = [120.0 + (0.6 if k % 2 else -0.6) for k in range(26)] + [119.6, 119.4, 119.8]


def test_the_four_steps_are_told_on_the_day_a_big_candle_passes_a_flat_edge():
    closes = [*RISE, *REST, 124.0, 125.0]
    day = len(closes) - 2
    assert break_moments(*candles(closes))["ell_four_steps"] == [day]
    opens, high, low, _ = candles(closes)
    assert break_moments([*opens[:day], 123.7, 124.0], high, low, closes)["ell_four_steps"] == []       # a small body
    assert break_moments(None, high, low, closes)["ell_four_steps"] == []                               # no body to read
    assert break_moments(*candles([*RISE, *REST[:4], 124.0]))["ell_four_steps"] == []                   # the edge has not stood ten sessions


def test_a_big_candle_over_a_flat_edge_is_the_trap_only_while_rsi_is_overbought():
    """Chuyên đề Donchian: the very break of the four steps, with RSI from 70 on the whole number shown."""
    from investment_agent.market.indicators import rsi
    hot, cool = [*RISE, *REST, 129.0, 130.0], [*RISE, *REST, 124.0]
    day = len(RISE) + len(REST)
    assert rsi(hot)[day] >= 70 > rsi(cool)[day] + 0.5
    assert break_moments(*candles(hot))["ell_edge_hot"] == [day] and break_moments(*candles(cool))["ell_edge_hot"] == []
    opens, high, low, _ = candles(hot)
    assert break_moments([*opens[:day], 128.7, 129.0], high, low, hot)["ell_edge_hot"] == []            # a small body
    assert break_moments(None, high, low, hot)["ell_edge_hot"] == []
    assert break_moments(*candles([*RISE, *REST[:4], 129.0]))["ell_edge_hot"] == []                     # the edge has not stood ten sessions


def test_a_flat_lower_edge_lost_and_a_moving_one():
    closes = [*RISE, *REST, 116.0, 115.0]
    assert break_moments(*candles(closes))["ell_flat_lost"] == [len(closes) - 2]
    assert break_moments(*candles([200 - k / 3 for k in range(30)] + [180.0]))["ell_flat_lost"] == []


def test_percent_r_is_told_over_the_middle_only_after_twenty_sessions_under_it():
    down = [200 - k for k in range(60)]
    closes = [float(v) for v in [*down, *(141 + 3 * k for k in range(8))]]
    day, = break_moments(*candles(closes))["ell_wr_middle"]
    _, high, low, _ = candles(closes)
    slow = place(high, low, closes, 20)
    assert slow[day] > 50 and all(v <= 50 for v in slow[day - 20:day])
    assert break_moments(*candles([*closes, 145.0, 160.0]))["ell_wr_middle"] == [day]


def test_the_short_stochastic_counts_only_with_macd_and_the_long_one():
    wave = [100 + k * 0.5 + (3 if k % 12 < 6 else -3) for k in range(160)]
    fall = [200 - k * 0.5 + (3 if k % 12 < 6 else -3) for k in range(160)]
    from investment_agent.market.indicators import macd
    for closes in (wave, fall):
        opens, high, low, _ = candles(closes)
        line, signal = macd(closes)
        long_ = smooth(place(high, low, closes, 13), 8)
        crossed = crosses_up(short := smooth(place(high, low, closes, 7), 3), smooth(short, 5))
        told = break_moments(opens, high, low, closes)["ell_sto_phase"]
        assert crossed and told == [i for i in crossed if signal[i] is not None and line[i] > signal[i] and long_[i] > long_[i - 1]]


def test_later_sessions_do_not_move_an_event():
    closes = [*RISE, *REST, 124.0, 125.0, *(125.0 - k for k in range(30))]
    whole = break_moments(*candles(closes))
    for n in range(len(closes) - 32, len(closes)):
        for rule, days in break_moments(*candles(closes[:n])).items():
            assert days == [d for d in whole[rule] if d < n]


def test_the_check_reads_them_from_the_tickers_own_candles():
    rng, c = random.Random(5), [100.0]
    for _ in range(1199):
        c.append(max(20.0, c[-1] * (1 + rng.uniform(-0.03, 0.0305))))
    opens, high, low, _ = candles(c)
    days = [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(1200)]
    out = _moments({"days": days, "open": opens, "close": c, "high": high, "low": low, "volume": [1000.0] * 1200, "value": [1e12] * 1200})
    assert out["ell_wr_middle"] and out["ell_sto_phase"]
