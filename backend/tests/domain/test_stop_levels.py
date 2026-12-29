from datetime import date, timedelta
from decimal import Decimal

from investment_agent.domain.stop_levels import stop_levels

START = date(2026, 1, 1)


def closes(values):
    return [((START + timedelta(days=i)).isoformat(), float(v)) for i, v in enumerate(values)]


def bar(i, low, close):
    return (START + timedelta(days=i), Decimal(close), Decimal(low), Decimal(close), 1000)


PATH = [100, 80, 100, 85, 100]  # lows known at 80 and 85


def test_both_levels_with_the_share_and_the_money_lost_there():
    s = stop_levels(closes(PATH), [bar(4, 96000, 100000)], Decimal(50_000_000))
    assert (s["status"], s["on"], s["close"]) == ("ok", "2026-01-05", "100.00")
    assert s["candle"] == {"level": "96.00", "on": "2026-01-05", "away": "-0.0400", "loss": "2000000"}
    assert s["old_low"] == {"level": "85.00", "on": "2026-01-04", "away": "-0.1500", "loss": "7500000"}


def test_a_candle_on_an_older_scale_still_gives_its_low_on_the_scale_of_the_closes():
    assert stop_levels(closes(PATH), [bar(4, 48000, 50000)], Decimal(1))["candle"]["level"] == "96.00"


def test_an_old_low_the_price_has_already_gone_under_is_passed_over_for_the_one_before():
    s = stop_levels(closes([100, 80, 100, 90, 100, 84]), [], Decimal(1))
    assert s["old_low"]["level"] == "80.00"
    assert stop_levels(closes([100, 80, 100, 90, 100, 79]), [], Decimal(1))["old_low"] is None


def test_an_old_low_past_the_reach_is_not_offered():
    assert stop_levels(closes([100, 80, 100] + [100] * 250), [], Decimal(1))["old_low"] is None


def test_what_is_not_on_file_is_said_not_filled_in():
    assert stop_levels([], [], Decimal(1)) == {"status": "missing"}
    assert (s := stop_levels(closes(PATH), [bar(3, 80000, 85000)], Decimal(1)))["candle"] is None and s["candle_reason"] == "no_bar"
    assert (s := stop_levels(closes(PATH), [bar(4, 100000, 100000)], Decimal(1)))["candle"] is None and s["candle_reason"] == "at_low"


RISE = [100, 80, 100, 90, 99, 104]  # low 80, high 100, higher low 90, then a close over 100


def test_a_high_the_price_just_closed_over_is_a_level_too():
    s = stop_levels(closes(RISE), [], Decimal(52_000_000))
    assert s["passed"] == {"level": "100.00", "on": "2026-01-03", "away": "-0.0385", "loss": "2000000", "broke": "2026-01-06"}
    assert s["old_low"]["level"] == "90.00"


def test_no_passed_high_before_the_break_after_a_fall_back_or_once_it_is_old():
    assert stop_levels(closes(RISE[:-1]), [], Decimal(1))["passed"] is None
    assert stop_levels(closes([*RISE, 100]), [], Decimal(1))["passed"] is None  # back at the high: no longer under the price
    assert stop_levels(closes(RISE + [104] * 20), [], Decimal(1))["passed"]["broke"] == "2026-01-06"
    assert stop_levels(closes(RISE + [104] * 21), [], Decimal(1))["passed"] is None


def test_a_high_after_a_low_under_the_one_before_was_not_measured_so_is_not_offered():
    assert stop_levels(closes([100, 80, 100, 78, 99, 104]), [], Decimal(1))["passed"] is None


def test_a_break_that_lost_its_low_and_came_back_is_not_a_fresh_one():
    assert stop_levels(closes([*RISE, 89, 101]), [], Decimal(1))["passed"] is None
