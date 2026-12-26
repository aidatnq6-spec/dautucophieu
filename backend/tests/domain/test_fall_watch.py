from datetime import date, timedelta
from decimal import Decimal

from investment_agent.domain.fall_watch import account_fall, flat_run, index_falls, turned_over
from investment_agent.domain.ledger import parse_events

D0 = date(2025, 1, 1)
day = lambda i: D0 + timedelta(days=i)  # noqa: E731
point = lambda i, own, index, value="100000000": {"date": day(i).isoformat(), "portfolio": own, "vnindex": index, "value": value}  # noqa: E731


def test_the_fall_is_split_by_beta_and_told_past_the_limit():
    series = [point(0, "100.00", "100.00"), point(1, "120.00", "110.00"), point(2, "100.80", "99.00")]
    out = account_fall(series, limit=Decimal(15), beta=Decimal("0.80"))
    assert (out["peak"], out["change"], out["index"], out["market_part"], out["own_part"], out["hit"]) == ("2025-01-02", "-0.1600", "-0.1000", "-0.0800", "-0.0800", True)
    assert account_fall(series, limit=Decimal(20), beta=None) | {"date": ""} == {"date": "", "peak": "2025-01-02", "change": "-0.1600", "index": "-0.1000", "market_part": None, "own_part": None, "beta": None, "hit": False, "room": "0.0400", "sessions": 3}
    assert account_fall([], limit=Decimal(15), beta=None) is None


def test_past_falls_count_once_until_the_index_is_back():
    closes = {day(i): 100.0 for i in range(260)}
    closes |= {day(260 + i): v for i, v in enumerate([84.0, 90.0, 83.0, *[88.0] * 118, 96.0, 84.0])}
    out = index_falls(closes, limit=Decimal(15))
    assert (out["count"], out["judged"], out["higher"], out["median"]) == (2, 1, 1, "0.0476") and out["rows"][1]["lowest"] == "-0.0119" and out["rows"][0]["after"] is None


def test_a_run_is_flat_only_while_its_ends_stay_within_a_tenth():
    closes = {day(0): 80.0} | {day(1 + i): 100.0 + i % 10 for i in range(60)}
    out = flat_run(closes)
    assert (out["from"], out["sessions"], out["low"], out["high"], out["sideways"]) == ("2025-01-02", 60, "100.00", "109.00", True)
    assert flat_run({**closes, day(61): 111.0})["sessions"] < 60 and flat_run({}) is None


def test_orders_of_the_span_over_the_mean_account():
    trade = lambda i, kind, n: {"type": kind, "security_id": "AAA", "quantity": n, "price": "20000", "fee": "10000", "tax": "0" if kind == "buy" else "5000", "event_id": f"e{i}", "sequence": i, "effective_at": day(i).isoformat()}  # noqa: E731
    events = list(parse_events([{"type": "deposit", "amount": "100000000", "event_id": "e0", "sequence": 0 + 1, "effective_at": day(0).isoformat()}, {**trade(2, "buy", 1000)}, {**trade(5, "buy", 300)}, {**trade(6, "sell", 500)}]))
    series = [point(i, "100", "100") for i in range(8)]
    out = turned_over(events, series, since=day(4))
    assert (out["bought"], out["sold"], out["share"], out["status"], out["cost"], out["orders"], out["opening"]) == ("6000000", "10000000", "0.0800", "within", "25000", 2, False)
    assert turned_over(events, series, since=day(0))["status"] == "over" and turned_over(events, series, since=day(7))["status"] == "under" and turned_over(events, series, since=day(9)) is None
