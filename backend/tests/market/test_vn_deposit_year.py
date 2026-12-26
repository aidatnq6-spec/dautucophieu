import json
from datetime import date

from investment_agent.market.vn_deposit_year import FILE, URL, deposit_years, refresh_vn_deposit_year


def page(values):
    rows = [{"date": str(y), "value": v} for y, v in values.items()]
    return json.dumps([{"page": 1, "lastupdated": "2026-11-11"}, rows])


def test_it_keeps_each_year_as_given_and_reads_once_a_day(tmp_path):
    asked = []

    def get(url):
        asked.append(url)
        return page({2025: 3.3, 2024: 3.62, 2026: None})
    assert refresh_vn_deposit_year(tmp_path, get=get, today=date(2026, 12, 26)) == {"status": "ok", "years": 2}
    assert refresh_vn_deposit_year(tmp_path, get=get, today=date(2026, 12, 26)) == "today"
    assert asked == [URL] and "FR.INR.DPST" in URL
    assert deposit_years(tmp_path) == [{"year": 2024, "value": "3.62"}, {"year": 2025, "value": "3.3"}]


def test_a_failing_source_keeps_what_was_saved(tmp_path):
    refresh_vn_deposit_year(tmp_path, get=lambda u: page({2025: 3.3}), today=date(2026, 12, 25))

    def broken(url):
        raise RuntimeError("down")
    assert refresh_vn_deposit_year(tmp_path, get=broken, today=date(2026, 12, 26))["status"] == "error"
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    assert saved["errors"] == ["world_bank"] and len(deposit_years(tmp_path)) == 1


def test_nothing_saved_is_an_empty_list(tmp_path):
    assert deposit_years(tmp_path) == []
