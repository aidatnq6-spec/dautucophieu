"""Lượt xem hằng tháng over HTTP; the owner holds FPT, the clock reads 15/01/2027. Synthetic prices."""

from datetime import datetime, timezone

from investment_agent.api.auth import OwnerContext
from investment_agent.services import monthly_check

from signed_client import call
from test_portfolio_links_route import client
from test_portfolio_practice_routes import put

IDS = {"zone", "risks", "fall", "levels", "fair", "sideways", "steps", "strategy", "quarter"}


def rows(body):
    return {c["id"]: c for c in body["checks"]}


def test_each_line_says_what_its_own_tool_says(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/monthly-check").json()
    assert set(rows(body)) == IDS and body["month"] == "2027-01" and not [r for r in body["checks"] if r["status"] == "error"]
    assert {i for i, r in rows(body).items() if r["status"] == "setup"} >= {"zone", "risks", "levels", "strategy", "quarter"}
    put(c, clock, "risk-book", {"risk": {"id": "m1", "name": "Tỷ giá", "likely": True, "heavy": True, "review_on": "2027-01-10"}}, 0, "mc1")
    price = call(c, clock, "GET", "/internal/portfolio-links/cards").json()["stocks"]["FPT"]["price"]
    put(c, clock, "portfolio-links/cards", {"symbol": "FPT", "up": None, "down": price, "down_action": "xem lại luận điểm"}, 0, "mc2")
    seen = rows(call(c, clock, "GET", "/internal/monthly-check").json())
    assert "Tỷ giá" in seen["risks"]["text"] and seen["risks"]["status"] == seen["levels"]["status"] == "todo" and "FPT xuống tới" in seen["levels"]["text"] and "xem lại luận điểm" in seen["levels"]["text"]


def test_a_line_is_ticked_and_the_month_closed(tmp_path):
    c, clock = client(tmp_path)
    put(c, clock, "risk-book", {"risk": {"id": "m1", "name": "Tỷ giá", "likely": True, "heavy": True, "review_on": "2027-01-10"}}, 0, "mc1")
    line = rows(call(c, clock, "GET", "/internal/monthly-check").json())["risks"]
    assert put(c, clock, "monthly-check", {"action": "tick", "id": "risks", "key": "cũ"}, 0, "mc2").status_code == 422
    body = put(c, clock, "monthly-check", {"action": "tick", "id": "risks", "key": line["key"]}, 0, "mc3").json()
    assert rows(body)["risks"]["ticked"] and body["version"] == 1
    done = put(c, clock, "monthly-check", {"action": "close", "note": "giữ nguyên"}, 1, "mc4").json()
    assert done["closed_on"] == "2027-01-15" and done["past"][0]["note"] == "giữ nguyên" and "Sổ rủi ro" not in done["past"][0]["left"]


def test_a_tool_that_fails_is_named_and_hides_no_other(tmp_path, monkeypatch):
    c, clock = client(tmp_path)

    def broken(*a, **k):
        raise KeyError("x")
    monkeypatch.setattr(monthly_check, "sideways_view", broken)
    seen = rows(call(c, clock, "GET", "/internal/monthly-check").json())
    assert seen["sideways"]["status"] == "error" and set(seen) == IDS


def test_one_note_at_the_start_of_a_month_without_amounts(tmp_path):
    c, clock = client(tmp_path)
    put(c, clock, "risk-book", {"risk": {"id": "m1", "name": "Tỷ giá", "likely": True, "heavy": True, "review_on": "2027-01-10"}}, 0, "mc1")
    repo, owner, seen = c.app.state.personal_repository, OwnerContext("owner-1", "owner", "test"), []
    at = lambda m, d, h=3: datetime(2027, m, d, h, tzinfo=timezone.utc)  # noqa: E731
    run = lambda when, rid, ok=True: monthly_check.month_remind_run(repo, owner, data_dir=tmp_path, market=c.app.state.market, now=when, send=lambda t: seen.append(t) or ok, request_id=rid)  # noqa: E731
    assert run(at(1, 26), "mt0") == {"due": 0, "sent": False} and seen == []
    assert run(at(1, 31, 18), "mt1", ok=False) == {"due": 1, "sent": False}  # already 1 February in Vietnam
    assert run(at(2, 1), "mt2")["sent"] and run(at(2, 2), "mt3")["due"] == 0 and len(seen) == 2
    assert seen[-1].startswith("Lượt xem tháng 02/2027: ") and "• Sổ rủi ro" in seen[-1] and "Chưa đặt hoặc chưa làm: " in seen[-1] and " đ" not in seen[-1].replace(" đặt", "").replace(" đọc", "").replace(" để", "").replace(" đã", "").replace(" đi", "")


def test_no_note_for_a_month_already_closed_and_the_last_one_left_open_is_named(tmp_path):
    c, clock = client(tmp_path)
    put(c, clock, "risk-book", {"risk": {"id": "m1", "name": "Tỷ giá", "likely": True, "heavy": True, "review_on": "2027-01-10"}}, 0, "mc1")
    put(c, clock, "monthly-check", {"action": "close"}, 0, "mc2")
    repo, owner, seen = c.app.state.personal_repository, OwnerContext("owner-1", "owner", "test"), []
    run = lambda m, d, rid: monthly_check.month_remind_run(repo, owner, data_dir=tmp_path, market=c.app.state.market, now=datetime(2027, m, d, 3, tzinfo=timezone.utc), send=lambda t: seen.append(t) or True, request_id=rid)  # noqa: E731
    assert run(1, 5, "mt1")["due"] == 0 and run(2, 1, "mt2")["sent"]
    assert "Lượt tháng 01/2027 còn để lại: " in seen[0] and "Sổ rủi ro" in seen[0].split("còn để lại")[1]


def test_the_note_says_when_last_months_round_was_not_closed_owner_27_12_2026(tmp_path):
    c, clock = client(tmp_path)
    put(c, clock, "risk-book", {"risk": {"id": "m1", "name": "Tỷ giá", "likely": True, "heavy": True, "review_on": "2027-01-10"}}, 0, "mc1")
    repo, owner, seen = c.app.state.personal_repository, OwnerContext("owner-1", "owner", "test"), []
    run = lambda m, rid: monthly_check.month_remind_run(repo, owner, data_dir=tmp_path, market=c.app.state.market, now=datetime(2027, m, 1, 3, tzinfo=timezone.utc), send=lambda t: seen.append(t) or True, request_id=rid)  # noqa: E731
    assert run(1, "mt1")["sent"] and "chưa khép" not in seen[0]  # nothing told or begun in December: no round to miss
    assert run(2, "mt2")["sent"] and "Lượt tháng 01/2027 chưa khép (chưa bấm Xong lượt)." in seen[1].splitlines()
    assert run(4, "mt3")["sent"] and "chưa khép" not in seen[2]  # March was never told


def test_a_round_begun_by_a_tick_and_left_open_is_named_and_a_closed_one_is_not_owner_27_12_2026(tmp_path):
    c, clock = client(tmp_path)
    put(c, clock, "risk-book", {"risk": {"id": "m1", "name": "Tỷ giá", "likely": True, "heavy": True, "review_on": "2027-01-10"}}, 0, "mc1")
    line = rows(call(c, clock, "GET", "/internal/monthly-check").json())["risks"]
    put(c, clock, "monthly-check", {"action": "tick", "id": "risks", "key": line["key"]}, 0, "mc2")
    repo, owner, seen = c.app.state.personal_repository, OwnerContext("owner-1", "owner", "test"), []
    run = lambda ok, rid: monthly_check.month_remind_run(repo, owner, data_dir=tmp_path, market=c.app.state.market, now=datetime(2027, 2, 1, 3, tzinfo=timezone.utc), send=lambda t: seen.append(t) or ok, request_id=rid)  # noqa: E731
    run(False, "mt1")
    put(c, clock, "monthly-check", {"action": "close"}, 1, "mc3")
    run(True, "mt2")
    assert "Lượt tháng 01/2027 chưa khép" in seen[0] and "chưa khép" not in seen[1]
