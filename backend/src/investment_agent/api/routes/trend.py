"""Latest Xu hướng board (MACD/RSI by frame) built by the after-close schedule, and the price board and candles beside it."""

import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Path as PathParam, Request
from pydantic import Field

from investment_agent.domain.models import ContractModel

from investment_agent.market.channels import channels
from investment_agent.market.hour_store import chart_key
from investment_agent.market.live_board import INDICES, ChartStore, build_board, chart, in_session, regroup
from investment_agent.market.macro_board import IDS as MACRO_IDS
from investment_agent.market.macro_board import macro_chart, macro_rows
from investment_agent.market.trend import VN, SnapshotStore, load_board
from investment_agent.market.watchlist import load_watchlist
from investment_agent.repositories.personal import RepositoryUnavailable
from investment_agent.services.chart_drawings import DrawingError, change_drawings, read_drawings
from investment_agent.services.price_alerts import AlertError, change_alerts, read_alerts
from investment_agent.services.records import notification_settings
from investment_agent.settings import Settings

from ..auth import require_owner
from .common import WRITE_ERRORS, error, now, unavailable, write_error

# One board read serves every poll for a while (VNDirect's public API; it was Vnstock's free tier until 11/2026).
BOARD_TTL = {True: timedelta(seconds=15), False: timedelta(minutes=5)}
MACRO_TTL = timedelta(seconds=15)
_board_cache: dict[str, tuple] = {}

router = APIRouter(prefix="/internal")


@router.get("/trend")
def trend(request: Request):
    require_owner(request)
    if request.app.state.personal_repository is None:
        return unavailable()
    data_dir = request.app.state.data_dir
    return {"snapshot": SnapshotStore(Path(data_dir) / "trend").latest() if data_dir is not None else None, "held": _held(request)}


class _Source:
    """VNDirect's public API behind the three reads the board and chart need (end of day: Vnstock 6.0.0 serves prices only with
    a broker key), and a plain GET for Coinbase's public stats."""

    def __init__(self):
        from investment_agent.market.providers.vnstock_adapter import VnstockProvider
        self.provider = VnstockProvider()  # its prices come from VNDirect (vndirect_market.py)

    def board(self, symbols):
        from investment_agent.market.providers.vndirect_data import price_board
        return price_board(symbols)

    def index_minutes(self, index):
        from investment_agent.market.providers.vndirect_data import index_levels
        return index_levels(index)

    def get(self, url):
        import httpx
        response = httpx.get(url, timeout=10, follow_redirects=False, headers={"User-Agent": "investment-agent/0.1 (personal use)"})
        response.raise_for_status()
        return response.text

    def ohlcv(self, symbol, interval, start, end, index):
        return self.provider.ohlcv_rows(symbol, interval, start, end, index=index)


def _source():
    return _Source()


def _held(request: Request) -> list[str] | None:
    """The tickers with shares in the ledger, for Lọc theo mã đang nắm (owner, 12/12/2026); None when the ledger cannot be read."""
    from investment_agent.services.holdings_view import held_from_repo
    repo = request.app.state.personal_repository
    if repo is None:
        return None
    try:
        return sorted(held_from_repo(repo, require_owner(request)))
    except RepositoryUnavailable:
        return None


@router.get("/trend/board")
def live_board(request: Request):
    """Indices and watched tickers (Vnstock) cached 15 s in the session, 5 min outside it; Vĩ mô rows (Coinbase live, stored closes)
    cached 15 s at any hour, since Bitcoin and gold trade around the clock."""
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    symbols = list(load_watchlist(Path(data_dir)).symbols)
    moment = now(request)
    source = _source()
    key = f"{data_dir}|{','.join(symbols)}"
    cached = _board_cache.get(key)
    if cached and moment - cached[0] < BOARD_TTL[in_session(moment)]:
        board = cached[1]
    else:
        board = build_board(symbols, board=source.board, index_minutes=source.index_minutes, now=moment)
        _board_cache[key] = (moment, board)
    macro = _board_cache.get(f"{data_dir}|macro")
    if not macro or moment - macro[0] >= MACRO_TTL:
        macro = (moment, macro_rows(Path(data_dir), get=source.get, now=moment))
        _board_cache[f"{data_dir}|macro"] = macro
    indices = [r for r in board["rows"] if r["kind"] == "index"]
    return {**board, "as_of": max(board["as_of"], macro[0].isoformat()), "stocks_as_of": board["as_of"],
            "rows": indices + macro[1] + board["rows"][len(indices):], "held": _held(request)}


@router.get("/trend/chart/{symbol}/{interval}")
def live_chart(symbol: str, interval: str, request: Request):
    """Daily (10 years), weekly or monthly (from the daily ones) or hourly (about 6 months) candles with MACD and RSI for an index or a watched ticker."""
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    if interval not in ("1D", "1H", "1W", "1M"):
        return error(422, "invalid_interval", "Khung chỉ có 1D, 1H, 1W hoặc 1M.")
    sym = symbol.upper()
    base = "1D" if interval in ("1W", "1M") else interval  # weeks and months are built from the saved daily candles
    if sym in MACRO_IDS:
        out = macro_chart(Path(data_dir), sym, base)
    elif sym not in INDICES and sym not in load_watchlist(Path(data_dir)).symbols:
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    else:
        out = chart(ChartStore(Path(data_dir)), sym, base, fetch=_source().ohlcv, now=now(request), index=sym in INDICES)
    return regroup(out, interval) if base != interval else out



@router.get("/trend/channels")
def weekly_channel_rows(request: Request):
    """The Xu hướng rows that Đáy nhịp tuần và kênh tăng can be asked for, in board order."""
    require_owner(request)
    return {"rows": [{"id": r["id"], "label": r["label"], "group": g["id"]} for g in load_board() for r in g["rows"]], "held": _held(request)}


def finished_closes(bars: list[dict], at) -> list[tuple[str, str]]:
    """(day, close) of the daily candles, without the one still trading."""
    local = at.astimezone(VN)
    open_day = local.date().isoformat() if local.hour < 15 else None
    return [(b["t"], b["c"]) for b in bars if b["t"] != open_day]


def finished_hours(bars: list[dict], at) -> list[tuple[datetime, float, float, float, float]]:
    """(its hour on Hà Nội's clock, open, high, low, close) of the hourly candles, without the one still trading."""
    local = at.astimezone(VN).replace(tzinfo=None)
    rows = [(datetime.fromtimestamp(b["t"], timezone.utc).replace(tzinfo=None), *(float(b[k]) for k in "ohlc")) for b in bars]
    return [r for r in rows if r[0] + timedelta(hours=1) <= local]


@router.get("/trend/swings/{symbol}")
def turns(symbol: str, request: Request):
    """Đỉnh, đáy tự động: the highs and lows of an index's or a watched ticker's daily closes, the trend they make, the prices that would
    change it, and what the monthly check found after that trend (Kiểm chứng quy tắc kỹ thuật)."""
    from investment_agent.domain.moving_averages import sma
    from investment_agent.domain.swings import TURN, dip_now, falling, next_changes, swings
    from investment_agent.domain.way_back import way_back
    from investment_agent.market.rule_checks import read_rule_checks
    from investment_agent.market.wave_board import told_wave
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1D", fetch=_source().ohlcv, now=at, index=index)
    rows = finished_closes(candles["bars"], at)
    head = {"symbol": sym, "turn": TURN, "reason": candles["reason"], "bar": rows[-1][0] if rows else None}
    closes = [float(c) for _, c in rows]
    found = swings(closes)
    state = found["state"][-1] if rows else None
    since = len(rows)
    while state and since and found["state"][since - 1] == state:
        since -= 1
    levels = {side: {**level, "price": f"{level['price']:.2f}"} if level else None for side, level in next_changes(closes).items()}
    rules = {r["id"]: r for r in (read_rule_checks(Path(data_dir)) or {}).get("rules", [])}
    dip = None if index else dip_now(closes)
    if dip:
        dip |= {k: {"t": rows[dip[k]["at"]][0], "price": dip[k]["price"]} for k in ("start", "top", "low")}
    down = None if index else falling(closes, found["pivots"], len(closes) - 1)
    if down:
        average = sma(closes, 200)[-1]
        down |= {k: {"t": rows[down[k]["at"]][0], "price": down[k]["price"]} for k in ("start", "top")} | {
            "low": {"t": rows[down["low"]][0], "price": closes[down["low"]]}, "confirm": f"{down['confirm']:.2f}",
            "below200": None if average is None else closes[-1] < average, "record": rules.get("ell_dip_long")}
    back = None if index else way_back(closes)
    if back:
        back |= {"top": {"t": rows[back["top"]][0], "price": closes[back["top"]]}, "off": round(back["off"], 4), "from": rows[0][0],
                 "past": [{"top": rows[p["top"]][0], "back": rows[p["back"]][0], "sessions": p["back"] - p["top"]} for p in back["past"]]}
    return {**head, "state": state, "since": rows[since][0] if state else None, **levels,
            "pivots": [{"kind": p["kind"], "t": rows[p["at"]][0], "price": rows[p["at"]][1], "known": rows[p["known"]][0]} for p in found["pivots"]],
            "record": rules.get(f"{'index_' if index else ''}dow_{state}"),
            "wave": None if index or not rows else told_wave([d for d, _ in rows], closes),  # this, the two dips and the way back: measured on tickers only
            "dip": dip, "falling": down, "back": back}


@router.get("/trend/averages/{symbol}/{interval}")
def averages(symbol: str, interval: str, request: Request):
    """Đường trung bình of an index or a watched ticker, on finished closes: MA20, 50, 200 of the days with the last cross of MA50 and MA200, or
    MA6 and MA10 of the weeks with the lesson's order and what the monthly check found after it; of the hours the same as of the days."""
    from investment_agent.domain.moving_averages import DAILY, WEEKLY, crosses, sma, week_states, weeks
    from investment_agent.market.rule_checks import read_rule_checks
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    if interval not in ("1H", "1D", "1W"):
        return error(422, "invalid_interval", "Khung chỉ có 1H, 1D hoặc 1W.")
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1H" if interval == "1H" else "1D", fetch=_source().ohlcv, now=at, index=index)
    rows = [(r[0], r[4]) for r in finished_hours(candles["bars"], at)] if interval == "1H" else [(date.fromisoformat(d), float(c)) for d, c in finished_closes(candles["bars"], at)]
    if interval == "1W":
        rows = [(start, close) for _, start, close in weeks(rows, at.astimezone(VN))]
    closes = [c for _, c in rows]
    lines = []
    for n in WEEKLY if interval == "1W" else DAILY:
        line = [(chart_key(d), v) for (d, _), v in zip(rows, sma(closes, n)) if v is not None]
        lines.append({"n": n, "points": [{"t": t, "p": round(v, 4)} for t, v in line], "now": round(line[-1][1], 4) if line else None,
                      "away": round(closes[-1] / line[-1][1] - 1, 4) if line else None})
    out = {"symbol": sym, "frame": interval, "reason": candles["reason"], "bar": rows[-1][0].isoformat() if rows else None, "close": closes[-1] if rows else None,
           "lines": lines, "state": None, "since": None, "cross": None, "record": None}
    if interval != "1W":
        if turned := crosses(closes)[-1:]:
            out["cross"] = {"kind": turned[0][1], "on": rows[turned[0][0]][0].isoformat()}
        return out
    states = week_states(closes)
    if states and states[-1]:
        first = len(states) - 1
        while first and states[first - 1] == states[-1]:
            first -= 1
        rules = {r["id"]: r for r in (read_rule_checks(Path(data_dir)) or {}).get("rules", [])}
        out |= {"state": states[-1], "since": rows[first][0].isoformat(), "record": None if index else rules.get(f"week_{states[-1]}")}
    return out


@router.get("/trend/macd/{symbol}")
def macd_story(symbol: str, request: Request):
    """Trạng thái MACD theo bài: the lesson's case of an index or a watched ticker by day and by finished week, the rising weekly spells inside
    the running monthly one, and what the monthly check found after the daily case. tired: since when a rise tires (Elliott, Bài 12), while it does.
    gold: the day MACD turned up while month and week rise (Elliott, Bài 15), while the day stays over its signal."""
    from investment_agent.domain.elliott_frames import gold_now
    from investment_agent.domain.elliott_macd import tired_since
    from investment_agent.domain.macd_state import case_now, month_rising, month_spells, months
    from investment_agent.domain.moving_averages import weeks
    from investment_agent.market.rule_checks import read_rule_checks
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1D", fetch=_source().ohlcv, now=at, index=index)
    rows, local = [(date.fromisoformat(d), float(c)) for d, c in finished_closes(candles["bars"], at)], at.astimezone(VN)
    day, week = case_now(rows), case_now([(start, close) for _, start, close in weeks(rows, local)])
    gold = gold_now([c for _, c in rows], [i for i, *_ in weeks(rows, local)], [i for i, *_ in months(rows, local)])
    spells, since = month_spells(rows, local), tired_since([c for _, c in rows])
    checks = read_rule_checks(Path(data_dir)) or {}
    rules = {r["id"]: r for r in checks.get("rules", [])}
    return {"symbol": sym, "index": index, "gold": None if gold is None else {"on": rows[gold][0].isoformat()}, "reason": candles["reason"], "day": day, "week": week, "month_rising": month_rising(rows, local),
            "spell": spells[-1] if spells and spells[-1]["open"] else None, "split": checks.get("split"), "record": rules.get(f"macd_{day['case']}") if day and not index else None,
            "ambush": rules.get("macd_ambush") if day and day["case"] == "pos_up" and not index else None,
            "tired": None if since is None else {"since": rows[since][0].isoformat(), "record": None if index else rules.get("ell_macd_tired")}}


@router.get("/trend/rsi/{symbol}")
def rsi_story(symbol: str, request: Request):
    """RSI theo bài: RSI(14) of an index or a watched ticker by finished day, week and month, the lesson's zone it is in, and the next close that
    would bring it to 20, 40, 60 or 80. hours: RSI of the four-hour bars stored after the last close."""
    from investment_agent.domain.rsi_lines import strength_now
    from investment_agent.domain.rsi_zones import four_hours, frames, trend_of
    from investment_agent.market.hour_store import HourStore
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1D", fetch=_source().ohlcv, now=at, index=index)
    rows = [(date.fromisoformat(d), float(c)) for d, c in finished_closes(candles["bars"], at)]
    closed = {d.isoformat() for d, _ in rows}
    whole = [(date.fromisoformat(b["t"]), *(float(b[k]) for k in "ohlc")) for b in candles["bars"] if b["t"] in closed]
    return {"symbol": sym, "index": index, "reason": candles["reason"], "bar": rows[-1][0].isoformat() if rows else None, "close": rows[-1][1] if rows else None,
            "strength": strength_now(whole, at.astimezone(VN)), "trend": trend_of([c for _, c in rows]), "frames": frames(rows, at.astimezone(VN)), "hours": four_hours(HourStore(Path(data_dir)).closes(sym))}


@router.get("/trend/divergence/{symbol}/{interval}")
def pairs_apart(symbol: str, interval: str, request: Request):
    """Phân kỳ MACD, RSI: the two newest highs and the two newest lows of an index or a watched ticker that its MACD, or its RSI, of finished days or
    weeks, or hours, does not follow, with the Confirm level between them. last: the time of the newest candle on that chart."""
    from investment_agent.domain.macd_divergence import HOUR_TURN, stories
    from investment_agent.domain.moving_averages import monday
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    if interval not in ("1H", "1D", "1W"):
        return error(422, "invalid_interval", "Khung chỉ có 1H, 1D hoặc 1W.")
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1H" if interval == "1H" else "1D", fetch=_source().ohlcv, now=at, index=index)
    if interval == "1H":
        hours = [(r[0], r[4]) for r in finished_hours(candles["bars"], at)]
        found = stories(hours, at.astimezone(VN), ("macd-day", "rsi-day"), turn=HOUR_TURN, key=chart_key)  # each candle read as a day is
        return {"symbol": sym, "interval": interval, "index": index, "reason": candles["reason"], "bar": hours[-1][0].isoformat() if hours else None,
                "last": chart_key(hours[-1][0]) if hours else None, "macd": found["macd-day"], "rsi": found["rsi-day"]}
    rows = [(date.fromisoformat(d), float(c)) for d, c in finished_closes(candles["bars"], at)]
    frame, last = "week" if interval == "1W" else "day", rows[-1][0] if rows else None
    found = stories(rows, at.astimezone(VN), (f"macd-{frame}", f"rsi-{frame}"))
    return {"symbol": sym, "interval": interval, "index": index, "reason": candles["reason"], "bar": last and last.isoformat(),
            "last": last and (monday(last) if frame == "week" else last).isoformat(), "macd": found[f"macd-{frame}"], "rsi": found[f"rsi-{frame}"]}


@router.get("/trend/hour-phase/{symbol}")
def hourly_phase(symbol: str, request: Request):
    """Ba đường đồng pha on the finished hourly candles of an index or a watched ticker; by day it comes with Nhịp chỉnh."""
    from investment_agent.domain.elliott_phase import phase_now
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1H", fetch=_source().ohlcv, now=at, index=index)
    rows = finished_hours(candles["bars"], at)
    return {"symbol": sym, "index": index, "reason": candles["reason"], "bar": rows[-1][0].isoformat() if rows else None, "phase": phase_now(rows)}


@router.get("/trend/hinge/{symbol}")
def weekly_hinge(symbol: str, request: Request):
    """Nến bản lề tuần: the large weekly candle whose range still holds an index or a watched ticker, or was left in the last weeks."""
    from investment_agent.domain.hinge import hinge_now, week_candles
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1D", fetch=_source().ohlcv, now=at, index=index)
    closed = {d for d, _ in finished_closes(candles["bars"], at)}
    done = week_candles([(date.fromisoformat(b["t"]), float(b["h"]), float(b["l"]), float(b["c"])) for b in candles["bars"] if b["t"] in closed], at.astimezone(VN))
    return {"symbol": sym, "index": index, "reason": candles["reason"], "bar": done[-1][1].isoformat() if done else None, "close": done[-1][4] if done else None, "hinge": hinge_now(done)}


@router.get("/trend/pullback/{symbol}")
def daily_pullback(symbol: str, request: Request):
    """Nhịp chỉnh, Nhịp hồi: how deep the newest dip of a rise, or how high the newest bounce of a fall, of an index or a watched ticker went, to EMA6 or
    MA10 or to MA30, on finished sessions. phase: Ba đường đồng pha, the step of MACD and the two Stochastics (Elliott, Bài 17);
    neck: Đường cổ, a head and shoulders waiting for its neckline or just settled (Bài 18);
    gaps: Khoảng trống giá, the newest gap no close has gone through and an island just left (Bài 19)."""
    from investment_agent.domain.elliott_gaps import gap_now
    from investment_agent.domain.elliott_patterns import neck_now
    from investment_agent.domain.elliott_phase import phase_now
    from investment_agent.domain.pullback import now_of
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1D", fetch=_source().ohlcv, now=at, index=index)
    closed = {d for d, _ in finished_closes(candles["bars"], at)}
    rows = [(date.fromisoformat(b["t"]), *(float(b[k]) for k in "ohlc")) for b in candles["bars"] if b["t"] in closed]
    return {"symbol": sym, "index": index, "reason": candles["reason"], "bar": rows[-1][0].isoformat() if rows else None, "now": now_of(rows), "phase": phase_now(rows), "neck": neck_now(rows), "gaps": gap_now(rows)}


@router.get("/trend/donchian/{symbol}")
def donchian_channel(symbol: str, request: Request, frame: str = "1W"):
    """Kênh Donchian of an index or a watched ticker: 20 finished weeks and how wide against its own two years, or (1D) 20 finished sessions against 250,
    with how many weeks or sessions each edge has not moved and the newest break; a week is named by its Monday. break.hot: the other frame's Stochastic
    was overbought then (Elliott, Bài 16); break.rsi: the daily RSI of a daily break. middle: the newest daily close across the middle line."""
    from investment_agent.domain.donchian import DAYS, PAST, break_now, channel_now, levels, middle_now
    from investment_agent.domain.elliott_strength import hot_at
    from investment_agent.domain.hinge import week_candles
    from investment_agent.market.indicators import rsi
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    if frame not in ("1W", "1D"):
        return error(422, "invalid_frame", "Kênh Donchian chỉ có khung 1W hoặc 1D.")
    sym, at = symbol.upper(), now(request)
    index = sym in INDICES
    if sym in MACRO_IDS or (not index and sym not in load_watchlist(Path(data_dir)).symbols):
        return error(404, "symbol_not_watched", "Mã này không có trong danh sách theo dõi.")
    candles = chart(ChartStore(Path(data_dir)), sym, "1D", fetch=_source().ohlcv, now=at, index=index)
    closed = {d for d, _ in finished_closes(candles["bars"], at)}
    days = [(date.fromisoformat(b["t"]), float(b["h"]), float(b["l"]), float(b["c"])) for b in candles["bars"] if b["t"] in closed]
    opens = [float(b["o"]) for b in candles["bars"] if b["t"] in closed]
    daily = frame == "1D"
    grouped = week_candles(days, at.astimezone(VN))
    done = [(i, *day) for i, day in enumerate(days)] if daily else grouped
    starts = [k if daily else done[k - 1][0] + 1 if k else 0 for k in range(len(done))]  # a week opens at its first session's open
    rows = [(c[1], opens[a], *c[2:]) for c, a in zip(done, starts)]
    newest = break_now(rows)
    if newest:
        bars = lambda rows: {"high": [r[-3] for r in rows], "low": [r[-2] for r in rows], "close": [r[-1] for r in rows]}  # noqa: E731
        newest["hot"] = hot_at(bars(days), [w[0] for w in grouped], bars(grouped), len(done) - 1 - newest["ago"], weekly=not daily)
        strength = rsi([c[4] for c in done])[len(done) - 1 - newest["ago"]] if daily else None
        newest["rsi"] = None if strength is None else int(strength + 0.5)
    return {"symbol": sym, "index": index, "frame": frame, "reason": candles["reason"], "bar": done[-1][1].isoformat() if done else None, "close": done[-1][4] if done else None, "channel": channel_now(done, DAYS if daily else PAST),
            "level": levels([c[1:] for c in done]), "break": newest, "middle": middle_now(rows) if daily else None}


@router.get("/trend/steps/{symbol}")
def steps_before_buying(symbol: str, request: Request):
    """Sáu bước trước khi mua: the first three steps and the bad signs of any HOSE ticker in the long store."""
    from investment_agent.domain.six_steps import six_steps
    from investment_agent.market.price_history import PriceHistoryStore
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{3,10}", sym):
        return error(422, "invalid_symbol", "Mã không hợp lệ.")
    kept = (PriceHistoryStore(Path(data_dir)).read(sym) or {}).get("closes") or []
    return {"symbol": sym, "steps": six_steps([(d, float(c)) for d, c in kept if float(c) > 0], now(request).astimezone(VN))}


@router.get("/trend/seasons/{symbol}")
def seasons_of(symbol: str, request: Request):
    """Mùa vụ của một mã: how any HOSE ticker of the long store went in each calendar month, beside VN-Index."""
    from investment_agent.domain.seasons import seasons
    from investment_agent.market.price_history import PriceHistoryStore
    from investment_agent.market.series import SeriesStore
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{3,10}", sym):
        return error(422, "invalid_symbol", "Mã không hợp lệ.")
    kept = (PriceHistoryStore(Path(data_dir)).read(sym) or {}).get("closes") or []
    index = {t.date().isoformat(): float(v) for t, v in SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")}
    return {"symbol": sym, "seasons": seasons([(d, float(c)) for d, c in kept if float(c) > 0], index, now(request).astimezone(VN).date().isoformat()[:7])}


@router.get("/trend/top/{symbol}")
def fall_from_the_top(symbol: str, request: Request):
    """Nhịp giảm từ đỉnh: the newest high any ticker of the long store has come 10% down from, and the monthly RSI at it."""
    from investment_agent.domain.top_depth import top_now
    from investment_agent.market.price_history import PriceHistoryStore
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{3,10}", sym):
        return error(422, "invalid_symbol", "Mã không hợp lệ.")
    rows = [(d, float(c)) for d, c in (PriceHistoryStore(Path(data_dir)).read(sym) or {}).get("closes") or [] if float(c) > 0]
    return {"symbol": sym, "kept": bool(rows), "top": top_now(rows)}


@router.get("/trend/breaks")
def old_level_breaks(request: Request):
    """Phá đỉnh, thủng đáy: the watched tickers that passed an old high or low in the last 20 sessions, and what the monthly check found after it."""
    from investment_agent.market.old_levels import breaks_board
    from investment_agent.market.rule_checks import read_rule_checks
    from investment_agent.services.flow_board import stored_bars
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    out = breaks_board(Path(data_dir), list(load_watchlist(Path(data_dir)).symbols), stored_bars(Path(data_dir), getattr(request.app.state.market, "store", None)))
    rules = {r["id"]: r for r in (read_rule_checks(Path(data_dir)) or {}).get("rules", [])}
    return {**out, "records": {k: rules.get(k) for k in ("high_closed", "high_wick", "low_closed")}, "held": _held(request)}


@router.get("/trend/flat")
def flat_tickers(request: Request):
    """Mã đang đi ngang: the watched tickers that walked a lot in 60 sessions and went nowhere."""
    from investment_agent.market.flat_board import flat_board
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    return {**flat_board(Path(data_dir), list(load_watchlist(Path(data_dir)).symbols), now(request).astimezone(VN)), "held": _held(request)}


@router.get("/trend/week")
def weekly_reading(request: Request):
    """Đọc biểu đồ cuối tuần: what the newest finished week changed for VN-Index and the watched tickers, and what the monthly check found of such changes."""
    from investment_agent.market.rule_checks import read_rule_checks
    from investment_agent.market.week_board import week_board
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    rules = {r["id"]: r for r in (read_rule_checks(Path(data_dir)) or {}).get("rules", [])}
    return {**week_board(Path(data_dir), list(load_watchlist(Path(data_dir)).symbols), now(request).astimezone(VN)),
            "records": {k: rules.get(k) for k in ("week_up", "week_down", "high_closed", "low_closed")}, "held": _held(request)}


@router.get("/trend/divergences")
def divergences_board(request: Request):
    """Mã có phân kỳ: by weekly, daily and hourly MACD and RSI, the watched tickers waiting for their Confirm level, and the ones just past it."""
    from investment_agent.market.divergence_board import divergence_board
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    return {**divergence_board(Path(data_dir), list(load_watchlist(Path(data_dir)).symbols), now(request).astimezone(VN)), "held": _held(request)}


@router.get("/trend/waves")
def waves_board(request: Request):
    """Chờ vượt đỉnh sóng 1: the watched tickers waiting for a close over the first wave's high, and the ones past it within 20 sessions."""
    from investment_agent.market.wave_board import wave_board
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    return {**wave_board(Path(data_dir), list(load_watchlist(Path(data_dir)).symbols)), "held": _held(request)}


@router.get("/trend/clear-rules")
def clear_rule_board(request: Request):
    """Mã theo dõi theo các quy tắc có kết quả rõ. Some seconds of work, so the answer is kept for ten minutes."""
    from investment_agent.market.clear_rules import board_before, board_changes
    require_owner(request)
    if request.app.state.data_dir is None:
        return unavailable()
    board = _rules_board(request)
    return {**board, "changes": board_changes(board, board_before(Path(request.app.state.data_dir), board["date"])), "held": _held(request)}


@router.get("/trend/clear-rules/{symbol}")
def clear_rules_of(symbol: str, request: Request):
    """The same rules for one HOSE ticker, on the card of Sáu bước trước khi mua."""
    from investment_agent.market.clear_rules import ticker_rules
    from investment_agent.market.rule_checks import read_rule_checks
    from investment_agent.services.flow_board import stored_bars
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    sym = symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{3,10}", sym):
        return error(422, "invalid_symbol", "Mã không hợp lệ.")
    return ticker_rules(Path(data_dir), sym, stored_bars(Path(data_dir), opens=True), read_rule_checks(Path(data_dir)), now(request).astimezone(VN), _rules_board(request))


def _rules_board(request: Request) -> dict:
    from investment_agent.market.clear_rules import rules_board
    from investment_agent.market.rule_checks import read_rule_checks
    from investment_agent.services.flow_board import stored_bars
    data_dir = request.app.state.data_dir
    at, symbols, checks = now(request).astimezone(VN), list(load_watchlist(Path(data_dir)).symbols), read_rule_checks(Path(data_dir))
    key = (tuple(symbols), (checks or {}).get("month"), int(at.timestamp() // 600))
    kept = getattr(request.app.state, "clear_rules", None)
    if kept is None or kept[0] != key:
        kept = request.app.state.clear_rules = (key, rules_board(Path(data_dir), symbols, stored_bars(Path(data_dir), opens=True), checks, at))
    return kept[1]


@router.get("/trend/retests")
def quiet_retests(request: Request):
    """Thử lại đáy: the watched tickers back at a deep low on little volume. The candles are asked for only when the ones kept for the charts do
    not reach over the two lows, so few tickers are read again."""
    from investment_agent.market.retests import retest_board
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    charts, at = ChartStore(Path(data_dir)), now(request)

    def volumes(symbol: str, first: str, last: str) -> dict[str, int]:
        bars = (charts.read(symbol, "1D") or {}).get("bars") or []
        if not bars or bars[0]["t"] > first or bars[-1]["t"] < last:
            bars = chart(charts, symbol, "1D", fetch=_source().ohlcv, now=at, index=False)["bars"]
        return {b["t"]: b["v"] for b in bars if b.get("v")}
    return {**retest_board(Path(data_dir), list(load_watchlist(Path(data_dir)).symbols), volumes), "held": _held(request)}


CHANNEL_FRAMES = {"1W": ("W", "1D", 20), "1D": ("D", "1D", 60), "1H": ("H", "1H", 52)}  # frame, candles read, longest lookback


@router.get("/trend/channels/{symbol}/{interval}/{n}")
def bar_channels(symbol: str, interval: str, request: Request, n: int = PathParam(ge=1)):
    """Đáy nhịp và kênh tăng of one Xu hướng row on weekly, daily or hourly bars: MACD base zones from point 0 (the lowest base low in
    the last n years, months or weeks) and the channels through them; candles for Vietnamese rows, stored closes for the Vĩ mô rows."""
    require_owner(request)
    data_dir = request.app.state.data_dir
    if data_dir is None:
        return unavailable()
    if interval not in CHANNEL_FRAMES or n > CHANNEL_FRAMES[interval][2]:
        return error(422, "invalid_frame", "Khung chỉ có 1W (tối đa 20 năm), 1D (60 tháng) hoặc 1H (52 tuần).")
    frame, base, _ = CHANNEL_FRAMES[interval]
    sym = symbol.upper()
    rows = {r["id"]: r for g in load_board() for r in g["rows"]}
    if sym not in rows:
        return error(404, "symbol_not_on_board", "Mã này không có trên bảng Xu hướng.")
    row, at = rows[sym], now(request)
    macro = sym in MACRO_IDS
    candles = macro_chart(Path(data_dir), sym, base) if macro else chart(ChartStore(Path(data_dir)), sym, base, fetch=_source().ohlcv, now=at,
                                                                           index=bool(row["source"].get("index")))
    head = {"symbol": sym, "label": row["label"], "unit": candles.get("unit"), "basis": "close" if macro else "ohlc", "note": row.get("note")}
    if candles.get("reason"):
        return {**head, "frame": frame, "n": n, "reason": candles["reason"], "bases": [], "zero": None, "points": {}, "channels": [],
                "status": None, "breaks": [], "in_progress": None, "last_bar": None, "bars": 0}
    return {**head, **channels(candles["bars"], frame=frame, now=at, n=n)}

class AlertChange(ContractModel):
    action: str = Field(pattern=r"^(add|remove|rearm)$")
    id: str | None = Field(default=None, max_length=32)
    symbol: str | None = Field(default=None, max_length=10)
    op: str | None = Field(default=None, max_length=8)
    price: str | None = Field(default=None, max_length=16)
    expected_version: int = Field(ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


def _alerts_view(request: Request, alerts: list[dict], version: int) -> dict:
    owner, repo = require_owner(request), request.app.state.personal_repository
    chosen, _ = notification_settings(repo, owner)
    ready = bool(Settings.from_env().telegram_bot_token and chosen.enabled and chosen.scheduled_enabled and chosen.chat_id)
    return {"version": version, "alerts": alerts, "telegram_ready": ready}


@router.get("/trend/alerts")
def price_alerts(request: Request):
    """Cảnh báo giá: the owner's levels and whether scheduled Telegram delivery is on (they are sent only then)."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        return _alerts_view(request, *read_alerts(repo, owner))
    except RepositoryUnavailable:
        return unavailable()


@router.put("/trend/alerts")
def price_alerts_change(request: Request, body: AlertChange):
    owner, repo = require_owner(request), request.app.state.personal_repository
    data_dir = request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    allowed = set(load_watchlist(Path(data_dir)).symbols) | set(INDICES)
    try:
        alerts, version = change_alerts(repo, owner, body.model_dump(exclude={"expected_version", "request_id"}), expected_version=body.expected_version,
                                        request_id=body.request_id, allowed=allowed, now=now(request))
        return _alerts_view(request, alerts, version)
    except AlertError as exc:
        return error(422, exc.code, exc.message)
    except WRITE_ERRORS as exc:
        return write_error(exc)


class DrawingPoint(ContractModel):
    t: str | int
    p: str = Field(max_length=16)


class DrawingChange(ContractModel):
    action: str = Field(pattern=r"^(add|remove|clear)$")
    id: str | None = Field(default=None, max_length=32)
    symbol: str | None = Field(default=None, max_length=10)
    kind: str | None = Field(default=None, max_length=8)
    interval: str | None = Field(default=None, max_length=4)
    price: str | None = Field(default=None, max_length=16)
    points: list[DrawingPoint] | None = Field(default=None, max_length=2)
    expected_version: int = Field(ge=0)
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,128}$")


@router.get("/trend/drawings")
def chart_drawings(request: Request):
    """Hình vẽ trên biểu đồ: the owner's levels and trend lines."""
    owner, repo = require_owner(request), request.app.state.personal_repository
    if repo is None:
        return unavailable()
    try:
        drawings, version = read_drawings(repo, owner)
        return {"version": version, "drawings": drawings}
    except RepositoryUnavailable:
        return unavailable()


@router.put("/trend/drawings")
def chart_drawings_change(request: Request, body: DrawingChange):
    owner, repo = require_owner(request), request.app.state.personal_repository
    data_dir = request.app.state.data_dir
    if repo is None or data_dir is None:
        return unavailable()
    allowed = set(load_watchlist(Path(data_dir)).symbols) | set(INDICES) | set(MACRO_IDS)
    try:
        drawings, version = change_drawings(repo, owner, body.model_dump(exclude={"expected_version", "request_id"}),
                                            expected_version=body.expected_version, request_id=body.request_id, allowed=allowed, now=now(request))
        return {"version": version, "drawings": drawings}
    except DrawingError as exc:
        return error(422, exc.code, exc.message)
    except WRITE_ERRORS as exc:
        return write_error(exc)
