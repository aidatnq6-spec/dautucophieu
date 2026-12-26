"""Thử mốc tự do bằng lịch sử (spec 2026-12-26): had the owner's capital followed VN-Index from each past month, with the same buying power
taken out at the start of every month, would it have run out? Price only (no dividends, fees or tax), the year's CPI spread evenly over its
twelve months, periods overlapping: a look at what happened, never a probability or a forecast."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

RATES = ("3", "4", "5", "6", "7")  # percent of the starting capital a year
HORIZONS = (10, 15, 20)


def month_ends(points: list[tuple[date, float]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for day, value in sorted(points):
        out[f"{day:%Y-%m}"] = float(value)
    return out


def real_growth(points: list[tuple[date, float]], cpi: list[dict]) -> dict:
    """{start, end, growth: each month's real growth factor}, from the first December both sources cover to the last; or {reason, missing}."""
    ends, rates = month_ends(points), {int(c["year"]): float(c["value"]) for c in cpi}
    if not ends:
        return {"reason": "no_index", "missing": None}
    if not rates:
        return {"reason": "no_cpi", "missing": None}
    decembers = [int(k[:4]) for k in ends if k.endswith("-12")]
    last = max((y for y in decembers if y <= max(rates)), default=None)
    first = min((y for y in decembers if y + 1 >= min(rates)), default=None)
    if first is None or last is None or last <= first:
        return {"reason": "too_short", "missing": None}
    growth, before = [], ends[f"{first}-12"]
    for year in range(first + 1, last + 1):
        if year not in rates:
            return {"reason": "cpi_gap", "missing": str(year)}
        monthly = (1 + rates[year] / 100) ** (1 / 12)
        for month in range(1, 13):
            key = f"{year}-{month:02d}"
            if key not in ends:
                return {"reason": "index_gap", "missing": key}
            growth.append(ends[key] / before / monthly)
            before = ends[key]
    return {"start": f"{first}-12", "end": f"{last}-12", "growth": growth}


def _month(start: str, plus: int) -> str:
    k = int(start[:4]) * 12 + int(start[5:7]) - 1 + plus
    return f"{k // 12:04d}-{k % 12 + 1:02d}"


def _lasts(growth: list[float], start: int, rate: float, months: int) -> int | None:
    """The number of whole months paid before a withdrawal could not be met, None when all were."""
    left, take = 1.0, rate / 1200
    for i in range(months):
        if left < take - 1e-9:
            return i
        left = (left - take) * growth[start + i]
    return None


def _try(growth: list[float], first: str, rate: float) -> dict:
    ran_out, worst = {}, None
    for years in HORIZONS:
        months = years * 12
        starts = range(len(growth) - months + 1)
        if not starts:
            ran_out[str(years)] = None
            continue
        failed = [(m, s) for s in starts if (m := _lasts(growth, s, rate, months)) is not None]
        ran_out[str(years)] = format((Decimal(len(failed)) / len(starts)).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f")
        if failed and (worst is None or min(failed) < worst):
            worst = min(failed)
    return {"ran_out": ran_out, "worst": {"years": format((Decimal(worst[0]) / 12).quantize(Decimal("0.1"), ROUND_HALF_UP), "f"),
                                          "from": _month(first, worst[1])} if worst else None}


def withdrawal_history(points: list[tuple[date, float]], cpi: list[dict], *, spending: Decimal, capital: Decimal | None) -> dict:
    """spending: đồng a month in today's money; capital: what the owner has now (its own row), None or zero when not known."""
    real = real_growth(points, cpi)
    if "reason" in real:
        return {"status": "missing", **real}
    growth, yearly = real["growth"], spending * 12
    rows = [{"rate": r, "capital": format((yearly * 100 / Decimal(r)).quantize(Decimal(1), ROUND_HALF_UP), "f"), **_try(growth, real["start"], float(r))}
            for r in RATES]
    own = None
    if capital is not None and capital > 0:
        rate = yearly * 100 / capital
        own = {"rate": format(rate.quantize(Decimal("0.01"), ROUND_HALF_UP), "f"), "capital": format(capital, "f"), **_try(growth, real["start"], float(rate))}
    return {"status": "ok", "from": real["start"], "to": real["end"], "starts": {str(y): max(len(growth) - y * 12 + 1, 0) for y in HORIZONS},
            "rows": rows, "own": own}
