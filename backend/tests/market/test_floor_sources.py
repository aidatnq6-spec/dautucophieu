import json
from datetime import date

from investment_agent.market.bond_fund_years import bond_fund_days, bond_fund_months, bond_fund_years, refresh_bond_fund_years
from investment_agent.market.sjc_year_end import gold_days, gold_months, gold_year_ends, refresh_sjc_daily
from investment_agent.market.vnindex_dividend import dividend_years, refresh_dividend_years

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


def test_prices_by_day_start_with_last_year_grow_with_each_read_and_join_the_daily_list(tmp_path):
    refresh_bond_fund_years(tmp_path, post=funds, today=TODAY, sleep=lambda s: None)
    assert bond_fund_days(tmp_path)["AAA"] == {"2027-01-04": "120"}  # nothing from 2026 in the source, 2025 is too old
    (tmp_path / "fund-nav-history.json").write_text(json.dumps({"AAA": {"2027-01-05": "121"}, "STOCKFUND": {"2027-01-05": "9"}}), encoding="utf-8")
    assert bond_fund_days(tmp_path) == {"AAA": {"2027-01-04": "120", "2027-01-05": "121"}}
    less = lambda u, b: funds(u, b) if u.endswith("filter") else {"data": [{"navDate": "2027-03-01", "nav": 125}]}  # noqa: E731
    refresh_bond_fund_years(tmp_path, post=less, today=date(2027, 3, 3), sleep=lambda s: None)
    assert list(bond_fund_days(tmp_path)["AAA"]) == ["2027-01-04", "2027-01-05", "2027-03-01"]


def gold(*rows):
    return {"Data": {"goldPriceWorldHistories": [{"name": n, "buyPrice": p and p - 2, "sellPrice": p, "createdAt": d} for n, p, d in rows]}}


def test_gold_is_read_once_a_day_and_the_last_price_of_december_closes_the_year(tmp_path):
    past = gold_year_ends(tmp_path)
    assert past[2015]["sell"] == "32700000" and past[2025] == {"sell": "152800000", "buy": "150800000"} and min(past) == 2009
    assert all(int(p["buy"]) < int(p["sell"]) for p in past.values())
    asked = []
    get = lambda u: asked.append(u) or gold(("SJC", 135.5, "2026-12-31T10:00:00Z"), ("SJC", 136, "2026-12-31T18:00:00Z"), ("SJC", 120, "2026-12-30T10:00:00Z"), ("PNJ", 9, "2026-12-31T11:00:00Z"))  # noqa: E731
    assert refresh_sjc_daily(tmp_path, get=get, today=TODAY) == {"status": "ok", "days": 3}
    assert gold_year_ends(tmp_path)[2026] == {"sell": "135500000", "buy": "133500000"}  # 18:00 UTC is already 1 January here
    assert gold_days(tmp_path) == {"2026-12-30": "120000000", "2026-12-31": "135500000", "2027-01-01": "136000000"}
    assert refresh_sjc_daily(tmp_path, get=get, today=TODAY) == "fresh" and len(asked) == 1
    refresh_sjc_daily(tmp_path, get=lambda u: gold(("SJC", 140, "2027-01-05T10:00:00Z")), today=date(2027, 1, 6))
    assert len(gold_days(tmp_path)) == 4  # a day the source has dropped stays


def test_a_bad_gold_read_or_a_year_without_late_december_adds_nothing(tmp_path):
    assert refresh_sjc_daily(tmp_path, get=lambda u: {"Data": None}, today=TODAY) == {"status": "error"} and gold_days(tmp_path) == {}
    refresh_sjc_daily(tmp_path, get=lambda u: gold(("SJC", 135.5, "2026-12-10T10:00:00Z")), today=TODAY)
    assert 2026 not in gold_year_ends(tmp_path)


def yields(*rows):
    return {"data": [{"code": "VNINDEX", "ratioCode": "DIVIDEND_YIELD", "reportDate": d, "value": v} for d, v in rows]}


def test_the_index_dividend_yield_is_kept_to_2025_and_read_once_a_year_after(tmp_path):
    past = dividend_years(tmp_path)
    assert past[2014] == "4.05" and past[2025] == "1.56" and min(past) == 2014
    asked = []
    get = lambda u: asked.append(u) or yields(("2026-12-31", 0.02284), ("2026-12-30", 0.03))  # noqa: E731
    assert refresh_dividend_years(tmp_path, get=get, today=date(2026, 12, 30)) == "fresh" and asked == []
    assert refresh_dividend_years(tmp_path, get=get, today=TODAY) == {"status": "ok", "year": 2026} and "2026-12-22" in asked[0] and "2026-12-31" in asked[0]
    assert dividend_years(tmp_path)[2026] == "2.28" and refresh_dividend_years(tmp_path, get=get, today=TODAY) == "fresh"


def test_no_yield_at_the_year_end_is_an_error_not_a_guess(tmp_path):
    for answer in (yields(), yields(("2026-12-31", 0)), yields(("2026-12-31", None))):
        assert refresh_dividend_years(tmp_path, get=lambda u: answer, today=TODAY) == {"status": "error", "year": 2026}
    assert 2026 not in dividend_years(tmp_path)


def test_month_ends_of_the_funds_and_of_gold(tmp_path):
    refresh_bond_fund_years(tmp_path, post=funds, today=TODAY, sleep=lambda s: None)
    months = bond_fund_months(tmp_path)
    assert months["AAA"]["2024-12"] == "100" and TODAY.isoformat()[:7] not in months["AAA"]  # the month under way has not ended
    path = tmp_path / "fund-year-ends.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({k: v for k, v in saved.items() if k not in ("months", "tried_on")}), encoding="utf-8")
    assert refresh_bond_fund_years(tmp_path, post=funds, today=TODAY, sleep=lambda s: None) != "fresh"  # a store from before the months is read again
    refresh_sjc_daily(tmp_path, get=lambda u: gold(("SJC", 135.5, "2026-11-28T10:00:00Z"), ("SJC", 120, "2026-10-10T10:00:00Z")), today=TODAY)
    ends = gold_months(tmp_path)
    assert ends["2024-10"] == "90000000" and ends["2023-12"] == "74000000" and ends["2026-11"] == "135500000" and "2026-10" not in ends and "2025-01" not in ends


def test_a_yield_older_than_31_december_is_read_again_until_10_january_owner_27_12_2026(tmp_path):
    asked = []
    answers = {"now": yields(("2026-12-30", 0.0228))}
    get = lambda u: asked.append(u) or answers["now"]  # noqa: E731
    assert refresh_dividend_years(tmp_path, get=get, today=date(2027, 1, 1))["status"] == "ok" and dividend_years(tmp_path)[2026] == "2.28"
    answers["now"] = {"data": []}
    assert refresh_dividend_years(tmp_path, get=get, today=date(2027, 1, 2))["status"] == "error" and dividend_years(tmp_path)[2026] == "2.28"
    answers["now"] = yields(("2026-12-30", 0.0228), ("2026-12-31", 0.0235))
    assert refresh_dividend_years(tmp_path, get=get, today=date(2027, 1, 4))["status"] == "ok" and dividend_years(tmp_path)[2026] == "2.35"
    assert refresh_dividend_years(tmp_path, get=get, today=TODAY) == "fresh" and len(asked) == 3
    kept = json.loads((tmp_path / "macro" / "vnindex-dividend-yield.json").read_text(encoding="utf-8"))["years"]
    assert [(y["year"], y["date"]) for y in kept] == [(2026, "2026-12-31")]  # replaced, not added beside


def test_a_year_whose_last_session_was_before_31_december_is_kept_after_10_january_owner_27_12_2026(tmp_path):
    get = lambda u: yields(("2026-12-30", 0.0228))  # noqa: E731
    refresh_dividend_years(tmp_path, get=get, today=date(2027, 1, 10))
    assert refresh_dividend_years(tmp_path, get=get, today=date(2027, 1, 11)) == "fresh"
