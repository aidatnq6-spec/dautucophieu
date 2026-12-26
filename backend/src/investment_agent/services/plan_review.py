"""Gia tốc đầu tư and Rà soát 6 tháng on Năm tài chính (spec 2026-12-26), read from the books the app already keeps: the ledger, Thu chi hằng
tháng, Kế hoạch tích sản, Góp vốn đều, Mục tiêu dòng tiền thụ động and Mục tiêu năm. Personal data; never sent to a model."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.invest_rate import invest_rate
from investment_agent.repositories.personal import prefetch
from investment_agent.services.accumulation import RECORD as ACCUMULATION, read_data
from investment_agent.services.cashflow import RECORD as CASHFLOW
from investment_agent.services.contributions import cash_flows
from investment_agent.services.records import LedgerBook, read_version

LEDGER = ("ledger_events", "main")


def _payload(repo, owner, key) -> dict | None:
    record = read_version(repo, owner, *key, None)
    return record.payload if record else None


def _events(repo, owner) -> list:
    return list(LedgerBook(read_version(repo, owner, *LEDGER, None)).effective().events)


def invest_rate_view(repo, owner, *, today: date) -> dict:
    prefetch(getattr(repo, "authoritative", repo), owner, [LEDGER, CASHFLOW, ACCUMULATION])
    months = (_payload(repo, owner, CASHFLOW) or {}).get("months") or {}
    events = _events(repo, owner)
    first = f"{min(e.effective_at for e in events):%Y-%m}" if events else None
    bought = [(b.on, Decimal(b.amount)) for b in read_data(repo, owner)[0].buys]
    out = invest_rate(months, [*cash_flows(repo, owner), *bought], first_month=first, today=today)
    for row in out["years"]:  # the part bought outside the ledger, over the same months
        counted = {m for m in months if m.startswith(f"{row['year']}-") and first <= m < f"{today:%Y-%m}"}
        row["accumulation"] = format(sum((v for d, v in bought if f"{d:%Y-%m}" in counted), Decimal(0)), "f")
    return out
