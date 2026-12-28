"""Các mô hình của khóa cao cấp, Bài 05 (spec 2026-12-28-nhip-giam-tu-dinh-design.md)."""

import pytest

from investment_agent.domain.lesson_patterns import doubles, early_lost, pattern_moments, second_waves, shoulders, thirds, triangles
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.domain.swings import swings
from investment_agent.market.clear_rules import BY_CANDLE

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


def pivots(closes):
    return swings(closes)["pivots"]


def test_the_lessons_eleven_rules_are_events_that_need_no_candles():
    ids = {r["id"] for r in RULES if r["lesson"] == "Cao cấp, Bài 05"}
    assert len(ids) == 11 and ids == set(pattern_moments([1.0], [], [None])) and not ids & (STATES | BY_CANDLE)


def test_head_and_shoulders_are_told_under_the_line_through_the_two_lows():
    top = [80.0, 100.0, 88.0, 115.0, 90.0, 101.0, 90.5]        # the line rises by 1 a session: 92 at the close of 90.5
    assert ("high", "down", 6) in shoulders(top, pivots(top))
    flat = [80.0, 100.0, 88.0, 102.0, 88.0, 101.0, 85.0]       # no head: 102 is not 3% over 101
    assert shoulders(flat, pivots(flat)) == []
    under = [120.0, 100.0, 112.0, 85.0, 111.0, 99.0, 112.0]
    assert ("low", "up", 6) in shoulders(under, pivots(under))


def test_a_triangle_is_settled_past_its_last_high_or_low():
    base = [70.0, 130.0, 90.0, 120.0, 100.0, 113.0]
    assert ("up", 6) in triangles([*base, 121.0], pivots([*base, 121.0]))
    assert ("down", 7) in triangles([*base, 101.0, 98.0], pivots([*base, 101.0, 98.0]))
    wide = [90.0, 110.0, 95.0, 120.0, 85.0, 95.0, 130.0]
    assert triangles(wide, pivots(wide)) == []


def test_an_early_confirm_is_the_newest_small_low_after_a_rise_of_20_percent():
    closes = [115.0, 100.0, 110.0, 118.0, 112.0, 124.0, 111.8]     # 118 to 112 is a turn of 5%, not of 10%
    held, fell = [*closes[:-1], 112.5], [*closes[:-1], 111.0]       # over the small low; 10% down at once, no longer early
    assert (early_lost(closes, pivots(closes)), early_lost(held, pivots(held)), early_lost(fell, pivots(fell))) == ([6], [], [])
    low = [115.0, 100.0, 110.0, 115.0, 109.0, 117.0, 108.0]        # only 17% up
    assert early_lost(low, pivots(low)) == []


def test_a_second_wave_gives_back_half_to_0618_of_the_first_rise():
    def fall(z):
        closes = [150.0, 100.0, 130.0, z, z * 1.11]
        return second_waves([{"kind": "high", "at": 0, "price": 150.0, "known": 1}, *pivots(closes)])
    assert (fall(114.0), fall(116.5), fall(108.0)) == ([4], [], [])


def test_three_highs_diverge_when_two_pairs_share_the_middle_one():
    assert thirds([{"at": (1, 5), "known": 6}, {"at": (5, 9), "known": 10}, {"at": (12, 15), "known": 16}]) == [10]


def test_nothing_is_told_from_a_session_not_yet_seen():
    closes = [100 + 14 * ((i * 7919) % 13 - 6) / 6 + i / 20 for i in range(260)]
    whole = pattern_moments(closes, pivots(closes), [50.0] * 260)
    for cut in (90, 150, 210):
        part = pattern_moments(closes[:cut], pivots(closes[:cut]), [50.0] * cut)
        assert part == {k: [i for i in v if i < cut] for k, v in whole.items()}


def test_the_engine_carries_the_rules_moments():
    closes = [100.0 + 14 * ((i * 7919) % 13 - 6) / 6 for i in range(400)]
    from datetime import date, timedelta
    b = {"days": [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(400)], "close": closes, "high": closes, "low": closes, "volume": [1.0] * 400, "value": [1e12] * 400}
    from investment_agent.market.indicators import rsi
    told = pattern_moments(closes, pivots(closes), rsi(closes))
    got = _moments(b)
    assert any(told.values()) and all(got[k] == [i for i in v if i >= 120] for k, v in told.items())
