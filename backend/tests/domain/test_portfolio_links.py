from datetime import date, timedelta
from decimal import Decimal
from math import sin

from investment_agent.domain.portfolio_links import beta_level, moves, risk_figures, snapshot, twins_of

DAYS = [(date(2025, 1, 1) + timedelta(days=i)).isoformat() for i in range(261)]


def prices(step):
    level, out = 100.0, {}
    for i, d in enumerate(DAYS):
        level *= 1 + step(i)
        out[d] = level
    return out


UP = lambda i: 0.01 * sin(i)  # noqa: E731
OTHER = lambda i: 0.01 * sin(i * 2.7 + 1)  # noqa: E731
INDEX = prices(UP)
CLOSES = {"AAA": prices(UP), "BBB": prices(lambda i: 2 * UP(i)), "CCC": prices(OTHER)}
SECTORS = {"AAA": "Thép", "BBB": "Chứng khoán", "CCC": "Bán lẻ"}


def look(values, betas=None, closes=CLOSES):
    return snapshot({k: Decimal(v) for k, v in values.items()}, moves(closes, INDEX), sectors=SECTORS, betas=betas or {})


def test_two_that_move_together_are_named_even_across_sectors():
    out = look({"AAA": 50, "BBB": 25, "CCC": 25})
    first = out["pairs"][0]
    assert (first["a"], first["b"], first["correlation"], first["twin"], first["same_sector"]) == ("AAA", "BBB", "1.00", True, False)
    assert [p["twin"] for p in out["pairs"][1:]] == [False, False] and out["count"] == 3 and out["size"] == "few"
    assert out["effective"] == "2.7"  # 1 / (0,5² + 0,25² + 0,25²)
    assert twins_of("BBB", ["AAA", "CCC", "BBB"], moves(CLOSES, INDEX)) == [{"symbol": "AAA", "correlation": "1.00"}]


def test_what_spreading_saved_is_the_gap_to_the_average_of_each_alone():
    same, mixed = look({"AAA": 50, "BBB": 50})["volatility"], look({"AAA": 50, "CCC": 50})["volatility"]
    assert same["portfolio"] == same["alone"] and Decimal(mixed["portfolio"]) < Decimal(mixed["alone"])


def test_beta_takes_the_published_one_first_and_measures_the_rest():
    out = look({"AAA": 50, "BBB": 50}, betas={"AAA": "0.80"})["beta"]
    assert [(r["symbol"], r["beta"], r["measured"]) for r in out["rows"]] == [("AAA", "0.80", False), ("BBB", "2.00", True)]
    assert out["portfolio"] == "1.40" and out["rows"][1]["part"] == "1.00" and out["missing"] == []


def test_a_short_history_is_named_and_not_guessed():
    out = look({"AAA": 50, "NEW": 50}, closes={**CLOSES, "NEW": {d: 10.0 + i for i, d in enumerate(DAYS[-40:])}})
    assert out["short"] == [{"symbol": "NEW", "sessions": 39}] and out["pairs"] == [] and out["beta"]["missing"] == ["NEW"] and out["beta"]["portfolio"] is None
    assert out["volatility"] is None
    assert look({})["count"] == 0


def test_a_gap_in_the_prices_is_never_bridged():
    holed = {d: v for d, v in CLOSES["AAA"].items() if d != DAYS[200]}
    assert len(moves({"AAA": holed}, INDEX)["stocks"]["AAA"]) == 248  # 250 sessions, the day and the one after it have no move


def series(own, n=260):
    a, b, out = 100.0, 100.0, []
    for i in range(n):
        a, b = a * (1 + own(i)), b * (1 + UP(i))
        out.append({"date": DAYS[i], "portfolio": f"{a:.6f}", "vnindex": f"{b:.6f}"})
    return out


def test_alpha_is_what_the_market_and_its_beta_do_not_explain():
    out = risk_figures(series(lambda i: UP(i) + 0.001), rf=Decimal("0.05"))
    assert out["reason"] is None and out["beta"] == "1.00" and abs(Decimal(out["alpha"]) - Decimal("0.25")) < Decimal("0.002")
    assert Decimal(out["sortino"]) > Decimal(out["sharpe"]) > 0


def test_a_ledger_under_a_year_is_not_judged():
    out = risk_figures(series(UP, 100), rf=Decimal("0.05"))
    assert out == {"sessions": 99, "needed": 250, "reason": "short"} and risk_figures(series(UP), rf=None)["reason"] == "no_rate"


def test_each_stock_carries_its_risk_and_the_lessons_four_marks():
    out = look({"AAA": 50, "CCC": 50}, betas={"AAA": "1.21", "CCC": "0.79"})
    a, c = out["beta"]["rows"]
    assert (a["level"], c["level"], out["beta"]["level"]) == ("attack", "defend", "market") and a["index_correlation"] == "1.00" and a["volatility"] == out["market_volatility"]
    assert [beta_level(Decimal(b)) for b in ("1.20", "1.00", "0.99", "0.80", "0.79")] == ["market", "market", "low", "low", "defend"] and beta_level(None) is None
