"""Daily candles from VNDirect's public finfo API, in the shape the Vnstock adapter reads (market.equity(sym).ohlcv(...)).

Vnstock 6.0.0 (11/2026) dropped its free sources: every price source now needs the owner's own broker API key. VNDirect's
stock_prices carries the same adjusted prices the store already holds (adOpen…adClose, thousand đồng; checked against the stored
closes back to 2024, 13/11/2026) and vnmarket_prices the index levels; the statements already come from this API. Its robots.txt
answers 404, so nothing is disallowed. Volume is the matched (order-book) volume, as before.

Hourly candles (29/12/2026) come from its public chart (dchart-api, no robots.txt either) and only for the 1 giờ chart (chart=True): it holds about six
months, and the last candle of a day may lack the closing auction. Every other interval raises DailyOnly.
"""

import json
from datetime import datetime, timedelta, timezone
from typing import Callable

STOCK_URL = ("https://api-finfo.vndirect.com.vn/v4/stock_prices?sort=date&q=code:{symbol}~date:gte:{start}~date:lte:{end}&size=9999"
             "&fields=code,date,adOpen,adHigh,adLow,adClose,nmVolume")
INDEX_URL = ("https://api-finfo.vndirect.com.vn/v4/vnmarket_prices?sort=date&q=code:{symbol}~date:gte:{start}~date:lte:{end}&size=9999"
             "&fields=code,date,open,high,low,close,nmVolume")
HOURS_URL = "https://dchart-api.vndirect.com.vn/dchart/history?resolution=60&symbol={symbol}&from={start}&to={end}"
HANOI = timezone(timedelta(hours=7))
BROKEN = timedelta(days=15)  # between two sessions; Tết closes the exchange for less
SOURCE_ID = "vndirect:finfo"
CLOSE_URL = "https://api-finfo.vndirect.com.vn/v4/stock_prices?q=code:{symbol}~date:{day}&size=1&fields=code,date,close"


class DailyOnly(RuntimeError):
    code = "VNDIRECT_DAILY_ONLY"


def _default_get(url: str) -> str:
    import httpx
    response = httpx.get(url, timeout=30, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
    response.raise_for_status()
    return response.text


def _newest_run(rows: list[dict]) -> list[dict]:
    """The rows after the last hole: before its six months the source keeps single quarter ends, on the prices before later dividends."""
    cut = max((i for i in range(1, len(rows)) if rows[i]["time"] - rows[i - 1]["time"] > BROKEN), default=0)
    return rows[cut:]


class _Handle:
    def __init__(self, get: Callable[[str], str], symbol: str, index: bool):
        self._get, self._symbol, self._index = get, symbol.upper(), index

    def ohlcv(self, start: str, end: str, interval: str = "1D", chart: bool = False, **_ignored):
        import pandas as pd
        if interval == "1H" and chart:
            return self._hours(start, end)
        if interval != "1D":
            raise DailyOnly(f"VNDirect serves daily candles only, not {interval}")
        url = (INDEX_URL if self._index else STOCK_URL).format(symbol=self._symbol, start=start[:10], end=end[:10])
        rows = json.loads(self._get(url)).get("data", [])
        keys = ("open", "high", "low", "close") if self._index else ("adOpen", "adHigh", "adLow", "adClose")
        out = []
        for r in rows:
            if r.get("code", self._symbol).upper() != self._symbol or any(r.get(k) is None for k in keys):
                continue
            out.append({"time": pd.Timestamp(r["date"]), **{name: r[k] for name, k in zip(("open", "high", "low", "close"), keys)},
                        "volume": int(r.get("nmVolume") or 0)})
        frame = pd.DataFrame(out, columns=["time", "open", "high", "low", "close", "volume"])
        return frame.sort_values("time").reset_index(drop=True)


    def _hours(self, start: str, end: str):
        import pandas as pd
        first, last = (datetime.fromisoformat(d[:10]).replace(tzinfo=HANOI) for d in (start, end))
        got = json.loads(self._get(HOURS_URL.format(symbol=self._symbol, start=int(first.timestamp()), end=int((last + timedelta(days=1)).timestamp()))))
        rows = [{"time": pd.Timestamp(datetime.fromtimestamp(t, HANOI).replace(tzinfo=None)), "open": o, "high": h, "low": lo, "close": c, "volume": int(v or 0)}
                for t, o, h, lo, c, v in zip(*(got.get(k) or [] for k in "tohlcv")) if None not in (o, h, lo, c)]
        return pd.DataFrame(_newest_run(sorted(rows, key=lambda r: r["time"])), columns=["time", "open", "high", "low", "close", "volume"])


class VndirectMarket:
    source_id = SOURCE_ID

    def __init__(self, get: Callable[[str], str] | None = None):
        self._get = get or _default_get

    def equity(self, symbol: str) -> _Handle:
        return _Handle(self._get, symbol, index=False)

    def index(self, symbol: str) -> _Handle:
        return _Handle(self._get, symbol, index=True)


def unadjusted_close(symbol: str, day: str, get: Callable[[str], str] | None = None):
    """The close of one session as it traded (Sổ ESOP nhập tay, 13/12/2026), in đồng; none when the day had no session."""
    from decimal import Decimal
    rows = json.loads((get or _default_get)(CLOSE_URL.format(symbol=symbol.upper(), day=day))).get("data") or []
    row = next((r for r in rows if r.get("date") == day and r.get("close") is not None), None)
    return None if row is None else (Decimal(str(row["close"])) * 1000).quantize(Decimal(1))
