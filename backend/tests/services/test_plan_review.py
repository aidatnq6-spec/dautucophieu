"""Gia tốc đầu tư read from the stored books (spec 2026-12-26). Synthetic figures."""

from datetime import date

from investment_agent.api.auth import OwnerContext
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository
from investment_agent.services.plan_review import invest_rate_view

OWNER = OwnerContext("owner-1", "owner", "test")
TODAY = date(2026, 12, 26)


def repo(deposits, **settings):
    r = PersonalRepository("owner-1", MemoryDocumentStore())
    events = [{"event_id": f"d{i}", "type": "deposit", "effective_at": d, "sequence": 0, "amount": a} for i, (d, a) in enumerate(deposits)]
    r.write(OWNER, "ledger_events", "main", {"events": events, "amendments": []}, expected_version=0, request_id="l1")
    for name, payload in settings.items():
        r.write(OWNER, "settings", name, payload, expected_version=0, request_id=name)
    return r


def cash(first, last, income="20000000", spending="12000000"):
    return {"months": {f"2026-{m:02d}": {"income": income, "spending": spending, "sources": {}} for m in range(first, last + 1)}, "sources": []}


def test_the_rate_counts_the_ledgers_deposits_and_the_accumulation_purchases():
    plan = {"id": "g", "name": "Vàng", "asset": "gold", "day": 5, "start": "2026-01", "chi": "1"}
    buy = {"id": "b", "plan": "g", "on": "2026-03-05", "amount": "8000000", "quantity": "1"}
    r = repo([("2026-01-10", "12000000")], monthly_cashflow=cash(1, 10), accumulation={"plans": [plan], "buys": [buy]})
    out = invest_rate_view(r, OWNER, today=TODAY)
    assert out["years"][0]["put_in"] == "20000000" and out["years"][0]["rate"] == "0.1000" and out["years"][0]["missing"] == ["2026-11"]
    assert out["years"][0]["accumulation"] == "8000000"
    assert invest_rate_view(repo([]), OWNER, today=TODAY)["reason"] == "no_cashflow"
