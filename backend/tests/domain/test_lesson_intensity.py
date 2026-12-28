"""Cường độ xu hướng của khóa cao cấp, Bài 03, in Kiểm chứng quy tắc kỹ thuật (spec 2026-12-28-nhip-chinh-design.md)."""

import math
from datetime import date, timedelta

from investment_agent.domain.lesson_intensity import first_crosses, stacks, stochastic
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE

ADDED = {"ti_week_up", "ti_week_month", "ti_week_wave3", "ti_week_down", "ti_day_wave1", "ti_dip_near", "ti_dip_base", "month_sto85"}


def series(n=1500, opens=True):
    close = [50 * math.exp(0.15 * math.sin(i / 60) + 0.08 * math.sin(i / 13) + 0.02 * math.sin(i / 2.5) + 0.0004 * i) for i in range(n)]
    start = [close[0], *close[:-1]]
    days = [d.isoformat() for i in range(n * 2) if (d := date(2020, 1, 6) + timedelta(days=i)).weekday() < 5][:n]
    b = {"days": days, "close": close, "high": [max(o, c) * 1.002 for o, c in zip(start, close)], "low": [min(o, c) * 0.998 for o, c in zip(start, close)], "volume": [1.0] * n, "value": [math.inf] * n}
    return b | ({"open": start} if opens else {})


def test_the_lessons_eight_rules_name_their_own_course_and_need_candles():
    assert {r["id"] for r in RULES if r["lesson"] == "Cao cấp, Bài 03"} == ADDED
    assert not ADDED & STATES and ADDED - BY_CANDLE == {"ti_day_wave1"}


def test_the_stochastic_is_the_mean_of_three_places_in_the_range():
    high, low, close = [10.0] * 16, [0.0] * 16, [5.0] * 13 + [9.0, 6.0, 9.0]
    assert stochastic(high, low, close)[14] is None and stochastic(high, low, close)[15] == 80.0
    assert stochastic([5.0] * 16, [5.0] * 16, [5.0] * 16)[15] == 50.0


def test_the_whole_order_with_the_candle_is_told_when_it_first_holds_and_not_again_within_four_weeks():
    close = [140.0] * 40 + [140 - i for i in range(60)] + [80 + 2 * i for i in range(60)]
    opens, rises = [close[0], *close[:-1]], [i >= 100 for i in range(160)]   # wicks on the side the price goes, so the candles outrun EMA6
    high, low = [max(o, c) + 3 * r for o, c, r in zip(opens, close, rises)], [min(o, c) - 3 * (not r) for o, c, r in zip(opens, close, rises)]
    up, down = stacks(opens, high, low, close)
    assert len(up) == 1 and up[0] > 100 and len(down) == 1 and 40 < down[0] < 100


def test_a_cross_counts_as_the_first_wave_only_under_the_base_line():
    close = [100 - i for i in range(50)] + [50 + i for i in range(1, 9)]
    assert len(first_crosses(close)) == 1 and first_crosses(close)[0] >= 50
    assert first_crosses([50 + i for i in range(60)] + [108, 104, 100, 98, 104, 112, 118]) == []


def test_the_rules_are_read_from_the_same_series_the_others_are_and_only_with_opens():
    whole, bare = _moments(series()), _moments(series(opens=False))
    assert whole["ti_week_up"] and whole["ti_dip_near"] and whole["ti_dip_base"] and whole["ti_day_wave1"] == bare["ti_day_wave1"]
    assert set(whole["ti_week_month"]) <= set(whole["ti_week_up"])
    assert not {r for r in ADDED if bare.get(r)} - {"ti_day_wave1", "month_sto85"}
    for rule in ADDED:
        assert all(120 <= i < 1500 for i in whole.get(rule, []))
