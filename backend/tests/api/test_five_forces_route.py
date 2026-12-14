"""Chấm điểm 5 áp lực cạnh tranh (14/12/2026): one sheet per ICB level-4 industry, shared by its watched tickers. Made-up industry."""
import json

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call

SHEET = {"rivalry": {"score": 1, "reason": "ba doanh nghiệp chiếm phần lớn thị phần"}, "new_entrants": {"score": 1, "reason": "vốn lớn"},
         "substitutes": {"score": 0, "reason": "ít"}, "buyers": {"score": 1, "reason": "khách nhỏ lẻ"}, "suppliers": {"score": 0, "reason": "nhập khẩu"}}


def client(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("AAA\nBBB\nCCC\n", encoding="utf-8")
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"icb4_codes": {"AAA": "1757", "BBB": "1757", "CCC": "9533", "DDD": "1757"},
                                                                         "icb4_names": {"1757": "Thép", "9533": "Dịch vụ máy tính"}}}), encoding="utf-8")
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock


def test_the_sheet_belongs_to_the_industry_and_every_watched_ticker_of_it_reads_it(tmp_path):
    c, clock = client(tmp_path)
    empty = call(c, clock, "GET", "/internal/five-forces/AAA").json()
    assert (empty["icb_code"], empty["icb_name"], empty["watched_peers"], empty["version"]) == ("1757", "Thép", ["BBB"], 0)
    assert [f["key"] for f in empty["forces"]] == ["rivalry", "new_entrants", "substitutes", "buyers", "suppliers"]
    assert empty["forces"][0]["score"] is None and empty["total"] is None and len(empty["missing"]) == 5
    saved = call(c, clock, "PUT", "/internal/five-forces/AAA", {"forces": SHEET, "expected_version": 0, "request_id": "f1"}).json()
    assert saved["version"] == 1 and saved["total"] == 3 and saved["band"] == "thap"
    other = call(c, clock, "GET", "/internal/five-forces/BBB").json()  # same industry, same sheet
    assert other["total"] == 3 and other["forces"][0]["reason"] == "ba doanh nghiệp chiếm phần lớn thị phần" and other["watched_peers"] == ["AAA"]
    assert call(c, clock, "GET", "/internal/five-forces/CCC").json()["version"] == 0  # another industry
    stale = call(c, clock, "PUT", "/internal/five-forces/BBB", {"forces": SHEET, "expected_version": 0, "request_id": "f2"})
    assert stale.status_code == 409


def test_bad_sheets_unwatched_tickers_and_tickers_without_an_industry(tmp_path):
    c, clock = client(tmp_path)
    bad = call(c, clock, "PUT", "/internal/five-forces/AAA", {"forces": {"rivalry": {"score": 3, "reason": "x"}}, "expected_version": 0, "request_id": "f3"})
    assert bad.status_code == 422 and bad.json()["code"] == "invalid_score"
    assert call(c, clock, "GET", "/internal/five-forces/DDD").status_code == 404  # not watched
    (tmp_path / "market-symbols.txt").write_text("AAA\nEEE\n", encoding="utf-8")
    none = call(c, clock, "GET", "/internal/five-forces/EEE").json()
    assert none["icb_code"] is None and "ICB cấp 4" in none["reason"]
    refused = call(c, clock, "PUT", "/internal/five-forces/EEE", {"forces": SHEET, "expected_version": 0, "request_id": "f4"})
    assert refused.status_code == 422 and refused.json()["code"] == "no_industry"
