from datetime import date, timedelta
from decimal import Decimal

import pytest

from investment_agent.domain.rule_checks import RULES, block_test, check_rules, overall, strategies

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


@pytest.mark.parametrize("two, whole", [(("yes", "none"), "yes"), (("none", "none"), "none"), (("opposite", "none"), "opposite"), (("yes", "opposite"), "mixed"),
                                        (("few", "none"), "none"), (("few", "few"), "few")])
def test_the_two_horizons_make_one_word(two, whole):
    assert overall(two) == whole


def bars(close, volume=None, low=None):
    n = len(close)
    return {"days": DAYS[:n], "close": close, "low": low or close, "volume": volume or [1000.0] * n, "value": [20e9] * n}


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


def test_a_session_vn_index_does_not_have_is_left_out():
    index = [(d, 1000.0) for d in DAYS if d != DAYS[300]]
    assert check_rules({"AAA": bars([100.0 + i % 9 for i in range(900)])}, index, whole={}, banks=set())


def test_the_usual_of_a_market_rule_is_only_the_sessions_it_could_be_told_at():
    index = [(d, 1000.0 * 1.002 ** i) for i, d in enumerate(DAYS)]  # up 4% in any 20 sessions
    later = DAYS[600:]                                             # tickers are only on file from session 600
    whole = {f"S{k}": {d: 100.0 - i * 0.1 * (1 if (i // 40) % 2 else -1) for i, d in enumerate(later)} for k in range(150)}
    got = {r["id"]: r for r in check_rules({}, index, whole=whole, banks=set())}["index_weak_rise"]["h"]["20"]
    assert 0 < got["n"] < 300 and got["usual"] == pytest.approx(1.002 ** 20 - 1, abs=1e-3)
