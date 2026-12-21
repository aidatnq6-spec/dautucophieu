"""Thuyết minh Báo cáo bộ phận on the ticker profile (owner, 21/12/2026): the segment note of the watched ticker's annual statements kept whole."""

import gzip
import json

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("VJC" + chr(10), encoding="utf-8")
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock


def test_the_watched_ticker_s_segment_note_and_an_unwatched_ticker(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/segments/vjc").json()["thieu"] is True
    path = tmp_path / "bctc-text" / "VJC" / "2025.json.gz"
    path.parent.mkdir(parents=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        json.dump({"nam": "2025", "trang": ["30. BÁO CÁO BỘ PHẬN\nCông ty chỉ có một bộ phận kinh doanh là vận tải hàng không."]}, f, ensure_ascii=False)
    body = call(c, clock, "GET", "/internal/segments/VJC").json()
    assert body["goi_y_van_hanh"] == []
    assert body["ma"] == "VJC" and body["mot_bo_phan"] == ["Công ty chỉ có một bộ phận kinh doanh là vận tải hàng không."]
    r = call(c, clock, "GET", "/internal/segments/HPG")
    assert r.status_code == 404 and r.json()["code"] == "symbol_not_watched"
