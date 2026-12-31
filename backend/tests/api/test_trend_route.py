from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.trend import SnapshotStore
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path, clock, repo=True):
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock,
                     personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()) if repo else None, data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))


def test_trend_returns_the_latest_snapshot_or_none(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, clock), clock, "GET", "/internal/trend").json() == {"snapshot": None, "held": []}
    SnapshotStore(tmp_path / "trend").save({"session_date": "2026-10-23", "groups": []})
    assert call(client(tmp_path, clock), clock, "GET", "/internal/trend").json()["snapshot"]["session_date"] == "2026-10-23"


def test_trend_without_personal_store_is_unavailable(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, clock, repo=False), clock, "GET", "/internal/trend").status_code == 503


class FakeSource:
    def __init__(self):
        self.calls = []

    def board(self, symbols):
        self.calls.append(("board", tuple(symbols)))
        return [{"symbol": "FPT", "trading_date": "2026-10-30", "ref_price": 52700, "match_price": 53100}]

    def index_minutes(self, index):
        self.calls.append(("minutes", index))
        return []

    def get(self, url):
        self.calls.append(("get", url))
        raise RuntimeError("offline")

    def ohlcv(self, symbol, interval, start, end, index):
        self.calls.append(("ohlcv", symbol, interval, index))
        from datetime import datetime, timedelta, timezone
        return [{"time": datetime(2026, 10, 1, tzinfo=timezone(timedelta(hours=7))), "open": "1", "high": "2", "low": "1", "close": "2", "volume": 5}]


def test_board_and_chart_cover_the_watchlist_and_the_two_indices_only(tmp_path, monkeypatch):
    from investment_agent.api.routes import trend
    source = FakeSource()
    monkeypatch.setattr(trend, "_source", lambda: source)
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    clock = Clock()
    c = client(tmp_path, clock)
    board = call(c, clock, "GET", "/internal/trend/board").json()
    assert [r["symbol"] for r in board["rows"]] == ["DXY", "US10Y", "VN10Y", "GOLD", "USOIL", "BTC", "FPT"] and board["missing"] == ["VNINDEX", "VN30"]
    call(c, clock, "GET", "/internal/trend/board")
    assert [x for x in source.calls if x[0] == "board"] == [("board", ("FPT",))]  # cached between polls
    assert call(c, clock, "GET", "/internal/trend/chart/VNINDEX/1H").json()["bars"][0]["c"] == "2"
    assert ("ohlcv", "VNINDEX", "1H", True) in source.calls
    assert call(c, clock, "GET", "/internal/trend/chart/FPT/1D").json()["interval"] == "1D"
    weekly = call(c, clock, "GET", "/internal/trend/chart/FPT/1W").json()
    assert weekly["interval"] == "1W" and ("ohlcv", "FPT", "1W", False) not in source.calls  # built from the daily candles
    assert call(c, clock, "GET", "/internal/trend/chart/DXY/1M").json()["interval"] == "1M"
    assert call(c, clock, "GET", "/internal/trend/chart/FPT/1Y").status_code == 422
    assert call(c, clock, "GET", "/internal/trend/chart/DXY/1H").json()["reason"] == "Nguồn chỉ có giá ngày"
    assert call(c, clock, "GET", "/internal/trend/chart/ZZZ/1D").status_code == 404
    assert call(c, clock, "GET", "/internal/trend/chart/FPT/5m").status_code == 422


def test_outside_the_session_coins_stay_live_while_stocks_wait_five_minutes(tmp_path, monkeypatch):
    from investment_agent.api.routes import trend
    source = FakeSource()
    monkeypatch.setattr(trend, "_source", lambda: source)
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    clock = Clock(1_800_000_000 + 86_400)  # Saturday afternoon in Hà Nội
    c = client(tmp_path, clock)

    def counts():
        return sum(x[0] == "board" for x in source.calls), sum(x[0] == "get" for x in source.calls)
    call(c, clock, "GET", "/internal/trend/board")
    assert counts() == (1, 2)  # Bitcoin and gold
    clock.now += 20
    call(c, clock, "GET", "/internal/trend/board")
    assert counts() == (1, 4)
    clock.now += 300
    call(c, clock, "GET", "/internal/trend/board")
    assert counts() == (2, 6)


def test_price_alerts_are_listed_added_and_refused_for_unknown_tickers(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    clock = Clock()
    c = client(tmp_path, clock)
    empty = call(c, clock, "GET", "/internal/trend/alerts").json()
    assert empty == {"version": 0, "alerts": [], "telegram_ready": False}
    added = call(c, clock, "PUT", "/internal/trend/alerts", {"action": "add", "symbol": "VNINDEX", "op": "above", "price": "1800",
                                                             "expected_version": 0, "request_id": "p1"}).json()
    assert added["version"] == 1 and added["alerts"][0]["symbol"] == "VNINDEX"
    refused = call(c, clock, "PUT", "/internal/trend/alerts", {"action": "add", "symbol": "ZZZ", "op": "above", "price": "1",
                                                               "expected_version": 1, "request_id": "p2"})
    assert refused.status_code == 422 and refused.json()["code"] == "symbol_not_watched"
    stale = call(c, clock, "PUT", "/internal/trend/alerts", {"action": "remove", "id": added["alerts"][0]["id"], "expected_version": 0,
                                                             "request_id": "p3"})
    assert stale.status_code == 409


def test_chart_drawings_are_listed_added_and_refused_for_unknown_tickers(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    clock = Clock()
    c = client(tmp_path, clock)
    assert call(c, clock, "GET", "/internal/trend/drawings").json() == {"version": 0, "drawings": []}
    added = call(c, clock, "PUT", "/internal/trend/drawings", {"action": "add", "symbol": "FPT", "kind": "trend", "interval": "1D",
                                                               "points": [{"t": "2026-09-01", "p": "50"}, {"t": "2026-10-30", "p": "55.5"}],
                                                               "expected_version": 0, "request_id": "g1"}).json()
    assert added["version"] == 1 and added["drawings"][0]["points"][1] == {"t": "2026-10-30", "p": "55.5"}
    macro = call(c, clock, "PUT", "/internal/trend/drawings", {"action": "add", "symbol": "BTC", "kind": "hline", "price": "70000",
                                                               "expected_version": 1, "request_id": "g2"})
    assert macro.status_code == 200
    refused = call(c, clock, "PUT", "/internal/trend/drawings", {"action": "add", "symbol": "ZZZ", "kind": "hline", "price": "1",
                                                                 "expected_version": 2, "request_id": "g3"})
    assert refused.status_code == 422 and refused.json()["code"] == "symbol_not_watched"
    stale = call(c, clock, "PUT", "/internal/trend/drawings", {"action": "clear", "symbol": "FPT", "expected_version": 0, "request_id": "g4"})
    assert stale.status_code == 409


def test_chart_drawings_without_personal_store_are_unavailable(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, clock, repo=False), clock, "GET", "/internal/trend/drawings").status_code == 503


def test_channels_cover_the_trend_board_rows_on_weekly_daily_and_hourly_bars(tmp_path, monkeypatch):
    from investment_agent.api.routes import trend
    source = FakeSource()
    monkeypatch.setattr(trend, "_source", lambda: source)
    clock = Clock()
    c = client(tmp_path, clock)
    hpg = call(c, clock, "GET", "/internal/trend/channels/HPG/1W/5").json()
    assert hpg["symbol"] == "HPG" and hpg["basis"] == "ohlc" and hpg["frame"] == "W" and hpg["n"] == 5
    assert hpg["reason"] == "Chỉ có 1 nến tuần, cần ít nhất 35 nến để có MACD" and ("ohlcv", "HPG", "1D", False) in source.calls
    hourly = call(c, clock, "GET", "/internal/trend/channels/HPG/1H/4").json()
    assert hourly["frame"] == "H" and ("ohlcv", "HPG", "1H", False) in source.calls
    assert call(c, clock, "GET", "/internal/trend/channels/HPG/1D/12").json()["frame"] == "D"
    gold = call(c, clock, "GET", "/internal/trend/channels/GOLD/1W/5").json()
    assert gold["basis"] == "close" and gold["reason"] == "Chưa có số" and gold["note"] == "Gần đúng: PAXG, token bám giá vàng."
    assert call(c, clock, "GET", "/internal/trend/channels/DXY/1H/4").json()["reason"] == "Nguồn chỉ có giá ngày"
    assert call(c, clock, "GET", "/internal/trend/channels/ZZZ/1W/5").status_code == 404
    assert call(c, clock, "GET", "/internal/trend/channels/HPG/1W/0").status_code == 422
    assert call(c, clock, "GET", "/internal/trend/channels/HPG/1W/21").status_code == 422
    assert call(c, clock, "GET", "/internal/trend/channels/HPG/1D/61").status_code == 422
    assert call(c, clock, "GET", "/internal/trend/channels/HPG/1H/53").status_code == 422
    assert call(c, clock, "GET", "/internal/trend/channels/HPG/1M/5").status_code == 422


def test_weekly_channels_list_every_trend_board_row(tmp_path):
    clock = Clock()
    rows = call(client(tmp_path, clock), clock, "GET", "/internal/trend/channels").json()["rows"]
    assert rows[0] == {"id": "DXY", "label": "DXY", "group": "macro"} and {"id": "GOLD", "label": "Vàng", "group": "macro"} in rows \
        and {"id": "VNINDEX", "label": "VN-Index", "group": "index"} in rows


def test_the_turns_of_a_ticker_come_from_finished_daily_closes_with_the_levels_and_the_measured_record(tmp_path, monkeypatch):
    """Đỉnh, đáy tự động (DHE Bài 02, 27/12/2026)."""
    import json
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    closes = [100, 120, 105, 130, 115, 140, 122]

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": today - timedelta(days=len(closes) - i), "open": str(v), "high": str(v), "low": str(v), "close": str(v), "volume": 5} for i, v in enumerate(closes)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/swings/FPT").json()
    assert (out["reason"], out["state"], out["turn"]) == (None, "up", 0.1) and out["bar"] == (today - timedelta(days=1)).date().isoformat()
    assert [(p["kind"], p["price"]) for p in out["pivots"]][-2:] == [("low", "115"), ("high", "140")] and out["since"]
    assert out["below"] == {"price": "115.00", "state": "mixed"} and out["above"] is None and out["record"] is None
    kept = {"month": "2026-12", "rules": [{"id": "dow_up", "h": {"60": {"median": -0.005}}, "verdict": "none"}, {"id": "index_dow_up", "h": {}, "verdict": "none"}, {"id": "ell_dip_long", "h": {}, "verdict": "opposite"}]}
    (tmp_path / "rule-checks.json").write_text(json.dumps(kept), encoding="utf-8")
    assert call(c, clock, "GET", "/internal/trend/swings/FPT").json()["record"]["id"] == "dow_up"
    assert call(c, clock, "GET", "/internal/trend/swings/VNINDEX").json()["record"]["id"] == "index_dow_up"
    assert call(c, clock, "GET", "/internal/trend/swings/FPT").json()["falling"]["record"]["id"] == "ell_dip_long"
    assert call(c, clock, "GET", "/internal/trend/swings/VNINDEX").json()["falling"] is None  # measured on tickers only
    assert out["wave"] is None
    since = (today - timedelta(days=7)).date().isoformat()                                              # Elliott, Bài 24
    assert out["back"] == {"top": {"t": (today - timedelta(days=2)).date().isoformat(), "price": 140.0}, "off": 0.1286, "floor": 0.1, "sessions": 1, "from": since,
                           "past": [{"top": (today - timedelta(days=6)).date().isoformat(), "back": (today - timedelta(days=4)).date().isoformat(), "sessions": 2},
                                    {"top": (today - timedelta(days=4)).date().isoformat(), "back": (today - timedelta(days=2)).date().isoformat(), "sessions": 2}]}
    assert call(c, clock, "GET", "/internal/trend/swings/VNINDEX").json()["back"] is None               # measured on tickers only
    down, day = out["falling"], lambda back: (today - timedelta(days=back)).date().isoformat()
    assert [down[k] for k in ("start", "top", "low")] == [{"t": day(3), "price": 115.0}, {"t": day(2), "price": 140.0}, {"t": day(1), "price": 122.0}]
    assert (round(down["given"], 2), down["sessions"], down["rose"], down["confirm"], down["gone"], down["below200"], down["record"]) == (0.72, 1, 1, "134.20", False, None, None)
    closes = [150, 120, 135, 100, 125, 105, 118]
    later = client(tmp_path / "again", clock)
    (tmp_path / "again").mkdir()
    (tmp_path / "again" / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    wave = call(later, clock, "GET", "/internal/trend/swings/FPT").json()["wave"]
    assert (wave["state"], wave["top"], round(wave["given"], 2)) == ("waiting", {"t": (today - timedelta(days=3)).date().isoformat(), "price": 125.0}, 0.8)
    dip = call(later, clock, "GET", "/internal/trend/swings/FPT").json()["dip"]
    assert (dip["low"], round(dip["given"], 2), round(dip["gap"], 4), dip["sessions"]) == ({"t": (today - timedelta(days=2)).date().isoformat(), "price": 105.0}, 0.8, 0.0593, 0)
    assert call(later, clock, "GET", "/internal/trend/swings/FPT").json()["falling"] is None and out["dip"] is None and call(later, clock, "GET", "/internal/trend/swings/VNINDEX").json()["dip"] is None  # measured on tickers only
    assert call(later, clock, "GET", "/internal/trend/swings/VNINDEX").json()["wave"] is None
    assert call(c, clock, "GET", "/internal/trend/swings/ZZZ").status_code == 404 and call(c, clock, "GET", "/internal/trend/swings/DXY").status_code == 404


def test_a_candle_still_running_is_not_a_close():
    from datetime import datetime, timezone

    from investment_agent.api.routes.trend import finished_closes
    bars = [{"t": "2026-12-24", "c": "10"}, {"t": "2026-12-25", "c": "11"}]
    assert finished_closes(bars, datetime(2026, 12, 25, 6, tzinfo=timezone.utc)) == [("2026-12-24", "10")]   # 13:00 in Vietnam
    assert finished_closes(bars, datetime(2026, 12, 25, 8, 30, tzinfo=timezone.utc)) == [("2026-12-24", "10"), ("2026-12-25", "11")]


def test_the_averages_of_days_and_of_finished_weeks(tmp_path, monkeypatch):
    """Đường trung bình (DHE Bài 03, 27/12/2026)."""
    import json
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    days = [d for i in range(400, 0, -1) if (d := today - timedelta(days=i)).weekday() < 5]

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": d, "open": str(v), "high": str(v), "low": str(v), "close": str(v), "volume": 5} for v, d in enumerate(days, 100)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    (tmp_path / "rule-checks.json").write_text(json.dumps({"rules": [{"id": "week_up", "h": {}, "verdict": "none"}]}), encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/averages/FPT/1D").json()
    last = 99 + len(days)
    assert [(l["n"], l["now"], len(l["points"])) for l in out["lines"]] == [(n, last - (n - 1) / 2, len(days) - n + 1) for n in (20, 50, 200)]
    assert out["bar"] == days[-1].date().isoformat() and out["lines"][0]["points"][-1]["t"] == out["bar"] and out["cross"] is None
    assert out["lines"][0]["away"] == round(last / (last - 9.5) - 1, 4)
    week = call(c, clock, "GET", "/internal/trend/averages/FPT/1W").json()
    assert (week["state"], week["record"]["id"], [l["n"] for l in week["lines"]]) == ("up", "week_up", [6, 10])
    assert datetime.fromisoformat(week["bar"]).weekday() == 0 and week["since"] < week["bar"]
    assert call(c, clock, "GET", "/internal/trend/averages/VNINDEX/1W").json()["record"] is None
    assert call(c, clock, "GET", "/internal/trend/averages/FPT/1M").status_code == 422
    assert call(c, clock, "GET", "/internal/trend/averages/DXY/1D").status_code == 404 and call(c, clock, "GET", "/internal/trend/averages/ZZZ/1D").status_code == 404


def test_the_breaks_of_the_watched_tickers(tmp_path):
    """Phá đỉnh, thủng đáy (DHE Bài 04, 27/12/2026)."""
    import json
    from datetime import date, timedelta

    from investment_agent.market.price_history import PriceHistoryStore
    clock = Clock()
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    (tmp_path / "rule-checks.json").write_text(json.dumps({"rules": [{"id": "high_closed", "h": {}, "verdict": "yes"}]}), encoding="utf-8")
    levels = [100] * 5 + [120, 105] + [110] * 20 + [123]
    PriceHistoryStore(tmp_path).save("FPT", {"closes": [[(date(2026, 9, 1) + timedelta(days=i)).isoformat(), str(v)] for i, v in enumerate(levels)]})
    out = call(client(tmp_path, clock), clock, "GET", "/internal/trend/breaks").json()
    assert [(r["symbol"], r["kind"], r["how"], r["volume_ratio"]) for r in out["rows"]] == [("FPT", "high", "close", None)]
    assert out["records"]["high_closed"]["verdict"] == "yes" and out["records"]["low_closed"] is None and out["held"] == [] and out["checked"] == 1


def test_the_macd_case_of_a_ticker_by_day_and_week(tmp_path, monkeypatch):
    """Trạng thái MACD theo bài (DHE Bài 04, 27/12/2026)."""
    import json
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    days = [d for i in range(500, 0, -1) if (d := today - timedelta(days=i)).weekday() < 5]

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": d, "open": str(v), "high": str(v), "low": str(v), "close": str(v), "volume": 5} for d, v in ((d, round(20 * 1.004 ** i, 4)) for i, d in enumerate(days))]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    (tmp_path / "rule-checks.json").write_text(json.dumps({"split": "2021-07-01", "rules": [{"id": "macd_pos_up", "h": {}, "verdict": "none"}, {"id": "ell_macd_tired", "h": {}, "verdict": "yes"}, {"id": "macd_ambush", "h": {}, "verdict": "none"}]}), encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/macd/FPT").json()
    assert (out["day"]["case"], out["week"]["case"], out["record"]["id"], out["month_rising"], out["spell"]) == ("pos_up", "pos_up", "macd_pos_up", None, None)
    assert out["day"]["bar"] == days[-1].date().isoformat()
    assert out["ambush"]["id"] == "macd_ambush" and call(c, clock, "GET", "/internal/trend/macd/VNINDEX").json()["ambush"] is None
    assert out["split"] == "2021-07-01"                                  # from when the later of a rule's two periods is
    assert out["gold"] is None                                           # too few months for a monthly signal line
    assert out["tired"] is None                                          # a rise that never dips is not a rise of highs and lows
    import investment_agent.domain.elliott_macd as lesson
    monkeypatch.setattr(lesson, "tired_since", lambda closes: len(closes) - 3)
    told = call(c, clock, "GET", "/internal/trend/macd/FPT").json()["tired"]
    assert told == {"since": days[-3].date().isoformat(), "record": {"id": "ell_macd_tired", "h": {}, "verdict": "yes"}}
    assert call(c, clock, "GET", "/internal/trend/macd/VNINDEX").json()["tired"]["record"] is None      # measured on stocks alone
    import investment_agent.domain.elliott_frames as frames
    seen = []
    monkeypatch.setattr(frames, "gold_now", lambda closes, weeks, months: seen.append((len(closes), weeks[-1] < len(closes), months[-1] < len(closes))) or len(closes) - 2)
    assert call(c, clock, "GET", "/internal/trend/macd/FPT").json()["gold"] == {"on": days[-2].date().isoformat()}   # Elliott, Bài 15
    assert seen == [(len(days), True, True)]
    assert call(c, clock, "GET", "/internal/trend/macd/VNINDEX").json()["record"] is None and call(c, clock, "GET", "/internal/trend/macd/DXY").status_code == 404


def test_the_rsi_of_a_watched_ticker_by_day_week_and_month(tmp_path, monkeypatch):
    """RSI theo bài (DHE cao cấp, Bài 01, 28/12/2026)."""
    import json
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    days = [d for i in range(600, 0, -1) if (d := today - timedelta(days=i)).weekday() < 5]

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": d, "open": str(v), "high": str(v), "low": str(v), "close": str(v), "volume": 5} for d, v in ((d, 100 + i / 10 + i % 2) for i, d in enumerate(days))]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/rsi/FPT").json()
    assert (out["trend"], out["index"], out["bar"], out["close"]) == ("up", False, days[-1].date().isoformat(), 100 + (len(days) - 1) / 10 + (len(days) - 1) % 2)
    assert out["frames"]["day"]["zone"] == "both" and [x["level"] for x in out["frames"]["day"]["levels"]] == [20, 40, 60, 80]
    assert out["strength"].keys() == {"day", "week"} and out["strength"]["day"].keys() == {"rsi", "fast", "base", "side", "layers", "bar"}  # Elliott, Bài 22
    assert out["frames"]["month"]["rsi"] > 60 and out["hours"] is None  # no hourly candles stored yet
    bars = [{"t": 1_790_000_000 + 86400 * d + 3600 * h, "o": "50", "h": "50", "l": "50", "c": str(50 - d - h / 4), "v": 1} for d in range(20) for h in range(3)]
    (tmp_path / "hours").mkdir()
    (tmp_path / "hours" / "FPT.json").write_text(json.dumps({"symbol": "FPT", "bars": bars}), encoding="utf-8")
    assert call(c, clock, "GET", "/internal/trend/rsi/FPT").json()["hours"].keys() == {"rsi", "bar", "sessions", "since"}
    assert call(c, clock, "GET", "/internal/trend/rsi/VNINDEX").json()["index"] is True
    assert call(c, clock, "GET", "/internal/trend/rsi/DXY").status_code == 404 and call(c, clock, "GET", "/internal/trend/rsi/ZZZ").status_code == 404


def test_the_macd_and_rsi_pairs_of_a_watched_ticker_by_week_and_day(tmp_path, monkeypatch):
    """Phân kỳ MACD, RSI trên biểu đồ (28/12/2026)."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    path = [100.0]
    for n, to in ((200, 100), (30, 60), (40, 75), (60, 58), (8, 65)):
        start = path[-1]
        path += [round(start + (to - start) * k / n, 2) for k in range(1, n + 1)]
    days = [d for i in range(700, 0, -1) if (d := today - timedelta(days=i)).weekday() < 5][-len(path):]

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": d, "open": str(v), "high": str(v), "low": str(v), "close": str(v), "volume": 5} for d, v in zip(days, path)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/divergence/FPT/1W").json()
    assert out["macd"]["high"] is None and out["macd"]["low"]["confirm"]["price"] == "75.00" and out["macd"]["low"]["passed"] is None and out["index"] is False
    assert out["rsi"]["low"]["points"][1]["value"] > out["rsi"]["low"]["points"][0]["value"] + 2
    daily = call(c, clock, "GET", "/internal/trend/divergence/FPT/1D").json()
    assert daily["last"] == daily["bar"] and daily["macd"]["low"]["points"][0]["t"] == daily["macd"]["low"]["points"][0]["on"]
    assert out["bar"] == days[-1].date().isoformat() and out["last"] == (days[-1] - timedelta(days=days[-1].weekday())).date().isoformat()
    assert call(c, clock, "GET", "/internal/trend/divergence/DXY/1W").status_code == 404 and call(c, clock, "GET", "/internal/trend/divergence/FPT/1M").status_code == 422


def test_the_weekly_hinge_of_a_watched_ticker_is_read_on_finished_weeks(tmp_path, monkeypatch):
    """Nến bản lề tuần (DHE Bài 07, 27/12/2026)."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    monday = today - timedelta(days=today.weekday() + 7 * 15)
    ranges = [(101, 99, 100)] * 10 + [(106, 96, 104)] + [(105, 97, 100)] * 4   # fifteen finished weeks, one candle each

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": monday + timedelta(days=7 * k), "open": str(c), "high": str(h), "low": str(lo), "close": str(c), "volume": 5} for k, (h, lo, c) in enumerate(ranges)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/hinge/FPT").json()
    assert (out["hinge"]["state"], out["hinge"]["weeks"], out["hinge"]["high"], out["hinge"]["low"], out["close"], out["index"]) == ("inside", 4, 106.0, 96.0, 100.0, False)
    assert out["bar"] == (monday + timedelta(days=7 * 14)).date().isoformat()
    assert call(c, clock, "GET", "/internal/trend/hinge/ZZZ").status_code == 404 and call(c, clock, "GET", "/internal/trend/hinge/DXY").status_code == 404


def test_the_weekly_donchian_channel_is_read_on_finished_weeks(tmp_path, monkeypatch):
    """Kênh Donchian 20 tuần (DHE cao cấp, Bài 02, 28/12/2026)."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    monday = today - timedelta(days=today.weekday() + 7 * 21)
    ranges = [(106, 94, 100)] * 20 + [(112, 99, 110)]

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": monday + timedelta(days=7 * k), "open": str(c), "high": str(h), "low": str(lo), "close": str(c), "volume": 5} for k, (h, lo, c) in enumerate(ranges)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/donchian/FPT").json()
    got = out["channel"]
    assert (got["upper"], got["middle"], got["lower"], got["out"], got["size"], out["close"], out["index"]) == (112.0, 103.0, 94.0, "up", None, 110.0, False)
    assert out["bar"] == got["lines"]["upper"][-1]["t"] == (monday + timedelta(days=7 * 20)).date().isoformat()
    assert call(c, clock, "GET", "/internal/trend/donchian/ZZZ").status_code == 404


def test_the_weekly_donchian_channel_tells_the_break_by_finished_weeks(tmp_path, monkeypatch):
    """Khung Tuần của phần sau khi vượt cạnh (30/12/2026): the week's own open is its first session's, and its day is its Monday."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    rows = [[(100, 105, 95, 100), (100, 104, 96, 100.5)]] * 25 + [[(101, 104, 100, 103.5), (103.6, 107, 103, 106)], [(106, 107, 103, 105.5), (105.5, 106, 101, 104)]]
    monday = today - timedelta(days=today.weekday() + 7 * len(rows))

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": monday + timedelta(days=7 * k + j), "open": str(o), "high": str(h), "low": str(lo), "close": str(c), "volume": 5} for k, week in enumerate(rows) for j, (o, h, lo, c) in enumerate(week)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    out = call(client(tmp_path, clock), clock, "GET", "/internal/trend/donchian/FPT").json()
    week = lambda k: (monday + timedelta(days=7 * k)).date().isoformat()  # noqa: E731
    assert out["break"] == {"way": "up", "on": week(25), "ago": 1, "edge": 105.0, "level": 6, "body": "big", "back": week(26), "inside": True, "hot": False, "rsi": 100}
    assert (out["level"], out["middle"]) == ({"upper": 2, "lower": 8}, None)
    rows[-2:] = [[(100, 101, 99, 100), (100, 100, 98, 99.5)], [(99.5, 100, 98, 99)]]
    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    under = call(client(tmp_path / "other", clock), clock, "GET", "/internal/trend/donchian/FPT").json()
    assert under["middle"] == {"way": "down", "on": week(25), "ago": 1, "middle": 100.0, "upper": 105.0, "lower": 95.0}


def test_the_dip_is_read_on_finished_sessions(tmp_path, monkeypatch):
    """Nhịp chỉnh (DHE cao cấp, Bài 03, 28/12/2026)."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    closes = [50 + 0.5 * i for i in range(80)] + [86.0, 82.0, 79.0]

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": today - timedelta(days=len(closes) - k), "open": str(closes[max(0, k - 1)]), "high": str(max(closes[max(0, k - 1)], c) + 0.2), "low": str(min(closes[max(0, k - 1)], c) - 0.2),
                     "close": str(c), "volume": 5} for k, c in enumerate(closes)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/pullback/FPT").json()
    assert (out["bar"], out["index"], out["now"]["close"], out["now"]["dip"]["depth"], out["now"]["dip"]["end"]) == ((today - timedelta(days=1)).date().isoformat(), False, 79.0, "base", None)
    assert out["now"]["bounce"] is None
    assert (out["phase"]["side"], out["phase"]["macd"], out["phase"]["step"]) == ("down", "down", 1) and out["neck"] is None and "gaps" in out  # Ba đường đồng pha (Elliott, Bài 17)
    assert call(c, clock, "GET", "/internal/trend/pullback/ZZZ").status_code == 404


def test_the_hourly_lines_leave_out_the_hour_still_trading_and_key_their_points_as_the_chart_does(tmp_path, monkeypatch):
    """Khung 1 giờ (30/12/2026): Đường trung bình, Phân kỳ, Ba đường đồng pha."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    current = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(minute=0, second=0, microsecond=0)
    legs = [100, 110, 104, 110.5, 106]                        # two highs 6% over the low between, the later one reached more slowly
    closes = [90 + i / 10 for i in range(100)]
    for (a, b), n in zip(zip(legs, legs[1:]), (6, 8, 30, 8)):
        closes += [a + (b - a) * k / n for k in range(1, n + 1)]
    closes.append(300.0)                                      # the hour still trading

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": current - timedelta(hours=len(closes) - 1 - k), "open": str(c), "high": str(c + 0.1), "low": str(c - 0.1), "close": str(c), "volume": 5} for k, c in enumerate(closes)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    c = client(tmp_path, clock)
    bars = call(c, clock, "GET", "/internal/trend/chart/VNINDEX/1H").json()["bars"]
    last, stamp = bars[-2]["t"], (current - timedelta(hours=1)).replace(tzinfo=None).isoformat()
    lines = call(c, clock, "GET", "/internal/trend/averages/VNINDEX/1H").json()
    assert (lines["frame"], lines["bar"], lines["close"], [x["n"] for x in lines["lines"]]) == ("1H", stamp, 106.0, [20, 50, 200])
    assert lines["lines"][0]["points"][-1]["t"] == last and lines["lines"][2]["now"] is None and lines["state"] is None
    pairs = call(c, clock, "GET", "/internal/trend/divergence/VNINDEX/1H").json()
    high = pairs["macd"]["high"]
    assert (pairs["interval"], pairs["bar"], pairs["last"]) == ("1H", stamp, last)
    assert [p["price"] for p in high["points"]] == [110, 110.5] and high["confirm"]["price"] == "104.00"
    assert all(p["t"] in {b["t"] for b in bars} and p["value_t"] in {b["t"] for b in bars} and "T" in p["on"] for p in high["points"])
    phase = call(c, clock, "GET", "/internal/trend/hour-phase/VNINDEX").json()
    assert (phase["index"], phase["bar"], phase["phase"]["macd"]) == (True, stamp, "down")
    for path in ("averages/ZZZ/1H", "divergence/ZZZ/1H", "hour-phase/ZZZ"):
        assert call(c, clock, "GET", f"/internal/trend/{path}").status_code == 404


def test_the_steps_of_any_ticker_in_the_long_store(tmp_path):
    """Sáu bước trước khi mua (DHE Bài 09, 27/12/2026)."""
    from investment_agent.market.price_history import PriceHistoryStore
    PriceHistoryStore(tmp_path).save("HPG", {"closes": [["2026-12-24", "26"], ["2026-12-25", "27"]]})
    clock = Clock()
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/steps/HPG").json()
    assert (out["symbol"], out["steps"]["close"], out["steps"]["unknown"]) == ("HPG", 27.0, 2)
    assert call(c, clock, "GET", "/internal/trend/steps/ZZZ").json()["steps"] is None
    assert call(c, clock, "GET", "/internal/trend/steps/A-B").status_code == 422


def test_the_newest_high_a_ticker_fell_from_is_read_from_the_long_store(tmp_path):
    """Nhịp giảm từ đỉnh (DHE cao cấp, Bài 05, 28/12/2026)."""
    from datetime import date, timedelta

    from investment_agent.market.price_history import PriceHistoryStore
    levels = [*(100 + i / 5 for i in range(600)), 195, 190]
    PriceHistoryStore(tmp_path).save("HPG", {"closes": [[(date(2024, 1, 1) + timedelta(days=i)).isoformat(), str(v)] for i, v in enumerate(levels)]})
    clock = Clock()
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/top/HPG").json()
    assert (out["kept"], out["top"]["price"], out["top"]["low"], out["top"]["group"]) == (True, 219.8, 190.0, "80")
    assert call(c, clock, "GET", "/internal/trend/top/ZZZ").json() == {"symbol": "ZZZ", "kept": False, "top": None}
    assert call(c, clock, "GET", "/internal/trend/top/A-B").status_code == 422


def test_the_weekly_changes_are_read_for_the_watched_and_the_index(tmp_path):
    """Đọc biểu đồ cuối tuần (Elliott, Bài 24)."""
    from datetime import date, datetime, timedelta, timezone

    from investment_agent.market.price_history import PriceHistoryStore
    from investment_agent.market.series import SeriesStore
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).date()
    monday = today - timedelta(days=today.weekday() + 14)                                               # two weeks long over
    rows = [(monday + timedelta(days=i), v) for i, v in zip((0, 1, 2, 3, 4, 7, 8, 9, 10, 11), (100, 100, 100, 100, 100, 95, 92, 89, 88, 90))]
    for symbol in ("FPT", "HPG"):
        PriceHistoryStore(tmp_path).save(symbol, {"closes": [[d.isoformat(), str(v)] for d, v in rows]})
    (tmp_path / "market-symbols.txt").write_text("FPT\nVCB\n", encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/week").json()
    assert (out["week"], out["index"], out["checked"], out["missing"], out["held"]) == ((monday + timedelta(days=7)).isoformat(), None, 1, ["VCB"], [])
    assert [(r["symbol"], r["fell"]["floor"], r["change"]) for r in out["rows"]] == [("FPT", 0.1, -0.1)] and set(out["records"]) == {"week_up", "week_down", "high_closed", "low_closed"}
    SeriesStore(tmp_path / "trend-sources").replace("VNINDEX-1d", [(datetime(d.year, d.month, d.day), "1500") for d, _ in rows])
    index = call(c, clock, "GET", "/internal/trend/week").json()["index"]
    assert (index["symbol"], index["changed"]) == ("VNINDEX", False)


def test_the_flat_tickers_are_the_watched_ones(tmp_path):
    """Mã đang đi ngang (DHE Bài 09, 27/12/2026)."""
    from datetime import date, timedelta

    from investment_agent.market.price_history import PriceHistoryStore
    saw = [[(date(2026, 1, 1) + timedelta(days=i)).isoformat(), str(100 + i % 2)] for i in range(70)]
    for symbol in ("FPT", "HPG"):
        PriceHistoryStore(tmp_path).save(symbol, {"closes": saw})
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    clock = Clock()
    out = call(client(tmp_path, clock), clock, "GET", "/internal/trend/flat").json()
    assert [r["symbol"] for r in out["rows"]] == ["FPT"] and out["checked"] == 1 and out["held"] == []


def test_the_divergences_are_read_for_the_watched_only(tmp_path):
    """Mã có phân kỳ (28/12/2026)."""
    from investment_agent.market.price_history import PriceHistoryStore
    for symbol in ("FPT", "HPG"):
        PriceHistoryStore(tmp_path).save(symbol, {"closes": [["2026-12-24", "26"], ["2026-12-25", "27"]]})
    (tmp_path / "market-symbols.txt").write_text("FPT\nVCB\n", encoding="utf-8")
    clock = Clock()
    out = call(client(tmp_path, clock), clock, "GET", "/internal/trend/divergences").json()
    none = {"waiting": [], "passed": [], "older": []}
    assert out == {"date": "2026-12-25", "checked": 1, "missing": ["VCB"], "held": [], "hours": {"bar": None, "checked": 0, "missing": ["FPT", "VCB"]},
                   "kinds": {k: none for k in ("macd-week", "macd-day", "rsi-week", "rsi-day", "macd-hour", "rsi-hour")}}


def test_the_first_waves_are_read_for_the_watched_only(tmp_path):
    """Chờ vượt đỉnh sóng 1 (28/12/2026)."""
    from investment_agent.market.price_history import PriceHistoryStore
    closes = [[f"2026-12-{10 + i}", str(c)] for i, c in enumerate([150, 120, 135, 100, 125, 105, 118])]
    for symbol in ("FPT", "HPG"):
        PriceHistoryStore(tmp_path).save(symbol, {"closes": closes})
    (tmp_path / "market-symbols.txt").write_text("FPT\nVCB\n", encoding="utf-8")
    clock = Clock()
    out = call(client(tmp_path, clock), clock, "GET", "/internal/trend/waves").json()
    assert [r["symbol"] for r in out["waiting"]] == ["FPT"] and (out["passed"], out["missing"], out["held"]) == ([], ["VCB"], [])


def test_the_clear_rules_of_the_watched_show_a_new_price_and_a_new_check_at_once(tmp_path):
    """Mã theo dõi theo các quy tắc có kết quả rõ (27/12/2026). Until 31/12/2026 a board was kept for ten minutes whatever changed."""
    import json

    from investment_agent.market.price_history import PriceHistoryStore
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    clock = Clock()
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/clear-rules").json()
    assert (out["month"], out["missing"], out["held"], out["date"]) == (None, ["FPT"], [], None)
    PriceHistoryStore(tmp_path).save("FPT", {"closes": [["2026-12-30", "80"]]})
    (tmp_path / "rule-checks.json").write_text(json.dumps({"month": "2026-12", "rules": []}), encoding="utf-8")
    out = call(c, clock, "GET", "/internal/trend/clear-rules").json()
    assert (out["month"], out["date"], out["short"]) == ("2026-12", "2026-12-30", ["FPT"])


def test_the_clear_rules_of_one_ticker(tmp_path):
    clock = Clock()
    c = client(tmp_path, clock)
    assert call(c, clock, "GET", "/internal/trend/clear-rules/fpt").json() == {"reason": "no_checks"}
    assert call(c, clock, "GET", "/internal/trend/clear-rules/A-B").status_code == 422


def test_the_quiet_retests_read_candles_only_when_the_kept_ones_do_not_reach(tmp_path, monkeypatch):
    """Thử lại đáy (DHE Bài 08, 27/12/2026)."""
    from datetime import date, datetime, timedelta

    from investment_agent.api.routes import trend
    from investment_agent.market.price_history import PriceHistoryStore
    levels = [130.0] * 6 + [115.0, 100.0, 112.0, 120.0, 108.0, 98.0, 108.0]
    days = [date(2026, 9, 1) + timedelta(days=i) for i in range(len(levels))]
    asked = []

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            asked.append(symbol)
            return [{"time": datetime(d.year, d.month, d.day), "open": str(v), "high": str(v), "low": str(v), "close": str(v), "volume": 1000 if i < 9 else 100} for i, (d, v) in enumerate(zip(days, levels))]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    PriceHistoryStore(tmp_path).save("FPT", {"closes": [[d.isoformat(), str(v)] for d, v in zip(days, levels)]})
    clock = Clock()
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/retests").json()
    assert [(r["symbol"], r["state"]) for r in out["rows"]] == [("FPT", "waiting")] and out["held"] == []
    call(c, clock, "GET", "/internal/trend/retests")
    assert asked == ["FPT"]


def test_the_daily_donchian_channel_is_read_on_finished_sessions(tmp_path, monkeypatch):
    from datetime import datetime, timedelta, timezone
    from investment_agent.api.routes import trend
    vn = timezone(timedelta(hours=7))

    class Days(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):  # 300 days to 1/11/2026, each one higher
            return [{"time": datetime(2026, 11, 1, tzinfo=vn) - timedelta(days=299 - k), "open": 100 + k, "high": 101 + k, "low": 99 + k, "close": 100 + k, "volume": 5} for k in range(300)]
    monkeypatch.setattr(trend, "_source", lambda: Days())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    clock = Clock()
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/donchian/FPT?frame=1D").json()
    last = out["bar"]
    k = 299 - (datetime(2026, 11, 1).date() - datetime.fromisoformat(last).date()).days
    assert (out["frame"], out["channel"]["upper"], out["channel"]["lower"]) == ("1D", 101 + k, 99 + k - 19)
    assert out["channel"]["size"] is not None                       # 250 sessions are enough
    assert (out["level"], out["break"]) == ({"upper": 1, "lower": 1}, None)   # closes a point under the high never pass the edge
    week = call(c, clock, "GET", "/internal/trend/donchian/FPT").json()
    assert (week["frame"], week["level"]) == ("1W", {"upper": 1, "lower": 1})   # in weeks
    assert call(c, clock, "GET", "/internal/trend/donchian/FPT?frame=1M").status_code == 422


def test_the_daily_donchian_channel_tells_the_break_and_its_way_back(tmp_path, monkeypatch):
    """Sóng Elliott, Bài 14 (30/12/2026)."""
    from datetime import datetime, timedelta, timezone

    from investment_agent.api.routes import trend
    from investment_agent.market.live_board import VN
    clock = Clock()
    today = datetime.fromtimestamp(clock(), timezone.utc).astimezone(VN).replace(hour=0, minute=0, second=0, microsecond=0)
    rows = [(100, 105, 95, 100.5)] * 40 + [(101, 107, 100, 106), (106, 107, 101, 104)]

    class Source(FakeSource):
        def ohlcv(self, symbol, interval, start, end, index):
            return [{"time": today - timedelta(days=len(rows) - k), "open": str(o), "high": str(h), "low": str(lo), "close": str(c), "volume": 5} for k, (o, h, lo, c) in enumerate(rows)]
    monkeypatch.setattr(trend, "_source", lambda: Source())
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/donchian/FPT?frame=1D").json()
    day = lambda n: (today - timedelta(days=n)).date().isoformat()  # noqa: E731
    assert out["break"] == {"way": "up", "on": day(2), "ago": 1, "edge": 105.0, "level": 21, "body": "big", "back": day(1), "inside": True, "hot": None, "rsi": 100}   # it never fell before
    week = call(c, clock, "GET", "/internal/trend/donchian/FPT").json()
    assert (out["middle"], week["break"], week["middle"]) == (None, None, None)     # the close was over the middle line all along
    rows[-2:] = [(100, 101, 99, 99.5), (99, 100, 98, 99)]
    (tmp_path / "other").mkdir()
    (tmp_path / "other" / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c = client(tmp_path / "other", clock)
    under = call(c, clock, "GET", "/internal/trend/donchian/FPT?frame=1D").json()
    assert under["middle"] == {"way": "down", "on": day(2), "ago": 1, "middle": 100.0, "upper": 105.0, "lower": 95.0}
    assert call(c, clock, "GET", "/internal/trend/donchian/FPT").json()["middle"] is None    # six weeks are too few
    assert out["level"] == {"upper": 2, "lower": 23}


def test_the_seasons_of_any_ticker_in_the_long_store(tmp_path):
    """Mùa vụ của một mã (Elliott, Bài 21, 30/12/2026)."""
    from investment_agent.market.price_history import PriceHistoryStore
    PriceHistoryStore(tmp_path).save("HPG", {"closes": [["2026-09-30", "20"], ["2026-10-30", "22"]]})
    clock = Clock()
    c = client(tmp_path, clock)
    out = call(c, clock, "GET", "/internal/trend/seasons/hpg").json()
    october = out["seasons"]["months"][9]
    assert (out["symbol"], october["years"], october["up"], october["compared"]) == ("HPG", 1, 1, 0)
    assert call(c, clock, "GET", "/internal/trend/seasons/ZZZ").json()["seasons"] is None
    assert call(c, clock, "GET", "/internal/trend/seasons/A-B").status_code == 422
