from datetime import date, datetime, timedelta, timezone

from investment_agent.domain.moving_averages import crosses, sma, week_states, weeks

VN = timezone(timedelta(hours=7))


def test_an_average_needs_all_its_closes():
    assert sma([1, 2, 3, 6], 3) == [None, None, 2, 11 / 3]
    assert sma([1], 3) == [None]


def test_a_week_counts_once_its_friday_is_over():
    rows = [(date(2026, 12, 17), 1.0), (date(2026, 12, 18), 2.0), (date(2026, 12, 21), 3.0), (date(2026, 12, 25), 4.0)]
    done = [(1, date(2026, 12, 14), 2.0), (3, date(2026, 12, 21), 4.0)]
    assert weeks(rows) == done[:1]
    assert weeks(rows, datetime(2026, 12, 25, 14, tzinfo=VN)) == done[:1]
    assert weeks(rows, datetime(2026, 12, 25, 15, tzinfo=VN)) == done
    assert weeks(rows[:3], datetime(2026, 12, 28, 9, tzinfo=VN))[-1][1:] == (date(2026, 12, 21), 3.0)   # a Friday off: finished by Monday
    assert weeks([]) == []


def test_the_three_weekly_states():
    up, down = [float(v) for v in range(1, 12)], [float(v) for v in range(30, 19, -1)]
    assert week_states(up)[:9] == [None] * 9 and week_states(up)[-1] == "up"
    assert week_states(down)[-1] == "down"
    assert week_states(down + [40.0])[-1] == "open"   # back above both, MA6 not yet above MA10


def test_crosses_are_told_on_the_day_and_a_tie_is_none():
    level = [10.0] * 4 + [9, 8, 7, 12, 14, 16]
    assert crosses(level, 2, 4) == [(7, "up")]
    assert crosses([1.0] * 3 + [5.0] * 6 + [1.0], 2, 4) == [(9, "down")]
