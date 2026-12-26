"""Cổ phiếu của bạn theo pha kinh tế (spec 2026-12-26 WI buổi 3): how much of the stocks held sits in the sectors the lesson names for each phase of Đồng hồ
đầu tư, beside how often those sectors really beat the market in such years. A sector may belong to several phases, so the shares do not add up to one.
Describes; never says what to buy or sell. Personal data; never sent to a model."""

from decimal import ROUND_HALF_UP, Decimal


def _r(part: Decimal, whole: Decimal) -> str:
    return str((part / whole).quantize(Decimal("0.0001"), ROUND_HALF_UP))


def _beta(priced: dict[str, Decimal], betas: dict[str, str]) -> dict:
    counted = {s: v for s, v in priced.items() if betas.get(s) is not None}
    total = sum(counted.values(), Decimal(0))
    part = lambda f: _r(sum((v for s, v in counted.items() if f(Decimal(betas[s]))), Decimal(0)), total) if total else None  # noqa: E731
    return {"defensive": part(lambda b: b < 1), "aggressive": part(lambda b: b > 1), "missing": sorted(set(priced) - set(counted))}


def phase_stocks(clock_out: dict, *, values: dict[str, Decimal | None], sectors: dict[str, str], betas: dict[str, str]) -> dict:
    """clock_out: investment_clock.clock(); values: market value of each ticker held; sectors: ticker -> ICB level-2 name."""
    now = clock_out["hien_tai"]
    phase = now and (now["pha"] or now["nghieng"])
    priced = {s: v for s, v in values.items() if v is not None and v > 0}
    total = sum(priced.values(), Decimal(0))
    out = {"status": "ok" if total else "no_prices" if values else "no_stocks", "now": {"phase": phase, "leaning": now["pha"] is None, "period": now["ten"]} if phase else None,
           "phases": [], "unpriced": sorted(set(values) - set(priced)), "unsorted": sorted(s for s in priced if s not in sectors), "beta": _beta(priced, betas)}
    if not total:
        return out
    record = {r["nganh"]: r["pha"] for r in clock_out["nganh"]}
    for name, lesson in clock_out["cac_pha"].items():
        rows = []
        for sector in lesson["nganh"]:
            held = {s: v for s, v in priced.items() if sectors.get(s) == sector}
            if held:
                past = record.get(sector, {}).get(name) or {"hon": 0, "so_nam": 0}
                rows.append((sum(held.values()), {"name": sector, "share": _r(sum(held.values()), total), "symbols": sorted(held), "beat": past["hon"], "years": past["so_nam"]}))
        rows.sort(key=lambda r: (-r[0], r[1]["name"]))
        out["phases"].append({"phase": name, "gdp": lesson["gdp"], "cpi": lesson["cpi"], "share": _r(sum((v for v, _ in rows), Decimal(0)), total), "sectors": [r for _, r in rows]})
    return out
