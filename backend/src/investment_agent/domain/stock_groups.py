"""Sáu nhóm cổ phiếu (My Portfolio buổi 3, mục 6.3; owner, 26/12/2026): which of the lesson's six kinds a company's own yearly statements fit. The lesson names the
kinds in words; the measures here are the app's, checked on the lesson's own examples (FPT, the banks, GAS, VNM). A company may fit several, or none. Every kind comes
with the figures that put it there; one whose figures are missing is never guessed. Describes; never says what to buy or sell."""

from decimal import ROUND_HALF_UP, Decimal

GROUPS = ("profit_growth", "sales_growth", "efficiency", "cyclical", "defensive", "mature", "recovery")
GROWTH, FLAT, ONCE = Decimal("0.15"), Decimal("0.05"), Decimal("0.10")  # a year: fast now, flat now, fast once
ROE = Decimal("0.15")
FELL, CRASHED, PAID = Decimal("-0.30"), Decimal("-0.50"), Decimal("0.40")
SHORT, LONG, CYCLE = 3, 5, 10  # years
ROA = Decimal("0.08")      # buổi 4 reads the third kind by return on assets
HALVED, BACK = Decimal("0.50"), Decimal("1.30")  # buổi 4, the sixth kind's other half: profit once under half its peak, now 30% over the low
BANK, INSURER = "Ngân hàng", "Bảo hiểm"


def _pct(v: Decimal, places: str = "1") -> str:
    v = (v * 100).quantize(Decimal(places), ROUND_HALF_UP)
    return f"{format(v, 'f').replace('.', ',').replace('-', '−')}%"


def _growth(rows: dict, key: str, end: int, years: int) -> Decimal | None:
    a, b = rows.get(end - years, {}).get(key), rows.get(end, {}).get(key)
    return Decimal(str((float(b) / float(a)) ** (1 / years) - 1)) if a and b and a > 0 and b > 0 else None


def _rows(annual: dict) -> dict[int, dict[str, Decimal]]:
    return {int(y): {k: Decimal(str(v)) for k, v in r.items() if k in ("profit", "revenue", "equity", "total_assets", "cfo", "dividends_paid") and v not in (None, "")} for y, r in annual.items()}


def _recovery(rows: dict, year: int, quarters: dict | None) -> str | None | bool:
    """Why a company looks like the lesson's turnaround (HVN); False when it does not, None when it cannot be told. The low lies in the four years before the last one, the
    peak in the five before the low; the last statement is over the low but still under the peak, and the last four quarters earned more than the four before."""
    profit = {y: r["profit"] for y, r in rows.items() if "profit" in r}
    if any(y not in profit for y in range(year - LONG, year + 1)):
        return None
    low = min(range(year - LONG + 1, year), key=lambda y: profit[y])
    before = [y for y in range(low - LONG, low) if y in profit]
    peak = max(before, key=lambda y: profit[y])
    now = profit[year]
    if profit[peak] <= 0 or profit[low] > profit[peak] * HALVED or now <= 0 or now >= profit[peak] or now < profit[low] * BACK or now <= profit[year - 1]:
        return False
    recent = [Decimal(str(v["npat"])) for _, v in sorted((quarters or {}).items())[-8:] if v.get("npat") not in (None, "")]
    if len(recent) < 8:
        return None
    if sum(recent[4:]) <= sum(recent[:4]):
        return False
    fell = "chuyển lỗ" if profit[low] < 0 else f"còn {_pct(profit[low] / profit[peak])}"
    return f"Lợi nhuận từ đỉnh {peak} {fell} năm {low}; năm {year} đã lên {_pct(now / profit[peak])} đỉnh, bốn quý gần nhất cao hơn bốn quý trước."


def stock_groups(annual: dict, *, sector: str | None, quarters: dict | None = None) -> dict:
    """annual: {year: {profit, revenue, …}} and quarters: {quarter: {npat}} as stored. Returns {year, groups: [{id, why}], missing: the kinds that could not be judged}."""
    rows = _rows(annual)
    year = max((y for y, r in rows.items() if "profit" in r), default=None)
    if year is None:
        return {"year": None, "groups": [], "missing": list(GROUPS)}
    now, groups, missing = rows[year], [], []
    get = lambda y, k: rows.get(y, {}).get(k)  # noqa: E731

    def put(kind: str, why: str) -> None:
        groups.append({"id": kind, "why": why})

    span, before = [get(y, "profit") for y in range(year - SHORT, year + 1)], get(year - 1, "equity")
    equity = (now["equity"] + before) / 2 if before and now.get("equity") else None
    if None in span or not equity or equity <= 0:
        missing.append("profit_growth")
    else:
        grew, roe = _growth(rows, "profit", year, SHORT), now["profit"] / equity
        if grew is not None and grew >= GROWTH and all(b > a for a, b in zip(span, span[1:])) and roe >= ROE:
            put("profit_growth", f"Lợi nhuận tăng cả {SHORT} năm, bình quân {_pct(grew)} một năm; ROE {_pct(roe)}.")

    grew = _growth(rows, "revenue", year, SHORT)
    if grew is None:
        missing.append("sales_growth")
    elif grew >= GROWTH:
        put("sales_growth", f"Doanh thu tăng bình quân {_pct(grew)} một năm trong {SHORT} năm.")

    then = rows.get(year - SHORT, {})
    if not all(r.get(k) and r[k] > 0 for r in (now, then) for k in ("revenue", "total_assets")) or "profit" not in then:
        missing.append("efficiency")
    else:
        margin, turn = [(r["profit"] / r["revenue"]) for r in (then, now)], [(r["revenue"] / r["total_assets"]) for r in (then, now)]
        roa = [m * t for m, t in zip(margin, turn)]
        if margin[1] > margin[0] and turn[1] > turn[0]:
            two = lambda v: format(v.quantize(Decimal("0.01"), ROUND_HALF_UP), "f").replace(".", ",")  # noqa: E731
            put("efficiency", f"So với {year - SHORT}: biên lợi nhuận ròng {_pct(margin[0], '0.1')} lên {_pct(margin[1], '0.1')}, vòng quay tài sản {two(turn[0])} lên {two(turn[1])}.")

        elif roa[1] > roa[0] and roa[1] >= ROA:
            put("efficiency", f"Lợi nhuận trên tổng tài sản (ROA) {_pct(roa[0], '0.1')} năm {year - SHORT} lên {_pct(roa[1], '0.1')}.")

    moves = {y: b / a - 1 for y in range(year - CYCLE + 1, year + 1) if (a := get(y - 1, "profit")) and a > 0 and (b := get(y, "profit")) is not None}
    falls = {y: m for y, m in moves.items() if m <= FELL}
    if sector == BANK:
        put("cyclical", "Bài xếp ngân hàng vào nhóm này: kinh doanh theo chu kỳ tín dụng.")
    elif len(falls) >= 2 or any(m <= CRASHED for m in falls.values()):
        put("cyclical", f"Trong {CYCLE} năm, lợi nhuận từng giảm mạnh: " + ", ".join(f"{y} ({'chuyển lỗ' if m < -1 else _pct(m)})" for y, m in falls.items()) + ".")
    elif len(moves) < LONG:
        missing.append("cyclical")

    recent = [rows.get(y, {}) for y in range(year - LONG + 1, year + 1)]
    if sector == INSURER:
        put("defensive", "Bài xếp bảo hiểm vào nhóm này.")
    elif any(k not in r for r in recent for k in ("cfo", "profit")) or sector == BANK:
        if sector != BANK:  # a bank's cash flow is its customers' money
            missing.append("defensive")
    else:
        earned, paid = sum(r["profit"] for r in recent), sum(-r.get("dividends_paid", Decimal(0)) for r in recent)
        steady = all(r["cfo"] > 0 and r.get("dividends_paid", 0) < 0 for r in recent) and not any(y > year - LONG for y in falls)
        if steady and earned > 0 and paid / earned >= PAID:
            put("defensive", f"{LONG} năm liền dòng tiền kinh doanh dương và trả cổ tức tiền mặt, bằng {_pct(paid / earned)} lợi nhuận.")

    sales, profit = _growth(rows, "revenue", year, LONG), _growth(rows, "profit", year, LONG)
    once = max(((g, y) for y in rows if y <= year - LONG and (g := _growth(rows, "revenue", y, LONG)) is not None), default=None)
    if sales is None or once is None or get(year - LONG, "profit") is None:
        missing.append("mature")
    elif sales < FLAT and (profit is None or profit < FLAT) and once[0] >= ONCE:
        put("mature", f"{LONG} năm gần nhất doanh thu {_pct(sales)} một năm, " + (f"lợi nhuận {_pct(profit)}" if profit is not None else "lợi nhuận đã về lỗ") + f"; trước đó từng tăng {_pct(once[0])} một năm ({once[1] - LONG}–{once[1]}).")
    recovery = _recovery(rows, year, quarters)
    if recovery is None:
        missing.append("recovery")
    elif recovery:
        put("recovery", recovery)
    return {"year": year, "groups": groups, "missing": missing}


def group_shares(placed: dict[str, dict], values: dict[str, Decimal | None]) -> dict:
    """Of the stocks held at today's price, how much sits in each kind. A company of several kinds counts in each, so the shares do not add up to one."""
    priced = {s: v for s, v in values.items() if v}
    total = sum(priced.values(), Decimal(0))
    share = lambda v: format((v / total).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f") if total else None  # noqa: E731
    inside = lambda s, g: any(x["id"] == g for x in placed.get(s, {}).get("groups", []))  # noqa: E731
    return {"groups": {g: share(sum((v for s, v in priced.items() if inside(s, g)), Decimal(0))) for g in GROUPS},
            "none": share(sum((v for s, v in priced.items() if placed.get(s, {}).get("year") and not placed[s]["groups"]), Decimal(0))),
            "unread": sorted(s for s in priced if not placed.get(s, {}).get("year")), "unpriced": sorted(s for s, v in values.items() if not v)}
