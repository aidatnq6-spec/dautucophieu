"""Gia tốc đầu tư (spec 2026-12-26, mục 3): the share of income put into investing each year. Made-up figures."""

from datetime import date
from decimal import Decimal

from investment_agent.domain.invest_rate import invest_rate


def months(year, first, last, income="10000000"):
    return {f"{year}-{m:02d}": {"income": income, "spending": "1"} for m in range(first, last + 1)}


D = Decimal


def test_each_year_is_money_put_in_over_income_and_set_against_the_year_before():
    flows = [(date(2025, 3, 1), D(24_000_000)), (date(2026, 2, 1), D(30_000_000)), (date(2026, 5, 1), D(-3_000_000))]
    out = invest_rate({**months(2025, 1, 12), **months(2026, 1, 11)}, flows, first_month="2025-01", today=date(2026, 12, 26))
    a, b = out["years"]
    assert (a["year"], a["months"], a["put_in"], a["income"], a["rate"], a["change"], a["met"]) == (2025, 12, "24000000", "120000000", "0.2000", None, None)
    assert b["rate"] == "0.2455" and b["change"] == "0.0455" and b["met"] is True and b["running"] is True and b["months"] == 11


def test_under_one_point_more_is_not_the_lessons_target():
    flows = [(date(2025, 3, 1), D(24_000_000)), (date(2026, 2, 1), D(25_000_000))]
    b = invest_rate({**months(2025, 1, 12), **months(2026, 1, 12)}, flows, first_month="2025-01", today=date(2027, 1, 5))["years"][1]
    assert b["change"] == "0.0083" and b["met"] is False and b["running"] is False


def test_only_months_with_income_since_the_ledger_began_count_on_both_sides():
    cash = {**months(2026, 1, 8), **months(2026, 10, 12)}  # September not entered; December not over
    flows = [(date(2026, 6, 3), D(5_000_000)), (date(2026, 9, 3), D(9_000_000)), (date(2026, 12, 3), D(9_000_000))]
    year = invest_rate(cash, flows, first_month="2026-05", today=date(2026, 12, 26))["years"][0]
    assert year["months"] == 6 and year["put_in"] == "5000000" and year["income"] == "60000000" and year["missing"] == ["2026-09"]


def test_no_income_or_no_ledger_gives_no_figure():
    assert invest_rate({}, [], first_month="2026-01", today=date(2026, 12, 26)) == {"years": [], "reason": "no_cashflow"}
    assert invest_rate(months(2026, 1, 3), [], first_month=None, today=date(2026, 12, 26)) == {"years": [], "reason": "no_ledger"}
    zero = invest_rate(months(2026, 1, 3, "0"), [], first_month="2026-01", today=date(2026, 12, 26))["years"][0]
    assert zero["rate"] is None
    skipped = invest_rate({**months(2024, 1, 12), **months(2026, 1, 11)}, [], first_month="2024-01", today=date(2026, 12, 26))["years"]
    assert [y["year"] for y in skipped] == [2024, 2026] and skipped[1]["change"] is None  # 2025 was never entered: not compared with 2024
