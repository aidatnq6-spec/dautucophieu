"""Thông tư 99 from 2026 (owner, 29/12/2026): VNDirect answers 0 for goodwill and for loans receivable, which the new balance sheet no longer
splits out. Goodwill sits in "Tài sản dài hạn khác" (12680), loans in the held-to-maturity investments. A 0 the source cannot know is a
missing figure, never nothing owed."""

import json

from investment_agent.market.balance_sheet import balance_summary, sources_uses
from investment_agent.market.fundamentals_vndirect import ANNUAL
from investment_agent.market.statements import LINES, LINES_VERSION, StatementStore, drop_unsplit

BN = 10**9


def test_a_zero_of_a_line_no_longer_split_out_is_missing_from_2026():
    zero = {"goodwill": "0", "st_loans_receivable": "0", "lt_loans_receivable": "0", "cash": "0"}
    out = drop_unsplit({"symbol": "AAA", "quarters": {"2025-Q4": dict(zero), "2026-Q1": dict(zero)}, "years": {"2025": dict(zero), "2026": dict(zero)}})
    assert out["quarters"]["2025-Q4"] == zero and out["years"]["2025"] == zero  # before 2026 the line exists: 0 is a figure
    assert out["quarters"]["2026-Q1"] == {"cash": "0"} and out["years"]["2026"] == {"cash": "0"}


def test_a_figure_still_given_after_2026_is_kept():
    # a company whose own year began before 01/01/2026 still reports on the old form
    row = {"goodwill": "5", "st_loans_receivable": "7", "lt_loans_receivable": "0"}
    assert drop_unsplit({"quarters": {"2026-Q1": row}})["quarters"]["2026-Q1"] == {"goodwill": "5", "st_loans_receivable": "7"}


def test_goodwill_is_nothing_when_the_line_that_holds_it_is_nothing():
    out = drop_unsplit({"quarters": {"2026-Q3": {"goodwill": "0", "other_long_item": "0"}, "2026-Q2": {"goodwill": "0", "other_long_item": "9"}}})
    assert out["quarters"]["2026-Q3"]["goodwill"] == "0" and "goodwill" not in out["quarters"]["2026-Q2"]


def test_the_store_reads_them_as_missing_and_leaves_the_file_as_the_source_gave_it(tmp_path):
    store = StatementStore(tmp_path)
    store.save({"symbol": "AAA", "quarters": {"2026-Q1": {"goodwill": "0", "cash": "3"}}, "years": {}})
    assert store.read("AAA")["quarters"]["2026-Q1"] == {"cash": "3"}
    assert json.loads((tmp_path / "AAA.json").read_text(encoding="utf-8"))["quarters"]["2026-Q1"]["goodwill"] == "0"
    assert drop_unsplit(None) is None


def test_other_long_term_assets_are_kept_as_a_line():
    assert LINES[(1, 12680)] == "other_long_item" and LINES_VERSION >= 24 and ANNUAL["other_long_item"] == "other_long_item"


def year(**over):
    base = {"total_assets": 1000, "current_assets": 600, "cash": 100, "st_investments": 50, "receivables": 200, "inventory": 150,
            "ppe_net": 250, "ppe_lease_net": 0, "intangible_net": 10, "cip": 40, "property_net": 0, "lt_investments": 30, "goodwill": 20,
            "liabilities": 550, "current_liabilities": 400, "st_debt": 150, "payables_st": 120, "advances_st": 30, "long_liabilities": 150,
            "lt_debt": 100, "equity": 450, "charter_capital": 200, "share_premium": 50, "retained": 150, "minority_equity": 25}
    return {k: str(v * BN) for k, v in {**base, **over}.items() if v is not None}


def test_the_short_balance_sheet_folds_goodwill_into_other_long_term_assets_from_2026():
    record = {"years": {"2025": year(), "2026": year(goodwill=None)}}
    view = balance_summary(record)
    row = lambda k: next(r for r in view["dong"] if r["khoa"] == k)  # noqa: E731
    assert row("goodwill")["so"] == [20 * BN, None]
    assert row("other_long")["so"] == [50 * BN, 70 * BN]
    assert row("other_long")["thay_doi"] == [None, 0]  # 2025 with its goodwill: 50 + 20 against 70
    assert view["gop_loi_the"] == ["2026"] and "lợi thế thương mại" in view["ghi_chu"]
    before = balance_summary({"years": {"2025": year()}})
    assert before["gop_loi_the"] == [] and "lợi thế thương mại" not in before["ghi_chu"]


def test_sources_and_uses_stay_whole_when_goodwill_is_folded():
    use = sources_uses({"years": {"2025": year(), "2026": year(goodwill=None, total_assets=1010, equity=460, retained=160)}})[0]
    assert use["thieu"] == [] and use["tong_su_dung"] == use["tong_nguon"] == 10 * BN
    assert use["su_dung"][0]["nhan"] == "Tăng Tài sản dài hạn khác (gồm lợi thế thương mại)" and use["su_dung"][0]["so"] == 10 * BN


def test_before_2026_a_missing_goodwill_still_leaves_the_rest_blank():
    view = balance_summary({"years": {"2025": year(goodwill=None)}})
    assert next(r for r in view["dong"] if r["khoa"] == "other_long")["so"] == [None]
