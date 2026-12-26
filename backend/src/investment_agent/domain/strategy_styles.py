"""Sáu chiến lược của bài (My Portfolio buổi 3): the funds the lesson names, year by year and at their deepest; which strategy the owner's own books look most
like; and the lesson's table of three investors against the owner's resources. Marks are the lesson's unless said here. It describes and never recommends."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from .floor_returns import NEAR, own_spans
from .return_sources import fall

ACTIVE = Decimal("0.85")  # the lesson: strategy 2 turns over from 85% a year, strategy 3 up to 50%
FEW_SECTORS = 2           # the lesson: strategy 4 holds one or two sectors
SHOWN_YEARS = 10
SPIKE, SPIKE_DAYS = Decimal("0.15"), timedelta(days=4)
PROFILES = {"A": ([1], [18, 25]), "B": ([2, 1], [15, 20]), "C": ([3, 5], [10, 15])}
RISK = {"strong_growth": ["A"], "growth": ["B"], "balanced": ["B", "C"], "moderately_cautious": ["C"], "cautious": ["C"], "very_safe": ["C"]}
RISK_NAME = {"strong_growth": "tăng trưởng mạnh", "growth": "tăng trưởng", "balanced": "cân bằng", "moderately_cautious": "thận trọng vừa phải", "cautious": "thận trọng", "very_safe": "rất an toàn"}
# survey question 9: never invested, never through a 10% fall, through one without a plan, through one with a plan
EXPERIENCE = {"A": (["A"], "chưa từng đầu tư"), "B": (["A"], "chưa qua lần giảm trên 10%"), "C": (["B"], "đã qua lần giảm trên 10%, chưa có kế hoạch rõ"),
              "D": (["B", "C"], "đã qua lần giảm trên 10% theo kế hoạch")}
TIME = {"daily": (["A", "B"], "hằng ngày"), "weekly": (["C"], "hằng tuần"), "monthly": (["C"], "hằng tháng")}  # the lesson's "ít": not watching the board daily


def _s(v: Decimal) -> str:
    v = v.quantize(Decimal("0.0001"), ROUND_HALF_UP)
    return format(abs(v) if v == 0 else v, "f")


def _pct(v: Decimal) -> str:
    return f"{(v * 100).quantize(Decimal(1), ROUND_HALF_UP)}%"


def _grew(days: dict[str, str], start: str, end: str) -> str | None:
    def at(day: str) -> Decimal | None:
        near = max((d for d in days if (date.fromisoformat(day) - NEAR).isoformat() <= d <= day), default=None)
        return Decimal(str(days[near])) if near else None
    a, b = at(start), at(end)
    return _s(b / a - 1) if a and b else None


def without_spikes(days: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """The source has days whose price leaps and comes straight back (DCDS, 4 and 5 January 2020: +26%, then −22%), which no fund of listed shares can do: a run
    over SPIKE from the price before it that is back within SPIKE_DAYS is left out and told. A fall that stays is real and kept."""
    order, kept, dropped, i = sorted(days), {}, [], 0
    before = None
    while i < len(order):
        off = lambda d: abs(Decimal(days[d]) / before - 1) > SPIKE  # noqa: E731
        if before is not None and off(order[i]):
            limit = (date.fromisoformat(order[i]) + SPIKE_DAYS).isoformat()
            back = next((j for j in range(i + 1, len(order)) if order[j] <= limit and not off(order[j])), None)
            if back is not None:
                dropped += order[i:back]
                i = back
                continue
        kept[order[i]], before = days[order[i]], Decimal(days[order[i]])
        i += 1
    return kept, dropped


def _fall(days: dict[str, str], since: str, until: str = "9999") -> dict | None:
    return fall([{"date": d, "portfolio": v} for d, v in sorted(days.items()) if since <= d <= until])


def fund_record(funds: dict[str, dict[str, str]], index: dict[str, str], *, today: date) -> dict:
    """Whole years, newest first; falls over the days every fund already existed, so none is judged on a crash the others never saw."""
    if not funds:
        return {"years": [], "since": None, "falls": {}}
    years = []
    for year in range(today.year - 1, today.year - 1 - SHOWN_YEARS, -1):
        ends = f"{year - 1}-12-31", f"{year}-12-31"
        row = {code: _grew(days, *ends) for code, days in funds.items()}
        if any(row.values()):
            years.append({"year": year, "index": _grew(index, *ends), "funds": row})
    since = max(min(days) for days in funds.values())
    return {"years": years, "since": since, "falls": {code: _fall(days, since) for code, days in {**funds, "index": index}.items()}}


def own_against_funds(series: list[dict], funds: dict[str, dict[str, str]], index: dict[str, str], *, today: date) -> dict:
    """series: performance()["series"]; each of the ledger's years beside what the funds did between the same two days."""
    if not series:
        return {"years": [], "since": None, "falls": {}}
    since, until = series[0]["date"], series[-1]["date"]
    return {"years": [{**s, "index": _grew(index, s["from"], s["to"]), "funds": {c: _grew(d, s["from"], s["to"]) for c, d in funds.items()}} for s in own_spans(series, today=today)],
            "since": since, "falls": {"own": fall(series), **{c: _fall(d, since, until) for c, d in {**funds, "index": index}.items() if min(d, default="9999") <= since}}}


def own_style(*, stocks: list[dict], vn30: set[str] | None, sectors: dict[str, str], years: list[dict], mix: dict | None, published: dict[str, Decimal]) -> dict:
    """stocks: priced holdings (symbol, value); years: year_sources() rows with figures, newest first; mix: stock and other money (None without a tower);
    published: each fund's own stock share in percent. traits say which strategies each habit fits; strategy is None when the deciding one is not known."""
    traits, unknown = [], []

    def add(key: str, text: str, points: list[int], known: bool = True) -> None:
        traits.append({"id": key, "text": text, "points": points})
        if not known:
            unknown.append(key)
    total = sum((s["value"] for s in stocks), Decimal(0))
    if not total:
        return {"strategy": None, "traits": [], "unknown": ["stocks"]}

    unsorted = [s["symbol"] for s in stocks if s["symbol"] not in sectors]
    held = {sectors[s["symbol"]] for s in stocks if s["symbol"] in sectors}
    few = len(held) + len(unsorted) <= FEW_SECTORS
    add("sectors", f"Cổ phiếu đang nắm thuộc {len(held)} ngành" + (f", chưa rõ ngành: {', '.join(unsorted)}" if unsorted else "") + ".", [4] if few else [1, 2, 3, 5], known=not unsorted)

    balanced = False
    if mix is None or mix["missing"] or "VIBF" not in published or len(published) < 2 or not mix["stock"] + mix["other"]:
        add("mix", "Chưa biết tỷ trọng cổ phiếu so với tiền và trái phiếu" + (f" (chưa có cơ cấu của {', '.join(mix['missing'])})" if mix and mix["missing"] else "") + ".", [], known=False)
    else:
        share, low = mix["stock"] / (mix["stock"] + mix["other"]), min(v for c, v in published.items() if c != "VIBF") / 100
        balanced = share < (published["VIBF"] / 100 + low) / 2
        add("mix", f"Cổ phiếu chiếm {_pct(share)} số tiền ở cổ phiếu, trái phiếu, tiền gửi và tiền mặt; quỹ cân bằng VIBF {_pct(published['VIBF'] / 100)}, quỹ cổ phiếu thấp nhất {_pct(low)}.",
            [5] if balanced else [1, 2, 3, 4])

    fast = False
    row = next((y for y in years if not y["partial"] or Decimal(y["turnover"]) >= ACTIVE), years[0] if years else None)
    if row is None:
        add("turnover", "Chưa có năm nào tính được vòng quay.", [], known=False)
    else:
        fast = Decimal(row["turnover"]) >= ACTIVE
        settled = fast or not row["partial"]
        add("turnover", f"Vòng quay năm {row['year']}{' đến nay' if row['partial'] else ''}: {_pct(Decimal(row['turnover']))}; bài ghi chiến lược 2 từ 85%, chiến lược 3 từ 17% đến 50% một năm.",
            [2] if fast else [1, 3, 4, 5] if settled else [], known=settled)

    large = None
    if vn30 is None:
        add("size", "Chưa có danh sách VN30 nên chưa biết cỡ công ty.", [], known=False)
    else:
        share = sum((s["value"] for s in stocks if s["symbol"] in vn30), Decimal(0)) / total
        large = share >= Decimal("0.5")
        add("size", f"Mã VN30 chiếm {_pct(share)} cổ phiếu đang nắm.", [3] if large else [1])
    strategy = 4 if few else 5 if balanced else 2 if fast else None if large is None else 3 if large else 1
    return {"strategy": strategy, "traits": traits, "unknown": unknown}


def resource_fit(*, age: int | None, risk: str | None, saving: Decimal | None, experience: str | None, time: str | None, capital: str | None) -> dict:
    """The lesson's table: each known fact names the investors it fits, the ones named most often are the nearest. The cost of capital is told, not counted: the
    lesson gives it as a note beside the table."""
    rows = []

    def add(key: str, text: str, profiles: list[str]) -> None:
        rows.append({"id": key, "text": text, "profiles": profiles})
    add("age", f"{age} tuổi" if age is not None else "chưa có năm sinh", [] if age is None or age < 20 else ["A"] if age < 30 else ["B"] if age < 40 else ["C"])
    add("risk", RISK_NAME[risk] if risk else "chưa làm khảo sát rủi ro", RISK[risk] if risk else [])
    add("saving", f"tích lũy {_pct(saving)} thu nhập" if saving is not None else "chưa có thu chi hằng tháng", [] if saving is None else ["A"] if saving < Decimal("0.3") else ["B"] if saving <= Decimal("0.5") else ["C"])
    add("experience", EXPERIENCE[experience][1] if experience else "chưa làm khảo sát rủi ro", EXPERIENCE[experience][0] if experience else [])
    add("time", TIME[time][1] if time else "chưa ghi ở Chiến lược", TIME[time][0] if time else [])
    votes = {p: sum(p in r["profiles"] for r in rows) for p in PROFILES}
    best = [p for p, n in votes.items() if n and n == max(votes.values())]
    return {"rows": rows, "votes": votes, "known": sum(bool(r["profiles"]) for r in rows), "profiles": best, "capital": capital,
            "strategies": list(dict.fromkeys(s for p in best for s in PROFILES[p][0])), "target": PROFILES[best[0]][1] if len(best) == 1 else None}
