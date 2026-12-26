"""Thử sức chịu đựng cả nhà (spec 2026-12-26 WI buổi 2): the shock on the figures the books already hold. Reads only; nothing is saved."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.deposit_book import maturity_ladder
from investment_agent.domain.drawdown import max_drawdown
from investment_agent.domain.goal_timeline import GoalPlan
from investment_agent.domain.household_stress import Shock, household_stress
from investment_agent.domain.property_book import PropertyBook
from investment_agent.market.beta import BetaStore
from investment_agent.market.series import SeriesStore
from investment_agent.repositories.personal import prefetch
from investment_agent.services import cashflow
from investment_agent.services.deposit_book import RECORD as DEPOSIT_BOOK, book_quotes, ledger_cash, read_book
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.financial_level import VN, WEALTH_CHECK, monthly_flow
from investment_agent.services.goal_timeline import RECORD as GOALS
from investment_agent.services.property_book import RECORD as PROPERTY_BOOK, property_view
from investment_agent.services.records import read_version
from investment_agent.services.theses import position_shares


def household_view(repo, owner, *, shock: Shock | None, data_dir, market, now: datetime) -> dict:
    """shock None: the page opening — nothing moved, and whether spending is before the loans as Trục thời gian các mục tiêu lớn has it."""
    today = now.astimezone(VN).date()
    prefetch(getattr(repo, "authoritative", repo), owner, [GOALS, WEALTH_CHECK, PROPERTY_BOOK, DEPOSIT_BOOK, cashflow.RECORD, ("ledger_events", "main")])
    if shock is None:
        goals = read_version(repo, owner, *GOALS, None)
        shock = Shock(loans_apart=GoalPlan.model_validate(goals.payload).loans_apart if goals else False)
    quotes = book_quotes(data_dir, market)
    budget = budget_view(repo, owner, quotes=quotes)[0]
    pyramid = budget.get("pyramid")
    stored = read_version(repo, owner, *PROPERTY_BOOK, None)
    view = property_view(repo, owner, market=market, data_dir=data_dir, now=now)
    picture = view["picture"]
    known = stored is not None and picture["complete"]
    book, _ = read_book(repo, owner)
    income, spending, source = monthly_flow(repo, owner, today)
    betas = BetaStore(Path(data_dir)).read()["values"] if data_dir is not None else {}
    rows = []
    for symbol, shares in sorted(position_shares(repo, owner).items()):
        point = quotes["stocks"](symbol)
        rows.append({"symbol": symbol, "value": shares * point.price if point is not None else None, "beta": (betas.get(symbol) or {}).get("beta")})
    out = household_stress(
        shock=shock, today=today, amounts={x["id"]: Decimal(x["amount"]) for x in pyramid["layers"]} if pyramid else None,
        deductions=Decimal(budget.get("deductions") or 0), stock_ratio=Decimal(budget.get("ratio") or 0), stock_rows=rows,
        net_worth=Decimal(picture["net_worth"]) if known else None, property_total=Decimal(picture["property_total"]),
        loans=PropertyBook.model_validate(stored.payload).loans if stored else (),
        quick=Decimal(maturity_ladder(book, ledger_cash=ledger_cash(repo, owner), today=today)["cash_equivalent"]) if book else None,
        income=income, spending=spending)
    worst = max_drawdown(SeriesStore(Path(data_dir) / "trend-sources").read("VNINDEX-1d")) if data_dir is not None else None
    missing = [*picture["property_missing"], *picture["debt_missing"], *picture["insurance_missing"], *picture["ventures_missing"]]
    return {**out, "loans_apart": shock.loans_apart, "worst": worst if worst and Decimal(worst["depth"]) < 0 else None, "spending_from": source,
            "reasons": {"net_worth": None if known else "no_property_book" if stored is None else "no_tower" if picture["financial"] is None else "property_incomplete",
                        "layers": None if pyramid else "no_tower", "flow": None if source else "no_cashflow", "cover": None if book else "no_deposit_book",
                        "loans": None if stored else "no_property_book"},
            "property_missing": missing, "unpriced": view["unpriced"]}
