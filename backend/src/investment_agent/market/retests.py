"""Thử lại đáy của các mã theo dõi (DHE Bài 08, spec 2026-12-27-thu-lai-day-design.md): closes from the long store, the volume of the few
tickers whose prices have the shape from the chart's daily candles. Read only; a volume that cannot be read is said, never guessed."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from investment_agent.domain.retest import QUIET, setups, volume_share
from investment_agent.domain.swings import swings

from .price_history import PriceHistoryStore

RECENT = 20  # sessions a pass or a loss stays on the list


def _row(closes: list[tuple[str, float]], s: dict) -> dict:
    last, at = closes[-1][1], lambda p: {"price": round(p["price"], 2), "on": closes[p["at"]][0]}  # noqa: E731
    return {"state": s["how"] or "waiting", "low": at(s["low"]), "top": at(s["top"]), "test": at(s["test"]), "out": closes[s["out"]][0] if s["out"] is not None else None,
            "close": round(last, 2), "to_top": round(s["top"]["price"] / last - 1, 4), "to_test": round(s["test"]["price"] / last - 1, 4)}


def retest_board(data_dir: Path, symbols: list[str], volumes: Callable[[str, str, str], dict[str, int]]) -> dict:
    """volumes(symbol, first day, last day) -> day -> matched shares. rows: a quiet test still waited on, or ended in the last RECENT sessions;
    loud: how many more have the shape without the low volume; unread: tickers whose volume is not on file."""
    store = PriceHistoryStore(Path(data_dir))
    read = {s: [(d, float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0] for s in symbols}
    newest = max((c[-1][0] for c in read.values() if c), default=None)
    current = [s for s in symbols if read[s] and read[s][-1][0] == newest]
    rows, loud, unread = [], 0, []
    for symbol in current:
        closes = read[symbol]
        level = [c for _, c in closes]
        near = [x for x in setups(level, swings(level)["pivots"]) if x["how"] != "expired" and (x["out"] is None or x["out"] >= len(closes) - RECENT)]
        if not near:
            continue
        s = near[-1]
        by_day = volumes(symbol, closes[max(0, s["low"]["at"] - 10)][0], closes[s["test"]["known"]][0])
        share = volume_share([by_day.get(d) for d, _ in closes], s["low"]["at"], s["test"]["at"], s["out"] if s["out"] is not None else len(closes) - 1)
        if share is None:
            unread.append(symbol)
        elif share >= QUIET:
            loud += 1
        else:
            rows.append({"symbol": symbol, "volume_share": round(share, 2), **_row(closes, s)})
    order = {"waiting": 0, "passed": 1, "lost": 2}
    return {"date": newest, "recent": RECENT, "checked": len(current), "missing": [s for s in symbols if s not in current], "loud": loud, "unread": unread,
            "rows": sorted(rows, key=lambda r: (order[r["state"]], r["to_top"]))}
