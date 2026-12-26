"""Quy trình danh mục over HTTP; the clock reads 15/01/2027. Synthetic figures."""

from datetime import datetime

from investment_agent.market.series import SeriesStore

from signed_client import call
from test_deposit_book_route import client as bare_client

PATH = "/internal/process"


def client(tmp_path):  # deposit 100M on 04/01, 100 FPT bought at 50,000 on 05/01
    series = SeriesStore(tmp_path / "trend-sources")
    series.upsert("FPT-1d", [(datetime(2027, 1, d), v) for d, v in ((5, "50"), (6, "55"), (7, "60"))])
    series.upsert("VNINDEX-1d", [(datetime(2027, 1, d), v) for d, v in ((5, "1000"), (6, "1010"), (7, "1030"))])
    return bare_client(tmp_path)


def put(c, clock, part, body, version=0, rid="pr1"):
    return call(c, clock, "PUT", f"{PATH}/{part}", {**body, "expected_version": version, "request_id": rid})


def test_the_page_splits_the_year_and_says_the_debt_is_undeclared(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", PATH).json()
    (year,) = body["years"]
    assert year["year"] == 2027 and year["partial"] and year["gain"] == "1000000" and year["traded"] == "2500000" and year["leverage"] is None
    assert body["strategy"] is None and body["checks"] == [] and body["versions"] == {"debt": 0, "strategy": 0, "steps": 0}
    steps = {s["id"]: s for s in body["steps"]}
    assert len(steps) == 8 and steps["goal"]["last"] and steps["execute"]["last"] == "2027-01-05" and steps["evaluate"]["status"] == "never"


def test_declared_debt_gives_the_return_on_own_money_and_can_be_taken_back(tmp_path):
    c, clock = client(tmp_path)
    body = put(c, clock, "debt", {"year": 2027, "debt": {"average": "50000000", "interest": "0"}}).json()
    assert body["versions"]["debt"] == 1 and body["years"][0]["strategy"] == "leverage" and body["years"][0]["own"] == "50500000"
    assert put(c, clock, "debt", {"year": 2027, "debt": None}, 0, "pr2").status_code == 409
    body = put(c, clock, "debt", {"year": 2027, "debt": None}, 1, "pr3").json()
    assert body["years"][0]["debt"] is None
    assert put(c, clock, "debt", {"year": 2019, "debt": None}, 2, "pr4").status_code == 422


def test_a_strategy_is_kept_and_checked(tmp_path):
    c, clock = client(tmp_path)
    body = put(c, clock, "strategy", {"choice": "margin", "time": "monthly", "max_loss": "20", "note": "giữ lâu"}).json()
    assert body["strategy"] == {"choice": "margin", "time": "monthly", "max_loss": "20", "note": "giữ lâu"}
    assert {k["id"]: k["status"] for k in body["checks"]} == {"turnover-2027": "ok", "debt-2027": "unknown", "time-2027": "ok", "loss": "ok"}
    assert next(s for s in body["steps"] if s["id"] == "goal")["what"]
    assert put(c, clock, "strategy", {"choice": "none", "time": "monthly", "max_loss": "20"}, 1, "pr2").status_code == 422


def test_a_step_is_marked_today_and_its_months_changed(tmp_path):
    c, clock = client(tmp_path)
    body = put(c, clock, "steps", {"months": {"evaluate": 3}, "mark": "evaluate"}).json()
    step = next(s for s in body["steps"] if s["id"] == "evaluate")
    assert (step["last"], step["months"], step["due"]) == ("2027-01-15", 3, "2027-04-15")
    body = put(c, clock, "steps", {"months": {}, "mark": None}, 1, "pr2").json()
    step = next(s for s in body["steps"] if s["id"] == "evaluate")
    assert step["last"] == "2027-01-15" and step["months"] == 6  # the mark stays
    assert put(c, clock, "steps", {"months": {"execute": 3}, "mark": None}, 2, "pr3").status_code == 422


def test_without_price_history_the_years_say_so(tmp_path):
    c, clock = bare_client(tmp_path)
    body = call(c, clock, "GET", PATH).json()
    assert body["years"] == [{"year": 2027, "reason": "no_sessions"}]


def test_the_ledgers_year_stands_beside_what_each_layer_earned_over_the_same_days(tmp_path):
    c, clock = client(tmp_path)
    (row,) = call(c, clock, "GET", PATH).json()["against_floor"]
    assert (row["year"], row["from"], row["to"], row["own"], row["whole"]) == (2027, "2027-01-05", "2027-01-07", "0.0100", False)
    assert row["layers"]["stocks"] == "0.0300" and row["layers"]["gold"] is None and row["layers"]["dividend"] is None
