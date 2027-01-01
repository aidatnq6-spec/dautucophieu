"""Dư nợ cho vay của công ty chứng khoán on Thị trường (spec 2027-01-01-du-no-margin-design.md): the loans line of every securities firm VNDirect has
(layout TT334, margin and advances on sales together: the source does not part them) beside the firms' equity, by quarter. data/margin-loans.json, read
once a day, one call a line. A cut or empty answer keeps what is stored; a firm with two figures for one quarter has none. Public data; describes only."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Callable

from investment_agent.market.vn_gdp import _read, _write, default_get

FILE = "margin-loans.json"
LINES = {"loans": 700001, "equity": 14000}
URL = ("https://api-finfo.vndirect.com.vn/v4/financial_statements?q=itemCode:{code}~modelType:89~reportType:QUARTER~fiscalDate:gte:2020-12-31"
       "&size=9999&fields=code,fiscalDate,numericValue")
FIRST = "2021-03-31"     # before it the firms in the source come and go (29 missing in quarter 3/2019)
ENOUGH = Decimal("0.9")  # owner, 01/01/2027: the firms in must have held this much of the quarter before's loans
NEAR = timedelta(days=10)
KNOWN = timedelta(days=30)  # a quarter's figures count as known this long after its end (most are up around the 20th)
DEEP = Decimal("0.15")      # a fall this far under the highest close, over once the index is this far above its low (owner, 01/01/2027)
Figures = dict[str, dict[str, str]]  # quarter's last day -> firm -> đồng


def parse(answer: str | dict) -> tuple[Figures, list[tuple[str, str]]]:
    """(figures, [(quarter, firm)] given twice with different values)."""
    body = json.loads(answer) if isinstance(answer, str) else answer
    rows = body["data"]
    if not rows or int(body.get("totalElements") or len(rows)) > len(rows):
        raise ValueError("incomplete")
    seen: dict[tuple[str, str], set[Decimal]] = defaultdict(set)
    for r in rows:
        if r.get("numericValue") is not None:
            seen[(date.fromisoformat(r["fiscalDate"][:10]).isoformat(), str(r["code"]))].add(Decimal(str(r["numericValue"])))
    out: Figures = {}
    for (day, firm), values in sorted(seen.items()):
        if len(values) == 1:
            out.setdefault(day, {})[firm] = format(next(iter(values)), "f")
    return out, [k for k, values in sorted(seen.items()) if len(values) > 1]


def refresh_margin_loans(data_dir: Path, *, get: Callable[[str], str | dict] = default_get, today: date) -> dict:
    path = Path(data_dir) / FILE
    kept = _read(path, {})
    if kept.get("read_on") == today.isoformat():
        return {"status": "fresh"}
    try:
        read = {name: parse(get(URL.format(code=code))) for name, code in LINES.items()}
    except Exception as exc:  # noqa: BLE001 - reported; what is stored stays
        return {"status": "error", "error": type(exc).__name__}
    out = {"source": URL.format(code=LINES["loans"]), "read_on": today.isoformat(), "conflicts": sum(len(c) for _, c in read.values())}
    for name, (figures, twice) in read.items():
        merged = {day: {**kept.get(name, {}).get(day, {}), **figures.get(day, {})} for day in {*kept.get(name, {}), *figures}}
        for day, firm in twice:
            merged.get(day, {}).pop(firm, None)
        out[name] = {day: dict(sorted(merged[day].items())) for day in sorted(merged)}
    _write(path, out)
    return {"status": "ok", "quarters": len(out["loans"]), "conflicts": out["conflicts"]}


def _before(day: str) -> str:
    """The last day of the quarter before."""
    d = date.fromisoformat(day)
    return (date(d.year, d.month - 2, 1) - timedelta(days=1)).isoformat()


def _sum(figures: dict[str, str], firms) -> Decimal:
    return sum((Decimal(figures[f]) for f in firms), Decimal(0))


def _q(v: Decimal) -> str:
    return format(v.quantize(Decimal("0.0001"), ROUND_HALF_UP), "f")


def _close(index: list[tuple[date, Decimal]], day: date) -> Decimal | None:
    return next((v for d, v in reversed(index) if d <= day), None) if any(day - NEAR <= d <= day for d, _ in index) else None


def deep_falls(index: list[tuple[date, Decimal]], rows: list[dict]) -> list[dict]:
    """VN-Index's falls of DEEP or more since 2021, newest first, each with the newest ratio that could be known on the day of its top."""
    path, found = [(d, v) for d, v in index if d >= date.fromisoformat(FIRST).replace(month=1, day=1)], []
    top = low = 0
    falling = False
    for i, (_, v) in enumerate(path):
        if not falling:
            if v >= path[top][1]:
                top = i
            elif v <= path[top][1] * (1 - DEEP):
                falling, low = True, i
        elif v < path[low][1]:
            low = i
        elif v >= path[low][1] * (1 + DEEP):
            found.append((top, low, True))
            falling, top = False, i
    if falling:
        found.append((top, low, False))
    rated = sorted((r for r in rows if r["ratio"] is not None), key=lambda r: r["quarter"])
    out = []
    for t, b, over in reversed(found):
        known = next((r for r in reversed(rated) if date.fromisoformat(r["quarter"]) + KNOWN <= path[t][0]), None)
        out.append({"top": path[t][0].isoformat(), "low": path[b][0].isoformat(), "fall": _q(path[b][1] / path[t][1] - 1), "over": over,
                    "known": known and {k: known[k] for k in ("quarter", "ratio")}})
    return out


def margin_loans(stored: dict, index: list[tuple[date, Decimal]]) -> dict:
    """rows: newest first. ratio: over the firms with both figures; change: over the firms in both quarters. waiting: a newest quarter too few firms are in."""
    loans, equity = stored.get("loans") or {}, stored.get("equity") or {}
    days, waiting = sorted(d for d in loans if d >= FIRST and loans[d]), None
    if days and (old := loans.get(_before(days[-1]))) and (total := _sum(old, old)) > 0 and _sum(old, old.keys() & loans[days[-1]].keys()) < ENOUGH * total:
        waiting = {"quarter": days[-1], "firms": len(loans[days[-1]])}
        days.pop()
    if not days:
        return {"reason": "no_data", "rows": [], "waiting": waiting}
    rows = []
    for day in days:
        now, old, own = loans[day], loans.get(_before(day)) or {}, equity.get(day) or {}
        both, same = [f for f in now if f in own], now.keys() & old.keys()
        base, was = _sum(own, both), _sum(old, same)
        a, b = _close(index, date.fromisoformat(_before(day))), _close(index, date.fromisoformat(day))
        rows.append({"quarter": day, "firms": len(now), "loans": format(_sum(now, now), "f"), "ratio": _q(_sum(now, both) / base) if base > 0 else None,
                     "change": _q(_sum(now, same) / was - 1) if was > 0 else None, "vnindex": _q(b / a - 1) if a and b else None})
    last, rated = rows[-1], [r for r in rows if r["ratio"] is not None]
    return {"reason": None, "rows": rows[::-1], "falls": deep_falls(index, rows), "waiting": waiting, "read_on": stored.get("read_on"), "conflicts": stored.get("conflicts", 0),
            "record": Decimal(last["loans"]) >= max(Decimal(r["loans"]) for r in rows),
            "peak": {k: p[k] for k in ("quarter", "ratio")} if (p := max(rated, key=lambda r: Decimal(r["ratio"]), default=None)) else None}


def read_margin_loans(data_dir: Path) -> dict:
    return _read(Path(data_dir) / FILE, {})
