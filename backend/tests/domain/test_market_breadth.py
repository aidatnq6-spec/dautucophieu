from datetime import date, timedelta

import pytest

from investment_agent.domain.market_breadth import lopsided, market_breadth

DAYS = [(date(2025, 1, 1) + timedelta(days=i)).isoformat() for i in range(200)]


def line(step, n=200, start=100.0):
    return [start + step * i for i in range(n)]


def board(index, tickers, **kw):
    kw = {"banks": set(), "vn30": set(), "min_tickers": 3, "min_group": 1, **kw}
    return market_breadth(list(zip(DAYS, index, strict=True)), {s: dict(zip(DAYS, v, strict=False)) for s, v in tickers.items()}, **kw)


def test_the_newest_session_counts_the_tickers_above_their_average_and_the_groups_moves():
    out = board(line(1), {"BNK": line(1), "BIG": line(-0.1), "SML": line(-0.2), "NEW": [50.0] * 10}, banks={"BNK"}, vn30={"BNK", "BIG"})
    assert out["end"] == DAYS[-1]
    assert out["above_ma50"] == {"above": 1, "counted": 3}  # NEW has no price today
    m20 = out["moves"][0]
    assert m20["sessions"] == 20 and m20["index"] == pytest.approx(299 / 279 - 1, abs=1e-4)
    assert (m20["up"], m20["down"]) == (1, 2)
    assert m20["groups"]["banks"] == {"tickers": 1, "median": pytest.approx(299 / 279 - 1, abs=1e-4)}
    assert m20["groups"]["vn30"]["tickers"] == 2 and m20["groups"]["rest"]["tickers"] == 1
    assert out["moves"][1]["sessions"] == 60


def test_a_group_too_small_has_no_median():
    out = board(line(1), {"A": line(1), "B": line(1), "C": line(1)}, banks={"A"}, min_group=2)
    assert out["moves"][0]["groups"]["banks"] == {"tickers": 1, "median": None}


def test_the_advance_decline_line_adds_each_session_and_starts_at_nought():
    out = board(line(1), {"A": line(1), "B": line(1), "C": line(-0.1), "FLAT": [10.0] * 200})
    assert len(out["line"]) == 200 and out["line"][0] == {"date": DAYS[0], "index": 100.0, "ad": 0}
    assert out["line"][-1]["ad"] == 199  # two up, one down, one unchanged


def test_an_index_rising_over_falling_stocks_is_named_and_past_ones_are_followed_60_sessions():
    out = board(line(1), {"A": line(1), "B": line(-0.1), "C": line(-0.1)})
    assert out["state"] == "weak_rise"
    h = out["history"]
    # counted from the first session with enough tickers having an MA50 (the 50th); marks at least 20 sessions apart
    assert [e["date"] for e in h["episodes"]] == [DAYS[i] for i in range(49, 200, 20)]
    first, last = h["episodes"][0], h["episodes"][-1]
    assert (first["up"], first["down"]) == (1, 2)
    assert first["after"] == pytest.approx(209 / 149 - 1, abs=1e-4) and first["worst"] == 0
    assert last["after"] is None and last["worst"] is None  # 60 sessions have not passed
    assert h["weak"] == {"counted": 5, "up": 5, "median": pytest.approx(249 / 189 - 1, abs=1e-1), "median_worst": 0}
    assert h["usual"]["counted"] == 5 and h["from"] == DAYS[49]


@pytest.mark.parametrize("step, tickers, state", [(1, 1, "broad_rise"), (0.01, -0.1, "no_rise"), (-0.1, -0.1, "no_rise")])
def test_the_label_needs_both_a_rise_and_more_falling_tickers(step, tickers, state):
    assert board(line(step), {s: line(tickers) for s in "ABC"})["state"] == state


def test_half_the_tickers_falling_is_not_most_of_them():
    assert board(line(1), {"A": line(1), "B": line(-0.1), "C": line(-0.1), "FLAT": [10.0] * 200})["state"] == "broad_rise"


def test_lopsided_sessions_are_marked_and_the_low_ones_followed_60_sessions():
    days = [(date(2024, 1, 1) + timedelta(days=i)).isoformat() for i in range(400)]
    level = [100.0] * 260 + [80.0] * 20 + [100.0] * 120          # 20% under the year's high, then back
    up, down = [100] * 400, [100] * 400
    up[270], down[270] = 160, 40                                  # four to one, while low
    up[272] = 0                                                   # 100 counted: too few to say
    up[395], down[395] = 30, 170
    out = lopsided(list(zip(days, level)), up, down, min_tickers=150)
    assert out["groups"]["up_low"] == {"counted": 1, "up": 1, "median": 0.25, "median_worst": 0.0}
    assert out["groups"]["low"]["counted"] == 1 and out["groups"]["down"]["counted"] == 0
    assert [(r["date"], r["way"], r["low"]) for r in out["recent"]] == [(days[395], "down", False)]
    assert out["last"] == {"date": days[-1], "up": 100, "down": 100, "way": None, "low": False, "index": 0.0} and out["since"] == days[250]


def test_too_few_tickers_gives_no_history_and_too_few_sessions_no_board():
    out = board(line(1), {"A": line(1)})
    assert out["history"] is None and out["state"] is None
    assert market_breadth([(DAYS[0], 1.0)], {}, banks=set(), vn30=set()) is None
