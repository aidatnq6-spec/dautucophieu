"""Cách xử lý khi sai (Elliott, Bài 21)."""

from datetime import date

from investment_agent.domain.exit_plans import exit_rows
from investment_agent.domain.journal import JournalEntry
from investment_agent.domain.trade_plan import PlanInput, anchored

CLOSES = [["2027-01-08", "60"], ["2027-01-11", "56"], ["2027-01-12", "53"]]


def entry(symbol, on, stop="54", kind="buy", key="e"):
    plan = anchored(PlanInput(price="60000", stop=stop, stop_from="own"), CLOSES[:1]) if stop else None
    return JournalEntry(entry_id=f"{key}-{symbol}-{on}-{stop}", symbol=symbol, kind=kind, created_on=date.fromisoformat(on), reason="", plan=plan)


def period(symbol, start="2027-01-05", end=None):
    return {"symbol": symbol, "start": start, "end": end}


def rows(periods, entries=(), theses=(), alerts=(), closes=CLOSES):
    return {r["symbol"]: r for r in exit_rows(list(periods), list(entries), list(theses), list(alerts), lambda s: closes)}


def test_a_ticker_with_nothing_in_place_comes_first_and_a_sold_one_is_left_out():
    alert = {"symbol": "AAA", "op": "below", "price": "50", "triggered_at": None}
    got = exit_rows([period("AAA"), period("BBB"), period("CCC", end="2027-01-10")], [], [], [alert], lambda s: [])
    assert [(r["symbol"], r["ready"], r["alerts"]) for r in got] == [("BBB", False, []), ("AAA", True, ["50"])]


def test_only_a_stop_kept_since_this_holding_began_counts_and_the_newest_one_is_told():
    got = rows([period("AAA")], [entry("AAA", "2027-01-08", "50"), entry("AAA", "2027-01-08", "54"), entry("BBB", "2027-01-08")])["AAA"]
    assert got["plan"] == {"on": "2027-01-08", "stop": "54", "stop_on": "2027-01-12", "followed": True} and got["ready"]
    old = rows([period("AAA", start="2027-01-09")], [entry("AAA", "2027-01-08")])["AAA"]
    assert old["plan"] is None and not old["ready"]
    assert rows([period("AAA")], [entry("AAA", "2027-01-08", None)])["AAA"]["plan"] is None


def test_the_stop_follows_an_adjusted_price_and_says_when_it_cannot_be_followed():
    halved = [[d, str(float(c) / 2)] for d, c in CLOSES]
    assert rows([period("AAA")], [entry("AAA", "2027-01-08")], closes=halved)["AAA"]["plan"]["stop"] == "27.00"
    lost = rows([period("AAA")], [entry("AAA", "2027-01-08")], closes=[])["AAA"]["plan"]
    assert (lost["stop"], lost["stop_on"], lost["followed"]) == ("54", None, False)


def test_a_closed_thesis_one_without_conditions_and_a_fired_or_upward_alert_are_nothing_in_place():
    theses = [{"symbol": "AAA", "closed_on": "2027-01-10", "conditions": [{}]}, {"symbol": "AAA", "closed_on": None, "conditions": []}]
    alerts = [{"symbol": "AAA", "op": "above", "price": "70", "triggered_at": None}, {"symbol": "AAA", "op": "below", "price": "50", "triggered_at": "2027-01-10T09:00:00"}]
    assert not rows([period("AAA")], theses=theses, alerts=alerts)["AAA"]["ready"]
    open_ = [{"symbol": "AAA", "closed_on": None, "conditions": [{}, {}]}]
    assert rows([period("AAA")], theses=open_)["AAA"]["conditions"] == 2
