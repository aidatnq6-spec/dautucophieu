"""Mã theo dõi theo các quy tắc có kết quả rõ (spec 2026-12-27-quy-tac-ro-design.md)."""

import math
from datetime import date, datetime, timedelta, timezone

import pytest

from investment_agent.domain.rule_checks import COMPARED, RULES, STATES, _moments, matches_now
from investment_agent.market.clear_rules import BY_CANDLE, clear_rules, rules_board, ticker_candles
from investment_agent.market.price_history import PriceHistoryStore


def weekdays(n: int, last: date = date(2026, 12, 25)) -> list[str]:
    out = []
    while len(out) < n:
        if last.weekday() < 5:
            out.append(last.isoformat())
        last -= timedelta(days=1)
    return out[::-1]


def bars(close: list[float]) -> dict:
    n = len(close)
    return {"days": weekdays(n), "close": close, "high": [c * (1.01 + (i % 7) / 500) for i, c in enumerate(close)], "low": [c * (0.99 - (i % 5) / 500) for i, c in enumerate(close)],
            "volume": [1000.0 * (1 + (i * 7 % 13) / 4) for i in range(n)], "value": [math.inf] * n}


def told(rule, verdicts, gaps, **kw):
    return {"id": rule, "lesson": "Bài 03", "scope": "stocks", "expect": "worse", "text": rule, "verdict": verdicts[0], **kw, "h": {h: {"verdict": v, "gap": g} for h, v, g in zip(("20", "60"), verdicts, gaps)}}


def test_only_clear_rules_count_and_their_side_is_what_was_measured():
    got = clear_rules({"rules": [told("week_down", ("yes", "yes"), (-0.01, -0.02)), told("week_far", ("none", "opposite"), (0.01, 0.03)), told("old_low", ("yes", "opposite"), (-0.01, 0.01)),
                                 told("ma20_below", ("none", "few"), (-0.01, None)), told("index_dow_up", ("yes", "yes"), (0.01, 0.01), scope="index")]})
    assert {k: (v["way"], v["gaps"], v["state"]) for k, v in got.items()} == {"week_down": ("worse", {"20": -0.01, "60": -0.02}, True), "week_far": ("better", {"60": 0.03}, False)}
    assert clear_rules(None) == {}


def test_the_lists_name_real_rules():
    assert (STATES | COMPARED | BY_CANDLE) <= {r["id"] for r in RULES if r["scope"] == "stocks"}


@pytest.mark.parametrize("cut", [400, 463, 517, 588, 600])
def test_a_ticker_matches_now_what_the_measurement_said_of_that_session(cut):
    close = [100 + i * 0.03 + 14 * math.sin(i / 17) + 5 * math.sin(i / 5) for i in range(600)]
    whole = bars(close)
    part = {k: v[:cut] for k, v in whole.items()}
    now, then = matches_now(part, week_over=False), _moments(whole, at=cut - 1)
    daily = {k for k in STATES if not k.startswith("week")}
    assert daily & now.keys() == {k for k in daily if cut - 1 in then.get(k, [])}
    assert "usual" not in now and all(now[k] == 0 for k in now if k in STATES)
    assert now["ma20_below" if close[cut - 1] < sum(close[cut - 20:cut]) / 20 else "ma20_above"] == 0


def test_an_event_tells_how_many_sessions_ago_and_a_finished_week_is_read():
    fall = [100.0 + i * 0.1 for i in range(300)] + [129 - 2 * i for i in range(1, 11)]
    got = matches_now(bars(fall), week_over=True)
    assert got["ma20_lost_neg" if "ma20_lost_neg" in got else "ma20_lost_pos"] == 9 and got["week_ma10_lost"] in (0, 5)
    assert matches_now(bars([100.0] * 100), week_over=True) == {}


def test_a_candle_is_scaled_to_the_adjusted_close_and_missing_ones_are_not_made_up():
    days = weekdays(320)
    closes, charted = [(d, 50.0) for d in days], [{"t": d, "o": "100", "h": "110", "l": "95", "c": "100", "v": 7} for d in days[10:-1]]
    series, whole = ticker_candles(closes, charted, [(date.fromisoformat(days[-1]), 102.0, 98.0, 100.0, 9)])
    assert whole and len(series["close"]) == 310 and (series["high"][0], series["low"][0], series["volume"][0]) == (pytest.approx(55), pytest.approx(47.5), 7)
    assert (series["high"][-1], series["volume"][-1]) == (pytest.approx(51), 9)
    series, whole = ticker_candles(closes, charted, [])
    assert not whole and len(series["close"]) == 320 and series["high"] == series["close"]


def test_the_board_names_what_it_could_not_read(tmp_path):
    store, days = PriceHistoryStore(tmp_path), weekdays(320)
    for symbol, closes in {"DWN": [[d, str(200 - i * 0.3)] for i, d in enumerate(days)], "NEW": [[d, "10"] for d in days[-40:]], "OLD": [[d, "10"] for d in days[:-3]]}.items():
        store.save(symbol, {"closes": closes})
    checks = {"month": "2026-12", "rules": [told("ma50_below", ("yes", "yes"), (-0.01, -0.02)), told("high_loud", ("yes", "none"), (0.01, 0.0)), told("middle_high", ("yes", "none"), (0.01, 0.0))]}
    out = rules_board(tmp_path, ["DWN", "NEW", "OLD", "NONE"], lambda s: [], checks, datetime(2026, 12, 27, 9, tzinfo=timezone(timedelta(hours=7))))
    assert (out["date"], out["short"], out["no_candles"], out["missing"], out["compared"]) == ("2026-12-25", ["NEW"], ["DWN"], ["OLD", "NONE"], ["middle_high"])
    assert [(r["symbol"], r["thin"], r["matches"]) for r in out["rows"]] == [("DWN", None, [{"id": "ma50_below", "ago": 0, "on": "2026-12-25"}])]
    assert out["rules"]["ma50_below"]["matched"] == 1 and out["rules"]["ma50_below"]["common"] is False
    assert rules_board(tmp_path, ["NONE"], lambda s: [], None, datetime(2026, 12, 27, 9, tzinfo=timezone(timedelta(hours=7))))["rows"] == []
