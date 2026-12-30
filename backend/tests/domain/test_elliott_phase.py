"""Sóng Elliott, Bài 17 (spec 2026-12-28-song-elliott-design.md): MACD, the long and the short Stochastic in phase, breaks and additions by where Stochastic stands,
and the third divergence in a row."""

import random
from datetime import date, timedelta

from investment_agent.domain.donchian import edges, first_outs
from investment_agent.domain.elliott_phase import lines_of, phase_moments, phase_now, phases
from investment_agent.domain.macd_divergence import divergent, thirds
from investment_agent.domain.rule_checks import RULES, STATES, _moments
from investment_agent.domain.swings import swings
from investment_agent.market.clear_rules import BY_CANDLE
from investment_agent.market.indicators import macd

IDS = {"ell_buy_third": "better", "ell_sell_third": "worse", "ell_sto_against": "worse", "ell_break_calm": "better", "ell_add_hot": "worse", "ell_low_third": "better", "ell_high_third": "worse"}


def walk(n=2500, seed=8):
    rng, c = random.Random(seed), [100.0]
    for _ in range(n - 1):
        c.append(c[-1] * (1 + rng.gauss(0.0003, 0.018)))
    return {"high": [x * 1.006 for x in c], "low": [x * 0.994 for x in c], "close": c}


def weeks_of(day):
    ends = list(range(4, len(day["close"]), 5))
    return ends, {"high": [max(day["high"][e - 4:e + 1]) for e in ends], "low": [min(day["low"][e - 4:e + 1]) for e in ends], "close": [day["close"][e] for e in ends]}


def test_the_seventeenth_lessons_rules_are_events():
    assert {r["id"]: r["expect"] for r in RULES if r["lesson"] == "Elliott, Bài 17"} == IDS
    day = walk(300)
    assert set(phase_moments(day, *weeks_of(day), swings(day["close"])["pivots"])) == set(IDS) and not set(IDS) & STATES
    assert set(IDS) - BY_CANDLE == {"ell_low_third", "ell_high_third"}


def test_the_steps_go_agree_then_the_short_one_turns_against_then_with_again():
    day = walk()
    got, (line, signal, long_, slow, short, quick) = phases(day["high"], day["low"], day["close"]), lines_of(day["high"], day["low"], day["close"])
    assert {step for p in got if p for step in p[1:]} == {1, 2, 3} and {p[0] for p in got if p} == {"up", "down"}
    for i in range(1, len(got)):
        if slow[i] is None or signal[i] is None or quick[i - 1] is None:
            continue
        side = "up" if line[i] > signal[i] and long_[i] > slow[i] else "down" if line[i] < signal[i] and long_[i] < slow[i] else None
        assert (got[i] and got[i][0]) == side
        if not side:
            continue
        sign, before = 1 if side == "up" else -1, got[i - 1][1] if got[i - 1] and got[i - 1][0] == side else 1
        turned = sign * (short[i - 1] - quick[i - 1]), sign * (short[i] - quick[i])
        against, along = turned[0] >= 0 > turned[1], turned[0] <= 0 < turned[1]
        assert got[i][1] == (2 if against and before != 2 else 3 if along and before == 2 else before)


def test_the_line_beside_the_chart_tells_the_step_of_the_last_session_and_when_it_began():
    day, first = walk(), date(2016, 1, 4)
    rows = [(first + timedelta(days=i), c, h, low, c) for i, (h, low, c) in enumerate(zip(day["high"], day["low"], day["close"]))]
    steps, seen = phases(day["high"], day["low"], day["close"]), set()
    assert phase_now(rows[:33]) is None
    for n in range(300, 420):
        got, now, since = phase_now(rows[:n]), steps[n - 1], n - 1
        while now and steps[since - 1] and steps[since - 1][0] == now[0]:
            since -= 1
        at = n - 1
        while now and steps[at - 1] == now:
            at -= 1
        assert (got["side"], got["step"]) == (now or (None, None))
        assert (got["since"], got["at"]) == ((rows[since][0].isoformat(), rows[at][0].isoformat()) if now else (None, None))
        assert not now or got["macd"] == got["long"] == now[0]
        assert now or got["macd"] != got["long"]
        seen.add(now)
    assert {(side, step) for side in ("up", "down") for step in (1, 2, 3)} | {None} == seen


def test_the_rules_are_the_days_the_third_step_begins_and_the_breaks_by_stochastic():
    day = walk()
    (ends, week), got, h, low, c = weeks_of(day), None, day["high"], day["low"], day["close"]
    got = phase_moments(day, ends, week, swings(c)["pivots"])
    steps, (line, signal, long_, _, short, quick) = phases(h, low, c), lines_of(h, low, c)
    begins = lambda side: [i for i in range(1, len(c)) if steps[i] == (side, 3) and steps[i - 1] != (side, 3)]  # noqa: E731
    assert got["ell_buy_third"] and got["ell_buy_third"] == begins("up") and got["ell_sell_third"] == begins("down")
    ups = [i for i in range(1, len(c)) if quick[i - 1] is not None and short[i - 1] <= quick[i - 1] and short[i] > quick[i] and signal[i] is not None]
    assert got["ell_sto_against"] and got["ell_sto_against"] == [i for i in ups if 0 < line[i] < signal[i] and line[i] < line[i - 1]]
    calm = [k for k, way in first_outs(edges(h, low), c) if way == "up" and signal[k] is not None and line[k] > signal[k] and long_[k] is not None and 40 <= long_[k] <= 60]
    assert got["ell_break_calm"] == calm and calm
    channel, over = edges(week["high"], week["low"]), lambda i: (k := (i + 1) // 5 - 1) >= 19 and week["close"][k] > sum(channel[k]) / 2
    assert got["ell_add_hot"] and got["ell_add_hot"] == [i for i in ups if long_[i] > 80 and over(i)]


def test_a_third_divergence_needs_the_one_before_it_to_part_too_and_a_close_past_confirm():
    seen = {"low": 0, "high": 0}
    for seed in range(40):
        day = walk(seed=seed)
        (ends, week), c = weeks_of(day), day["close"]
        line, pivots = macd(week["close"])[0], swings(c, 0.05)["pivots"]
        got = thirds(c, ends, line, pivots)
        for kind, sign in (("low", 1), ("high", -1)):
            own = [p for p in pivots if p["kind"] == kind]
            for at in got[kind]:
                trio = [(x, a, z) for x, a, z in zip(own, own[1:], own[2:]) if z["known"] <= at <= z["at"] + 120
                        and sign * (x["price"] - a["price"]) >= 0 and sign * (a["price"] - z["price"]) >= 0 and divergent(x, a, ends, line, a["known"]) and divergent(a, z, ends, line, at)]
                assert trio
                seen[kind] += 1
    assert min(seen.values()) > 3


def test_the_check_tells_them_on_real_days():
    day = walk()
    days, d = [], date(2016, 1, 4)
    while len(days) < len(day["close"]):
        days += [d.isoformat()] if d.weekday() < 5 else []
        d += timedelta(days=1)
    got = _moments({"days": days, **day, "volume": [1e6] * len(days), "value": [5e10] * len(days)})
    assert all(got[rule] for rule in ("ell_buy_third", "ell_sell_third", "ell_sto_against", "ell_break_calm", "ell_add_hot"))
