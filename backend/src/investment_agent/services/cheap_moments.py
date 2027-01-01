"""Rẻ như 2022, nhưng khác gì?: reads the stored VN-Index closes, its P/E and P/B, every ticker's quarters and adjusted prices, and hands them to
domain.cheap_moments. Kept in memory for an hour. Public data only."""

from __future__ import annotations

import time
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.cheap_moments import VIN, deep_falls, profit_change, shift, under_the_low
from investment_agent.market.hose_joined import read_joined
from investment_agent.market.index_history import IndexHistoryStore, compute_index
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.series import SeriesStore
from investment_agent.valuation.weekly import _latest_quarter_out

FROM = date(2013, 1, 1)  # the tickers' own prices and profits start here
_CACHE: dict = {}
TTL_SECONDS = 3600


def _series(store: SeriesStore, key: str) -> list[tuple[date, Decimal]]:
    return [(t.date(), Decimal(str(v))) for t, v in store.read(key) if v]


def _on(points: list[tuple[date, Decimal]], day: date) -> str | None:
    return next((format(v, "f") for d, v in reversed(points) if d <= day and (day - d).days <= 10), None)


def index_records(data_dir: Path) -> dict[str, dict]:
    store = IndexHistoryStore(Path(data_dir) / "index-history")
    return {p.stem: r for p in sorted(store.root.glob("*.json")) if (r := store.read(p.stem))}


def adjusted_prices(data_dir: Path) -> dict[str, list[tuple[date, Decimal]]]:
    store = PriceHistoryStore(data_dir)
    return {p.stem: [(date.fromisoformat(d), Decimal(c)) for d, c in r["closes"]] for p in sorted(store.root.glob("*.json")) if (r := store.read(p.stem)) and r["closes"]}


def _month_pe(records: dict[str, dict], months: set[str]) -> dict[str, dict]:
    """P/E at the end of each month asked for ("2022-11"), the whole market's and without the Vingroup tickers', both worked out the same way."""
    cut = {s: {"quarters": r.get("quarters", {}), "closes": [c for c in r.get("closes", []) if c[0][:7] in months]} for s, r in records.items()}
    every, rest = compute_index(cut), compute_index(cut, members=lambda s, day: s not in VIN)
    last = lambda out: {d.strftime("%Y-%m"): str(v["pe"]) for d, v in sorted(out.items())}  # noqa: E731
    a, b = last(every), last(rest)
    return {m: {"month": m, "all": a.get(m), "ex_vin": b.get(m)} for m in months}


def cheap_moments(data_dir: Path, *, today: date) -> dict:
    data_dir = Path(data_dir)
    key = (str(data_dir), today)
    hit = _CACHE.get(key)
    if hit and time.monotonic() - hit[0] < TTL_SECONDS:
        return hit[1]
    closes = [p for p in _series(SeriesStore(data_dir / "trend-sources"), "VNINDEX-1d") if p[0] >= FROM - timedelta(days=366)]
    if not closes:
        return {"rows": [], "under": None, "reason": "no_index"}
    values = SeriesStore(data_dir / "index-valuation")
    ratio = {k: sorted((dict(_series(values, f"VNINDEX-{k}-calc-1d")) | dict(_series(values, f"VNINDEX-{k}-1d"))).items()) for k in ("pe", "pb")}
    joined = read_joined(data_dir)  # today stands beside the past lows, so every row counts the same tickers (spec 2027-01-01)
    stored = index_records(data_dir)
    records = {s: r for s, r in stored.items() if s not in joined}
    quarters = {s: r.get("quarters", {}) for s, r in records.items()}
    out_now = _latest_quarter_out(today)
    falls = [f for f in deep_falls(closes) if f["date"] >= FROM]
    past = [f for f in falls if not f["open"]]
    last_day, last_close = closes[-1]
    high_day, high = max((p for p in closes if p[0] >= last_day - timedelta(days=365)), key=lambda p: p[1])
    points = [*past, {"high_date": high_day, "high": high, "date": last_day, "close": last_close, "open": True}]
    finished = (last_day.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")
    months = [finished if f["open"] else f["date"].strftime("%Y-%m") for f in points]
    pe = _month_pe(records, set(months))
    rows = []
    for f, month in zip(points, months):
        known = _latest_quarter_out(f["date"])
        change = lambda q: {"all": profit_change(quarters, q), "ex_vin": profit_change(quarters, q, skip=VIN)}  # noqa: E731
        rows.append({"now": f["open"], "date": f["date"].isoformat(), "close": format(f["close"], "f"), "high_date": f["high_date"].isoformat(),
                     "fall": str((f["close"] / f["high"] - 1).quantize(Decimal("0.0001"))), "pe": _on(ratio["pe"], f["date"]), "pb": _on(ratio["pb"], f["date"]), "month_pe": pe[month],
                     "quarter": known, "before": change(known), "after": change(shift(known, 4)) if shift(known, 4) <= out_now else None})
    under = under_the_low({s: v for s, v in adjusted_prices(data_dir).items() if s not in joined}, quarters, year=past[-1]["date"].year, then=rows[-2]["quarter"], now=out_now) if past else None
    out = {"rows": rows, "under": under, "reason": None, "joined_out": len(stored) - len(records)}
    _CACHE[key] = (time.monotonic(), out)
    return out
