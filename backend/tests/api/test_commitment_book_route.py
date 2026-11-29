"""Sổ cam kết và nợ tiềm tàng on the ticker profile (owner, 29/11/2026)."""

import json

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("VIC" + chr(10), encoding="utf-8")
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock


def test_the_owner_keeps_a_year_and_related_sales_go_over_the_stored_revenue(tmp_path):
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "VIC.json").write_text(json.dumps({"symbol": "VIC", "years": {"2021": {"revenue": "125306000000000"}}}), encoding="utf-8")
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/commitment-book/VIC").json() == {"symbol": "VIC", "version": 0, "years": []}
    body = {"source": "BCTC hợp nhất 2021, thuyết minh 39", "fields": {"capital": "28396", "capital_prior": "24773", "related_sales": "1500"},
            "contingent": [{"text": "Bồi thường nhà cung cấp", "amount": None}], "expected_version": 0, "request_id": "cb1"}
    one = call(c, clock, "PUT", "/internal/commitment-book/VIC/2021", body).json()
    assert one["version"] == 1 and one["years"][0]["capital_change"]["pct"] == "0.1462"
    assert one["years"][0]["related_sales_share"] == {"pct": "0.0120", "revenue": "125306"}
    gone = call(c, clock, "POST", "/internal/commitment-book/VIC/2021/delete", {"expected_version": 1, "request_id": "cb2"}).json()
    assert gone["years"] == [] and gone["version"] == 2


def test_a_bad_year_a_sum_that_does_not_add_up_and_an_unwatched_ticker_are_refused(tmp_path):
    c, clock = client(tmp_path)
    base = {"source": "BCTC 2021", "contingent": [], "expected_version": 0, "request_id": "cb3"}
    bad = call(c, clock, "PUT", "/internal/commitment-book/VIC/2021", {**base, "fields": {"lease_pay_lt1": "1", "lease_pay_1to5": "1",
                                                                                         "lease_pay_gt5": "1", "lease_pay_total": "30"}})
    assert bad.status_code == 422 and bad.json()["code"] == "lease_not_total"
    assert call(c, clock, "PUT", "/internal/commitment-book/VIC/21", {**base, "fields": {"capital": "1"}}).json()["code"] == "invalid_year"
    assert call(c, clock, "GET", "/internal/commitment-book/HPG").json()["code"] == "symbol_not_watched"
