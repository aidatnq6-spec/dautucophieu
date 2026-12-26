"""Sáu chiến lược của bài (My Portfolio buổi 3) on Quy trình danh mục: the stored fund prices, the owner's books and resources behind domain/strategy_styles.
Personal data; never sent to a model."""

from datetime import date
from decimal import Decimal
from pathlib import Path

from investment_agent.domain.deposit_book import bond_values
from investment_agent.domain.portfolio_strategy import Strategy, style_checks
from investment_agent.domain.return_sources import ledger_years, year_sources
from investment_agent.domain.strategy_styles import fund_record, own_against_funds, own_style, resource_fit, without_spikes
from investment_agent.market.fund_holdings import fund_holdings
from investment_agent.market.fund_nav import fund_profiles
from investment_agent.market.sector_closes import read_sector_closes
from investment_agent.market.strategy_funds import FUNDS, strategy_fund_days
from investment_agent.market.watchlist import load_watchlist
from investment_agent.services.deposit_book import book_quotes, read_book
from investment_agent.services.equity_budget import budget_view
from investment_agent.services.financial_level import WEALTH_CHECK, monthly_flow
from investment_agent.services.portfolio_process import STRATEGY, read_ledger
from investment_agent.services.records import StoredRisk, effective_risk, read_version
from investment_agent.services.theses import position_shares

STOCK_KIND = "STOCK"


def _stock_share(held: dict | None) -> Decimal | None:
    """Percent in stocks of a fund's last published split."""
    rows = (held or {}).get("assets") or []
    return sum((Decimal(a["percent"]) for a in rows if a["kind"] == STOCK_KIND), Decimal(0)) if rows else None


def _mix(repo, owner, quotes: dict, data_dir: Path | None, today: date) -> dict | None:
    """Stocks, and the stock part of each fund as it publishes it, against bonds, deposits and cash. Gold, coins and the reserve are outside the lesson's three."""
    pyramid = budget_view(repo, owner, quotes=quotes)[0].get("pyramid")
    if pyramid is None:
        return None
    layers = {x["id"]: Decimal(x["amount"]) for x in pyramid["layers"]}
    stock, missing = layers.get("stocks", Decimal(0)), []
    total = sum((layers.get(k, Decimal(0)) for k in ("stocks", "bond", "deposit", "cash")), Decimal(0))
    book, _ = read_book(repo, owner)
    if book is not None:
        profiles, published = fund_profiles(data_dir), fund_holdings(data_dir)
        for row, bond in zip(bond_values(book, quotes["funds"], today=today), book.bonds):
            if not bond.fund or (profiles.get(bond.fund) or {}).get("kind") == "BOND":
                continue
            share = _stock_share(published.get(bond.fund))
            if share is None:
                missing.append(bond.fund)
            else:
                stock += Decimal(row["value"]) * share / 100
    return {"stock": stock, "other": total - stock, "missing": sorted(set(missing))}


def styles_view(repo, owner, *, data_dir: Path | None, market, today: date) -> dict:
    read = lambda key: read_version(repo, owner, *key, None)  # noqa: E731
    events, series, index = read_ledger(read, data_dir, today=today)
    index = {d.isoformat(): str(v) for d, v in index.items()}
    cleaned = {c: without_spikes(d) for c, d in (strategy_fund_days(data_dir) if data_dir is not None else {}).items()}
    funds = {c: d for c, (d, _) in cleaned.items()}
    published = fund_holdings(data_dir)
    quotes = book_quotes(data_dir, market)
    points = {s: (n, quotes["stocks"](s)) for s, n in position_shares(repo, owner).items()}
    lists = load_watchlist(Path(data_dir) if data_dir is not None else None)
    years = [y for n in ledger_years(events, today=today) if (y := year_sources(events, series, year=n, today=today, debt=None))["reason"] is None]
    own = own_style(stocks=[{"symbol": s, "value": n * p.price} for s, (n, p) in points.items() if p], vn30=set(lists.groups["VN30"]) if lists.groups.get("VN30") else None,
                    sectors=read_sector_closes(Path(data_dir))[1] if data_dir is not None else {}, years=years, mix=_mix(repo, owner, quotes, data_dir, today),
                    published={c: v for c in FUNDS if (v := _stock_share(published.get(c))) is not None})
    risk, wealth, chosen = read(("risk_versions", "main")), read(WEALTH_CHECK), read(STRATEGY)
    survey = StoredRisk.model_validate(risk.payload).assessment if risk else None
    income, spending, _ = monthly_flow(repo, owner, today)
    strategy = Strategy.model_validate(chosen.payload) if chosen else None
    fit = resource_fit(age=today.year - wealth.payload["birth_year"] if wealth else None, risk=effective_risk(repo, owner, survey).group if survey else None,
                       saving=(income - spending) / income if income else None, experience=next((a.answer for a in survey.answers if a.question == 9), None) if survey else None,
                       time=strategy.time if strategy else None, capital=strategy.capital if strategy else None)
    record = fund_record(funds, index, today=today)
    return {"funds": {**record, "left_out": {c: x for c, (_, x) in cleaned.items() if x}}, "against": own_against_funds(series, funds, index, today=today), "own": {**own, "unpriced": sorted(s for s, (_, p) in points.items() if p is None)},
            "fit": fit, "checks": style_checks(strategy, own, fit, record) if strategy else []}
