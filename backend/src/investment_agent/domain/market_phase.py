"""Điều chỉnh hay đảo chiều (spec 2026-12-11): VN-Index's change since the last close of last year, its fall from the highest close of
the past year, the deepest close since that peak, and the six-month direction of rates (Mốc chu kỳ lãi suất) side by side. The depth
bands are the usual market convention (under 10% a dip, 10% to under 20% a correction, 20% or more a bear market). Descriptive only:
the app does not say whether a fall is a correction or a reversal."""

from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

PEAK_WINDOW = timedelta(days=365)
CORRECTION, BEAR = Decimal("-0.10"), Decimal("-0.20")
Q = Decimal("0.0001")


def _ratio(a: Decimal, b: Decimal) -> str:
    return str((a / b - 1).quantize(Q, ROUND_HALF_UP))


def band(depth: Decimal) -> str:
    return "bear" if depth <= BEAR else "correction" if depth <= CORRECTION else "dip"


def market_phase(closes: list[tuple[datetime, float]], *, cycle: dict, today: date) -> dict:
    points = [(t.date() if isinstance(t, datetime) else t, Decimal(str(c))) for t, c in closes if c]
    if not points:
        return {"status": "missing"}
    last_day, last = points[-1]
    before = [p for p in points if p[0].year < last_day.year]
    year = None
    if before and before[-1][0].year == last_day.year - 1:
        base_day, base = before[-1]
        year = {"base_date": base_day.isoformat(), "base": str(base), "date": last_day.isoformat(), "close": str(last),
                "change": _ratio(last, base)}
    recent = [p for p in points if p[0] >= last_day - PEAK_WINDOW]
    peak_day, peak = max(recent, key=lambda p: (p[1], p[0]))
    trough_day, trough = min((p for p in recent if p[0] >= peak_day), key=lambda p: (p[1], p[0]))
    deepest = trough / peak - 1
    return {"year": year, "peak": {"date": peak_day.isoformat(), "close": str(peak)}, "now": _ratio(last, peak),
            "deepest": {"date": trough_day.isoformat(), "close": str(trough), "depth": _ratio(trough, peak)},
            "band": band(deepest), "rates": {"basis": cycle.get("basis"), "phase": cycle.get("phase")}, "date": last_day.isoformat()}
