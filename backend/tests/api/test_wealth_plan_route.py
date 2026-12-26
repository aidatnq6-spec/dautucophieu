"""Kế hoạch và thực tế from Tháp tài sản and its monthly snapshots; the clock reads 15/01/2027. Synthetic figures."""

from datetime import date

from investment_agent.api.auth import OwnerContext
from investment_agent.services.year_end import snapshot_run

from signed_client import call
from test_deposit_book_route import client, save_layers

OWNER = OwnerContext("owner-1", "owner", "test")
PATH = "/internal/wealth-plan"
TERMS = {"monthly": "10000000", "raise_yearly": "5", "rate": "8"}


def fix(c, clock, version=0, rid="wp1", **more):
    return call(c, clock, "PUT", PATH, {**TERMS, "expected_version": version, "request_id": rid, **more})


def test_a_plan_needs_the_tower(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", PATH).json() == {"version": 0, "plan": None, "earlier": [], "capital": None, "rows": [], "ahead": []}
    assert fix(c, clock).status_code == 422


def test_the_capital_is_the_towers_at_the_time_and_earlier_plans_are_kept(tmp_path):
    c, clock = client(tmp_path)
    save_layers(c, clock)
    body = fix(c, clock).json()
    base = call(c, clock, "GET", "/internal/equity-budget").json()["budget"]["base"]
    assert body["version"] == 1 and body["plan"] == {**TERMS, "capital": base, "saved_on": "2027-01-15"} and body["capital"] == base
    assert len(body["ahead"]) == 12 and body["ahead"][0]["month"] == "2027-02"
    again = fix(c, clock, version=1, rid="wp2", rate="6").json()
    assert again["plan"]["rate"] == "6" and [p["rate"] for p in again["earlier"]] == ["8"]
    assert fix(c, clock, version=0, rid="wp3").status_code == 409


def test_the_months_kept_of_the_tower_are_the_actual_line(tmp_path):
    c, clock = client(tmp_path)
    save_layers(c, clock)
    pyramid = {"total": "700000000", "layers": [{"id": "reserve", "amount": "120000000"}, {"id": "cash", "amount": "580000000"}]}
    snapshot_run(c.app.state.personal_repository, OWNER, pyramid=pyramid, today=date(2026, 12, 31), request_id="s1")
    row = call(c, clock, "GET", PATH).json()["rows"][0]
    assert row["month"] == "2026-12" and row["actual"] == "580000000" and row["state"] == "before"
