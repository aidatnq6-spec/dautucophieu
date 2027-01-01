"""Giá dài hạn đã điều chỉnh: VNDirect's adjusted daily closes since 2013 for every HOSE ticker, refreshed whole once a week."""

import json
from datetime import datetime, timezone

from investment_agent.market.price_history import PriceHistoryStore, parse_closes, sync_price_history

NOW = datetime(2026, 11, 26, 13, tzinfo=timezone.utc)


def rows(symbol, pairs):
    return json.dumps({"data": [{"code": symbol, "date": d, "adClose": c} for d, c in pairs]})


def test_closes_are_sorted_one_per_day_and_bad_rows_are_dropped_not_repaired():
    text = json.dumps({"data": [{"code": "KDH", "date": "2024-10-17", "adClose": 27.563}, {"code": "KDH", "date": "2013-01-02", "adClose": 1.931},
                                {"code": "KDH", "date": "2014-05-05", "adClose": None}, {"code": "KDH", "date": "2014-05-06", "adClose": 0},
                                {"code": "XYZ", "date": "2015-01-05", "adClose": 9.0}]})
    assert parse_closes(text, symbol="KDH") == [["2013-01-02", "1.931"], ["2024-10-17", "27.563"]]


def _listing(tmp_path, symbols):
    (tmp_path / "hose-listing.json").write_text(json.dumps({"at": "x", "listing": {"symbols": symbols}}), encoding="utf-8")


def test_every_hose_ticker_missing_or_older_than_a_week_is_fetched_oldest_first_up_to_the_limit(tmp_path):
    _listing(tmp_path, ["AAA", "BBB", "CCC", "DDD"])
    store = PriceHistoryStore(tmp_path)
    store.save("BBB", {"symbol": "BBB", "fetched_at": "2026-11-26T05:00:00+00:00", "closes": []})  # fetched 8 hours ago: skipped
    store.save("CCC", {"symbol": "CCC", "fetched_at": "2026-11-01T00:00:00+00:00", "closes": []})  # stale
    asked, urls = [], []

    def get(url):
        if "floor:HOSE" in url:
            return rows("ZZZ", [("2026-11-25", 1)])  # the floor's own call: tests below
        symbol = url.split("code:")[1].split("~")[0]
        asked.append(symbol)
        urls.append(url)
        return rows(symbol, [("2026-11-25", 10.5)])

    out = sync_price_history(tmp_path, get=get, now=NOW, limit=2, sleep=lambda s: None)
    assert asked == ["AAA", "DDD"]  # never fetched first, then the stalest; the limit stops before CCC
    assert out["status"] == "ok" and out["updated"] == 2 and out["due"] == 3
    saved = store.read("AAA")
    assert saved == {"symbol": "AAA", "fetched_at": NOW.isoformat(), "source": "vndirect:finfo", "adjusted": True, "unit": "nghìn đồng",
                     "closes": [["2026-11-25", "10.5"]]}
    assert all("date:gte:2013-01-01" in u and "adClose" in u for u in urls)  # the whole adjusted series, every time


def test_named_tickers_are_fetched_however_recent_and_an_empty_answer_keeps_what_was_stored(tmp_path):
    _listing(tmp_path, [])
    store = PriceHistoryStore(tmp_path)
    store.save("KDH", {"symbol": "KDH", "fetched_at": NOW.isoformat(), "closes": [["2013-01-02", "1.931"]]})

    def get(url):
        if "code:FPT" in url:
            raise OSError("timeout")
        return json.dumps({"data": []})

    out = sync_price_history(tmp_path, get=get, now=NOW, symbols=["KDH", "FPT"], sleep=lambda s: None)
    assert out["status"] == "partial" and out["updated"] == 0 and out["empty"] == 1 and out["failed"] == {"FPT": "OSError"}
    assert store.read("KDH")["closes"] == [["2013-01-02", "1.931"]]


def test_the_store_refuses_a_bad_ticker(tmp_path):
    import pytest
    with pytest.raises(ValueError):
        PriceHistoryStore(tmp_path).read("../x")


def test_vnindex_sessions_since_2013_are_kept_as_a_list_of_days(tmp_path):
    from investment_agent.market.price_history import INDEX_SESSIONS_URL, read_index_sessions, sync_index_sessions
    asked = []

    def get(url):
        asked.append(url)
        return json.dumps({"data": [{"code": "VNINDEX", "date": "2013-01-03", "close": 1}, {"code": "VNINDEX", "date": "2013-01-02", "close": 1},
                                    {"code": "VN30", "date": "2013-01-04", "close": 1}, {"code": "VNINDEX", "date": "2013-01-07", "close": None}]})
    assert sync_index_sessions(tmp_path, get=get, now=NOW) == {"status": "ok", "sessions": 2}
    assert asked == [INDEX_SESSIONS_URL] and "code:VNINDEX" in asked[0] and "date:gte:2013-01-01" in asked[0]
    assert read_index_sessions(tmp_path) == {"source": "vndirect:finfo", "fetched_at": NOW.isoformat(), "dates": ["2013-01-02", "2013-01-03"]}
    assert sync_index_sessions(tmp_path, get=lambda url: json.dumps({"data": []}), now=NOW) == {"status": "empty", "sessions": 0}
    assert read_index_sessions(tmp_path)["dates"] == ["2013-01-02", "2013-01-03"]  # an empty answer keeps what was stored


def test_a_run_before_the_close_keeps_no_price_of_the_session_still_trading(tmp_path):
    # 26/11/2026 13:46 in Hà Nội: VNDirect already lists 26/11 at the price of the moment, which is no close (owner, 26/11/2026)
    _listing(tmp_path, [])
    midday = datetime(2026, 11, 26, 6, 46, tzinfo=timezone.utc)
    get = lambda url: rows("KDH", [("2026-11-25", 14.95), ("2026-11-26", 14.3)])  # noqa: E731
    sync_price_history(tmp_path, get=get, now=midday, symbols=["KDH"], sleep=lambda s: None)
    assert PriceHistoryStore(tmp_path).read("KDH")["closes"] == [["2026-11-25", "14.95"]]
    evening = datetime(2026, 11, 26, 13, 0, tzinfo=timezone.utc)  # 20:00 in Hà Nội: the session is closed
    sync_price_history(tmp_path, get=get, now=evening, symbols=["KDH"], sleep=lambda s: None)
    assert PriceHistoryStore(tmp_path).read("KDH")["closes"][-1] == ["2026-11-26", "14.3"]


def test_the_stalest_are_refreshed_every_night_even_under_a_week_so_a_whole_load_spreads_out(tmp_path):
    # 28/11/2026: all 412 tickers were loaded on 26/11 and none was due again until 3/12; now the stalest go first each night,
    # so the round is spread over the nights at once, and only a ticker fetched in the last 20 hours waits
    _listing(tmp_path, ["AAA", "BBB", "CCC"])
    store = PriceHistoryStore(tmp_path)
    store.save("AAA", {"symbol": "AAA", "fetched_at": "2026-11-25T13:00:00+00:00", "closes": []})  # a day ago
    store.save("BBB", {"symbol": "BBB", "fetched_at": "2026-11-24T13:00:00+00:00", "closes": []})  # two days ago
    store.save("CCC", {"symbol": "CCC", "fetched_at": "2026-11-26T00:00:00+00:00", "closes": []})  # 13 hours ago
    asked = []

    def get(url):
        symbol = url.split("code:")[1].split("~")[0]
        asked.append(symbol)
        return rows(symbol, [("2026-11-25", 10.5)])

    out = sync_price_history(tmp_path, get=get, now=NOW, limit=1, sleep=lambda s: None)
    assert asked == ["BBB"] and out["due"] == 2


# Kho giá theo phiên mới nhất (owner, 26/12/2026)

def _floor(per_code, total=None):
    data = [{"code": s, "date": d, "adClose": c} for s, days in per_code.items() for d, c in days.items()]
    return json.dumps({"data": data, "totalElements": total or len(data)})


def _kept(store, symbol, closes, fetched="2026-11-24T13:00:00+00:00"):
    store.save(symbol, {"symbol": symbol, "fetched_at": fetched, "closes": closes})


def _night(tmp_path, floor, *, limit=60, now=NOW, whole=None):
    asked = []

    def get(url):
        if "floor:HOSE" in url:
            asked.append("FLOOR")
            return floor
        symbol = url.split("code:")[1].split("~")[0]
        asked.append(symbol)
        return rows(symbol, whole or [("2026-11-25", 7), ("2026-11-26", 7)])
    return sync_price_history(tmp_path, get=get, now=now, limit=limit, sleep=lambda s: None), asked


def test_one_call_adds_the_new_sessions_to_every_ticker_whose_closes_match(tmp_path):
    from investment_agent.market.price_history import read_to
    _listing(tmp_path, ["AAA", "BBB"])
    store = PriceHistoryStore(tmp_path)
    for s in ("AAA", "BBB"):
        _kept(store, s, [["2026-01-05", "9"], ["2026-11-24", "10.5"]])
    out, asked = _night(tmp_path, _floor({s: {"2026-11-24": 10.5, "2026-11-25": 10.6, "2026-11-26": 11} for s in ("AAA", "BBB", "CCC")}), limit=0)
    assert asked == ["FLOOR", "FLOOR"] and out["status"] == "ok" and out["board"] == {"to": "2026-11-26", "topped": 2, "reload": 0}
    saved = store.read("BBB")
    assert saved["closes"] == [["2026-01-05", "9"], ["2026-11-24", "10.5"], ["2026-11-25", "10.6"], ["2026-11-26", "11"]]
    assert saved["fetched_at"] == "2026-11-24T13:00:00+00:00" and saved["topped_at"] == NOW.isoformat()  # its turn to be fetched whole is kept
    assert read_to(saved).isoformat() == "2026-11-26" and store.read("CCC") is None  # a warrant or fund off the listing is not added


def test_a_ticker_whose_series_was_worked_out_again_is_fetched_whole_first(tmp_path):
    _listing(tmp_path, ["AAA", "BBB"])
    store = PriceHistoryStore(tmp_path)
    _kept(store, "AAA", [["2026-11-24", "10"]], fetched="2026-11-20T13:00:00+00:00")
    _kept(store, "BBB", [["2026-11-24", "10"]])
    out, asked = _night(tmp_path, _floor({"AAA": {"2026-11-24": 10, "2026-11-26": 11}, "BBB": {"2026-11-24": 9, "2026-11-26": 9.5}}), limit=1)
    assert asked == ["FLOOR", "FLOOR", "BBB"] and out["board"]["reload"] == 1
    assert store.read("BBB")["closes"] == [["2026-11-25", "7"], ["2026-11-26", "7"]]  # never the new day on the old series


def test_a_ticker_read_too_long_ago_or_with_nothing_to_compare_is_not_topped_up(tmp_path):
    _listing(tmp_path, ["OLD", "IPO", "OFF"])
    store = PriceHistoryStore(tmp_path)
    _kept(store, "OLD", [["2026-10-01", "10"]], fetched="2026-10-01T13:00:00+00:00")
    _kept(store, "IPO", [["2026-01-05", "10"]])  # suspended for months, trades again
    _kept(store, "OFF", [["2026-01-05", "10"]])  # still suspended: read, nothing new
    out, _ = _night(tmp_path, _floor({"OLD": {"2026-11-26": 10}, "IPO": {"2026-11-26": 12}, "ZZZ": {"2026-11-25": 1, "2026-11-26": 1}}), limit=0)
    assert out["board"]["reload"] == 2 and out["board"]["topped"] == 1
    assert store.read("OFF")["topped_to"] == "2026-11-26" and store.read("IPO")["closes"] == [["2026-01-05", "10"]]


def test_a_session_still_trading_or_half_posted_waits_and_a_cut_answer_changes_nothing(tmp_path):
    _listing(tmp_path, ["AAA"])
    store = PriceHistoryStore(tmp_path)
    _kept(store, "AAA", [["2026-11-24", "10"]])
    days = {"2026-11-24": 10, "2026-11-25": 11, "2026-11-26": 12}
    out, _ = _night(tmp_path, _floor({"AAA": days}), limit=0, now=datetime(2026, 11, 26, 6, tzinfo=timezone.utc))
    assert out["board"]["to"] == "2026-11-25" and store.read("AAA")["closes"][-1] == ["2026-11-25", "11"]
    half = {"AAA": days, **{f"B{i:02d}": {"2026-11-25": 1} for i in range(20)}}
    assert _night(tmp_path, _floor(half), limit=0)[0]["board"]["to"] == "2026-11-25"
    out, asked = _night(tmp_path, _floor({"AAA": days}, total=20000), limit=1)
    assert out["status"] == "partial" and out["board"]["error"] == "ValueError" and asked == ["FLOOR", "FLOOR", "AAA"]  # the night's turn still runs


def test_a_ticker_from_hnx_is_compared_from_the_day_it_joined_hose(tmp_path):
    now = datetime(2026, 12, 30, 13, tzinfo=timezone.utc)
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"symbols": ["SHS", "PVS", "NEW"], "joined": {"SHS": "2026-12-28", "PVS": "2026-12-28"}}}), encoding="utf-8")
    store = PriceHistoryStore(tmp_path)
    _kept(store, "SHS", [["2026-12-23", "11.5"], ["2026-12-28", "10.7"]], fetched="2026-12-28T13:00:00+00:00")
    _kept(store, "PVS", [["2026-12-23", "20"], ["2026-12-28", "19"]], fetched="2026-12-28T13:00:00+00:00")  # its series was worked out again since
    floor = _floor({"SHS": {"2026-12-28": 10.7, "2026-12-30": 10.6}, "PVS": {"2026-12-28": 18, "2026-12-30": 18.5}})
    out, asked = _night(tmp_path, floor, limit=2, now=now)
    assert out["board"]["topped"] == 1 and out["board"]["reload"] == 1
    assert asked == ["FLOOR", "FLOOR", "PVS", "NEW"]  # the never fetched one gets its turn
    assert store.read("SHS")["closes"] == [["2026-12-23", "11.5"], ["2026-12-28", "10.7"], ["2026-12-30", "10.6"]]


def test_the_floor_is_asked_in_two_halves_that_leave_no_day_out(tmp_path):
    """712 tickers over 15 sessions are more rows than one answer holds (01/01/2027)."""
    _listing(tmp_path, ["AAA"])
    _kept(PriceHistoryStore(tmp_path), "AAA", [["2026-11-10", "9"], ["2026-11-24", "10"]])
    spans = []

    def get(url):
        first, last = url.split("date:gte:")[1].split("&")[0].split("~date:lte:")
        spans.append((first, last))
        return _floor({"AAA": {d: c for d, c in {"2026-11-10": 9, "2026-11-24": 10, "2026-11-26": 11}.items() if first <= d <= last}})
    out = sync_price_history(tmp_path, get=get, now=NOW, limit=0, sleep=lambda s: None)
    assert spans == [("2026-11-05", "2026-11-15"), ("2026-11-16", "2026-11-26")]
    assert out["board"] == {"to": "2026-11-26", "topped": 1, "reload": 0}
