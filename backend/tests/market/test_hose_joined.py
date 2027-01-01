import json
from datetime import date

from investment_agent.market.hose_joined import crosses, read_joined, scope_change, since_joined


def test_only_tickers_with_a_joining_day_are_cut_and_a_broken_listing_cuts_nothing(tmp_path):
    assert read_joined(tmp_path) == {} and scope_change(tmp_path) is None
    path = tmp_path / "hose-listing.json"
    for text in ("{", "[]", json.dumps({"listing": {"symbols": ["AAA"]}})):
        path.write_text(text, encoding="utf-8")
        assert read_joined(tmp_path) == {}
    path.write_text(json.dumps({"listing": {"joined": {"SHS": "2026-12-28", "NEW": "2026-12-31"}}}), encoding="utf-8")
    assert read_joined(tmp_path) == {"SHS": "2026-12-28", "NEW": "2026-12-31"}
    assert scope_change(tmp_path) == {"date": "2026-12-28", "tickers": 1}  # NEW is an ordinary new listing
    rows = [["2026-12-23", "11.5"], ["2026-12-28", "10.7"]]
    assert since_joined(rows, None) == rows and since_joined(rows, "2026-12-28") == rows[1:] and since_joined(rows[:1], "2026-12-28") == []


def test_a_comparison_crosses_the_move_only_with_sessions_on_both_sides():
    assert crosses(date(2026, 12, 25), date(2026, 12, 28)) and crosses("2026-06-01", "2027-01-15")
    assert not crosses("2026-06-01", "2026-12-25") and not crosses("2026-12-28", "2027-01-15")
