"""Mức giảm sâu nhất từ đỉnh của đúng tỷ trọng ấy (Kịch bản phân bổ, owner, 26/12/2026): a year's closing figure hides what happened before it, and Chiến lược's
limit is a fall from the peak. Month ends only, the mix set back at every year end as in mix_outlook.past, whose Decembers these are. A month short of a layer held
is left out and counted, never filled. Public figures; the mix is personal and never sent to a model."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from statistics import median

LAYERS = ("deposit", "bond", "gold", "stocks")
_Q4 = Decimal("0.0001")


def _s(v: Decimal) -> str:
    return format(v.quantize(_Q4, ROUND_HALF_UP), "f")


def months_in_years(years: list[dict], *, deposit: dict[int, str], gold: dict[str, str], funds: dict[str, dict[str, str]], index: dict[date, float]) -> dict[str, dict]:
    """"YYYY-MM" → what each layer has grown since that year began, None where a price is missing. years: floor_years()["years"], and December is their very figure.
    gold, funds: by "YYYY-MM". The deposit earns its year's rate evenly; the median of the funds priced at both ends; VN-Index without dividends till December."""
    closes = {f"{d:%Y-%m}": Decimal(str(v)) for d, v in sorted(index.items()) if v}

    def grew(prices: dict, base: str, month: str) -> Decimal | None:
        return Decimal(prices[month]) / Decimal(prices[base]) - 1 if month in prices and base in prices else None
    out = {}
    for y in years:
        base = f"{y['year'] - 1}-12"
        for m in range(1, 12):
            month = f"{y['year']}-{m:02d}"
            rises = [r for f in funds.values() if (r := grew(f, base, month)) is not None]
            rate = deposit.get(y["year"] - 1)
            out[month] = {"deposit": Decimal(str((1 + float(rate) / 100) ** (m / 12) - 1)) if rate is not None else None, "bond": median(rises) if rises else None,
                          "gold": grew(gold, base, month), "stocks": grew(closes, base, month)}
        out[f"{y['year']}-12"] = {k: Decimal(y[k]) for k in LAYERS}
    return out


def deepest_fall(mix: dict[str, Decimal], months: dict[str, dict]) -> dict | None:
    """rate: 0 or less, from peak to trough; back: the first month at the old peak again. Crypto has no history, so the rest is read as if it were the whole."""
    covered = sum((mix[k] for k in LAYERS), Decimal(0))
    if covered <= 0 or not months:
        return None
    share = {k: mix[k] / covered for k in LAYERS if mix[k] > 0}
    first = min(months)
    start, level, missing = f"{int(first[:4]) - 1}-12", Decimal(1), 0
    levels = [(start, level)]
    for month, grown in sorted(months.items()):
        if any(grown[k] is None for k in share):
            missing += 1
            continue
        now = level * (1 + sum((w * grown[k] for k, w in share.items()), Decimal(0)))
        levels.append((month, now))
        if month.endswith("-12"):
            level = now
    peak, worst = levels[0], (Decimal(0), levels[0], levels[0])
    for at in levels:
        if at[1] > peak[1]:
            peak = at
        depth = at[1] / peak[1] - 1
        if depth < worst[0]:
            worst = (depth, peak, at)
    rate, top, low = worst
    return {"rate": _s(rate), "peak": top[0], "trough": low[0], "back": next((m for m, v in levels if m > low[0] and v >= top[1]), None), "missing": missing}


def index_fall(index: dict[date, float], *, first: int, last: int) -> dict | None:
    """VN-Index's own deepest fall by the session, for a month end still hides days."""
    held = [(d, v) for d, v in sorted(index.items()) if v and first <= d.year <= last]
    if not held:
        return None
    peak, worst = held[0], (0.0, held[0], held[0])
    for at in held:
        if at[1] > peak[1]:
            peak = at
        if at[1] / peak[1] - 1 < worst[0]:
            worst = (at[1] / peak[1] - 1, peak, at)
    return {"rate": _s(Decimal(str(worst[0]))), "peak": worst[1][0].isoformat(), "trough": worst[2][0].isoformat()}
