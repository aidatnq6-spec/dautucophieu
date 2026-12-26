"""Mức lời khi chỉ chia tài sản rồi để yên (My Portfolio buổi 1, mục 5.2; owner, 26/12/2026): what each of the lesson's four layers really earned from one year
end to the next. Public figures only; the page does the mixing. A year short of any layer is named and never filled."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

LAYERS, FIRST = ("deposit", "bond", "gold", "stocks"), 2001
_Q4 = Decimal("0.0001")


def _s(v: Decimal) -> str:
    v = v.quantize(_Q4, ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def _december(index: list[tuple[date, float]]) -> dict[int, Decimal]:
    return {d.year: Decimal(str(v)) for d, v in sorted(index) if d.month == 12 and v}


def floor_years(*, deposit: dict[int, str], gold: dict[int, str], funds: dict[str, dict], index: list[tuple[date, float]], cpi: dict[int, str], today: date) -> dict:
    """deposit: the 12-month rate at each year end, so the rate of one year end is the return of the next year; gold: year-end selling prices; funds: {code: {year:
    {nav}}}, the median of the funds priced at both year ends. The unbroken run of years up to the latest with all four."""
    closes = _december(index)

    def grew(prices: dict, year: int):
        return Decimal(prices[year]) / Decimal(prices[year - 1]) - 1 if year in prices and year - 1 in prices else None

    def row(year: int) -> dict:
        rises = [Decimal(f[str(year)]["nav"]) / Decimal(f[str(year - 1)]["nav"]) - 1 for f in funds.values() if str(year) in f and str(year - 1) in f]
        return {"year": year, "deposit": Decimal(deposit[year - 1]) / 100 if year - 1 in deposit else None, "bond": median(rises) if rises else None,
                "gold": grew(gold, year), "stocks": grew(closes, year), "funds": len(rises), "cpi": Decimal(cpi[year]) / 100 if year in cpi else None}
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
