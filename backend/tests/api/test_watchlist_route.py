import json
from datetime import date
from decimal import Decimal

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.view import PricePoint, SyntheticMarket
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call
from fastapi.testclient import TestClient

OWNER_EVENTS = [{"event_id": "d1", "type": "deposit", "effective_at": "2026-10-01", "sequence": 0, "amount": "100000000"},
                {"event_id": "b1", "type": "buy", "effective_at": "2026-10-02", "sequence": 0, "security_id": "MBB", "quantity": 100,
                 "price": "20000", "fee": "0", "tax": "0"}]


def client(tmp_path, repo, clock):
    (tmp_path / "market-symbols.txt").write_text("MBB\nFPT\n", encoding="utf-8")
    (tmp_path / "index-groups.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "groups": {"VN30": ["FPT", "MBB"]}}),
                                                encoding="utf-8")
    market = SyntheticMarket(prices={"FPT": PricePoint(Decimal(57_000), date(2026, 10, 23))})
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=repo, market=market, data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))


def test_watchlist_lists_prices_groups_and_held_flags(tmp_path):
    clock, repo = Clock(), PersonalRepository("owner-1", MemoryDocumentStore())
    from investment_agent.api.auth import OwnerContext
    repo.write(OwnerContext("owner-1", "owner", "t"), "ledger_events", "main",
               {"schema_version": "2", "events": OWNER_EVENTS, "amendments": [], "changes": []}, expected_version=0, request_id="l1")
    body = call(client(tmp_path, repo, clock), clock, "GET", "/internal/watchlist").json()
    assert body["groups_as_of"] == "2026-10-25" and body["provenance"] == "synthetic"
    assert [(r["ticker"], r["held"], r["close"]) for r in body["rows"]] == [("MBB", True, None), ("FPT", False, "57000")]


def test_watchlist_without_personal_store_is_unavailable(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, None, clock), clock, "GET", "/internal/watchlist").status_code == 503


def test_market_overview_has_index_breadth_sectors_and_no_macro(tmp_path):
    clock, repo = Clock(), PersonalRepository("owner-1", MemoryDocumentStore())
    c = client(tmp_path, repo, clock)
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2,
                                                         "sectors": {"MBB": "Ngân hàng", "FPT": "Công nghệ Thông tin"}}), encoding="utf-8")
    body = call(c, clock, "GET", "/internal/market/overview").json()
    assert body["index"] is None and body["breadth"] == {"up": 0, "down": 0, "flat": 0, "missing": 2}
    assert sorted(s["sector"] for s in body["sectors"]) == ["Công nghệ Thông tin", "Ngân hàng"] and body["sectors_as_of"] == "2026-10-25"
    assert body["macro"] == {"available": False, "reason": "source_not_entitled"}


def test_the_sector_correlation_is_over_every_hose_ticker_not_the_watched_ones(tmp_path):
    """Tương quan ngành với VN-Index (MAI buổi 5, 20/12/2026)."""
    from datetime import datetime, timedelta

    from investment_agent.market.price_history import PriceHistoryStore
    from investment_agent.market.series import SeriesStore
    clock, repo = Clock(), PersonalRepository("owner-1", MemoryDocumentStore())
    c = client(tmp_path, repo, clock)
    assert call(c, clock, "GET", "/internal/market/sector-correlation").json() == {"ly_do": "Chưa có chuỗi giá VN-Index trong kho"}
    days = [datetime(2025, 1, 1) + timedelta(days=i) for i in range(300)]
    values = [str(100 + (i * 7) % 13) for i in range(300)]
    SeriesStore(tmp_path / "trend-sources").replace("VNINDEX-1d", list(zip(days, values)))
    symbols = [f"AA{i}" for i in range(5)]
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"symbols": symbols, "icb_codes": {s: "8300" for s in symbols},
                                                                        "icb_names": {"8300": "Ngân hàng"}}}), encoding="utf-8")
    for s in symbols:
        PriceHistoryStore(tmp_path).save(s, {"closes": [[d.date().isoformat(), v] for d, v in zip(days, values)]})
    body = call(c, clock, "GET", "/internal/market/sector-correlation").json()
    assert [(r["nganh"], r["so_ma"], r["nhan"]) for r in body["nganh"]] == [("Ngân hàng", 5, "tấn công")]
    assert body["nganh"][0]["khung"][1]["ly_do"] == "Chưa đủ 500 phiên (có 299)"
