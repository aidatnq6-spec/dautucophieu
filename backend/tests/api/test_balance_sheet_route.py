"""Bảng cân đối rút gọn on the ticker profile (owner, 21/12/2026): the watched ticker's stored year ends in the lesson's four blocks."""

import json

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("VJC" + chr(10) + "VCB" + chr(10), encoding="utf-8")
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock


def test_the_watched_ticker_s_balance_sheet_a_bank_and_an_unwatched_ticker(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/balance-sheet/vjc").json()["thieu"] is True
    (tmp_path / "statements").mkdir()
    year = {"total_assets": "100", "current_assets": "60", "liabilities": "40", "equity": "60"}
    (tmp_path / "statements" / "VJC.json").write_text(json.dumps({"source": "VNDirect", "years": {"2025": year}}), encoding="utf-8")
    body = call(c, clock, "GET", "/internal/balance-sheet/VJC").json()
    assert body["ma"] == "VJC" and body["nam"] == ["2025"] and body["nguon"] == "VNDirect" and body["lech"] == []
    (tmp_path / "statements-financial").mkdir()
    (tmp_path / "statements-financial" / "VCB.json").write_text(json.dumps({"kind": "bank", "years": {"2025": {"total_assets": "1"}}}), encoding="utf-8")
    assert "tiền gửi khách hàng" in call(c, clock, "GET", "/internal/balance-sheet/VCB").json()["ly_do"]  # a bank, before its lines are read
    r = call(c, clock, "GET", "/internal/balance-sheet/HPG")
    assert r.status_code == 404 and r.json()["code"] == "symbol_not_watched"
    two = {"2024": {"total_assets": "100", "current_assets": "60", "liabilities": "40", "equity": "60"},
           "2025": {"total_assets": "120", "current_assets": "70", "liabilities": "50", "equity": "70"}}
    (tmp_path / "statements" / "VJC.json").write_text(json.dumps({"years": two}), encoding="utf-8")
    body = call(c, clock, "GET", "/internal/balance-sheet/VJC").json()
    assert [y["nam"] for y in body["nguon_su_dung"]] == ["2025"] and "dòng tiền" in body["ghi_chu_nguon_su_dung"]
