"""Chất lượng báo cáo with 2026 figures (Thông tư 99; owner, 29/12/2026): loans and goodwill are not split out by the source, so a label that
rested on them is not assessed rather than called off, unless the figures that are there settle it."""

from investment_agent.valuation.quality import report_quality

BN = 10**9


def sign(rec, sid, sector="Bất động sản"):
    return next(s for s in report_quality(rec, sector)["signs"] if s["id"] == sid)


def years(prev, cur):
    base = {"profit": 10, "total_assets": 1000}
    row = lambda d: {k: str(int(v * BN)) for k, v in {**base, **d}.items()}  # noqa: E731
    return {"annual": {"2025": row(prev), "2026": row(cur)}}


OTHER = {"other_receivables": 30, "other_receivables_lt": 0}


def test_other_receivables_are_not_assessed_when_last_years_loans_would_have_kept_the_label_on():
    s = sign(years({**OTHER, "st_loans_receivable": 200, "lt_loans_receivable": 0}, OTHER), "other_receivables")
    assert s["flag"] is None
    assert "phải thu khác 30 tỷ" in s["detail"] and "200 tỷ" in s["detail"] and "không tách riêng khoản cho vay" in s["detail"]


def test_other_receivables_large_without_the_loans_are_a_sign_still():
    s = sign(years({**OTHER, "st_loans_receivable": 200, "lt_loans_receivable": 0}, {"other_receivables": 120, "other_receivables_lt": 0}), "other_receivables")
    assert s["flag"] is True and "không tách riêng khoản cho vay" in s["detail"]


def test_other_receivables_compare_like_with_like_across_the_change():
    # 2025: other 12 and loans 20; 2026: other 25. Doubled on its own line, though below last year's 32 with the loans
    s = sign(years({"other_receivables": 12, "other_receivables_lt": 0, "st_loans_receivable": 20, "lt_loans_receivable": 0},
                   {"other_receivables": 25, "other_receivables_lt": 0}), "other_receivables")
    assert s["flag"] is True and "so với 12 tỷ năm 2025" in s["detail"]


def test_a_label_last_years_loans_turned_on_is_not_called_off_as_assets_grow():
    # MWG: 3 + 7 of 98 last year; the same 7 against 107 would fall below a tenth, though nobody knows the loans are still 7
    rec = years({**OTHER, "st_loans_receivable": 70, "lt_loans_receivable": 0}, {**OTHER, "total_assets": 1100})
    assert sign(rec, "other_receivables")["flag"] is None


def test_small_loans_last_year_leave_the_label_off_and_say_what_is_not_counted():
    s = sign(years({**OTHER, "st_loans_receivable": 5, "lt_loans_receivable": 0}, OTHER), "other_receivables")
    assert s["flag"] is False and "không tách riêng khoản cho vay" in s["detail"]
    assert "gộp cho vay vào phải thu khác" not in s["rule"]


def goodwill(cur_extra, equity=1000):
    return years({"goodwill": 120, "equity": 1000, "minority_equity": 0}, {"equity": equity, "minority_equity": 0, **cur_extra})


def test_goodwill_not_split_out_is_not_assessed_when_the_line_holding_it_could_be_large():
    s = sign(goodwill({"other_long_item": 130}), "goodwill_large")
    assert s["flag"] is None and "không tách riêng" in s["detail"] and "130 tỷ" in s["detail"] and "120 tỷ" in s["detail"]


def test_goodwill_is_not_large_when_the_whole_line_holding_it_is_below_the_threshold():
    s = sign(goodwill({"other_long_item": 60}), "goodwill_large")
    assert s["flag"] is False and "Tài sản dài hạn khác" in s["detail"] and "6,0%" in s["detail"]


def test_goodwill_read_from_the_companys_statement_is_assessed_and_names_the_page():
    rec = goodwill({"other_long_item": 130, "goodwill": 125})
    rec["goodwill_bctc"] = {"2026": {"tai_lieu": "BCTC hợp nhất năm 2026", "trang": 7}}
    s = sign(rec, "goodwill_large")
    assert s["flag"] is True and s["detail"].endswith("; số năm 2026 đọc từ BCTC hợp nhất năm 2026, trang 7 (khớp số VNDirect)")


def test_goodwill_without_the_line_holding_it_says_the_source_does_not_split_it():
    assert "không tách riêng" in sign(goodwill({}), "goodwill_large")["detail"]


def test_long_term_loans_moved_into_long_term_investments_are_not_an_outflow():
    lines = {"prepay_suppliers": 0, "other_receivables": 0, "other_receivables_lt": 0}
    rec = years({**lines, "issue_cash": 0, "lt_investments": 50, "st_loans_receivable": 0, "lt_loans_receivable": 100},
                {**lines, "issue_cash": 100, "lt_investments": 150})
    s = sign(rec, "issue_cash_outflow")
    assert s["flag"] is False and "tăng 0 tỷ" in s["detail"]


def test_the_issue_cash_label_is_not_called_off_when_short_term_loans_are_no_longer_known():
    lines = {"prepay_suppliers": 0, "other_receivables": 0, "other_receivables_lt": 0, "lt_investments": 0}
    rec = lambda lent, prepay: years({**lines, "issue_cash": 0, "st_loans_receivable": lent, "lt_loans_receivable": 0},  # noqa: E731
                                     {**lines, "issue_cash": 100, "prepay_suppliers": prepay})
    s = sign(rec(20, 45), "issue_cash_outflow")
    assert s["flag"] is None and "chưa đánh giá được" in s["detail"]
    assert sign(rec(20, 60), "issue_cash_outflow")["flag"] is True  # enough without the loans
    assert sign(rec(0, 45), "issue_cash_outflow")["flag"] is False


def test_long_term_loans_moved_into_long_term_investments_are_not_accruals_shifting():
    lines = {"cip": 0, "other_receivables_lt": 0, "prepay_suppliers": 0}
    rec = years({**lines, "ar_customers": 200, "lt_investments": 50, "lt_loans_receivable": 150}, {**lines, "ar_customers": 100, "lt_investments": 200})
    assert sign(rec, "accrual_shift")["flag"] is False


def test_solvency_labels_say_short_term_investments_may_hold_loans_from_2026():
    lines = {"st_debt": 300, "lt_debt": 0, "cash": 10, "st_investments": 50, "pbt": 10, "interest": 5, "depreciation": 5, "equity": 500}
    rec = years(lines, lines)
    note = "có thể gồm cả khoản cho vay"
    assert note in sign(rec, "net_debt_ebitda_high")["detail"]
    old = {"annual": {"2024": rec["annual"]["2025"], "2025": rec["annual"]["2026"]}}
    assert note not in sign(old, "net_debt_ebitda_high")["detail"]
