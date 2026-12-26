from datetime import date
from decimal import Decimal as D

from investment_agent.domain.ledger import parse_events
from investment_agent.domain.return_sources import MarginDebt, fall, year_sources


def cash(i, on, amount, kind="deposit"):
    return {"event_id": i, "type": kind, "effective_at": on, "sequence": 0, "amount": str(amount)}


def trade(i, on, kind, quantity, price):
    return {"event_id": i, "type": kind, "effective_at": on, "sequence": 1, "security_id": "AAA", "quantity": quantity, "price": str(price), "fee": "0", "tax": "0"}


def series(*rows):
    return [{"date": d, "value": str(v), "portfolio": str(p)} for d, v, p in rows]


# the lesson's own example: gain 2,000, average portfolio 15,000 of which 5,000 borrowed, (bought + sold) / 2 = 20,000
EVENTS = parse_events([cash("d", "2025-01-02", 14000), trade("b1", "2026-03-02", "buy", 200, 100), trade("s1", "2026-06-01", "sell", 200, 100)])
SERIES = series(("2025-12-31", 14000, 100), ("2026-03-02", 14000, 100), ("2026-12-31", 16000, 114))


def test_the_lessons_example_multiplies_back_to_twenty_percent():
    r = year_sources(EVENTS, SERIES, year=2026, today=date(2027, 2, 1), debt=MarginDebt(average="5000", interest="0"))
    assert (r["gain"], r["traded"], r["average"], r["own"]) == ("2000", "20000", "15000", "10000")
    assert (r["margin"], r["turnover"], r["leverage"], r["own_return"]) == ("0.1000", "1.3333", "1.5000", "0.2000")
    assert r["strategy"] == "leverage" and not r["partial"] and r["trade_days"] == 2


def test_undeclared_debt_is_neither_leverage_nor_none():
    r = year_sources(EVENTS, SERIES, year=2026, today=date(2027, 2, 1), debt=None)
    assert r["leverage"] is None and r["own_return"] is None and r["strategy"] is None and r["fast"] is False
    assert r["portfolio_return"] == "0.1333"
    assert year_sources(EVENTS, SERIES, year=2026, today=date(2027, 2, 1), debt=MarginDebt(average="0", interest="0"))["strategy"] == "margin"


def test_interest_paid_comes_off_the_gain():
    r = year_sources(EVENTS, SERIES, year=2026, today=date(2027, 2, 1), debt=MarginDebt(average="5000", interest="500"))
    assert (r["net"], r["margin"], r["own_return"], r["portfolio_return"]) == ("1500", "0.0750", "0.1500", "0.1000")


def test_debt_as_large_as_the_portfolio_is_refused_by_name():
    r = year_sources(EVENTS, SERIES, year=2026, today=date(2027, 2, 1), debt=MarginDebt(average="15000", interest="0"))
    assert r["debt_problem"] == "too_large" and r["leverage"] is None and r["own_return"] is None


def test_deposits_and_withdrawals_are_not_gains_and_a_running_year_is_partial():
    events = parse_events([cash("d", "2026-02-02", 1000), cash("w", "2026-05-04", 300, "withdrawal"), trade("b", "2026-02-02", "buy", 10, 50)])
    r = year_sources(events, series(("2026-02-02", 1000, 100), ("2026-06-01", 800, 115)), year=2026, today=date(2026, 6, 2), debt=None)
    assert r["gain"] == "100" and r["partial"] and (r["from"], r["to"]) == ("2026-02-02", "2026-06-01")
    assert r["traded"] == "250"


def test_an_opening_balance_starts_from_its_first_priced_session():
    opening = {"event_id": "o", "type": "opening_balance", "effective_at": "2026-02-02", "sequence": 0, "cash": "0",
               "positions": [{"security_id": "AAA", "quantity": 10, "total_cost": "100"}]}
    r = year_sources(parse_events([opening]), series(("2026-02-02", 500, 100), ("2026-06-01", 600, 120)), year=2026, today=date(2026, 6, 2), debt=None)
    assert r["gain"] == "100" and r["traded"] == "0" and r["margin"] is None and r["turnover"] == "0.0000"


def test_fast_turnover_is_concluded_even_before_the_year_ends():
    events = parse_events([cash("d", "2026-01-05", 1000), trade("b", "2026-01-05", "buy", 20, 50), trade("s", "2026-01-06", "sell", 20, 50),
                           trade("b2", "2026-01-07", "buy", 20, 50), trade("s2", "2026-01-08", "sell", 20, 50)])
    r = year_sources(events, series(("2026-01-05", 1000, 100), ("2026-01-08", 1000, 100)), year=2026, today=date(2026, 1, 9), debt=MarginDebt(average="0", interest="0"))
    assert r["turnover"] == "2.0000" and r["strategy"] == "turnover" and r["fast"]


def test_a_year_without_a_priced_session_says_so():
    assert year_sources(EVENTS, SERIES, year=2024, today=date(2027, 2, 1), debt=None) == {"year": 2024, "reason": "no_sessions"}


def test_the_deepest_fall_and_the_one_now():
    assert fall(series(("a", 1, 100), ("b", 1, 120), ("c", 1, 90), ("d", 1, 114))) == {"deepest": "0.2500", "peak": "b", "trough": "c", "now": "0.0500"}
    assert fall([]) is None
