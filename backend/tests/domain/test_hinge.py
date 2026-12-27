from datetime import date, datetime, timedelta

from investment_agent.domain.hinge import hinge_now, hinges, week_candles

QUIET = [(101.0, 99.0, 100.0)] * 10       # ten weeks of a 2% range
MOTHER = (106.0, 96.0, 104.0)


def run(*after, **more):
    rows = [*QUIET, MOTHER, *after]
    return hinges(*(list(x) for x in zip(*rows)), **more)


def test_a_wide_week_holding_the_next_three_is_a_hinge_until_a_close_leaves_it():
    inside = (105.0, 97.0, 100.0)
    assert run(inside, inside) == []                                       # two weeks are not enough
    assert run(inside, inside, inside) == [{"at": 10, "out": None, "way": None}]
    wick = (107.0, 97.0, 105.0)                                            # a wick over the range, a close inside it
    assert run(inside, inside, wick) == []
    assert run(*[inside] * 3, wick, (108.0, 104.0, 107.0)) == [{"at": 10, "out": 15, "way": "up"}]
    assert run(*[inside] * 3, (100.0, 94.0, 95.0)) == [{"at": 10, "out": 14, "way": "down"}]


def test_a_week_of_the_usual_width_is_not_a_hinge():
    rows = [*QUIET, (101.4, 98.6, 100.0), *[(101.0, 99.0, 100.0)] * 4]
    assert hinges(*(list(x) for x in zip(*rows))) == []
    flat = [(100.0, 100.0, 100.0)] * 15                                     # no trading: no range to compare
    assert hinges(*(list(x) for x in zip(*flat))) == []


def week_rows(rows, start=date(2026, 1, 5)):
    return [(k, start + timedelta(days=7 * k), *r) for k, r in enumerate(rows)]


def test_now_tells_the_range_the_weeks_inside_and_a_recent_break_only():
    inside, up = (105.0, 97.0, 100.0), (108.0, 104.0, 107.0)
    now = hinge_now(week_rows([*QUIET, MOTHER, *[inside] * 4]))
    assert now == {"state": "inside", "from": "2026-03-16", "high": 106.0, "low": 96.0, "range": 0.1042, "weeks": 4, "out": None}
    broke = hinge_now(week_rows([*QUIET, MOTHER, *[inside] * 4, up, up]))
    assert (broke["state"], broke["weeks"], broke["out"]) == ("up", 4, "2026-04-20")
    assert hinge_now(week_rows([*QUIET, MOTHER, *[inside] * 4, *[up] * 4]))["state"] == "up"
    assert hinge_now(week_rows([*QUIET, MOTHER, *[inside] * 4, *[up] * 5])) is None
    assert hinge_now([]) is None


def test_week_candles_take_the_extremes_of_finished_weeks():
    days = [date(2026, 12, 14) + timedelta(days=k) for k in (0, 1, 7, 8, 14)]   # two weeks and a Monday
    rows = [(d, 10.0 + k, 9.0 - k, 9.5) for k, d in enumerate(days)]
    assert week_candles(rows) == [(1, date(2026, 12, 14), 11.0, 8.0, 9.5), (3, date(2026, 12, 21), 13.0, 6.0, 9.5)]
    assert len(week_candles(rows, datetime(2027, 1, 1, 15))) == 3
