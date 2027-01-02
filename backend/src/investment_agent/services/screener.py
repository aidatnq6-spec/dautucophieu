"""Bộ lọc tín hiệu: the owner's saved screens (`settings/screens`), the watched tickers' signal values from stored data, and the
after-close Telegram note for tickers new to a screen. The last matches are kept in data/alerts/screens.json (public tickers only).
Nothing is sent to a model."""

import json
import os
from datetime import date, datetime
from pathlib import Path

from investment_agent.api.routes.value_chains import chain_labels
from investment_agent.domain.screener import CRITERIA, MAX_SCREENS, ScreenError, average_volume, build_rows, entered, match, validate_screen
from investment_agent.domain.steadiness import index_months, steadiness
from investment_agent.market.beta import BetaStore
from investment_agent.market.corporate_events import EventStore
from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.sector_compare import compare_sector
from investment_agent.market.sectors import load_sectors
from investment_agent.market.series import SeriesStore
from investment_agent.market.trend import SnapshotStore
from investment_agent.market.view import EmptyMarket
from investment_agent.market.watchlist import load_watchlist
from investment_agent.market.data_stamp import data_stamp
from investment_agent.market.kept import kept
from investment_agent.market.cost_of_capital import damodaran_erp, ticker_cost
from investment_agent.services.flow_board import stored_bars
from investment_agent.services.holdings_view import fair_value_board
from investment_agent.services.records import read_version, valuation_settings
from investment_agent.services.weekly_brief import VN

RECORD = ("settings", "screens")


def read_screens(repo, owner) -> tuple[list[dict], int]:
    record = read_version(repo, owner, *RECORD, None)
    return (list(record.payload.get("screens", [])), record.version) if record else ([], 0)


def change_screens(repo, owner, change: dict, *, expected_version: int, request_id: str) -> tuple[list[dict], int]:
    screens, _ = read_screens(repo, owner)
    if change.get("action") == "save":
        screen = validate_screen(change.get("screen") or {})
        if any(s["id"] == screen["id"] for s in screens):
            screens = [screen if s["id"] == screen["id"] else s for s in screens]
        elif len(screens) >= MAX_SCREENS:
            raise ScreenError("too_many_screens", f"Tối đa {MAX_SCREENS} bộ lọc.")
        else:
            screens = [*screens, screen]
    elif change.get("action") == "delete":
        if not any(s["id"] == change.get("id") for s in screens):
            raise ScreenError("screen_not_found", "Không tìm thấy bộ lọc này; hãy tải lại.")
        screens = [s for s in screens if s["id"] != change.get("id")]
    else:
        raise ScreenError("invalid_action", "Thao tác không hợp lệ.")
    record = repo.write(owner, *RECORD, {"screens": screens}, expected_version=expected_version, request_id=request_id)
    return screens, record.version


def foreign_by_symbol(data_dir: Path) -> dict:
    """The stored sessions whose board carries per-ticker foreign values (oldest first; one file per session) and each ticker's net
    foreign value (billion đồng) by session. A ticker absent from a session has no value there, never a zero."""
    sessions, values = [], {}
    for path in sorted((Path(data_dir) / "brief").glob("*.json")):
        try:
            snap = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        rows = (snap.get("board") or {}).get("symbols") or {}
        if not any("foreign_net_bn" in r for r in rows.values()):
            continue  # a failed board, or a session from before the per-ticker value was kept
        day = snap.get("session_date") or path.stem
        sessions.append(day)
        for symbol, row in rows.items():
            if row.get("foreign_net_bn") is not None:
                values.setdefault(symbol, {})[day] = row["foreign_net_bn"]
    return {"sessions": sessions, "values": values}


def signal_dates(data_dir: Path) -> dict:
    """The sessions the stored signals are from: the Xu hướng board and the last session with per-ticker foreign values."""
    sessions = kept("screener-foreign", data_dir, lambda: foreign_by_symbol(data_dir))["sessions"]
    return {"trend": (SnapshotStore(Path(data_dir) / "trend").latest() or {}).get("session_date"), "foreign": sessions[-1] if sessions else None}


def _strategy_views(data_dir: Path, symbols: list[str]) -> dict:
    """Each general company's sector comparison, for Ma trận BCG and Cấu trúc vốn (owner, 15/12/2026); others and unreadable ones left out."""
    out = {}
    for s in symbols:
        try:
            view = compare_sector(data_dir, s)
        except (OSError, ValueError):
            continue
        if not view.get("thieu") and "cau_truc_von" in view:
            out[s] = view
    return out


def _costs(data_dir: Path, repo, owner, symbols: list[str], *, today: date | None = None, stamp: str | None = None) -> dict:
    """Each ticker's cost of capital on the owner's equity risk premium, else Damodaran's (ROIC so với WACC, owner 16/12/2026)."""
    from investment_agent.api.routes.fairvalue import CAPM_RECORD
    record = read_version(repo, owner, *CAPM_RECORD, None) if repo is not None else None
    erp = (record.payload.get("erp") if record else None) or damodaran_erp(data_dir)
    growth = str(valuation_settings(repo, owner)[0].long_term_growth) if repo is not None else "0.05"  # DCF ngược against Cài đặt (16/12/2026)

    def work():
        out = {}
        for s in symbols:
            try:
                out[s] = ticker_cost(data_dir, s, erp=erp, growth=growth)
            except (OSError, ValueError):
                continue
        return out
    return kept("screener-costs", data_dir, work, today, str(erp), growth, stamp=stamp)


def _steady(data_dir: Path, symbols: list[str], today: date) -> dict:
    """Each ticker's last three years against VN-Index (Cổ phiếu bền bỉ 3 năm, owner 26/12/2026), from the long adjusted price store."""
    index = index_months([(t.date(), v) for t, v in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d")], today)
    store, out = PriceHistoryStore(data_dir), {}
    for s in symbols:
        try:
            out[s] = steadiness((store.read(s) or {}).get("closes") or [], index)
        except (OSError, ValueError):
            out[s] = {"reason": "Không đọc được giá dài hạn"}
    return out


def _volumes(data_dir: Path, symbols: list[str], today: date, store=None) -> dict:
    """Each ticker's matched volume averaged over 15 sessions, the sessions being VN-Index's own (My Portfolio buổi 4)."""
    sessions = [t.date() for t, _ in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d")]
    bars, out = stored_bars(data_dir, store), {}
    for s in symbols:
        try:
            out[s] = average_volume({b[0]: b[4] for b in bars(s)}, sessions, today=today)
        except (OSError, ValueError):
            out[s] = {"reason": "Không đọc được khối lượng khớp lệnh"}
    return out


def gather_rows(data_dir: Path, repo, owner, *, held: set[str], today: date, market=None) -> list[dict]:
    """The watched tickers with every criterion's value, from stored data; raises RepositoryUnavailable."""
    data_dir = Path(data_dir)
    symbols = list(load_watchlist(data_dir).symbols)
    try:
        valuation = {r["symbol"]: r for r in fair_value_board(data_dir, market or EmptyMarket(), repo, owner, held=held, today=today)["rows"]}
    except (OSError, ValueError, KeyError):
        valuation = {}
    snapshot = SnapshotStore(data_dir / "trend").latest() or {}
    trend = {r["id"]: r["cells"] for g in snapshot.get("groups", []) for r in g.get("rows", [])}
    store, stamp = EventStore(data_dir), data_stamp(data_dir)

    def same(name, work):  # worked out from data/ alone: kept until a file there changes
        return kept(f"screener-{name}", data_dir, work, today, stamp=stamp)
    try:
        chains = chain_labels(data_dir, today=today)
    except (OSError, ValueError):
        chains = None
    rows = build_rows(symbols=symbols, valuation=valuation, trend=trend,
                      trend_meta={"session_date": snapshot.get("session_date"), "previous_date": snapshot.get("previous_date")},
                      chains=chains, foreign=kept("screener-foreign", data_dir, lambda: foreign_by_symbol(data_dir), stamp=stamp), events=store.events(symbols),
                      events_known={s for s in symbols if store.read(s) is not None}, held=held, today=today,
                      strategy=same("strategy", lambda: _strategy_views(data_dir, symbols)), costs=_costs(data_dir, repo, owner, symbols, today=today, stamp=stamp),
                      steady=same("steady", lambda: _steady(data_dir, symbols, today)), caps=BetaStore(data_dir).read().get("market_caps"),
                      volumes=same("volumes", lambda: _volumes(data_dir, symbols, today, getattr(market, "store", None))))
    sectors = load_sectors(data_dir)[0]
    return [{**r, "sector": sectors.get(r["symbol"])} for r in rows]


def _describe(row: dict, criteria: dict) -> str:
    parts = []
    for key in criteria:
        value = row["values"].get(key)
        label, names = CRITERIA[key]
        shown = ", ".join(names[v] for v in value) if isinstance(value, list) else names.get(value, "—")
        parts.append(f"{label}: {shown}")
    return "; ".join(parts)


def _local(now: datetime) -> datetime:
    return now.astimezone(VN) if now.tzinfo else now


def _state(data_dir: Path) -> Path:
    return Path(data_dir) / "alerts" / "screens.json"


def screen_check_run(repo, owner, data_dir: Path, *, rows: list[dict], send, now: datetime) -> dict:
    """For screens set to notify: tickers that entered since the last check go out in one note; the first check of a screen is
    a baseline. The matches are recorded only when the note went out or nothing was due; with `send` None (delivery off) they
    are recorded without a note, so turning delivery on later starts from what was already there."""
    screens = [s for s in read_screens(repo, owner)[0] if s.get("notify")]
    path = _state(data_dir)
    try:
        previous = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, ValueError):
        previous = {}  # unreadable: start from a baseline
    # Keyed by the screen and its criteria: changing the criteria starts a new baseline instead of announcing every ticker it now finds.
    key = {s["id"]: f"{s['id']}:{json.dumps(s['criteria'], sort_keys=True)}" for s in screens}
    current = {}
    for s in screens:
        kept = set(previous.get(key[s["id"]], []))
        # A ticker lacking data today keeps yesterday's place: an outage must not make it leave and then "enter" again.
        found = []
        for r in rows:
            ok, lacking = match(s["criteria"], r)
            if ok or (lacking and r["symbol"] in kept):
                found.append(r["symbol"])
        current[key[s["id"]]] = found
    new = entered(previous, current)
    by_symbol = {r["symbol"]: r for r in rows}
    sent = False
    if new:
        blocks = []
        for s in screens:
            if key[s["id"]] in new:
                found = new[key[s["id"]]]
                lines = [f"Bộ lọc “{s['name']}”: {', '.join(found)}"]
                lines += [f"• {sym} — {_describe(by_symbol[sym], s['criteria'])}" for sym in found]
                blocks.append("\n".join(lines))
        text = (f"Bộ lọc tín hiệu · {_local(now).strftime('%H:%M %d/%m')}\nMã mới lọt vào bộ lọc của bạn:\n\n" + "\n\n".join(blocks)
                + "\n\nChỉ để thu hẹp danh sách. Không phải khuyến nghị.")
        sent = send is not None and bool(send(text))
        if send is not None and not sent:
            return {"status": "ok", "screens": len(screens), "entered": sum(map(len, new.values())), "sent": False}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(current), encoding="utf-8")
    os.replace(tmp, path)
    return {"status": "ok", "screens": len(screens), "entered": sum(map(len, new.values())), "sent": sent}
