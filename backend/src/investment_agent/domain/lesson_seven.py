"""The moments DHE Bài 07 speaks of, for Kiểm chứng quy tắc kỹ thuật (spec 2026-12-27-kiem-chung-quy-tac-design.md): a weekly hinge candle still
holding the price or left by a close, a price over both short averages, and a fall under the low a rise started from. Every moment uses only
what was known on that session."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from .hinge import hinges, week_candles
from .moving_averages import sma

HELD = 5  # weeks wholly inside before the hinge is called still holding


def hinge_moments(days: list[str], high: list[float], low: list[float], close: list[float]) -> dict[str, list[int]]:
    done = week_candles([(date.fromisoformat(d), h, lo, c) for d, h, lo, c in zip(days, high, low, close)])
    out = defaultdict(list)
    series = [[w[k] for w in done] for k in (2, 3, 4)]
    out["hinge_in"] = [done[x["at"] + HELD][0] for x in hinges(*series, least=HELD)]
    for x in hinges(*series):
        if x["out"] is not None:
            out[f"hinge_{x['way']}"].append(done[x["out"]][0])
    return {k: v for k, v in out.items() if v}


def stacked(close: list[float], sessions: range) -> list[int]:
    """The sessions at which the close is over MA10 and MA10 over MA20."""
    fast, slow = sma(close, 10), sma(close, 20)
    return [i for i in sessions if slow[i] is not None and close[i] > fast[i] > slow[i]]


def start_lost(close: list[float], pivots: list[dict]) -> list[int]:
    """The first close under the low a run of rising lows began at, once at least two of them were known."""
    known = defaultdict(list)
    for p in pivots:
        if p["kind"] == "low":
            known[p["known"]].append(p["price"])
    out, chain = [], []
    for i, c in enumerate(close):
        if chain and c < chain[0]:
            if len(chain) >= 2:
                out.append(i)
            chain = []
        for price in known[i]:
            if not chain or price > chain[-1]:
                chain.append(price)
            elif price < chain[0]:
                chain = [price]
    return out
