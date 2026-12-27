from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.series import SeriesStore
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call
from test_overview_route import MARKET, buy_fpt, setup_owner  # FPT bought 100 × 50,000 = 5 tr; 1 tỷ investable capital


def client(tmp_path):
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2026, 10, 1), "40"), (datetime(2027, 1, 14), "60")])  # +50% in 3.5 months
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=MARKET, data_dir=tmp_path)
    c = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    setup_owner(c, clock)
    buy_fpt(c, clock)
    return c, clock


def test_a_large_buy_after_a_run_up_is_flagged_with_numbers(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/buy-check/fpt/300000000").json()  # 6 tr at market + 300 tr on 1 tỷ capital
    kinds = {f["kind"]: f for f in body["flags"]}
    assert kinds["ticker"]["weight"] == "0.3060" and kinds["ticker"]["limit"] == "0.25"
    assert kinds["fomo"]["change"] == "0.5000"
    assert body["symbol"] == "FPT" and body["amount"] == "300000000"


def test_a_small_buy_without_a_run_up_has_no_flags(tmp_path):
    c, clock = client(tmp_path)
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2026, 10, 1), "58")])
    assert call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()["flags"] == []


def test_bad_input_is_refused(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/buy-check/FPT/abc").status_code == 422
    assert call(c, clock, "GET", "/internal/buy-check/FPT/-5").status_code == 422


def test_a_buy_that_pushes_the_stock_layer_over_its_target_is_flagged_with_the_bottom_up_rule(tmp_path):
    c, clock = client(tmp_path)  # Cân bằng 35%
    call(c, clock, "PUT", "/internal/equity-budget", {"layers": {"deposit": "50000000", "bond": "0", "gold": "0", "crypto": "0"}, "reserve": "0",
                                                     "expected_version": 0, "request_id": "eb1"})
    kinds = {f["kind"]: f for f in call(c, clock, "GET", "/internal/buy-check/FPT/90000000").json()["flags"]}
    assert "stocks_layer" in kinds and kinds["bottom_up"] == {"kind": "bottom_up", "short": "gold", "over": ["stocks"]}


def test_a_burst_in_the_stored_bars_is_flagged_and_bars_older_than_the_close_are_missing(tmp_path, monkeypatch):
    from decimal import Decimal

    from investment_agent.services import flow_board
    c, clock = client(tmp_path)
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2026, 10, 1), "58")])
    until = [date(2027, 1, 14)]

    def stored(data_dir, store=None):
        rows = [(100, 100, 100, 1000)] * 25 + [(107, 100, 107, 3000)]
        return lambda symbol: [(until[0] - timedelta(days=len(rows) - 1 - i), Decimal(h), Decimal(lo), Decimal(cl), v) for i, (h, lo, cl, v) in enumerate(rows)]
    monkeypatch.setattr(flow_board, "stored_bars", stored)
    body = call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()
    assert [f["kind"] for f in body["flags"]] == ["burst"] and body["flags"][0]["half"] == "104" and body["burst"] == "seen"
    until[0] = date(2027, 1, 11)
    body = call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()
    assert body["flags"] == [] and body["burst"] == "missing"


def test_where_a_stop_could_stand_comes_with_the_money_lost_there(tmp_path):
    from investment_agent.market.price_history import PriceHistoryStore
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()["stop"] == {"status": "missing"}
    PriceHistoryStore(tmp_path).save("FPT", {"closes": [["2027-01-08", "60"], ["2027-01-11", "50"], ["2027-01-14", "60"]]})
    stop = call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()["stop"]
    assert (stop["on"], stop["candle"], stop["candle_reason"]) == ("2027-01-14", None, "no_bar")
    assert stop["old_low"] == {"level": "50.00", "on": "2027-01-11", "away": "-0.1667", "loss": "1666667"}


def test_narrow_room_and_a_price_right_over_the_old_low_are_flagged(tmp_path):
    from investment_agent.market.price_history import PriceHistoryStore
    c, clock = client(tmp_path)
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2026, 10, 1), "58")])
    body = call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()
    assert body["room"] is None and body["flags"] == []
    PriceHistoryStore(tmp_path).save("FPT", {"closes": [["2027-01-08", "60"], ["2027-01-11", "54"], ["2027-01-12", "60"], ["2027-01-13", "54"], ["2027-01-14", "55"]]})
    body = call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()
    assert [f["kind"] for f in body["flags"]] == ["narrow_room", "near_low"]
    assert (body["room"]["above"]["level"], body["room"]["below"]["level"], body["room"]["room"]) == ("60.00", "54.00", "0.1111")


def test_a_buy_of_a_held_ticker_comes_with_what_is_held_and_at_what_cost(tmp_path):
    from decimal import Decimal
    c, clock = client(tmp_path)
    held = call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()["held"]
    assert held["quantity"] == 100 and Decimal(held["average_cost"]) >= 50000   # bought 100 at 50.000, its fee included
    assert call(c, clock, "GET", "/internal/buy-check/VCB/10000000").json()["held"] is None


def test_a_ticker_far_above_its_ten_week_average_is_flagged(tmp_path):
    c, clock = client(tmp_path)
    last = datetime.fromtimestamp(clock.now).replace(hour=0, minute=0, second=0, microsecond=0)
    last -= timedelta(days=last.weekday() + 3)   # the Friday before this week
    SeriesStore(tmp_path / "trend-sources").replace("FPT-1d", [(last - timedelta(days=7 * k), "120" if k == 0 else "100") for k in range(14, -1, -1)])
    body = call(c, clock, "GET", "/internal/buy-check/FPT/10000000").json()
    assert [(f["kind"], f["away"]) for f in body["flags"]] == [("far_week", "0.1765")]
