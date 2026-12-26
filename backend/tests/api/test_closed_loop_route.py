"""Vòng lặp khép kín over HTTP; the clock reads 15/01/2027. Synthetic figures."""

from investment_agent.api.auth import OwnerContext

from signed_client import call
from test_deposit_book_route import client

OWNER = OwnerContext("owner-1", "owner", "test")
PATH = "/internal/closed-loop"


def take_out(c, clock):
    r = call(c, clock, "POST", "/internal/ledger/events", {"event": {"event_id": "w1", "type": "withdrawal", "effective_at": "2027-01-06", "sequence": 0, "amount": "3000000"},
                                                          "expected_version": 2, "request_id": "l3"})
    assert r.status_code in (200, 201)


def save(c, clock, version=0, rid="cl1", share="40", reasons=None):
    return call(c, clock, "PUT", PATH, {"share": share, "reasons": reasons or {}, "expected_version": version, "request_id": rid})


def test_the_share_and_each_withdrawals_reason_are_kept(tmp_path):
    c, clock = client(tmp_path)
    take_out(c, clock)
    body = call(c, clock, "GET", PATH).json()
    assert body["version"] == 0 and body["share"] is None and body["reason"] == "no_cashflow" and body["withdrawals"][0]["reason"] is None
    body = save(c, clock, reasons={"w1": "spend", "gone": "debt"}).json()
    assert body["version"] == 1 and body["share"] == "40" and body["withdrawals"][0]["reason"] == "spend" and body["years"][0]["left"] == "3000000"
    assert c.app.state.personal_repository.read(OWNER, "settings", "closed_loop").payload["reasons"] == {"w1": "spend"}  # the unknown one is dropped
    assert save(c, clock, version=0, rid="cl2").status_code == 409 and save(c, clock, version=1, rid="cl3", share="0").status_code == 422
    assert call(c, clock, "GET", PATH).json()["share"] == "40"
