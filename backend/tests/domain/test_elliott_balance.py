"""Sóng Elliott, Bài 09 (spec 2026-12-28-song-elliott-design.md): a correction with its structure but neither depth nor time, a triangle whose last
wave trades least."""

from investment_agent.domain.elliott_balance import balance_moments
from investment_agent.domain.rule_checks import RULES, STATES
from investment_agent.market.clear_rules import BY_CANDLE

RISE = [100.0, 120.0, 140.0, 160.0, 180.0, 200.0]                       # five sessions up
SHALLOW = [*RISE, 188.0, 199.0, 188.0, 198.0]                           # a flat of 12 in 100, over in three sessions, known at the last


def told(closes, volume=None):
    return {k: v for k, v in balance_moments(closes, volume or [100.0] * len(closes)).items() if v}


def test_the_ninth_lessons_two_rules_are_events_and_the_quiet_triangle_needs_volume():
    ids = {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 09"}
    assert ids == {"ell_shallow": "worse", "ell_tri_least": "better"} and set(ids) == set(balance_moments([1.0, 1.0], [1.0, 1.0]))
    assert not set(ids) & STATES and set(ids) & BY_CANDLE == {"ell_tri_least"}


def test_a_named_correction_both_shallow_and_short_is_told_once_its_low_is_known():
    assert told(SHALLOW) == {"ell_shallow": [9]}
    assert told([*RISE, 188.0, 199.0, 188.0]) == {}                     # the last low is not known yet


def test_depth_from_a_third_or_time_from_that_of_the_rise_is_enough():
    assert told([*RISE, 160.0, 198.0, 160.0, 198.0]) == {}              # a flat of 40 in 100
    assert told([*RISE, 194.0, 190.0, 188.0, 199.0, 188.0, 198.0]) == {}     # shallow, but five sessions as the rise


def test_a_shape_the_lesson_does_not_name_is_not_told():
    assert told([*RISE, 180.0, 190.0, 177.0, 187.0]) == {"ell_shallow": [9]}     # a zigzag: B gives back half of A, C goes under A
    assert told([*RISE, 180.0, 190.0, 180.0, 190.0]) == {}              # C stays at A


# start 100, top 200, then A 140, B 190, C 150, D 180, E 160 and the close that makes E known
TRIANGLE = [100.0, 200.0, 140.0, 190.0, 150.0, 180.0, 160.0, 170.0]


def test_a_triangle_in_a_rise_whose_wave_e_trades_least():
    assert told(TRIANGLE, [1.0, 1.0, 90.0, 80.0, 60.0, 70.0, 50.0, 999.0])["ell_tri_least"] == [7]
    assert "ell_tri_least" not in told(TRIANGLE, [1.0, 1.0, 90.0, 80.0, 50.0, 70.0, 50.0, 1.0])      # no less than C
    assert "ell_tri_least" not in told(TRIANGLE, [1.0, 1.0, 90.0, 80.0, 60.0, 70.0, 0.0, 1.0])       # no volume is not little volume


def test_five_waves_that_do_not_narrow_or_give_the_rise_back_are_no_triangle():
    least = [1.0, 1.0, 90.0, 80.0, 60.0, 70.0, 50.0, 999.0]
    assert "ell_tri_least" not in told([100.0, 200.0, 140.0, 180.0, 150.0, 190.0, 160.0, 170.0], least)      # D over B
    assert "ell_tri_least" not in told([100.0, 200.0, 140.0, 190.0, 150.0, 180.0, 145.0, 155.0], least)      # E under C
    assert "ell_tri_least" not in told([145.0, 200.0, 140.0, 190.0, 150.0, 180.0, 160.0, 170.0], least)      # A under the start
