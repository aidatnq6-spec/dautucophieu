"""Mua thêm khi đang lỗ (My Portfolio buổi 3, mục 1.2; owner, 26/12/2026): the lesson calls putting more money into a falling holding, with nothing else to say for
it, averaging a mistake. Every such buy in the ledger, how far under the cost it was made, whether a reason was written, whether the thesis had already broken, and
what the price did after, beside the other buys. Describes; never an order. Personal data, computed on the owner's machine.

Loss is the day's adjusted close against the average adjusted close of the buys before it, as in Hậu kiểm: a bonus issue is not a fall."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from investment_agent.domain.hindsight import EMPTY, _Book, _group, _horizon, _r, _Series
from investment_agent.domain.ledger import Trade
from investment_agent.domain.thesis import KINDS

UNDER = Decimal("0.05")  # nearer the cost than this is not a holding in loss


def thesis_on(theses: list[dict], symbol: str, on: date) -> dict:
    """none: no thesis open that day. broken: the first condition already broken by then. held: open, none broken."""
    day, open_ = on.isoformat(), False
    broken = []
    for t in theses:
        if t["symbol"] != symbol or not t.get("created_on") or t["created_on"] > day or (t.get("closed_on") and t["closed_on"] < day):
            continue
        open_ = True
        met = [c for c in t["conditions"] if c.get("status") == "broken"] + [h for h in t.get("history", []) if h.get("type") == "hold"]
        broken += [(c["broken_on"], c["kind"]) for c in met if c.get("broken_on") and c["broken_on"] <= day]
    if broken:
        first, kind = min(broken)
        return {"state": "broken", "label": KINDS[kind][0] if kind in KINDS else kind, "on": first}
    return {"state": "held" if open_ else "none", "label": None, "on": None}


def _loss(book: _Book, series: dict, symbol: str, on: date, *, before: bool) -> Decimal | None:
    """How far the close stands from the cost, or None when nothing is held or a price is missing."""
    held = book.at(on, before=before).get(symbol, (0, 0))[0]
    cost, close = book.adjusted_cost(symbol, on, before=before), series.get(symbol, EMPTY).on(on)
    return close[1] / cost - 1 if held > 0 and cost and close else None


def _starts(book: _Book) -> dict[str, list[date]]:
    """The first day of each period a ticker was held."""
    out, held = {}, set()
    for day, state in zip(book.days, book.states):
        now = {s for s, (q, _) in state.items() if q > 0}
        for s in now - held:
            out.setdefault(s, []).append(day)
        held = now
    return out


def average_downs(events, *, closes: dict, index: list, journal: list[dict], theses: list[dict], today: date) -> dict:
    series, idx = {s: _Series(p, today, 1000) for s, p in closes.items()}, _Series(index, today, 1)
    book = _Book(list(events), series)
    starts, wrote = _starts(book), {j["ledger_event_id"] for j in journal if j.get("ledger_event_id") and j.get("reason")}
    days: dict[tuple[date, str], list[Trade]] = {}
    for e in book.events:
        if isinstance(e, Trade) and e.type == "buy":
            days.setdefault((e.effective_at, e.security_id), []).append(e)
    rows, kinds, unknown = [], [], 0
    for (day, symbol), buys in sorted(days.items()):
        after = _horizon(series.get(symbol, EMPTY), idx, day, 6, today)
        if book.at(day, before=True).get(symbol, (0, 0))[0] <= 0:
            kinds.append(("first", after))
            continue
        loss = _loss(book, series, symbol, day, before=True)
        if loss is None:
            unknown += 1
            continue
        if loss > -UNDER:
            kinds.append(("other", after))
            continue
        kinds.append(("down", after))
        start = max(d for d in starts[symbol] if d <= day)
        last, then = series[symbol].on(today), series[symbol].on(day)
        rows.append({"symbol": symbol, "date": day.isoformat(), "start": start.isoformat(), "loss": _r(loss), "outlay": format(sum(b.quantity * b.price + b.fee + b.tax for b in buys).quantize(Decimal(1), ROUND_HALF_UP), "f"),
                     "nth": 1 + sum(r["symbol"] == symbol and r["start"] == start.isoformat() for r in rows), "reason": any(b.event_id in wrote for b in buys),
                     "thesis": thesis_on(theses, symbol, day), "after": after, "since": _r(last[1] / then[1] - 1) if last and then and last[0] > then[0] else None})
    return {"under": str(UNDER), "rows": rows[::-1], "unknown": unknown, "groups": {g["key"]: g for g in _group(kinds, ("first", "down", "other"))},
            "unexplained": sum(not r["reason"] and r["thesis"]["state"] != "held" for r in rows), "broken": sum(r["thesis"]["state"] == "broken" for r in rows)}


def buying_down(events, symbol: str, *, points: list, theses: list[dict], today: date) -> dict | None:
    """For Kiểm tra trước khi mua: the ticker is held in loss now, how many times it was bought in loss in this period, and what its thesis says."""
    series = {symbol: _Series(points, today, 1000)}
    book = _Book(list(events), series)  # the whole ledger: a buy needs the cash of the events before it
    loss = _loss(book, series, symbol, today, before=False)
    if loss is None or loss > -UNDER:
        return None
    past = average_downs(events, closes={symbol: points}, index=[], journal=[], theses=[], today=today)
    start = max(_starts(book)[symbol]).isoformat()
    return {"loss": _r(loss), "nth": 1 + sum(r["start"] == start for r in past["rows"]), "thesis": thesis_on(theses, symbol, today)}
