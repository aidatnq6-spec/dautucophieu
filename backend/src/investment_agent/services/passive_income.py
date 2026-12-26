"""What today's assets pay a month (Mục tiêu dòng tiền thụ động, Cấp độ tài chính): the deposit book, the bonds and the cash dividends or the
owner's stock rate, over Tháp tài sản's layers. Personal data; never sent to a model."""

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.deposit_book import bond_income, deposit_income
from investment_agent.domain.ledger import replay
from investment_agent.domain.passive_income import income_by_layer
from investment_agent.market.corporate_events import EventStore
from investment_agent.services.deposit_book import read_book
from investment_agent.services.records import LedgerBook, read_version

RECORD = ("settings", "passive_income")
BOND_RATE = "7"  # the owner's bonds pay 7%/năm (owner, 27/10/2026); editable with the goal


def dividends_last_year(data_dir, repo, owner, today: date) -> Decimal:
    """Cash dividends per share with an ex-date in the last 12 months, times the shares held now (an estimate of what they paid)."""
    if data_dir is None:
        return Decimal(0)
    state = replay(list(LedgerBook(read_version(repo, owner, "ledger_events", "main", None)).effective().events))
    shares = {p.security_id: p.quantity + p.pending_quantity for p in state.positions if p.quantity + p.pending_quantity > 0}
    since = (today - timedelta(days=365)).isoformat()
    total = Decimal(0)
    for e in EventStore(Path(data_dir)).events(sorted(shares)):
        if e.get("kind") == "dividend_cash" and e.get("value_per_share") and e.get("exright") and since <= e["exright"] <= today.isoformat():
            total += Decimal(str(e["value_per_share"])) * shares[e["symbol"]]
    return total


def income_now(repo, owner, *, budget: dict, goal: dict | None, deposit_rate: str | None, quotes: dict, data_dir, today: date) -> dict | None:
    """Per layer and in total, đồng a month; None without Tháp tài sản or a 12-month deposit rate."""
    pyramid = budget.get("pyramid") if budget.get("status") == "ok" else None
    if not pyramid or deposit_rate is None:
        return None
    layers = {l["id"]: Decimal(l["amount"]) for l in pyramid["layers"]}
    from_book = None
    if budget.get("deposit_source") == "book":  # each sổ at its own rate; the market rate only for a sổ without one, counted
        from_book = deposit_income(read_book(repo, owner)[0], market_rate=Decimal(deposit_rate))
    bond_rate = (goal or {}).get("bond_rate") or BOND_RATE
    bonds = None
    if (budget.get("layer_sources") or {}).get("bond") == "book":  # each row at its own rate; the owner's bond rate for the rest, counted
        bonds = bond_income(read_book(repo, owner)[0], default_rate=Decimal(bond_rate), navs=quotes["funds"])
    stock_rate = (goal or {}).get("stock_rate")
    income = income_by_layer(deposit=layers.get("deposit", Decimal(0)), deposit_rate=Decimal(deposit_rate), bond=layers.get("bond", Decimal(0)),
                             bond_rate=Decimal(bond_rate), dividends_12m=dividends_last_year(data_dir, repo, owner, today),
                             stocks=layers.get("stocks", Decimal(0)), stock_rate=Decimal(stock_rate) if stock_rate else None,
                             deposit_monthly=from_book["monthly"] if from_book else None, bond_monthly=bonds["monthly"] if bonds else None)
    if from_book:
        income["deposit_market_rate_count"] = from_book["market_rate_count"]
    if bonds:
        income["bond_default_rate_count"] = bonds["default_rate_count"]
    return income
