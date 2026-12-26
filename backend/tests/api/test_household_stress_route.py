"""Thử sức chịu đựng cả nhà from the books; the clock reads 15/01/2027. Synthetic figures."""

from datetime import date, datetime

from investment_agent.market.beta import BetaStore
from investment_agent.market.series import SeriesStore

from signed_client import call
from test_deposit_book_route import client, save_book
from test_financial_level_route import spend
from test_property_book_route import save as save_property

PATH = "/internal/household-stress"


def test_nothing_entered_says_what_each_part_needs(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", PATH).json()
    assert body["net_worth"] is None and body["layers"] is None and body["flow"] is None and body["loans_apart"] is False and body["worst"] is None
    assert body["reasons"] == {"net_worth": "no_property_book", "layers": "no_tower", "flow": "no_cashflow", "cover": "no_deposit_book", "loans": "no_property_book"}


def test_a_shock_moves_every_part_and_saves_nothing(tmp_path):
    c, clock = client(tmp_path)
    spend(c, clock), save_book(c, clock), save_property(c, clock)
    BetaStore(tmp_path).save({"values": {"FPT": {"beta": "1.2"}}})
    before = call(c, clock, "GET", PATH).json()
    assert before["net_worth"]["change"] == "0" and before["flow"]["before"]["cover"]["state"] == "no_need" and not any(before["reasons"].values())
    out = call(c, clock, "POST", PATH, {"market": "-20", "property": "-10", "income": "-100", "rate_add": "2"}).json()
    stocks = next(x for x in out["layers"] if x["id"] == "stocks")
    fall = int(stocks["before"]) - int(stocks["after"])
    assert fall == round(int(stocks["before"]) * 0.24) and int(out["net_worth"]["change"]) == -fall - 100_000_000
    # at hand 305 tr; 10 tr spent a month with no income, the loan's 0,2 tr rise on top and shrinking with the balance
    assert out["flow"]["after"]["payment"] == "11400000" and out["flow"]["after"]["cover"] == {"state": "runs_out", "months": 30}
    assert call(c, clock, "GET", PATH).json() == before


def test_a_holding_without_a_beta_is_named_and_the_deepest_fall_is_offered(tmp_path):
    c, clock = client(tmp_path)
    SeriesStore(tmp_path / "trend-sources").replace("VNINDEX-1d", [(datetime(2020, 1, 2), "100"), (datetime(2020, 3, 2), "60"), (datetime(2021, 1, 4), "120")])
    out = call(c, clock, "POST", PATH, {"market": "-20"}).json()
    assert out["left_out"] == [{"symbol": "FPT", "reason": "no_beta"}]
    assert out["worst"]["depth"] == "-0.4000" and out["worst"]["trough"] == date(2020, 3, 2).isoformat()


def test_a_shock_out_of_range_is_refused(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "POST", PATH, {"market": "-150"}).status_code == 422
