from datetime import datetime

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.trend import SnapshotStore
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call
from test_overview_route import MARKET, buy_fpt, setup_owner  # MARKET prices FPT at 60,000


def client(tmp_path):
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2027, 1, 14), "1250.5")])
    SnapshotStore(tmp_path / "trend").save({"session_date": "2027-01-14", "groups": [{"id": "stocks", "label": "Cổ phiếu", "rows": [
        {"id": "FPT", "label": "FPT", "cells": {"D1": {"macd": "up,>0", "rsi": 61, "zone": "neutral"}}}]}]})
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=MARKET, data_dir=tmp_path)
    c = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    setup_owner(c, clock)
    buy_fpt(c, clock)
    return c, clock


def test_an_entry_captures_reason_emotion_and_the_context_of_the_moment(tmp_path):
    c, clock = client(tmp_path)
    made = call(c, clock, "POST", "/internal/journal", {"symbol": "fpt", "kind": "buy", "reason": "Lợi nhuận tăng đều, P/E thấp hơn trung vị",
                                                         "emotion": "fomo", "emotion_note": "sợ lỡ sóng", "ledger_event_id": "b1", "request_id": "j-1"})
    assert made.status_code == 200
    body = call(c, clock, "GET", "/internal/journal").json()
    e = body["entries"][0]
    assert e["symbol"] == "FPT" and e["kind"] == "buy" and e["emotion"] == "fomo" and e["ledger_event_id"] == "b1"
    assert e["context"]["price"] == "60000" and e["context"]["macd_d1"] == "up,>0" and e["context"]["rsi_d1"] == 61
    assert e["context"]["vnindex"] == "1250.5" and "verdict" in e["context"]
    assert e["current_price"] == "60000" and e["change"] == "0.0000" and body["threshold"] == "0.15"
    assert body["held"] == ["FPT"]  # tickers the owner can write a "why I still hold" entry for


def test_each_ticker_is_priced_once_however_many_entries_it_has(tmp_path, monkeypatch):
    """621 entries were priced one by one (0.29 s of 0.42 s); the price is the same for every entry of a ticker."""
    c, clock = client(tmp_path)
    for i in range(3):
        call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "hold", "reason": f"lý do {i}", "request_id": f"j-{i}"})
    asked = []
    real = MARKET.price
    monkeypatch.setattr(MARKET, "price", lambda symbol: asked.append(symbol) or real(symbol), raising=False)
    entries = call(c, clock, "GET", "/internal/journal").json()["entries"]
    assert len(entries) == 3 and all(e["current_price"] == "60000" for e in entries) and asked == ["FPT"]


def test_notes_are_appended_and_the_original_stays(tmp_path):
    c, clock = client(tmp_path)
    call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "hold", "reason": "Giữ vì cổ tức đều", "emotion": "calm",
                                                 "request_id": "j-2"})
    entry_id = call(c, clock, "GET", "/internal/journal").json()["entries"][0]["entry_id"]
    added = call(c, clock, "POST", f"/internal/journal/{entry_id}/notes", {"text": "Vẫn giữ sau KQKD", "request_id": "n-1"})
    assert added.status_code == 200
    e = call(c, clock, "GET", "/internal/journal").json()["entries"][0]
    assert e["reason"] == "Giữ vì cổ tức đều" and [n["text"] for n in e["notes"]] == ["Vẫn giữ sau KQKD"]
    assert call(c, clock, "POST", "/internal/journal/nope/notes", {"text": "x", "request_id": "n-2"}).status_code == 404


def test_invalid_input_is_refused(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "short", "reason": "x", "request_id": "j-3"}).status_code == 422
    assert call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "buy", "reason": "x", "emotion": "joy", "request_id": "j-4"}).status_code == 422


def test_the_review_threshold_is_set_in_settings(tmp_path):
    c, clock = client(tmp_path)
    ok = call(c, clock, "PUT", "/internal/settings/portfolio", {"settings": {"concentration_limit": "0.25", "journal_review_threshold": "0.2"},
                                                               "expected_version": 0, "request_id": "pf-j1"})
    assert ok.status_code == 200 and call(c, clock, "GET", "/internal/journal").json()["threshold"] == "0.2"
    bad = call(c, clock, "PUT", "/internal/settings/portfolio", {"settings": {"journal_review_threshold": "0"}, "expected_version": 1, "request_id": "pf-j2"})
    assert bad.status_code == 422


CSV = ("STT,Loại tài sản,Ngày giao dịch,Lệnh,Mã,SL tổng,Giá vốn,Giá trị vốn,Lãi/Lỗ,Lý do mua/ bán\n"
       "1,Cổ phiếu,2025-03-01,Mua,FPT,100,50000,,,Lý do cũ\n2,Cổ phiếu,31/02/2025,Mua,FPT,1,1,,,hỏng\n")


def test_an_older_journal_is_previewed_then_imported_once_without_a_review_reminder_or_a_ledger_change(tmp_path):
    c, clock = client(tmp_path)
    events = len(call(c, clock, "GET", "/internal/ledger").json()["events"])
    before = len(call(c, clock, "GET", "/internal/journal").json()["entries"])
    preview = call(c, clock, "POST", "/internal/journal/import", {"content": CSV, "request_id": "p1"}).json()
    assert preview["new"] == 1 and preview["imported"] == 0 and preview["rows"][0]["symbol"] == "FPT" and preview["problems"][0]["line"] == 3
    assert len(call(c, clock, "GET", "/internal/journal").json()["entries"]) == before  # a preview saves nothing
    done = call(c, clock, "POST", "/internal/journal/import", {"content": CSV, "commit": True, "request_id": "c1"}).json()
    assert done["imported"] == 1
    entries = call(c, clock, "GET", "/internal/journal").json()["entries"]
    mine = next(e for e in entries if e["reason"] == "Lý do cũ")
    assert mine["created_on"] == "2025-03-01" and mine["imported"]["total"] == "5000000" and mine["context"] == {} and mine["change"] is None
    again = call(c, clock, "POST", "/internal/journal/import", {"content": CSV, "commit": True, "request_id": "c2"}).json()
    assert again["imported"] == 0 and again["duplicates"] == 1
    assert len(call(c, clock, "GET", "/internal/ledger").json()["events"]) == events
    bad = call(c, clock, "POST", "/internal/journal/import", {"content": "a,b\n1,2\n", "request_id": "b1"})
    assert bad.status_code == 422 and bad.json()["code"] == "invalid_file"


PLAN = {"price": "60000", "stop": "55", "stop_from": "old_low", "targets": [{"name": "old_high", "level": "70"}]}


def test_the_plan_of_a_buy_is_kept_with_its_entry_and_followed(tmp_path):
    c, clock = client(tmp_path)
    store = PriceHistoryStore(tmp_path)
    store.save("FPT", {"closes": [["2027-01-13", "59"], ["2027-01-14", "60"]]})
    made = call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "buy", "ledger_event_id": "b1", "plan": PLAN, "request_id": "j-p1"})
    assert made.status_code == 200
    store.save("FPT", {"closes": [["2027-01-13", "59"], ["2027-01-14", "60"], ["2027-01-15", "54"]]})
    e = call(c, clock, "GET", "/internal/journal").json()["entries"][0]
    assert e["plan"]["stop"] == "55" and e["plan"]["anchor_on"] == "2027-01-14" and e["plan_view"]["targets"][0]["ratio"] == "2.00"
    assert e["plan_view"]["result"]["stop_on"] == "2027-01-15"


def test_a_view_keeps_the_choice_with_the_signs_worked_out_here(tmp_path):
    """Sáu bước trước khi mua (DHE Bài 09, 27/12/2026)."""
    c, clock = client(tmp_path)
    PriceHistoryStore(tmp_path).save("FPT", {"closes": [["2027-01-13", "59"], ["2027-01-14", "60"]]})
    steps = {"frame": "week", "strategy": "stay_out"}
    made = call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "view", "reason": "chờ", "steps": steps, "request_id": "j-v1"})
    assert made.status_code == 200
    e = call(c, clock, "GET", "/internal/journal").json()["entries"][0]
    assert e["kind"] == "view" and e["steps"] == {**steps, "on": "2027-01-14", "signs": [], "unknown": 2}
    for bad in ({"kind": "view"}, {"kind": "hold", "steps": steps}, {"kind": "view", "steps": {**steps, "strategy": "all_in"}}):
        assert call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "request_id": "j-v2", **bad}).status_code == 422


def test_a_view_is_followed_beside_the_index(tmp_path):
    """Các Nhận định và giá sau đó (27/12/2026)."""
    from datetime import datetime

    from investment_agent.market.series import SeriesStore
    c, clock = client(tmp_path)
    store = PriceHistoryStore(tmp_path)
    store.save("FPT", {"closes": [["2027-01-14", "60"]]})
    call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "view", "steps": {"frame": "week", "strategy": "stay_out"}, "request_id": "j-v5"})
    out = call(c, clock, "GET", "/internal/journal").json()
    assert out["entries"][0]["view_result"]["status"] == "ok" and out["entries"][0]["view_result"]["now"] is None
    store.save("FPT", {"closes": [["2027-01-14", "60"], ["2027-01-15", "63"]]})
    SeriesStore(tmp_path / "trend-sources").replace("VNINDEX-1d", [(datetime(2027, 1, 14), "1000"), (datetime(2027, 1, 15), "1010")])
    out = call(c, clock, "GET", "/internal/journal").json()
    assert out["entries"][0]["view_result"]["now"] == {"to": "2027-01-15", "change": 0.05, "excess": 0.04}
    assert out["views"] == [{"strategy": "stay_out", "written": 1, "h": {h: {"n": 0, "median": None, "beat": None} for h in ("20", "60")}}]


def test_an_entry_without_a_plan_has_none_and_a_wrong_plan_is_refused(tmp_path):
    c, clock = client(tmp_path)
    call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "buy", "reason": "x", "request_id": "j-p2"})
    e = call(c, clock, "GET", "/internal/journal").json()["entries"][0]
    assert e["plan"] is None and e["plan_view"] is None
    assert call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "sell", "plan": PLAN, "request_id": "j-p3"}).status_code == 422
    assert call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "buy", "plan": {**PLAN, "stop": "61"}, "request_id": "j-p4"}).status_code == 422


def test_each_ticker_held_is_listed_with_what_is_in_place_for_a_wrong_call(tmp_path):
    """Cách xử lý khi sai (Elliott, Bài 21, 30/12/2026)."""
    c, clock = client(tmp_path)
    ask = lambda: call(c, clock, "GET", "/internal/journal/exits").json()["rows"]  # noqa: E731
    assert ask() == [{"symbol": "FPT", "since": "2027-01-05", "plan": None, "conditions": 0, "alerts": [], "ready": False}]
    PriceHistoryStore(tmp_path).save("FPT", {"closes": [["2027-01-14", "60"]]})
    made = call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "buy", "reason": "x", "request_id": "x-1", "ledger_event_id": "b1",
                                                         "plan": {"price": "60000", "stop": "54", "stop_from": "own", "targets": []}})
    assert made.status_code == 200
    (row,) = ask()
    assert row["ready"] and (row["plan"]["stop"], row["plan"]["stop_on"], row["plan"]["followed"]) == ("54", None, True)
