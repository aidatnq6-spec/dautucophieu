from datetime import date

from investment_agent.market.leading import MacroStore

from signed_client import call
from test_passive_income_route import client  # today is 15/1/2027

URL = "/internal/journal/forecasts"
FED = {"who": "Podcast", "text": "Fed tăng thêm 2–3 lần", "metric": "M:fed_effr", "kind": "at", "made_on": "2026-12-20", "due": "2027-12-31", "low": "4.5", "high": "5"}


def add(c, clock, version, rid, **over):
    return call(c, clock, "POST", URL, {"forecast": {**FED, **over}, "expected_version": version, "request_id": rid})


def seed(tmp_path):
    MacroStore(tmp_path).upsert("fed_effr", [(date(2026, 12, 18), "4.14"), (date(2027, 1, 14), "4.14")], entry="auto")


def test_a_forecast_is_kept_named_and_waits(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    empty = call(c, clock, "GET", URL).json()
    assert empty["version"] == 0 and empty["forecasts"] == [] and "M:fed_effr" in [m["id"] for m in empty["metrics"]]
    body = add(c, clock, 0, "fc1").json()
    row = body["forecasts"][0]
    assert row["entered_on"] == "2027-01-15" and row["low"] == "4.5" and row["metric_name"]["label"]
    assert row["result"]["status"] == "waiting" and row["result"]["leaning"] is False and row["result"]["latest"]["value"] == "4.14"
    assert body["people"] == [{"who": "Podcast", "right": 0, "wrong": 0, "waiting": 1, "unknown": 0}]
    assert len(add(c, clock, 1, "fc2", who="Tôi").json()["forecasts"]) == 2


def test_it_settles_itself_when_the_figures_come(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    add(c, clock, 0, "fc1", kind="touch", low=None, high=None, level="4.5", direction="up")
    MacroStore(tmp_path).upsert("fed_effr", [(date(2027, 3, 20), "4.6")], entry="auto")
    out = call(c, clock, "GET", URL).json()
    assert out["forecasts"][0]["result"]["status"] == "right" and out["people"][0]["right"] == 1


def test_dates_already_past_and_figures_not_stored_are_refused(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    assert add(c, clock, 0, "fc1", due="2027-01-15").json()["code"] == "invalid_dates"
    assert add(c, clock, 0, "fc2", made_on="2027-01-16").json()["code"] == "invalid_dates"
    assert add(c, clock, 0, "fc3", metric="S:ZZZ").json()["code"] == "no_figures"
    assert add(c, clock, 0, "fc4", metric="M:../x").status_code == 422 and add(c, clock, 0, "fc5", low=None, high=None).status_code == 422
    assert add(c, clock, 0, "fc6").status_code == 200 and add(c, clock, 0, "fc7").status_code == 409


def test_one_can_be_removed_but_not_rewritten(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    fid = add(c, clock, 0, "fc1").json()["forecasts"][0]["id"]
    out = call(c, clock, "POST", f"{URL}/remove", {"id": fid, "expected_version": 1, "request_id": "fc2"}).json()
    assert out["forecasts"] == [] and out["version"] == 2
    assert call(c, clock, "PUT", URL, {}).status_code == 405
