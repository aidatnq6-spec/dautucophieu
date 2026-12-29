"""Sóng Elliott, Bài 11 (spec 2026-12-28-song-elliott-design.md): the close under the line 2-4 after five waves, the closes over the middle of a correction's
channel and over its B, and the low of a fall that has 5, 9, 13 waves."""

from datetime import date, timedelta

from investment_agent.domain.elliott_channels import WITHIN, base_lost, correction_levels, final_moments
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.domain.swings import swings
from investment_agent.market.clear_rules import BY_CANDLE


def turn(kind, price, at, known):
    return {"kind": kind, "price": price, "at": at, "known": known}


def path(turns, step=5):
    """A straight way of `step` sessions between two turns."""
    return [float(turns[0])] + [a + (b - a) * i / step for a, b in zip(turns, turns[1:]) for i in range(1, step + 1)]


def test_the_eleventh_lessons_four_rules_are_events_read_from_closes():
    ids = {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 11"}
    assert ids == {"ell_base_lost": "worse", "ell_corr_mid": "better", "ell_corr_b": "better", "ell_fall_count": "worse"}
    assert set(ids) == set(final_moments([1.0], [])) and not set(ids) & (STATES | BY_CANDLE)


# the line 2-4 rises one a session: 110 at 5, 120 at 15, 125 at 20
FIVE = [turn("low", 100.0, 0, 1), turn("high", 120.0, 3, 4), turn("low", 110.0, 5, 6), turn("high", 140.0, 10, 11), turn("low", 120.0, 15, 16), turn("high", 150.0, 20, 22)]


def after(*closes):
    return [100.0] * 22 + list(closes)     # the first one is the session the fifth high is known


def test_the_first_close_under_the_line_two_four_after_the_fifth_high_is_known():
    assert base_lost(after(140.0, 128.0, 128.9), FIVE) == 24     # the line is 127, 128, 129: a close at it is not under it
    assert base_lost(after(140.0, 145.0), FIVE) is None


def test_a_new_high_first_says_the_fifth_wave_was_not_over():
    assert base_lost(after(140.0, 151.0, 100.0), FIVE) is None


def test_a_close_under_the_line_is_waited_for_only_so_long():
    rising = [130.0 + i for i in range(200)]
    flat = [turn(p["kind"], p["price"] + (1000 if i == 5 else 0), p["at"], p["known"]) for i, p in enumerate(FIVE)]
    late = 20 + WITHIN
    assert base_lost(after(*rising)[:late] + [0.0], flat) == late
    assert base_lost(after(*rising)[:late + 1] + [0.0], flat) is None


# the line over the high and B falls one a session: 200 at 10, 190 at 20, 180 at 30; at A (15) it is 195, so the channel is 35 wide
ZIGZAG = [turn("low", 100.0, 0, 1), turn("high", 200.0, 10, 11), turn("low", 160.0, 15, 16), turn("high", 190.0, 20, 21), turn("low", 140.0, 30, 32)]


def rest(*closes):
    return [150.0] * 32 + list(closes)


def test_the_first_close_over_the_middle_the_edge_and_b():
    assert correction_levels(rest(150.0, 159.0, 163.0, 177.0, 191.0), ZIGZAG) == {"middle": 34, "edge": 35, "b": 36}     # the middle is 160,5, 159,5…; the edge 178, 177, 176, 175
    assert correction_levels(rest(150.0, 191.0), ZIGZAG) == {"middle": 33, "edge": 33, "b": 33}


def test_nothing_is_read_once_a_close_is_under_c():
    assert correction_levels(rest(150.0, 139.0, 191.0), ZIGZAG) == {}


def test_a_plain_flat_is_read_at_b_alone_and_a_zigzag_at_both():
    zigzag = path([100, 100, 200, 160, 184, 140, 200, 185])
    out = final_moments(zigzag, [])
    assert len(out["ell_corr_mid"]) == len(out["ell_corr_b"]) == 1 and out["ell_corr_mid"][0] < out["ell_corr_b"][0]
    flat = final_moments(path([100, 100, 200, 160, 198, 158, 210, 190]), [])
    assert flat["ell_corr_mid"] == [] and len(flat["ell_corr_b"]) == 1


def falls(turns):
    closes = path(turns)
    pivots = [p for p in swings(closes, 0.10)["pivots"]]
    return final_moments(closes, pivots)["ell_fall_count"], pivots


def test_a_fall_of_five_waves_is_told_the_day_its_low_is_known_and_one_of_three_is_not():
    five, pivots = falls([100, 200, 180, 190, 165, 175, 150, 200])
    assert five == [pivots[-1]["known"]] and pivots[-1]["kind"] == "low"
    assert falls([100, 200, 170, 182, 150, 200])[0] == []      # three
    assert falls([100, 200, 150, 200])[0] == []                # one: straight down


def test_the_check_reads_them_from_the_tickers_own_closes():
    n = 700
    days = [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)]
    once = path([100, 200, 160, 184, 140, 200, 100], 8)
    close = [once[i % (len(once) - 1)] for i in range(n)]
    out = _moments({"days": days, "close": close, "high": close, "low": close, "volume": [1000.0] * n, "value": [1e12] * n})
    assert out["ell_corr_b"] and out["ell_corr_mid"]
