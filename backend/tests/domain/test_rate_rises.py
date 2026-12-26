from datetime import date
from decimal import Decimal as D

from investment_agent.domain.rate_rises import moved, rises, with_lows


def years(first, *values):
    return [(first + i, D(v)) for i, v in enumerate(values)]


def test_a_rise_runs_from_the_last_low_year_to_the_first_high_year():
    out = rises(years(2001, "5", "5", "7", "7", "8", "8", "6"))
    assert [(r["start"], r["peak"], r["years"], r["rise"], r["open"]) for r in out] == [(2002, 2005, 3, "3", False)]


def test_flat_or_falling_years_make_no_rise_and_a_missing_year_ends_one():
    assert rises(years(2001, "5", "5", "4")) == [] and rises([]) == []
    assert [(r["start"], r["peak"], r["open"]) for r in rises([(2001, D(5)), (2002, D(6)), (2004, D(7)), (2005, D(8))])] == [(2001, 2002, False), (2004, 2005, True)]


def day(y, m, d, v):
    return date(y, m, d), D(v)


def test_the_bottom_is_that_of_the_deepest_fall_not_the_lowest_close():
    spell = rises(years(2003, "5", "6", "7", "4"))
    closes = [day(2003, 12, 30, "100"), day(2004, 6, 1, "300"), day(2005, 6, 1, "400"), day(2006, 3, 1, "200"), day(2007, 6, 1, "10")]
    got = with_lows(spell, closes)[0]["index"]
    assert got == {"date": "2006-03-01", "close": "200", "high_date": "2005-06-01", "fall": "-0.5000", "when": "after"}


def test_while_still_rising_the_peak_is_not_known():
    out = with_lows(rises(years(2024, "4", "5")), [day(2024, 12, 31, "10"), day(2026, 12, 25, "8")])
    assert out[0]["open"] and out[0]["index"]["when"] is None and out[0]["index"]["date"] == "2026-12-25"
    assert with_lows(rises(years(2024, "4", "5")), [day(2025, 6, 1, "10")])[0]["index"] is None  # the index does not reach back


def test_a_daily_rate_is_set_against_its_own_start():
    assert moved([day(2026, 10, 1, "5.97"), day(2026, 12, 24, "8.82")]) == {"date": "2026-12-24", "value": "8.82", "since": "2026-10-01", "then": "5.97", "change": "2.85"}
    assert moved([]) is None
