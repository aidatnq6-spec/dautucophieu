from datetime import date

from investment_agent.market.leading import MacroStore

from signed_client import call
from test_passive_income_route import client  # 6% deposits, 95 tr cash + 6 tr stocks at market

URL = "/internal/passive-income/retirement"


def save(c, clock, version, rid, **over):
    return call(c, clock, "PUT", URL, {"year": 2037, "pension": "8000000", "pension_in": "today", "spending": None, "lasts": None, **over, "expected_version": version, "request_id": rid})


def test_nothing_entered_yet_then_what_is_missing_is_named(tmp_path):
    c, clock = client(tmp_path)
    body = call(c, clock, "GET", URL).json()
    assert body["plan"] is None and body["result"] is None and body["rate"] == {"value": "6", "date": "2027-01-14"}
    body = save(c, clock, 0, "rt1").json()
    assert body["version"] == 1 and body["missing"] == ["spending", "inflation"] and body["result"] is None


def test_the_gap_uses_the_spending_of_the_wealth_check_and_the_goals_own_rates(tmp_path):
    MacroStore(tmp_path).upsert("vn_cpi_yoy", [(date(2026, 12, 1), "3")], entry="auto")
    c, clock = client(tmp_path)
    call(c, clock, "PUT", "/internal/wealth-check", {"income": "40000000", "expenses": "20000000", "birth_year": 1985, "expected_version": 0, "request_id": "w1"})
    body = save(c, clock, 0, "rt1").json()
    assert body["default_spending"] == "20000000" and body["result"]["gap"] == "12000000" and body["result"]["forever"] == "4800000000"
    assert body["inflation"] == {"value": "3", "date": "2026-12-01"} and body["result"]["status"] == "no_capital"  # Tháp tài sản not entered
    call(c, clock, "PUT", "/internal/equity-budget", {"layers": {"deposit": "900000000", "bond": "0", "gold": "0", "crypto": "0"}, "reserve": "0", "expected_version": 0, "request_id": "eb1"})
    call(c, clock, "PUT", "/internal/passive-income", {"target": "5000000", "rate": "8", "inflation": "4", "expected_version": 0, "request_id": "pi1"})
    body = save(c, clock, 1, "rt2", lasts=20, spending="18000000").json()
    assert body["rate"] == {"value": "8", "date": None} and body["result"]["real_rate"] == "4.00" and body["result"]["gap"] == "10000000"
    assert body["result"]["status"] == "short" and int(body["result"]["have"]) > 1_001_000_000


def test_a_bad_entry_or_an_old_version_is_refused(tmp_path):
    c, clock = client(tmp_path)
    assert save(c, clock, 0, "rt1", year="abc").status_code == 422 and save(c, clock, 0, "rt2", spending="0").status_code == 422
    assert save(c, clock, 0, "rt3").status_code == 200 and save(c, clock, 0, "rt4").status_code == 409
