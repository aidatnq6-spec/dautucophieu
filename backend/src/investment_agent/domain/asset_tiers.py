"""Tháp 5 tầng (spec 2026-12-26, Wealth Intelligence buổi 2): everything owned, on the lesson's tiers — 2 protection, 3 income, 4 growth, 5 risk
(tier 1, what one can do and who one knows, is not money). Upside down when 4 and 5 outweigh 2 and 3, the home lived in left out of the
weighing (owner, 26/12/2026). It leaves Tháp tài sản's own targets alone. Personal data; never sent to a model."""

from decimal import ROUND_HALF_UP, Decimal

from .property_book import PropertyBook

FUND_TIER = {"STOCK": (4, "equity_fund"), "BALANCED": (4, "equity_fund"), "BOND": (3, "bond")}
PROPERTY_TIER = {"live": (2, "home"), "rent": (3, "rental"), "invest": (4, "land")}
ZERO = Decimal(0)


def _s(v: Decimal) -> str:
    return format(v.quantize(Decimal(1), ROUND_HALF_UP), "f") if v else "0"


def asset_tiers(*, layers: dict[str, Decimal], bonds: list[dict] | None, stocks: list[dict], vn30: set[str] | None, book: PropertyBook | None) -> dict:
    """layers: Tháp tài sản's; bonds: the rows behind its bond layer (name, value, fund, kind), None when the layer was typed whole; stocks: symbol and
    value (None without a price); vn30 and book: None when the app has neither. missing: what has no value or no known tier."""
    parts: dict[int, dict[str, Decimal]] = {5: {}, 4: {}, 3: {}, 2: {}}
    missing: list[str] = []

    def put(place: tuple[int, str], amount: Decimal) -> None:
        tier, name = place
        if amount:
            parts[tier][name] = parts[tier].get(name, ZERO) + amount

    for layer, place in (("reserve", (2, "reserve")), ("gold", (2, "gold")), ("cash", (3, "cash")), ("deposit", (3, "deposit")), ("crypto", (5, "crypto"))):
        put(place, layers.get(layer, ZERO))
    for row in stocks:
        if row["value"] is None:
            missing.append(row["symbol"])
        elif vn30 is not None:
            put((4, "vn30") if row["symbol"] in vn30 else (5, "other_stocks"), row["value"])
    if bonds is None:
        put((3, "bond"), layers.get("bond", ZERO))
    for row in bonds or ():
        place = (3, "bond") if row["fund"] is None else FUND_TIER.get(row["kind"])
        if place is None:
            missing.append(row["name"])
        else:
            put(place, row["value"])
    for p in book.properties if book else ():
        if p.value is None:
            missing.append(p.name)
        else:
            put(PROPERTY_TIER[p.purpose], p.value)
    for p in book.policies if book else ():
        if p.kind != "life":
            continue
        value = p.surrender_value if p.surrender_value is not None else p.account_value
        if value is None:
            missing.append(p.name)
        else:
            put((2, "insurance"), value)
    for v in book.ventures if book else ():
        if v.kind == "holiday_right" and v.value is None:
            continue  # as in the whole picture: it can rarely be sold
        value = v.value if v.value is not None else v.contributed
        if value is None:
            missing.append(v.name)
        else:
            put((3, "rent_share") if v.kind == "rent_share" else (5, "ventures"), value)
    total = {tier: sum(rows.values(), ZERO) for tier, rows in parts.items()}
    everything, home = sum(total.values(), ZERO), parts[2].get("home", ZERO)
    above, below = total[4] + total[5], total[2] + total[3] - home
    reason = "no_property_book" if book is None else "no_vn30" if vn30 is None and stocks else "missing" if missing else "empty" if not above + below else None
    share = lambda v: format((v / everything).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f") if everything else None  # noqa: E731
    return {"tiers": [{"tier": t, "total": _s(total[t]), "share": share(total[t]), "parts": [{"id": k, "amount": _s(v)} for k, v in sorted(parts[t].items(), key=lambda x: -x[1])]}
                      for t in parts],
            "total": _s(everything), "home": _s(home), "above": _s(above), "below": _s(below), "inverted": above > below if reason is None else None, "reason": reason,
            "missing": missing}
