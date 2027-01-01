"""Kịch bản phân bổ over HTTP; the clock reads 15/01/2027. Synthetic figures."""

from datetime import date, datetime, timedelta

from investment_agent.domain.deploy_scenario import WINDOW
from investment_agent.market.hnx_yield import refresh_yield_months
from investment_agent.market.index_turnover import refresh_turnover
from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore

from signed_client import call
from test_cycle_targets_route import MIX, falling, save as save_targets
from test_deposit_book_route import client, save_layers

PATH = "/internal/allocation-plan"
TYPED = {"deposit": {"gain": "4", "loss": "0"}, "bond": {"gain": "10", "loss": "5"}, "gold": {"gain": "15", "loss": "7"}, "stocks": {"gain": "20", "loss": "10"}, "crypto": None}
PLAN = {"cheap_strong": 100, "cheap_weak": 80, "dear_strong": 50, "dear_weak": 20}


def send(c, clock, method, part, body, version=0, rid="ap1"):
    return call(c, clock, method, f"{PATH}/{part}", {**body, "expected_version": version, "request_id": rid})


def market(tmp_path):
    days = [date(2027, 1, 14) - timedelta(days=i) for i in range(WINDOW + 5)][::-1]
    at = [datetime.combine(d, datetime.min.time()) for d in days]
    SeriesStore(tmp_path / "index-valuation").upsert("VNINDEX-pe-1d", [(t, "10" if i < WINDOW else "8") for i, t in enumerate(at)])
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(t, "1000") for t in at])
    refresh_turnover(tmp_path, get=lambda u: {"data": [{"code": "VNINDEX", "date": d.isoformat(), "nmValue": 100} for d in days]})


def test_an_empty_store_opens_and_says_what_is_not_there(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", PATH).json()
    assert body["versions"] == {"outlook": 0, "deploy": 0, "quarter": 0} and body["held"] is None and body["target"] is None and body["budget_status"] == "no_total"
    assert body["index_fall"] is None and body["yield_rule"]["supported"] is None and body["yield_gap"]["now"] is None
    assert body["deploy"]["now"] is None and body["deploy"]["position"] is None and body["quarter"]["now"] == "2027-Q1" and body["quarter"]["reviewed"] is False


def test_the_data_folder_may_be_text(tmp_path):
    c, clock = client(tmp_path)
    c.app.state.data_dir = str(tmp_path)
    assert call(c, clock, "GET", PATH).status_code == 200


def test_the_loss_of_the_mix_held_and_of_the_target(tmp_path):
    c, clock = client(tmp_path)
    falling(tmp_path)
    save_layers(c, clock)
    save_targets(c, clock, down={**MIX, "deposit": "45", "crypto": "0"})
    call(c, clock, "PUT", "/internal/process/strategy", {"choice": "margin", "time": "monthly", "max_loss": "3", "note": "", "expected_version": 0, "request_id": "st1"})
    body = send(c, clock, "PUT", "outlook", TYPED).json()
    assert body["versions"]["outlook"] == 1 and body["target"]["assumed"]["loss"] == "0.0470" and body["target"]["limit"] == {"limit": "3", "over": "0.0170"}
    assert abs(sum(float(v) for v in body["held"]["shares"].values()) - 1) < 0.001 and body["held"]["assumed"]["missing"] == []
    assert send(c, clock, "PUT", "outlook", {**TYPED, "gold": {"gain": "15", "loss": "101"}}, 1, "ap2").status_code == 422


def test_the_cell_and_the_owners_share_of_the_budget(tmp_path):
    c, clock = client(tmp_path)
    save_layers(c, clock)
    market(tmp_path)
    body = send(c, clock, "PUT", "deploy", PLAN).json()["deploy"]
    MacroStore(tmp_path).upsert("vn10y", [(date(2027, 1, 14), "4.80")], entry="auto")
    gap = call(c, clock, "GET", PATH).json()["yield_gap"]["now"]
    assert (gap["earnings"], gap["yield"], gap["gap"]) == ("12.50", "4.80", "7.70")
    assert body["now"]["cell"] == "cheap_strong" and body["now"]["pe"] == "8.00" and body["position"]["percent"] == 100 and body["position"]["allowed"] == body["cap"]
    assert send(c, clock, "PUT", "deploy", {**PLAN, "dear_weak": 120}, 1, "ap2").status_code == 422


def test_a_quarters_note_keeps_that_days_figures_and_one_a_quarter(tmp_path):
    c, clock = client(tmp_path)
    MacroStore(tmp_path).upsert("vn10y", [(date(2026, 10, 2), "4.50"), (date(2027, 1, 14), "4.80")], entry="auto")
    assert send(c, clock, "POST", "quarter", {"reason": "  "}).status_code == 422
    body = send(c, clock, "POST", "quarter", {"reason": "lãi suất chưa đổi hướng"}).json()["quarter"]
    (note,) = body["notes"]
    assert body["reviewed"] is True and note["quarter"] == "2027-Q1" and note["bond"]["change"] == "0.30" and note["cell"] is None
    body = send(c, clock, "POST", "quarter", {"reason": "nghĩ lại"}, 1, "ap2").json()["quarter"]
    assert [n["reason"] for n in body["notes"]] == ["nghĩ lại"]


def test_the_change_of_the_yield_reaches_back_to_hnx_month_ends(tmp_path):
    c, clock = client(tmp_path)
    refresh_yield_months(tmp_path, sessions=[date(2026, 9, 30)], post=lambda d: "<tr><td>10 năm</td><td>4,4</td><td>4,40</td><td>4,5</td></tr>", today=date(2026, 10, 1), sleep=lambda s: None)
    MacroStore(tmp_path).upsert("vn10y", [(date(2026, 10, 20), "4.50"), (date(2027, 1, 14), "4.80")], entry="auto")
    bond = call(c, clock, "GET", PATH).json()["quarter"]["bond"]
    assert bond["from"] == "2026-09-30" and bond["change"] == "0.40"


def test_a_change_of_targets_counts_as_the_quarters_review(tmp_path):
    c, clock = client(tmp_path)
    falling(tmp_path)
    save_targets(c, clock, down=MIX)
    save_targets(c, clock, 1, "ct2", down={**MIX, "gold": "15", "stocks": "30"}, reason="vàng còn tăng")
    quarter = call(c, clock, "GET", PATH).json()["quarter"]
    assert quarter["reviewed"] is True and quarter["changes"][0]["why"] == "vàng còn tăng" and quarter["changes"][0]["reason"] == "today"


def test_the_turnover_windows_say_whether_they_cross_the_hnx_move():
    from investment_agent.services.allocation_plan import turnover_scope
    days = [date(2026, 12, 28) + timedelta(days=i) for i in range(-130, 130)]
    value = {d: 1.0 for d in days}
    assert turnover_scope(value, date(2026, 12, 27)) is False
    assert turnover_scope(value, date(2026, 12, 28)) is True and turnover_scope(value, days[130 + 118]) is True
    assert turnover_scope(value, days[130 + 119]) is False  # 120 sessions, all after it
