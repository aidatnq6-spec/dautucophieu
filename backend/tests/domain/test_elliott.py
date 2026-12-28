"""Khóa Elliott, Bài 01 (spec 2026-12-28-song-elliott-design.md)."""

from datetime import date, timedelta

from investment_agent.domain.elliott import correction_moments, diagonal_moments, elliott_moments, five_waves, first_waves, wave_now
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.domain.swings import swings
from investment_agent.market.clear_rules import BY_CANDLE

FALL = [150.0, 120.0, 135.0]                       # a low, then a lower one: only a new low can start a count
WAVES = [*FALL, 100.0, 125.0, 105.0, 118.0]        # 100 to 125, back to 105: 80% given back; 118 makes the low known


def pivots(closes):
    return swings(closes)["pivots"]


def told(closes, volume=None):
    return elliott_moments(closes, volume or [1.0] * len(closes), pivots(closes))


def test_the_lessons_nine_rules_are_events_and_three_of_them_need_volume():
    ids = {r["id"] for r in RULES if r["lesson"] == "Elliott, Bài 01"}
    assert len(ids) == 9 and ids == set(told([1.0, 1.0])) and not ids & STATES
    assert ids & BY_CANDLE == {"ell_wave3_quiet", "ell_five_quiet", "ell_bounce_quiet"}


def test_the_third_wave_starts_at_the_first_close_over_the_first_waves_high():
    closes = [*WAVES, 124.0, 126.0, 130.0]
    (w,) = first_waves(closes, pivots(closes))
    assert (w["start"]["price"], w["top"]["price"], w["low"]["price"], w["passed"], w["lost"], round(w["given"], 2)) == (100.0, 125.0, 105.0, 8, None, 0.8)
    got = told(closes)
    assert got["ell_wave3"] == got["ell_wave3_deep"] == [8] and got["ell_wave3_quiet"] == []
    quiet = [1.0, 1.0, 1.0, 1.0, 9.0, 2.0, 5.0, 5.0, 5.0, 5.0]
    assert told(closes, quiet)["ell_wave3_quiet"] == [8]


def test_a_shallow_second_wave_is_not_a_deep_one():
    closes = [*FALL, 100.0, 140.0, 120.0, 133.0, 141.0]      # half given back
    got = told(closes)
    assert got["ell_wave3"] == [7] and got["ell_wave3_deep"] == []


def test_a_close_under_the_second_waves_low_ends_the_wait_and_a_start_that_is_no_new_low_is_none():
    lost = [*WAVES, 104.0, 126.0]
    assert [(w["passed"], w["lost"]) for w in first_waves(lost, pivots(lost))][:1] == [(None, 7)] and told(lost)["ell_wave3"] == []
    higher = [150.0, 90.0, 135.0, 100.0, 125.0, 105.0, 118.0, 126.0]
    assert 100.0 not in [w["start"]["price"] for w in first_waves(higher, pivots(higher))]


FIVE = [*FALL, 100.0, 125.0, 110.0, 170.0, 140.0, 180.0, 161.0]


def test_five_rising_waves_are_told_when_the_last_high_is_known_and_the_three_rules_hold():
    assert five_waves(pivots(FIVE)) and told(FIVE)["ell_five"] == [9]
    into_one = [*FALL, 100.0, 125.0, 110.0, 170.0, 124.0, 180.0, 161.0]       # the fourth falls into the first
    assert told(into_one)["ell_five"] == []
    shortest = [*FALL, 100.0, 140.0, 125.0, 160.0, 142.0, 190.0, 170.0]       # the third is the shortest of the three
    assert told(shortest)["ell_five"] == []
    volume = [1.0] * 6 + [9.0, 1.0, 5.0, 5.0]
    assert told(FIVE, volume)["ell_five_quiet"] == [9] and told(FIVE)["ell_five_quiet"] == []


def test_the_fifth_wave_starts_over_the_third_waves_high_after_a_fourth_that_keeps_the_rules():
    assert told(FIVE)["ell_wave5"] == [8]
    assert told([*FALL, 100.0, 125.0, 110.0, 170.0, 124.0, 180.0])["ell_wave5"] == []


def test_the_third_higher_high_and_low_are_told_once():
    up = [100.0, 88.0, 110.0, 97.0, 122.0, 108.0, 135.0, 120.0, 150.0, 133.0]
    down = [100.0, 113.0, 90.0, 101.0, 80.0, 90.0, 70.0, 78.0, 60.0, 67.0]
    assert [len(told(up)[f"ell_third_{w}"]) for w in ("up", "down")] == [1, 0]
    assert [len(told(down)[f"ell_third_{w}"]) for w in ("up", "down")] == [0, 1]


def test_a_quiet_bounce_is_a_lower_high_on_less_volume_than_the_fall_before_it():
    closes = [90.0, 130.0, 100.0, 120.0, 107.0]
    assert told(closes, [1.0, 1.0, 9.0, 2.0, 1.0])["ell_bounce_quiet"] == [4]
    assert told(closes, [1.0, 1.0, 2.0, 9.0, 1.0])["ell_bounce_quiet"] == []


def test_what_was_told_of_the_past_never_changes():
    n = 420
    closes = [100 + 14 * ((i * 7919) % 13 - 6) / 6 + i / 20 for i in range(n)]
    b = {"days": [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)], "close": closes, "high": closes, "low": closes,
         "volume": [float(1 + (i * 31) % 17) for i in range(n)], "value": [1e12] * n}
    ids = {r["id"] for r in RULES if r["lesson"].startswith("Elliott, ")}
    whole = _moments(b)
    assert any(whole[k] for k in ids)
    for cut in (250, 333):
        part = _moments({k: v[:cut] for k, v in b.items()})
        for k in ids:
            assert part[k] == [i for i in whole[k] if i < cut], k


NARROW = [100.0, 130.0, 108.0, 132.0, 110.0, 133.0]      # 30 > 24 > 23, the fourth wave inside the first
AFTER = [119.0, 115.0, 110.0]                            # 119 makes the last high known; 110 is under the line 2-4


def test_the_second_lessons_five_rules_are_events_on_closes_alone():
    ids = {r["id"] for r in RULES if r["lesson"] == "Elliott, Bài 02"}
    assert len(ids) == 5 and ids == set(diagonal_moments([1.0, 1.0], [])) and not ids & (STATES | BY_CANDLE)


def test_a_narrowing_diagonal_is_known_with_its_last_high_and_its_line_lost_later():
    closes = [*NARROW, *AFTER]
    got = diagonal_moments(closes, pivots(closes))
    assert (got["ell_diag"], got["ell_diag_narrow"], got["ell_diag_wide"], got["ell_diag_line"], got["ell_diag_fall"]) == ([6], [6], [], [8], [])
    higher = [*NARROW, 119.0, 160.0, 110.0]                # a new high first: the fifth wave had not ended
    assert diagonal_moments(higher, pivots(higher))["ell_diag_line"] == []


def test_a_widening_diagonal_a_falling_one_and_what_is_none():
    wide = [100.0, 120.0, 105.0, 130.0, 112.0, 150.0, 134.0]
    got = diagonal_moments(wide, pivots(wide))
    assert (got["ell_diag"], got["ell_diag_wide"], got["ell_diag_narrow"]) == ([6], [6], [])
    fall = [150.0, 115.0, 140.0, 110.0, 135.0, 108.0, 120.0]      # 35 > 30 > 27
    assert diagonal_moments(fall, pivots(fall))["ell_diag_fall"] == [6] and diagonal_moments(fall, pivots(fall))["ell_diag"] == []
    for none in ([100.0, 120.0, 105.0, 150.0, 118.0, 160.0, 140.0], [100.0, 120.0, 105.0, 150.0, 130.0, 160.0, 140.0]):   # neither shrinks nor grows; an impulse
        assert not any(diagonal_moments(none, pivots(none)).values())


def corrections(closes):
    return {k: v for k, v in correction_moments(closes).items() if v}


def test_the_third_lessons_six_rules_are_events_on_closes_alone():
    ids = {r["id"] for r in RULES if r["lesson"] == "Elliott, Bài 03"}
    assert len(ids) == 6 and ids == set(correction_moments([1.0, 1.0])) and not ids & (STATES | BY_CANDLE)


def test_a_correction_in_a_rise_is_named_when_its_last_low_is_known():
    rise = [110.0, 100.0, 200.0]                       # 100 to 200, then A at 160: 40 long
    for name, legs in {"ell_flat": [160.0, 198.0, 158.0], "ell_flat_run": [160.0, 210.0, 165.0], "ell_flat_wide": [160.0, 210.0, 150.0], "ell_zigzag": [160.0, 180.0, 130.0]}.items():
        closes = [*rise, *legs, legs[-1] * 1.06]
        assert corrections(closes) == {name: [6]}, name
    for none in ([160.0, 194.0, 150.0], [160.0, 198.0, 175.0], [160.0, 180.0, 95.0], [190.0, 199.5, 170.0]):   # C too long, too short; the rise given back; C at 2,618 or more
        assert corrections([*rise, *none, none[-1] * 1.06]) == {}, none


def test_a_triangles_two_entries_are_the_line_and_then_the_last_high():
    legs = [220.0, 200.0, 150.0, 190.0, 152.0, 180.0]
    got = corrections([210.0, *legs, 170.0, 174.0, 182.0])       # the line B-D falls 5 a session: 175, 170, 165
    assert (got["ell_tri_line"], got["ell_tri_top"]) == ([8], [9])
    assert not {"ell_tri_line", "ell_tri_top"} & set(corrections([210.0, *legs, 150.0, 185.0]))   # under the last low first


def test_the_wave_now_waits_then_is_passed_for_twenty_sessions():
    now = wave_now([*WAVES, 124.0])
    assert (now["state"], now["top"]["price"], now["low"]["price"], round(now["given"], 2), now["sessions"], now["fell"]) == ("waiting", 125.0, 105.0, 0.8, None, False)
    passed = wave_now([*WAVES, 126.0, 127.0])
    assert (passed["state"], passed["sessions"], passed["fell"]) == ("passed", 1, False)
    assert wave_now([*WAVES, 126.0, *[127.0] * 20])["sessions"] == 20 and wave_now([*WAVES, 126.0, *[127.0] * 21]) is None


def test_a_wave_passed_and_then_lost_says_so_and_one_never_passed_is_none():
    assert wave_now([*WAVES, 126.0, 104.0])["fell"] is True
    assert wave_now([*WAVES, 104.0]) is None and wave_now([]) is None and wave_now([1.0, 2.0]) is None
