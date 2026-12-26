"""Các mã có thay nhau tăng không (My Portfolio buổi 5, mục 2; owner, 26/12/2026): month by month, what each stock added to the books in đồng — the change of its value at the
closes, less the money put into it, plus the money it gave back (sales, dividends). The months of the last year; a month missing a price is told, not counted."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .ledger import order_key, replay

MONTHS = 12


def _s(v: Decimal, places: str = "1") -> str:
    v = v.quantize(Decimal(places), ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def _spent(events: list, start: date) -> list[tuple[date, str, Decimal]]:
    """(day, stock, money that went into it) of every event after `start`, read from what the event did to the cash."""
    ordered, out = sorted(events, key=order_key), []
    for i, e in enumerate(ordered):
        s = getattr(e, "security_id", None)
        if s and e.effective_at > start:
            out.append((e.effective_at, s, Decimal(replay(ordered[:i]).cash) - Decimal(replay(ordered[:i + 1]).cash)))
    return out


def turns(events: list, *, closes: dict[str, dict[date, float]], sessions: list[date], today: date) -> dict:
    """sessions: VN-Index's. A month runs from the last session of the one before it (or the ledger's first day) to its own last."""
    empty = {"months": [], "stocks": [], "leaders": [], "top_share": None}
    if not events:
        return empty
    began = min(e.effective_at for e in events)
    ends: dict[str, date] = {}
    for d in sorted(sessions):
        if began <= d <= today:
            ends[d.strftime("%Y-%m")] = d
    months = sorted(ends)[-MONTHS:]
    if not months:
        return empty
    before = [ends[m] for m in sorted(ends) if m < months[0]]
    marks = [before[-1] if before else None, *(ends[m] for m in months)]
    held = {d: {p.security_id: Decimal(p.quantity + p.pending_quantity) for p in replay([e for e in events if e.effective_at <= d]).positions} if d else {} for d in marks}
    spent = _spent(events, marks[0] or date.min)
    opened = [(e.effective_at, p.security_id, Decimal(p.quantity)) for e in events if e.type == "opening_balance" for p in e.positions]
    price = lambda s, d: Decimal(str(closes[s][d])) if closes.get(s, {}).get(d) else None  # noqa: E731
    rows, totals = [], {}
    for month, a, b in zip(months, marks, marks[1:]):
        inside = lambda d: (a is None or d > a) and d <= b  # noqa: E731
        came = [(d, s, q) for d, s, q in opened if inside(d)]
        symbols = {s for d in (a, b) if d for s, q in held[d].items() if q} | {s for d, s, _ in spent if inside(d)} | {s for _, s, _ in came}
        need = {(s, d) for d in (a, b) if d for s, q in held[d].items() if q} | {(s, d) for d, s, _ in came}
        missing = sorted({s for s, d in need if price(s, d) is None})
        if missing:
            rows.append({"month": month, "missing": missing, "total": None, "best": None, "worst": None, "rose": 0, "held": len(symbols)})
            continue
        value = lambda s, d: held[d].get(s, Decimal(0)) * (price(s, d) or 0) if d else Decimal(0)  # noqa: E731
        gain = {s: value(s, b) - value(s, a) - sum((m for d, x, m in spent if x == s and inside(d)), Decimal(0)) - sum((q * price(x, d) for d, x, q in came if x == s), Decimal(0)) for s in symbols}
        for s, g in gain.items():
            totals[s] = totals.get(s, Decimal(0)) + g
        named = lambda s: {"symbol": s, "gain": _s(gain[s])}  # noqa: E731
        top, low = (max(sorted(gain), key=gain.get), min(sorted(gain), key=gain.get)) if gain else (None, None)
        rows.append({"month": month, "missing": [], "total": _s(sum(gain.values(), Decimal(0))), "best": named(top) if top and gain[top] > 0 else None,
                     "worst": named(low) if low and gain[low] < 0 else None, "rose": sum(g > 0 for g in gain.values()), "held": len(gain)})
    earned = sum((g for g in totals.values() if g > 0), Decimal(0))
    stocks = sorted(totals.items(), key=lambda x: (-x[1], x[0]))
    return {"months": rows, "stocks": [{"symbol": s, "gain": _s(g)} for s, g in stocks], "leaders": sorted({r["best"]["symbol"] for r in rows if r["best"]}),
            "top_share": _s(stocks[0][1] / earned, "0.0001") if earned else None}
