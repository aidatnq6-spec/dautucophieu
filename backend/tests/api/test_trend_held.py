"""Lọc theo mã đang nắm on Xu hướng (owner, 12/12/2026): the price board, the snapshot and the channel rows carry the tickers held
in the ledger, null when the ledger cannot be read (nothing is guessed)."""

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings, OwnerContext
from investment_agent.market.trend import SnapshotStore
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call

EVENTS = [{"event_id": "d1", "type": "deposit", "effective_at": "2026-10-01", "sequence": 0, "amount": "100000000"},
          {"event_id": "b1", "type": "buy", "effective_at": "2026-10-02", "sequence": 0, "security_id": "MBB", "quantity": 100,
           "price": "20000", "fee": "0", "tax": "0"}]


class Offline:
    def board(self, symbols):
        return []

    def index_minutes(self, index):
        return []

    def get(self, url):
        raise RuntimeError("offline")


def client(tmp_path, monkeypatch, repo):
    from investment_agent.api.routes import trend
    monkeypatch.setattr(trend, "_source", lambda: Offline())
    trend._board_cache.clear()
    (tmp_path / "market-symbols.txt").write_text("MBB\nFPT\n", encoding="utf-8")
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=Clock(), personal_repository=repo, data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))


def holding_repo():
    repo = PersonalRepository("owner-1", MemoryDocumentStore())
    repo.write(OwnerContext("owner-1", "owner", "t"), "ledger_events", "main",
               {"schema_version": "2", "events": EVENTS, "amendments": [], "changes": []}, expected_version=0, request_id="l1")
    return repo


def test_the_board_the_snapshot_and_the_channel_rows_name_the_held_tickers(tmp_path, monkeypatch):
    clock = Clock()
    c = client(tmp_path, monkeypatch, holding_repo())
    SnapshotStore(tmp_path / "trend").save({"session_date": "2026-12-11", "groups": []})
    assert call(c, clock, "GET", "/internal/trend/board").json()["held"] == ["MBB"]
    assert call(c, clock, "GET", "/internal/trend").json()["held"] == ["MBB"]
    rows = call(c, clock, "GET", "/internal/trend/channels").json()
    assert rows["held"] == ["MBB"] and {r["group"] for r in rows["rows"]} == {"macro", "index", "stocks"}  # only the stocks are filtered


def test_without_the_ledger_held_is_null_not_empty(tmp_path, monkeypatch):
    clock = Clock()
    c = client(tmp_path, monkeypatch, None)
    assert call(c, clock, "GET", "/internal/trend/board").json()["held"] is None
    assert call(c, clock, "GET", "/internal/trend/channels").json()["held"] is None
