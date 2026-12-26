"""Thử tái cơ cấu (My Portfolio buổi 6): the whole account as it is, as the owner would set it, and the same holdings with only the cash changed to that level. In the lesson's own
example most of the lower beta came from its 28% of cash, not from the stocks swapped, so the third column is always there. The past only; nothing is ordered."""

from decimal import ROUND_HALF_UP, Decimal

from .portfolio_links import MIN_MOVES, WINDOW, _link, _s, _swing, beta_level, snapshot

LONG = 750  # sessions the deepest fall is read over, about three years


def _shares(values: dict[str, Decimal], total: Decimal) -> dict[str, Decimal]:
    return {s: v / total for s, v in values.items() if v > 0}


def cash_only(values: dict[str, Decimal], total: Decimal, cash: Decimal) -> dict[str, Decimal]:
    """The holdings in today's proportions, with cash as given."""
    held = sum(values.values(), Decimal(0))
    return {s: v / held * (total - cash) for s, v in values.items()} if held and total > cash else {}


def _path(shares: dict[str, Decimal], m: dict, days: list[str]) -> list[float]:
    """The account's daily moves with the shares brought back each day, cash standing still."""
    return [sum(float(w) * m["stocks"][s][d] for s, w in shares.items()) for d in days]


def _walk(steps: list[float]) -> tuple[float, float]:
    """(change over the whole, deepest fall from a peak as a positive ratio)."""
    level = peak = 1.0
    worst = 0.0
    for v in steps:
        level *= 1 + v
        peak = max(peak, level)
        worst = max(worst, 1 - level / peak)
    return level - 1, worst


def _column(values, total, m, days, *, sectors, betas) -> dict:
    shares = _shares(values, total)
    look = snapshot({s: v for s, v in values.items() if v > 0}, m, sectors=sectors, betas=betas)
    invested = sum(shares.values(), Decimal(0))
    beta = Decimal(look["beta"]["portfolio"]) * invested if look["beta"]["portfolio"] else Decimal(0) if not shares else None
    out = {"cash": _s(1 - invested, "0.0001"), "count": len(shares), "beta": _s(beta) if beta is not None else None, "level": beta_level(beta), "missing": look["beta"]["missing"],
           "twins": sum(p["twin"] for p in look["pairs"]), "pairs": len(look["pairs"]), "volatility": None, "index_correlation": None, "fall": None, "grew": None}
    if days:
        steps = _path(shares, m, days)
        link = _link(dict(zip(days[-WINDOW:], steps[-WINDOW:])), m["index"])
        grew, worst = _walk(steps)
        out |= {"volatility": _s(_swing(steps[-WINDOW:]), "0.0001"), "index_correlation": _s(link[0]) if link else None, "fall": _s(worst, "0.0001"), "grew": _s(grew, "0.0001")}
    return out


def _cost(before: dict, after: dict, *, fee: Decimal | None, tax: Decimal) -> dict:
    moved = {s: after.get(s, Decimal(0)) - before.get(s, Decimal(0)) for s in {*before, *after}}
    sold, bought = -sum((v for v in moved.values() if v < 0), Decimal(0)), sum((v for v in moved.values() if v > 0), Decimal(0))
    return {"sold": _s(sold, "1"), "bought": _s(bought, "1"), "tax": _s(sold * tax, "1"), "fee": _s((sold + bought) * fee, "1") if fee is not None else None}


def restructure(values: dict[str, Decimal], cash: Decimal, targets: dict[str, Decimal], m: dict, *, sectors: dict, betas: dict, fee: Decimal | None, tax: Decimal) -> dict:
    """values, cash: đồng; targets: percent of the whole account for each stock, the rest is cash; m: moves(..., window=LONG)."""
    total = sum(values.values(), Decimal(0)) + cash
    planned = {s: total * p / 100 for s, p in targets.items() if p > 0}
    left = total - sum(planned.values(), Decimal(0))
    plain = cash_only(values, total, left)
    names = sorted({*values, *planned})
    short = [s for s in names if len(m["stocks"].get(s, {})) < MIN_MOVES]
    days = [] if short else sorted(set(m["index"]).intersection(*(set(m["stocks"][s]) for s in names)))
    days = days if len(days) >= MIN_MOVES else []
    recent = set(sorted(m["index"])[-WINDOW:])
    near = {"index": {d: v for d, v in m["index"].items() if d in recent}, "stocks": {s: {d: v for d, v in x.items() if d in recent} for s, x in m["stocks"].items()}}
    near_days = {"index": near["index"], "stocks": m["stocks"]}

    def column(v):
        out = _column(v, total, near, [], sectors=sectors, betas=betas)
        if days:
            out |= {k: x for k, x in _column(v, total, near_days, days, sectors=sectors, betas=betas).items() if k in ("volatility", "index_correlation", "fall", "grew")}
        return out
    grew, worst = _walk([m["index"][d] for d in days]) if days else (None, None)
    orders = [{"symbol": s, "before": _s(values.get(s, Decimal(0)) / total, "0.0001"), "after": _s(planned.get(s, Decimal(0)) / total, "0.0001"),
               "money": format((planned.get(s, Decimal(0)) - values.get(s, Decimal(0))).quantize(Decimal(1), ROUND_HALF_UP), "f")} for s in names]
    return {"total": _s(total, "1"), "now": column(values), "plan": column(planned), "cash_only": column(plain), "orders": orders, "cost": _cost(values, planned, fee=fee, tax=tax), "cash_cost": _cost(values, plain, fee=fee, tax=tax),
            "short": short, "span": {"from": days[0], "to": days[-1], "sessions": len(days), "index_fall": _s(worst, "0.0001"), "index_grew": _s(grew, "0.0001")} if days else None}
