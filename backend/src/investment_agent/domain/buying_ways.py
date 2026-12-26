"""Mua một lần, mua đều hay mua thêm khi giảm sâu (spec 2026-12-26 WI buổi 4): the same money put into VN-Index in three ways from every past
month. Money still waiting earns each year's own deposit rate, or one rate given. Price only (no dividends, fees or tax), month-end closes, periods overlapping: what
happened, never a forecast."""

from datetime import date
from statistics import median

from .withdrawal_history import month_ends

YEARS = (3, 5, 10)
DROPS = (10, 20, 30)  # percent under the highest month end of the last twelve months
WAYS = ("lump", "monthly", "dip")
LOOKBACK = 12


def _ratio(value: float) -> str:
    return f"{round(value - 1, 4) + 0.0:.4f}"  # + 0.0: never "-0.0000"


def _next(key: str) -> str:
    year, month = int(key[:4]), int(key[5:])
    return f"{year + month // 12}-{month % 12 + 1:02d}"


def _run(closes: list[float], buys: list[int], interest: list[float]) -> tuple[float, float]:
    """(value at the end, lowest month-end value), both as a share of the whole money; buys[i]: portions bought at closes[i], one portion a month in all;
    interest[i]: the growth of waiting money in the month ending at closes[i]."""
    total = len(closes) - 1
    cash, units, lowest = float(total), 0.0, float("inf")
    for i, close in enumerate(closes):
        if i:
            cash *= interest[i]
        if i < total and buys[i]:
            # The last purchase takes whatever interest the waiting money has earned: all of it ends up invested.
            spend = cash if sum(buys[: i + 1]) >= total else cash * buys[i] / (total - sum(buys[:i]))
            units, cash = units + spend / close, cash - spend
        lowest = min(lowest, (units * close + cash) / total)
    return (units * closes[-1] + cash) / total, lowest


def _dip_buys(falls: list[bool]) -> list[int]:
    left, out = len(falls), []
    for fell in falls:
        take = min(left, 2 if fell else 1)
        out.append(take)
        left -= take
    return out


def buying_ways(points: list[tuple[date, float]], *, years: int, drop: int, rate: float | dict[int, float], today: date) -> dict:
    """points: VN-Index daily closes; rate: percent a year on the waiting money, one for every period or {year: rate}. A period with a month in a year
    without a rate is left out and counted, never given another year's."""
    ends = {k: v for k, v in month_ends(points).items() if k < f"{today:%Y-%m}"}  # the month under way has no month end yet
    keys = sorted(ends)
    base = {"years": years, "drop": drop, "from": keys[0] if keys else None, "to": keys[-1] if keys else None, "left_out": 0}
    gap = next((_next(a) for a, b in zip(keys, keys[1:]) if _next(a) != b), None)
    if gap:
        return {**base, "reason": "index_gap", "missing": gap, "periods": 0, "ways": []}
    closes, months = [ends[k] for k in keys], years * 12
    starts = range(LOOKBACK - 1, len(closes) - months)
    if not len(starts):
        return {**base, "reason": "too_short" if keys else "no_index", "missing": None, "periods": 0, "ways": []}
    yearly = [rate.get(int(k[:4])) if isinstance(rate, dict) else rate for k in keys]
    known = [s for s in starts if None not in yearly[s + 1: s + months + 1]]
    base["left_out"], starts = len(starts) - len(known), known
    if not starts:
        return {**base, "reason": "no_rates", "missing": None, "periods": 0, "ways": []}
    fell = [i >= LOOKBACK - 1 and closes[i] <= max(closes[i - LOOKBACK + 1: i + 1]) * (1 - drop / 100) for i in range(len(closes))]
    interest = [1.0 if r is None else (1 + r / 100) ** (1 / 12) for r in yearly]
    results, extra = {w: [] for w in WAYS}, 0
    for s in starts:
        window, dips = closes[s: s + months + 1], _dip_buys(fell[s: s + months])
        extra += 2 in dips
        for way, buys in (("lump", [months] + [0] * (months - 1)), ("monthly", [1] * months), ("dip", dips)):
            results[way].append((*_run(window, buys, interest[s: s + months + 1]), keys[s]))
    best = [max(results[w][i][0] for w in WAYS) for i in range(len(starts))]
    ways = []
    for way in WAYS:
        rows = results[way]
        worst, top = min(rows), max(rows)
        ways.append({"way": way, "median": _ratio(median(r[0] for r in rows)), "worst": _ratio(worst[0]), "worst_from": worst[2],
                     "best": _ratio(top[0]), "best_from": top[2], "lost": sum(r[0] < 1 for r in rows), "lowest": _ratio(min(r[1] for r in rows)),
                     "won": sum(abs(r[0] - b) < 1e-9 for r, b in zip(rows, best))})
    return {**base, "reason": None, "missing": None, "periods": len(starts), "separate": (len(starts) - 1) // months + 1, "with_dip": extra,
            "first": keys[starts[0]], "last": keys[starts[-1]], "ways": ways}
