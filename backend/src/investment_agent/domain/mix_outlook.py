"""Lời kỳ vọng và lỗ tối đa của cả danh mục (My Portfolio buổi 2, bước 4 và 5; owner, 26/12/2026): what the owner expects of each layer and the loss they accept,
summed by the mix, beside what that very mix did in the years that were. An assumption stays an assumption; nothing says to buy or sell. Personal data; never
sent to a model."""

from decimal import ROUND_HALF_UP, Decimal

from pydantic import Field

from .cycle_targets import LAYERS
from .models import ContractModel

_Q4 = Decimal("0.0001")


def _s(v: Decimal) -> str:
    v = v.quantize(_Q4, ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


class LayerOutlook(ContractModel):
    """Percent of the money in the layer, a year."""
    gain: Decimal = Field(ge=-50, le=200, max_digits=6, decimal_places=2, allow_inf_nan=False)
    loss: Decimal = Field(ge=0, le=100, max_digits=5, decimal_places=2, allow_inf_nan=False)


class Outlook(ContractModel):
    deposit: LayerOutlook | None = None
    bond: LayerOutlook | None = None
    gold: LayerOutlook | None = None
    stocks: LayerOutlook | None = None
    crypto: LayerOutlook | None = None


def outlook(mix: dict[str, Decimal], typed: Outlook) -> dict:
    """mix: layer → share, 1 in all. The loss is every layer at its accepted loss at once. No sum when a layer with money has no figure."""
    held = [k for k in LAYERS if mix[k] > 0]
    missing = [k for k in held if getattr(typed, k) is None]
    parts = [{"id": k, "share": mix[k], "gain": mix[k] * getattr(typed, k).gain / 100, "loss": mix[k] * getattr(typed, k).loss / 100} for k in held if k not in missing]
    total = lambda key: _s(sum((p[key] for p in parts), Decimal(0))) if held and not missing else None  # noqa: E731
    return {"gain": total("gain"), "loss": total("loss"), "missing": missing, "parts": [{k: v if k == "id" else _s(v) for k, v in p.items()} for p in parts]}


def past(mix: dict[str, Decimal], years: list[dict]) -> dict | None:
    """years: floor_years()["years"]. The mix set back at every year end. Crypto has no yearly figures, so the rest is read as if it were the whole: covered."""
    known = [k for k in LAYERS if k != "crypto"]
    covered = sum((mix[k] for k in known), Decimal(0))
    if covered <= 0 or not years:
        return None
    share = {k: mix[k] / covered for k in known if mix[k] > 0}
    rates = [(sum((w * Decimal(y[k]) for k, w in share.items()), Decimal(0)), y) for y in years]
    level = Decimal(1)
    for rate, _ in rates:
        level *= 1 + rate
    rate, y = min(rates, key=lambda r: r[0])
    worst = {k: min(years, key=lambda x: Decimal(x[k])) for k in share}
    return {"from": years[0]["year"], "to": years[-1]["year"], "covered": _s(covered), "average": _s(Decimal(str(float(level) ** (1 / len(years)) - 1))), "losing": sum(r < 0 for r, _ in rates),
            "worst": {"year": y["year"], "rate": _s(rate), "parts": sorted(({"id": k, "points": _s(w * Decimal(y[k]))} for k, w in share.items()), key=lambda p: Decimal(p["points"]))},
            "layers": {k: {"year": w["year"], "rate": _s(Decimal(w[k]))} for k, w in worst.items()}}


def against_limit(loss: str | None, limit: Decimal | None) -> dict | None:
    """limit: percent, Chiến lược's own. over: how far past it."""
    if loss is None or limit is None:
        return None
    over = Decimal(loss) - limit / 100
    return {"limit": format(limit.normalize(), "f"), "over": _s(over) if over > 0 else None}
