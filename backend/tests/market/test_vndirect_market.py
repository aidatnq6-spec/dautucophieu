import json
from datetime import date, datetime, timezone

import pytest

from investment_agent.market.providers.vndirect_market import DailyOnly, VndirectMarket
from investment_agent.market.providers.vnstock_adapter import VnstockProvider

NOW = datetime(2026, 11, 13, 9, tzinfo=timezone.utc)


def stock_rows():
    return {"data": [  # newest first, as VNDirect sends them
        {"code": "FPT", "date": "2026-11-13", "adOpen": 49.6, "adHigh": 50.3, "adLow": 49.4, "adClose": 50.1, "nmVolume": 14372200.0, "close": 50.1},
        {"code": "FPT", "date": "2026-11-12", "adOpen": 50.9, "adHigh": 51.0, "adLow": 49.5, "adClose": 49.55, "nmVolume": 17335200.0, "close": 49.55},
        {"code": "FPT", "date": "2026-11-11", "adOpen": 50.9, "adHigh": 50.9, "adLow": 50.9, "adClose": 50.9, "nmVolume": 0.0, "close": 50.9}]}


def index_rows():
    return {"data": [{"code": "VNINDEX", "date": "2026-11-13", "open": 1727.31, "high": 1737.36, "low": 1698.21, "close": 1734.93, "nmVolume": 453533975.0}]}


class Get:
    def __init__(self):
        self.urls = []

    def __call__(self, url):
        self.urls.append(url)
        return json.dumps(index_rows() if "vnmarket_prices" in url else stock_rows())


def test_stock_candles_are_the_adjusted_prices_oldest_first():
    get = Get()
    frame = VndirectMarket(get=get).equity("fpt").ohlcv(start="2026-11-11", end="2026-11-13", interval="1D", source="kbs", floating=None)
    assert list(frame.columns) == ["time", "open", "high", "low", "close", "volume"]
    assert [t.date().isoformat() for t in frame["time"]] == ["2026-11-11", "2026-11-12", "2026-11-13"]
    assert frame.iloc[-1]["close"] == 50.1 and frame.iloc[-1]["volume"] == 14372200
    assert "stock_prices" in get.urls[0] and "code:FPT~" in get.urls[0] and "date:gte:2026-11-11~date:lte:2026-11-13" in get.urls[0]


def test_index_candles_come_from_the_market_prices():
    get = Get()
    frame = VndirectMarket(get=get).index("VNINDEX").ohlcv(start="2026-11-13", end="2026-11-13", interval="1D")
    assert frame.iloc[0]["close"] == 1734.93 and "vnmarket_prices" in get.urls[0]


def test_only_daily_candles_are_served():
    with pytest.raises(DailyOnly) as err:
        VndirectMarket(get=Get()).equity("FPT").ohlcv(start="2026-11-13", end="2026-11-13", interval="1H")
    assert err.value.code == "VNDIRECT_DAILY_ONLY"


def test_the_provider_reads_prices_from_vndirect_by_default_and_skips_no_trade_days():
    p = VnstockProvider(market=VndirectMarket(get=Get()), fundamental=object(), clock=lambda: NOW)
    bars = p.fetch_prices("FPT", date(2026, 11, 11), date(2026, 11, 13))
    assert [b.session_date.isoformat() for b in bars] == ["2026-11-12", "2026-11-13"]  # 11/11 had no matched volume
    assert bars[-1].close == 50100 and bars[-1].price_basis == "adjusted" and bars[-1].source_id == "vndirect:finfo"
    index = p.fetch_index("VNINDEX", date(2026, 11, 13), date(2026, 11, 13))
    assert str(index[0].close) == "1734.93" and index[0].source_id == "vndirect:finfo"


def test_the_unadjusted_close_of_one_day_in_dong_for_the_esop_book():
    """Sổ ESOP nhập tay (13/12/2026): the price on the issue day as it traded (close, thousand đồng), not the adjusted one."""
    from decimal import Decimal
    from investment_agent.market.providers.vndirect_market import unadjusted_close
    seen = []

    def get(url):
        seen.append(url)
        return '{"data":[{"date":"2024-06-03","code":"FPT","adClose":87.823,"close":136.9}]}'
    assert unadjusted_close("fpt", "2024-06-03", get=get) == Decimal("136900")
    assert "code:FPT~date:2024-06-03" in seen[0] and "close" in seen[0]
    assert unadjusted_close("FPT", "2024-06-01", get=lambda url: '{"data":[]}') is None  # no session that day: none, never the nearest one


def _hours(*days, hours=(9, 10, 11, 13, 14)):
    from investment_agent.market.live_board import VN
    t = [int(datetime.fromisoformat(d).replace(hour=h, tzinfo=VN).timestamp()) for d in days for h in hours]
    n = range(len(t))
    return json.dumps({"s": "ok", "t": t, "o": [10.0 + i for i in n], "h": [10.5 + i for i in n], "l": [9.5 + i for i in n], "c": [10.2 + i for i in n], "v": [100 + i for i in n]})


def test_the_chart_reads_hourly_candles_in_hanoi_time():
    urls = []
    market = VndirectMarket(get=lambda url: urls.append(url) or _hours("2026-11-12", "2026-11-13"))
    frame = market.equity("fpt").ohlcv(start="2026-01-01", end="2026-11-13", interval="1H", chart=True)
    assert "resolution=60&symbol=FPT&" in urls[0]
    assert len(frame) == 10 and frame.iloc[0]["time"].isoformat() == "2026-11-12T09:00:00" and frame.iloc[-1]["time"].hour == 14
    assert (frame.iloc[0]["open"], frame.iloc[0]["high"], frame.iloc[0]["low"], frame.iloc[0]["close"], frame.iloc[0]["volume"]) == (10.0, 10.5, 9.5, 10.2, 100)


def test_only_the_newest_unbroken_run_of_hourly_sessions_is_kept():
    # VNDirect holds about six months, and single quarter ends before them, still on the prices before dividends
    market = VndirectMarket(get=lambda url: _hours("2025-12-31", "2026-03-31", "2026-06-29", "2026-07-10"))
    days = {t.date().isoformat() for t in market.index("VNINDEX").ohlcv(start="2026-01-01", end="2026-07-10", interval="1H", chart=True)["time"]}
    assert days == {"2026-06-29", "2026-07-10"}
    empty = VndirectMarket(get=lambda url: '{"t":[],"s":"no_data"}').equity("FPT").ohlcv(start="2026-01-01", end="2026-07-10", interval="1H", chart=True)
    assert len(empty) == 0


def test_the_provider_asks_for_hourly_candles_for_the_chart_only():
    p = VnstockProvider(market=VndirectMarket(get=lambda url: _hours("2026-11-13")), fundamental=object(), clock=lambda: NOW)
    rows = p.ohlcv_rows("FPT", "1H", date(2026, 11, 1), date(2026, 11, 13), index=False)
    assert len(rows) == 5 and rows[0]["time"] == datetime(2026, 11, 13, 9)
    with pytest.raises(DailyOnly):  # the Xu hướng table: its stored hours stop at 10/11/2026, on another price scale
        p.fetch_closes("FPT", date(2026, 11, 1), date(2026, 11, 13), interval="1H", index=False)
