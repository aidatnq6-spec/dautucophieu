"""Mùa vụ của một mã (Elliott, Bài 21)."""

from investment_agent.domain.seasons import seasons


def months(*values, start=(2020, 12)):
    """One close at each month's end, and one before it that must not count."""
    out, (y, m) = [], start
    for v in values:
        out += [(f"{y}-{m:02}-05", 1.0), (f"{y}-{m:02}-25", float(v))]
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def test_each_month_is_counted_from_the_last_close_of_the_one_before_and_beside_the_index():
    closes = months(100, 110, 99, 99, 120, *[120] * 8, 90)   # Dec 2020 .. Jan 2022
    index = {d: 1000.0 for d, _ in closes} | {"2021-01-25": 1200.0, "2021-02-25": 1000.0}
    got = seasons(closes, index, "2022-02")
    jan, feb, mar, apr = got["months"][:4]
    assert (jan["years"], jan["up"], round(jan["middle"], 4)) == (2, 1, round((0.1 + (90 / 120 - 1)) / 2, 4))
    assert (jan["compared"], jan["beat"]) == (2, 0)          # January 2021 rose 10% while the index rose 20%
    assert (feb["up"], feb["beat"]) == (0, 1)                # fell 10%, the index fell more
    assert (mar["years"], mar["up"]) == (1, 0) and apr["up"] == 1   # no change is no rise
    assert (got["since"], got["to"]) == ("2021-01", "2022-01")


def test_three_months_from_a_month_and_only_when_all_are_there():
    got = seasons(months(100, 90, 95, 101, 80), {}, "2021-05")
    assert [(m["span_years"], m["span_up"]) for m in got["months"][:3]] == [(1, 1), (1, 0), (0, 0)]
    assert got["months"][0]["compared"] == 0


def test_the_running_month_and_a_month_after_a_hole_are_left_out():
    closes = months(100, 110, 120)
    assert [m["years"] for m in seasons(closes, {}, "2021-02")["months"][:2]] == [1, 0]
    holed = [c for c in months(100, 110, 120, 130) if not c[0].startswith("2021-02")]
    assert [m["years"] for m in seasons(holed, {}, "2021-04")["months"][:3]] == [1, 0, 0]
    assert seasons(months(100), {}, "2021-04") is None and seasons([], {}, "2021-04") is None
