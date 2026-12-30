"""Sáu bước trước khi mua (DHE Bài 09, spec 2026-12-27-sau-buoc-design.md)."""

from datetime import date, datetime, timedelta, timezone

import pytest

from investment_agent.domain.six_steps import StepsInput, signs, six_steps

VN = timezone(timedelta(hours=7))


def days(levels):
    out, d = [], date(2025, 1, 6)
    for v in levels:
        out.append((d.isoformat(), float(v)))
        d += timedelta(days=3 if d.weekday() == 4 else 1)
    return out


def after(rows):
    return datetime.fromisoformat(rows[-1][0] + "T20:00:00").replace(tzinfo=VN)


def test_the_four_signs_are_told_from_what_is_known():
    high, low = {"kind": "high", "price": 110.0}, {"kind": "low", "price": 98.0}
    assert signs(100.0, average=105.0, above=high, below=low, week="down") == {"week_down": True, "under_ma50": True, "near_low": True, "narrow": True}
    assert signs(120.0, average=105.0, above=None, below=low, week="up") == {"week_down": False, "under_ma50": False, "near_low": False, "narrow": False}
    assert signs(100.0, average=None, above=high, below=low, week=None) == {"week_down": None, "under_ma50": None, "near_low": True, "narrow": True}


def test_a_long_fall_shows_its_levels_way_and_place():
    rows = days([100 + i for i in range(100)] + [199 - i for i in range(80)])
    out = six_steps(rows, after(rows))
    assert out["on"] == rows[-1][0] and out["close"] == 120.0
    assert (out["above"]["level"], out["below"]["level"], out["room"]) == (199.0, 100.0, 0.99)
    assert (out["week"], out["macd_week"]) == ("down", "neg_down")
    assert out["signs"]["week_down"] and out["signs"]["under_ma50"] and out["count"] == 2 and out["unknown"] == 0
    assert out["flat"]["flat"] is False and out["flat"]["kept"] == -1.0


def test_a_fresh_close_over_an_old_high_is_told_for_three_sessions_while_it_holds():
    rows = days([100, 110, 120, 100, 95, 105, 115, 121])
    over = lambda levels: six_steps(days(levels), after(days(levels)))["over"]  # noqa: E731
    base = [100, 110, 120, 100, 95, 105, 115, 121]
    assert over(base) == {"level": 120.0, "level_on": rows[2][0], "on": rows[7][0], "ago": 0}
    assert over([*base, 122, 123, 124])["ago"] == 3
    assert over([*base, 122, 123, 124, 125]) is None  # the price of waiting was no longer clear by the fifth session
    assert over([*base, 119]) is None and over(base[:-1]) is None


def test_a_short_series_says_what_is_missing_and_none_gives_nothing():
    rows = days([100 + i for i in range(20)])
    out = six_steps(rows, after(rows))
    assert out["week"] is None and out["macd_week"] is None and out["signs"]["under_ma50"] is None and out["unknown"] == 2 and out["flat"] is None
    assert six_steps([], datetime.now(VN)) is None


def test_the_choice_is_one_of_the_lessons():
    assert StepsInput(frame="week", strategy="stay_out").strategy == "stay_out"
    with pytest.raises(ValueError):
        StepsInput(frame="week", strategy="all_in")
