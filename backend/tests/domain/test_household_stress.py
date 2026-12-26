"""Thử sức chịu đựng cả nhà (spec 2026-12-26 WI buổi 2, mục 1). Synthetic figures."""

from datetime import date
from decimal import Decimal as D

import pytest
from pydantic import ValidationError

from investment_agent.domain.household_stress import Shock, coverage, household_stress, shocked_loans, stocks_change
from investment_agent.domain.property_book import Loan

TODAY = date(2027, 1, 15)
LOAN = Loan.model_validate({"id": "l", "name": "Vay nhà", "balance": "120000000", "rate": "12", "months_left": 12, "method": "declining"})
ROWS = [{"symbol": "AAA", "value": D(100), "beta": "1.5"}, {"symbol": "BBB", "value": D(50), "beta": None}, {"symbol": "CCC", "value": None, "beta": "1"}]
AMOUNTS = {"reserve": D(0), "cash": D(50), "deposit": D(400), "bond": D(50), "gold": D(120), "stocks": D(350), "crypto": D(30)}


def run(shock, **more):
    base = dict(shock=Shock.model_validate(shock), today=TODAY, amounts=AMOUNTS, deductions=D(0), stock_ratio=D("0.35"),
                stock_rows=[{"symbol": "AAA", "value": D(350), "beta": "1"}], net_worth=D(2000), property_total=D(1000), loans=(), quick=D(100),
                income=D(30), spending=D(20))
    return household_stress(**{**base, **more})


def test_each_stock_moves_by_its_beta_and_those_without_a_figure_are_named():
    assert stocks_change(ROWS, D(-20)) == (D(-30), [{"symbol": "BBB", "reason": "no_beta"}, {"symbol": "CCC", "reason": "no_price"}])
    assert stocks_change(ROWS, None) == (D(0), [])
    assert stocks_change([{"symbol": "AAA", "value": D(100), "beta": "3"}], D(-50))[0] == D(-100)  # never below nothing


def test_a_rate_rise_waits_for_the_end_of_the_promotion():
    promo = LOAN.model_copy(update={"promo_ends": date(2027, 4, 15), "after_rate": D(13)})
    open_, held = shocked_loans((LOAN, promo), D(2), TODAY)
    assert (open_.rate, held.rate, held.after_rate) == (D(14), D(12), D(15))
    assert shocked_loans((LOAN,), None, TODAY) == (LOAN,)


def test_coverage_counts_whole_months_and_a_good_month_adds_nothing_back():
    assert coverage(D(100), [D(-30)] * 120) == {"state": "runs_out", "months": 3}
    assert coverage(D(100), [D(-60), D(500), D(-60)] + [D(0)] * 117) == {"state": "runs_out", "months": 2}
    assert coverage(D(100), [D(5)] * 120) == {"state": "no_need", "months": None}
    assert coverage(D(1000), [D(-1)] * 120) == {"state": "lasts", "months": None}


def test_the_shock_reaches_net_worth_and_the_layers():
    out = run({"market": "-20", "gold": "-10", "property": "-5"})
    assert out["net_worth"] == {"before": "2000", "after": "1868", "change": "-132", "ratio": "-0.0660"}  # −70 stocks, −12 gold, −50 property
    after = {x["id"]: x for x in out["layers"]}
    assert after["stocks"]["before"] == "350" and after["stocks"]["after"] == "280" and after["stocks"]["status_before"] == "ok"
    assert out["untouched"] == ["deposit", "bond"]


def test_no_shock_changes_nothing():
    out = run({})
    assert out["net_worth"]["change"] == "0" and all(x["before"] == x["after"] and x["status_before"] == x["status_after"] for x in out["layers"])
    assert out["flow"]["before"] == out["flow"]["after"]


def test_lost_income_is_met_from_the_money_at_hand():
    out = run({"income": "-100"})["flow"]
    assert out["before"]["left"] == "10" and out["before"]["cover"]["state"] == "no_need"
    assert out["after"]["left"] == "-20" and out["after"]["cover"] == {"state": "runs_out", "months": 5}


def test_loan_payments_are_taken_out_once():
    money = dict(loans=(LOAN,), income=D(30_000_000), spending=D(20_000_000), quick=D(5_000_000))
    inside, apart = run({"rate_add": "2"}, **money)["flow"], run({"rate_add": "2", "loans_apart": True}, **money)["flow"]
    assert inside["before"]["payment"] == "11200000" and inside["after"]["payment"] == "11400000"
    assert inside["before"]["left"] == "10000000" and inside["after"]["left"] == "9800000"  # spending holds the payment: only the rise is new
    assert apart["before"]["left"] == "-1200000" and apart["after"]["left"] == "-1400000"
    assert inside["after"]["peak"] == "11400000"


def test_a_missing_part_leaves_only_that_part_out():
    out = run({"market": "-20"}, net_worth=None, income=None)
    assert out["net_worth"] is None and out["flow"] is None and out["layers"]
    assert run({}, amounts=None)["layers"] is None


@pytest.mark.parametrize("bad", [{"market": "-101"}, {"income": "-101"}, {"rate_add": "-1"}, {"rate_add": "31"}, {"gold": "NaN"}])
def test_a_shock_outside_its_range_is_refused(bad):
    with pytest.raises(ValidationError):
        Shock.model_validate(bad)
