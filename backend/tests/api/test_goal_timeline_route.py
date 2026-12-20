"""Trục thời gian các mục tiêu lớn (docs/superpowers/specs/2026-12-20-tra-no-hay-dau-tu-design.md)."""

from signed_client import call
from test_deposit_book_route import client

GOAL = {"id": "g1", "name": "Sinh con", "due": "2028-06-01", "amount": "200000000", "funded": "50000000"}


def save(c, clock, version=0, rid="gt1", **more):
    return call(c, clock, "PUT", "/internal/goal-timeline", {"goals": [GOAL], "available": "0", "monthly": None, "loans_apart": False, "expected_version": version,
                                                             "request_id": rid, **more})


def test_an_empty_plan_gives_the_profiles_goals_to_start_from_and_no_invented_savings(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/goal-timeline").json()
    assert body["version"] == 0 and body["plan"] == {"goals": [], "available": "0", "monthly": None, "loans_apart": False}
    assert body["average"] is None and body["loans"] == [] and isinstance(body["profile_goals"], list)
    assert body["today"] == "2027-01-15"


def test_the_plan_is_saved_and_leaves_the_profile_alone(tmp_path):
    c, clock = client(tmp_path)
    before = call(c, clock, "GET", "/internal/profile").json()
    r = save(c, clock, monthly="95000000", loans_apart=True)
    assert r.status_code == 200 and r.json()["version"] == 1 and r.json()["plan"]["goals"] == [GOAL] and r.json()["plan"]["monthly"] == "95000000"
    assert call(c, clock, "GET", "/internal/profile").json() == before
    assert save(c, clock, rid="gt2").status_code == 409


def test_a_plan_that_cannot_be_read_is_refused(tmp_path):
    c, clock = client(tmp_path)
    for bad in ({"goals": [GOAL, GOAL]}, {"goals": [{**GOAL, "name": " "}]}, {"goals": [{**GOAL, "amount": "0"}]}, {"available": "-1"}):
        assert save(c, clock, **bad).status_code == 422


def test_the_savings_are_the_average_of_the_closed_months_and_loans_come_from_the_book(tmp_path):
    from investment_agent.api.routes.goal_timeline import average_savings
    from datetime import date
    months = {f"2026-{m:02d}": {"income": "100", "spending": s, "sources": {}} for m, s in ((10, "40"), (11, "50"), (12, "60"))}
    assert average_savings({"months": {**months, "2027-01": {"income": "999", "spending": "0", "sources": {}}}}, date(2027, 1, 15)) == {
        "amount": "50", "months": ["2026-10", "2026-11", "2026-12"]}
    assert average_savings(None, date(2027, 1, 15)) is None
    c, clock = client(tmp_path)
    loan = {"id": "l", "name": "Vay nhà", "balance": "120000000", "rate": "12", "months_left": 12, "method": "declining"}
    call(c, clock, "PUT", "/internal/property-book", {"properties": [], "loans": [loan], "expected_version": 0, "request_id": "pb1"})
    assert [(x["name"], x["balance"]) for x in call(c, clock, "GET", "/internal/goal-timeline").json()["loans"]] == [("Vay nhà", "120000000")]
