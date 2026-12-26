from datetime import date, timedelta
from decimal import Decimal

import pytest

from investment_agent.domain.deploy_scenario import AFTER, SLOW, WINDOW, DeployPlan, cell_now, cell_record, deploy_position, readings

START = date(2015, 1, 1)
DAYS = [START + timedelta(days=i) for i in range(WINDOW + 700)]


def test_cheap_is_at_or_under_the_middle_of_five_years_and_strong_is_the_month_against_the_half_year():
    pe = {d: 10.0 if i < WINDOW else 15.0 if i < WINDOW + 100 else 9.0 for i, d in enumerate(DAYS)}
    value = {d: 100.0 if i < WINDOW + 50 else 200.0 for i, d in enumerate(DAYS)}
    rows = readings(pe, value)
    assert rows[0]["date"] == DAYS[WINDOW - 1]  # nothing before five years of P/E are in
    at = {r["date"]: r for r in rows}
    assert at[DAYS[WINDOW + 10]]["cell"] == "dear_strong"  # turnover level with itself counts as holding up
    assert at[DAYS[WINDOW + 120]]["cell"] == "cheap_strong" and at[DAYS[WINDOW + 120]]["median"] == 10.0
    now = cell_now(rows)
    assert now["cell"] == "cheap_strong" and now["since"] == DAYS[WINDOW + 100].isoformat() and now["pe"] == "9.00"
    assert readings(pe, {}) == [] and cell_now([]) is None


def test_what_followed_counts_sessions_and_the_separate_spells():
    closes = {d: 100.0 + i for i, d in enumerate(DAYS)}
    row = lambda i, cell: {"date": DAYS[i], "cell": cell}  # noqa: E731
    rows = [row(i, "cheap_weak") for i in (0, 1, 2, 200, 201)] + [row(len(DAYS) - 1, "cheap_weak"), row(5, "dear_weak")]
    out = {r["cell"]: r for r in cell_record(rows, closes)}
    assert out["cheap_weak"]["sessions"] == 5 and out["cheap_weak"]["spells"] == 2  # the last day has no year after it yet
    assert out["cheap_weak"]["up"] == "1.0000" and Decimal(out["cheap_weak"]["median"]) == Decimal(str(round(AFTER / 102, 4)))
    assert out["cheap_strong"] == {"cell": "cheap_strong", "sessions": 0, "spells": 0, "median": None, "up": None}


def test_the_owners_share_of_the_cap():
    plan = DeployPlan(cheap_strong=100, cheap_weak=70, dear_strong=50, dear_weak=30)
    assert deploy_position(plan, "cheap_weak", cap=Decimal(100_000_000), held=Decimal(40_000_000)) == {"percent": 70, "allowed": "70000000", "room": "30000000", "over": None}
    assert deploy_position(plan, "dear_weak", cap=Decimal(100_000_000), held=Decimal(40_000_000)) == {"percent": 30, "allowed": "30000000", "room": None, "over": "10000000"}
    assert deploy_position(None, "dear_weak", cap=Decimal(1), held=Decimal(0)) is None and deploy_position(plan, "dear_weak", cap=None, held=Decimal(0)) is None
    with pytest.raises(ValueError):
        DeployPlan(cheap_strong=101, cheap_weak=0, dear_strong=0, dear_weak=0)


def test_slow_is_longer_than_a_month():
    assert SLOW == 120
