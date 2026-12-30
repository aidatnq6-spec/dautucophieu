"""Sóng Elliott, Bài 18 (spec 2026-12-28-song-elliott-design.md): double fail swings, three highs or lows on one level, and the second entry at a neckline."""

import random
from datetime import date, timedelta

from investment_agent.domain.elliott_patterns import again, beyond, fail_swings, neck_now, pattern_rules, three_levels
from investment_agent.domain.lesson_patterns import heads
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.domain.swings import swings
from investment_agent.market.clear_rules import BY_CANDLE

FAILS = {"ell_fail_up": "better", "ell_fail_down": "worse", "ell_fail_week_up": "better", "ell_fail_week_down": "worse"}
IDS = FAILS | {"ell_three_highs": "worse", "ell_three_lows": "better", "ell_neck_down": "worse", "ell_neck_up": "better"}

NEXT = {"ell_shoulder_down": "worse", "ell_shoulder_up": "better"}


def path(*points, step=2):
    """Straight legs between the points, `step` sessions each."""
    out = [float(points[0])]
    for a, b in zip(points, points[1:]):
        out += [a + (b - a) * k / step for k in range(1, step + 1)]
    return out


def test_the_rules_are_events_and_the_fail_swings_need_candles():
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 18"} == IDS
    assert not set(IDS) & STATES and set(IDS) & BY_CANDLE == set(FAILS)


def test_a_fail_swing_is_two_candles_one_way_then_a_close_past_the_second():
    opens, high, low, close = [10, 11, 12.5], [11.2, 12.2, 12.8], [9.8, 10.8, 10.4], [11, 12, 10.7]
    assert fail_swings(opens, high, low, close) == ([], [2])
    assert fail_swings(opens, high, low, [11, 12, 10.8]) == ([], [])       # at the low, not under it
    assert fail_swings(opens, [12.2, 12.2, 12.8], low, close) == ([], [])  # the highs do not rise
    assert fail_swings([10, 12.1, 12.5], high, low, close) == ([], [])     # the second candle is red
    turned = lambda v: [20 - x for x in v]  # noqa: E731
    assert fail_swings(turned(opens), turned(low), turned(high), turned(close)) == ([2], [])


def test_three_highs_on_one_level_turn_at_the_lower_of_the_two_lows_between():
    c = path(80, 100, 88, 101, 86, 100, 80, 78)
    at = next(i for i, v in enumerate(c) if i > 10 and v < 86)
    assert three_levels(c, swings(c)["pivots"]) == {"high": [at], "low": []}
    assert three_levels(path(80, 100, 88, 101, 86, 100, 88, 110), swings(path(80, 100, 88, 101, 86, 100, 88, 110))["pivots"])["high"] == []  # over them first
    far = path(80, 100, 88, 105, 86, 100, 80, 78)
    assert three_levels(far, swings(far)["pivots"])["high"] == []


def test_the_second_entry_waits_for_the_neckline_to_be_tried_and_left_again():
    base = [80, 100, 88, 115, 88, 101, 86]                # shoulder, head, shoulder over a flat neckline at 88
    tried, away = path(*base, 88.5, 84), path(*base, 80, 70)
    for c, found in ((tried, True), (away, False)):
        x = [h for h in heads(c, swings(c)["pivots"]) if h["way"] == "down"]
        assert len(x) == 1 and bool(again(c, x[0])) == found
    k = again(tried, [h for h in heads(tried, swings(tried)["pivots"])][0])
    assert tried[k] < 88 and tried[k] < tried[k - 1] and max(tried[k - 3:k]) >= 88 * 0.99


def test_the_second_entry_of_the_shoulders_is_a_close_past_the_turn_beside_the_right_one():
    """Elliott, Bài 23."""
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 23"} == NEXT
    assert not set(NEXT) & (STATES | BY_CANDLE)
    c = [*path(80, 100, 86, 115, 90, 101), 95, 90.5]      # the neckline rises from 86 to 90 and stands at 94 here
    shape = lambda v: next(h for h in heads(v, swings(v)["pivots"]) if h["on"] == 12)  # noqa: E731
    late, back, once = [*c, 90, 89.5, 85], [*c, 102, 89], [*c[:-1], 89]
    assert beyond(late, shape(late)) == 14                 # at the turn is not past it
    assert beyond(back, shape(back)) is None               # over the right shoulder first
    assert beyond(once, shape(once)) == 12                 # both lines in one session
    turned = [200 - v for v in late]
    assert beyond(turned, shape(turned)) == 14 and shape(turned)["kind"] == "low"
    rules = lambda v: pattern_rules(v, swings(v)["pivots"], {"open": None}, [], {"open": None})  # noqa: E731
    assert (rules(late)["ell_shoulder_down"], rules(turned)["ell_shoulder_up"], rules(back)["ell_shoulder_down"]) == ([14], [14], [])


def dated(closes):
    return [(date(2026, 1, 1) + timedelta(days=i), c, c, c, c) for i, c in enumerate(closes)]


def test_the_neckline_is_told_from_the_right_shoulder_until_a_close_settles_it():
    c = path(80, 100, 88, 115, 87, 101, 90.5)             # the neckline falls from 88 to 87
    n = len(c)
    assert neck_now(dated(c[:n - 1])) is None              # the right shoulder is not known yet: under 10% off it
    got = neck_now(dated(c))
    day = lambda i: (date(2026, 1, 1) + timedelta(days=i)).isoformat()  # noqa: E731
    assert (got["kind"], got["state"], got["left"], got["head"], got["right"], got["edge"], got["on"]) == ("high", "waiting", day(2), day(6), day(10), 101.0, None)
    assert got["neck"] == round(87 - 1 / 4 * (n - 1 - 8), 2) and got["sessions"] == 0
    lost, over = neck_now(dated([*c, 85])), neck_now(dated([*c, 95, 102]))
    assert (lost["state"], lost["on"]) == ("passed", day(n)) and (over["state"], over["on"]) == ("failed", day(n + 1))
    assert neck_now(dated([*c, 85, *[85] * 19]))["state"] == "passed" and neck_now(dated([*c, 85, *[85] * 20])) is None
    turned = neck_now(dated([200 - v for v in c]))
    assert turned is None or turned["kind"] == "low"


def test_the_check_tells_them_on_real_days_and_leaves_candles_out_without_opens():
    rng, c = random.Random(8), [100.0]
    for _ in range(6000):
        c.append(c[-1] * (1 + rng.gauss(0.0003, 0.018)))
    opens = [c[0], *c[:-1]]
    high, low = [max(a, b) * 1.004 for a, b in zip(opens, c)], [min(a, b) * 0.996 for a, b in zip(opens, c)]
    days, d = [], date(2000, 1, 3)
    while len(days) < len(c):
        days += [d.isoformat()] if d.weekday() < 5 else []
        d += timedelta(days=1)
    b = {"days": days, "open": opens, "high": high, "low": low, "close": c, "volume": [1e6] * len(c), "value": [5e10] * len(c)}
    got = _moments(b)
    assert all(got[rule] for rule in IDS)
    assert set(got["ell_fail_week_up"]) <= {i for i in range(len(days) - 1) if date.fromisoformat(days[i]).isocalendar()[1] != date.fromisoformat(days[i + 1]).isocalendar()[1]}
    bare = _moments({k: v for k, v in b.items() if k != "open"})
    assert not any(bare[rule] for rule in FAILS) and bare["ell_neck_down"] == got["ell_neck_down"]
    assert pattern_rules(c, swings(c)["pivots"], {"open": None}, [], {"open": None})["ell_fail_up"] == []
