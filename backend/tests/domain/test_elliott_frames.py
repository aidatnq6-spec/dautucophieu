"""Sóng Elliott, Bài 15 (spec 2026-12-28-song-elliott-design.md): the lesson's "golden buy", MACD turning up on the day while month and week rise."""

import random
from datetime import date, timedelta

from investment_agent.domain.elliott_frames import gold_now, golden, known
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.market.clear_rules import BY_CANDLE
from investment_agent.market.indicators import macd


def test_the_rule_is_an_event_of_closes_alone():
    rule, = [r for r in RULES if r["lesson"] == "Elliott, Bài 15"]
    assert (rule["id"], rule["expect"]) == ("ell_gold", "better") and "ell_gold" not in STATES | BY_CANDLE


def test_a_longer_frame_is_read_only_from_its_finished_bars():
    assert known([None, "a", "b"], [2, 4, 6], 8) == [None, None, None, None, "a", "a", "b", "b"]
    assert known([], [], 3) == [None] * 3


def walk(n=1500, seed=5, drift=0.0008):
    rng, c = random.Random(seed), [100.0]
    for _ in range(n - 1):
        c.append(c[-1] * (1 + drift + rng.uniform(-0.02, 0.02)))
    return c


def by_hand(c, weeks, months):
    line, signal = macd(c)
    wl, ws = macd([c[i] for i in weeks])
    ml, ms = macd([c[i] for i in months])
    out = []
    for i in range(1, len(c)):
        w, m = sum(e <= i for e in weeks) - 1, sum(e <= i for e in months) - 1
        if m < 0 or ms[m] is None or ws[w] is None or signal[i - 1] is None:
            continue
        if line[i - 1] <= signal[i - 1] and line[i] > signal[i] and wl[w] > ws[w] and (ml[m] > 0 or ml[m] > ms[m]):
            out.append(i)
    return out


def test_the_day_turns_up_while_week_and_month_rise():
    c = walk()
    weeks, months = list(range(4, 1500, 5)), list(range(20, 1500, 21))
    got = golden(c, weeks, months)
    assert got and got == by_hand(c, weeks, months)
    assert golden(c, weeks, months[:20]) == []                                   # too few months for a signal line
    assert golden(c[:900], [e for e in weeks if e < 900], [e for e in months if e < 900]) == [i for i in got if i < 900]


def test_the_newest_one_is_told_while_the_day_stays_over_its_signal():
    c = walk()
    weeks, months = list(range(4, 1500, 5)), list(range(20, 1500, 21))
    line, signal = macd(c)
    day = next(i for i in golden(c, weeks, months) if line[i + 1] > signal[i + 1])
    part = lambda n: gold_now(c[:n], [e for e in weeks if e < n], [e for e in months if e < n])  # noqa: E731
    assert part(day + 1) == day and part(day + 2) == day and part(day) is None
    lost = next(i for i in range(day, 1500) if line[i] <= signal[i])
    assert part(lost + 1) is None
    assert gold_now([1.0], [], []) is None


def test_the_check_reads_it_from_the_tickers_own_closes():
    c = walk()
    days = [d.isoformat() for i in range(2200) if (d := date(2018, 1, 1) + timedelta(days=i)).weekday() < 5][:1500]
    out = _moments({"days": days, "close": c, "high": c, "low": c, "volume": [1000.0] * 1500, "value": [1e12] * 1500})
    assert out["ell_gold"]
