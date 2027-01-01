import json
from datetime import date, datetime, timedelta

from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore

from signed_client import call
from test_history_stats_route import client  # today is 15/1/2027

URL = "/internal/market/breadth"


def test_the_board_ends_where_every_fresh_ticker_has_been_read(tmp_path):
    c, clock = client(tmp_path)
    days = [date(2027, 1, 14) - timedelta(days=i) for i in range(80)][::-1]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), str(1000 + i)) for i, d in enumerate(days)])
    closes = [[d.isoformat(), str(10 + i)] for i, d in enumerate(days)]
    store = PriceHistoryStore(tmp_path)
    store.save("AAA", {"fetched_at": "2027-01-14T13:00:00+00:00", "closes": closes})
    store.save("BNK", {"fetched_at": "2027-01-14T03:00:00+00:00", "closes": closes})  # read before the close: only to the 13th
    store.save("OLD", {"fetched_at": "2026-12-01T13:00:00+00:00", "closes": closes})
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"icb_codes": {"BNK": "8300"}, "icb_names": {"8300": "Ngân hàng"}}}), encoding="utf-8")
    out = call(c, clock, "GET", URL).json()
    assert (out["reason"], out["end"], out["not_read"]) == (None, "2027-01-13", 1)
    assert out["above_ma50"] == {"above": 2, "counted": 2}
    assert out["moves"][0]["groups"]["banks"]["tickers"] == 1
    assert out["orders"] is None  # no VN100 list kept
    assert out["history"] is None  # far fewer than 150 tickers


def test_nothing_stored_says_which_part_is_missing(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", URL).json() == {"reason": "no_prices"}
    PriceHistoryStore(tmp_path).save("AAA", {"fetched_at": "2027-01-14T13:00:00+00:00", "closes": [["2027-01-14", "10"]]})
    assert call(c, clock, "GET", URL).json() == {"reason": "no_index"}


def test_a_ticker_from_hnx_counts_from_its_first_session_on_hose(tmp_path):
    c, clock = client(tmp_path)
    days = [date(2027, 1, 14) - timedelta(days=i) for i in range(80)][::-1]
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(d.year, d.month, d.day), str(1000 + i)) for i, d in enumerate(days)])
    store, closes = PriceHistoryStore(tmp_path), [[d.isoformat(), str(10 + i)] for i, d in enumerate(days)]
    for s in ("AAA", "SHS"):
        store.save(s, {"fetched_at": "2027-01-14T13:00:00+00:00", "closes": closes})
    store.save("PVS", {"fetched_at": "2027-01-14T13:00:00+00:00", "closes": closes[:20]})  # nothing stored since it joined
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"joined": {"SHS": "2026-12-28", "PVS": "2026-12-28"}}}), encoding="utf-8")
    out = call(c, clock, "GET", URL).json()
    assert out["above_ma50"] == {"above": 1, "counted": 1} and out["moves"][0]["up"] == 1 and out["tickers"] == 2
    assert out["lopsided"]["last"]["up"] == 2  # its sessions on HOSE count
    assert out["joined"] == {"date": "2026-12-28", "tickers": 2}
