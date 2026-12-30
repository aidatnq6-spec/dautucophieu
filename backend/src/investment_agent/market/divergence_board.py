"""Mã có phân kỳ của danh sách theo dõi: MACD, RSI theo tuần, ngày (kho giá dài hạn) và 1 giờ (kho nến giờ); spec 2026-12-28-ma-co-phan-ky-design.md. Read only."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, timedelta
from pathlib import Path

from investment_agent.domain.macd_divergence import HOUR_TURN, KINDS, stories

from .hour_store import HourStore, chart_key
from .price_history import PriceHistoryStore

FRESH = 20   # sessions (candles on the hourly lines) after the Confirm level was passed that a ticker stays listed
HOURS = {"macd-day": "macd-hour", "rsi-day": "rsi-hour"}   # hourly candles are read as days are


def _add(kinds: dict, symbol: str, rows: Sequence[tuple[date, float]], told: dict) -> None:
    last = rows[-1][1]
    for kind, two in told.items():
        mine = kinds[kind]
        for pair in two.values():
            if pair is None:
                continue
            row = {"symbol": symbol, "close": last, "gap": float(pair["confirm"]["price"]) / last - 1, **pair}
            if pair["passed"] is None:
                mine["waiting"].append(row)
            elif (ago := sum(d.isoformat() > pair["passed"] for d, _ in rows)) <= FRESH:
                mine["passed"].append({**row, "sessions": ago})
            elif symbol not in mine["older"]:
                mine["older"].append(symbol)


def divergence_board(data_dir: Path, symbols: list[str], now: datetime) -> dict:
    """For each kind, waiting: no close past the Confirm level yet, the nearest first; passed: past it within FRESH sessions, the latest first;
    older: past it before that. hours: the newest finished candle of the hourly kinds, filled after the close, and the tickers without one of that
    session. now is Hà Nội's clock."""
    store, hourly, clock = PriceHistoryStore(Path(data_dir)), HourStore(Path(data_dir)), now.replace(tzinfo=None)
    days = {s: [(date.fromisoformat(d), float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0] for s in symbols}
    hours = {s: [(t, c) for at, c in hourly.closes(s) if c > 0 and (t := at.replace(tzinfo=None)) + timedelta(hours=1) <= clock] for s in symbols}
    newest = max((r[-1][0] for r in days.values() if r), default=None)
    bar = max((r[-1][0] for r in hours.values() if r), default=None)
    kinds: dict = {k: {"waiting": [], "passed": [], "older": []} for k in [*KINDS, *HOURS.values()]}
    missing, no_hours = [], []
    for symbol in symbols:
        if (rows := days[symbol]) and rows[-1][0] == newest:
            _add(kinds, symbol, rows, stories(rows, now))
        else:
            missing.append(symbol)
        if (rows := hours[symbol]) and rows[-1][0].date() == bar.date():   # a thin ticker may not trade in the last hour
            _add(kinds, symbol, rows, {HOURS[k]: v for k, v in stories(rows, now, tuple(HOURS), turn=HOUR_TURN, key=chart_key).items()})
        else:
            no_hours.append(symbol)
    for mine in kinds.values():
        mine["waiting"].sort(key=lambda r: (abs(r["gap"]), r["symbol"]))
        mine["passed"].sort(key=lambda r: (r["sessions"], r["symbol"]))
    return {"date": newest and newest.isoformat(), "checked": len(symbols) - len(missing), "kinds": kinds, "missing": missing,
            "hours": {"bar": bar and bar.isoformat(), "checked": len(symbols) - len(no_hours), "missing": no_hours}}
