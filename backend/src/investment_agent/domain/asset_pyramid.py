"""Tháp tài sản: the owner's financial assets as layers built from the bottom up, each against a target share of what is left after
the protected reserve. Gold 10–15% (VWA), bonds up to 10%, stocks by risk group, crypto up to 5%, deposits take the remainder.

It describes and flags; it never names a ticker or tells the owner to buy or sell."""

from decimal import ROUND_HALF_UP, Decimal

ORDER = ("reserve", "cash", "deposit", "bond", "gold", "stocks", "crypto")  # bottom to top; cash shares the deposit target
GOLD, BOND_MAX, CRYPTO_MAX, STOCK_BAND = (Decimal("0.10"), Decimal("0.15")), Decimal("0.10"), Decimal("0.05"), Decimal("0.05")
# Owner, 21/11/2026: stocks at market price move the shares every session, so a layer is short or over only once it is more than this
# share of the base outside its range; the gap is still measured to the edge of the range.
TOLERANCE = Decimal("0.01")


def _r(value: Decimal) -> str:
    return "0" if value == 0 else str(value.quantize(Decimal("0.01"), ROUND_HALF_UP))


def targets(stock_ratio: Decimal) -> dict[str, tuple[Decimal, Decimal]]:
    """Target share ranges of the base (total less the protected reserve and 12-month needs)."""
    top = stock_ratio + GOLD[1] + BOND_MAX + CRYPTO_MAX
    return {"deposit": (max(Decimal(0), 1 - top), max(Decimal(0), 1 - stock_ratio - GOLD[0])),
            "bond": (Decimal(0), BOND_MAX), "gold": GOLD, "stocks": (max(Decimal(0), stock_ratio - STOCK_BAND), stock_ratio),
            "crypto": (Decimal(0), CRYPTO_MAX)}


def asset_pyramid(amounts: dict[str, Decimal], *, deductions: Decimal, stock_ratio: Decimal) -> dict:
    """amounts: đồng per layer id in ORDER (reserve is the amount set aside). Status per layer: fixed (reserve), short, ok or over;
    gap is how far outside the range, in đồng. A warning names each short layer that sits below a layer already over its target."""
    total = sum(amounts.values(), Decimal(0))
    base = max(total - deductions, Decimal(0))
    ranges = targets(stock_ratio)
    out = []
    for layer in ORDER:
        amount = amounts.get(layer, Decimal(0))
        if layer in ("reserve", "cash"):
            share = amount / base if layer == "cash" and base > 0 else None
            out.append({"id": layer, "amount": format(amount, "f"), "target_min": None, "target_max": None, "gap": None,
                        "share": str(share.quantize(Decimal("0.0001"), ROUND_HALF_UP)) if share is not None else None,
                        "status": "fixed" if layer == "reserve" else "with_deposit"})
            continue
        low, high = ranges[layer]
        held = amount + (amounts.get("cash", Decimal(0)) if layer == "deposit" else 0)  # deposits are judged together with cash
        share = held / base if base > 0 else None
        status, gap = "ok", None
        if share is not None and share < low - TOLERANCE:
            status, gap = "short", (low * base - held)
        elif share is not None and share > high + TOLERANCE:
            status, gap = "over", (held - high * base)
        out.append({"id": layer, "amount": format(amount, "f"), "share": str(share.quantize(Decimal("0.0001"), ROUND_HALF_UP)) if share is not None else None,
                    "target_min": _r(low), "target_max": _r(high), "status": status,
                    "gap": format(gap.quantize(Decimal(1), ROUND_HALF_UP), "f") if gap is not None else None,
                    **({"with_cash": True} if layer == "deposit" else {})})
    warnings = []
    for i, layer in enumerate(out):
        if layer["status"] == "short":
            over = [above["id"] for above in out[i + 1:] if above["status"] == "over"]
            if over:
                warnings.append({"short": layer["id"], "over": over})
    return {"total": format(total, "f"), "base": format(base, "f"), "layers": out, "warnings": warnings, "tolerance": str(TOLERANCE),
            "funding": _funding(out, cash=amounts.get("cash", Decimal(0)), stock_room=max(ranges["stocks"][1] * base - amounts.get("stocks", Decimal(0)), Decimal(0)),
                                stock_to_min=max(ranges["stocks"][0] * base - amounts.get("stocks", Decimal(0)), Decimal(0)))}


SOURCES = ("deposit", "bond", "gold", "crypto")  # layers whose surplus above the ceiling can be moved; deposits count with cash


def _funding(layers: list[dict], *, cash: Decimal, stock_room: Decimal, stock_to_min: Decimal = Decimal(0)) -> dict:
    """Owner's rule (27/10/2026): money above a layer's ceiling first fills layers below their minimum, bottom up; only the rest is
    for more stocks, capped by the room left in the stock target. Cash already in the brokerage account is used first. stock_to_min:
    how far the stocks are below the target's minimum, shown beside the room to its maximum (21/11/2026)."""
    by_id = {l["id"]: l for l in layers}
    surplus = {i: Decimal(by_id[i]["gap"]) if by_id[i]["status"] == "over" else Decimal(0) for i in SOURCES}
    pool = left = sum(surplus.values(), Decimal(0))
    fills = []
    for i in SOURCES:
        if by_id[i]["status"] == "short" and left > 0:
            take = min(Decimal(by_id[i]["gap"]), left)
            fills.append({"id": i, "amount": format(take, "f")})
            left -= take
    room = stock_room.quantize(Decimal(1), ROUND_HALF_UP)
    buyable = min(left, room)
    from_cash = min(cash, buyable)
    return {"sources": [{"id": i, "surplus": format(surplus[i], "f")} for i in SOURCES], "pool": format(pool, "f"), "fills": fills,
            "left_for_stocks": format(left, "f"), "stock_room": format(room, "f"), "buyable": format(buyable, "f"),
            "stock_to_min": format(stock_to_min.quantize(Decimal(1), ROUND_HALF_UP), "f"),
            "from_cash": format(from_cash, "f"), "to_raise": format(buyable - from_cash, "f")}


def new_money(amounts: dict[str, Decimal], *, deductions: Decimal, stock_ratio: Decimal, amount: Decimal, reserve_short: Decimal = Decimal(0),
              debts: list[dict] | tuple = ()) -> dict:
    """New money from the bottom up (the owner's rule, 09/11/2026), against targets on the base with this money in it: first what the reserve lacks in cash
    that can be withdrawn now; then the loans in debts ({name, balance, rate}: those from the owner's rate up, 20/12/2026), the dearest first, whose
    money leaves the tower and so its targets; then each layer below its minimum, lowest first; then stocks up to their ceiling; deposits take the rest, as in the targets.
    Every đồng is placed. A calculation on the owner's figures: it names no ticker."""
    held = {k: amounts.get(k, Decimal(0)) for k in ORDER}
    ranges = targets(stock_ratio)
    steps, left = [], amount

    def place(layer: str, need: Decimal, why: str, into: str | None = None) -> None:
        nonlocal left
        take = min(need.quantize(Decimal(1), ROUND_HALF_UP), left)
        if take > 0:
            steps.append({"id": layer, "amount": format(take, "f"), "why": why})
            held[into or layer] += take
            left -= take

    place("reserve", reserve_short, "reserve", into="cash")  # money that can be withdrawn now, so it sits in cash, not in the fixed layer
    for loan in sorted(debts, key=lambda x: x["rate"], reverse=True):
        take = min(loan["balance"].quantize(Decimal(1), ROUND_HALF_UP), left)
        if take > 0:
            steps.append({"id": "debt", "amount": format(take, "f"), "why": "debt", "name": loan["name"], "rate": format(loan["rate"], "f")})
            left -= take
    base = max(sum(held.values(), Decimal(0)) + left - deductions, Decimal(0))  # held already has what went to the reserve
    for layer in ("deposit", "bond", "gold", "stocks", "crypto"):
        have = held[layer] + (held["cash"] if layer == "deposit" else 0)  # deposits are judged together with cash
        place(layer, ranges[layer][0] * base - have, "short")
    place("stocks", ranges["stocks"][1] * base - held["stocks"], "room")
    place("deposit", left, "rest")
    after = asset_pyramid(held, deductions=deductions, stock_ratio=stock_ratio)["layers"]
    return {"amount": format(amount, "f"), "allocated": format(amount - left, "f"), "steps": steps, "after": after}


def _dong(value: str) -> str:
    return f"{int(Decimal(value)):,}".replace(",", ".") + " đ"


def _percent(ratio: str, digits: int = 1) -> str:
    return f"{(Decimal(ratio) * 100).quantize(Decimal(1).scaleb(-digits), ROUND_HALF_UP)}".replace(".", ",") + "%"


def gold_rebalance_line(pyramid: dict | None) -> str | None:
    """Việc cần xem: the gold layer outside its 10–15% share of what is left after the reserve, with the gap in đồng; None when inside,
    or when there is nothing after the reserve. Rebalancing is by share, not by price (owner's choice, 20/11/2026)."""
    gold = next((l for l in (pyramid or {}).get("layers", ()) if l["id"] == "gold"), None)
    if gold is None or gold["share"] is None or gold["status"] not in ("short", "over"):
        return None
    span = f"{_percent(gold['target_min'], 0)[:-1]}–{_percent(gold['target_max'], 0)}"
    head = f"Vàng chiếm {_percent(gold['share'])} phần tài sản sau dự phòng"
    if gold["status"] == "short":
        return (f"{head}, dưới khoảng {span} của Tháp: thiếu {_dong(gold['gap'])}. "
                "Tái cân bằng theo tỷ trọng, không theo giá; Tiền mới tháng này đi đâu chia vào các lớp thiếu, lớp thấp trước.")
    return f"{head}, trên khoảng {span} của Tháp: vượt {_dong(gold['gap'])}. Tái cân bằng là đưa về khoảng này, không phải bán hết."
