"""Sổ ESOP nhập tay (owner, 13/12/2026): the owner's ESOP issues of a watched ticker, the market price looked up from VNDirect when left
out. Made-up figures."""
import json
from decimal import Decimal

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.providers import vndirect_market
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call

BN = 10**9


def client(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("VJC" + chr(10), encoding="utf-8")
    (tmp_path / "fundamentals").mkdir()
    (tmp_path / "fundamentals" / "VJC.json").write_text(json.dumps({"symbol": "VJC", "source": "vndirect:finfo", "annual": {
        "2024": {"profit": str(4800 * BN)}}}), encoding="utf-8")
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock


ISSUE = {"year": "2024", "date": "2024-06-03", "shares": "25000000", "price": "10000", "source": "NQ HĐQT 06/2024"}


def test_the_owner_keeps_esop_issues_and_a_left_out_market_price_is_the_day_s_unadjusted_close(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(vndirect_market, "unadjusted_close", lambda s, d, get=None: asked.append((s, d)) or Decimal("110000"))
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/esop/VJC").json() == {"symbol": "VJC", "version": 0, "entries": [], "years": [],
                                                                  "news": {"lay_luc": None, "tin": []}, "hints": []}
    view = call(c, clock, "PUT", "/internal/esop/VJC", {"entries": [ISSUE], "expected_version": 0, "request_id": "e1"}).json()
    assert asked == [("VJC", "2024-06-03")] and view["version"] == 1
    assert view["entries"][0]["market_price"] == "110000" and view["entries"][0]["market_source"] == "VNDirect, giá đóng cửa chưa điều chỉnh"
    assert view["years"][0]["cost"] == str(2500 * BN) and view["years"][0]["share"] == "0.5208"
    own = call(c, clock, "PUT", "/internal/esop/VJC", {"entries": [{**ISSUE, "market_price": "100000"}], "expected_version": 1,
                                                       "request_id": "e2"}).json()
    assert len(asked) == 1 and own["entries"][0]["market_source"] == "Nhập tay" and own["years"][0]["cost"] == str(2250 * BN)
    assert call(c, clock, "GET", "/internal/esop/VJC").json()["version"] == 2


def test_a_day_without_a_session_bad_entries_and_unwatched_tickers_are_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(vndirect_market, "unadjusted_close", lambda s, d, get=None: None)
    c, clock = client(tmp_path)
    none = call(c, clock, "PUT", "/internal/esop/VJC", {"entries": [{**ISSUE, "date": "2024-06-01"}], "expected_version": 0, "request_id": "e3"})
    assert none.status_code == 422 and none.json()["code"] == "no_session" and "2024-06-01" in none.json()["message"]
    bad = call(c, clock, "PUT", "/internal/esop/VJC", {"entries": [{**ISSUE, "shares": "0"}], "expected_version": 0, "request_id": "e4"})
    assert bad.status_code == 422 and bad.json()["code"] == "invalid_shares"
    assert call(c, clock, "GET", "/internal/esop/FPT").status_code == 404


def test_an_unreachable_price_source_asks_for_the_price_by_hand(tmp_path, monkeypatch):
    def down(s, d, get=None):
        raise OSError("down")
    monkeypatch.setattr(vndirect_market, "unadjusted_close", down)
    c, clock = client(tmp_path)
    r = call(c, clock, "PUT", "/internal/esop/VJC", {"entries": [ISSUE], "expected_version": 0, "request_id": "e5"})
    assert r.status_code == 503 and r.json()["code"] == "price_unavailable"


def test_the_book_shows_the_esop_news_and_the_years_to_enter(tmp_path, monkeypatch):
    """Gợi ý đợt ESOP từ tin công bố (13/12/2026)."""
    monkeypatch.setattr(vndirect_market, "unadjusted_close", lambda s, d, get=None: Decimal("110000"))
    c, clock = client(tmp_path)
    (tmp_path / "esop-news").mkdir()
    item = {"id": "2", "ngay": "2025-06-29", "tieu_de": "VJC: Báo cáo kết quả phát hành cổ phiếu ESOP", "kind": "ket_qua", "url": "https://x", "tep": None}
    (tmp_path / "esop-news" / "VJC.json").write_text(json.dumps({"ma": "VJC", "nguon": "vndirect:news", "lay_luc": "2026-12-13T13:00:00+00:00",
                                                                  "tin": [item]}), encoding="utf-8")
    view = call(c, clock, "GET", "/internal/esop/VJC").json()
    assert view["news"] == {"lay_luc": "2026-12-13T13:00:00+00:00", "tin": [item]} and view["hints"] == [{"nam": "2025", "tin": ["2"], "loai": "ket_qua"}]
    saved = call(c, clock, "PUT", "/internal/esop/VJC", {"entries": [{**ISSUE, "year": "2025", "date": "2025-06-20"}], "expected_version": 0,
                                                          "request_id": "e9"}).json()
    assert saved["hints"] == []
