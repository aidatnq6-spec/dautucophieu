from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path, clock, repo=True):
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock,
                     personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()) if repo else None, data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))


def test_rows_criteria_and_saved_screens(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\nHPG\n", encoding="utf-8")
    clock = Clock()
    c = client(tmp_path, clock)
    view = call(c, clock, "GET", "/internal/screener").json()
    assert [r["symbol"] for r in view["rows"]] == ["FPT", "HPG"] and view["screens"] == [] and view["version"] == 0
    assert view["criteria"]["verdict"] == {"label": "Định giá", "values": {"cheap": "Rẻ", "fair": "Hợp lý", "expensive": "Đắt"}}
    assert view["rows"][0]["missing"]["foreign20"] == "Chưa đủ 20 phiên khối ngoại (0)"
    assert view["as_of"] == {"trend": None, "foreign": None}
    saved = call(c, clock, "PUT", "/internal/screener", {"action": "save", "screen": {"name": "Rẻ", "criteria": {"verdict": ["cheap"]}, "notify": True},
                                                         "expected_version": 0, "request_id": "s1"}).json()
    assert saved["version"] == 1 and saved["screens"][0]["name"] == "Rẻ"
    bad = call(c, clock, "PUT", "/internal/screener", {"action": "save", "screen": {"name": "x", "criteria": {}}, "expected_version": 1,
                                                       "request_id": "s2"})
    assert bad.status_code == 422 and bad.json()["code"] == "criteria_required"


def test_without_personal_store_the_screener_is_unavailable(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, clock, repo=False), clock, "GET", "/internal/screener").status_code == 503


def test_the_three_year_figures_come_from_the_long_price_store(tmp_path):
    from datetime import datetime
    from investment_agent.market.price_history import PriceHistoryStore
    from investment_agent.market.series import SeriesStore
    (tmp_path / "market-symbols.txt").write_text("FPT\nHPG\n", encoding="utf-8")
    days = [datetime(2023 + i // 12, i % 12 + 1, 28) for i in range(48)]  # to 28/12/2026, the clock being in 01/2027
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(d, "1000") for d in days])
    PriceHistoryStore(tmp_path).save("FPT", {"symbol": "FPT", "closes": [[d.date().isoformat(), str(10 + i)] for i, d in enumerate(days)]})
    clock = Clock()
    rows = {r["symbol"]: r for r in call(client(tmp_path, clock), clock, "GET", "/internal/screener").json()["rows"]}
    assert rows["FPT"]["values"]["beat3y"] == "most" and rows["FPT"]["steady"] == {"beat": 25, "windows": 25, "fall": "0.0000", "from": "2023-12", "to": "2026-12"}
    assert rows["HPG"]["missing"]["beat3y"] == "Chưa có giá dài hạn"


def test_market_cap_and_volume_come_from_the_stored_files(tmp_path):
    import json
    from datetime import date, datetime, timedelta, timezone
    from investment_agent.market.prices import PriceBar, PriceStore
    from investment_agent.market.series import SeriesStore
    (tmp_path / "market-symbols.txt").write_text("FPT\nHPG\n", encoding="utf-8")
    days = [date(2027, 1, 14) - timedelta(days=i) for i in range(16, -1, -1)]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), "1000") for d in days])
    (tmp_path / "beta.json").write_text(json.dumps({"values": {}, "market_caps": {"FPT": {"value": "2000000000000.0", "date": "2027-01-14"}}}), encoding="utf-8")
    p = "50000"
    PriceStore(tmp_path).write_revision("FPT", "r1", [PriceBar(entity_id="FPT", session_date=d, open=p, high=p, low=p, close=p, volume=120000, currency="VND", source_id="test",
                                                               observed_at=datetime(2027, 1, 14, tzinfo=timezone.utc), provenance_mode="synthetic") for d in days])
    clock = Clock()
    rows = {r["symbol"]: r for r in call(client(tmp_path, clock), clock, "GET", "/internal/screener").json()["rows"]}
    assert rows["FPT"]["values"]["cap"] == rows["FPT"]["values"]["volume15"] == "from" and rows["FPT"]["volume15"] == 120000 and rows["FPT"]["cap"] == "2000000000000"
    assert rows["HPG"]["values"]["cap"] is None and rows["HPG"]["missing"]["volume15"] == "Chưa có khối lượng khớp lệnh trong kho"
