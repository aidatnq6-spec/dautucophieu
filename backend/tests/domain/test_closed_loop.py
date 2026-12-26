"""Vòng lặp khép kín (spec 2026-12-26 WI buổi 3, mục 1). Made-up figures."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from investment_agent.domain.closed_loop import LoopTerms, closed_loop

D = Decimal
TODAY = date(2026, 12, 26)


def cash(first, last, income="20000000"):
    return {f"2026-{m:02d}": {"income": income} for m in range(first, last + 1)}


def out(id_, on, amount):
    return {"id": id_, "on": date.fromisoformat(on), "amount": D(amount)}


def run(share="40", tags=None, **k):
    base = {"cashflow": cash(9, 11), "deposits": [], "withdrawals": [], "bought": [], "first_month": "2026-09", "today": TODAY}
    return closed_loop(LoopTerms(share=share, reasons=tags or {}), **{**base, **k})


def test_each_closed_month_is_set_against_the_share_of_its_income():
    r = run(deposits=[(date(2026, 9, 5), D(8_000_000)), (date(2026, 10, 5), D(5_000_000))], bought=[(date(2026, 11, 5), D(9_000_000))])
    assert [(m["month"], m["due"], m["put_in"], m["gap"], m["status"]) for m in r["months"]] == [
        ("2026-11", "8000000", "9000000", "1000000", "met"), ("2026-10", "8000000", "5000000", "-3000000", "short"), ("2026-09", "8000000", "8000000", "0", "met")]


def test_what_a_withdrawal_was_for_decides_whether_it_left_the_loop():
    taken = [out("w1", "2026-09-10", 3_000_000), out("w2", "2026-09-11", 2_000_000), out("w3", "2026-09-12", 1_000_000), out("w4", "2026-09-13", 500_000)]
    tags = {"w1": "asset", "w2": "spend", "w3": "debt", "w4": "accumulation"}
    r = run(tags=tags, deposits=[(date(2026, 9, 5), D(10_000_000))], withdrawals=taken, bought=[(date(2026, 9, 14), D(500_000))])
    assert r["months"][-1]["put_in"] == "7000000"  # 10 + 0,5 bought − 2 − 1 − 0,5; the 3 moved to another asset stays invested
    y = r["years"][0]
    assert (y["year"], y["taken"], y["left"], y["untagged"], y["by"]) == (2026, "6500000", "3000000", "0", {"asset": "3000000", "accumulation": "500000", "spend": "2000000", "debt": "1000000"})


def test_a_month_that_hangs_on_an_untagged_withdrawal_is_not_concluded():
    r = run(deposits=[(date(2026, 9, 5), D(10_000_000)), (date(2026, 10, 5), D(5_000_000)), (date(2026, 11, 5), D(12_000_000))],
            withdrawals=[out("a", "2026-09-10", 3_000_000), out("b", "2026-10-10", 1_000_000), out("c", "2026-11-10", 1_000_000)])
    assert [m["status"] for m in r["months"]] == ["met", "short", "unknown"]  # November and October hold either way
    assert r["years"][0]["untagged"] == "5000000" and r["years"][0]["left"] == "0"


def test_the_running_month_and_a_month_without_income_are_not_judged():
    r = run(cashflow={"2026-09": {"income": "0"}, "2026-11": {"income": "1"}, "2026-12": {"income": "9"}})
    assert [m["month"] for m in r["months"]] == ["2026-11", "2026-09"] and r["missing"] == ["2026-10"]
    assert r["months"][1]["status"] == "no_income"


def test_without_a_share_the_months_show_but_nothing_is_due():
    m = run(share=None)["months"][0]
    assert m["due"] is None and m["gap"] is None and m["status"] is None


def test_what_is_lacking_is_named_and_withdrawals_still_show():
    r = run(cashflow={}, withdrawals=[out("a", "2026-09-10", 3_000_000)])
    assert r["reason"] == "no_cashflow" and r["withdrawals"] == [{"id": "a", "on": "2026-09-10", "amount": "3000000", "reason": None}]
    assert run(first_month=None)["reason"] == "no_ledger"
    assert run(first_month="2026-12")["reason"] == "no_months"


@pytest.mark.parametrize("bad", [{"share": "0"}, {"share": "101"}, {"share": "40", "reasons": {"a": "other"}}])
def test_a_share_outside_the_range_or_an_unknown_reason_is_refused(bad):
    with pytest.raises(ValidationError):
        LoopTerms(**bad)
