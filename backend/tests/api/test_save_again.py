"""Pressing save again after an answer was lost: the page sends the first request again, and it is recorded once."""

from datetime import datetime, timedelta

from investment_agent.market.series import SeriesStore

from signed_client import Clock, call
from test_journal_route import client as journal_client
from test_screener_route import client as screener_client
from test_theses_route import FOMO, _held, client as theses_client


def entries(c, clock):
    return call(c, clock, "GET", "/internal/journal").json()["entries"]


def test_a_journal_note_sent_again_is_added_once(tmp_path):
    c, clock = journal_client(tmp_path)
    call(c, clock, "POST", "/internal/journal", {"symbol": "FPT", "kind": "hold", "reason": "lý do", "request_id": "j1"})
    path = f"/internal/journal/{entries(c, clock)[0]['entry_id']}/notes"
    first, again = (call(c, clock, "POST", path, {"text": "ghi chú", "request_id": "n1"}) for _ in range(2))
    assert first.status_code == again.status_code == 200 and first.json() == again.json()
    assert len(entries(c, clock)[0]["notes"]) == 1


def test_a_new_screen_sent_again_is_saved_once(tmp_path):
    clock = Clock()
    c = screener_client(tmp_path, clock)
    body = {"action": "save", "screen": {"name": "Rẻ", "criteria": {"verdict": ["cheap"]}}, "expected_version": 0, "request_id": "s1"}
    first, again = (call(c, clock, "PUT", "/internal/screener", body) for _ in range(2))
    assert first.status_code == again.status_code == 200
    assert again.json()["version"] == 1 and again.json()["screens"] == first.json()["screens"]


def thesis(tmp_path):
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2026, 10, 28) + timedelta(days=i), v) for i, v in enumerate(["50", "44"])])
    clock = Clock()
    c = theses_client(tmp_path, clock)
    _held(c, clock)
    save = {"action": "save", "symbol": "FPT", **FOMO, "expected_version": 0, "request_id": "t1"}
    t = call(c, clock, "PUT", "/internal/theses", save).json()["theses"][0]
    hold = {"action": "hold", "thesis_id": t["id"], "cond_id": t["conditions"][0]["id"], "reason": "Chờ quý 4", "emotion": "anxious",
            "until": "2027-02-15", "expected_version": 1, "request_id": "h1"}
    return c, clock, save, hold


def test_a_thesis_and_a_hold_sent_again_are_saved_once(tmp_path):
    c, clock, save, hold = thesis(tmp_path)
    again = call(c, clock, "PUT", "/internal/theses", save)
    assert again.status_code == 200 and again.json()["version"] == 1 and len(again.json()["theses"]) == 1
    for _ in range(2):
        held = call(c, clock, "PUT", "/internal/theses", hold)
        assert held.status_code == 200 and held.json()["version"] == 2
    assert [e["kind"] for e in entries(c, clock)] == ["hold", "buy"]


def test_a_hold_refused_for_an_old_version_leaves_no_journal_entry(tmp_path):
    c, clock, _, hold = thesis(tmp_path)
    before = len(entries(c, clock))
    refused = call(c, clock, "PUT", "/internal/theses", {**hold, "expected_version": 0, "request_id": "h2"})
    assert refused.status_code == 409 and refused.json()["code"] == "version_conflict"
    assert len(entries(c, clock)) == before
