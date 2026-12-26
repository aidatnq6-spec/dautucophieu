from datetime import date

import pytest
from pydantic import ValidationError

from investment_agent.domain.process_steps import StepTerms, process_steps

TODAY = date(2026, 12, 26)


def rows(done, **terms):
    return {r["id"]: r for r in process_steps(StepTerms.model_validate(terms), done, today=TODAY)}


def test_eight_steps_in_order_with_the_latest_thing_done():
    r = rows({"goal": [("Hồ sơ tài chính", date(2026, 1, 5)), ("Chiến lược", date(2026, 11, 1))]})
    assert list(r) == ["goal", "macro", "assets", "structure", "orders", "execute", "evaluate", "rebalance"]
    assert (r["goal"]["last"], r["goal"]["what"], r["goal"]["due"], r["goal"]["status"]) == ("2026-11-01", "Chiến lược", "2027-05-01", "ok")
    assert r["macro"]["status"] == "never" and r["macro"]["last"] is None


def test_overdue_after_the_steps_own_months():
    done = {"macro": [("Sổ dự báo", date(2026, 9, 20))]}
    assert rows(done)["macro"]["status"] == "ok"
    assert rows(done, months={"macro": 3})["macro"] ["status"] == "overdue"


def test_a_mark_counts_and_executing_is_never_overdue():
    assert rows({}, marks={"evaluate": "2026-12-26"})["evaluate"]["what"] == "bạn đánh dấu"
    r = rows({"execute": [("Lệnh gần nhất", date(2020, 1, 1))]})["execute"]
    assert r["status"] == "ok" and r["due"] is None and r["months"] is None


def test_unknown_steps_and_months_out_of_range_are_refused():
    for bad in ({"months": {"nope": 3}}, {"months": {"goal": 0}}, {"months": {"execute": 6}}, {"marks": {"nope": "2026-01-01"}}):
        with pytest.raises(ValidationError):
            StepTerms.model_validate(bad)
