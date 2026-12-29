import json
from datetime import date, datetime, timedelta, timezone

from investment_agent.market.calendar import TradingCalendar
from investment_agent.market.trend import FRAMES, SnapshotStore, build_cells, compare, load_board, run_trend

VN = timezone(timedelta(hours=7))
CAL = TradingCalendar(version="t", source="test", holidays=frozenset(), first=date(2016, 1, 1), last=date(2026, 12, 31))


def daily(n, end=date(2026, 10, 23), up=True):
    days = [d for d in CAL.sessions(end - timedelta(days=n * 2), end)][-n:]
    return [(datetime(d.year, d.month, d.day), 100.0 * (1.002 ** i if up else 0.998 ** i)) for i, d in enumerate(days)]  # accelerating rise


def hourly(n, end=date(2026, 10, 23)):
    out, day = [], end
    while len(out) < n:
        if CAL.is_session(day):
            out = [(datetime(day.year, day.month, day.day, h, tzinfo=VN), 0.0) for h in (9, 10, 11, 13, 14)] + out
        day -= timedelta(days=1)
    return [(t, 100.0 + i) for i, (t, _) in enumerate(out[-n:])]


def test_board_has_17_rows_in_three_groups():
    groups = load_board()
    assert [g["id"] for g in groups] == ["macro", "index", "stocks"] and sum(len(g["rows"]) for g in groups) == 17


def test_cells_cover_every_frame_and_explain_gaps():
    cells = build_cells(daily(1200), hourly(400), session_date=date(2026, 10, 23), hourly_supported=True)
    assert set(cells) == set(FRAMES) and cells["D1"]["macd"] == "up,>0" and cells["H1"]["rsi"] == 100
    assert cells["M"]["reason"] is None  # 1200 sessions are about 57 months
    short = build_cells(daily(200), [], session_date=date(2026, 10, 23), hourly_supported=True)
    assert short["M"]["reason"] == "Chưa đủ lịch sử" and short["H1"]["reason"] == "Chưa có dữ liệu"
    fred = build_cells(daily(1200), None, session_date=None, hourly_supported=False)
    assert fred["H4"]["reason"] == "Nguồn chỉ có giá ngày" and fred["D1"]["macd"] is not None


def test_a_vietnamese_row_needs_prices_of_the_session_itself():
    stale = build_cells(daily(1200, end=date(2026, 10, 22)), hourly(400, end=date(2026, 10, 22)), session_date=date(2026, 10, 23),
                        hourly_supported=True)
    assert stale["D1"]["reason"] == "Chưa có giá của phiên" and stale["H1"]["reason"] == "Chưa có giá của phiên"


def test_compare_marks_macd_and_rsi_zone_changes():
    cur = {"groups": [{"rows": [{"id": "FPT", "cells": {"D1": {"macd": "up,>0", "rsi": 72, "zone": "overbought", "reason": None}}}]}]}
    prev = {"session_date": "2026-10-22",
            "groups": [{"rows": [{"id": "FPT", "cells": {"D1": {"macd": "down,<0", "rsi": 65, "zone": "neutral", "reason": None}}}]}]}
    out = compare(cur, prev)
    c = out["groups"][0]["rows"][0]["cells"]["D1"]
    assert (c["macd_changed"], c["previous_macd"], c["rsi_changed"], c["previous_zone"]) == (True, "down,<0", True, "neutral")
    assert out["previous_date"] == "2026-10-22"
    first = compare(cur, None)["groups"][0]["rows"][0]["cells"]["D1"]
    assert first["macd_changed"] is False and compare(cur, None)["previous_date"] is None


def test_snapshot_store_saves_finds_the_previous_session_and_prunes(tmp_path):
    s = SnapshotStore(tmp_path / "trend")
    for d in ("2026-07-01", "2026-10-22", "2026-10-23"):
        s.save({"session_date": d, "groups": []})
    assert s.latest()["session_date"] == "2026-10-23" and s.before(date(2026, 10, 23))["session_date"] == "2026-10-22"
    s.prune(date(2026, 10, 23), keep_days=90)
    assert sorted(p.stem for p in (tmp_path / "trend").glob("*.json")) == ["2026-10-22", "2026-10-23"]


class FakeVn:
    def __init__(self):
        self.calls = []

    def fetch_closes(self, symbol, start, end, *, interval, index):
        self.calls.append((symbol, interval, start))
        return [(t, str(v)) for t, v in daily(1200, end=end)]

    def ohlcv_rows(self, symbol, interval, start, end, *, index):
        self.calls.append((symbol, f"rows {interval}", start))
        points = [(t.replace(tzinfo=None), v) for t, v in hourly(400, end=end)]
        if interval == "1D":
            points = list({t.date(): (datetime(t.year, t.month, t.day), v) for t, v in points}.values())
            return [{"time": t, "open": v, "high": v, "low": v - 4, "close": v, "volume": 1} for t, v in points]
        return [{"time": t, "open": v, "high": v, "low": v, "close": v, "volume": 1} for t, v in points]


def fake_get(url):
    if "coinbase" in url:
        if "BTC" in url:
            raise OSError("offline")
        g = int(url.split("granularity=")[1].split("&")[0])
        start = datetime.fromisoformat(url.split("start=")[1].split("&")[0].replace("Z", "+00:00"))
        return json.dumps([[int((start + timedelta(seconds=g * i)).timestamp()), 1, 2, 1, str(100 + i), 1] for i in range(300)])
    if "ecb.europa.eu" in url:
        return ecb_xml(daily(1200))
    return "observation_date,X\n" + "\n".join(f"{d.date()},{v}" for d, v in daily(1200))


def test_run_builds_saves_and_reports_source_errors(tmp_path):
    now = datetime(2026, 10, 23, 15, 35, tzinfo=VN)
    vn = FakeVn()
    result = run_trend(tmp_path, CAL, now=now, provider=vn, get=fake_get, pause=0, pace=0)
    assert result["status"] == "ok" and result["errors"] == {"BTC": "error:OSError"}
    snap = SnapshotStore(tmp_path / "trend").latest()
    rows = {r["id"]: r for g in snap["groups"] for r in g["rows"]}
    assert rows["FPT"]["cells"]["D1"]["macd"] == "up,>0" and rows["BTC"]["cells"]["D1"]["reason"] == "Lỗi nguồn"
    assert rows["FPT"]["cells"]["H1"]["rsi"] == 100 and rows["VNINDEX"]["cells"]["H4"]["macd"] == "up,>0"  # hourly candles of VNDirect
    assert rows["VN10Y"]["cells"]["M"]["reason"] == "Không có nguồn miễn phí hợp lệ" and rows["US10Y"]["cells"]["H1"]["reason"] == "Nguồn chỉ có giá ngày"
    assert ("FPT", "1D", date(2026, 10, 23) - timedelta(days=2920)) in vn.calls  # first run backfills the full window
    run_trend(tmp_path, CAL, now=datetime(2026, 10, 26, 15, 35, tzinfo=VN), provider=vn, get=fake_get, pause=0, pace=0)
    assert ("FPT", "1D", date(2026, 10, 26) - timedelta(days=60)) in vn.calls  # the next session only refreshes


def test_run_skips_outside_sessions_and_before_15_30(tmp_path):
    assert run_trend(tmp_path, CAL, now=datetime(2026, 10, 24, 16, tzinfo=VN), provider=FakeVn(), get=fake_get)["reason"] == "not_a_session"
    assert run_trend(tmp_path, CAL, now=datetime(2026, 10, 23, 15, 29, tzinfo=VN), provider=FakeVn(), get=fake_get)["reason"] == "before_close"


def test_cli_trend_run_prints_a_summary(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr("investment_agent.market.trend.time_module.sleep", lambda seconds: None)
    from investment_agent.cli import trend_run
    cal_path = tmp_path / "cal.json"
    cal_path.write_text(json.dumps({"version": "x", "source": "HOSE notice", "holidays": [], "first": "2016-01-01", "last": "2026-12-31"}),
                        encoding="utf-8")
    code = trend_run(tmp_path, cal_path, now=datetime(2026, 10, 23, 15, 35, tzinfo=VN), provider=FakeVn(), get=fake_get)
    assert code == 1 and '"BTC": "error:OSError"' in capsys.readouterr().out  # 1: a source failed, the board was still saved


def test_a_short_macd_history_is_explained_even_when_rsi_has_a_value():
    from investment_agent.market.trend import _cell
    c = _cell([100.0 * 1.01 ** i for i in range(20)])  # 20 bars: enough for RSI 14, not for MACD 12-26-9
    assert c["macd"] is None and c["rsi"] is not None and c["reason"] == "Chưa đủ lịch sử"


class FlakyVn(FakeVn):
    """Fails the first call for each symbol, as Vnstock did for MWG and FPT on the live trial."""
    def __init__(self):
        super().__init__()
        self.failed = set()

    def fetch_closes(self, symbol, start, end, *, interval, index):
        if symbol not in self.failed:
            self.failed.add(symbol)
            raise ConnectionError("transient")
        return super().fetch_closes(symbol, start, end, interval=interval, index=index)


def test_a_transient_source_error_is_retried_once(tmp_path):
    result = run_trend(tmp_path, CAL, now=datetime(2026, 10, 23, 15, 35, tzinfo=VN), provider=FlakyVn(), get=fake_get, pause=0, pace=0)
    assert "FPT" not in result["errors"] and result["errors"] == {"BTC": "error:OSError"}


def test_the_stock_group_follows_the_watchlist(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("MBB\nSIP\nNT2\n", encoding="utf-8")
    run_trend(tmp_path, CAL, now=datetime(2026, 10, 23, 15, 35, tzinfo=VN), provider=FakeVn(), get=fake_get, pause=0, pace=0)
    groups = {g["id"]: g for g in SnapshotStore(tmp_path / "trend").latest()["groups"]}
    assert [r["id"] for r in groups["stocks"]["rows"]] == ["MBB", "SIP", "NT2"]
    assert [r["id"] for r in groups["index"]["rows"]] == ["VNINDEX", "VN30"]  # indices and macro rows stay as configured


def test_a_later_run_the_same_day_does_not_refetch_fresh_vietnamese_series(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("MBB\n", encoding="utf-8")
    vn = FakeVn()
    now = datetime(2026, 10, 23, 15, 35, tzinfo=VN)
    run_trend(tmp_path, CAL, now=now, provider=vn, get=fake_get, pause=0, pace=0)
    first = len(vn.calls)
    run_trend(tmp_path, CAL, now=now + timedelta(hours=2), provider=vn, get=fake_get, pause=0, pace=0)
    assert len(vn.calls) == first  # every VN series already ends on today's session


def ecb_xml(points):
    """ECB reference-rate XML whose EUR/USD moves with the given series (other currencies fixed), newest first like the ECB."""
    days = "".join(f'<Cube time="{d.date()}"><Cube currency="USD" rate="{1 + v / 1000:.5f}"/><Cube currency="JPY" rate="170"/>'
                   f'<Cube currency="GBP" rate="0.87"/><Cube currency="CAD" rate="1.6"/><Cube currency="SEK" rate="11"/>'
                   f'<Cube currency="CHF" rate="0.93"/></Cube>' for d, v in reversed(points))
    return f"<gesmes:Envelope><Cube>{days}</Cube></gesmes:Envelope>"


def test_dxy_row_is_computed_from_ecb_in_its_own_series(tmp_path):
    from investment_agent.market.series import SeriesStore
    seen = []
    get = lambda url: seen.append(url) or fake_get(url)
    run_trend(tmp_path, CAL, now=datetime(2026, 10, 23, 15, 35, tzinfo=VN), provider=FakeVn(), get=get, pause=0, pace=0)
    rows = {r["id"]: r for g in SnapshotStore(tmp_path / "trend").latest()["groups"] for r in g["rows"]}
    assert rows["DXY"]["cells"]["D1"]["macd"] is not None and rows["DXY"]["cells"]["H4"]["reason"] == "Nguồn chỉ có giá ngày"
    assert "ECB" in rows["DXY"]["note"]
    stored = SeriesStore(tmp_path / "trend-sources").read("DXY-ecb-1d")
    assert len(stored) == 1200 and 50 < stored[-1][1] < 200  # a DXY level, kept apart from FRED's broad index history
    assert any(u.endswith("eurofxref-hist.xml") for u in seen)  # first run: the full history
    seen.clear()
    run_trend(tmp_path, CAL, now=datetime(2026, 10, 26, 15, 35, tzinfo=VN), provider=FakeVn(), get=get, pause=0, pace=0)
    assert any(u.endswith("eurofxref-hist-90d.xml") for u in seen) and not any(u.endswith("eurofxref-hist.xml") for u in seen)



class DailyOnlyVn(FakeVn):
    """Its hourly candles fail at once with a coded error, which no wait can cure."""
    def ohlcv_rows(self, symbol, interval, start, end, *, index):
        from investment_agent.market.providers.vndirect_market import DailyOnly
        raise DailyOnly("daily only")


def test_failing_hourly_candles_leave_the_daily_weekly_monthly_cells_and_do_not_wait(tmp_path, monkeypatch):
    waits = []
    monkeypatch.setattr("investment_agent.market.trend.time_module.sleep", waits.append)
    result = run_trend(tmp_path, CAL, now=datetime(2026, 10, 23, 15, 35, tzinfo=VN), provider=DailyOnlyVn(), get=fake_get, pause=65, pace=0)
    rows = {r["id"]: r for g in SnapshotStore(tmp_path / "trend").latest()["groups"] for r in g["rows"]}
    assert rows["FPT"]["cells"]["D1"]["macd"] == "up,>0" and rows["FPT"]["cells"]["H1"]["reason"] == "Lỗi nguồn"
    assert "FPT" not in result["errors"] and result["errors"]["FPT-1h"] == "error:DailyOnly"
    assert waits.count(65) <= 1  # only the offline BTC feed waits; coded, permanent errors do not


def test_a_coded_permanent_error_is_not_retried():
    from investment_agent.market.trend import _retry

    class Disabled(Exception):
        code = "VNSTOCK_RELEASE_DISABLED"
    calls = []

    def call():
        calls.append(1)
        raise Disabled("off")
    import pytest
    with pytest.raises(Disabled):
        _retry(call, 0)
    assert calls == [1]


def test_fundamentals_do_not_wait_on_a_permanent_error():
    from investment_agent.market.fundamentals import _with_retry

    class Disabled(Exception):
        code = "VNSTOCK_INPUT_SOURCE"
    waits = []
    import pytest
    with pytest.raises(Disabled):
        _with_retry(lambda: (_ for _ in ()).throw(Disabled("no source")), waits.append)
    assert waits == []
