"""Giá vàng theo ngày (owner, 29/12/2026): what each kind costs to buy and brings when sold, and the days kept of both. Only prices that
were read are here: a day without one is absent, and the shops' selling prices start on 29/12/2026, when they were first kept."""

from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from investment_agent.market.gold_price import gold_history, gold_prices, gold_sell_history, shop_of
from investment_agent.market.sjc_year_end import sjc_days

SJC_LONG = "Vàng miếng SJC (CafeF)"  # the only one kept since 02/2025
CHI_A_LUONG = 10
SHOWN = Decimal("0.001")  # one decimal of a percent, rounded here: the page cuts what is beyond it


def _row(kind: str, price: dict, as_of: str, kept: dict[str, str]) -> dict:
    buy, sell = Decimal(price["buy"]), Decimal(price["sell"]) if price.get("sell") else None
    earlier = max((d for d in kept if d < as_of[:10]), default=None)
    return {"kind": kind, "shop": shop_of(kind), "buy": price["buy"], "sell": price.get("sell"),
            "spread": None if sell is None else str(sell - buy),
            "spread_ratio": None if sell is None else str(((sell - buy) / buy).quantize(SHOWN, ROUND_HALF_UP)),
            "as_of": as_of, "before": None if earlier is None else {"date": earlier, "buy": str(buy - Decimal(kept[earlier]))}}


def gold_view(data_dir: Path) -> dict:
    """{"rows": the latest table, "series": [{"kind", "days": [[day, buy, sell or None]]}]}, đồng per chỉ, the long SJC series first."""
    now, buys, sells = gold_prices(data_dir), gold_history(data_dir), gold_sell_history(data_dir)
    rows = [_row(k, p, p.get("as_of") or now["as_of"], buys.get(k, {})) for k, p in (now.get("kinds") or {}).items()]
    per_chi = lambda v: str((Decimal(v) / CHI_A_LUONG).quantize(Decimal(1), ROUND_HALF_UP))  # noqa: E731
    sjc = [[d, per_chi(p["buy"]), per_chi(p["sell"])] for d, p in sorted(sjc_days(data_dir).items())]
    series = [{"kind": SJC_LONG, "days": sjc}] if sjc else []
    series += [{"kind": k, "days": [[d, v, sells.get(k, {}).get(d)] for d, v in sorted(buys[k].items())]} for k in [r["kind"] for r in rows] if buys.get(k)]
    return {"rows": rows, "series": series}
