from datetime import datetime, timedelta, timezone

from investment_agent.market.live_board import ChartStore, build_board, chart, in_session, regroup

UTC = timezone.utc
VN = timezone(timedelta(hours=7))
NOW = datetime(2026, 10, 30, 3, 30, tzinfo=UTC)  # 10:30 in Hà Nội, a Friday


def test_session_hours_are_weekday_mornings_and_afternoons_in_vietnam_time():
    assert in_session(NOW) is True
    assert in_session(datetime(2026, 10, 30, 9, 0, tzinfo=UTC)) is False   # 16:00
    assert in_session(datetime(2026, 10, 31, 3, 30, tzinfo=UTC)) is False  # Saturday


def test_board_turns_dong_into_thousands_and_reads_indices_from_minute_bars():
    def board(symbols):
        assert symbols == ["ACB", "FPT", "VCB"]
        return [{"symbol": "FPT", "trading_date": "2026-10-30", "ref_price": 52700, "match_price": 53100, "ceiling": 56300, "floor": 49100,
                 "highest": 53300, "lowest": 52600, "accumulated_volume": 5661600},
                {"symbol": "ACB", "trading_date": "2026-10-30", "ref_price": 21300, "match_price": 0, "ceiling": 22700, "floor": 19900,
                 "highest": 0, "lowest": 0, "accumulated_volume": 0}]

    def minutes(index):
        return [(datetime(2026, 10, 29, 14, 45, tzinfo=VN), "1755.61"), (datetime(2026, 10, 30, 9, 15, tzinfo=VN), "1750.00"),
                (datetime(2026, 10, 30, 10, 29, tzinfo=VN), "1741.62")] if index == "VNINDEX" else []

    out = build_board(["ACB", "FPT", "VCB"], board=board, index_minutes=minutes, now=NOW)
    rows = {r["symbol"]: r for r in out["rows"]}
    assert rows["VNINDEX"] == {"symbol": "VNINDEX", "kind": "index", "price": "1741.62", "ref": "1755.61", "change": "-13.99",
                               "change_pct": "-0.0080", "ceiling": None, "floor": None, "high": None, "low": None, "volume": None,
                               "time": "2026-10-30T10:29:00+07:00"}
    assert rows["FPT"]["price"] == "53.1" and rows["FPT"]["ref"] == "52.7" and rows["FPT"]["change"] == "0.4" and rows["FPT"]["change_pct"] == "0.0076"
    assert rows["FPT"]["ceiling"] == "56.3" and rows["FPT"]["volume"] == 5661600
    assert rows["ACB"]["price"] is None and rows["ACB"]["change"] is None  # not traded yet: no price is made up from the reference
    assert "VCB" not in rows and "VN30" not in rows
    assert out["missing"] == ["VN30", "VCB"] and out["session_open"] is True and [r["symbol"] for r in out["rows"]] == ["VNINDEX", "ACB", "FPT"]


def test_a_failing_board_keeps_the_indices_and_says_so():
    def broken(symbols):
        raise RuntimeError("down")
    out = build_board(["FPT"], board=broken, index_minutes=lambda i: [], now=NOW)
    assert out["rows"] == [] and out["errors"] == ["Không đọc được bảng giá cổ phiếu (nguồn lỗi)"]


def _bars(n, start=datetime(2026, 1, 1, tzinfo=VN)):
    return [{"time": start + timedelta(days=i), "open": "10", "high": "20", "low": "9", "close": str(10 + i % 5), "volume": 100 + i} for i in range(n)]


def test_chart_bars_come_with_macd_and_rsi_and_are_cached_by_interval(tmp_path):
    calls = []

    def fetch(symbol, interval, start, end, index):
        calls.append((symbol, interval, index))
        return _bars(40) + [{"time": datetime(2026, 3, 1, tzinfo=VN), "open": "10", "high": "9", "low": "8", "close": "10", "volume": 1}]
    store = ChartStore(tmp_path)
    out = chart(store, "FPT", "1D", fetch=fetch, now=NOW, index=False)
    assert out["bars"][0] == {"t": "2026-01-01", "o": "10", "h": "20", "l": "9", "c": "10", "v": 100}
    assert out["macd"][-1]["t"] == "2026-02-09" and set(out["macd"][-1]) == {"t", "macd", "signal", "hist"} and len(out["macd"]) == 40 - 33
    assert out["rsi"][0]["t"] == "2026-01-15" and 0 <= out["rsi"][0]["v"] <= 100
    assert "ma" not in out["rsi"][0] and {"t", "v", "ma"} <= set(out["rsi"][-1])  # MA9 of the RSI (Elliott, Bài 22)
    chart(store, "FPT", "1D", fetch=fetch, now=NOW + timedelta(minutes=5), index=False)
    assert calls == [("FPT", "1D", False)]
    hourly = chart(store, "FPT", "1H", fetch=lambda *a: _bars(3, datetime(2026, 10, 30, 9, tzinfo=VN)), now=NOW, index=False)
    assert hourly["bars"][0]["t"] == int(datetime(2026, 10, 30, 9, tzinfo=UTC).timestamp())  # Vietnam wall clock on the chart axis


def test_chart_keeps_the_saved_bars_when_the_source_fails(tmp_path):
    store = ChartStore(tmp_path)
    chart(store, "FPT", "1D", fetch=lambda *a: _bars(5), now=NOW, index=False)

    def broken(*a):
        raise RuntimeError("down")
    later = chart(store, "FPT", "1D", fetch=broken, now=NOW + timedelta(days=1), index=False)
    assert later["stale"] is True and len(later["bars"]) == 5
    assert chart(ChartStore(tmp_path / "e"), "FPT", "1D", fetch=broken, now=NOW, index=False)["reason"] == "Không đọc được dữ liệu nến (nguồn lỗi)"


def test_price_alert_check_does_nothing_outside_the_session(tmp_path, capsys):
    import json
    from investment_agent.cli import price_alerts_cli
    assert price_alerts_cli(tmp_path, now=datetime(2026, 10, 31, 3, 30, tzinfo=UTC)) == 0  # Saturday
    assert json.loads(capsys.readouterr().out) == {"status": "skipped", "reason": "outside_session"}


def test_weekly_and_monthly_candles_are_built_from_the_daily_ones():
    days = [("2026-09-29", "10", "12", "9", "11", 100), ("2026-09-30", "11", "15", "10", "14", 200),  # Tue, Wed
            ("2026-10-01", "14", "14", "8", "9", 300), ("2026-10-05", "9", "10", "7", "10", 400)]  # Thu; next Monday
    daily = {"symbol": "FPT", "interval": "1D", "bars": [{"t": t, "o": o, "h": h, "l": lo, "c": c, "v": v} for t, o, h, lo, c, v in days],
             "macd": [], "rsi": [], "fetched_at": "x", "stale": False, "reason": None, "unit": "nghìn đồng"}
    weekly = regroup(daily, "1W")
    assert weekly["interval"] == "1W" and weekly["fetched_at"] == "x" and weekly["unit"] == "nghìn đồng"
    assert weekly["bars"] == [{"t": "2026-09-28", "o": "10", "h": "15", "l": "8", "c": "9", "v": 600},  # keyed by the week's Monday
                              {"t": "2026-10-05", "o": "9", "h": "10", "l": "7", "c": "10", "v": 400}]
    assert regroup(daily, "1M")["bars"] == [{"t": "2026-09-01", "o": "10", "h": "15", "l": "9", "c": "14", "v": 300},
                                            {"t": "2026-10-01", "o": "14", "h": "14", "l": "7", "c": "10", "v": 700}]
    many = {**daily, "bars": [{"t": (datetime(2025, 1, 6) + timedelta(days=7 * i)).date().isoformat(), "o": "10", "h": "20", "l": "9",
                               "c": str(10 + i % 5), "v": 1} for i in range(40)]}
    assert len(regroup(many, "1W")["macd"]) == 40 - 33 and regroup(many, "1W")["rsi"]  # indicators on the weekly closes


def test_regrouping_a_close_line_keeps_the_last_close_and_a_reason_passes_through():
    line = {"symbol": "DXY", "interval": "1D", "style": "line", "bars": [{"t": "2026-09-29", "c": "99.1"}, {"t": "2026-09-30", "c": "99.4"}],
            "macd": [], "rsi": [], "reason": None, "as_of": "2026-09-30"}
    assert regroup(line, "1M")["bars"] == [{"t": "2026-09-01", "c": "99.4"}] and regroup(line, "1M")["style"] == "line"
    missing = {**line, "bars": [], "reason": "Chưa có số"}
    assert regroup(missing, "1W") == {**missing, "interval": "1W"}


def test_two_saves_at_once_do_not_share_a_temporary_file(tmp_path, monkeypatch):
    # Two requests for the same candles (the chart and Đáy nhịp, two tabs, a dev double render) wrote one MWG-1D.tmp: the second
    # rename found it gone and the page said "nguồn lỗi" though the candles had been read (e2e trend.spec, 27/11/2026)
    import investment_agent.market.live_board as lb
    seen = []
    real = lb.os.replace
    monkeypatch.setattr(lb.os, "replace", lambda src, dst: seen.append(str(src)) or real(src, dst))
    store = ChartStore(tmp_path)
    store.save("MWG", "1D", {"bars": []})
    store.save("MWG", "1D", {"bars": [1]})
    assert len(set(seen)) == 2 and store.read("MWG", "1D") == {"bars": [1]}
    assert not list((tmp_path / "chart").glob("*.tmp*"))  # nothing left behind


def test_candles_read_from_the_source_are_shown_even_when_saving_them_fails(tmp_path, monkeypatch):
    store = ChartStore(tmp_path)

    def cannot_save(*a):
        raise OSError("disk full")
    monkeypatch.setattr(store, "save", cannot_save)
    out = chart(store, "FPT", "1D", fetch=lambda *a: _bars(5), now=NOW, index=False)
    assert out["reason"] is None and len(out["bars"]) == 5 and out["stale"] is False


def test_hourly_sessions_that_do_not_lie_in_their_daily_candle_are_dropped_and_named(tmp_path):
    def hours(day, price):
        return [{"time": datetime(2026, 10, day, h), "open": price, "high": price + 1, "low": price - 1, "close": price, "volume": 5} for h in (9, 10)]

    def fetch(symbol, interval, start, end, index):
        if interval == "1D":  # adjusted since: 28/10 traded at 25; 27/10 has no daily candle; today's is not final
            return [{"time": datetime(2026, 10, d), "open": 20, "high": 21, "low": 19, "close": 20, "volume": 9} for d in (28, 29, 30)]
        return hours(27, 20) + hours(28, 25) + hours(29, 20) + hours(30, 23)
    out = chart(ChartStore(tmp_path), "FPT", "1H", fetch=fetch, now=NOW, index=False)
    assert [datetime.fromtimestamp(b["t"], UTC).day for b in out["bars"]] == [29, 29, 30, 30]
    assert out["dropped"] == ["2026-10-27", "2026-10-28"] and out["stale"] is False
    again = chart(ChartStore(tmp_path), "FPT", "1H", fetch=None, now=NOW, index=False)
    assert again["dropped"] == out["dropped"]                        # kept with the saved candles


def test_hourly_candles_that_cannot_be_checked_are_not_shown_as_new(tmp_path):
    def fetch(symbol, interval, *rest):
        if interval == "1D":
            raise RuntimeError("down")
        return _bars(2, datetime(2026, 10, 28, 9, tzinfo=VN))
    out = chart(ChartStore(tmp_path), "FPT", "1H", fetch=fetch, now=NOW, index=False)
    assert out["bars"] == [] and "nguồn lỗi" in out["reason"]


def test_an_index_is_not_checked_as_no_dividend_changes_its_prices(tmp_path):
    asked = []
    out = chart(ChartStore(tmp_path), "VNINDEX", "1H", fetch=lambda s, interval, *rest: asked.append(interval) or _bars(2, datetime(2026, 10, 28, 9, tzinfo=VN)), now=NOW, index=True)
    assert asked == ["1H"] and len(out["bars"]) == 2 and out["dropped"] == []
