"""Chuỗi giá trị: whether the stored macro series currently help or hurt each value chain.

Each factor ties one stored series to a stage of the chain and says whether a rise is good or bad for it. A series reads up,
down or flat over about a month (PMI against 50; foreign flows by the sign of 20 sessions), and the chain's card weighs the
factors chính 3, phụ 2, nhỏ 1. Descriptive only: no recommendation, no model.
"""

from datetime import date
from decimal import Decimal

from investment_agent.market.leading import CUSTOMS_SERIES

from .macro_chain import FOREIGN_SESSIONS, MONTH, _base, _plain, _pp, _ratio, span

WEIGHTS = {"major": 3, "minor": 2, "small": 1}
MAJOR_SHARE, MINOR_SHARE = Decimal("0.25"), Decimal("0.10")
LEAN = Decimal("0.20")                 # good − bad (or bad − good) needed for Thuận gió / Ngược gió
UNKNOWN_LIMIT = Decimal("0.50")        # beyond this share the card says Chưa đủ dữ liệu
RATES = ("fed_effr", "deposit_12m", "us10y", "vn10y", "vn_interbank_on")
# Relative bands for prices and levels, point bands for rates, inflation and PMI.
SHARE_BANDS = {"wti": Decimal("0.05"), "dxy": Decimal("0.02"), "usd_vnd_free": Decimal("0.01"), "usd_vnd_sbv": Decimal("0.01"),
               "usd_vnd_vcb": Decimal("0.01"), "m2_vn": Decimal("0.01"), "vnindex_value": Decimal("0.15"),
               "us_software_invest": Decimal("0.01")}  # quarter on quarter
COMMODITY_BAND = Decimal("0.05")
GROWTH = ("vn_retail_yoy", "vn_public_invest_yoy", "vn_fdi_disbursed_yoy")  # % against a year before; a move within 1 point is flat
POINT_BANDS = {**{r: Decimal("0.25") for r in RATES}, "vn_cpi_yoy": Decimal("0.2"), "us_cpi_yoy": Decimal("0.2"), **{g: Decimal("1") for g in GROWTH}}
PMI = ("vn_pmi", "us_pmi")
AVERAGED = {"vnindex_value": 20}  # sessions averaged on each side of the month-long comparison
# Read against the same days a year before (the stored % per day), averaged over the last week; a ten-point band (inflow is noisy)
YOY_WEEK, YOY_WEEK_BAND = ("vn_hydro_inflow_yoy",), Decimal("10")
# The latest month against the same month a year before, read by its level with a two-point band (owner, 20/11/2026)
YOY_MONTH = {"port_container_yoy": Decimal("2")}
# A year-to-date figure that only climbs within a year (credit growth): the latest month against the same month a year before, in
# points; no direction without that month (Chuỗi giá trị theo bài MAI buổi 5, owner 21/12/2026)
YTD_YOY = {"vn_credit_ytd": Decimal("1")}
# A month's customs figure (noisy month to month): the last three months' sum against the same three months a year before, a five per
# cent band; no direction unless all six months are stored (Chuỗi giá trị Dược phẩm, then steel, rubber, fertiliser, garment and
# plastics, owner 21/12/2026). An average price sums to three times the three months' mean, so its ratio is the means' ratio.
YOY_3M = {k: Decimal("0.05") for k in CUSTOMS_SERIES}

Points = list[tuple[date, Decimal]]


def weight_for_share(share: str) -> str:
    """A reported share, or range "a-b" read at its midpoint: ≥ 25% chính, ≥ 10% phụ, otherwise nhỏ."""
    low, _, high = share.partition("-")
    mid = (Decimal(low) + Decimal(high or low)) / 2
    return "major" if mid >= MAJOR_SHARE else "minor" if mid >= MINOR_SHARE else "small"


def _direction(change: Decimal, band: Decimal) -> str:
    return "up" if change > band else "down" if change < -band else "flat"


def read_indicator(indicator: str, points: Points, *, today: date, max_age_days: int) -> dict | None:
    if not points:
        return None
    last_day, last = points[-1]
    out = {"date": last_day.isoformat(), "value": _plain(last), "stale": (today - last_day).days > max_age_days}
    if indicator == "foreign_net":
        window = points[-FOREIGN_SESSIONS:]
        net = sum((v for _, v in window), Decimal(0))
        return {**out, "direction": "up" if net > 0 else "down" if net < 0 else "flat", "change": _plain(net), "kind": "net",
                "from": window[0][0].isoformat()}
    if indicator in YOY_WEEK:
        window = [(d, v) for d, v in points if (last_day - d).days < 7]
        mean = sum((v for _, v in window), Decimal(0)) / len(window)
        return {**out, "direction": _direction(mean, YOY_WEEK_BAND), "change": _pp(mean), "kind": "yoy", "from": window[0][0].isoformat()}
    if indicator in YOY_MONTH:
        return {**out, "direction": _direction(last, YOY_MONTH[indicator]), "change": _pp(last), "kind": "yoy_month", "from": last_day.isoformat()}
    if indicator in YTD_YOY:
        prior = next(((d, v) for d, v in points if (d.year, d.month) == (last_day.year - 1, last_day.month)), None)
        if prior is None:
            return {**out, "direction": None, "change": None, "kind": "ytd_yoy", "from": None}
        change = last - prior[1]
        return {**out, "direction": _direction(change, YTD_YOY[indicator]), "change": _pp(change), "kind": "ytd_yoy",
                "from": prior[0].isoformat()}
    if indicator in YOY_3M:
        return {**out, **_three_months_yoy(points, YOY_3M[indicator])}
    if len(points) < 2:
        return {**out, "direction": None, "change": None, "kind": None, "from": None}
    if indicator in PMI:
        before = points[-2][1]
        direction = "up" if last >= 50 and last >= before else "down" if last < 50 and last <= before else "flat"
        return {**out, "direction": direction, "change": _pp(last - before), "kind": "points", "from": points[-2][0].isoformat()}
    if indicator in AVERAGED:  # one block-deal or quiet session must not flip the reading
        n = AVERAGED[indicator]
        base_index = max(i for i, (d, _) in enumerate(points) if d <= last_day - MONTH) if points[0][0] <= last_day - MONTH else 0
        now_avg = sum((v for _, v in points[-n:]), Decimal(0)) / len(points[-n:])
        before = points[max(0, base_index - n + 1):base_index + 1]
        then_avg = sum((v for _, v in before), Decimal(0)) / len(before)
        change = now_avg / then_avg - 1 if then_avg else Decimal(0)
        return {**out, "direction": _direction(change, SHARE_BANDS[indicator]), "change": _ratio(change), "kind": "ratio",
                "from": points[base_index][0].isoformat(), **span(points[base_index][0], last_day)}
    (start, then), _ = _base(points)
    if indicator in POINT_BANDS:
        change = last - then
        return {**out, "direction": _direction(change, POINT_BANDS[indicator]), "change": _pp(change), "kind": "points",
                "from": start.isoformat(), **span(start, last_day, points)}
    band = SHARE_BANDS.get(indicator, COMMODITY_BAND)
    change = last / then - 1 if then else Decimal(0)
    return {**out, "direction": _direction(change, band), "change": _ratio(change), "kind": "ratio", "from": start.isoformat(),
            **span(start, last_day, points)}


def _months_back(day: date, n: int) -> tuple[int, int]:
    index = day.year * 12 + day.month - 1 - n
    return index // 12, index % 12 + 1


def _three_months_yoy(points: Points, band: Decimal) -> dict:
    by_month = {(d.year, d.month): (d, v) for d, v in points}
    last_day = points[-1][0]
    recent = [by_month.get(_months_back(last_day, n)) for n in (2, 1, 0)]
    before = [by_month.get(_months_back(last_day, n)) for n in (14, 13, 12)]
    if None in recent or None in before:
        return {"direction": None, "change": None, "kind": "yoy_3m", "from": None}
    then = sum((v for _, v in before), Decimal(0))
    change = sum((v for _, v in recent), Decimal(0)) / then - 1 if then else Decimal(0)
    return {"direction": _direction(change, band), "change": _ratio(change), "kind": "yoy_3m", "from": before[0][0].isoformat()}


def factor_status(when_up: str, reading: dict | None) -> str:
    if reading is None or reading["stale"] or reading["direction"] is None:
        return "unknown"
    if reading["direction"] == "flat":
        return "neutral"
    return when_up if reading["direction"] == "up" else ("bad" if when_up == "good" else "good")


def score(factors: list[tuple[str, str]]) -> dict[str, str]:
    """(weight, status) pairs → each status's share of the total weight, as 4-decimal strings."""
    total = sum(WEIGHTS[w] for w, _ in factors)
    q = Decimal("0.0001")
    return {k: str((Decimal(sum(WEIGHTS[w] for w, s in factors if s == k)) / total).quantize(q) if total else Decimal(0).quantize(q))
            for k in ("good", "bad", "neutral", "unknown")}


def label(shares: dict[str, str], *, approved: bool) -> str | None:
    if not approved:
        return None
    good, bad, unknown = (Decimal(shares[k]) for k in ("good", "bad", "unknown"))
    if unknown > UNKNOWN_LIMIT:
        return "insufficient"
    return "tailwind" if good - bad >= LEAN else "headwind" if bad - good >= LEAN else "neutral"
