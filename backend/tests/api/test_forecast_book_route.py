from datetime import date

from investment_agent.api.auth import OwnerContext
from investment_agent.market.leading import MacroStore
from investment_agent.services.forecast_book import notify_settled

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


def test_a_result_is_told_once_and_again_only_when_it_turns_over(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    add(c, clock, 0, "fc1", text="Fed lên 4,5%", kind="touch", low=None, high=None, level="4.5", direction="up")
    add(c, clock, 1, "fc2", text="Cuối năm từ 4,5% đến 5%")
    owner, repo, sent = OwnerContext(uid="owner-1", role="owner", correlation_id="t"), c.app.state.personal_repository, []

    def tell(day, rid, ok=True):
        return notify_settled(repo, owner, tmp_path, send=lambda text: sent.append(text) or ok, today=day, request_id=rid)

    assert tell(date(2027, 1, 16), "n1") == {"status": "ok", "due": 0, "sent": False} and sent == []
    MacroStore(tmp_path).upsert("fed_effr", [(date(2027, 3, 20), "4.6")], entry="auto")
    assert tell(date(2027, 3, 21), "n2", ok=False)["sent"] is False  # not marked: tried again
    assert tell(date(2027, 3, 22), "n3") == {"status": "ok", "due": 1, "sent": True}
    assert "✅ Đúng: Fed lên 4,5%" in sent[-1] and "đã chạm 4,6%/năm ngày 20/03/2027" in sent[-1] and "Podcast: đúng 1/1 dự báo đã chấm" in sent[-1] and "Cuối năm" not in sent[-1]
    assert tell(date(2027, 3, 23), "n4")["due"] == 0 and len(sent) == 2
    MacroStore(tmp_path).upsert("fed_effr", [(date(2027, 12, 30), "5.2"), (date(2028, 1, 3), "5.2")], entry="auto")
    assert tell(date(2028, 1, 4), "n5")["sent"] and "❌ Sai: Cuối năm từ 4,5% đến 5%" in sent[-1] and "đúng 1/2" in sent[-1]
    body = call(c, clock, "GET", URL).json()
    assert len(body["forecasts"]) == 2 and "told" not in body["forecasts"][0]


def test_a_forecast_past_its_day_without_figures_is_told_too(tmp_path):
    seed(tmp_path)
    c, clock = client(tmp_path)
    add(c, clock, 0, "fc1")
    MacroStore(tmp_path).upsert("fed_effr", [(date(2028, 3, 1), "4.6")], entry="auto")
    sent = []
    out = notify_settled(c.app.state.personal_repository, OwnerContext(uid="owner-1", role="owner", correlation_id="t"), tmp_path, send=lambda text: sent.append(text) or True,
                         today=date(2028, 3, 2), request_id="n1")
    assert out["sent"] and "Không chấm được" in sent[0] and "đã chấm" not in sent[0]
