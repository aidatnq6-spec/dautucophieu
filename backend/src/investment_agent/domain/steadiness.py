"""Cổ phiếu bền bỉ 3 năm (spec 2026-12-26 WI buổi 4): over the last 36 finished months, in how many of the 25 twelve-month periods a ticker rose more
than VN-Index, and its deepest fall. Adjusted closes from the store; a month without a price is a reason, never filled in."""

from datetime import date

MONTHS, PERIOD = 36, 12
WINDOWS = MONTHS - PERIOD + 1
MANY, HALF = 20, 13  # of the 25 periods: from four in five, more than half
MILD, DEEP = 0.30, 0.50


def index_months(points: list[tuple[date, float]], today: date) -> dict[str, tuple[str, float]]:
    """{month: (its last session, close)} of the finished months."""
    out: dict[str, tuple[str, float]] = {}
    for day, value in sorted(points):
        if (day.year, day.month) < (today.year, today.month):
            out[f"{day:%Y-%m}"] = (day.isoformat(), float(value))
    return out


def _dmy(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def steadiness(closes: list, index: dict[str, tuple[str, float]]) -> dict:
    """{beat, windows, fall, from, to} or {reason}. The store is refreshed about weekly, so the last month may be the one before the index's."""
    if not closes:
        return {"reason": "Chưa có giá dài hạn"}
    if len(index) <= MONTHS:
        return {"reason": "Chưa đủ 3 năm VN-Index"}
    last, known = closes[-1][0], sorted(index)
    covered = [m for m in known if index[m][0] <= last]
    if known[-2] not in covered:
        return {"reason": f"Giá dài hạn chỉ tới {_dmy(last)}"}
    months = covered[-MONTHS - 1:]
    start, end = index[months[0]][0], index[months[-1]][0]
    if len(months) <= MONTHS or closes[0][0][:7] > months[0]:
        return {"reason": f"Chưa đủ 3 năm giá (có từ {_dmy(closes[0][0])})"}
    ends: dict[str, float] = {}
    peak = fall = 0.0
    for day, value in closes:
        price = float(value)
        if months[0] <= day[:7] <= months[-1]:
            ends[day[:7]] = price
        if start <= day <= end:
            peak = max(peak, price)
            fall = max(fall, 1 - price / peak)
    gap = next((m for m in months if m not in ends), None)
    if gap:
        return {"reason": f"Không có giá tháng {gap[5:]}/{gap[:4]}"}
    beat = sum(ends[b] / ends[a] > index[b][1] / index[a][1] for a, b in zip(months, months[PERIOD:]))
    return {"beat": beat, "windows": WINDOWS, "fall": f"{fall:.4f}", "from": months[0], "to": months[-1]}


def levels(view: dict) -> tuple[str, str]:
    beat, fall = view["beat"], float(view["fall"])
    return ("most" if beat >= MANY else "half" if beat >= HALF else "few"), ("mild" if fall < MILD else "mid" if fall <= DEEP else "deep")
