"""Rà soát 6 tháng read from the stored books (spec 2026-12-26). Synthetic figures."""

from datetime import datetime

from investment_agent.market.series import SeriesStore
from investment_agent.services.plan_review import half_review_view

from test_plan_review import OWNER, TODAY, cash, repo


def index(tmp_path, last="900"):
    days = [(datetime(2026, m, 28), "1000" if m < 11 else last) for m in range(1, 13)]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", days)


def test_the_review_sets_the_account_against_the_plan(tmp_path):
    index(tmp_path)
    r = repo([("2026-01-10", "100000000"), ("2026-08-10", "6000000")], passive_income={"target": "1", "rate": "0.1", "inflation": "3"},
             contribution_plan={"amount": "2000000", "day": 5, "start": "2026-09"}, monthly_cashflow=cash(6, 10), year_goals_2026={"savings_rate": "0.5"})
    out = half_review_view(r, OWNER, data_dir=tmp_path, today=TODAY)
    assert out["status"] == "ok" and out["months"][0] == "2026-06" and out["months"][-1] == "2026-11"
    assert out["put_in"] == "6000000" and out["planned_put_in"] == "6000000"  # the plan began in September: three months of 2 tr
    assert out["parts"]["contribution"] == "0" and int(out["parts"]["market"]) < -10_000_000 and int(out["parts"]["own"]) == 10_600_000  # all cash: the fall missed
    assert out["rate"] == "0.1" and out["rate_from"] == "goal"
    assert out["savings"] == {"rate": "0.4000", "goal": "0.5", "months": 5, "missing": ["2026-11"]}
    assert out["inflation"] == {"assumed": "3", "latest": None, "date": None}


def test_what_is_missing_is_named(tmp_path):
    assert half_review_view(repo([]), OWNER, data_dir=tmp_path, today=TODAY) == {"status": "missing", "reason": "no_ledger"}
    r = repo([("2026-01-10", "100000000")])
    assert half_review_view(r, OWNER, data_dir=tmp_path, today=TODAY)["reason"] == "no_index"
    index(tmp_path)
    assert half_review_view(r, OWNER, data_dir=tmp_path, today=TODAY)["reason"] == "no_rate"
    young = repo([("2026-11-10", "100000000")], passive_income={"target": "1", "rate": "5"})
    assert half_review_view(young, OWNER, data_dir=tmp_path, today=TODAY)["reason"] == "too_short"
