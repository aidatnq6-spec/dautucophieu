"""Các quy tắc đảo chiều của khóa cao cấp, Bài 06 (spec 2026-12-28-cho-hoi-roi-ban-design.md)."""

from datetime import date, timedelta

from investment_agent.domain.lesson_reversal import reversal_moments, turns, week_lows
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.domain.swings import swings
from investment_agent.market.clear_rules import BY_CANDLE

CANDLES = {"week_turn_top", "week_turn_low", "day_turn_top"}


def told(closes, strength=None, *, lost=(), opens=None, grid=()):
    day = {"open": opens, "high": closes, "low": closes, "close": closes}
    ends = list(range(4, len(closes), 5))
    week = {"open": None, "high": [closes[i] for i in ends], "low": [closes[i] for i in ends], "close": [closes[i] for i in ends]}
    return reversal_moments(day, swings(closes)["pivots"], strength or [50.0] * len(closes), lost, ends, week, [50.0] * len(ends), grid)


def test_the_lessons_twelve_rules_and_which_of_them_need_candles():
    ids = {r["id"] for r in RULES if r["lesson"] == "Cao cấp, Bài 06"}
    assert len(ids) == 12 and ids == set(told([1.0, 1.0]))
    assert ids & STATES == {"week_sto20"} and ids & BY_CANDLE == CANDLES | {"week_sto20"}


def test_a_reversal_candle_counts_only_at_the_end_of_a_rise_or_a_fall():
    rise = [100.0, 105.0, 110.0, 115.0]
    # the last bar opens over the one before and closes under where that one opened; or leaves a long upper shadow
    assert turns([99, 104, 109, 114, 126], [101, 106, 111, 125, 127], [98, 103, 108, 113, 112], [*rise[:3], 125, 113.5], 3) == ([], [])  # closes under 20% of the rise
    assert turns([99, 104, 109, 114, 126], [101, 106, 111, 125, 140], [98, 103, 108, 113, 125], [100, 105, 110, 125, 127], 3) == ([4], [])
    assert turns([99, 104, 109, 114, 126], [101, 106, 111, 125, 128], [98, 103, 108, 113, 125], [100, 105, 110, 125, 127], 3) == ([], [])
    assert turns([101, 96, 91, 86, 73], [102, 97, 92, 87, 88], [99, 94, 89, 74, 72], [100, 95, 90, 75, 80], 3) == ([], [])      # the body does not cover the last one
    assert turns([101, 96, 91, 86, 74], [102, 97, 92, 87, 77], [99, 94, 89, 74, 60], [100, 98, 90, 75, 76], 3) == ([], [4])


def test_a_lost_neckline_is_split_by_rsi_on_the_whole_number_and_by_the_divergence_at_the_head():
    closes = [80.0, 100.0, 88.0, 115.0, 90.0, 101.0, 90.5]
    cold, mid = [60.0] * 6 + [30.4], [60.0] * 6 + [30.5]
    assert [told(closes, s)[k] for s in (cold, mid) for k in ("neck_cold", "neck_mid")] == [[6], [], [], [6]]
    assert told(closes, cold, lost=[6])["low_cold"] == [6] and told(closes, mid, lost=[6])["low_cold"] == []
    assert told(closes)["neck_split"] == []      # RSI flat: no divergence


def test_a_weekly_divergence_is_told_at_the_close_over_the_high_between_the_two_lows():
    closes = [120.0, 100.0, 112.0, 95.0, 106.0, 111.0, 113.0]
    pivots = swings(closes)["pivots"]
    assert week_lows(closes, pivots, [1, 2, 3, 5], [25.0, 45.0, 32.0, 40.0]) == [6]
    assert week_lows(closes, pivots, [1, 2, 3, 5], [32.0, 45.0, 25.0, 40.0]) == []
    assert week_lows(closes, pivots, [1], [25.0]) == []                       # the week of the second low is not over


def test_without_opens_no_candle_is_read_and_the_past_never_changes():
    n = 420
    closes = [100 + 14 * ((i * 7919) % 13 - 6) / 6 + i / 20 for i in range(n)]
    opens = [closes[0], *closes[:-1]]
    high, low = [max(a, z) * 1.02 for a, z in zip(opens, closes)], [min(a, z) * 0.97 for a, z in zip(opens, closes)]
    b = {"days": [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(n)], "open": opens, "close": closes, "high": high, "low": low, "volume": [1.0] * n, "value": [1e12] * n}
    ids = {r["id"] for r in RULES if r["lesson"] == "Cao cấp, Bài 06"}
    whole = _moments(b)
    assert any(whole[k] for k in ids)
    assert not any(_moments({k: v for k, v in b.items() if k != "open"})[k] for k in CANDLES)
    for cut in (250, 333):
        part = _moments({k: v[:cut] for k, v in b.items()})
        for k in ids:
            seen = [i for i in whole[k] if i < cut - 7]     # the week still running is told once it is over
            assert [i for i in part[k] if i < cut - 7] == seen, k
