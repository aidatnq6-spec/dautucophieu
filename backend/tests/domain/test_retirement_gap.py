from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from investment_agent.domain.retirement_gap import RetirementPlan, retirement_gap

D = Decimal
TODAY = date(2027, 1, 15)


def gap(plan=None, **over):
    base = dict(spending=D(20_000_000), rate=D(6), inflation=D(3), capital=D(1_000_000_000), contribution=D(0), today=TODAY)
    return retirement_gap(RetirementPlan(**{"year": 2037, "pension": "8000000", **(plan or {})}), **{**base, **over})


def test_the_gap_and_the_capital_kept_whole():
    out = gap()
    assert out["months"] == 120 and out["gap"] == "12000000" and out["real_rate"] == "3.00"
    assert out["forever"] == out["need"] == "4800000000" and out["for_years"] is None  # 144 tr a year at 3%
    assert out["gap_then"] == str(round(12_000_000 * 1.03 ** 10))


def test_money_for_a_number_of_years_is_an_annuity_paid_out_to_zero():
    out = gap({"lasts": 20})
    left = float(out["for_years"])
    for _ in range(240):
        left = left * (1 + 0.03 / 12) - 12_000_000
    assert abs(left) < 1000 and out["need"] == out["for_years"] and int(out["for_years"]) < int(out["forever"])


def test_a_pension_in_the_money_of_that_year_buys_less():
    out = gap({"pension_in": "then"})
    assert out["pension"] == str(round(8_000_000 / 1.03 ** 10)) and int(out["gap"]) > 12_000_000


def test_what_the_owner_is_heading_for_and_the_extra_a_month():
    out = gap({"lasts": 20}, contribution=D(5_000_000))
    grown = 1.0025 ** 120
    assert abs(int(out["have"]) - (1e9 * grown + 5e6 * (grown - 1) / 0.0025)) < 2 and out["status"] == "short"
    again = gap({"lasts": 20}, contribution=D(5_000_000) + D(out["extra"]))
    assert int(again["short"]) < 1000
    assert gap({"lasts": 20}, capital=D(9_000_000_000))["status"] == "enough"


def test_a_pension_that_covers_the_spending_leaves_no_gap():
    out = gap({"pension": "25000000"})
    assert out["status"] == "covered" and out["spare"] == "5000000" and out["gap"] == "0" and out["need"] is None


def test_a_rate_not_above_inflation_has_no_capital_kept_whole_but_can_still_last_years():
    assert gap(inflation=D(6))["status"] == "not_above_inflation"
    level = gap({"lasts": 10}, inflation=D(6))
    assert level["forever"] is None and level["for_years"] == str(12_000_000 * 120) and level["have"] == "1000000000"
    assert int(gap({"lasts": 10}, inflation=D(8))["for_years"]) > 12_000_000 * 120


def test_already_retired_and_unknown_capital():
    now = gap({"year": 2025})
    assert now["months"] == 0 and now["have"] == "1000000000" and now["extra"] is None
    assert gap(capital=None)["status"] == "no_capital" and gap(capital=None)["have"] is None


@pytest.mark.parametrize("bad", [{"pension": "1.5"}, {"spending": "0"}, {"lasts": 0}, {"pension_in": "x"}, {"year": 1990}])
def test_bad_entries_are_refused(bad):
    with pytest.raises(ValidationError):
        RetirementPlan(**{"year": 2037, "pension": "8000000", **bad})
