"""Sóng Elliott, Bài 19 (spec 2026-12-28-song-elliott-design.md): hard and soft gaps, islands, and the close back through a gap."""

import random
from datetime import date, timedelta

from investment_agent.domain.elliott_gaps import gap_now, gap_rules, hard_gaps, islands, lost_gaps
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE

IDS = {"ell_island_top": "worse", "ell_island_low": "better", "ell_gap_out": "better", "ell_gap_tired": "worse", "ell_gap_fall": "worse", "ell_gap_lost": "worse"}


def bars(*spans):
    """(low, high) a session."""
    return [h for _, h in spans], [lo for lo, _ in spans]


def test_the_rules_are_events_that_need_candles():
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 19"} == IDS
    assert not set(IDS) & STATES and set(IDS) <= BY_CANDLE


def test_a_hard_gap_leaves_the_whole_candle_before_it():
    high, low = bars((10, 11), (11.5, 12), (12, 13), (10, 11.9), (10, 11), (8, 9.5))
    assert hard_gaps(high, low) == ([1], [3, 5])            # 12 on 12 touches; 11.9 is under 12
    high, low = bars((10, 11), (11.005, 12))
    assert hard_gaps(high, low) == ([], [])                 # under 0.1%: a rounding, not a gap


def test_an_island_has_a_gap_on_each_side_and_nothing_over_the_water():
    high, low = bars((9, 10), (11, 12), (11.2, 12.5), (9.5, 10.5))
    assert islands(high, low) == ([3], [])
    high, low = bars((9, 10), (11, 12), (10.2, 12.5), (9.5, 10.5))
    assert islands(high, low) == ([], [])                   # one candle of the island comes down to the way out
    high, low = bars((9, 10), (9.8, 12), (11.2, 12.5), (9.5, 10.5))
    assert islands(high, low) == ([], [])                   # no gap on the way in
    turned = [(20 - h, 20 - lo) for lo, h in ((9, 10), (11, 12), (11.2, 12.5), (9.5, 10.5))]
    assert islands(*bars(*turned)) == ([], [3])
    long = lambda k: bars((9, 10), *[(11, 12)] * k, (9, 10))  # noqa: E731
    assert islands(*long(20)) == ([21], []) and islands(*long(21)) == ([], [])


def test_a_gap_is_lost_by_a_close_through_it_and_not_by_a_wick():
    high, low = bars((9, 10), (11, 12), (9.5, 11.5), (9.4, 11), (9, 10))
    assert lost_gaps(high, low, [10, 11.5, 10.5, 9.9, 9.5]) == [3]   # told once
    assert lost_gaps(high, low, [10, 11.5, 10.5, 10.2, 10]) == []


def test_the_break_and_the_tired_gap():
    flat = [(9.9, 10.1)] * 70
    high, low = bars(*flat, (10.5, 10.8))
    close = [10.0] * 70 + [10.7]
    assert gap_rules(None, high, low, close)["ell_gap_out"] == [70]
    wide = bars(*flat[:-5], (8, 10.1), *flat[-4:], (10.5, 10.8))
    assert gap_rules(None, *wide, close)["ell_gap_out"] == []         # the range before was not narrow
    close = [10.0] * 60 + [10 + 0.4 * k for k in range(1, 11)]
    high, low = [c + 0.3 for c in close], [c - 0.3 for c in close]
    opens = [close[0], *close[:-1]]
    assert gap_rules(opens, high, low, close)["ell_gap_tired"] == []  # opened at the close before
    opens[69] = close[68] + 0.1
    assert gap_rules(opens, high, low, close)["ell_gap_tired"] == [69]
    opens[62] = close[61] + 0.1                                       # the rise is still under 30%
    assert gap_rules(opens, high, low, close)["ell_gap_tired"] == [69] and gap_rules(None, high, low, close)["ell_gap_tired"] == []


def test_the_check_tells_them_on_real_days():
    rng, c = random.Random(8), [100.0]
    for _ in range(3000):
        c.append(c[-1] * (1 + rng.gauss(0.0003, 0.018)))
    days, d = [], date(2010, 1, 4)
    while len(days) < len(c):
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += timedelta(days=1)
    wick = [abs(rng.gauss(0, 0.004)) for _ in c]
    b = {"days": days, "open": [c[0], *(v * (1 + rng.gauss(0, 0.004)) for v in c[:-1])], "close": c, "high": [v * (1 + w) for v, w in zip(c, wick)], "low": [v * (1 - w) for v, w in zip(c, wick)],
         "volume": [1e6] * len(c), "value": [1e11] * len(c)}
    got = _moments(b)
    assert all(got[k] for k in ("ell_island_top", "ell_island_low", "ell_gap_tired", "ell_gap_fall", "ell_gap_lost"))
    assert not _moments(b | {"open": None})["ell_gap_tired"]


def rows(*spans):
    """(low, high, close) a session."""
    return [(date(2026, 1, 1) + timedelta(days=i), c, h, lo, c) for i, (lo, h, c) in enumerate(spans)]


def test_the_newest_gap_no_close_went_through_is_told():
    day = lambda i: (date(2026, 1, 1) + timedelta(days=i)).isoformat()  # noqa: E731
    base = [(9, 10, 9.8), (11, 12, 11.5), (12.5, 13, 12.8)]
    got = gap_now(rows(*base))
    assert got == {"close": 12.8, "gap": {"way": "up", "on": day(2), "low": 12.0, "high": 12.5, "sessions": 0}, "island": None}
    got = gap_now(rows(*base, (11.8, 12.9, 11.9)))["gap"]             # through the second gap, not the first
    assert (got["on"], got["low"], got["high"], got["sessions"]) == (day(1), 10.0, 11.0, 2)
    assert gap_now(rows(*base, (11.8, 12.9, 12.1)))["gap"]["on"] == day(2)  # only a wick
    down = gap_now(rows((9, 10, 9.5), (7, 8, 7.5)))["gap"]
    assert (down["way"], down["low"], down["high"]) == ("down", 8.0, 9.0)
    assert gap_now(rows(*base[:2], *[(11, 12, 11.5)] * 59))["gap"]["sessions"] == 59 and gap_now(rows(*base[:2], *[(11, 12, 11.5)] * 60)) is None
    assert gap_now(rows((9, 10, 9.8), (9, 10, 9.8))) is None and gap_now([]) is None


def test_an_island_is_told_for_twenty_sessions_with_the_close_that_came_back():
    day = lambda i: (date(2026, 1, 1) + timedelta(days=i)).isoformat()  # noqa: E731
    top = [(9, 10, 9.8), (11, 12, 11.5), (11.2, 12.5, 12), (9.5, 10.5, 10)]
    assert gap_now(rows(*top))["island"] == {"kind": "top", "from": day(1), "to": day(2), "on": day(3), "sessions": 0, "back": None}
    assert gap_now(rows(*top, (10, 11.3, 11.1)))["island"]["back"] == day(4)
    assert gap_now(rows(*top, *[(9.5, 10.5, 10)] * 19))["island"]["sessions"] == 19 and gap_now(rows(*top, *[(9.5, 10.5, 10)] * 20))["island"] is None
    low = gap_now(rows(*[(20 - h, 20 - lo, 20 - c) for lo, h, c in top]))["island"]
    assert (low["kind"], low["on"]) == ("low", day(3))
