from datetime import date, timedelta
from decimal import Decimal
from math import cos, sin

from investment_agent.domain.portfolio_links import moves
from investment_agent.domain.restructure import restructure

DAYS = [(date(2026, 1, 1) + timedelta(days=i)).isoformat() for i in range(300)]
D = Decimal


def path(step):
    level, out = 100.0, {}
    for i, d in enumerate(DAYS):
        level *= 1 + step(i)
        out[d] = level
    return out


INDEX = path(lambda i: 0.01 * sin(i))
M = moves({"HOT": path(lambda i: 0.02 * sin(i)), "COOL": path(lambda i: 0.004 * sin(i)), "ODD": path(lambda i: 0.01 * cos(i)), "NEW": {d: 1.0 + i for i, d in enumerate(DAYS[-30:])}}, INDEX, window=750)
ARGS = {"sectors": {}, "betas": {"HOT": "2.00", "COOL": "0.40"}, "fee": D("0.001"), "tax": D("0.001")}


def test_the_plan_stands_beside_the_same_cash_with_the_old_stocks():
    out = restructure({"HOT": D(100)}, D(0), {"HOT": D(36), "COOL": D(36)}, M, **ARGS)
    now, plan, plain = out["now"], out["plan"], out["cash_only"]
    assert (now["beta"], plan["beta"], plain["beta"]) == ("2.00", "0.86", "1.44") and (now["cash"], plan["cash"], plain["cash"]) == ("0.0000", "0.2800", "0.2800")
    assert D(plain["volatility"]) == (D(now["volatility"]) * D("0.72")).quantize(D("0.0001")) or abs(D(plain["volatility"]) - D(now["volatility"]) * D("0.72")) < D("0.0002")
    assert D(plan["fall"]) < D(plain["fall"]) < D(now["fall"]) and out["span"]["sessions"] == 299 and plan["index_correlation"] == "1.00"


def test_what_is_sold_and_bought_and_what_it_costs():
    out = restructure({"HOT": D(100_000_000)}, D(0), {"HOT": D(36), "COOL": D(36)}, M, **ARGS)
    assert out["cost"] == {"sold": "64000000", "bought": "36000000", "tax": "64000", "fee": "100000"} and out["cash_cost"]["sold"] == "28000000" and out["cash_cost"]["bought"] == "0"
    assert [(o["symbol"], o["before"], o["after"], o["money"]) for o in out["orders"]] == [("COOL", "0.0000", "0.3600", "36000000"), ("HOT", "1.0000", "0.3600", "-64000000")]
    assert restructure({"HOT": D(100)}, D(0), {}, M, **{**ARGS, "fee": None})["cost"]["fee"] is None


def test_all_cash_and_a_stock_with_too_few_prices():
    out = restructure({"HOT": D(60)}, D(40), {}, M, **ARGS)
    assert (out["plan"]["cash"], out["plan"]["beta"], out["plan"]["volatility"], out["plan"]["count"]) == ("1.0000", "0.00", "0.0000", 0) and out["now"]["cash"] == "0.4000"
    new = restructure({"HOT": D(60)}, D(40), {"NEW": D(50)}, M, **ARGS)
    assert new["short"] == ["NEW"] and new["span"] is None and new["plan"]["volatility"] is None and new["now"]["beta"] == "1.20" and new["plan"]["missing"] == ["NEW"]
