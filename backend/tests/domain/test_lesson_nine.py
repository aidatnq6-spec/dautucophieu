from datetime import date, timedelta

from investment_agent.domain.lesson_nine import step_moments
from investment_agent.domain.swings import swings


def days(n):
    out, d = [], date(2024, 1, 1)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def run(close, low=None, every=20):
    return step_moments(days(len(close)), low or close, close, swings(close)["pivots"], range(120, len(close), every))


def test_a_long_rise_is_the_lessons_buy_and_a_long_fall_its_sale():
    rise = [100.0 + i for i in range(300)]
    up = run(rise)
    assert up["steps_buy"] and up["clear_rise"] == up["steps_buy"][:len(up["clear_rise"])] or up["clear_rise"]
    assert "steps_sell" not in up and "signs_three" not in up and "flat60" not in up
    down = run([500.0 + i for i in range(100)] + [600.0 - 1.5 * i for i in range(200)])
    assert down["steps_sell"] and "steps_buy" not in down and "clear_rise" not in down


def test_a_saw_goes_nowhere():
    assert run([100.0 + i % 2 for i in range(200)])["flat60"] == list(range(120, 200, 20))


def test_a_week_closed_under_its_average_is_not_a_week_that_only_dipped():
    close = [100.0 + i * 0.2 for i in range(100)]
    low = list(close)
    low[82] = 50.0                              # one wick in a week that closed over the average
    out = run(close, low)
    assert out["week_ma10_wick"] == [84] and "week_ma10_lost" not in out
    fell = close[:85] + [90.0] * 15
    assert run(fell)["week_ma10_lost"] == [89]


def test_a_steep_rise_and_the_first_close_under_its_average():
    close = [100.0] * 30 + [100.0 * 1.02 ** i for i in range(1, 25)] + [120.0] * 10
    out = run(close)
    assert out["steep_rise"][0] == 43 and out["steep_ma10_lost"] == [54]
