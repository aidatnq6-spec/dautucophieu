"""Mùa báo cáo: which quarter's reports are awaited on a day, and whether a ticker's has come (spec 27/12/2026, phần 1). From the 10th
to the 60th day after a quarter ends, watched tickers still without that quarter, its cash flow included, are read every night; outside it,
nothing changes."""

from datetime import date, timedelta

FIRST_DAY, LAST_DAY = 10, 60  # owner, 27/12/2026: days after the quarter ends


def season_quarter(today: date) -> str | None:
    """The quarter whose reports are awaited on `today` ("2026-Q4"), None between seasons."""
    end = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1) - timedelta(days=1)  # the last quarter end before today
    return f"{end.year}-Q{end.month // 3}" if FIRST_DAY <= (today - end).days <= LAST_DAY else None


def has_quarter(record: dict | None, quarter: str) -> bool:
    """The stored statements carry the quarter's parent profit (what Mùa báo cáo counts as reported)."""
    return (((record or {}).get("quarters") or {}).get(quarter) or {}).get("npat_parent") is not None


def _year_cash(record: dict | None, quarter: str) -> bool:
    return (((record or {}).get("years") or {}).get(quarter[:4]) or {}).get("cfo") is not None


def is_whole(record: dict | None, quarter: str) -> bool:
    """Nothing of the quarter is still to come: VNDirect posts the cash flow up to 14 days after the profit for some tickers (ten of 59
    in Q4/2024, six in Q4/2025; owner, 28/12/2026), and the year's own figures come with the fourth quarter. A financial ticker's stored
    lines ("kind") hold no cash flow: its profit is enough."""
    if not has_quarter(record, quarter):
        return False
    if record.get("kind"):
        return True
    return record["quarters"][quarter].get("cfo") is not None and (not quarter.endswith("-Q4") or _year_cash(record, quarter))


def year_cash_to_build(statements: dict | None, built: dict | None, quarter: str) -> bool:
    """The year's cash flow is stored but the figures of Định giá were built without it (a fourth quarter only: quarters carry none)."""
    return quarter.endswith("-Q4") and has_quarter(statements, quarter) and _year_cash(statements, quarter) \
        and (((built or {}).get("annual") or {}).get(quarter[:4]) or {}).get("cfo") is None
