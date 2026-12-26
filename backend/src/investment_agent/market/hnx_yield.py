"""Lợi suất trái phiếu Chính phủ 10 năm cuối mỗi tháng (owner, 26/12/2026): HNX's own yield curve, public from 19/03/2013, asked by the day into
data/macro/hnx-10y.json. The par yield, the very figure the daily series vn10y carries (25/12/2026: 4,4875 and 4,49). A month is asked at its last session, or one
of the two before it when HNX has none that day; once read it stays."""

import html
import re
import time
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Callable

from investment_agent.market.vn_gdp import USER_AGENT, _read, _write

URL = "https://hnx.vn/ModuleReportBonds/Bond_YieldCurve/SearchAndNextPageYieldCurveData"
FILE, FIRST = ("macro", "hnx-10y.json"), date(2013, 3, 19)
MOST, BACK = 200, 3


def default_post(day: date) -> str:
    import ssl

    import httpx
    answer = httpx.post(URL, data={"pDate": f"{day:%d/%m/%Y}"}, timeout=30, headers={"User-Agent": USER_AGENT}, verify=ssl.create_default_context())  # Windows' own roots know HNX's issuer
    answer.raise_for_status()
    return answer.text


def parse_ten_year(page: str) -> str | None:
    for row in re.findall(r"(?s)<tr.*?</tr>", page):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"(?s)<td.*?</td>", row)]
        if len(cells) == 4 and cells[0] == "10 năm":  # tenor, continuous spot, par, yearly spot
            return format(Decimal(cells[2].replace(",", ".")).quantize(Decimal("0.0001"), ROUND_HALF_UP), "f")
    return None


def _months(data_dir: Path) -> dict[str, dict]:
    return _read(Path(data_dir).joinpath(*FILE), {"months": {}})["months"]


def yield_months(data_dir: Path) -> list[tuple[date, str]]:
    return [(date.fromisoformat(m["date"]), m["value"]) for _, m in sorted(_months(data_dir).items()) if m["value"]]


def refresh_yield_months(data_dir: Path, *, sessions: list[date], post: Callable[[date], str] = default_post, today: date, sleep=time.sleep, most: int = MOST) -> dict | str:
    """sessions: VN-Index's own days. Newest month first."""
    months, by_month = _months(data_dir), {}
    for d in sorted(sessions):
        if FIRST <= d and (d.year, d.month) < (today.year, today.month):
            by_month.setdefault(f"{d:%Y-%m}", []).append(d)
    lacking = sorted((m for m in by_month if m not in months), reverse=True)
    if not lacking:
        return "fresh"
    read, status = 0, "ok"
    for month in lacking[:most]:
        found = None
        try:
            for day in reversed(by_month[month][-BACK:]):
                sleep(0.5)
                if value := parse_ten_year(post(day)):
                    found = {"date": day.isoformat(), "value": value}
                    break
        except Exception:
            status = "error"
            break
        months[month] = found or {"date": by_month[month][-1].isoformat(), "value": None}  # HNX has no curve there: not asked again
        read += 1
    _write(Path(data_dir).joinpath(*FILE), {"source": URL, "months": dict(sorted(months.items()))})
    return {"status": status, "read": read, "left": len(lacking) - read}
