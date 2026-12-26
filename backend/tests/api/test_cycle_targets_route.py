from datetime import date

from investment_agent.market.leading import MacroStore

from signed_client import call
from test_deposit_book_route import client, save_layers

MIX = {"deposit": "40", "bond": "10", "gold": "10", "stocks": "35", "crypto": "5"}


def falling(tmp_path):
    MacroStore(tmp_path).upsert("deposit_12m", [(date(2026, 6, 1), "6.5"), (date(2027, 1, 14), "5")], entry="auto")


def save(c, clock, version=0, rid="ct1", **targets):
    return call(c, clock, "PUT", "/internal/cycle-targets", {"up": None, "down": None, "flat": None, **targets, "expected_version": version, "request_id": rid})


def test_the_current_phases_targets_are_compared_with_the_tower(tmp_path):
    c, clock = client(tmp_path)
    falling(tmp_path)
    save_layers(c, clock)  # reserve 120, cash 95, deposits 300, gold 100, stocks 6 at market (5 at cost): base 501 tr
    r = save(c, clock, down=MIX)
    assert r.status_code == 200
    body = r.json()
    assert body["phase"] == "down" and body["basis"] == "vietnam" and body["reason"] is None and body["version"] == 1
    rows = {x["id"]: x for x in body["rows"]}
    assert rows["deposit"]["held"] == "395000000" and rows["deposit"]["gap"] == "-194600000"  # 40% of 501 tr less deposits and cash
    assert rows["stocks"]["gap"] == "169350000"
    assert body["targets"]["down"]["stocks"] == "35" and body["targets"]["up"] is None


def test_a_phase_without_targets_says_so_and_shows_no_rows(tmp_path):
    c, clock = client(tmp_path)
    falling(tmp_path)
    save_layers(c, clock)
    body = save(c, clock, up=MIX).json()
    assert body["phase"] == "down" and body["reason"] == "no_target" and body["rows"] == []


def test_no_tower_or_no_phase_is_said_rather_than_guessed(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", "/internal/cycle-targets").json()["phase"] is None
    assert call(c, clock, "GET", "/internal/cycle-targets").json()["reason"] == "no_phase"
    falling(tmp_path)
    body = call(c, clock, "GET", "/internal/cycle-targets").json()
    assert body["reason"] == "no_total" and body["version"] == 0


def test_saving_targets_leaves_the_tower_as_it_was(tmp_path):
    c, clock = client(tmp_path)
    falling(tmp_path)
    save_layers(c, clock)
    before = call(c, clock, "GET", "/internal/equity-budget").json()
    save(c, clock, down=MIX)
    assert call(c, clock, "GET", "/internal/equity-budget").json() == before


def test_a_stale_version_and_a_mix_not_at_100_are_refused(tmp_path):
    c, clock = client(tmp_path)
    assert save(c, clock, down=MIX).status_code == 200
    assert save(c, clock, version=0, rid="ct2", down=MIX).status_code == 409
    assert save(c, clock, version=1, rid="ct3", down={**MIX, "stocks": "30"}).status_code == 422


MOVED = {**MIX, "deposit": "50", "stocks": "25"}


def test_changing_a_mix_needs_a_reason_and_keeps_it_with_the_days_figures(tmp_path):
    c, clock = client(tmp_path)
    falling(tmp_path)
    assert save(c, clock, down=MIX).json()["reasons"] == []  # the first one may go without
    refused = save(c, clock, 1, "ct2", down=MOVED)
    assert refused.status_code == 422 and refused.json()["code"] == "reason_needed"
    body = save(c, clock, 1, "ct3", down=MOVED, reason="Lãi tiền gửi tăng lại").json()
    (r,) = body["reasons"]
    assert body["version"] == 2 and r["reason"] == "Lãi tiền gửi tăng lại" and r["status"] == "waiting" and r["due_on"] == "2027-07-15"
    assert r["changes"] == [{"phase": "down", "before": MIX, "after": MOVED}] and r["phase"] == "down"
    deposit = next(f for f in r["figures"] if f["id"] == "M:deposit_12m")
    assert (deposit["value"], deposit["date"], deposit["now"]["value"]) == ("5", "2027-01-14", "5")
    assert "VN-Index" in r["missing"]
    again = save(c, clock, 1, "ct3", down=MOVED, reason="Lãi tiền gửi tăng lại")  # the same request sent twice
    assert again.status_code == 200 and len(again.json()["reasons"]) == 1


def test_a_stale_page_is_told_so_before_it_is_asked_for_a_reason(tmp_path):
    c, clock = client(tmp_path)
    save(c, clock, down=MIX)
    assert save(c, clock, 0, "ct2", down=MOVED).status_code == 409


def test_a_due_reason_is_on_the_attention_list_until_it_is_answered(tmp_path):
    c, clock = client(tmp_path)
    falling(tmp_path)
    save(c, clock, down=MIX, reason="Lãi suất đang giảm")
    due = lambda: [i for i in call(c, clock, "GET", "/internal/glance").json()["attention"]["items"] if i["kind"] == "allocation_review"]  # noqa: E731
    assert due() == []
    clock.now += 200 * 86400
    (item,) = due()
    assert item["href"] == "/profile?tab=ke-hoach" and "15/01/2027" in item["text"]
    entry = call(c, clock, "GET", "/internal/cycle-targets").json()
    body = call(c, clock, "POST", "/internal/cycle-targets/review", {"id": entry["reasons"][0]["id"], "holds": True, "note": "vẫn giảm",
                                                                    "expected_version": entry["reasons_version"], "request_id": "rv1"}).json()
    assert body["reasons"][0]["status"] == "waiting" and body["reasons"][0]["reviews"][0]["note"] == "vẫn giảm"
    assert due() == []
    gone = call(c, clock, "POST", "/internal/cycle-targets/review", {"id": "0" * 16, "holds": True, "note": "", "expected_version": 2, "request_id": "rv2"})
    assert gone.status_code == 404
