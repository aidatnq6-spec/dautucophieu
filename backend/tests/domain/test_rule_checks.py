import random
from datetime import date, timedelta
from decimal import Decimal

import pytest

from investment_agent.domain.rule_checks import CUTS, RULES, STATES, _moments, _most, block_test, check_rules, overall, strategies

DAYS = [(date(2020, 1, 1) + timedelta(days=i)).isoformat() for i in range(900)]


def test_a_rule_is_judged_on_whole_windows_not_on_tickers_that_move_together():
    # 100 tickers doing the same in the same three windows are three observations, not three hundred
    events = [(b * 20, 0.05) for b in range(3) for _ in range(100)]
    got = block_test(events, [(b * 20, 0.0) for b in range(3)], h=20, expect="better")
    assert got["n"] == 300 and got["windows"] == 3 and got["verdict"] == "few"


@pytest.mark.parametrize("expect, sign, verdict", [("better", 1, "yes"), ("better", -1, "opposite"), ("worse", -1, "yes"), ("worse", 1, "opposite")])
def test_a_clear_difference_is_read_against_what_the_lesson_says(expect, sign, verdict):
    events = [(b * 20, sign * (0.05 + 0.001 * (b % 3))) for b in range(20)]
    assert block_test(events, [(b * 20, 0.0) for b in range(20)], h=20, expect=expect)["verdict"] == verdict


def test_a_difference_that_comes_and_goes_is_none():
    events = [(b * 20, 0.05 * (-1) ** b) for b in range(20)]
    got = block_test(events, [(b * 20, 0.0) for b in range(20)], h=20, expect="better")
    assert got["verdict"] == "none" and got["usual"] == 0


def test_windows_without_the_usual_are_left_out():
    assert block_test([(0, 0.1), (500, 0.1)], [(0, 0.0)], h=20, expect="better")["windows"] == 1
    assert block_test([], [(0, 0.0)], h=20, expect="better")["n"] == 0


def test_time_is_cut_from_many_starts_and_clear_takes_more_than_half_of_them():
    rng = random.Random(3)
    usual = [(i, 0.0) for i in range(0, 4000)]
    events = [(i, 0.012 + rng.gauss(0, 0.05)) for i in range(0, 4000, 37)]
    for h in (20, 60):
        got = block_test(events, usual, h=h, expect="better")
        assert got["cuts"] == CUTS == 20 and (got["verdict"] == "yes") == (got["clear"] * 2 > CUTS)
    again = block_test([(i + 7, v) for i, v in events], [(i + 7, v) for i, v in usual], h=20, expect="better")
    assert {k: again[k] for k in ("gap", "clear", "verdict", "windows")} == {k: v for k, v in block_test(events, usual, h=20, expect="better").items() if k in ("gap", "clear", "verdict", "windows")}


def test_half_of_the_starts_is_not_enough_and_a_clear_one_must_point_the_same_way():
    cut = lambda gap, differs, k: [(gap, 9, differs)] * k  # noqa: E731
    assert _most(cut(0.02, True, 10) + cut(0.01, False, 10))[1:] == (10, False) and _most(cut(0.02, True, 11) + cut(0.01, False, 9))[1:] == (11, True)
    assert _most(cut(0.02, True, 11) + cut(-0.03, True, 9))[1:] == (9, False)       # 9 the way of the average, 11 against it
    assert _most(cut(0.02, None, 10) + cut(0.02, True, 10))[1:] == (10, None) and _most(cut(None, None, 20)) == (None, 0, None)


def test_a_clear_rule_is_clear_at_every_start_and_few_windows_are_few_at_all():
    events = [(b * 20 + 5, 0.05 + 0.001 * (b % 3)) for b in range(20)]
    clear = block_test(events, [(i, 0.0) for i in range(420)], h=20, expect="better")
    assert (clear["clear"], clear["verdict"]) == (20, "yes")
    few = block_test(events[:7], [(i, 0.0) for i in range(420)], h=20, expect="better")
    assert (few["clear"], few["verdict"], few["windows"]) == (0, "few", 7)


@pytest.mark.parametrize("two, whole", [(("yes", "none"), "yes"), (("none", "none"), "none"), (("opposite", "none"), "opposite"), (("yes", "opposite"), "mixed"),
                                        (("few", "none"), "none"), (("few", "few"), "few")])
def test_the_two_horizons_make_one_word(two, whole):
    assert overall(two) == whole


def bars(close, volume=None, low=None, high=None):
    n = len(close)
    return {"days": DAYS[:n], "close": close, "high": high or close, "low": low or close, "volume": volume or [1000.0] * n, "value": [20e9] * n}


def test_every_rule_is_reported_and_a_ticker_with_little_trading_is_left_out():
    index = [(d, 1000.0 + i % 7) for i, d in enumerate(DAYS)]
    wave = [100 * (1.25 if (i // 30) % 2 else 1.0) + i * 0.05 for i in range(900)]
    thin = {**bars(wave), "value": [1e9] * 900}
    out = check_rules({"AAA": bars(wave), "THIN": thin}, index, whole={"AAA": dict(zip(DAYS, wave))}, banks=set())
    assert [r["id"] for r in out] == [r["id"] for r in RULES]
    by = {r["id"]: r for r in out}
    only = check_rules({"AAA": bars(wave)}, index, whole={"AAA": dict(zip(DAYS, wave))}, banks=set())
    assert by["dow_up"]["h"] == {r["id"]: r for r in only}["dow_up"]["h"]
    assert by["dow_up"]["h"]["20"]["n"] > 0 and by["index_no_banks"]["verdict"] == "few"


def test_a_burst_is_bought_at_its_close_and_the_pullback_at_the_first_close_at_half():
    close = [100.0] * 200 + [106.5] + [107.0] * 4 + [103.0] + [110.0] * 200
    volume = [1000.0] * 200 + [3000.0] + [1500.0] * 4 + [1400.0] + [1000.0] * 200
    index = [(d, 1000.0) for d in DAYS[:len(close)]]
    by = {r["id"]: r["h"]["20"] for r in check_rules({"AAA": bars(close, volume)}, index, whole={}, banks=set())}
    assert by["burst_chase"]["n"] == 1 and by["burst_chase"]["median"] == pytest.approx(110 / 106.5 - 1, abs=1e-4)
    assert by["burst_half"]["n"] == 1 and by["burst_half"]["median"] == pytest.approx(110 / 103 - 1, abs=1e-4)
    assert by["burst_half_quiet"]["n"] == 1  # 1400 is under half of 3000


def test_following_the_trend_acts_the_session_after_and_pays_for_each_change():
    closes = [(date(2010, 1, 1) + timedelta(days=i), Decimal(v)) for i, v in enumerate([100, 120, 105, 130, 115, 140, 120, 150])]
    rows = {r["id"]: r for r in strategies(closes)}
    assert rows["hold"]["grew"] == pytest.approx(1.5) and rows["hold"]["changes"] == 0
    assert rows["only_up"]["inside"] < 1 and rows["only_up"]["grew"] < 1.5


def test_moving_averages_since_a_day_use_the_closes_before_it_and_stay_out_until_there_is_an_average():
    closes = [(date(2010, 1, 1) + timedelta(days=i), Decimal(100 + i)) for i in range(300)]
    rows = {r["id"]: r for r in strategies(closes, since=closes[250][0])}
    assert list(rows) == ["hold", "not_down", "only_up", "ma20", "ma50", "ma200", "ma50_200", "week10", "week_order", "macd_up", "macd_pos_up", "macd_week_pos"]
    assert all(r["grew"] == pytest.approx(399 / 349, abs=0.01) and r["changes"] == 0 and r["inside"] == 1 for n, r in rows.items() if n not in ("not_down", "only_up", "macd_up", "macd_pos_up"))
    assert {r["id"]: r for r in strategies(closes)}["ma200"]["inside"] == pytest.approx(100 / 299, abs=1e-3)


def test_the_week_acts_from_its_last_session_and_the_order_holds_until_it_turns():
    first = date(2020, 1, 6)  # a Monday
    level = [100 + 2 * i for i in range(80)] + [259 - 4 * i for i in range(40)]
    closes = [(first + timedelta(days=7 * (i // 5) + i % 5), Decimal(v)) for i, v in enumerate(level)]
    rows = {r["id"]: r for r in strategies(closes)}
    assert rows["week10"]["changes"] == 2 and rows["week_order"]["changes"] == 2   # in once, out once
    assert rows["week_order"]["inside"] == pytest.approx((105 - 50) / 119, abs=0.05)   # week 10 to the fifth falling week


def test_the_averages_speak_of_their_sessions():
    index = [(d, 1000.0) for d in DAYS]
    close = [100.0] * 300 + [100 * 1.02 ** i for i in range(1, 41)] + [100 * 1.02 ** 40 * 0.985 ** i for i in range(1, 201)] + [100.0] * 100
    by = {r["id"]: r["h"]["20"] for r in check_rules({"AAA": bars(close)}, index, whole={}, banks=set())}
    assert by["golden"]["n"] == 1 and by["death"]["n"] == 1 and by["week_far"]["n"] >= 1
    assert by["ma20_above"]["n"] > 0 and by["ma20_below"]["n"] > 0 and by["week_up"]["n"] > 0 and by["week_down"]["n"] > 0


def test_macd_has_four_cases_and_an_ambush_is_a_cross_back_up_above_zero():
    from investment_agent.domain.rule_checks import ambushes, macd_case
    assert [macd_case(*v) for v in ((1, 0.5), (1, 2), (-1, -2), (-1, 0), (None, 1), (1, None))] == ["pos_up", "pos_down", "neg_up", "neg_down", None, None]
    assert ambushes([None, "neg_up", "pos_up", "pos_down", "pos_down", "pos_up", "pos_down", "neg_down", "neg_up", "pos_up"]) == [5]


def test_an_old_high_passed_by_a_wick_then_by_a_close_then_tested_again():
    index = [(d, 1000.0) for d in DAYS]
    close = [100.0] * 150 + [120.0] * 5 + [105.0] * 20 + [118.0] * 5 + [122.0] + [130.0] * 5 + [121.0] + [140.0] * 100
    high = list(close)
    high[177] = 121.0   # the wick alone, three sessions before the close
    by = {r["id"]: r["h"]["20"] for r in check_rules({"AAA": bars(close, high=high)}, index, whole={}, banks=set())}
    assert [by[k]["n"] for k in ("high_wick", "high_closed", "high_retest", "low_closed")] == [1, 1, 1, 0]
    assert by["high_closed"]["median"] == pytest.approx(140 / 122 - 1, abs=1e-4) and by["high_closed"]["rose"] == 1
    assert by["high_retest"]["median"] == pytest.approx(140 / 121 - 1, abs=1e-4) and 0 <= by["high_closed"]["usual_rose"] <= 1


def test_a_session_vn_index_does_not_have_is_left_out():
    index = [(d, 1000.0) for d in DAYS if d != DAYS[300]]
    assert check_rules({"AAA": bars([100.0 + i % 9 for i in range(900)])}, index, whole={}, banks=set())


def test_the_usual_of_a_market_rule_is_only_the_sessions_it_could_be_told_at():
    index = [(d, 1000.0 * 1.002 ** i) for i, d in enumerate(DAYS)]  # up 4% in any 20 sessions
    later = DAYS[600:]                                             # tickers are only on file from session 600
    whole = {f"S{k}": {d: 100.0 - i * 0.1 * (1 if (i // 40) % 2 else -1) for i, d in enumerate(later)} for k in range(150)}
    got = {r["id"]: r for r in check_rules({}, index, whole=whole, banks=set())}["index_weak_rise"]["h"]["20"]
    assert 0 < got["n"] < 300 and got["usual"] == pytest.approx(1.002 ** 20 - 1, abs=1e-3)


def test_daily_rsi_is_read_as_the_trend_board_rounds_it_and_only_while_it_lasts():
    flat = [100.0 + i % 2 for i in range(200)]
    rise, fall = _moments(bars(flat + [101 + i for i in range(1, 60)])), _moments(bars(flat + [100 - i for i in range(1, 60)]))
    assert rise["rsi_high"] == [220, 240] and "rsi_low" not in rise
    assert fall["rsi_low"] == [220, 240] and "rsi_high" not in fall
    assert not {"rsi_high", "rsi_low"} & set(_moments(bars(flat)))
    assert {"rsi_high", "rsi_low"} <= STATES


@pytest.mark.parametrize("value, rule", [(69.5, "rsi_high"), (69.49, None), (30.49, "rsi_low"), (30.5, None)])
def test_the_edges_of_rsi_are_those_of_the_board(monkeypatch, value, rule):
    monkeypatch.setattr("investment_agent.domain.rule_checks.rsi", lambda closes: [value] * len(closes))
    found = _moments(bars([100.0 + i % 2 for i in range(200)]))
    assert {k for k, sessions in found.items() if sessions and k.startswith("rsi")} == ({rule} if rule else set())


def _bursts(close_after, starts):
    """A ticker that jumps on heavy volume at each start and then follows close_after(start) for sixty sessions."""
    close, volume = [100.0] * len(DAYS), [1000.0] * len(DAYS)
    for s in starts:
        volume[s] = 3000.0
        for i in range(s, min(s + 90, len(DAYS))):
            close[i] = 107.0 if i == s else 107.0 * (1 + close_after(s) * min(i - s, 60) / 60) if i - s < 89 else 100.0
    return bars(close, volume)


def test_each_rule_is_also_measured_before_and_from_the_split_day():
    starts = list(range(150, 800, 100))
    cut = DAYS[starts[3]]  # the day itself is in the later part
    index = [(d, 1000.0) for d in DAYS]
    stock = {"AAA": _bursts(lambda s: 0.1 if s < starts[3] else -0.1, starts)}
    rule = {r["id"]: r for r in check_rules(stock, index, whole={}, banks=set(), split=cut)}["burst_chase"]
    before, since = rule["periods"]["before"]["60"], rule["periods"]["since"]["60"]
    assert (before["n"], since["n"]) == (3, 4) and before["n"] + since["n"] == rule["h"]["60"]["n"]
    assert before["gap"] > 0 > since["gap"]
    assert before["verdict"] == since["verdict"] == "few"  # fewer than eight separate stretches on either side
    assert set(before) == {"n", "windows", "gap", "verdict"}


def test_the_split_leaves_the_whole_period_as_it_was_and_covers_index_rules():
    level = [1000.0 * (1.25 if (i // 30) % 2 else 1.0) + i * 0.05 for i in range(len(DAYS))]
    index = list(zip(DAYS, level))
    one, two = (check_rules({"AAA": bars([v / 10 for v in level])}, index, whole={}, banks=set(), split=DAYS[k]) for k in (300, 500))
    assert [(r["id"], r["h"], r["verdict"]) for r in one] == [(r["id"], r["h"], r["verdict"]) for r in two]
    for r in one:
        for h in ("20", "60"):
            assert r["periods"]["before"][h]["n"] + r["periods"]["since"][h]["n"] == r["h"][h]["n"], r["id"]
    assert {r["id"]: r for r in one}["index_dow_up"]["periods"]["since"]["20"]["n"] > 0
