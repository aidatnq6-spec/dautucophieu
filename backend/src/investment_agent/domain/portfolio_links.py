"""Các mã của bạn có trùng nhau không, và beta danh mục (My Portfolio buổi 4): how closely the stocks held move together, what spreading the money saved, and how hard the whole
moves with VN-Index. A move is between two VN-Index sessions in a row, both with an adjusted close; a gap is never bridged. The past only; it never says to buy or sell."""

from decimal import ROUND_HALF_UP, Decimal
from itertools import combinations
from statistics import fmean

WINDOW, MIN_MOVES = 250, 120  # sessions looked at; fewer common ones than this say nothing
TWIN = Decimal("0.60")        # owner, 26/12/2026
FEWEST, LOW, HIGH = 4, 5, 8   # the lesson: under 4 is too few, 5 to 8 is the usual size, over 8 is too many to look after
YEAR = 250


def _s(v, places: str = "0.01") -> str:
    v = Decimal(repr(v) if isinstance(v, float) else v).quantize(Decimal(places), ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def moves(closes: dict[str, dict[str, float]], index: dict[str, float], *, window: int = WINDOW) -> dict:
    """{index: {day: move}, stocks: {symbol: {day: move}}} over the last `window` sessions of VN-Index."""
    days = sorted(index)[-window - 1:]
    steps = list(zip(days, days[1:]))
    walk = lambda c: {b: c[b] / c[a] - 1 for a, b in steps if c.get(a, 0) > 0 and c.get(b, 0) > 0}  # noqa: E731
    return {"index": walk(index), "stocks": {s: walk(c) for s, c in closes.items()}}


def _link(a: dict[str, float], b: dict[str, float]) -> tuple[float, float] | None:
    """(correlation, slope of a on b); None on too few common sessions or a price that never moved."""
    days = a.keys() & b.keys()
    if len(days) < MIN_MOVES:
        return None
    x, y = [b[d] for d in days], [a[d] for d in days]
    mx, my = fmean(x), fmean(y)
    sxx, syy = sum((v - mx) ** 2 for v in x), sum((v - my) ** 2 for v in y)
    if not sxx or not syy:
        return None
    sxy = sum((p - mx) * (q - my) for p, q in zip(x, y))
    return sxy / (sxx * syy) ** 0.5, sxy / sxx


def _swing(values: list[float]) -> float:
    m = fmean(values)
    return (sum((v - m) ** 2 for v in values) / (len(values) - 1) * YEAR) ** 0.5


def beta_level(beta: Decimal | None) -> str | None:
    """The lesson's four marks (My Portfolio buổi 5): over 1.2 attacks, 1.0 to 1.2 is the market, 0.8 to 1.0 is low, under 0.8 defends."""
    return None if beta is None else "attack" if beta > Decimal("1.2") else "market" if beta >= 1 else "low" if beta >= Decimal("0.8") else "defend"


def twins_of(symbol: str, held: list[str], m: dict) -> list[dict]:
    """The held stocks this one moves with at TWIN or more, closest first."""
    own, out = m["stocks"].get(symbol, {}), []
    for other in held:
        if other != symbol and (link := _link(own, m["stocks"].get(other, {}))) and Decimal(_s(link[0])) >= TWIN:
            out.append({"symbol": other, "correlation": _s(link[0])})
    return sorted(out, key=lambda t: (-Decimal(t["correlation"]), t["symbol"]))


def snapshot(values: dict[str, Decimal], m: dict, *, sectors: dict[str, str], betas: dict[str, str]) -> dict:
    """values: the priced holdings, in đồng; betas: VNDirect's, measured here for a stock without one."""
    total, n = sum(values.values(), Decimal(0)), len(values)
    if not total:
        return {"count": 0, "size": None, "effective": None, "short": [], "pairs": [], "volatility": None, "sectors": [], "market_volatility": None, "beta": {"portfolio": None, "level": None, "rows": [], "missing": []}}
    weights = {s: v / total for s, v in sorted(values.items(), key=lambda x: (-x[1], x[0]))}
    stocks = {s: m["stocks"].get(s, {}) for s in weights}
    short = [{"symbol": s, "sessions": len(x)} for s, x in stocks.items() if len(x) < MIN_MOVES]
    ready = [s for s in weights if len(stocks[s]) >= MIN_MOVES]
    pairs = []
    for a, b in combinations(ready, 2):
        if link := _link(stocks[a], stocks[b]):
            r = _s(link[0])
            pairs.append({"a": a, "b": b, "correlation": r, "twin": Decimal(r) >= TWIN, "same_sector": sectors[a] == sectors[b] if a in sectors and b in sectors else None})
    pairs.sort(key=lambda p: (-Decimal(p["correlation"]), p["a"], p["b"]))

    volatility = None
    common = sorted(set.intersection(*(set(stocks[s]) for s in ready))) if ready and not short else []
    if len(common) >= MIN_MOVES:
        w = {s: float(v) for s, v in weights.items()}
        volatility = {"portfolio": _s(_swing([sum(w[s] * stocks[s][d] for s in ready) for d in common]), "0.0001"),
                      "alone": _s(sum(w[s] * _swing([stocks[s][d] for d in common]) for s in ready), "0.0001"), "sessions": len(common), "from": common[0], "to": common[-1]}

    rows, missing = [], []
    for s, w in weights.items():
        measured = None if betas.get(s) else _link(stocks[s], m["index"])
        beta = Decimal(betas[s]) if betas.get(s) else Decimal(repr(measured[1])) if measured else None
        if beta is None:
            missing.append(s)
        rows.append({"symbol": s, "weight": _s(w, "0.0001"), "beta": _s(beta) if beta is not None else None, "measured": measured is not None, "part": _s(beta * w) if beta is not None else None, "level": beta_level(beta),
                     "volatility": _s(_swing(list(stocks[s].values())), "0.0001") if s in ready else None, "index_correlation": _s(own[0]) if (own := _link(stocks[s], m["index"])) else None, "_": beta})
    beta = None if missing else sum((r["_"] * weights[r["symbol"]] for r in rows), Decimal(0))
    whole = None if beta is None else _s(beta)
    for r in rows:
        del r["_"]
    by_sector: dict[str, Decimal] = {}
    for s, w in weights.items():
        by_sector[sectors.get(s, "Chưa phân ngành")] = by_sector.get(sectors.get(s, "Chưa phân ngành"), Decimal(0)) + w
    return {"count": n, "size": "few" if n < FEWEST else "near" if n < LOW else "ok" if n <= HIGH else "many", "effective": _s(1 / sum(w * w for w in weights.values()), "0.1"),
            "short": short, "pairs": pairs, "volatility": volatility, "sectors": [{"name": k, "weight": _s(v, "0.0001")} for k, v in sorted(by_sector.items(), key=lambda x: (-x[1], x[0]))],
            "market_volatility": _s(_swing(list(m["index"].values())), "0.0001") if len(m["index"]) >= MIN_MOVES else None, "beta": {"portfolio": whole, "level": beta_level(beta), "rows": rows, "missing": missing}}


def risk_figures(series: list[dict], *, rf: Decimal | None) -> dict:
    """series: performance()["series"]; rf: a year's deposit rate as a ratio. Yearly alpha (Jensen), Sharpe and Sortino from daily moves; nothing under a year of sessions."""
    level = lambda key: [float(p[key]) for p in series]  # noqa: E731
    walk = lambda v: [b / a - 1 for a, b in zip(v, v[1:]) if a > 0]  # noqa: E731
    own, market = walk(level("portfolio")), walk(level("vnindex"))
    if len(own) < YEAR or len(own) != len(market):
        return {"sessions": len(own), "needed": YEAR, "reason": "short"}
    if rf is None:
        return {"sessions": len(own), "needed": YEAR, "reason": "no_rate"}
    link = _link(dict(enumerate(own)), dict(enumerate(market)))
    if link is None:
        return {"sessions": len(own), "needed": YEAR, "reason": "still"}
    free, swing = float(rf), _swing(own)
    down = (sum(min(0.0, v - free / YEAR) ** 2 for v in own) / len(own) * YEAR) ** 0.5
    over = fmean(own) * YEAR - free
    return {"sessions": len(own), "needed": YEAR, "reason": None, "from": series[0]["date"], "to": series[-1]["date"], "beta": _s(link[1]), "volatility": _s(swing, "0.0001"),
            "market_volatility": _s(_swing(market), "0.0001"), "alpha": _s(over - link[1] * (fmean(market) * YEAR - free), "0.0001"), "sharpe": _s(over / swing) if swing else None,
            "sortino": _s(over / down) if down else None, "rf": _s(rf, "0.0001")}
