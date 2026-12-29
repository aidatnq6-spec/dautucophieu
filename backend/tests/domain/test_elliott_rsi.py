"""Sóng Elliott, Bài 10 (spec 2026-12-28-song-elliott-design.md): a close over the newest high with or without RSI over its own, and five waves whose
fifth has less RSI than the third."""

from datetime import date, timedelta

from investment_agent.domain.elliott_rsi import momentum_moments
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE


def turn(kind, price, at, known):
    return {"kind": kind, "price": price, "at": at, "known": known}


def told(closes, strength, pivots):
    return {k: v for k, v in momentum_moments(closes, strength, pivots).items() if v}


def test_the_tenth_lessons_three_rules_are_events_read_from_closes():
    ids = {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 10"}
    assert ids == {"ell_rsi_both": "better", "ell_rsi_alone": "worse", "ell_rsi_fifth": "worse"} and set(ids) == set(momentum_moments([1.0], [None], []))
    assert not set(ids) & (STATES | BY_CANDLE)


HIGH = turn("high", 100.0, 8, 10)
CLOSES = [90.0] * 8 + [100.0, 95.0, 89.0, 95.0, 99.0, 100.0, 101.0, 102.0]    # the first close over 100 is session 14


def strength(top, now, at=8):
    out = [50.0] * len(CLOSES)
    out[at], out[14] = top, now
    return out


def test_a_close_over_the_newest_high_is_told_once_by_whether_rsi_passed_its_own_high_too():
    assert told(CLOSES, strength(70.0, 71.0), [HIGH]) == {"ell_rsi_both": [14]}
    assert told(CLOSES, strength(70.0, 70.0), [HIGH]) == {"ell_rsi_alone": [14]}


def test_the_old_highs_rsi_is_the_most_within_five_sessions_of_it():
    assert told(CLOSES, strength(75.0, 72.0, at=3), [HIGH]) == {"ell_rsi_alone": [14]}
    assert told(CLOSES, strength(75.0, 72.0, at=2), [HIGH]) == {"ell_rsi_both": [14]}
    assert told(CLOSES, strength(75.0, 72.0, at=11), [HIGH]) == {"ell_rsi_both": [14]}     # after the high was known, RSI is of the way back


def test_only_the_newest_high_counts_and_only_once_known():
    lower = turn("high", 94.0, 9, 10)
    assert told(CLOSES, strength(70.0, 71.0), [HIGH, lower]) == {"ell_rsi_alone": [11]}    # 95 over 94; the older high is no longer the nearest
    assert told([90.0] * 8 + [100.0, 101.0, 89.0] + [95.0] * 5, strength(70.0, 71.0), [HIGH]) == {}   # passed before it was known as a high


def test_no_rsi_yet_is_not_a_reading():
    assert told(CLOSES, [None] * len(CLOSES), [HIGH]) == {}


TURNS = [("low", 110.0), ("high", 130.0), ("low", 100.0), ("high", 120.0), ("low", 105.0), ("high", 150.0), ("low", 130.0), ("high", 160.0)]    # a new low starts the count
WAVES = [turn(k, p, 3 * i, 3 * i + 1) for i, (k, p) in enumerate(TURNS)]


def test_five_waves_whose_fifth_has_less_rsi_than_the_third():
    def rsi(third, fifth):
        return [90.0 if i == 9 else third if i == 14 else fifth if i == 20 else 50.0 for i in range(23)]     # the third runs over 13 to 15, the fifth over 19 to 21

    def fifths(strength, waves=WAVES):
        return momentum_moments([110.0] * 23, strength, waves)["ell_rsi_fifth"]
    assert fifths(rsi(80.0, 79.0)) == [22]
    assert fifths(rsi(80.0, 80.0)) == []
    assert fifths([None] * 14 + rsi(80.0, 79.0)[14:]) == []                                # a third wave read in part
    assert fifths(rsi(80.0, 79.0), [*WAVES[:6], turn("low", 118.0, 18, 19), WAVES[7]]) == []     # the fourth enters the first: not five waves


def test_the_check_reads_them_from_the_tickers_own_closes():
    n = 700
    days = [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)]
    close = [100.0 + (i % 60) * (1.0 if i % 60 < 30 else 0) + (60 - i % 60) * (1.0 if i % 60 >= 30 else 0) + i * 0.1 for i in range(n)]
    b = {"days": days, "close": close, "high": close, "low": close, "volume": [1000.0] * n, "value": [1e12] * n}
    out = _moments(b)
    assert out["ell_rsi_both"] or out["ell_rsi_alone"]
