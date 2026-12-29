"""Sóng Elliott, Bài 08 (spec 2026-12-28-song-elliott-design.md): the Fibonacci marks of a dip, the temporary channel, the channel of a correction
and the count of rising weeks."""

import pytest

from investment_agent.domain.elliott_marks import mark_moments
from investment_agent.domain.rule_checks import RULES, STATES
from investment_agent.domain.swings import swings
from investment_agent.market.clear_rules import BY_CANDLE

IDS = {"ell_mark_138", "ell_mark_2", "ell_temp_mid", "ell_temp_edge", "ell_corr_out", "ell_corr_back", "ell_fib_week"}
DIP = [100.0, 120.0, 105.0, 116.0]                    # a rise of 20, a dip of 15 whose low is known at the fourth close


def told(closes, low=None, ends=(), weekly=()):
    return {k: v for k, v in mark_moments(closes, low or closes, swings(list(closes))["pivots"], ends, weekly).items() if v}


def test_the_eighth_lessons_seven_rules_are_events_and_the_retest_needs_a_candle():
    ids = {r["id"] for r in RULES if r["lesson"] == "Elliott, Bài 08"}
    assert ids == IDS == set(mark_moments([1.0, 1.0], [1.0, 1.0], [], [], []))
    assert not ids & STATES and ids & BY_CANDLE == {"ell_corr_back"}


def test_the_first_close_at_1_382_and_at_twice_the_dip_over_its_low():
    got = told([*DIP, 125.7, 125.8, 134.9, 135.0, 136.0])               # 105 + 15 x 1,382 = 125,73; 105 + 30 = 135
    assert got["ell_mark_138"] == [5] and got["ell_mark_2"] == [7]


def test_a_dip_whose_low_is_lost_first_reaches_no_mark():
    got = told([*DIP, 104.0, 126.0, 140.0])
    assert "ell_mark_138" not in got and "ell_mark_2" not in got


def test_the_closes_under_the_middle_and_the_far_line_of_the_temporary_channel():
    # the high 150 at 4: the line 1-3 rises 10 a session, the far line is 105 + 10 a session from candle 2, the middle 12,5 over it
    got = told([*DIP, 150.0, 147.5, 146.0, 146.0])                      # at the middle line; under it, over the far one; under both
    assert got["ell_temp_mid"] == [6] and got["ell_temp_edge"] == [7]


def test_the_temporary_channel_moves_to_a_new_high_and_ends_at_the_dips_low():
    assert told([*DIP, 150.0, 170.0, 168.0])["ell_temp_mid"] == [6]     # from the new high the line rises 12,5: far line 155, middle 168,75
    assert "ell_temp_mid" not in told([*DIP, 150.0, 170.0, 169.0])
    assert "ell_temp_mid" not in told([*DIP, 104.0, 103.0]) and "ell_temp_mid" not in told([*DIP, 119.0, 118.0])   # lost; never over point 1


CORRECTION = [100.0, 130.0, 118.0, 126.0, 119.0]       # a rise, then a lower high: the edge falls 2 a session from 126 at candle 3


def test_a_close_over_the_channel_of_a_correction_and_the_bounce_off_its_edge():
    out = [*CORRECTION, 121.0, 121.0, 120.0, 122.0]
    assert told(out)["ell_corr_out"] == [6]                             # the edge is 122 at candle 5, 120 at 6
    near = [*out[:8], 116.5]
    assert told(out, near)["ell_corr_back"] == [8] and "ell_corr_back" not in told(out, [*out[:8], 117.5])     # the edge is 116 at 8: within 1%
    assert "ell_corr_back" not in told([*CORRECTION, 121.0, 121.0, 117.0, 122.0], near)                        # closed back inside at 7


def test_a_correction_that_gives_the_whole_rise_back_first_is_none_and_nothing_later_is_read():
    assert "ell_corr_out" not in told([*CORRECTION, 100.0, 125.0])
    whole = [*CORRECTION, 121.0, 121.0, 120.0, 122.0, 100.0, 90.0]
    assert [told(whole[:n]).get("ell_corr_out") for n in (6, 7, 9, 11)] == [None, [6], [6], [6]]


@pytest.mark.parametrize(("weeks", "at"), [
    ([100, 111, 112, 113, 114, 115, 114], [30]),                        # five rising weeks, then a falling one
    ([100, 111, 112, 113, 114, 113], None),                            # four
    ([100, 111, 112, 113, 114, 115, 116, 115], None),                  # the week after the fifth rose too
    ([100, 111, 112, 111, 113, 114, 115, 114], [35]),                  # a falling week on the way is not counted
])
def test_a_falling_week_after_a_fibonacci_number_of_rising_ones(weeks, at):
    got = told([1.0, 1.0], ends=[5 * i for i in range(len(weeks))], weekly=[float(w) for w in weeks])
    assert got.get("ell_fib_week") == at
