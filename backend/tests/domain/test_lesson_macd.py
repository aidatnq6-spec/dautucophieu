"""MACD và kênh Donchian của khóa cao cấp, Bài 02, in Kiểm chứng quy tắc kỹ thuật (spec 2026-12-28-phan-ky-macd-tuan-design.md)."""

import math
from datetime import date, timedelta

from investment_agent.domain.lesson_macd import channel_moments
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE

ADDED = {"macd_div_high", "macd_div_high_lost", "macd_div_low", "macd_div_low_ok", "dc_narrow_up", "dc_loud_up", "dc_hot", "dc_mid"}


def test_the_lessons_eight_rules_name_their_own_course_and_the_channel_needs_candles():
    assert {r["id"] for r in RULES if r["lesson"] == "Cao cấp, Bài 02"} == ADDED
    assert not ADDED & STATES and {r for r in ADDED if r.startswith("dc_")} == ADDED & BY_CANDLE


def weekly(extra, calm=30):
    """104 wide weeks, then calm ones, then extra (high, low, close, volume)."""
    rows = [(130.0, 90.0, 110.0, 100.0)] * 104 + [(105.0, 95.0, 101.0, 100.0)] * calm + extra
    return [5 * k + 4 for k in range(len(rows))], *([r[j] for r in rows] for j in range(4))


def test_a_break_is_the_first_weekly_close_over_the_channel_in_twenty_weeks():
    ends, high, low, close, volume = weekly([(109.0, 100.5, 108.0, 150.0), (120.0, 107.0, 119.0, 900.0)])
    got = channel_moments(ends, high, low, close, volume, [69.5] * (ends[-1] + 1), lambda i: "up")
    first = ends[-2]
    assert (got["dc_narrow_up"], got["dc_loud_up"], got["dc_hot"]) == ([first], [first], [first])
    ends, high, low, close, volume = weekly([(109.0, 100.5, 105.0, 900.0)])   # over by the wick only
    assert not any(channel_moments(ends, high, low, close, volume, [80.0] * (ends[-1] + 1), lambda i: "up")[k] for k in ("dc_narrow_up", "dc_loud_up", "dc_hot"))
    ends, high, low, close, volume = weekly([(140.0, 100.5, 139.0, 149.0)], calm=5)
    got = channel_moments(ends, high, low, close, volume, [69.4] * (ends[-1] + 1), lambda i: "up")
    assert (got["dc_narrow_up"], got["dc_loud_up"], got["dc_hot"]) == ([], [], [])


def test_the_middle_line_is_touched_from_above_in_a_rise():
    ends, high, low, close, volume = weekly([(104.0, 99.0, 103.0, 100.0)])
    strength = [50.0] * (ends[-1] + 1)
    assert ends[-1] in channel_moments(ends, high, low, close, volume, strength, lambda i: "up")["dc_mid"]
    assert channel_moments(ends, high, low, close, volume, strength, lambda i: "down")["dc_mid"] == []
    low[-1] = 100.5
    assert ends[-1] not in channel_moments(ends, high, low, close, volume, strength, lambda i: "up")["dc_mid"]


def test_the_rules_are_read_from_the_same_series_the_others_are():
    n = 1500
    close = [50 * math.exp(0.15 * math.sin(i / 60) + 0.08 * math.sin(i / 13) + 0.0002 * i) for i in range(n)]
    days = [d.isoformat() for i in range(n * 2) if (d := date(2020, 1, 6) + timedelta(days=i)).weekday() < 5][:n]
    found = _moments({"days": days, "close": close, "high": [c * 1.01 for c in close], "low": [c * 0.99 for c in close], "volume": [1.0] * n, "value": [math.inf] * n})
    assert found["macd_div_high"] and found["dc_mid"]
    for rule in ADDED & found.keys():
        assert all(120 <= i < n for i in found[rule]), rule
