"""Trục thời gian các mục tiêu lớn on the server side (spec 2026-12-20-tra-no-hay-dau-tu, mục 4): the same sums as the page, over the same cases."""

import json
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from investment_agent.domain.goal_timeline import GoalPlan, timeline
from investment_agent.domain.property_book import Loan, loan_payment, payments_by_month

SHARED = json.loads((Path(__file__).resolve().parents[3] / "apps/web/src/components/goal-timeline-cases.json").read_text(encoding="utf-8"))
TODAY = date.fromisoformat(SHARED["today"])


def whole(v):
    return None if v is None else int(v.quantize(Decimal(1), ROUND_HALF_UP))


def run(case):
    plan = GoalPlan.model_validate({"goals": case["goals"], "available": case["start"]})
    loans = [Loan.model_validate(x) for x in case["loans"]]
    return timeline(TODAY, start=plan.available, monthly=Decimal(case["monthly"]), goals=plan.goals, loan_payments=payments_by_month(loans, TODAY))


@pytest.mark.parametrize("case", SHARED["cases"], ids=lambda c: c["name"])
def test_the_same_figures_as_the_page(case):
    out = run(case)
    assert [[r["id"], r["months"], whole(r["need"]), whole(r["have"]), whole(r["short"])] for r in out["rows"]] == case["rows"]
    assert whole(out["needed"]) == case["needed"]


def test_a_loan_without_a_figure_has_no_schedule_and_the_first_payment_is_the_books():
    loan = Loan.model_validate(SHARED["cases"][1]["loans"][0])
    assert payments_by_month([loan], TODAY)[0].quantize(Decimal(1), ROUND_HALF_UP) == loan_payment(loan)
    assert payments_by_month([loan.model_copy(update={"rate": None})], TODAY) == []
