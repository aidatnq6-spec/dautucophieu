"""So các Nhận định đã lưu với giá sau đó (spec 2026-12-27-ket-qua-nhan-dinh-design.md): what a ticker's adjusted close did 20 and 60 sessions after
a saved view, less VN-Index over the same days. A view is an opinion, so nothing here is called right or wrong; few views say nothing."""

from __future__ import annotations

from datetime import date
from statistics import median

HORIZONS = (20, 60)
ENOUGH = 10   # views of one strategy with a result before a middle value is told
Closes = list[tuple[str, float]]


def view_result(on: date | None, closes: Closes, index: dict[str, float]) -> dict:
    """status ok, or why not: no_start (no price was stored when it was written), no_price (that session is not in the store now), no_index.
    after: per horizon {"to", "change", "excess"}, None while the sessions have not passed; now: the same to the newest session, None on the first."""
    if on is None:
        return {"status": "no_start"}
    at = next((i for i, (d, _) in enumerate(closes) if d == on.isoformat()), None)
    if at is None:
        return {"status": "no_price"}
    if on.isoformat() not in index:
        return {"status": "no_index"}

    def move(i: int) -> dict:
        day, close = closes[i]
        change = close / closes[at][1] - 1
        level = index.get(day)
        return {"to": day, "change": round(change, 4), "excess": None if level is None else round(change - (level / index[on.isoformat()] - 1), 4)}
    passed = len(closes) - 1 - at
    return {"status": "ok", "passed": passed, "after": {str(h): move(at + h) if passed >= h else None for h in HORIZONS}, "now": move(len(closes) - 1) if passed else None}


def by_strategy(views: list[tuple[str, dict]]) -> list[dict]:
    """views: (strategy, view_result). Per strategy: how many were written, and per horizon n, with the middle excess and how many beat VN-Index
    from ENOUGH results."""
    out = []
    for strategy in dict.fromkeys(s for s, _ in views):
        mine = [r for s, r in views if s == strategy]
        told = {}
        for h in HORIZONS:
            got = [m["excess"] for r in mine if r["status"] == "ok" and (m := r["after"][str(h)]) and m["excess"] is not None]
            told[str(h)] = {"n": len(got), **({"median": round(median(got), 4), "beat": sum(v > 0 for v in got)} if len(got) >= ENOUGH else {"median": None, "beat": None})}
        out.append({"strategy": strategy, "written": len(mine), "h": told})
    return out
