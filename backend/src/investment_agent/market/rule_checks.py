"""Kiểm chứng quy tắc kỹ thuật, once a month (spec 2026-12-27): VNDirect's daily candles of VN100 since 2016 are read, domain.rule_checks
counts what followed each rule, and only the results are kept in data/rule-checks.json. Under 80% of the tickers read keeps the last
results. Public data only."""

from __future__ import annotations

import json
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from investment_agent.domain.rule_checks import SPLIT, check_rules, strategies

from .leading import error_name, with_retries
from .sector_closes import read_sector_closes
from .series import SeriesStore
from .watchlist import load_groups

URL = ("https://api-finfo.vndirect.com.vn/v4/stock_prices?q=code:{symbol}~date:gte:2016-01-01&size=5000&sort=date"
       "&fields=date,adOpen,adClose,adHigh,adLow,nmVolume,nmValue")
FILE = "rule-checks.json"
INDEX_FROM, RECENT = date(2009, 1, 1), date(2016, 1, 1)
AT_ONCE, KEEP_SHARE = 4, 0.8
BANKS = "Ngân hàng"
VN = ZoneInfo("Asia/Ho_Chi_Minh")


def read_rule_checks(data_dir: Path) -> dict | None:
    path = Path(data_dir) / FILE
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    except ValueError:
        return None


def _candles(raw: str) -> dict:
    """Sessions with a price and matched trades, oldest first."""
    rows = sorted((r for r in json.loads(raw)["data"] if r.get("adClose") and r.get("adHigh") and r.get("adLow") and r.get("nmVolume")), key=lambda r: r["date"])
    if not rows:
        raise ValueError("no candles")
    opens = {"open": [float(r["adOpen"]) for r in rows]} if all(r.get("adOpen") for r in rows) else {}  # one missing: the rules that need opens are not told
    return opens | {"days": [r["date"] for r in rows], "close": [float(r["adClose"]) for r in rows], "high": [float(r["adHigh"]) for r in rows], "low": [float(r["adLow"]) for r in rows],
            "volume": [float(r["nmVolume"]) for r in rows], "value": [float(r.get("nmValue") or 0) for r in rows]}


def sync_rule_checks(data_dir: Path, *, get, now: datetime, sleep) -> dict:
    data_dir, month = Path(data_dir), now.astimezone(VN).strftime("%Y-%m")
    if (read_rule_checks(data_dir) or {}).get("month") == month:
        return {"status": "kept", "month": month}
    symbols, as_of = load_groups(data_dir, "VN100")
    if not symbols:
        return {"status": "error", "reason": "no_group"}
    whole_index = [(t.date(), v) for t, v in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d")]
    index = [(d, v) for d, v in whole_index if d >= INDEX_FROM]
    if not index:
        return {"status": "error", "reason": "no_index"}
    get = with_retries(get, sleep)

    def one(symbol):
        try:
            return symbol, _candles(get(URL.format(symbol=symbol))), None
        except Exception as exc:  # noqa: BLE001 - counted; the other tickers still are
            return symbol, None, error_name(exc)

    with ThreadPoolExecutor(AT_ONCE) as pool:
        read = list(pool.map(one, symbols))
    stocks, failed = {s: b for s, b, _ in read if b}, dict(Counter(e for _, _, e in read if e))
    if len(stocks) < KEEP_SHARE * len(symbols):
        return {"status": "error", "reason": "tickers", "month": month, "tickers": len(stocks), "failed": failed}
    closes, sectors = read_sector_closes(data_dir)
    rules = check_rules(stocks, [(d.isoformat(), float(v)) for d, v in index], whole={s: {d: float(c) for d, c in rows} for s, rows in closes.items()},
                        banks={s for s, name in sectors.items() if name == BANKS})
    out = {"month": month, "computed_at": now.astimezone(timezone.utc).isoformat(), "tickers": len(stocks), "missing": len(symbols) - len(stocks), "group_as_of": as_of,
           "from": min(b["days"][0] for b in stocks.values()), "to": max(b["days"][-1] for b in stocks.values()),
           "index_from": index[0][0].isoformat(), "index_to": index[-1][0].isoformat(), "split": SPLIT, "rules": rules, "strategies": strategies(whole_index, INDEX_FROM),
           "recent_from": RECENT.isoformat(), "recent": strategies(whole_index, RECENT)}
    path = data_dir / FILE
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    return {"status": "ok", "month": month, "tickers": len(stocks), "failed": failed}
