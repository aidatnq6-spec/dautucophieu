"""Mức lời khi chỉ chia tài sản rồi để yên (My Portfolio buổi 1, mục 5.2; owner, 26/12/2026): what each of the lesson's four layers really earned from one year
end to the next. Public figures only; the page does the mixing. A year short of any layer is named and never filled."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

LAYERS, FIRST = ("deposit", "bond", "gold", "stocks"), 2001
NEAR = timedelta(days=10)  # a price older than this is not the price of the day
LATE = "12-22"
_Q4 = Decimal("0.0001")


def _s(v: Decimal) -> str:
    v = v.quantize(_Q4, ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def _december(index: list[tuple[date, float]]) -> dict[int, Decimal]:
    return {d.year: Decimal(str(v)) for d, v in sorted(index) if d.month == 12 and v}


def floor_years(*, deposit: dict[int, str], gold: dict[int, dict], funds: dict[str, dict], index: list[tuple[date, float]], dividends: dict[int, str], cpi: dict[int, str],
                today: date) -> dict:
    """deposit: the 12-month rate at each year end, so the rate of one year end is the return of the next year; gold: year-end {sell, buy}, the return
    between two selling prices and gold_keep what is left of it when sold back; dividends: percent of the closing index, added at the year end; funds: {code: {year:
    {nav}}}, the median of the funds priced at both year ends. The unbroken run of years up to the latest with all four."""
    closes, sells = _december(index), {y: p["sell"] for y, p in gold.items()}

    def grew(prices: dict, year: int):
        return Decimal(prices[year]) / Decimal(prices[year - 1]) - 1 if year in prices and year - 1 in prices else None

    def row(year: int) -> dict:
        rises = [Decimal(f[str(year)]["nav"]) / Decimal(f[str(year - 1)]["nav"]) - 1 for f in funds.values() if str(year) in f and str(year - 1) in f]
        paid = Decimal(dividends[year]) / 100 if year in dividends else None
        rise = grew(closes, year)
        return {"year": year, "deposit": Decimal(deposit[year - 1]) / 100 if year - 1 in deposit else None, "bond": median(rises) if rises else None,
                "gold": grew(sells, year), "gold_keep": Decimal(gold[year]["buy"]) / Decimal(sells[year]) if year in gold else None,
                "stocks": (1 + rise) * (1 + paid) - 1 if rise is not None and paid is not None else None, "dividend": paid, "funds": len(rises), "cpi": Decimal(cpi[year]) / 100 if year in cpi else None}
    last = today.year - 1  # the year under way has no year end yet
    rows = {y: row(y) for y in range(FIRST, last + 1)}
    lacking = {y: [k for k in LAYERS if r[k] is None] for y, r in rows.items()}
    newest = max((y for y in rows if not lacking[y]), default=None)
    if newest is None:
        return {"years": [], "missing": [{"year": last, "layers": lacking[last]}]}
    oldest = newest
    while oldest - 1 in rows and not lacking[oldest - 1]:
        oldest -= 1
    return {"years": [{k: _s(v) if isinstance(v, Decimal) else v for k, v in rows[y].items()} for y in range(oldest, newest + 1)],
            "missing": [{"year": y, "layers": lacking[y]} for y in range(newest + 1, last + 1)]}


def own_spans(series: list[dict], *, today: date) -> list[dict]:
    """The ledger's own return in each calendar year, newest first, on the level that leaves deposits and withdrawals out (performance()["series"]). From the last
    priced session before the year, or the first of the ledger; whole only from one year end to the next."""
    out = []
    for year in sorted({p["date"][:4] for p in series}, reverse=True):
        before, within = [p for p in series if p["date"][:4] < year], [p for p in series if p["date"][:4] == year]
        start, end = before[-1] if before else within[0], within[-1]
        if start is end:
            continue
        out.append({"year": int(year), "from": start["date"], "to": end["date"], "own": _s(Decimal(end["portfolio"]) / Decimal(start["portfolio"]) - 1),
                    "whole": bool(before) and int(year) < today.year and start["date"] >= f"{int(year) - 1}-{LATE}" and end["date"] >= f"{year}-{LATE}"})
    return out


def span_returns(year: int, start: date, end: date, *, deposit: dict[int, str], gold: dict[str, str], funds: dict[str, dict[str, str]], index: dict[date, float]) -> dict:
    """Part of a year: the price nearest before each of its two days, ten days back at most. The deposit earns its share of the days; dividends are published by
    the year only, so none are added."""
    def at(prices: dict[str, str], day: date) -> Decimal | None:
        held = max((d for d in prices if (day - NEAR).isoformat() <= d <= day.isoformat()), default=None)
        return Decimal(str(prices[held])) if held else None

    def grew(prices: dict[str, str]) -> Decimal | None:
        a, b = at(prices, start), at(prices, end)
        return b / a - 1 if a and b else None
    rises = [r for f in funds.values() if (r := grew(f)) is not None]
    saved = Decimal(str((1 + float(deposit[year - 1]) / 100) ** ((end - start).days / 365) - 1)) if year - 1 in deposit else None
    row = {"deposit": saved, "bond": median(rises) if rises else None, "gold": grew(gold), "stocks": grew({d.isoformat(): v for d, v in index.items()})}
    return {**{k: _s(v) if v is not None else None for k, v in row.items()}, "funds": len(rises), "dividend": None}


def growth_between(start: date, end: date, **days) -> dict[str, str | None]:
    """Each layer's own growth between two days of any years: span_returns chained at the year ends, no dividends."""
    level: dict[str, Decimal | None] = dict.fromkeys(LAYERS, Decimal(1))
    while start < end:
        year = start.year + (start.month == 12 and start.day == 31)
        stop = min(end, date(year, 12, 31))
        part = span_returns(year, start, stop, **days)
        level = {k: v * (1 + Decimal(part[k])) if v is not None and part[k] is not None else None for k, v in level.items()}
        start = stop
    return {k: _s(v - 1) if v is not None else None for k, v in level.items()}
