from datetime import date

from investment_agent.market.bond_fund_years import bond_fund_years, refresh_bond_fund_years
from investment_agent.market.sjc_year_end import gold_year_ends, refresh_sjc_year_end

TODAY = date(2027, 1, 5)


def funds(url, body):
    if url.endswith("filter"):
        assert body["fundAssetTypes"] == ["BOND"]
        return {"data": {"rows": [{"id": 1, "shortName": "AAA"}, {"id": 2, "shortName": "BBB"}]}}
    rows = {1: [("2024-12-31", 100), ("2025-06-30", 104), ("2025-12-30", 108.5), ("2027-01-04", 120)], 2: [("2025-11-20", 100)]}[body["productId"]]
    return {"data": [{"navDate": d, "nav": n} for d, n in rows]}


def test_each_funds_last_december_price_is_kept_and_read_again_after_a_month(tmp_path):
    asked = []
    post = lambda u, b: asked.append(u) or funds(u, b)  # noqa: E731
    assert refresh_bond_fund_years(tmp_path, post=post, today=TODAY, sleep=lambda s: None) == {"status": "ok", "funds": 2}
    assert bond_fund_years(tmp_path) == {"AAA": {"2024": {"date": "2024-12-31", "nav": "100"}, "2025": {"date": "2025-12-30", "nav": "108.5"}}}  # BBB has no price late in December
    assert refresh_bond_fund_years(tmp_path, post=post, today=date(2027, 2, 3), sleep=lambda s: None) == "fresh" and len(asked) == 3
    gone = lambda u, b: {"data": {"rows": [{"id": 2, "shortName": "BBB"}]}} if u.endswith("filter") else funds(u, b)  # noqa: E731
    refresh_bond_fund_years(tmp_path, post=gone, today=date(2027, 3, 3), sleep=lambda s: None)
    assert "AAA" in bond_fund_years(tmp_path)  # a fund no longer sold keeps its past


def test_a_failed_fund_read_keeps_what_was_saved_and_is_tried_the_next_day(tmp_path):
    refresh_bond_fund_years(tmp_path, post=funds, today=TODAY, sleep=lambda s: None)

    def broken(url, body):
        raise RuntimeError("down")
    assert refresh_bond_fund_years(tmp_path, post=broken, today=date(2027, 3, 1), sleep=lambda s: None) == {"status": "error", "funds": 1}
    assert refresh_bond_fund_years(tmp_path, post=broken, today=date(2027, 3, 1), sleep=lambda s: None) == "fresh"
    assert refresh_bond_fund_years(tmp_path, post=funds, today=date(2027, 3, 2), sleep=lambda s: None)["status"] == "ok"


def gold(*rows):
    return {"Data": {"goldPriceWorldHistories": [{"name": n, "buyPrice": 1, "sellPrice": p, "createdAt": d} for n, p, d in rows]}}


def test_the_checked_past_comes_with_the_app_and_a_new_year_is_read_once(tmp_path):
    past = gold_year_ends(tmp_path)
    assert past[2015] == "32700000" and past[2024] == "84200000" and past[2025] == "152800000" and min(past) == 2009
    asked = []
    get = lambda u: asked.append(u) or gold(("SJC", 135.5, "2026-12-31T10:00:00Z"), ("SJC", 136, "2026-12-31T18:00:00Z"), ("SJC", 120, "2026-12-30T10:00:00Z"), ("PNJ", 9, "2026-12-31T11:00:00Z"))  # noqa: E731
    assert refresh_sjc_year_end(tmp_path, get=get, today=date(2026, 12, 30)) == "fresh" and asked == []
    assert refresh_sjc_year_end(tmp_path, get=get, today=TODAY) == {"status": "ok", "year": 2026}
    assert gold_year_ends(tmp_path)[2026] == "135500000"  # 18:00 UTC is already 1 January here
    assert refresh_sjc_year_end(tmp_path, get=get, today=TODAY) == "fresh" and len(asked) == 1


def test_a_year_without_a_late_december_price_is_an_error_not_a_guess(tmp_path):
    assert refresh_sjc_year_end(tmp_path, get=lambda u: gold(("SJC", 135.5, "2026-12-10T10:00:00Z")), today=TODAY) == {"status": "error", "year": 2026}
    assert 2026 not in gold_year_ends(tmp_path)
