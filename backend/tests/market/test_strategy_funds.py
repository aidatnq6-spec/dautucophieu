import json
from datetime import date

from investment_agent.market.strategy_funds import FILE, refresh_strategy_funds, strategy_fund_days

LISTED = [{"id": 1, "shortName": "DCDS"}, {"id": 2, "shortName": "VESAF"}, {"id": 3, "shortName": "VIBF"}, {"id": 4, "shortName": "OTHER"}]


def server(sent, history=None):
    def post(url, body):
        sent.append(body.get("productId"))
        if "productId" not in body:
            return {"data": {"rows": LISTED}}
        return {"data": (history or [{"navDate": "2026-11-30", "nav": 10000.5}, {"navDate": "2026-12-01", "nav": None}])}
    return post


def test_only_the_three_funds_the_lesson_names_are_read_once_a_month(tmp_path):
    sent = []
    run = lambda day: refresh_strategy_funds(tmp_path, post=server(sent), today=day, sleep=lambda s: None)  # noqa: E731
    assert run(date(2026, 12, 2)) == {"status": "ok", "funds": 3} and sent == [None, 1, 2, 3]
    assert run(date(2026, 12, 3)) == "fresh"
    (tmp_path / "fund-nav-history.json").write_text(json.dumps({"DCDS": {"2026-12-20": "10100"}, "OTHER": {"2026-12-20": "5"}}), encoding="utf-8")
    assert strategy_fund_days(tmp_path) == {"DCDS": {"2026-11-30": "10000.5", "2026-12-20": "10100"}, "VESAF": {"2026-11-30": "10000.5"}, "VIBF": {"2026-11-30": "10000.5"}}


def test_a_failed_read_keeps_what_was_saved_and_waits_a_day(tmp_path):
    refresh_strategy_funds(tmp_path, post=server([]), today=date(2026, 11, 1), sleep=lambda s: None)
    kept = strategy_fund_days(tmp_path)

    def broken(url, body):
        raise OSError("down")
    assert refresh_strategy_funds(tmp_path, post=broken, today=date(2026, 12, 5))["status"] == "error"
    assert refresh_strategy_funds(tmp_path, post=broken, today=date(2026, 12, 5)) == "fresh"
    assert strategy_fund_days(tmp_path) == kept and json.loads((tmp_path / FILE).read_text(encoding="utf-8"))["updated_on"] == "2026-11-01"


def test_nothing_before_the_first_read(tmp_path):
    assert strategy_fund_days(tmp_path) == {}
