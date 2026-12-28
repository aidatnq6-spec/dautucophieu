"""Các mô hình của khóa cao cấp, Bài 05 (spec 2026-12-28-nhip-giam-tu-dinh-design.md)."""

import pytest

from investment_agent.domain.lesson_patterns import doubles
from investment_agent.domain.swings import swings

LOWS = [120, 100, 115, 101, 113]     # two lows of 100 and 101, the turn between them at 115


def told(closes):
    return doubles(closes, swings(closes)["pivots"])


@pytest.mark.parametrize(("last", "way"), [(99.5, "down"), (116.0, "up")])
def test_two_lows_on_one_level_are_settled_by_the_first_close_past_either_side(last, way):
    (d,) = [d for d in told([*map(float, LOWS), last]) if d["kind"] == "low"]
    assert d == {"kind": "low", "way": way, "on": 5, "level": 100.0, "first": 1, "second": 3}


def test_a_close_between_the_two_lows_has_not_lost_them():
    assert [d for d in told([*map(float, LOWS), 100.5]) if d["kind"] == "low"] == []


def test_lows_more_than_3_percent_apart_are_not_one_level():
    assert [d for d in told([120.0, 100.0, 115.0, 104.0, 116.0, 99.0]) if d["kind"] == "low"] == []


def test_two_highs_are_lost_under_the_low_between_them():
    (d,) = [d for d in told([90.0, 110.0, 97.0, 111.0, 99.0, 96.0]) if d["kind"] == "high"]
    assert (d["way"], d["on"], d["level"]) == ("down", 5, 111.0)
