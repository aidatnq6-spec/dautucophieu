"""Reads the stored public data for Dòng tiền & kỹ thuật (Theo dõi) and Hiệu suất theo kỳ (Chuỗi giá trị): closes from
data/trend-sources, daily bars from the price store, each ticker's foreign net from the session snapshots (data/brief). The held tickers
only order the rows and mark them on the page; nothing is sent anywhere."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.chain_returns import chain_returns
from investment_agent.domain.flow_board import FOCUS, FOCUS_SESSIONS, flag_counts, matched_row, stock_row
from investment_agent.market.series import SeriesStore

SNAPSHOTS = 30  # the session snapshots read for the foreign run (more than enough for a run of five; the usual matched value needs 21)


def _closes(data_dir: Path, symbol: str) -> list[tuple[date, Decimal]]:
    return [(t.date(), Decimal(str(v))) for t, v in SeriesStore(Path(data_dir) / "trend-sources").read(f"{symbol}-1d")]


def stored_bars(data_dir: Path, store=None, *, opens: bool = False):
    """bars(symbol) from the price store: the app's own when given (its views are kept warm by the other pages), else one shared per
    data folder; with `opens`, a sixth value. The first read of every ticker's revisions takes about two seconds; later ones reuse the merged views."""
    from investment_agent.services.deposit_book import _PRICE_STORES
    from investment_agent.market.prices import PriceStore
    if store is None:
        if not (Path(data_dir) / "prices").exists():
            return lambda symbol: []
        root = Path(data_dir).resolve()
        store = _PRICE_STORES.setdefault(root, PriceStore(root))

    def bars(symbol):
        view = store.latest(symbol)
        return [(d, view[d][0].high, view[d][0].low, view[d][0].close, view[d][0].volume, *((view[d][0].open,) if opens else ())) for d in sorted(view)]
    return bars


def _boards(data_dir: Path) -> list[tuple[date, dict]]:
    """The newest stored session snapshots' boards, oldest first; one that does not read is skipped."""
    root, out = Path(data_dir) / "brief", []
    for f in sorted(root.glob("????-??-??.json"))[-SNAPSHOTS:] if root.is_dir() else []:
        try:
            out.append((date.fromisoformat(f.stem), json.loads(f.read_text(encoding="utf-8")).get("board") or {}))
        except (OSError, ValueError):
            continue
    return out


def _foreign(boards: list[tuple[date, dict]]) -> dict[str, list[tuple[date, Decimal]]]:
    """Each ticker's foreign net (tỷ đồng) per stored session snapshot, oldest first; a snapshot without the figure is skipped."""
    out: dict[str, list] = {}
    for day, board in boards:
        for s, row in (board.get("symbols") or {}).items():
            if isinstance(row, dict) and row.get("foreign_net_bn") not in (None, ""):
                out.setdefault(s, []).append((day, Decimal(str(row["foreign_net_bn"]))))
    return out


def _matched(boards: list[tuple[date, dict]]) -> dict[str, list[tuple[date, Decimal, Decimal]]]:
    """Each ticker's matched value (tỷ đồng) and its share of the exchange's, both from the same snapshot (value_mn, since 20/11/2026)."""
    out: dict[str, list] = {}
    for day, board in boards:
        whole = Decimal(str(board.get("value_matched_bn") or 0))
        if whole <= 0:
            continue
        for s, row in (board.get("symbols") or {}).items():
            if isinstance(row, dict) and row.get("value_mn") not in (None, ""):
                value = Decimal(str(row["value_mn"])) / 1000
                out.setdefault(s, []).append((day, value, value / whole))
    return out


def _sell_shares(data_dir: Path) -> tuple[dict | None, dict[str, Decimal], set[str]]:
    """Khối ngoại xả tập trung: over the FOCUS_SESSIONS newest stored VNDirect sessions with figures (data/foreign; a session VNDirect
    left empty is skipped, the dates say the span), each ticker's foreign net and the sum of every net-sold ticker's sales; the tickers
    whose figure VNDirect left empty in one of them. (None, {}, set()) with fewer sessions."""
    from investment_agent.market.foreign_history import ForeignStore
    store, sessions = ForeignStore(data_dir), []
    for day in reversed(store.days()):
        try:
            r = store.read(day)
        except (OSError, ValueError):
            continue
        if isinstance(r, dict) and not r.get("thieu") and isinstance(r.get("stocks"), dict):
            sessions.append(r)
            if len(sessions) == FOCUS_SESSIONS:
                break
    if len(sessions) < FOCUS_SESSIONS:
        return None, {}, set()
    net: dict[str, Decimal] = {}
    for r in sessions:
        for s, x in r["stocks"].items():
            try:
                net[s] = net.get(s, Decimal(0)) + Decimal(str(x["buy_value"])) - Decimal(str(x["sell_value"]))
            except (KeyError, TypeError, ArithmeticError):
                continue
    sold = sum((-v for v in net.values() if v < 0), Decimal(0))
    if sold <= 0:
        return None, {}, set()
    window = {"from": sessions[-1]["date"], "to": sessions[0]["date"], "sessions": len(sessions),
              "total_sell_bn": format((sold / 10**9).quantize(Decimal("0.1")).normalize(), "f")}
    shares = {s: -v / sold for s, v in net.items() if v < 0}
    return window, shares, {s for r in sessions for s in r.get("bo_qua") or []}


def flow_board(data_dir: Path, symbols: list[str], *, held: set[str], bars_for=None) -> dict:
    bars_for = bars_for or stored_bars(data_dir)
    boards = _boards(data_dir)
    foreign, matched = _foreign(boards), _matched(boards)
    rows = [stock_row(s, closes=_closes(data_dir, s), bars=bars_for(s), foreign=foreign.get(s, []), held=s in held) for s in symbols]
    window, shares, skipped = _sell_shares(data_dir)
    for r in rows:
        share = shares.get(r["symbol"]) if window and r["symbol"] not in skipped else None
        r["foreign_sell_share"] = format(share.quantize(Decimal("0.0001")).normalize(), "f") if share is not None else None
        if window is None or r["symbol"] in skipped:
            r["missing"].append("foreign_20")
        elif share is not None and share >= FOCUS:
            r["flags"].append("foreign_sell_focus")
        money = matched_row(matched.get(r["symbol"], []), day=date.fromisoformat(r["date"]) if r["date"] else None)
        r.update({k: money[k] for k in ("value_bn", "value_share", "usual_share")})
        if money["unusual"]:
            r["flags"].append("money_unusual")
        if money["missing"] and r["date"]:
            r["missing"].append("value_20")
    ratio = lambda r: Decimal(r["volume_ratio"]) if r["volume_ratio"] else Decimal(-1)  # noqa: E731
    rows.sort(key=lambda r: (not r["held"], -ratio(r), r["symbol"]))
    dates = [r["date"] for r in rows if r["date"]]
    return {"date": max(dates) if dates else None, "rows": rows, "counts": flag_counts(rows), "basis": "closes", "foreign_window": window}


def chain_board(data_dir: Path, chains: list[dict], *, today: date) -> list[dict]:
    symbols = {s for c in chains for s in c["symbols"]}
    return chain_returns(chains, {s: _closes(data_dir, s) for s in symbols}, today=today)
