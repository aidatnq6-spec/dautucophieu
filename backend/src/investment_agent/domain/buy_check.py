"""Kiểm tra trước khi mua: concentration after the buy, the asset pyramid after it, whether the ticker has run up lately (FOMO),
whether it has just had a burst session (phiên bùng nổ, DHE Bài 01, spec 2026-12-27), and whether it is far above its 10-week average (Bài 03).

It asks the owner to look again; it never blocks a trade or says whether to buy."""

from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .moving_averages import monday, sma, weeks

LOOKBACK = timedelta(days=92)  # about three months

# A burst (owner, 27/12/2026): up 6% or more on twice the usual volume. Past HOSE's 7% limit (a first day, an adjustment) it is no session of trading.
BURST_RISE, BURST_MOST, BURST_VOLUME, BURST_BACK, BURST_BASE = Decimal("0.06"), Decimal("0.075"), Decimal(2), 15, 20


def burst(bars: list[tuple[date, Decimal, Decimal, Decimal, int]]) -> dict:
    """The newest burst in the last BURST_BACK sessions, the half and the base of its candle, and where the last close is against them.
    bars: (day, high, low, close, volume), oldest first, adjusted prices in đồng."""
    if len(bars) <= BURST_BASE:
        return {"status": "missing"}
    last_on, last = bars[-1][0], bars[-1][3]
    for i in range(len(bars) - 1, max(BURST_BASE, len(bars) - BURST_BACK) - 1, -1):
        day, _, low, close, volume = bars[i]
        before, usual = bars[i - 1][3], Decimal(sum(b[4] for b in bars[i - BURST_BASE:i])) / BURST_BASE
        if before <= 0 or usual <= 0 or not BURST_RISE <= close / before - 1 <= BURST_MOST or volume < BURST_VOLUME * usual:
            continue
        base = min(low, before)
        half = (base + close) / 2
        whole = lambda v: str(v.quantize(Decimal(1), ROUND_HALF_UP))  # noqa: E731
        return {"status": "seen", "on": day.isoformat(), "sessions_ago": len(bars) - 1 - i, "change": str((close / before - 1).quantize(Decimal("0.0001"), ROUND_HALF_UP)),
                "volume_ratio": str((volume / usual).quantize(Decimal("0.1"), ROUND_HALF_UP)), "close": whole(close), "half": whole(half), "base": whole(base),
                "last": whole(last), "last_on": last_on.isoformat(), "place": "above" if last >= close else "upper" if last > half else "lower" if last >= base else "under"}
    return {"status": "none"}


FAR = 0.15  # above the 10-week average (owner, 27/12/2026)


def far_week(points: list[tuple[datetime, float]], now: datetime) -> dict | None:
    """The last finished week's close when it is FAR or more above the average of its last 10 weeks. None when it is not, when there are not
    ten weeks, or when the stored closes stop before last week. now: Vietnam's clock."""
    done = weeks([(t.date(), v) for t, v in points], now)
    line = sma([v for *_, v in done], 10)
    if not line or line[-1] is None or done[-1][1] < monday(now.date()) - timedelta(days=7) or done[-1][2] / line[-1] - 1 < FAR:
        return None
    i, _, close = done[-1]
    return {"on": points[i][0].date().isoformat(), "close": f"{close:.2f}", "average": f"{line[-1]:.2f}", "away": f"{close / line[-1] - 1:.4f}"}


def three_month_change(points: list[tuple[datetime, float]]) -> dict | None:
    """Last close against the last close on or before three months earlier; None when less than three months are stored."""
    if not points:
        return None
    cutoff = points[-1][0] - LOOKBACK
    earlier = [p for p in points if p[0] <= cutoff]
    if not earlier:
        return None
    then = earlier[-1]
    change = Decimal(str(points[-1][1])) / Decimal(str(then[1])) - 1
    return {"change": str(change.quantize(Decimal("0.0001"), ROUND_HALF_UP)), "from": then[0].date().isoformat()}


def buy_flags(*, ticker: dict | None, sector: dict | None, limit: str, pyramid_warnings: list[dict], stocks_over: bool,
              momentum: dict | None, fomo: str, down: dict | None = None, twins: list[dict] = (), burst: dict | None = None,
              far: dict | None = None) -> list[dict]:
    """down: average_down.buying_down(); twins: portfolio_links.twins_of(); burst: burst(); far: far_week()."""
    flags = [{"kind": "average_down", **down}] if down else []
    if ticker and ticker.get("over"):
        flags.append({"kind": "ticker", "symbol": ticker["symbol"], "weight": ticker["weight"], "limit": limit})
    if sector and sector.get("over"):
        flags.append({"kind": "sector", "sector": sector["sector"], "weight": sector["weight"], "limit": limit})
    if twins:
        flags.append({"kind": "twins", "twins": list(twins)})
    if stocks_over:
        flags.append({"kind": "stocks_layer"})
    for w in pyramid_warnings:
        flags.append({"kind": "bottom_up", "short": w["short"], "over": w["over"]})
    if momentum and Decimal(momentum["change"]) >= Decimal(fomo):
        flags.append({"kind": "fomo", "change": momentum["change"], "from": momentum["from"], "threshold": fomo})
    if far:
        flags.append({"kind": "far_week", **far})
    if burst and burst["status"] == "seen":
        flags.append({"kind": "burst", **{k: v for k, v in burst.items() if k != "status"}})
    return flags
