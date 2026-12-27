"""Mùa báo cáo: which quarter's reports are awaited on a day, and whether a ticker's has come (spec 27/12/2026, phần 1). From the 10th
to the 60th day after a quarter ends, watched tickers still without that quarter are read every night; outside it, nothing changes."""

from datetime import date, timedelta

FIRST_DAY, LAST_DAY = 10, 60  # owner, 27/12/2026: days after the quarter ends


def season_quarter(today: date) -> str | None:
    """The quarter whose reports are awaited on `today` ("2026-Q4"), None between seasons."""
    end = date(today.year, 3 * ((today.month - 1) // 3) + 1, 1) - timedelta(days=1)  # the last quarter end before today
    return f"{end.year}-Q{end.month // 3}" if FIRST_DAY <= (today - end).days <= LAST_DAY else None


def has_quarter(record: dict | None, quarter: str) -> bool:
    """The stored statements carry the quarter's parent profit (what Mùa báo cáo counts as reported)."""
    return (((record or {}).get("quarters") or {}).get(quarter) or {}).get("npat_parent") is not None
