"""Quản trị rủi ro danh mục (My Portfolio buổi 6) over HTTP; the owner holds FPT, the clock reads 15/01/2027. Synthetic prices."""

from datetime import date

from investment_agent.api.auth import OwnerContext
from investment_agent.services import portfolio_guard, risk_book

from signed_client import call
from test_portfolio_links_route import client
from test_portfolio_practice_routes import put

RISK = {"id": "m7", "name": "Mỹ hạ cánh cứng", "likely": False, "heavy": True, "action": "đổi sang beta thấp", "light": "oil", "review_on": "2027-01-15"}
OWNER, TODAY = OwnerContext("owner-1", "owner", "test"), date(2027, 1, 15)


def test_risks_are_kept_in_cells_and_told_once_for_each_reason(tmp_path):
    c, clock = client(tmp_path)
    body = put(c, clock, "risk-book", {"risk": RISK}, 0, "rb1").json()
    assert body["risks"][0]["cell"] == "transfer" and body["risks"][0]["look"][0]["kind"] == "day" and len(body["lights"]) == 9
    assert put(c, clock, "risk-book", {"risk": {**RISK, "light": "không có"}}, 1, "rb2").status_code == 422 and put(c, clock, "risk-book", {}, 1, "rb3").status_code == 422
    repo, seen = c.app.state.personal_repository, []
    run = lambda rid, ok=True: risk_book.risk_remind_run(repo, OWNER, data_dir=tmp_path, today=TODAY, send=lambda t: seen.append(t) or ok, request_id=rid)  # noqa: E731
    assert run("rb-t1", ok=False)["sent"] is False and run("rb-t2")["sent"] and run("rb-t3") == {"due": 0, "sent": False}
    assert "Mỹ hạ cánh cứng (đang ở ô Chuyển giao): đến ngày xem lại 15/01/2027. Bạn định: đổi sang beta thấp" in seen[-1]
    moved = put(c, clock, "risk-book", {"risk": {**RISK, "likely": True, "review_on": None}}, 1, "rb4").json()["risks"][0]
    assert moved["cell"] == "avoid" and [m["cell"] for m in moved["marks"]] == ["transfer", "avoid"] and moved["look"] == []
    assert put(c, clock, "risk-book", {"remove": "m7"}, 2, "rb5").json()["risks"] == []


def test_a_plan_is_worked_out_and_not_kept(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "POST", "/internal/portfolio-links/plan", {"targets": {"FPT": "20", "SSI": "20"}}).json()
    assert body["plan"]["cash"] == body["cash_only"]["cash"] == "0.6000" and body["plan"]["count"] == 2 and body["cash_only"]["count"] == 1 and body["span"]["sessions"] == 200
    for bad in ({"FPT": "60", "SSI": "50"}, {"fpt": "10"}, {"ZZZ": "10"}, {"FPT": "-1"}):
        assert call(c, clock, "POST", "/internal/portfolio-links/plan", {"targets": bad}).status_code == 422


def test_the_accounts_limit_is_the_lessons_until_the_owner_sets_one(tmp_path):
    c, clock = client(tmp_path)
    first = call(c, clock, "GET", "/internal/portfolio-links/fall").json()
    assert (first["limit"], first["version"]) == ("15", 0)
    assert put(c, clock, "portfolio-links/fall", {"limit": "12.5"}, 0, "fl1").json()["limit"] == "12.5" and put(c, clock, "portfolio-links/fall", {"limit": "2"}, 1, "fl2").status_code == 422
    repo, seen, real = c.app.state.personal_repository, [], portfolio_guard.fall_view
    fallen = {"limit": "12.5", "account": {"peak": "2026-11-02", "change": "-0.1600", "index": "-0.1000", "market_part": "-0.0800", "own_part": "-0.0800", "hit": True}, "index": {"judged": 3, "higher": 2, "worst": "-0.2180"}}
    portfolio_guard.fall_view = lambda *a, **k: fallen
    run = lambda rid, ok=True: portfolio_guard.fall_remind_run(repo, OWNER, data_dir=tmp_path, today=TODAY, send=lambda t: seen.append(t) or ok, request_id=rid)  # noqa: E731
    try:
        assert run("fl-t1", ok=False)["sent"] is False and run("fl-t2")["sent"] and run("fl-t3")["due"] == 0
    finally:
        portfolio_guard.fall_view = real
    assert "đã giảm 16,0% từ đỉnh 02/11/2026, qua ngưỡng 12,5% bạn đặt" in seen[-1] and "không phải khuyến nghị bán" in seen[-1]


def test_the_flat_run_of_the_index_with_the_orders_inside_it(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/process/sideways").json()
    assert body["run"]["sideways"] and body["run"]["sessions"] == 201 and (body["turnover"] is None or body["turnover"]["status"] in ("under", "within", "over"))
