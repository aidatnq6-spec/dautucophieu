"""Kế hoạch và thực tế (spec 2026-12-26 WI buổi 2, mục 2). Synthetic figures."""

from datetime import date
from decimal import Decimal as D

import pytest
from pydantic import ValidationError

from investment_agent.domain.wealth_plan import PlanTerms, plan_against_actual, planned_value

PLAN = {"saved_on": "2026-12-26", "capital": "1000000", "monthly": "10000", "raise_yearly": "10", "rate": "12"}


def snap(total, reserve, day):
    return {"taken_on": day, "total": str(total), "layers": {"reserve": str(reserve), "cash": str(total - reserve)}}


def test_the_plan_grows_monthly_with_the_contribution_at_each_month_end():
    assert planned_value(PLAN, 0) == D(1000000)
    assert planned_value(PLAN, 1) == D(1020000)  # 1% on 1.000.000, then 10.000 put in
    assert planned_value(PLAN, 2) == D(1040200)
    flat = {**PLAN, "rate": "0"}
    assert planned_value(flat, 12) == D(1120000) and planned_value(flat, 13) == D(1131000)  # the contribution steps up in the second year


def test_months_are_set_against_the_plan_only_after_it_was_fixed():
    months = {"2026-11": snap(900000, 100000, "2026-11-30"), "2026-12": snap(1100000, 100000, "2026-12-31"),
              "2027-01": snap(1130000, 100000, "2027-01-31"), "2027-03": snap(1100000, 100000, "2027-03-10")}
    rows = {r["month"]: r for r in plan_against_actual(PLAN, months, today=date(2027, 3, 10))}
    assert list(rows) == ["2026-11", "2026-12", "2027-01", "2027-02", "2027-03"]
    assert rows["2026-11"] == {"month": "2026-11", "plan": None, "actual": "800000", "taken_on": "2026-11-30", "gap": None, "ratio": None, "state": "before"}
    assert rows["2026-12"]["state"] == "start" and rows["2026-12"]["plan"] == "1000000" and rows["2026-12"]["gap"] is None
    assert rows["2027-01"] == {"month": "2027-01", "plan": "1020000", "actual": "1030000", "taken_on": "2027-01-31", "gap": "10000", "ratio": "0.0098", "state": "closed"}
    assert rows["2027-02"]["actual"] is None and rows["2027-02"]["gap"] is None and rows["2027-02"]["state"] == "missing"
    assert rows["2027-03"]["state"] == "running" and rows["2027-03"]["gap"] is None  # the plan's figure is for the month's end


def test_without_a_plan_the_actual_line_still_shows():
    rows = plan_against_actual(None, {"2026-11": snap(900000, 0, "2026-11-30")}, today=date(2026, 12, 26))
    assert [r["state"] for r in rows] == ["before"] and rows[0]["actual"] == "900000"


@pytest.mark.parametrize("bad", [{"monthly": "-1"}, {"monthly": "1.5"}, {"rate": "101"}, {"raise_yearly": "-1"}])
def test_terms_out_of_range_are_refused(bad):
    with pytest.raises(ValidationError):
        PlanTerms.model_validate({"monthly": "10000", "raise_yearly": "0", "rate": "8", **bad})
