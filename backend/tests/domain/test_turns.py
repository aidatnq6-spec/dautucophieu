from datetime import date
from decimal import Decimal

from investment_agent.domain.ledger import parse_events
from investment_agent.domain.turns import turns

LOG = [{"type": "deposit", "amount": "100000000"}, {"type": "buy", "security_id": "AAA", "quantity": 1000, "price": "20000", "fee": "0", "tax": "0"},
       {"type": "buy", "security_id": "BBB", "quantity": 1000, "price": "30000", "fee": "0", "tax": "0"}]
ENDS = [date(2026, 1, 30), date(2026, 2, 27), date(2026, 3, 31)]


def ledger(extra=()):
    rows = [(date(2026, 1, 5), e) for e in LOG] + list(extra)
    return list(parse_events([{**e, "event_id": f"e{i}", "sequence": i, "effective_at": d.isoformat()} for i, (d, e) in enumerate(rows, 1)]))


def closes(a, b):
    return {"AAA": dict(zip([date(2026, 1, 5), *ENDS], a)), "BBB": dict(zip([date(2026, 1, 5), *ENDS], b))}


def test_each_month_names_who_lifted_and_who_dragged():
    out = turns(ledger(), closes=closes([20000, 22000, 21000, 21000], [30000, 29000, 33000, 34000]), sessions=[date(2026, 1, 5), *ENDS], today=date(2026, 3, 31))
    first, second, third = out["months"]
    assert (first["month"], first["total"], first["best"], first["worst"]) == ("2026-01", "1000000", {"symbol": "AAA", "gain": "2000000"}, {"symbol": "BBB", "gain": "-1000000"})
    assert second["best"]["symbol"] == "BBB" and (third["rose"], third["held"], third["worst"]) == (1, 2, None)
    assert out["leaders"] == ["AAA", "BBB"] and [(s["symbol"], s["gain"]) for s in out["stocks"]] == [("BBB", "4000000"), ("AAA", "1000000")] and out["top_share"] == "0.8000"


def test_money_put_in_or_taken_out_is_not_a_gain_but_a_dividend_and_a_fee_are():
    extra = [(date(2026, 2, 10), {"type": "buy", "security_id": "AAA", "quantity": 1000, "price": "22000", "fee": "50000", "tax": "0"}),
             (date(2026, 3, 10), {"type": "sell", "security_id": "BBB", "quantity": 1000, "price": "31000", "fee": "0", "tax": "31000"})]
    out = turns(ledger(extra), closes=closes([20000, 22000, 22000, 22000], [30000, 30000, 30000, 99000]), sessions=[date(2026, 1, 5), *ENDS], today=date(2026, 3, 31))
    assert [m["total"] for m in out["months"]] == ["2000000", "-50000", "969000"]
    assert out["months"][2]["best"] == {"symbol": "BBB", "gain": "969000"}


def test_a_month_without_every_price_is_told_and_not_counted():
    c = closes([20000, 22000, 21000, 21000], [30000, 29000, 33000, 34000])
    del c["BBB"][ENDS[1]]
    out = turns(ledger(), closes=c, sessions=[date(2026, 1, 5), *ENDS], today=date(2026, 3, 31))
    assert [(m["month"], m["missing"]) for m in out["months"]] == [("2026-01", []), ("2026-02", ["BBB"]), ("2026-03", ["BBB"])]
    assert turns([], closes={}, sessions=[], today=date(2026, 3, 31)) == {"months": [], "stocks": [], "leaders": [], "top_share": None}
