"""Cách xử lý khi sai (Elliott, Bài 21; spec 2026-12-28-song-elliott-design.md): what the owner already has in place, for each ticker held, for the day the
price goes the wrong way: the stop kept with a buy of the current holding, the conditions of an open thesis, a price alert under it. It lists; it says
nothing about selling. Personal data; never sent to a model."""

from collections.abc import Callable

from .trade_plan import plan_view


def exit_rows(periods: list[dict], entries: list, theses: list[dict], alerts: list[dict], closes: Callable[[str], list]) -> list[dict]:
    """One row per ticker held, the ones with nothing in place first. plan: the newest buy entry with a stop since the holding began, None without one;
    an entry of an earlier holding does not count. conditions: of theses still open; alerts: levels still armed on the way down."""
    out = []
    for p in periods:
        if p["end"] is not None:
            continue
        symbol, plan = p["symbol"], None
        made = [e for e in entries if e.symbol == symbol and e.kind == "buy" and e.plan and e.created_on.isoformat() >= p["start"]]
        if made:
            newest = max(enumerate(made), key=lambda x: (x[1].created_on, x[0]))[1]  # of one day's entries the later saved
            result = plan_view(newest.plan, closes(symbol))["result"]
            plan = {"on": newest.created_on.isoformat(), "stop": result.get("stop_now") or str(newest.plan.stop), "stop_on": result.get("stop_on"), "followed": result["status"] != "missing"}
        conditions = sum(len(t["conditions"]) for t in theses if t["symbol"] == symbol and t["closed_on"] is None)
        levels = [a["price"] for a in alerts if a["symbol"] == symbol and a["op"] == "below" and a["triggered_at"] is None]
        out.append({"symbol": symbol, "since": p["start"], "plan": plan, "conditions": conditions, "alerts": levels, "ready": bool(plan or conditions or levels)})
    return sorted(out, key=lambda r: (r["ready"], r["symbol"]))
