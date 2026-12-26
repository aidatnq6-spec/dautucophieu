from decimal import Decimal
from datetime import date

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.leading import MacroStore
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call
from test_overview_route import MARKET, buy_fpt, setup_owner  # Cân bằng; 95 tr cash + 5 tr FPT at cost in the ledger


def client(tmp_path):
    MacroStore(tmp_path).upsert("deposit_12m", [(date(2027, 1, 14), "6")], entry="auto")
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=MARKET, data_dir=tmp_path)
    c = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    setup_owner(c, clock)
    buy_fpt(c, clock)
    return c, clock


def test_no_goal_yet_offers_the_deposit_rate_as_the_default(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", "/internal/passive-income").json()
    assert body == {"version": 0, "goal": None, "default_rate": "6", "default_bond_rate": "7", "income": None, "levels": None, "result": None, "capital": None,
                    "contribution": "0"}


def test_the_goal_uses_the_pyramid_capital_the_monthly_plan_and_the_default_rate(tmp_path):
    c, clock = client(tmp_path)
    call(c, clock, "PUT", "/internal/equity-budget", {"layers": {"deposit": "900000000", "bond": "0", "gold": "0", "crypto": "0"}, "reserve": "0",
                                                     "expected_version": 0, "request_id": "eb1"})
    call(c, clock, "PUT", "/internal/contributions", {"amount": "8000000", "day": 10, "start": "2027-02", "expected_version": 0, "request_id": "cp1"})
    assert call(c, clock, "PUT", "/internal/passive-income", {"target": "5000000", "rate": None, "expected_version": 0, "request_id": "pi1"}).status_code == 200
    body = call(c, clock, "GET", "/internal/passive-income").json()
    assert body["capital"] == "1001000000" and body["contribution"] == "8000000"   # 900 tr deposits + 95 tr cash + 6 tr stocks at market
    assert body["result"]["required"] == "1000000000" and body["result"]["months"] == 0  # 5 tr × 12 / 6%


def test_bad_goals_are_refused(tmp_path):
    c, clock = client(tmp_path)
    for goal in ({"target": "0", "rate": None}, {"target": "abc", "rate": None}, {"target": "1000000", "rate": "0"}, {"target": "1000000", "rate": "60"}):
        assert call(c, clock, "PUT", "/internal/passive-income", {**goal, "expected_version": 0, "request_id": "pi2"}).status_code == 422


def test_income_now_comes_from_deposits_bonds_and_last_years_cash_dividends(tmp_path):
    from investment_agent.market.corporate_events import EventStore
    from test_events_route import ev
    fpt_dividend = {**ev(1, "FPT", "dividend_cash", "2026-12-10"), "value_per_share": 2000.0}   # within the last 12 months
    old_dividend = {**ev(2, "FPT", "dividend_cash", "2025-06-10"), "value_per_share": 1500.0}   # older: not counted
    EventStore(tmp_path).save("FPT", [fpt_dividend, old_dividend], fetched_at="2027-01-15T07:00:00+07:00")
    c, clock = client(tmp_path)  # deposit rate 6%; FPT 100 shares
    call(c, clock, "PUT", "/internal/equity-budget", {"layers": {"deposit": "600000000", "bond": "120000000", "gold": "50000000", "crypto": "0"},
                                                     "reserve": "0", "expected_version": 0, "request_id": "eb1"})
    call(c, clock, "PUT", "/internal/passive-income", {"target": "10000000", "rate": None, "bond_rate": "7", "expected_version": 0, "request_id": "pi1"})
    body = call(c, clock, "GET", "/internal/passive-income").json()
    assert body["income"] == {"deposit": "3000000", "bond": "700000", "dividends": "16667", "total": "3716667"}  # 100 × 2.000 đ a year
    assert body["result"]["income_now"] == "3716667" and body["goal"]["bond_rate"] == "7"


def test_the_stock_rate_is_stored_and_used(tmp_path):
    c, clock = client(tmp_path)
    call(c, clock, "PUT", "/internal/equity-budget", {"layers": {"deposit": "0", "bond": "0", "gold": "0", "crypto": "0"}, "reserve": "0",
                                                     "expected_version": 0, "request_id": "eb1"})
    call(c, clock, "PUT", "/internal/passive-income", {"target": "10000000", "rate": None, "bond_rate": None, "stock_rate": "12", "expected_version": 0,
                                                       "request_id": "pi1"})
    body = call(c, clock, "GET", "/internal/passive-income").json()
    assert body["goal"]["stock_rate"] == "12" and body["income"]["stocks"] == "60000" and body["income"]["dividends"] == "0"  # 6 tr at market × 12% / 12
    bad = call(c, clock, "PUT", "/internal/passive-income", {"target": "10000000", "rate": None, "stock_rate": "90", "expected_version": 1, "request_id": "pi2"})
    assert bad.status_code == 422


def test_the_three_levels_start_from_the_spending_in_suc_khoe_and_are_shown_with_and_without_rent(tmp_path):
    c, clock = client(tmp_path)  # deposit rate 6%
    call(c, clock, "PUT", "/internal/equity-budget", {"layers": {"deposit": "600000000", "bond": "0", "gold": "0", "crypto": "0"}, "reserve": "0", "expected_version": 0, "request_id": "eb1"})
    call(c, clock, "PUT", "/internal/wealth-check", {"income": "20000000", "expenses": "6000000", "birth_year": 1985, "expected_version": 0, "request_id": "wc1"})
    rented = {"kind": "apartment", "purpose": "rent", "legal": "certificate"}
    call(c, clock, "PUT", "/internal/property-book", {"properties": [{**rented, "id": "a", "name": "Căn A", "rent_monthly": "3000000"}, {**rented, "id": "b", "name": "Căn B"}], "loans": [], "ceiling": "70",
                                                     "expected_version": 0, "request_id": "pb1"})
    r = call(c, clock, "PUT", "/internal/passive-income", {"target": "10000000", "rate": None, "independent": "12000000", "freedom": "30000000", "expected_version": 0, "request_id": "pi1"})
    assert r.status_code == 200
    levels = r.json()["levels"]
    assert levels["rent"] == "3000000" and levels["rent_missing"] == ["Căn B"]  # a let flat with no rent entered is named, not counted as 0
    assert [(x["id"], x["spending"], x["without_rent"], x["with_rent"]) for x in levels["rows"]] == [
        ("safe", "6000000", "0.5000", "1.0000"), ("independent", "12000000", "0.2500", "0.5000"), ("freedom", "30000000", "0.1000", "0.2000")]
    assert r.json()["goal"]["independent"] == "12000000" and r.json()["goal"]["freedom"] == "30000000"


def test_a_level_must_be_a_whole_amount_above_zero(tmp_path):
    c, clock = client(tmp_path)
    for bad in ("0", "abc", "1000.5"):
        assert call(c, clock, "PUT", "/internal/passive-income", {"target": "1000000", "rate": None, "freedom": bad, "expected_version": 0, "request_id": "pi2"}).status_code == 422


def test_the_real_target_uses_the_owners_inflation_or_vietnams_latest_cpi_and_a_safety_margin(tmp_path):
    """Mốc tự do tài chính theo lợi suất thực (owner, 22/11/2026)."""
    MacroStore(tmp_path).upsert("vn_cpi_yoy", [(date(2026, 12, 31), "3.5")], entry="auto")
    MacroStore(tmp_path).upsert("usd_vnd_vcb", [(date(2027, 1, 14), "26302")], entry="auto")
    c, clock = client(tmp_path)
    call(c, clock, "PUT", "/internal/passive-income", {"target": "20000000", "rate": "8", "expected_version": 0, "request_id": "pi1"})
    real = call(c, clock, "GET", "/internal/passive-income").json()["result"]["real"]
    assert real["inflation"] == "3.5" and real["inflation_from"] == {"source": "vn_cpi_yoy", "date": "2026-12-31"} and real["margin"] == "0"
    assert real["required"] == "5333333333"  # 240 tr ÷ 4.5%
    four = call(c, clock, "GET", "/internal/passive-income").json()["result"]["four"]
    assert four == {"four_percent": "6000000000", "million_usd": "26302000000"}
    call(c, clock, "PUT", "/internal/passive-income", {"target": "20000000", "rate": "8", "inflation": "3", "margin": "10", "expected_version": 1,
                                                       "request_id": "pi2"})
    real = call(c, clock, "GET", "/internal/passive-income").json()["result"]["real"]
    assert real["inflation_from"] is None and real["required"] == "5280000000"  # 240 tr ÷ 5% × 1.1
    bad = call(c, clock, "PUT", "/internal/passive-income", {"target": "20000000", "margin": "-5", "expected_version": 2, "request_id": "pi3"})
    assert bad.status_code == 422


def test_the_return_needed_by_the_target_year_is_set_beside_deposits_vn_index_and_the_owners_own(tmp_path):
    """Lợi suất cần có để đạt đúng hạn (owner, 22/11/2026)."""
    from datetime import datetime

    from investment_agent.market.series import SeriesStore
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2000, 7, 28), "100"), (datetime(2027, 1, 14), "1688.79")])
    MacroStore(tmp_path).upsert("vn_cpi_yoy", [(date(2026, 12, 31), "3")], entry="auto")
    c, clock = client(tmp_path)  # 15/01/2027; deposit 6%
    call(c, clock, "PUT", "/internal/equity-budget", {"layers": {"deposit": "900000000", "bond": "0", "gold": "0", "crypto": "0"}, "reserve": "0",
                                                     "expected_version": 0, "request_id": "eb1"})
    call(c, clock, "PUT", "/internal/contributions", {"amount": "8000000", "day": 10, "start": "2027-02", "expected_version": 0, "request_id": "cp1"})
    assert call(c, clock, "PUT", "/internal/passive-income", {"target": "20000000", "rate": "8", "by_year": 2035, "expected_version": 0,
                                                              "request_id": "pi1"}).status_code == 200
    need = call(c, clock, "GET", "/internal/passive-income").json()["result"]["needed"]
    assert need["by_year"] == 2035 and need["goal_from"] == "real" and need["status"] == "ok" and Decimal(need["rate"]) > 0
    assert need["deposit"] == "6" and need["vnindex"] == {"rate": "11.27", "from": "2000-07-28", "to": "2027-01-14"}
    assert need["own"] == {"rate": None, "reason": "short"}  # the ledger began this month
    if Decimal(need["rate"]) > Decimal("11.27"):
        assert need["at_vnindex"]["reached_on"] is not None or need["at_vnindex"]["contribution"] is not None
    bad = call(c, clock, "PUT", "/internal/passive-income", {"target": "20000000", "by_year": 2020, "expected_version": 1, "request_id": "pi2"})
    assert bad.status_code == 422


def test_the_goal_is_tried_against_the_stored_history(tmp_path):
    """Thử mốc tự do bằng lịch sử (spec 2026-12-26): said missing without the files, a table with them."""
    import json
    from datetime import datetime
    from investment_agent.market.series import SeriesStore
    from investment_agent.market.vn_cpi_year import FILE
    c, clock = client(tmp_path)
    call(c, clock, "PUT", "/internal/passive-income", {"target": "10000000", "rate": None, "expected_version": 0, "request_id": "pi1"})
    history = call(c, clock, "GET", "/internal/passive-income").json()["result"]["history"]
    assert history == {"status": "missing", "reason": "no_index", "missing": None}
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(y, m, 28), "100") for y in range(2000, 2026) for m in range(1, 13)])
    path = tmp_path.joinpath(*FILE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"years": [{"year": y, "value": "0"} for y in range(2000, 2026)]}), encoding="utf-8")
    history = call(c, clock, "GET", "/internal/passive-income").json()["result"]["history"]
    assert history["status"] == "ok" and [r["rate"] for r in history["rows"]] == ["3", "4", "5", "6", "7"]
    assert history["rows"][1]["capital"] == "3000000000" and history["own"] is None  # no Tháp tài sản yet
