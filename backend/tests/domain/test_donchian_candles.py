"""Chuyên đề Donchian (spec 2026-12-28-song-elliott-design.md): a close across the middle line, and a bearish engulfing by its place in the channel."""

from datetime import date, timedelta

from investment_agent.domain.donchian import middle_now
from investment_agent.domain.donchian_candles import engulf_moments, week_edge
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE

IDS = {"ell_engulf_top": "worse", "ell_engulf_low": "better"}
DAY = date(2026, 1, 1)


def days(closes, wick=0.5):
    opens = [closes[0], *closes[:-1]]
    return [(DAY + timedelta(days=k), o, max(o, c) + wick, min(o, c) - wick, c) for k, (o, c) in enumerate(zip(opens, closes))]


def test_a_close_under_the_middle_line_is_told_until_an_edge_is_touched():
    up = [100.0 + k for k in range(30)]                       # channel of the 20 sessions before: 108.5 to 129.5, middle 119
    fall = [*up, 117.0]
    assert middle_now(days(fall)) == {"way": "down", "on": (DAY + timedelta(days=30)).isoformat(), "ago": 0, "middle": 119.0, "upper": 129.5, "lower": 108.5}
    assert middle_now(days([*fall, 116.0]))["ago"] == 1       # its own day's edges stay
    assert middle_now(days([*fall, 108.0])) is None           # the lower edge is touched
    assert middle_now(days([*up, 131.0])) is None and middle_now(days(up[:15])) is None


def test_the_newest_crossing_stands_and_grows_old():
    up = [100.0 + k for k in range(30)]
    assert middle_now(days([*up, 117.0, 123.0]))["way"] == "up"
    assert middle_now(days([*up, *[117.0] * 20])) is not None and middle_now(days([*up, *[117.0] * 21])) is None


def series(tail, start=(100.0, 0.1)):
    """220 sessions up, then the candles of `tail` as (open, close); wicks of 0.1."""
    first, step = start
    closes = [first + step * k for k in range(220)]
    rows = [*zip([closes[0], *closes[:-1]], closes), *tail]
    return [o for o, _ in rows], [max(r) + 0.1 for r in rows], [min(r) - 0.1 for r in rows], [c for _, c in rows]


REST = [(121.0, 120.6), (120.6, 121.0)] * 7                   # the upper edge, 122.1, stands from the candle before


def test_an_engulfing_candle_is_told_by_its_place_in_a_rise():
    at_top = series([(121.9, 122.0), *REST, (121.2, 122.0), (122.0, 120.9)])
    assert engulf_moments(*at_top) == {"ell_engulf_top": [len(at_top[0]) - 1], "ell_engulf_low": []}
    moving = series([(121.2, 122.0), (122.0, 120.9)])
    assert engulf_moments(*moving)["ell_engulf_top"] == []    # the edge has not stood ten sessions
    low = series([(121.9, 122.0), (122.0, 120.6), (120.6, 120.8), (120.8, 120.5)])
    assert engulf_moments(*low) == {"ell_engulf_top": [], "ell_engulf_low": [len(low[0]) - 1]}


def test_no_engulfing_without_opens_a_rise_or_a_larger_body():
    tail = [(121.9, 122.0), *REST, (121.2, 122.0), (122.0, 120.9)]
    opens, high, low, closes = series(tail)
    assert engulf_moments(None, high, low, closes) == {"ell_engulf_top": [], "ell_engulf_low": []}
    assert engulf_moments([*opens[:-1], 121.9], high, low, closes)["ell_engulf_top"] == []      # opens inside the candle before
    falling = series([(o - 0, c - 0) for o, c in tail], start=(200.0, -0.3))
    assert engulf_moments(*falling)["ell_engulf_top"] == []


def test_the_two_rules_are_events_that_need_the_candles():
    told = {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Donchian"}
    assert IDS.items() <= told.items() and set(IDS) <= BY_CANDLE and not set(IDS) & STATES
    opens, high, low, closes = series([(121.9, 122.0), *REST, (121.2, 122.0), (122.0, 120.9)])
    n = len(closes)
    b = {"days": [(DAY + timedelta(days=k)).isoformat() for k in range(n)], "open": opens, "high": high, "low": low, "close": closes, "volume": [1.0] * n, "value": [1e12] * n}
    assert _moments(b)["ell_engulf_top"] == [n - 1]


def test_a_big_weekly_candle_over_a_flat_edge_is_told_at_its_week_end_when_the_weekly_rsi_is_from_65():
    # 26 weeks between 119.4 and 120.6, then one closes over the edge; each week ends five sessions after the last
    closes = [120.0 + (0.6 if k % 2 else -0.6) for k in range(26)] + [126.0]
    week = {"open": [closes[0], *closes[:-1]], "high": [c + 1 for c in closes], "low": [c - 1 for c in closes], "close": closes}
    ends, hot = [5 * k + 4 for k in range(27)], [50.0] * 26 + [64.5]
    assert week_edge(week, ends, hot) == {"ell_week_edge": [ends[-1]]}          # 64.5 is shown as 65
    assert week_edge(week, ends, [*hot[:-1], 64.4])["ell_week_edge"] == []
    assert week_edge({**week, "open": [*week["open"][:-1], 125.5]}, ends, hot)["ell_week_edge"] == []      # a small body
    assert week_edge({**week, "open": None}, ends, hot)["ell_week_edge"] == []
    moved = {**week, "high": [*week["high"][:23], 122.5, *week["high"][24:]]}
    assert week_edge(moved, ends, hot)["ell_week_edge"] == []                   # the edge has stood three weeks


def test_the_weekly_rule_goes_with_the_lesson_and_needs_the_candles():
    rule, = (r for r in RULES if r["id"] == "ell_week_edge")
    assert (rule["lesson"], rule["expect"], rule["scope"]) == ("Elliott, Donchian", "worse", "stocks")
    assert "ell_week_edge" in BY_CANDLE and "ell_week_edge" not in STATES
