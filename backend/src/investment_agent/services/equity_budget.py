"""Vốn dành cho cổ phiếu: the owner's total financial assets (one number, `settings/equity_budget`), less the emergency reserve and
needs due within 12 months from the confirmed profile, times the equity ratio of the risk group. Personal data; never sent to a model."""

from decimal import ROUND_HALF_UP, Decimal

from investment_agent.domain.allocation import load_allocation_policy
from investment_agent.domain.asset_pyramid import asset_pyramid, new_money
from investment_agent.domain.deposit_book import liquidity, totals
from investment_agent.domain.equity_budget import equity_budget
from investment_agent.domain.ledger import replay
from investment_agent.domain.profile import ConfirmedProfile
from investment_agent.repositories.personal import prefetch
from investment_agent.services.deposit_book import RECORD as BOOK_RECORD, ledger_cash, read_book
from investment_agent.services.records import LedgerBook, StoredRisk, effective_risk, read_current, read_version

RECORD = ("settings", "equity_budget")
LAYERS = ("deposit", "bond", "gold", "crypto")  # by hand before there is a Sổ tài sản, then its lists; stocks (at market price) and ledger cash come from the ledger
PROTECTED = {"emergency_reserve", "due_within_12_months"}
BOOK_LISTS = {"deposit": "deposits", "bond": "bonds", "gold": "gold", "crypto": "crypto"}  # layer → list in Sổ tài sản (totals key = field)


def protected_deductions(repo, owner) -> tuple[Decimal, Decimal, str | None]:
    """(deductions in use, the profile's figure, the figure entered by hand or None): in Sổ tài sản once there is a book, else the one
    entered with the layers on Hồ sơ & rủi ro."""
    profile, _ = read_current(repo, owner, "profile_versions", "main")
    lines = ConfirmedProfile.model_validate(profile.payload).assessment.lines if profile else ()
    from_profile = sum((line.amount for line in lines if line.kind == "deduction" and line.reason in PROTECTED), Decimal(0))
    book, _ = read_book(repo, owner)
    if book is not None:
        manual = format(book.reserve, "f") if book.reserve is not None else None
    else:
        stored = read_version(repo, owner, *RECORD, None)
        manual = stored.payload.get("reserve") if stored else None  # replaces the profile figure for this calculation only
    return (Decimal(manual) if manual is not None else from_profile), from_profile, manual


def budget_view(repo, owner, *, quotes: dict) -> tuple[dict, int]:
    """(budget, version of the stored total); quotes: services.deposit_book.book_quotes, for fund and gold rows. Raises RepositoryUnavailable."""
    # One Firestore transaction each, about 0,4 s: read one after another they were the whole of this call's time.
    prefetch(getattr(repo, "authoritative", repo), owner, [RECORD, BOOK_RECORD, ("risk_versions", "main"), ("profile_versions", "main"), ("settings", "risk_override"), ("ledger_events", "main")])
    stored = read_version(repo, owner, *RECORD, None)
    book, _ = read_book(repo, owner)
    if stored is None and book is None:
        return {"status": "no_total"}, 0
    risk, _ = read_current(repo, owner, "risk_versions", "main")
    deductions, from_profile, manual = protected_deductions(repo, owner)
    effective = effective_risk(repo, owner, StoredRisk.model_validate(risk.payload).assessment if risk else None)
    group = effective.group if effective else None
    state = replay(list(LedgerBook(read_version(repo, owner, "ledger_events", "main", None)).effective().events))
    held = [p for p in state.positions if p.quantity + p.pending_quantity > 0]
    held_cost = sum((p.total_cost for p in held), Decimal(0))
    valuation = stock_valuation(held, quotes.get("stocks"))
    held_value = Decimal(valuation["value"])
    ratios = dict(load_allocation_policy().baseline_equity)
    layers = stored.payload.get("layers") if stored else None
    amounts, sources, cash_source = None, dict.fromkeys(LAYERS, "manual"), "ledger"
    if book is not None:  # Tháp tài sản from Sổ tài sản alone: every layer is its list, empty = 0; the figures by hand no longer count
        from_book = totals(book, quotes)
        sources = dict.fromkeys(LAYERS, "book")
        cash_source = "ledger" if book.count_ledger_cash else "book"  # False: the owner keeps cash to the book's accounts
        amounts = {"reserve": deductions, "cash": (state.cash if cash_source == "ledger" else Decimal(0)) + from_book["accounts"],
                   **{layer: from_book[BOOK_LISTS[layer]] for layer in LAYERS}, "stocks": held_value}
    elif layers:  # by hand: the total is the sum of the layers, with the reserve as the bottom layer
        amounts = {"reserve": deductions, "cash": state.cash, **{layer: Decimal(layers[layer]) for layer in LAYERS}, "stocks": held_value}
    total = sum(amounts.values(), Decimal(0)) if amounts else Decimal(stored.payload["total"])
    budget = equity_budget(total=total, deductions=deductions, group=group, ratios=ratios, held_cost=held_cost, held_value=held_value)
    if budget["status"] == "ok":
        pyramid = asset_pyramid(amounts, deductions=deductions, stock_ratio=ratios[group]) if amounts else None
        budget = {**budget, "deductions_source": "manual" if manual is not None else "profile", "profile_deductions": format(from_profile, "f"),
                  "reserve": manual, "layers": layers, "pyramid": pyramid, "deposit_source": sources["deposit"],
                  "layer_sources": sources, "cash_source": cash_source, "pyramid_source": "book" if book is not None else "manual",
                  "stock_valuation": valuation}
    return budget, stored.version if stored else 0


def stock_valuation(held, price) -> dict:
    """Held stocks at their latest stored close (owner, 21/11/2026); a ticker without a recent close stays at cost and is named, never
    priced by guess. price: symbol → PricePoint or None."""
    value, unpriced, dates = Decimal(0), [], set()
    for p in held:
        point = price(p.security_id) if price else None
        if point is None:
            value += p.total_cost
            unpriced.append(p.security_id)
        else:
            value += (p.quantity + p.pending_quantity) * point.price
            dates.add(point.session_date.isoformat())
    cost = sum((p.total_cost for p in held), Decimal(0))
    whole = lambda v: format(v.quantize(Decimal(1), ROUND_HALF_UP), "f")  # noqa: E731
    return {"basis": "market", "cost": whole(cost), "value": whole(value), "unpriced": sorted(unpriced), "price_dates": sorted(dates)}


def _dear_loans(repo, owner) -> tuple[list[dict], dict]:
    """(the loans of the property book at or above the owner's rate, how every loan was placed). One without a balance or a rate is named, never guessed."""
    from investment_agent.domain.property_book import PropertyBook
    stored = read_version(repo, owner, "settings", "property_book", None)
    book = PropertyBook.model_validate(stored.payload) if stored else PropertyBook()
    owed = [x for x in book.loans if x.balance is None or x.balance > 0]
    known = [x for x in owed if x.balance is not None and x.rate is not None]
    due = [x for x in known if x.rate >= book.debt_first]
    return ([{"name": x.name, "balance": x.balance, "rate": x.rate} for x in due],
            {"line": format(book.debt_first, "f"), "due": [x.name for x in due], "below": [x.name for x in known if x.rate < book.debt_first],
             "unknown": [x.name for x in owed if x.balance is None or x.rate is None]})


def new_money_view(repo, owner, *, amount: Decimal, quotes: dict, today) -> dict:
    """Tiền mới tháng này đi đâu, on the layers Tháp tài sản shows now. {"status": why} when there are no layers to place it on. Nothing is saved."""
    budget, _ = budget_view(repo, owner, quotes=quotes)
    pyramid = budget.get("pyramid")
    if pyramid is None:
        return {"status": "no_layers" if budget["status"] == "ok" else budget["status"]}
    deductions = Decimal(budget["deductions"])
    book, _ = read_book(repo, owner)
    short = liquidity(book, ledger_cash=ledger_cash(repo, owner), reserve=deductions, today=today)["short"] if book is not None else None
    debts, notes = _dear_loans(repo, owner)
    plan = new_money({l["id"]: Decimal(l["amount"]) for l in pyramid["layers"]}, deductions=deductions, stock_ratio=Decimal(budget["ratio"]), amount=amount, reserve_short=Decimal(short or 0),
                     debts=debts if book is not None else ())  # the reserve always comes before a loan: not checked, no loan is paid
    return {"status": "ok", "reserve_checked": book is not None, "debts": {**notes, "reserve_unknown": book is None}, **plan}

