"""Thuyết minh gián tiếp on the ticker profile (owner, 29/11/2026): the notes found in the watched ticker's stored statements."""

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.filings import FilingStore
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("VJC" + chr(10), encoding="utf-8")
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock


def test_the_watched_ticker_s_stored_statements_give_their_indirect_notes(tmp_path):
    FilingStore(tmp_path / "filings").save({"ma": "VJC", "id": "a" * 16, "loai": "bctc", "tieu_de": "Báo cáo tài chính năm 2025", "ngay": "2026-03-30",
                                            "nguon": "https://x/bctc.pdf", "so_trang": 2,
                                            "trang": ["2.3 Các bên liên quan", "29. CÁC KHOẢN CAM KẾT\nCam kết thuê: 120"]})
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/indirect-notes/vjc").json()
    assert body["symbol"] == "VJC" and len(body["documents"]) == 1
    doc = body["documents"][0]
    assert doc["tieu_de"] == "Báo cáo tài chính năm 2025" and doc["missing"] == ["related"]
    assert doc["sections"] == [{"topic": "commitments", "heading": "29. CÁC KHOẢN CAM KẾT", "pages": [2], "text": "Cam kết thuê: 120", "truncated": False}]
    assert doc["reading"] == {"ban_quet": "không rõ", "trang_chua_doc": [], "trang_kho_doc": []}  # this record does not say how it was read


def test_no_statement_stored_and_an_unwatched_ticker_say_so(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/indirect-notes/VJC").json() == {"symbol": "VJC", "documents": []}
    r = call(c, clock, "GET", "/internal/indirect-notes/HPG")
    assert r.status_code == 404 and r.json()["code"] == "symbol_not_watched"
