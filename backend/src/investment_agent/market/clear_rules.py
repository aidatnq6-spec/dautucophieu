"""Mã theo dõi theo các quy tắc có kết quả rõ (spec 2026-12-27-quy-tac-ro-design.md): which rules of Kiểm chứng quy tắc kỹ thuật with a clear
result each watched ticker matches now. Closes from the long store; a day's high, low and volume from the chart's daily candles, the newest from
the price store, the high and low as a share of that day's close, so an old scale there does no harm. Read only; nothing is filled in."""

from __future__ import annotations

import hashlib
import json
import os
import threading
from array import array
from collections import Counter
from collections.abc import Callable, Iterator
from datetime import date, datetime, time, timedelta
from pathlib import Path

from investment_agent.domain.rule_checks import COMPARED, HORIZONS, MIN_VALUE, STATES, matches_now

from .live_board import ChartStore
from .price_history import PriceHistoryStore

FOLDER, KEPT = "clear-rules", 250  # one file a session, about a year
MANY_OWN = 5   # worse rules of its own: the only count found to matter (measured 27/12/2026, spec 2026-12-27-quy-tac-ro-design.md),
               # with the first course's rules; one from elsewhere ("counted" false) is told but does not count towards it
COMMON = 10    # tickers read before "half of them match it" makes a rule one about the whole market
CANDLES = 300  # the newest sessions that must have a candle before the rules on wicks and volume are told
BY_CANDLE = frozenset({"burst_chase", "burst_half", "burst_half_quiet", "high_wick", "high_small", "high_large", "up_more", "up_less", "down_more", "down_less", "short_high", "short_low",
                       "key_lost", "key_held", "hinge_up", "hinge_down", "hinge_in", "retest_passed", "high_loud", "strong_day", "distribution", "week_ma10_wick",
                       "dc_narrow_up", "dc_loud_up", "dc_hot", "dc_mid", "ti_week_up", "ti_week_month", "ti_week_wave3", "ti_week_down", "ti_dip_near", "ti_dip_base", "month_sto85",
                       "week_turn_top", "week_turn_low", "day_turn_top", "week_sto20", "ell_wave3_quiet", "ell_five_quiet", "ell_bounce_quiet", "ell_tri_dry", "ell_channel_loud", "ell_wave5_loud", "ell_corr_back",
                       "ell_tri_least", "ell_four_steps", "ell_wr_middle", "ell_sto_phase", "ell_flat_lost", "ell_edge_hot", "ell_engulf_top", "ell_engulf_low", "ell_week_edge",
                       "ell_chase_cross", "ell_three_steps", "ell_hot_week", "ell_hot_day", "ell_bounce_near", "ell_bounce_base",
                       "ell_buy_third", "ell_sell_third", "ell_sto_against", "ell_break_calm", "ell_add_hot",
                       "ell_fail_up", "ell_fail_down", "ell_fail_week_up", "ell_fail_week_down",
                       "ell_island_top", "ell_island_low", "ell_gap_out", "ell_gap_tired", "ell_gap_fall", "ell_gap_lost",
                       "ell_agree_up", "ell_agree_down", "ell_agree_week_up", "ell_agree_week_down", "ell_rsi_under"})


def clear_rules(checks: dict | None) -> dict[str, dict]:
    """Rule id -> its text, the horizons with a clear result and their gaps. A rule clear one way at 20 and the other at 60 sessions is left out.
    faded_from: the split day when, counted from it only, none of those horizons is clear any more; told beside the rule, it changes no count (owner, 30/12/2026)."""
    out = {}
    for r in (checks or {}).get("rules", []):
        clear = {int(h): o["gap"] for h, o in r["h"].items() if r["scope"] == "stocks" and o["verdict"] in ("yes", "opposite")}
        if clear and len({g > 0 for g in clear.values()}) == 1:
            since = (r.get("periods") or {}).get("since") or {}
            faded = all((since.get(str(h)) or {}).get("verdict") == "none" for h in clear)
            out[r["id"]] = {"id": r["id"], "lesson": r["lesson"], "text": r["text"], "way": "better" if min(clear.values()) > 0 else "worse", "as_told": r["verdict"] == "yes",
                            "state": r["id"] in STATES,
                            "counted": r["lesson"].startswith("Bài "), "faded_from": checks.get("split") if faded else None, "gaps": {str(h): clear[h] for h in HORIZONS if h in clear}}
    return out


def ticker_candles(closes: list[tuple[str, float]], charted: list[dict], newest: list[tuple]) -> tuple[dict, bool]:
    """(the series the rules read, whether the newest CANDLES sessions all have a candle). charted: the chart's bars; newest: (day, high, low,
    close, volume, and the open when it is known). "open" is there only when every session told has one. Older sessions without one are cut off when there are candles; otherwise the close stands alone and only close rules count."""
    by_day = {b["t"]: (float(b["h"]) / float(b["c"]), float(b["l"]) / float(b["c"]), float(b["v"] or 0), float(b["o"]) / float(b["c"]) if b.get("o") else None) for b in charted if float(b["c"] or 0) > 0}
    by_day |= {d.isoformat(): (float(h / c), float(lo / c), float(v), float(o[0] / c) if o and o[0] else None) for d, h, lo, c, v, *o in newest if c and v and d.isoformat() not in by_day}
    whole = len(closes) >= CANDLES and all(d in by_day and by_day[d][2] > 0 for d, _ in closes[-CANDLES:])
    if whole:
        gap = next((i for i in range(len(closes) - 1, -1, -1) if closes[i][0] not in by_day), -1)
        closes = closes[gap + 1:]
    rows = [(d, c, *((c * k for k in by_day[d][:2]) if whole else (c, c)), by_day[d][2] if whole else 0.0) for d, c in closes]
    days, close, high, low, volume = (list(x) for x in zip(*rows)) if rows else ([], [], [], [], [])
    starts = [None if by_day[d][3] is None else c * by_day[d][3] for d, c in closes] if whole else [None]
    return ({} if None in starts else {"open": starts}) | {"days": days, "close": close, "high": high, "low": low, "volume": volume, "value": [float("inf")] * len(rows)}, whole


def shared(matched: int, tickers: int) -> bool:
    """Half the list matches the rule: it speaks of the market, not of a ticker."""
    return tickers >= COMMON and matched * 2 >= tickers


def own_worse(matched: dict[str, list[str]], rules: dict[str, dict]) -> dict[str, list[str]]:
    """Per ticker, the worse rules it matches that count towards MANY_OWN and are not shared. matched: ticker -> rule ids of one session."""
    count = Counter(rule for ids in matched.values() for rule in ids)
    return {s: [i for i in ids if i in rules and rules[i]["way"] == "worse" and rules[i]["counted"] and not shared(count[i], len(matched))] for s, ids in matched.items()}


_MATCHED: dict[str, tuple[tuple, dict[str, int]]] = {}  # ticker -> (what its rules were worked out from, the rules it matches)
_MATCHING = threading.Lock()


def forget_matches() -> None:
    with _MATCHING:
        _MATCHED.clear()


def _matches(symbol: str, series: dict, *, week_over: bool) -> dict[str, int]:
    """matches_now, kept until the ticker's own prices or the week's end change what it reads: nearly all of a board's time (13,5 of 14 seconds for
    59 tickers, 31/12/2026). One at a time, so a second reader finds what the first worked out instead of slowing it down."""
    digest = hashlib.sha256()
    for name in sorted(series):
        digest.update(name.encode() + ("\n".join(series[name]).encode() if name == "days" else array("d", series[name]).tobytes()))
    key = (week_over, digest.digest())
    with _MATCHING:
        kept = _MATCHED.get(symbol)
        if kept is None or kept[0] != key:
            kept = _MATCHED[symbol] = (key, matches_now(series, week_over=week_over))
        return dict(kept[1])


def rules_board(data_dir: Path, symbols: list[str], bars: Callable[[str], list], checks: dict | None, now: datetime) -> dict:
    """bars(symbol) -> (day, high, low, close, volume) of the price store. rows: the clear rules each ticker matches, a lasting state at the last
    session, an event within the longest horizon it is clear at. now: Vietnam's clock."""
    rules, store, charts = clear_rules(checks), PriceHistoryStore(Path(data_dir)), ChartStore(Path(data_dir))
    read = {s: [(d, float(c)) for d, c in (store.read(s) or {}).get("closes") or [] if float(c) > 0] for s in symbols}
    newest = max((c[-1][0] for c in read.values() if c), default=None)
    rows, short, no_candles = [], [], []
    friday = None if newest is None else (d := date.fromisoformat(newest)) + timedelta(days=4 - d.weekday())
    week_over = friday is not None and now >= datetime.combine(friday, time(15), now.tzinfo)
    for symbol in symbols:
        closes = read[symbol]
        if not closes or closes[-1][0] != newest:
            continue
        series, whole = ticker_candles(closes, (charts.read(symbol, "1D") or {}).get("bars") or [], bars(symbol))
        if len(series["close"]) < 250:
            short.append(symbol)
            continue
        if not whole:
            no_candles.append(symbol)
        found = [{"id": rule, "ago": ago, "on": series["days"][-1 - ago]} for rule, ago in _matches(symbol, series, week_over=week_over).items()
                 if rule in rules and (whole or rule not in BY_CANDLE) and (rules[rule]["state"] or ago < max(int(h) for h in rules[rule]["gaps"]))]
        value = sum(c * 1000 * v for c, v in zip(series["close"][-20:], series["volume"][-20:])) / 20 if whole else None
        rows.append({"symbol": symbol, "close": closes[-1][1], "thin": None if value is None else value < MIN_VALUE, "matches": sorted(found, key=lambda m: list(rules).index(m["id"]))})
    for rule in rules.values():
        rule["matched"] = sum(m["id"] == rule["id"] for r in rows for m in r["matches"])
        rule["common"] = shared(rule["matched"], len(rows))

    worse = own_worse({r["symbol"]: [m["id"] for m in r["matches"]] for r in rows}, rules)
    return {"date": newest, "month": (checks or {}).get("month"), "rules": {k: v for k, v in rules.items() if k not in COMPARED}, "compared": [v["text"] for k, v in rules.items() if k in COMPARED],
            "rows": sorted(rows, key=lambda r: (-n if (n := len(worse[r["symbol"]])) >= MANY_OWN else 0, r["symbol"])), "short": short, "no_candles": no_candles,
            "missing": [s for s in symbols if not read[s] or read[s][-1][0] != newest]}


def ticker_rules(data_dir: Path, symbol: str, bars: Callable[[str], list], checks: dict | None, now: datetime, board: dict) -> dict:
    """One ticker's clear rules for Sáu bước trước khi mua. Whether a rule is shared by the market is always read from the watched list's board,
    so a ticker off the list is told the same way. reason: no_checks, no_price (none at the board's session) or short."""
    row, whole = next((r for r in board["rows"] if r["symbol"] == symbol), None), symbol not in board["no_candles"]
    if not board["month"]:
        return {"reason": "no_checks"}
    if row is None:
        alone = rules_board(data_dir, [symbol], bars, checks, now)
        if not alone["date"] or (board["date"] and alone["date"] != board["date"]):
            return {"reason": "no_price"}
        if not alone["rows"]:
            return {"reason": "short"}
        row, whole = alone["rows"][0], not alone["no_candles"]
    return {"reason": None, "symbol": symbol, "of": len(board["rows"]), "candles": whole, "thin": row["thin"], "matches": row["matches"],
            "rules": {m["id"]: board["rules"][m["id"]] for m in row["matches"]}}


def save_board(data_dir: Path, board: dict) -> str:
    """Keep what each ticker matched at the board's session; the same session again takes the place of the first."""
    if not board["date"] or not board["month"] or not board["rows"]:
        return "nothing"
    folder = Path(data_dir) / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{board['date']}.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"date": board["date"], "month": board["month"], "rules": list(board["rules"]), "no_candles": board["no_candles"],
                               "rows": {r["symbol"]: [m["id"] for m in r["matches"]] for r in board["rows"]}}, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
    for old in sorted(folder.glob("*.json"))[:-KEPT]:
        old.unlink()
    return "ok"


def kept_boards(data_dir: Path) -> Iterator[dict]:
    """The boards kept, newest first; an unreadable file is passed over."""
    for path in sorted((Path(data_dir) / FOLDER).glob("*.json"), reverse=True):
        try:
            yield json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue


def board_before(data_dir: Path, day: str | None) -> dict | None:
    """The newest board kept from before `day`."""
    return next((b for b in kept_boards(data_dir) if day and b["date"] < day), None)


def board_changes(board: dict, before: dict | None) -> dict | None:
    """What came and went since the board kept before: a state that holds now and did not, or the other way round; an event dated after that
    session. An event only growing old is not told as gone. Left out: a ticker or rule not on both boards, a candle rule without candles on either."""
    if before is None:
        return None
    came, gone, unread = {}, {}, {*board["no_candles"], *before["no_candles"]}
    for row in board["rows"]:
        was = before["rows"].get(row["symbol"])
        if was is None:
            continue
        now = {m["id"]: m for m in row["matches"]}
        for rule in board["rules"]:
            if rule not in before["rules"] or (rule in BY_CANDLE and row["symbol"] in unread):
                continue
            if rule in now and (rule not in was if rule in STATES else now[rule]["on"] > before["date"]):
                came.setdefault(rule, []).append(row["symbol"])
            elif rule in STATES and rule in was and rule not in now:
                gone.setdefault(rule, []).append(row["symbol"])
    return {"since": before["date"], "came": came, "gone": gone}
