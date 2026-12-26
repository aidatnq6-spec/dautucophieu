from datetime import date, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError

from investment_agent.domain.model_portfolios import SAMPLES, Basket, against_own, track

DAYS = [(date(2026, 1, 5) + timedelta(days=i)).isoformat() for i in range(100)]
INDEX = {d: 1000 + i for i, d in enumerate(DAYS)}
CLOSES = {"AAA": {d: 10 + 0.1 * i for i, d in enumerate(DAYS)}, "BBB": {d: 20 - 0.05 * i for i, d in enumerate(DAYS)}}
BASKET = {"id": "b1", "name": "Thử", "start": "2026-01-10", "picks": [{"symbol": "AAA", "weight": "60"}, {"symbol": "BBB", "weight": "40"}]}


def test_the_lessons_three_samples_are_six_stocks_each_from_the_day_of_the_lesson():
    assert [s.id for s in SAMPLES] == ["1A", "1B", "2A"] and all(len(s.picks) == 6 and s.start == date(2024, 8, 19) for s in SAMPLES)
    assert {p.symbol for p in SAMPLES[1].picks} - {p.symbol for p in SAMPLES[0].picks} == {"HAH", "SZC"}


def test_weights_add_to_a_hundred_and_no_stock_twice():
    Basket.model_validate(BASKET)
    for picks in ([{"symbol": "AAA", "weight": "60"}], [{"symbol": "AAA", "weight": "50"}, {"symbol": "AAA", "weight": "50"}], [{"symbol": "AAA", "weight": "0"}, {"symbol": "BBB", "weight": "100"}]):
        with pytest.raises(ValidationError):
            Basket.model_validate({**BASKET, "picks": picks})


def test_bought_on_the_day_and_left_alone():
    out = track(Basket.model_validate(BASKET), CLOSES, INDEX)
    a, b = CLOSES["AAA"], CLOSES["BBB"]
    want = 0.6 * a[DAYS[-1]] / a[DAYS[5]] + 0.4 * b[DAYS[-1]] / b[DAYS[5]] - 1
    assert (out["from"], out["to"], out["reason"]) == (DAYS[5], DAYS[-1], None) and abs(float(out["return"]) - want) < 0.0001
    assert out["index"] == "0.0935" and out["fall"]["deepest"] == "0.0000" and [p["symbol"] for p in out["picks"]] == ["AAA", "BBB"] and Decimal(out["picks"][1]["return"]) < 0
    assert sum(Decimal(w) for w in out["weights"].values()) == Decimal(1) and out["weights"]["AAA"] > "0.60"


def test_a_stock_without_a_price_that_day_is_named_and_nothing_is_worked_out():
    late = {**CLOSES, "BBB": {d: v for d, v in CLOSES["BBB"].items() if d > DAYS[40]}}
    assert track(Basket.model_validate(BASKET), late, INDEX) == {"reason": "no_price", "missing": ["BBB"]}
    assert track(Basket.model_validate({**BASKET, "start": "2026-05-01"}), CLOSES, INDEX) == {"reason": "too_new", "missing": []}


def test_the_owners_books_beside_it_over_the_days_both_have():
    series = [{"date": d, "portfolio": str(100 + i)} for i, d in enumerate(DAYS[20:])]
    out = against_own(track(Basket.model_validate(BASKET), CLOSES, INDEX), series, INDEX)
    assert out["from"] == DAYS[20] and out["own"] == "0.7900" and Decimal(out["basket"]) > 0 and out["index"] == "0.0775"
    assert against_own({"reason": "no_price", "missing": []}, series, INDEX) is None and against_own(track(Basket.model_validate(BASKET), CLOSES, INDEX), [], INDEX) is None
