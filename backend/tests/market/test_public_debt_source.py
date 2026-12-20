"""Nợ công (spec 2026-12-20): the World Bank's external public debt and GDP, read once a day, a failed read keeping what is stored."""
import json
from datetime import date

from investment_agent.market.public_debt import DEBT_URL, GDP_URL, read_external, refresh_external

DAY = date(2026, 12, 20)


def page(values):
    return json.dumps([{"lastupdated": "2026-12-16"}, [{"date": str(y), "value": v} for y, v in values.items()]])


def get(url):
    return {DEBT_URL: page({2025: 36129680299.2, 2024: 38450213371.2, 2026: None}), GDP_URL: page({2025: 514697215171.937})}[url]


def test_the_two_series_are_joined_by_year_and_a_year_without_gdp_stays_without_it(tmp_path):
    assert refresh_external(tmp_path, get=get, today=DAY) == {"status": "ok", "years": 2}
    saved = read_external(tmp_path)
    assert saved["years"] == [{"year": 2024, "debt": "38450213371.2", "gdp": None}, {"year": 2025, "debt": "36129680299.2", "gdp": "514697215171.937"}]
    assert saved["lastupdated"] == "2026-12-16" and saved["errors"] == []


def test_it_is_read_once_a_day_and_again_the_same_day_after_a_failure(tmp_path):
    def broken(url):
        raise TimeoutError("slow")
    assert refresh_external(tmp_path, get=broken, today=DAY)["status"] == "error"
    assert refresh_external(tmp_path, get=get, today=DAY)["status"] == "ok"
    assert refresh_external(tmp_path, get=broken, today=DAY) == {"status": "today", "years": 2}
    assert refresh_external(tmp_path, get=broken, today=date(2026, 12, 21)) == {"status": "error", "years": 2}
    assert len(read_external(tmp_path)["years"]) == 2 and read_external(tmp_path)["errors"] == ["world_bank"]
