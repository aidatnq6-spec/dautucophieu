"""Lượt xem hằng tháng over HTTP; the owner holds FPT, the clock reads 15/01/2027. Synthetic prices."""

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
