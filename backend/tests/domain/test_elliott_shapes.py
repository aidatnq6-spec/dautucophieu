"""Sóng Elliott, Bài 13 (spec 2026-12-28-song-elliott-design.md): a fifth wave that stops short, a first fall of five waves, and two corrections in a row of
the same pattern."""

from datetime import date, timedelta

from investment_agent.domain.elliott_shapes import shape_moments
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.domain.swings import swings
from investment_agent.market.clear_rules import BY_CANDLE


def path(turns, step=5):
    """A straight way of `step` sessions between two turns."""
    return [float(turns[0])] + [a + (b - a) * i / step for a, b in zip(turns, turns[1:]) for i in range(1, step + 1)]


def told(turns):
    closes = path(turns)
    return shape_moments(closes, swings(closes)["pivots"]), closes


def test_the_thirteenth_lessons_three_rules_are_events_read_from_closes():
    ids = {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 13"}
    assert ids == {"ell_cut5": "worse", "ell_first_five": "worse", "ell_same_shape": "better"}
    assert set(ids) == set(shape_moments([1.0], [])) and not set(ids) & (STATES | BY_CANDLE)


# a low, a lower low at 100 where the count starts, then waves 1 to 5
FALL = [150, 110, 130]


def test_a_fifth_wave_under_the_third_high_is_told_the_day_its_high_is_known():
    out, closes = told([*FALL, 100, 120, 110, 150, 130, 145, 120])
    day, = out["ell_cut5"]
    assert closes[day] <= 145 * 0.95 < closes[day - 1]


def test_a_fifth_over_the_third_or_a_broken_rule_is_no_short_fifth():
    assert told([*FALL, 100, 120, 110, 150, 130, 160, 130])[0]["ell_cut5"] == []
    assert told([*FALL, 100, 120, 110, 150, 118, 145, 120])[0]["ell_cut5"] == []     # the fourth enters the first
    assert told([*FALL, 100, 130, 110, 135, 131.5, 134, 110])[0]["ell_cut5"] == []   # a fourth too small to be a turn


def test_a_first_fall_of_five_waves_that_keeps_the_rise_is_told_when_its_low_is_known():
    five, closes = told([110, 100, 200, 180, 190, 165, 175, 150, 200])
    day, = five["ell_first_five"]
    assert closes[day - 1] < 150 * 1.10 <= closes[day]
    assert told([110, 100, 200, 170, 182, 150, 200])[0]["ell_first_five"] == []                       # three waves
    assert told([110, 100, 200, 180, 190, 165, 175, 150, 160, 140, 148, 130, 200])[0]["ell_first_five"] == []   # nine
    assert told([110, 100, 125, 118, 123, 108, 113, 95, 130])[0]["ell_first_five"] == []              # the whole rise is given back


def test_two_corrections_in_a_row_of_one_pattern_and_of_two():
    zigzag, flat = [160, 180, 130], [170, 199, 169]
    same = told([110, 100, 200, *zigzag, 260, 210, 232, 180, 260])[0]
    assert len(same["ell_same_shape"]) == 1
    other = told([110, 100, 200, *flat, 260, 210, 232, 185, 260])[0]
    assert other["ell_same_shape"] == []


def test_the_second_correction_starts_from_the_first_ones_low_and_from_a_higher_high():
    assert told([110, 100, 200, 160, 180, 130, 195, 165, 178, 145, 230])[0]["ell_same_shape"] == []


def test_later_sessions_do_not_move_an_event():
    turns = [110, 100, 200, 160, 180, 130, 260, 210, 232, 180, 260]
    out, closes = told(turns)
    for n in range(len(closes) - 20, len(closes)):
        part = shape_moments(closes[:n], swings(closes[:n])["pivots"])
        for rule, days in part.items():
            assert days == [d for d in out[rule] if d < n]


def test_the_check_reads_them_from_the_tickers_own_closes():
    n = 900
    days = [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)]
    once = path([110, 100, 200, 160, 180, 130, 260, 210, 232, 180, 260, 110], 8)
    close = [once[i % (len(once) - 1)] for i in range(n)]
    out = _moments({"days": days, "close": close, "high": close, "low": close, "volume": [1000.0] * n, "value": [1e12] * n})
    assert out["ell_same_shape"]
