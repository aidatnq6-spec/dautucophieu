from datetime import date, timedelta

from investment_agent.domain.lesson_seven import hinge_moments, stacked, start_lost


def test_a_hinge_is_told_at_its_fifth_week_inside_and_at_the_close_that_leaves_it():
    inside = (105.0, 97.0, 100.0)
    rows = [*[(101.0, 99.0, 100.0)] * 10, (106.0, 96.0, 104.0), *[inside] * 5, (108.0, 104.0, 107.0), (108.0, 104.0, 107.0)]
    days = [(date(2026, 1, 5) + timedelta(days=7 * k)).isoformat() for k in range(len(rows))]
    split = lambda n: [list(x) for x in zip(*rows[:n])]  # noqa: E731
    # one session a week, and the newest week is not known to be over
    assert hinge_moments(days, *split(18)) == {"hinge_in": [15], "hinge_up": [16]}
    assert hinge_moments(days[:16], *split(16)) == {}
    assert hinge_moments(days[:17], *split(17)) == {"hinge_in": [15]}


def test_the_averages_must_stand_in_order():
    up = [float(v) for v in range(1, 31)]
    assert stacked(up, range(0, 30, 5)) == [20, 25] and stacked(up[::-1], range(0, 30, 5)) == []


def test_the_start_of_rising_lows_is_lost_once():
    low = lambda price, known: {"kind": "low", "price": float(price), "known": known, "at": known - 1}  # noqa: E731
    closes = [100, 102, 110, 108, 115, 104, 99, 98, 97]
    assert start_lost(closes, [low(100, 1), low(105, 3)]) == [6]     # under the second low is not enough
    assert start_lost(closes, [low(100, 1)]) == []                   # one low is no run
