"""Nợ tiêu dùng và nợ đầu tư (spec 2026-12-26 WI buổi 2, mục 4). Synthetic figures."""

from datetime import date
from decimal import Decimal as D

import pytest
from pydantic import ValidationError

from investment_agent.domain.debt_use import debt_use
from investment_agent.domain.property_book import PropertyBook, picture

TODAY = date(2027, 1, 15)
HOME = {"id": "h", "name": "Nhà ở", "kind": "home", "purpose": "live", "value": "2000000000", "legal": "certificate"}
FLAT = {"id": "f", "name": "Căn thuê", "kind": "apartment", "purpose": "rent", "value": "1000000000", "legal": "certificate"}
CAR = {"id": "c", "name": "Ô tô", "kind": "car", "value": "500000000"}


def loan(id_, purpose, balance="120000000", **more):
    return {"id": id_, "name": f"Vay {id_}", "balance": balance, "rate": "12", "months_left": 12, "method": "declining", "purpose": purpose, **more}


def run(loans, income=D(50_000_000), consumables=(CAR,), financial=D(1_000_000_000), **more):
    book = PropertyBook.model_validate({"properties": [HOME, FLAT], "loans": loans, "consumables": list(consumables), **more})
    return debt_use(book, picture(book, financial=financial, today=TODAY), income=income)


def test_each_debt_is_set_against_what_it_paid_for():
    out = run([loan("a", "live", "500000000"), loan("b", "consume", "250000000"), loan("d", "invest", "400000000")])
    assert out["debt"] == {"live": "500000000", "consume": "250000000", "invest": "400000000", "unset": "0"}
    assert out["consumer_assets"] == "2500000000" and out["consumer_ratio"] == "0.3000"  # 750 tr on the home and the car
    assert out["invest_assets"] == "2000000000" and out["invest_ratio"] == "0.2000"
    assert out["consumables"] == "500000000" and out["net_worth_with"] == "3350000000"  # net worth itself does not hold the car


def test_net_worth_is_left_as_it_was_by_consumer_goods():
    book = PropertyBook.model_validate({"properties": [HOME], "consumables": [CAR]})
    assert picture(book, financial=D(0), today=TODAY)["net_worth"] == "2000000000"


def test_a_loan_without_a_purpose_or_balance_is_named_and_no_ratio_is_given():
    out = run([loan("a", None), loan("b", "live", None)])
    assert out["unset"] == ["Vay a"] and out["no_balance"] == ["Vay b"] and out["consumer_ratio"] is None and out["invest_ratio"] is None
    assert run([loan("a", None, "0")])["unset"] == []  # paid off: nothing left to place


def test_payments_against_income_and_the_owners_line():
    one = run([loan("a", "live")])  # 11,2 tr of 50 tr
    assert (one["payment"], one["payment_ratio"], one["over"], one["debt_ceiling"]) == ("11200000", "0.2240", False, "40")
    assert run([loan("a", "live")], income=D(20_000_000))["over"] is True and run([loan("a", "live")], debt_ceiling="20")["over"] is True
    assert run([loan("a", "live")], income=None)["payment_ratio"] is None
    assert run([loan("a", "live", rate=None)])["payment_ratio"] is None


def test_goods_without_a_value_withhold_the_ratio():
    out = run([loan("a", "consume")], consumables=[{**CAR, "value": None}])
    assert out["consumables_missing"] == ["Ô tô"] and out["consumer_ratio"] is None and out["net_worth_with"] is None


def test_an_old_book_still_opens_and_a_shared_id_is_refused():
    old = PropertyBook.model_validate({"properties": [HOME], "loans": [{k: v for k, v in loan("a", None).items() if k != "purpose"}]})
    assert old.consumables == () and old.loans[0].purpose is None
    with pytest.raises(ValidationError):
        PropertyBook.model_validate({"properties": [HOME], "consumables": [{**CAR, "id": "h"}]})
