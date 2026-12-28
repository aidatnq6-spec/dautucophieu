"""RSI của khóa cao cấp, Bài 01, in Kiểm chứng quy tắc kỹ thuật (spec 2026-12-28-rsi-theo-bai-design.md)."""

import math

from investment_agent.domain.lesson_rsi import level_moments, rising_lows
from investment_agent.domain.rule_checks import RULES, STATES, _moments

ADDED = {"rsi_w40_turn", "rsi_d40_lost", "rsi_w40_lost", "rsi_w60_turn", "rsi_over80", "rsi_under20", "rsi_div", "rsi_div_broken", "rsi_lows"}


def test_the_lessons_nine_rules_name_their_own_course():
    assert {r["id"] for r in RULES if r["lesson"] == "Cao cấp, Bài 01"} == ADDED
    assert {"rsi_over80", "rsi_under20"} <= STATES and not (ADDED - {"rsi_over80", "rsi_under20"}) & STATES


def test_a_pullback_turns_near_40_once_and_only_in_a_rise():
    at, seen = [0, 5, 10, 15, 20, 25, 30, 35], [None, 60, 50, 41, 44, 42, 45, 46]
    assert level_moments(at, seen, lambda i: "up") == {"turn40": [20], "lost40": [], "turn60": []}  # the second turn needs a new rise to 55
    assert level_moments(at, seen, lambda i: "down")["turn40"] == [] == level_moments(at, seen, lambda i: None)["turn40"]
    assert level_moments(at, [None, 60, 50, 35, 44, 60, 41, 43], lambda i: "up") == {"turn40": [35], "lost40": [15], "turn60": []}  # under 37 is no longer near


def test_a_recovery_turns_down_near_60_only_in_a_fall():
    at, seen = [0, 1, 2, 3, 4, 5], [None, 44, 50, 61, 58, 62]
    assert level_moments(at, seen, lambda i: "down")["turn60"] == [4] and level_moments(at, seen, lambda i: "up")["turn60"] == []
    assert level_moments(at, [None, 44, 50, 66, 58, 57], lambda i: "down")["turn60"] == []


def test_three_rising_lows_with_a_rising_rsi_are_told_when_the_third_is_known():
    pivots = [{"kind": k, "at": a, "price": p, "known": a + 2} for k, a, p in (("low", 5, 10), ("high", 10, 15), ("low", 15, 11), ("high", 20, 17), ("low", 25, 12))]
    strength = [50.0] * 40
    strength[5], strength[15], strength[25] = 30.0, 35.0, 40.0
    assert rising_lows(strength, pivots) == [27]
    strength[25] = 36.0
    assert rising_lows(strength, pivots) == []


def test_a_confirm_level_already_lost_is_told_only_once_the_high_is_known(monkeypatch):
    from investment_agent.domain import lesson_rsi
    monkeypatch.setattr(lesson_rsi, "divergences", lambda *_: [{"known": 30, "broken": 28}, {"known": 50, "broken": 60}, {"known": 80, "broken": None}])
    got = lesson_rsi.rsi_moments([10.0] * 90, [50.0] * 90, [4, 9], [50.0, 50.0], [], lambda i: "up")
    assert got["rsi_div"] == [30, 50, 80] and got["rsi_div_broken"] == [30, 60]


def test_the_rules_are_read_from_the_same_series_the_others_are():
    n = 900
    close = [50 * math.exp(0.15 * math.sin(i / 60) + 0.08 * math.sin(i / 13) + 0.03 * math.sin(i / 4)) for i in range(n)]
    from datetime import date, timedelta
    days = [d.isoformat() for i in range(n * 2) if (d := date(2020, 1, 6) + timedelta(days=i)).weekday() < 5][:n]
    found = _moments({"days": days, "close": close, "high": close, "low": close, "volume": [1.0] * n, "value": [math.inf] * n})
    assert found["rsi_div"] and found["rsi_div_broken"] and found["rsi_d40_lost"]
    for rule in ADDED & found.keys():
        assert all(120 <= i < n for i in found[rule]), rule
