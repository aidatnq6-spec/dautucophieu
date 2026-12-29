"""Sóng Elliott, Bài 12 (spec 2026-12-28-song-elliott-design.md): MACD's cross down under zero, a rise that tires, the histogram against two lows or two
highs in a row, and Stochastic at 20 and 80 while price goes sideways."""

from datetime import date, timedelta

from investment_agent.domain.elliott_macd import crosses_down, histogram_pairs, oscillator_moments, tired, tired_since
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE

IDS = {"ell_macd_lost": "worse", "ell_macd_tired": "worse", "ell_sling_up": "better", "ell_sling_down": "worse", "ell_hist_low": "better",
       "ell_sto_low": "better", "ell_sto_high": "worse"}


def turn(kind, price, at, known):
    return {"kind": kind, "price": price, "at": at, "known": known}


def test_the_twelfth_lessons_rules_are_events():
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 12"} == IDS
    assert set(oscillator_moments([1.0], [1.0], [1.0])) == set(IDS) and not set(IDS) & (STATES | BY_CANDLE)


def test_a_cross_down_counts_only_under_zero_and_only_on_its_day():
    signal = [None, 1.0, 1.0, 1.0, -2.0, -2.0, -2.0]
    assert crosses_down([None, 2.0, 0.5, 2.0, -1.0, -3.0, -4.0], signal) == [5]     # at 2 it crosses above zero
    assert crosses_down([None, None, -3.0], [None, None, -2.0]) == []                # nothing before it to cross from


def test_a_rise_tires_while_macd_is_under_its_signal_and_falls_two_sessions_in_a_row():
    line, signal = [5.0, 6.0, 5.0, 4.0, 3.0, 3.5, 3.0, 2.0], [4.5] * 8
    assert tired(["up"] * 8, line, signal) == [False, False, False, True, True, False, False, True]
    assert tired(["mixed"] * 8, line, signal) == [False] * 8
    assert tired(["up"] * 3, [None, 5.0, 4.0], [None, None, 4.5]) == [False] * 3


def pair(kind, first, second, bars):
    """Two turns at sessions 5 and 15 of a series of 100, the opposite one between; bars: the histogram at each."""
    closes, hist = [100.0] * 20, [0.0] * 20
    hist[5], hist[15] = bars
    return histogram_pairs(closes, hist, [turn(kind, first, 5, 7), turn("high" if kind == "low" else "low", 100.0, 10, 12), turn(kind, second, 15, 17)])


def test_a_higher_low_on_a_deeper_histogram_is_a_slingshot_and_a_lower_one_on_a_shallower_is_a_hidden_divergence():
    assert pair("low", 90.0, 95.0, (-1.0, -2.0)) == {"ell_sling_up": [17], "ell_sling_down": [], "ell_hist_low": []}
    assert pair("low", 95.0, 90.0, (-2.0, -1.0)) == {"ell_sling_up": [], "ell_sling_down": [], "ell_hist_low": [17]}
    assert pair("low", 95.0, 95.0, (-2.0, -1.0))["ell_hist_low"] == [17]             # the lesson: lower or level
    assert not any(pair("low", 90.0, 95.0, (-2.0, -1.0)).values()) and not any(pair("low", 95.0, 90.0, (-1.0, -2.0)).values())


def test_a_lower_high_on_a_taller_histogram_is_the_slingshot_of_a_fall():
    assert pair("high", 110.0, 105.0, (1.0, 2.0)) == {"ell_sling_up": [], "ell_sling_down": [17], "ell_hist_low": []}
    assert not any(pair("high", 105.0, 110.0, (2.0, 1.0)).values())


def test_a_turn_without_bars_on_its_own_side_of_zero_is_no_reading_and_bars_after_it_was_known_are_not_read():
    assert not any(pair("low", 90.0, 95.0, (1.0, -2.0)).values())
    closes, hist = [100.0] * 20, [0.0] * 20
    hist[5], hist[18] = -1.0, -2.0                                                    # the low of session 15 is known at 17
    assert not any(histogram_pairs(closes, hist, [turn("low", 90.0, 5, 7), turn("high", 100.0, 10, 12), turn("low", 95.0, 15, 17)]).values())


def test_the_tiredness_of_now_is_told_from_its_first_session_and_not_once_macd_turns():
    base = [100 + i * 0.1 for i in range(60)]
    waves = [100, 112, 106, 120, 113, 130, 123, 131]
    closes = base[:40] + [a + (b - a) * i / 8 for a, b in zip(waves, waves[1:]) for i in range(8)] + [131.0, 130.0, 129.0, 128.5]
    since = tired_since(closes)
    assert since is not None and since == next(i for i in range(len(closes)) if all(tired_since(closes[:k + 1]) is not None for k in range(i, len(closes))))
    assert tired_since(closes + [140.0, 150.0]) is None and tired_since([]) is None and tired_since([1.0]) is None


def test_the_check_reads_them_from_the_tickers_own_prices():
    n = 900
    days = [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)]
    leg = [100, 112, 104, 118, 101, 109, 99, 117, 108, 125, 100]
    once = [a + (b - a) * i / 9 for a, b in zip(leg, leg[1:]) for i in range(9)]
    close = [once[i % len(once)] for i in range(n)]
    out = _moments({"days": days, "close": close, "high": close, "low": close, "volume": [1000.0] * n, "value": [1e12] * n})
    assert out["ell_macd_lost"] and out["ell_sto_low"] and out["ell_sto_high"] and (out["ell_sling_up"] or out["ell_hist_low"])
