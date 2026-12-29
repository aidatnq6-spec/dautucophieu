"""Giá vàng theo ngày (owner, 29/12/2026): what each kind costs to buy and brings when sold, and the days kept of both. Only prices that
were read are here: a day without one is absent, and the shops' selling prices start on 29/12/2026, when they were first kept."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from statistics import median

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
    """{"rows": the latest table, "series": [{"kind", "days": [[day, buy, sell or None]]}]}, đồng per chỉ, the long SJC series first;
    "break_even": see break_even, on that series."""
    now, buys, sells = gold_prices(data_dir), gold_history(data_dir), gold_sell_history(data_dir)
    rows = [_row(k, p, p.get("as_of") or now["as_of"], buys.get(k, {})) for k, p in (now.get("kinds") or {}).items()]
    per_chi = lambda v: str((Decimal(v) / CHI_A_LUONG).quantize(Decimal(1), ROUND_HALF_UP))  # noqa: E731
    long = sjc_days(data_dir)
    sjc = [[d, per_chi(p["buy"]), per_chi(p["sell"])] for d, p in sorted(long.items())]
    series = [{"kind": SJC_LONG, "days": sjc}] if sjc else []
    series += [{"kind": k, "days": [[d, v, sells.get(k, {}).get(d)] for d, v in sorted(buys[k].items())]} for k in [r["kind"] for r in rows] if buys.get(k)]
    return {"rows": rows, "series": series, "break_even": break_even(long) if long else []}


def break_even(days: dict[str, dict], *, spans: tuple[int, ...] = (30, 90, 180, 365)) -> list[dict]:
    """Bought at the selling price on each day read and sold at the buying price exactly `days` later: how many had their money back.
    A purchase whose later day was not read is not counted. apart: how many such spans fit without overlapping, since neighbours share theirs."""
    prices = {date.fromisoformat(d): (Decimal(p["buy"]), Decimal(p["sell"])) for d, p in sorted(days.items())}
    out = []
    for span in spans:
        got = {d: prices[d + timedelta(span)][0] / sell - 1 for d, (_, sell) in prices.items() if d + timedelta(span) in prices}
        apart, after = 0, date.min
        for d in got:
            if d >= after:
                apart, after = apart + 1, d + timedelta(span)
        out.append({"days": span, "bought": len(got), "recovered": sum(v >= 0 for v in got.values()), "apart": apart,
                    "median": str(median(got.values()).quantize(SHOWN, ROUND_HALF_UP)) if got else None})
    return out
