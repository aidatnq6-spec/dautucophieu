"""Cấp độ tài chính (spec 2026-12-26, mục 2) from the books; the clock reads 15/01/2027. Synthetic figures."""

from datetime import datetime, timezone

from investment_agent.api.auth import OwnerContext
from investment_agent.services.financial_level import level_snapshot_run

from signed_client import call
from test_deposit_book_route import client, save_book
from test_property_book_route import save as save_property

OWNER = OwnerContext("owner-1", "owner", "test")


def spend(c, clock, income="30000000", expenses="10000000"):
    return call(c, clock, "PUT", "/internal/wealth-check", {"income": income, "expenses": expenses, "birth_year": 1985, "expected_version": 0, "request_id": "wc1"})


def state(body, level):
    return next(x for x in body["conditions"] if x["level"] == level)


def test_nothing_entered_names_what_is_missing(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/financial-level").json()
    assert body["level"] is None and body["status"] == "unknown" and body["version"] == 0 and body["history"] == [] and body["change"] is None
    assert {x["level"]: x["reason"] for x in body["conditions"]} == {2: "no_cashflow", 3: "no_deposit_book", 4: "no_property_book", 5: "no_property_book",
                                                                    6: "no_tower", 7: "no_tower", 8: "not_ticked"}


def test_the_books_give_the_level_and_the_debt_is_said_beside_it(tmp_path):
    c, clock = client(tmp_path)
    assert spend(c, clock).status_code == 200 and save_book(c, clock).status_code == 200
    body = call(c, clock, "GET", "/internal/financial-level").json()
    # at hand: 95 tr in the ledger + 10 tr account + 200 tr maturing on 05/02 = 305 tr against 60 tr
    assert body["level"] == 3 and state(body, 3)["value"] == "305000000" and body["spending_from"] == {"source": "wealth_check", "months": []}
    assert body["next"] == 4 and state(body, 4)["reason"] == "no_property_book"  # never entered: not taken as no debt
    assert save_property(c, clock).status_code == 200  # a home of 1 tỷ, 120 tr owed, 5 tr rent a month
    body = call(c, clock, "GET", "/internal/financial-level").json()
    assert body["level"] == 5 and body["in_debt"] is True and state(body, 4)["gap"] == "120000000" and body["rent"] == "5000000"
    assert body["next"] == 6 and int(state(body, 6)["value"]) > 5_000_000  # the rent and the deposits' interest


def test_the_tick_is_the_owners_and_a_stale_page_is_refused(tmp_path):
    c, clock = client(tmp_path)
    out = call(c, clock, "PUT", "/internal/financial-level", {"gives": True, "expected_version": 0, "request_id": "fl1"})
    assert out.status_code == 200 and state(out.json(), 8)["state"] == "met" and out.json()["version"] == 1
    assert call(c, clock, "PUT", "/internal/financial-level", {"gives": False, "expected_version": 0, "request_id": "fl2"}).status_code == 409


def test_one_level_a_month_is_kept_and_the_change_is_shown(tmp_path):
    c, clock = client(tmp_path)
    spend(c, clock)
    repo = c.app.state.personal_repository
    def run(rid):
        return level_snapshot_run(repo, OWNER, data_dir=tmp_path, market=c.app.state.market, now=datetime(2026, 12, 30, 9, tzinfo=timezone.utc), request_id=rid)
    assert run("s1") == {"month": "2026-12", "written": True, "told": False} and run("s2") == {"month": "2026-12", "written": False}  # once a day
    save_book(c, clock)
    body = call(c, clock, "GET", "/internal/financial-level").json()
    assert body["history"] == [{"month": "2026-12", "level": 2, "in_debt": None}] and body["change"] == {"month": "2026-12", "level": 2, "change": "up"}


def test_a_month_without_a_level_is_not_stored(tmp_path):
    c, clock = client(tmp_path)
    out = level_snapshot_run(c.app.state.personal_repository, OWNER, data_dir=tmp_path, market=c.app.state.market, now=datetime(2027, 1, 15, 8, tzinfo=timezone.utc), request_id="s1")
    assert out["written"] is False and out["reason"] == "unknown"
