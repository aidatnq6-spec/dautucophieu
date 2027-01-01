"""VN-Index khi bỏ nhóm Vingroup: reads every ticker's stored prices and share counts for domain.index_without. The 20:00 run adds
each new session to every ticker (price_history.top_up); the period ends on the newest session every ticker has been read for. In memory for an hour. Public data only."""

from __future__ import annotations

import time
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.index_without import index_without, price_on, start_day
from investment_agent.market.hose_joined import read_joined, since_joined
from investment_agent.market.price_history import PriceHistoryStore, read_to
from investment_agent.market.series import SeriesStore

from .cheap_moments import index_records

READ_WITHIN = timedelta(days=14)  # a ticker not read for longer is left out rather than holding everyone's end date back
_CACHE: dict = {}
TTL_SECONDS = 3600


def _cap(record: dict | None, day: date) -> tuple[Decimal | None, bool]:
    """(size on a quarter's last day, whether its share count is that very quarter's: an older one may miss a new issue)."""
    if not record:
        return None, True
    close = price_on([(date.fromisoformat(d), Decimal(c)) for d, c in record.get("closes", [])], day)
    due = f"{day.year}-Q{(day.month + 2) // 3}"
    quarter, shares = next(((q, f["shares"]) for q, f in sorted(record.get("quarters", {}).items(), reverse=True) if q <= due and f.get("shares")), (due, None))
    return (close * 1000 * Decimal(shares) if close is not None and shares else None), quarter == due


def vnindex_without(data_dir: Path, *, period: str, today: date) -> dict:
    data_dir = Path(data_dir)
    key = (str(data_dir), period, today)
    hit = _CACHE.get(key)
    if hit and time.monotonic() - hit[0] < TTL_SECONDS:
        return hit[1]
    store = PriceHistoryStore(data_dir)
    joined = read_joined(data_dir)  # a ticker counts from the day it joined HOSE (spec 2027-01-01)
    read = {p.stem: {**r, "closes": rows} for p in sorted(store.root.glob("*.json"))
            if (r := store.read(p.stem)) and r.get("fetched_at") and (rows := since_joined(r.get("closes") or [], joined.get(p.stem)))}
    index = [(t.date(), Decimal(str(v))) for t, v in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d")]
    fresh = {s: r for s, r in read.items() if read_to(r) >= today - READ_WITHIN}
    if not fresh or not index:
        return {"reason": "no_prices" if not fresh else "no_index"}
    until = min(read_to(r) for r in fresh.values())
    end = max((d for d, _ in index if d <= until), default=None)
    if end is None:
        return {"reason": "no_index"}
    start = start_day(end, period)
    a, b = price_on(index, start), price_on(index, end)
    records, floor = index_records(data_dir), (start - timedelta(days=40)).isoformat()
    caps = {s: _cap(records.get(s), start) for s in fresh}
    out = index_without({s: {"cap": caps[s][0], "prices": [(date.fromisoformat(d), Decimal(c)) for d, c in r["closes"] if d >= floor]} for s, r in fresh.items()},
                        start=start, end=end)
    out |= {"reason": None if out["all"] else "no_prices", "start": start.isoformat(), "end": end.isoformat(), "vnindex": str((b / a - 1).quantize(Decimal("0.0001"))) if a and b else None,
            "not_read": len(read) - len(fresh), "older_shares": sum(cap is not None and not exact for cap, exact in caps.values())}
    _CACHE[key] = (time.monotonic(), out)
    return out
