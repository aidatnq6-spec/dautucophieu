"""RSI của khóa cao cấp, Bài 04, in Kiểm chứng quy tắc kỹ thuật (spec 2026-12-28-rsi-pha-dinh-design.md)."""

import math
from datetime import date, timedelta

from investment_agent.domain.lesson_rsi_filter import break_moments, filter_moments, is_hot
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE

ADDED = {"rsi_d_mid", "rsi_w_mid", "rsi_d40_cross", "rsi_w_macd_mid", "rsi_break_hot", "rsi_break_cool", "rsi_break_wait", "rsi_break_weak"}


def high(at, price, closed):
    return {"kind": "high", "at": at, "price": price, "closed": closed, "touched": None}


def test_the_lessons_eight_rules_name_their_own_course_and_need_no_candles():
    assert {r["id"] for r in RULES if r["lesson"] == "Cao cấp, Bài 04"} == ADDED
    assert ADDED & STATES == {"rsi_d_mid", "rsi_w_mid"} and not ADDED & BY_CANDLE


def test_a_break_is_hot_from_70_on_the_whole_number_and_waits_for_the_first_close_of_rsi_under_60():
    assert [is_hot(v) for v in (None, 69.4, 69.5, 70)] == [False, False, True, True]
    strength = [50.0] * 10 + [72.0, 65.0, 60.0, 59.0, 50.0] + [50.0] * 5 + [66.0]
    out = break_moments(strength, [high(2, 100, 10), high(5, 90, 10), high(3, 110, 20), high(4, 200, None)], lambda i: "up")
    assert (out["rsi_break_hot"], out["rsi_break_wait"], out["rsi_break_cool"], out["rsi_break_weak"]) == ([10], [13], [20], [])


def test_rsi_that_stays_over_60_for_40_sessions_is_never_a_wait_that_ended():
    assert break_moments([50.0] * 5 + [75.0] + [70.0] * 40 + [50.0], [high(1, 9, 5)], lambda i: None)["rsi_break_wait"] == []


def test_a_break_in_a_fall_is_weak_when_rsi_has_not_passed_its_peak_beside_the_farthest_high():
    strength = [50.0] * 4 + [68.0] + [50.0] * 10 + [64.0]   # the peak of RSI stands one session before the high at 5
    breaks = [high(5, 120, 15), high(10, 100, 15)]
    assert break_moments(strength, breaks, lambda i: "down")["rsi_break_weak"] == [15]
    assert break_moments(strength, breaks[1:], lambda i: "down")["rsi_break_weak"] == []
    assert break_moments(strength, breaks, lambda i: "up")["rsi_break_weak"] == []


def test_a_low_or_a_session_without_rsi_is_no_break():
    out = break_moments([None, 80.0], [high(0, 9, 0), {**high(0, 9, 1), "kind": "low"}], lambda i: "down")
    assert not any(out.values())


def test_the_contested_zone_is_read_at_the_grid_and_the_week_only_once_it_is_over():
    strength = [41.0, 39.9, 40.0, 59.9, 60.0, 45.0, 39.0]
    out = filter_moments(strength, [2, 5], [10.0, 11.0], [55.0, 61.0], [], lambda i: None, range(7))
    assert out["rsi_d_mid"] == [0, 2, 3, 5] and out["rsi_w_mid"] == [2, 3, 4]
    assert out["rsi_d40_cross"] == [1, 6]


def test_a_weekly_macd_cross_down_counts_only_with_the_weeks_rsi_in_the_zone():
    weekly = [100 + 20 * math.sin(k / 8) for k in range(120)]
    ends = list(range(4, 600, 5))
    seen = lambda v: filter_moments([None] * 600, ends, weekly, [v] * 120, [], lambda i: None, [])["rsi_w_macd_mid"]  # noqa: E731
    assert seen(50.0) and set(seen(50.0)) <= set(ends) and seen(60.0) == seen(39.0) == []


def test_the_rules_are_read_from_the_same_series_the_others_are():
    n = 1500
    close = [50 * math.exp(0.2 * math.sin(i / 60) + 0.12 * math.sin(i / 13) + 0.02 * math.sin(i / 2.5) + 0.0004 * i) for i in range(n)]
    days = [d.isoformat() for i in range(n * 2) if (d := date(2020, 1, 6) + timedelta(days=i)).weekday() < 5][:n]
    got = _moments({"days": days, "close": close, "high": close, "low": close, "volume": [1.0] * n, "value": [math.inf] * n})
    assert set(got["rsi_break_hot"]) | set(got["rsi_break_cool"]) == set(got["high_closed"]) and got["rsi_d_mid"] and got["rsi_w_mid"] and got["rsi_d40_cross"]
    assert all(120 <= i < n for rule in ADDED for i in got.get(rule, []))
