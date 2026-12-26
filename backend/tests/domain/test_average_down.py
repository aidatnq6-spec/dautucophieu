from datetime import date, timedelta

from investment_agent.domain.average_down import average_downs, buying_down, thesis_on
from investment_agent.domain.ledger import parse_events

TODAY, START = date(2026, 11, 2), date(2025, 1, 1)


def ev(*rows):
    out = [{"event_id": "d0", "type": "deposit", "effective_at": "2025-01-01", "sequence": 0, "amount": "1000000000"}]
    out += [{"event_id": f"e{i}", "type": k, "effective_at": d, "sequence": i, "security_id": s, "quantity": q, "price": p, "fee": "0", "tax": "0"} for i, (k, d, s, q, p) in enumerate(rows, 1)]
    return parse_events(out)


def days(values):
    return [(START + timedelta(days=i), float(v)) for i, v in enumerate(values)]


CLOSES = {"HPG": days([20] * 30 + [15] * 30 + [12] * 30 + [24] * 580)}
INDEX = days([1000] * 670)
BUYS = (("buy", "2025-01-05", "HPG", 100, "20000"), ("buy", "2025-02-05", "HPG", 100, "15000"), ("buy", "2025-03-05", "HPG", 100, "12000"), ("buy", "2025-06-05", "HPG", 100, "24000"))


def run(events, **over):
    return average_downs(events, **{"closes": CLOSES, "index": INDEX, "journal": [], "theses": [], "today": TODAY, **over})


def test_only_the_buys_made_in_loss_are_named_newest_first():
    out = run(ev(*BUYS))
    assert [(r["date"], r["loss"], r["nth"], r["outlay"]) for r in out["rows"]] == [("2025-03-05", "-0.3143", 2, "1200000"), ("2025-02-05", "-0.2500", 1, "1500000")]  # 12 against 17,5
    assert out["rows"][0]["after"]["change"] == "1.0000" and out["rows"][0]["since"] == "1.0000"
    assert {k: g["count"] for k, g in out["groups"].items()} == {"first": 1, "down": 2, "other": 1} and out["groups"]["down"]["mean"] is None  # under five: no conclusion


def test_the_count_starts_again_once_all_is_sold():
    out = run(ev(BUYS[0], BUYS[1], ("sell", "2025-02-10", "HPG", 200, "15000"), ("buy", "2025-02-20", "HPG", 100, "15000"), BUYS[2]))
    assert [(r["date"], r["nth"], r["start"]) for r in out["rows"]] == [("2025-03-05", 1, "2025-02-20"), ("2025-02-05", 1, "2025-01-05")]


def test_a_reason_written_or_a_thesis_still_standing_explains_a_buy():
    thesis = {"symbol": "HPG", "created_on": "2025-01-05", "closed_on": None, "conditions": [{"kind": "loss_vs_cost", "status": "broken", "broken_on": "2025-03-01"}], "history": []}
    out = run(ev(*BUYS), theses=[thesis])
    assert [r["thesis"]["state"] for r in out["rows"]] == ["broken", "held"] and out["broken"] == 1 and out["unexplained"] == 1
    assert out["rows"][0]["thesis"] == {"state": "broken", "label": "Lỗ so với giá vốn", "on": "2025-03-01"}
    assert run(ev(*BUYS), journal=[{"ledger_event_id": "e3", "reason": True}])["unexplained"] == 1
    assert thesis_on([{**thesis, "closed_on": "2025-01-20"}], "HPG", date(2025, 2, 5))["state"] == "none"


def test_a_buy_without_a_price_is_counted_not_guessed():
    out = run(ev(*BUYS), closes={})
    assert out["rows"] == [] and out["unknown"] == 3


def test_before_a_buy_only_a_holding_in_loss_is_told():
    points = CLOSES["HPG"][:70]
    assert buying_down(ev(*BUYS[:2]), "HPG", points=points, theses=[], today=date(2025, 3, 11)) == {"loss": "-0.3143", "nth": 2, "thesis": {"state": "none", "label": None, "on": None}}
    assert buying_down(ev(*BUYS[:2]), "HPG", points=CLOSES["HPG"], theses=[], today=date(2025, 6, 1)) is None
    assert buying_down(ev(*BUYS[:2]), "FPT", points=[], theses=[], today=TODAY) is None
    assert buying_down(ev(*BUYS[:1], ("sell", "2025-01-20", "HPG", 100, "20000")), "HPG", points=points, theses=[], today=date(2025, 3, 11)) is None
