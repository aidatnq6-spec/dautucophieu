from decimal import Decimal

from investment_agent.market.bank_notes import bank_ratio_rows
from investment_agent.valuation.quality import STEP_OF, report_quality

BN = 1_000_000_000


def year(revenue, gross, profit, assets, current_assets, current_liabilities, long_liabilities, receivables, cfo):
    return {k: str(v * BN) for k, v in dict(revenue=revenue, gross_profit=gross, profit=profit, total_assets=assets, current_assets=current_assets,
                                             current_liabilities=current_liabilities, long_liabilities=long_liabilities, receivables=receivables,
                                             cfo=cfo).items()}


# Improving every year: all nine criteria pass.
STRONG = {"annual": {"2023": year(80, 16, 4, 100, 50, 40, 30, 10, 5), "2024": year(90, 19, 6, 100, 55, 40, 28, 11, 8),
                     "2025": year(110, 25, 9, 105, 60, 38, 25, 12, 12)},
          "share_issues": [{"date": "2025-06-01", "kind": "bonus"}]}


def test_all_nine_criteria_pass_for_a_company_improving_on_every_line():
    q = report_quality(STRONG, "Công nghệ Thông tin")
    f = q["f_score"]
    assert f["year"] == "2025" and f["score"] == 9 and f["evaluated"] == 9 and f["level"] == "strong"
    assert [c["passed"] for c in f["criteria"]] == [True] * 9
    assert f["criteria"][0]["detail"] == "ROA 9,0% (lợi nhuận 9 tỷ / tài sản đầu kỳ 100 tỷ)"
    assert f["criteria"][6]["detail"] == "Không có đợt huy động vốn bằng cổ phiếu năm 2025 (cổ phiếu thưởng, cổ tức bằng cổ phiếu không tính)"
    assert [s["flag"] for s in q["signs"]] == [False, False, False] + [None] * 35 + [False]  # financial income and its cash,
    # other receivables, prepayments, construction in progress, long-term assets three years back (21/12/2026), prepaid expenses, goodwill, interest, equity; three years: no margin swing; no selling costs (revenue jump); no customer receivables (accrual shift); no tax line; no M-Score lines (one line since 13/12/2026); no issue cash line; no convertibles; no preferred shares (18/12/2026); no minority profit (level, shift), no deferred tax line, no investing and financing flows, no cost of sales or trade payables (22/12/2026); no inventory (Tồn kho phình, 22/12/2026);
    # profitable every year: no loss streak


def test_a_capital_raise_and_worse_lines_fail_and_the_signs_show_their_numbers():
    weak = {"annual": {"2023": year(100, 30, 8, 100, 60, 30, 10, 10, -2), "2024": year(100, 28, 7, 110, 60, 35, 15, 14, -3),
                       "2025": year(100, 25, 5, 120, 55, 40, 20, 20, -4)},
            "share_issues": [{"date": "2025-12-08", "kind": "raise"}]}
    q = report_quality(weak, "Bất động sản")
    f = q["f_score"]
    assert f["score"] == 1 and f["level"] == "weak"  # only ROA > 0
    assert f["criteria"][6]["passed"] is False and "Có đợt huy động vốn bằng cổ phiếu năm 2025" in f["criteria"][6]["detail"]
    signs = {s["id"]: s for s in q["signs"]}
    assert signs["profit_without_cash"]["flag"] is True
    assert signs["profit_without_cash"]["detail"] == "2023: lãi 8 tỷ, dòng tiền KD −2 tỷ · 2024: lãi 7 tỷ, dòng tiền KD −3 tỷ · 2025: lãi 5 tỷ, dòng tiền KD −4 tỷ"
    assert signs["receivables_outpace_revenue"]["flag"] is True  # receivables +42,9%, revenue 0%
    assert signs["accruals"]["flag"] is True  # (8+2)+(7+3)+(5+4) = 29 tỷ = 24,2% of 120 tỷ


def test_missing_lines_leave_criteria_unevaluated_and_no_level_below_seven():
    partial = {"annual": {"2024": {"profit": str(5 * BN), "total_assets": str(100 * BN)},
                          "2025": {"profit": str(6 * BN), "total_assets": str(100 * BN), "cfo": str(7 * BN)}}}
    f = report_quality(partial, "Công nghệ Thông tin")["f_score"]
    assert f["evaluated"] < 7 and f["level"] is None
    assert any(c["passed"] is None and c["detail"].startswith("Thiếu") for c in f["criteria"])
    assert next(c for c in f["criteria"] if c["id"] == "no_issue")["detail"] == "Chưa có số liệu phát hành cổ phiếu (chờ lần cập nhật báo cáo sau)"


def test_financial_sectors_and_tickers_without_annual_lines_are_not_scored():
    q = report_quality(STRONG, "Ngân hàng")  # financial sectors are scored from sector ratios instead (below)
    assert q["applicable"] is True and q["f_score"] is None and q["reason"] == "Chưa có chỉ số ngành từ VNDirect (chờ lần cập nhật sau)"
    q = report_quality({"years": {}}, "Công nghệ Thông tin")
    assert q["applicable"] is True and q["f_score"] is None and q["reason"] == "Chưa có số liệu báo cáo chi tiết (chờ lần cập nhật sau)"


def test_equal_looking_values_get_one_more_decimal_and_real_estate_gets_a_note():
    tie = {"annual": {"2023": year(80, 16, 4, 100, 50, 40, 30, 10, 5), "2024": year(90, 19, 15.61, 100, 55, 40, 28, 11, 8),
                      "2025": year(110, 25, 15.63, 100.04, 60, 38, 25, 12, 12)}, "share_issues": []}
    q = report_quality(tie, "Bất động sản")
    roa_up = next(c for c in q["f_score"]["criteria"] if c["id"] == "roa_up")
    assert roa_up["detail"] == "ROA 15,63% so với 15,61% năm 2024"
    assert next(c for c in q["f_score"]["criteria"] if c["id"] == "roa")["detail"] == "ROA 15,6% (lợi nhuận 15,6 tỷ / tài sản đầu kỳ 100 tỷ)"
    assert q["note"] == "Bất động sản: chủ đầu tư thường lãi nhưng dòng tiền kinh doanh âm khi đang đổ tiền vào quỹ đất, dự án (hàng tồn kho); đọc dấu hiệu cùng tiến độ bàn giao."
    assert report_quality(STRONG, "Công nghệ Thông tin")["note"] is None


def _quarters(now: dict, before: dict) -> dict:
    return {"2025-09-30": {k: str(v) for k, v in before.items()}, "2026-09-30": {k: str(v) for k, v in now.items()}}


def test_banks_get_a_health_score_from_sector_ratios_without_a_level():
    ratios = {"kind": "bank", "quarters": _quarters(
        {"ROAA_TR_AVG4Q": 0.0166, "BAD_LOANS_RATIO_AQ": 0.0071, "OVERDUE_LOANS_RATIO_AQ": 0.0086, "PROVISION_BAD_LOANS_AQ": 2.79,
         "NET_INTEREST_MARGIN_TR_AVG5Q": 0.0239, "EQUITY_TO_ASSET_AQ": 0.0935},
        {"ROAA_TR_AVG4Q": 0.0154, "BAD_LOANS_RATIO_AQ": 0.0103, "OVERDUE_LOANS_RATIO_AQ": 0.0120, "PROVISION_BAD_LOANS_AQ": 2.10,
         "NET_INTEREST_MARGIN_TR_AVG5Q": 0.0223, "EQUITY_TO_ASSET_AQ": 0.0950})}
    q = report_quality({"years": {}}, "Ngân hàng", ratios=ratios)
    f = q["f_score"]
    assert q["applicable"] is True and f["kind"] == "health" and f["title"] == "Điểm sức khỏe ngân hàng"
    assert f["year"] == "Q3/2026 so với Q3/2025" and f["score"] == 6 and f["evaluated"] == 7 and f["level"] == "strong"  # one miss of 7
    npl = next(c for c in f["criteria"] if c["id"] == "npl_down")
    assert npl["passed"] is True and npl["detail"] == "Nợ xấu 0,71% so với 1,03% cùng kỳ"
    assert next(c for c in f["criteria"] if c["id"] == "equity_up")["passed"] is False
    assert q["signs"] == []


def test_brokers_and_insurers_use_their_own_criteria_and_a_missing_ratio_set_says_so():
    ratios = {"kind": "insurance", "quarters": _quarters({"ROAA_TR_AVG4Q": 0.0112, "COMBINED_RATIO_TR": 1.22, "NET_MARGIN_TR": 0.083,
                                                           "EQUITY_TO_ASSET_AQ": 0.0847},
                                                          {"ROAA_TR_AVG4Q": 0.0100, "COMBINED_RATIO_TR": 1.25, "NET_MARGIN_TR": 0.070,
                                                           "EQUITY_TO_ASSET_AQ": 0.0900})}
    f = report_quality({"share_issues": []}, "Bảo hiểm", ratios=ratios)["f_score"]
    assert f["title"] == "Điểm sức khỏe bảo hiểm" and f["score"] == 5 and f["evaluated"] == 6
    assert next(c for c in f["criteria"] if c["id"] == "combined_down")["detail"] == "Tỷ lệ kết hợp 122,0% so với 125,0% cùng kỳ"
    q = report_quality({"years": {}}, "Dịch vụ tài chính", ratios=None)
    assert q["applicable"] is True and q["f_score"] is None and q["reason"] == "Chưa có chỉ số ngành từ VNDirect (chờ lần cập nhật sau)"


def test_a_partly_published_latest_quarter_falls_back_to_the_latest_complete_one():
    full = {"ROAA_TR_AVG4Q": 0.019, "BAD_LOANS_RATIO_AQ": 0.012, "OVERDUE_LOANS_RATIO_AQ": 0.02, "PROVISION_BAD_LOANS_AQ": 1.0,
            "NET_INTEREST_MARGIN_TR_AVG5Q": 0.037, "EQUITY_TO_ASSET_AQ": 0.09}
    ratios = {"kind": "bank", "quarters": {"2025-06-30": {k: str(v) for k, v in full.items()}, "2026-06-30": {k: str(v) for k, v in full.items()},
                                           "2026-09-30": {"ROAA_TR_AVG4Q": "0.0192", "NET_INTEREST_MARGIN_TR_AVG5Q": "0.0372"}}}
    f = report_quality({}, "Ngân hàng", ratios=ratios)["f_score"]
    assert f["year"] == "Q2/2026 so với Q2/2025" and f["evaluated"] == 7


def test_health_levels_scale_piotroski_cut_offs_to_the_number_of_criteria():
    from investment_agent.valuation.quality import _level
    assert [_level(s, 7, 7) for s in (7, 6, 5, 2, 1, 0)] == ["strong", "strong", "medium", "medium", "weak", "weak"]
    assert [_level(s, 6, 6) for s in (6, 5, 4, 2, 1)] == ["strong", "strong", "medium", "medium", "weak"]
    assert _level(5, 5, 7) is None and _level(5, 5, 6) == "strong"  # 7 criteria need 6 evaluated, 6 need 5
    assert [_level(s, 9, 9) for s in (9, 8, 7, 3, 2)] == ["strong", "strong", "medium", "medium", "weak"]  # F-Score unchanged
    assert _level(6, 6, 9) is None



def test_owner_entered_bank_figures_add_casa_and_group_two_criteria_only_when_present():
    full = {"ROAA_TR_AVG4Q": 0.019, "BAD_LOANS_RATIO_AQ": 0.012, "OVERDUE_LOANS_RATIO_AQ": 0.02, "PROVISION_BAD_LOANS_AQ": 1.0,
            "NET_INTEREST_MARGIN_TR_AVG5Q": 0.037, "EQUITY_TO_ASSET_AQ": 0.09}
    better = {**full, "ROAA_TR_AVG4Q": 0.02, "BAD_LOANS_RATIO_AQ": 0.011, "OVERDUE_LOANS_RATIO_AQ": 0.019, "PROVISION_BAD_LOANS_AQ": 1.1,
              "NET_INTEREST_MARGIN_TR_AVG5Q": 0.038, "EQUITY_TO_ASSET_AQ": 0.095}
    ratios = {"kind": "bank", "quarters": {"2025-09-30": {k: str(v) for k, v in full.items()}, "2026-09-30": {k: str(v) for k, v in better.items()}}}
    assert report_quality({}, "Ngân hàng", ratios=ratios)["f_score"]["evaluated"] == 7  # nothing entered: seven criteria as before
    groups = {"group1": "450", "group3": "2", "group4": "1", "group5": "2"}
    bank = {"2025-Q3": {**groups, "group2": "8", "demand_deposits": "160", "margin_deposits": "10", "customer_deposits": "500"},
            "2026-Q3": {**groups, "group2": "5", "demand_deposits": "150", "margin_deposits": "10", "customer_deposits": "500"}}
    f = report_quality({}, "Ngân hàng", ratios=ratios, bank=bank_ratio_rows(bank, {}))["f_score"]
    by_id = {c["id"]: c for c in f["criteria"]}
    assert by_id["casa_up"]["passed"] is False and by_id["casa_up"]["detail"] == "CASA 32,0% so với 34,0% Q3/2025 (số nhập tay)"
    assert by_id["group2_down"]["passed"] is True and f["evaluated"] == 9 and f["score"] == 8 and f["level"] == "strong"
    only_now = {"2026-Q3": bank["2026-Q3"]}
    f = report_quality({}, "Ngân hàng", ratios=ratios, bank=bank_ratio_rows(only_now, {}))["f_score"]
    assert {c["id"]: c for c in f["criteria"]}["casa_up"]["detail"] == "Cần số của cùng quý năm trước (Q3/2025): Vietcap chưa có, chưa nhập tay"


def _notes(group2: str, demand: str) -> dict:
    """One quarter of Vietcap's notes in đồng, adding up: loans 1.000, deposits 1.000 (group 2 and demand vary, term takes the rest)."""
    return {"loans": "1000", "group1": str(1000 - 5 - int(group2)), "group2": group2, "group3": "2", "group4": "1", "group5": "2",
            "deposits": "1000", "demand": demand, "term": str(1000 - int(demand) - 20), "savings": "0", "margin": "20", "special": "0"}


def test_vietcaps_notes_score_casa_and_group_two_for_every_bank_with_entered_quarters_first():
    ratios = {"kind": "bank", "quarters": {"2025-09-30": {"ROAA_TR_AVG4Q": "0.019"}, "2026-09-30": {"ROAA_TR_AVG4Q": "0.02"}}}
    notes = {"2025-09-30": _notes("15", "300"), "2026-09-30": _notes("12", "330")}
    by_id = {c["id"]: c for c in report_quality({}, "Ngân hàng", ratios=ratios, bank=bank_ratio_rows({}, notes))["f_score"]["criteria"]}
    assert by_id["casa_up"]["passed"] is True and by_id["casa_up"]["detail"] == "CASA 35,0% so với 32,0% Q3/2025 (Vietcap)"
    assert by_id["group2_down"]["passed"] is True and by_id["group2_down"]["detail"] == "Nợ nhóm 2 1,2% so với 1,5% Q3/2025 (Vietcap)"
    # The owner's entered quarter wins over Vietcap's for that quarter, and each side names its source.
    entered = {"2026-Q3": {"group1": "450", "group2": "5", "group3": "2", "group4": "1", "group5": "2",
                           "demand_deposits": "170", "margin_deposits": "10", "customer_deposits": "500"}}
    by_id = {c["id"]: c for c in report_quality({}, "Ngân hàng", ratios=ratios, bank=bank_ratio_rows(entered, notes))["f_score"]["criteria"]}
    assert by_id["casa_up"]["passed"] is True and by_id["casa_up"]["detail"] == "CASA 36,0% (số nhập tay) so với 32,0% Q3/2025 (Vietcap)"
    # A Vietcap quarter whose parts miss the total is not scored from.
    notes["2025-09-30"] = {**_notes("15", "300"), "group4": "9"}
    by_id = {c["id"]: c for c in report_quality({}, "Ngân hàng", ratios=ratios, bank=bank_ratio_rows({}, notes))["f_score"]["criteria"]}
    assert by_id["group2_down"]["passed"] is None and by_id["casa_up"]["passed"] is True


def with_finance(income, expense, pbt, y="2025"):
    rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"]}
    rec["annual"][y].update(fin_income=str(income * BN), fin_expense=str(expense * BN), pbt=str(pbt * BN))
    return rec


def finance_sign(rec):
    return next(s for s in report_quality(rec, "Công nghệ Thông tin")["signs"] if s["id"] == "financial_profit")


def test_profit_resting_on_financial_income_is_a_sign_from_thirty_percent():
    s = finance_sign(with_finance(40, 10, 100))  # 30 of 100 before tax
    assert (s["flag"], s["label"]) == (True, "Lợi nhuận phụ thuộc thu nhập tài chính")
    assert s["detail"] == "Năm 2025: lãi tài chính ròng 30 tỷ (doanh thu tài chính 40 tỷ − chi phí tài chính 10 tỷ), bằng 30,0% lợi nhuận trước thuế 100 tỷ"
    assert s["rule"] == "lãi tài chính ròng từ 30% lợi nhuận trước thuế (doanh thu tài chính gồm lãi tiền gửi, lãi tỷ giá, cổ tức)"
    assert finance_sign(with_finance(39, 10, 100))["flag"] is False
    assert finance_sign(with_finance(5, 20, 100))["flag"] is False  # a net financial cost depends on nothing


def test_a_loss_before_tax_or_missing_lines_leave_the_sign_unread():
    loss = finance_sign(with_finance(40, 10, -5))
    assert loss["flag"] is None and "lỗ trước thuế" in loss["detail"]
    assert finance_sign(STRONG)["flag"] is None


def with_other(now_st, now_lt, before_st=None, before_lt=None):
    rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"]}  # total assets 105 tỷ in 2025
    rec["annual"]["2025"].update(other_receivables=str(now_st * BN), other_receivables_lt=str(now_lt * BN))
    if before_st is not None:
        rec["annual"]["2024"].update(other_receivables=str(before_st * BN), other_receivables_lt=str(before_lt * BN))  # 100 tỷ in 2024
    return next(s for s in report_quality(rec, "Công nghệ Thông tin")["signs"] if s["id"] == "other_receivables")


def test_large_other_receivables_are_a_sign_from_a_tenth_of_total_assets_or_doubling():
    big = with_other(8, 3)  # 11 of 105
    assert (big["flag"], big["label"]) == (True, "Phải thu khác lớn")
    assert big["detail"] == "Năm 2025: phải thu khác 11 tỷ (ngắn hạn 8 tỷ, dài hạn 3 tỷ), bằng 10,5% tổng tài sản 105 tỷ"
    assert big["rule"] == ("phải thu khác và phải thu về cho vay (ngắn và dài hạn; từ 2026 chỉ phải thu khác, vì nguồn không tách riêng cho vay) từ 10% tổng tài sản, "
                           "hoặc gấp đôi năm trước khi năm trước đã từ 1% tổng tài sản")
    assert with_other(6, 2, 2, 1)["flag"] is True   # 8 against 3 a year before (3% of 100): more than doubled
    assert with_other(1, 0, 0.3, 0.1)["flag"] is False  # doubled, but from 0,4% of total assets: not material
    small = with_other(4, 1, 3, 1)
    assert small["flag"] is False and "so với 4 tỷ năm 2024" in small["detail"]


def test_other_receivables_missing_leave_the_sign_unread():
    s = next(s for s in report_quality(STRONG, "Công nghệ Thông tin")["signs"] if s["id"] == "other_receivables")
    assert s["flag"] is None and "Thiếu phải thu khác" in s["detail"]


def with_prepay(now, before=None):
    rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"]}  # total assets 105 / 100 tỷ
    rec["annual"]["2025"]["prepay_suppliers"] = str(now * BN)
    if before is not None:
        rec["annual"]["2024"]["prepay_suppliers"] = str(before * BN)
    return next(s for s in report_quality(rec, "Công nghệ Thông tin")["signs"] if s["id"] == "prepay_suppliers")


def test_large_prepayments_to_suppliers_are_a_sign_from_a_tenth_of_total_assets_or_doubling():
    big = with_prepay(11)
    assert (big["flag"], big["label"]) == (True, "Trả trước người bán lớn")
    assert big["detail"] == "Năm 2025: trả trước cho người bán 11 tỷ, bằng 10,5% tổng tài sản 105 tỷ"
    assert big["rule"] == ("trả trước cho người bán (ngắn hạn) từ 10% tổng tài sản, hoặc gấp đôi năm trước khi năm trước đã từ 1% tổng tài sản; "
                           "khoản này thu hồi bằng hàng hóa, dịch vụ chứ không bằng tiền")
    assert with_prepay(7, 3)["flag"] is True and with_prepay(1, 0.4)["flag"] is False
    calm = with_prepay(4, 3)
    assert calm["flag"] is False and calm["detail"].endswith("; so với 3 tỷ năm 2024")
    none = next(s for s in report_quality(STRONG, "Công nghệ Thông tin")["signs"] if s["id"] == "prepay_suppliers")
    assert none["flag"] is None and "Thiếu trả trước cho người bán" in none["detail"]


def test_loans_are_counted_with_other_receivables_in_both_years():
    # a company moving its loans into other receivables is no jump: 2024 other 3 + loans 5 against 2025 other 8 + loans 0
    rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"]}
    rec["annual"]["2024"].update(other_receivables=str(2 * BN), other_receivables_lt=str(1 * BN), st_loans_receivable=str(4 * BN), lt_loans_receivable=str(1 * BN))
    rec["annual"]["2025"].update(other_receivables=str(7 * BN), other_receivables_lt=str(1 * BN), st_loans_receivable="0", lt_loans_receivable="0")
    s = next(x for x in report_quality(rec, "Công nghệ Thông tin")["signs"] if x["id"] == "other_receivables")
    assert s["flag"] is False
    assert s["detail"] == ("Năm 2025: phải thu khác và cho vay 8 tỷ (phải thu khác ngắn hạn 7 tỷ, dài hạn 1 tỷ), bằng 7,6% tổng tài sản 105 tỷ; "
                           "so với 8 tỷ năm 2024 (gồm 5 tỷ cho vay)")


def paper(income, received, pbt, before=None):
    rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"]}
    rec["annual"]["2025"].update(fin_income=str(income * BN), interest_received=str(received * BN), pbt=str(pbt * BN))
    if before:
        rec["annual"]["2024"].update(fin_income=str(before[0] * BN), interest_received=str(before[1] * BN))
    return next(s for s in report_quality(rec, "Công nghệ Thông tin")["signs"] if s["id"] == "paper_income")


def test_financial_income_mostly_not_received_in_cash_is_a_sign():
    s = paper(37.66, 3.47, 48.76, before=(3.33, 3.84))  # VCG-like: 9% of the income came in as cash
    assert (s["flag"], s["label"]) == (True, "Thu nhập tài chính chưa thu được tiền")
    assert s["detail"] == ("Năm 2025: doanh thu tài chính 37,7 tỷ, tiền thu lãi, cổ tức và lợi nhuận được chia 3,5 tỷ (9,2%); lợi nhuận trước thuế 48,8 tỷ; "
                           "năm 2024: 3,3 tỷ và 3,8 tỷ (115,3%)")
    assert s["rule"] == ("tiền thu lãi cho vay, cổ tức và lợi nhuận được chia dưới 50% doanh thu tài chính, khi doanh thu tài chính từ 10% lợi nhuận "
                         "trước thuế (hoặc doanh nghiệp lỗ); lãi bán khoản đầu tư (như dấu hiệu Lãi bán khoản đầu tư một lần lớn tính) được trừ khỏi "
                         "doanh thu tài chính trước khi so, vì tiền của nó về ở dòng thu hồi góp vốn; doanh thu tài chính còn gồm lãi tỷ giá, thu tiền "
                         "ở dòng khác: đọc thuyết minh")
    assert paper(29.77, 20.01, 130.44)["flag"] is False      # FPT-like: two thirds received
    assert paper(5, 1, 100)["flag"] is False                 # 5% of profit before tax: not material
    assert paper(5, 1, -20)["flag"] is True                  # a loss-making company booking interest it does not collect


def test_without_the_cash_line_or_financial_income_the_sign_is_not_read():
    assert next(s for s in report_quality(STRONG, "Công nghệ Thông tin")["signs"] if s["id"] == "paper_income")["flag"] is None
    none = paper(0, 0, 50)
    assert none["flag"] is None and "không có doanh thu tài chính" in none["detail"]


def cip_years(cip: dict, ppe_net: dict, ppe_gross: dict | None = None, depreciation: dict | None = None) -> dict:
    """STRONG's years with construction in progress, net and gross tangible fixed assets (tỷ)."""
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    for y in cip:
        out.setdefault(y, dict(STRONG["annual"]["2023"]))
        out[y]["cip"] = str(cip[y] * BN)
        if y in ppe_net:
            out[y]["ppe_net"] = str(ppe_net[y] * BN)
        if ppe_gross and y in ppe_gross:
            out[y]["ppe_gross"] = str(ppe_gross[y] * BN)
        if depreciation and y in depreciation:
            out[y]["depreciation"] = str(depreciation[y] * BN)
    return {**STRONG, "annual": out}


def sign(q, id_):
    return next(s for s in q["signs"] if s["id"] == id_)


def test_construction_growing_three_years_running_to_a_fifth_of_fixed_assets_is_a_sign_owner_25_11_2026():
    """HPG: 5.329 (2020), 8.289, 13.334, 26.053 (2023) against tangible assets of 71.787 tỷ: 36 %."""
    q = report_quality(cip_years({"2022": 5329, "2023": 8289, "2024": 13334, "2025": 26053}, {"2025": 71787}), "Tài nguyên Cơ bản")
    s = sign(q, "cip_growth")
    assert s["label"] == "XDCB dở dang phình kéo dài" and s["flag"] is True
    assert "3 năm liên tiếp" in s["rule"] and "20%" in s["rule"]
    assert s["detail"] == "XDCB dở dang 2022: 5.329 tỷ · 2023: 8.289 tỷ · 2024: 13.334 tỷ · 2025: 26.053 tỷ; năm 2025 bằng 36,3% TSCĐ hữu hình còn lại 71.787 tỷ"
    # below a fifth of fixed assets, or one year without growth: no sign
    assert sign(report_quality(cip_years({"2022": 5329, "2023": 8289, "2024": 13334, "2025": 13400}, {"2025": 70199}), "x"), "cip_growth")["flag"] is False
    assert sign(report_quality(cip_years({"2022": 9000, "2023": 8289, "2024": 13334, "2025": 26053}, {"2025": 71787}), "x"), "cip_growth")["flag"] is False


def test_construction_moved_into_fixed_assets_is_a_sign_that_depreciation_will_rise_owner_25_11_2026():
    """HPG 2025: 63.656 → 10.721 tỷ (−83 %), cost of tangible assets 108.147 → 182.309 tỷ."""
    q = report_quality(cip_years({"2024": 63656, "2025": 10721}, {"2024": 67244, "2025": 133421}, {"2024": 108147, "2025": 182309},
                                 {"2024": 6000, "2025": 8000}), "Tài nguyên Cơ bản")
    s = sign(q, "cip_transfer")
    assert s["label"] == "XDCB dở dang vừa kết chuyển" and s["flag"] is True
    assert "50%" in s["rule"] and "10%" in s["rule"]
    assert s["detail"] == ("Năm 2025: XDCB dở dang 10.721 tỷ, năm 2024: 63.656 tỷ (giảm 83,2%, bằng 94,7% TSCĐ hữu hình còn lại năm 2024); "
                           "nguyên giá TSCĐ hữu hình tăng 74.162 tỷ; khấu hao 2024: 6.000 tỷ, 2025: 8.000 tỷ")
    # the cost did not rise by half the drop (sold or written off), or the project was small: no sign
    assert sign(report_quality(cip_years({"2024": 63656, "2025": 10721}, {"2024": 67244}, {"2024": 108147, "2025": 120000}), "x"), "cip_transfer")["flag"] is False
    assert sign(report_quality(cip_years({"2024": 5000, "2025": 100}, {"2024": 67244}, {"2024": 108147, "2025": 120000}), "x"), "cip_transfer")["flag"] is False


def test_construction_signs_without_their_lines_are_not_read():
    q = report_quality(STRONG, "Công nghệ Thông tin")
    assert sign(q, "cip_growth")["flag"] is None and "XDCB dở dang" in sign(q, "cip_growth")["detail"]
    assert sign(q, "cip_transfer")["flag"] is None


def prepaid_years(st0, lt0, st1, lt1, revenue1=110, pbt1=None):
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    out["2024"].update(prepaid_st=str(st0 * BN), prepaid_lt=str(lt0 * BN))
    out["2025"].update(prepaid_st=str(st1 * BN), prepaid_lt=str(lt1 * BN), revenue=str(revenue1 * BN))
    if pbt1 is not None:
        out["2025"]["pbt"] = str(pbt1 * BN)
    return {**STRONG, "annual": out}


def test_prepaid_expenses_growing_faster_than_revenue_by_a_material_amount_is_a_sign_owner_25_11_2026():
    q = report_quality(prepaid_years(1, 9, 3, 17, pbt1=50), "Tài nguyên Cơ bản")  # 10 → 20 (+100%) against revenue 90 → 110 (+22,2%)
    s = sign(q, "prepaid_outpace_revenue")
    assert s["label"] == "Chi phí trả trước tăng nhanh hơn doanh thu" and s["flag"] is True
    assert "20 điểm %" in s["rule"] and "10%" in s["rule"]
    assert s["detail"] == ("Năm 2025: chi phí trả trước 20 tỷ (ngắn hạn 3 tỷ, dài hạn 17 tỷ), +100,0% so với 10 tỷ năm 2024; doanh thu +22,2%; "
                           "phần tăng thêm 10 tỷ bằng 20,0% lợi nhuận trước thuế 50 tỷ")
    assert sign(report_quality(prepaid_years(1, 9, 3, 17, pbt1=200), "x"), "prepaid_outpace_revenue")["flag"] is False  # 10 is 5% of 200
    assert sign(report_quality(prepaid_years(1, 9, 3, 17, pbt1=-5), "x"), "prepaid_outpace_revenue")["flag"] is True  # a loss: growth alone
    assert sign(report_quality(prepaid_years(1, 9, 1, 10, pbt1=5), "x"), "prepaid_outpace_revenue")["flag"] is False  # +10% against +22%
    assert sign(report_quality(prepaid_years(0, 0, 3, 17, pbt1=50), "x"), "prepaid_outpace_revenue")["flag"] is None  # nothing a year before
    assert sign(report_quality(STRONG, "x"), "prepaid_outpace_revenue")["flag"] is None


def goodwill_years(gw0, gw1, equity1=1000, minority1=10, equity0=900, minority0=10):
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    out["2024"].update(goodwill=str(gw0 * BN), equity=str(equity0 * BN), minority_equity=str(minority0 * BN))
    out["2025"].update(goodwill=str(gw1 * BN), equity=str(equity1 * BN), minority_equity=str(minority1 * BN))
    return {**STRONG, "annual": out}


def test_goodwill_from_a_tenth_of_parent_equity_is_a_sign_owner_25_11_2026():
    """NVL 2021: 5.104 tỷ, 14,6% of parent equity."""
    s = sign(report_quality(goodwill_years(80, 120), "Bất động sản"), "goodwill_large")
    assert s["label"] == "Lợi thế thương mại lớn" and s["flag"] is True and "10%" in s["rule"]
    assert s["detail"] == "Năm 2025: lợi thế thương mại 120 tỷ, bằng 12,1% vốn chủ công ty mẹ 990 tỷ; năm 2024: 80 tỷ (9,0%)"
    assert sign(report_quality(goodwill_years(80, 90), "x"), "goodwill_large")["flag"] is False  # 9,1%
    assert sign(report_quality(goodwill_years(0, 0), "x"), "goodwill_large")["flag"] is False
    assert sign(report_quality(goodwill_years(0, 50, equity1=10, minority1=20), "x"), "goodwill_large")["flag"] is None  # parent equity not positive
    assert sign(report_quality(STRONG, "x"), "goodwill_large")["flag"] is None


def interest_years(pbt0, int0, pbt1, int1):
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    out["2024"].update(pbt=str(pbt0 * BN), interest=str(int0 * BN))
    out["2025"].update(pbt=str(pbt1 * BN), interest=str(int1 * BN))
    return {**STRONG, "annual": out}


def test_interest_cover_below_four_times_is_a_sign_owner_14_12_2026():
    # 25/11/2026 under 3; 14/12/2026 under 4, the CGBA lesson's rule (¼ interest, ¼ tax, ½ profit)
    s = sign(report_quality(interest_years(30, 10, 20, 7), "Tài nguyên Cơ bản"), "low_interest_cover")
    assert s["label"] == "Khả năng trả lãi thấp" and s["flag"] is True and "4 lần" in s["rule"]
    assert s["detail"] == "Năm 2025: EBIT 27 tỷ (LNTT 20 tỷ + lãi vay 7 tỷ) bằng 3,9 lần lãi vay; năm 2024: 4,0 lần"
    assert sign(report_quality(interest_years(30, 10, 21.1, 7), "x"), "low_interest_cover")["flag"] is False  # 4,01
    assert sign(report_quality(interest_years(30, 10, -10, 7), "x"), "low_interest_cover")["flag"] is True  # EBIT −3
    nothing = sign(report_quality(interest_years(30, 0, 14, 0), "x"), "low_interest_cover")
    assert nothing["flag"] is None and "không có chi phí lãi vay" in nothing["detail"]
    assert sign(report_quality(STRONG, "x"), "low_interest_cover")["flag"] is None


def cover_years(covers, interest=10):
    """Annual rows 2021–2025 whose EBIT ÷ interest is as given: None for a year without the lines, "0" for a year without interest."""
    base = {k: v for k, v in STRONG["annual"]["2025"].items() if k not in ("pbt", "interest")}
    out = {}
    for y, c in zip(range(2021, 2026), covers):
        lines = {} if c is None else {"interest": "0", "pbt": str(5 * BN)} if c == "0" else {
            "interest": str(interest * BN), "pbt": str(round((c - 1) * interest * BN))}
        out[str(y)] = {**base, **lines}
    return {**STRONG, "annual": out}


def weak(covers):
    return sign(report_quality(cover_years(covers), "x"), "interest_cover_weak")


def test_weak_interest_cover_in_three_of_five_years_owner_25_12_2026():
    three = weak([3.9, 5, 2, 6, 3])
    assert three["flag"] is True
    assert three["detail"] == "2021–2025: 3 năm dưới 4 lần (2021 3,9 lần; 2022 5,0 lần; 2023 2,0 lần; 2024 6,0 lần; 2025 3,0 lần); năm 2025 đang xấu đi"
    assert weak([3.9, 5, 4, 6, 3])["flag"] is False  # exactly four times is not below
    assert weak([-1, -2, 0.5, 9, 9])["flag"] is True  # EBIT below nought with interest to pay
    assert STEP_OF["interest_cover_weak"] == 1


def test_weak_interest_cover_says_whether_it_is_recovering_owner_25_12_2026():
    """The latest year against the first year with interest in the window and the year before it: above both, below both, or neither."""
    assert weak([3, 2, 1, 3, 5])["detail"].endswith("năm 2025 đang hồi phục")
    assert weak([6, 5, 3, 3, 2])["detail"].endswith("năm 2025 đang xấu đi")
    assert weak([3, 2, 1, 5, 4.5])["detail"].endswith("năm 2025 chưa rõ chiều")
    assert "năm 2025 " not in weak([3, 2, 1, 5, "0"])["detail"].split("); ")[-1]  # no interest in the latest year: nothing to compare


def test_a_year_without_interest_is_not_weak_and_a_missing_year_only_blocks_when_it_decides_owner_25_12_2026():
    assert weak([2, 2, "0", "0", 9])["flag"] is False and "2023 không có lãi vay" in weak([2, 2, "0", "0", 9])["detail"]
    assert weak([None, 2, 2, 2, 9])["flag"] is True  # three weak years whatever the missing one held
    assert weak([None, 9, 9, 2, 9])["flag"] is False  # it could only make two
    unsure = weak([None, 9, 2, 2, 9])
    assert unsure["flag"] is None and "2021" in unsure["detail"]
    assert weak(["0"] * 5)["flag"] is None


def equity_years(eq0, eq1, profit1, issue=0, buyback=0, div=0, retained=10, capital=100, minority=0):
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    out["2024"].update(equity=str(eq0 * BN))
    out["2025"].update(equity=str(eq1 * BN), profit=str(profit1 * BN), issue_cash=str(issue * BN), buyback_cash=str(buyback * BN),
                       dividends_paid=str(div * BN), retained=str(retained * BN), charter_capital=str(capital * BN), minority_equity=str(minority * BN))
    return {**STRONG, "annual": out}


def test_equity_changing_outside_profit_and_shareholder_cash_by_a_tenth_is_a_sign_owner_25_11_2026():
    """HAG 2021 shape: equity 10.028 → 4.673 with little profit; the rest came from a disposal and a restatement."""
    s = sign(report_quality(equity_years(1000, 450, 20, issue=10, buyback=-2, div=-5), "Nông nghiệp"), "equity_outside_profit")
    assert s["label"] == "Vốn chủ thay đổi ngoài lợi nhuận" and s["flag"] is True and "10%" in s["rule"]
    assert s["detail"] == ("Năm 2025: vốn chủ 450 tỷ, đầu năm 1.000 tỷ; LNST 20 tỷ, phát hành 10 tỷ, mua lại −2 tỷ, cổ tức đã trả −5 tỷ; "
                           "phần còn lại −573 tỷ, bằng 57,3% vốn chủ đầu năm")
    assert sign(report_quality(equity_years(1000, 1080, 100, div=-10), "x"), "equity_outside_profit")["flag"] is False  # −10, 1%
    assert sign(report_quality(equity_years(1000, 1250, 100), "x"), "equity_outside_profit")["flag"] is True  # +150, 15%: up counts too
    assert sign(report_quality(STRONG, "x"), "equity_outside_profit")["flag"] is None


def test_accumulated_losses_or_parent_equity_below_capital_is_a_sign_owner_25_11_2026():
    s = sign(report_quality(equity_years(1000, 450, 20, retained=-447, capital=927, minority=18), "Nông nghiệp"), "accumulated_loss")
    assert s["label"] == "Lỗ lũy kế, vốn chủ dưới vốn góp" and s["flag"] is True
    assert s["detail"] == "Năm 2025: LNST chưa phân phối −447 tỷ; vốn chủ công ty mẹ 432 tỷ, bằng 0,47 lần vốn góp 927 tỷ"
    assert sign(report_quality(equity_years(1000, 1080, 100, retained=-5, capital=900), "x"), "accumulated_loss")["flag"] is True  # losses alone
    assert sign(report_quality(equity_years(1000, 800, 100, retained=50, capital=900), "x"), "accumulated_loss")["flag"] is True  # below capital alone
    assert sign(report_quality(equity_years(1000, 1080, 100, retained=200, capital=900), "x"), "accumulated_loss")["flag"] is False
    assert sign(report_quality(STRONG, "x"), "accumulated_loss")["flag"] is None


def margin_years(margins: dict):
    """Years of revenue 1.000 tỷ and the gross profit of each margin (%)."""
    out = {}
    for y, m in margins.items():
        out[y] = dict(STRONG["annual"].get(y, STRONG["annual"]["2023"]))
        out[y].update(revenue=str(1000 * BN), gross_profit=str(m * 10 * BN))
    return {**STRONG, "annual": out}


def test_a_gross_margin_ten_points_away_from_the_four_years_before_is_a_sign_owner_25_11_2026():
    """HAG 2019 shape: 11% after 35,8% and 44,1%."""
    s = sign(report_quality(margin_years({"2021": 30, "2022": 40, "2023": 36, "2024": 44, "2025": 11}), "Nông nghiệp"), "gross_margin_swing")
    assert s["label"] == "Biên gộp lệch mạnh" and s["flag"] is True and "10 điểm %" in s["rule"]
    assert s["detail"] == ("Năm 2025: biên gộp 11,0% (lãi gộp 110 tỷ / doanh thu 1.000 tỷ); trung bình 2021–2024: 37,5% "
                           "(30,0% · 40,0% · 36,0% · 44,0%); lệch −26,5 điểm")
    assert sign(report_quality(margin_years({"2021": 30, "2022": 40, "2023": 36, "2024": 44, "2025": 48}), "x"), "gross_margin_swing")["flag"] is True  # up too
    assert sign(report_quality(margin_years({"2021": 30, "2022": 40, "2023": 36, "2024": 44, "2025": 30}), "x"), "gross_margin_swing")["flag"] is False  # −7,5
    assert sign(report_quality(STRONG, "x"), "gross_margin_swing")["flag"] is None  # three years only


def tax_years(pbt0, tax0, pbt1, tax1, current=None, deferred=None):
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    out["2024"].update(pbt=str(pbt0 * BN), tax=str(tax0 * BN))
    out["2025"].update(pbt=str(pbt1 * BN), tax=str(tax1 * BN))
    if current is not None:
        out["2025"].update(tax_current=str(current * BN), tax_deferred=str(deferred * BN))
    return {**STRONG, "annual": out}


def test_an_effective_tax_rate_under_ten_percent_while_profitable_is_a_sign_owner_25_11_2026():
    """HPG 2021 shape: 2.535,8 (current 2.855,3, deferred −319,5) on 37.056,8 before tax: 6,8%."""
    s = sign(report_quality(tax_years(15357, 1851, 37057, 2536, current=2855, deferred=-319), "Tài nguyên Cơ bản"), "low_tax_rate")
    assert s["label"] == "Thuế suất thực tế thấp" and s["flag"] is True and "10%" in s["rule"]
    assert s["detail"] == ("Năm 2025: chi phí thuế TNDN 2.536 tỷ (hiện hành 2.855 tỷ, hoãn lại −319 tỷ) trên LNTT 37.057 tỷ: 6,8%; "
                           "năm 2024: 12,1%")
    assert sign(report_quality(tax_years(100, 20, 100, 15), "x"), "low_tax_rate")["flag"] is False
    assert sign(report_quality(tax_years(100, 20, -10, 0), "x"), "low_tax_rate")["flag"] is None  # a loss
    assert sign(report_quality(STRONG, "x"), "low_tax_rate")["flag"] is None


def test_convertible_bonds_or_options_are_a_dilution_sign_owner_25_11_2026():
    def with_(**more):
        out = {y: dict(r) for y, r in STRONG["annual"].items()}
        out["2025"].update({k: str(v * BN) for k, v in more.items()})
        return {**STRONG, "annual": out}
    s = sign(report_quality(with_(convertible_bonds=500, conversion_option=20), "x"), "dilution_risk")
    assert s["label"] == "Có thể bị pha loãng" and s["flag"] is True
    assert s["detail"] == "Năm 2025: trái phiếu chuyển đổi 500 tỷ; quyền chọn chuyển đổi trái phiếu 20 tỷ"
    assert sign(report_quality(with_(convertible_bonds=0, conversion_option=0), "x"), "dilution_risk")["flag"] is False
    assert sign(report_quality(STRONG, "x"), "dilution_risk")["flag"] is None


def test_construction_moved_into_fixed_assets_uses_the_year_s_additions_when_the_notes_have_them_owner_25_11_2026():
    """Disposals net the year-end cost down: 63.656 → 10.721 XDCB, cost +20.000 net, but 60.000 added in the year (notes)."""
    base = cip_years({"2024": 63656, "2025": 10721}, {"2024": 67244, "2025": 70000}, {"2024": 108147, "2025": 128147})
    assert sign(report_quality(base, "x"), "cip_transfer")["flag"] is False  # +20.000 is under half of the 52.935 fall
    with_notes = {**base, "annual": {**base["annual"], "2025": {**base["annual"]["2025"], "ppe_cost_add": str(60000 * BN)}}}
    s = sign(report_quality(with_notes, "x"), "cip_transfer")
    assert s["flag"] is True and "nguyên giá TSCĐ hữu hình tăng trong năm 60.000 tỷ (thuyết minh)" in s["detail"]


BANK_RATIOS = {"kind": "bank", "quarters": _quarters({"ROAA_TR_AVG4Q": 0.0166}, {"ROAA_TR_AVG4Q": 0.0154})}
B = 1_000_000_000


def _bank_statements(now: dict, before: dict) -> dict:
    return {"kind": "bank", "quarters": {"2025-Q3": {k: str(v * B) for k, v in before.items()}, "2026-Q3": {k: str(v * B) for k, v in now.items()},
                                         "2026-Q4": {"loans_gross": str(3000 * B)}}}  # a quarter without the off-balance line is passed over


def test_a_bank_s_guarantees_growing_30_points_faster_than_its_loans_at_5_percent_of_them_are_a_sign():
    """Ngoại bảng ngân hàng, bước 2 (owner, 29/11/2026): contingent liabilities against gross loans, a year apart."""
    st = _bank_statements({"offbal_contingent": 138, "loans_gross": 1800}, {"offbal_contingent": 60, "loans_gross": 1500})
    sign = next(s for s in report_quality({}, "Ngân hàng", ratios=BANK_RATIOS, statements=st)["signs"] if s["id"] == "contingent_outpace_loans")
    assert sign["flag"] is True and sign["label"] == "Bảo lãnh ngoại bảng tăng nhanh hơn dư nợ"
    assert sign["detail"] == ("Q3/2026: nghĩa vụ nợ tiềm ẩn 138 tỷ (7,7% dư nợ), tăng 130,0% so với Q3/2025; dư nợ cho vay tăng 20,0%")
    assert sign["rule"] == ("nghĩa vụ nợ tiềm ẩn (bảo lãnh ngoại bảng) tăng nhanh hơn dư nợ cho vay từ 30 điểm % so với cùng quý năm trước, "
                            "khi đã bằng từ 5% dư nợ")


def test_fast_but_small_guarantees_or_large_but_steady_ones_are_no_sign():
    small = _bank_statements({"offbal_contingent": 80, "loans_gross": 1800}, {"offbal_contingent": 30, "loans_gross": 1500})  # 4,4% of loans
    steady = _bank_statements({"offbal_contingent": 200, "loans_gross": 1800}, {"offbal_contingent": 160, "loans_gross": 1500})  # 25% vs 20%
    for st in (small, steady):
        assert next(s for s in report_quality({}, "Ngân hàng", ratios=BANK_RATIOS, statements=st)["signs"])["flag"] is False


def test_a_bank_without_the_pair_of_quarters_is_not_judged_and_without_statements_has_no_sign():
    st = {"kind": "bank", "quarters": {"2026-Q3": {"offbal_contingent": str(100 * B), "loans_gross": str(1800 * B)}}}
    sign = report_quality({}, "Ngân hàng", ratios=BANK_RATIOS, statements=st)["signs"][0]
    assert sign["flag"] is None and sign["detail"] == "Cần nghĩa vụ nợ tiềm ẩn và dư nợ cho vay của cùng quý năm trước (có sau lần đồng bộ báo cáo tới)"
    assert report_quality({}, "Ngân hàng", ratios=BANK_RATIOS)["signs"] == []
    assert report_quality({}, "Bảo hiểm", ratios={**BANK_RATIOS, "kind": "insurance"}, statements=st)["signs"] == []  # banks only


LEGAL_DOC = {"id": "b" * 16, "tieu_de": "BCTC bán niên 2026", "ngay": "2026-08-14", "pages": [31, 32]}


def test_a_dispute_in_the_commitments_note_is_a_sign_for_every_sector_with_the_sentence_quoted_owner_11_12_2026():
    legal = {"document": LEGAL_DOC, "matches": ["Tranh chấp với Công ty X.", "Công ty khởi kiện Ngân hàng Y."]}
    for sector, kw in ((None, {}), ("Ngân hàng", {"ratios": BANK_RATIOS})):
        sign = next(s for s in report_quality(STRONG, sector, legal=legal, **kw)["signs"] if s["id"] == "legal_matters")
        assert sign["flag"] is True and sign["label"] == "Tranh chấp, kiện tụng trong thuyết minh tiềm tàng"
        assert sign["detail"] == "BCTC bán niên 2026 (14/08/2026), trang 31–32: “Tranh chấp với Công ty X.” “Công ty khởi kiện Ngân hàng Y.”"
        assert "bên kiện hoặc bị kiện" in sign["rule"]


def test_no_dispute_or_no_commitments_note_or_no_reading_at_all():
    calm = next(s for s in report_quality(STRONG, None, legal={"document": LEGAL_DOC, "matches": []})["signs"] if s["id"] == "legal_matters")
    assert calm["flag"] is False and calm["detail"] == "BCTC bán niên 2026 (14/08/2026), trang 31–32: không nêu tranh chấp, kiện tụng"
    none = next(s for s in report_quality(STRONG, None, legal={"document": None, "matches": []})["signs"] if s["id"] == "legal_matters")
    assert none["flag"] is None and "Chưa có BCTC có mục cam kết, nợ tiềm tàng" in none["detail"]
    assert all(s["id"] != "legal_matters" for s in report_quality(STRONG, None)["signs"])  # quarter alerts do not read the documents


# JVC, VNDirect's annual statements (tỷ đồng): the fiscal year to 31/03/2014 as 2024 and to 31/03/2015 as 2025 (VNDirect files them as 2013 and
# 2014); costs negative as in the fundamentals record. The year whose cash vanished into prepayments the next period (Behind the Numbers, buổi 1).
JVC = {"2024": dict(revenue="594.1", gross_profit="174.3", selling="-4.3", admin="-34.1", profit="41.7", cfo="118.8", total_assets="1630.2",
                    current_assets="1157.9", current_liabilities="612.1", long_liabilities="66.6", ar_customers="407.4", ppe_net="375.2",
                    lt_investments="13.3", depreciation="70.4"),
       "2025": dict(revenue="923.1", gross_profit="305.8", selling="-5.3", admin="-38.4", profit="177.8", cfo="2.6", total_assets="2284.6",
                    current_assets="1794.5", current_liabilities="677.5", long_liabilities="177.4", ar_customers="685.5", ppe_net="335.2",
                    lt_investments="13.3", depreciation="70.4")}


def _bn_years(years: dict) -> dict:
    from decimal import Decimal
    return {"annual": {y: {k: str(Decimal(v) * BN) for k, v in row.items()} for y, row in years.items()}}


def test_a_beneish_m_score_above_minus_1_78_in_two_of_five_years_is_a_sign_owner_13_12_2026():
    """Gộp M-Score (owner, 13/12/2026): one line, on from two of the last five years over −1,78; the latest year's eight indices and the
    five-year run both in the detail."""
    calm, hot = JVC["2024"], JVC["2025"]
    twice = _bn_years({"2020": calm, "2021": calm, "2022": calm, "2023": hot, "2024": calm, "2025": hot})
    s = sign(report_quality(twice, "Y tế"), "m_score")
    assert s["label"] == "M-Score (Beneish) cao" and s["flag"] is True and s["value"] == "-1.46"
    assert "−1,78" in s["rule"] and "Mỹ" in s["rule"] and "2 trong 5 năm" in s["rule"]
    assert s["detail"].startswith("Năm 2025: M = −1,46 (DSRI 1,08 · GMI 0,89 · AQI 1,21 · SGI 1,55 · DEPI 0,91 · SGAI 0,73 · LVGI 0,90 · TATA 0,08); "
                                  "đẩy M lên nhiều nhất: SGI (+0,49 điểm so với mức trung tính −2,48). 5 năm: 2021: −2,70")
    assert "2023: −1,46 (vượt, SGI)" in s["detail"] and s["detail"].endswith("; 2 trong 5 năm vượt −1,78")
    once = _bn_years({"2020": calm, "2021": calm, "2022": calm, "2023": calm, "2024": calm, "2025": hot})
    s = sign(report_quality(once, "Y tế"), "m_score")  # the latest year over the cut-off alone: off, still said
    assert s["flag"] is False and s["value"] == "-1.46" and s["detail"].endswith("2025: −1,46 (vượt, SGI); 1 trong 5 năm vượt −1,78")
    assert all(x["id"] != "m_score_years" for x in report_quality(once, "Y tế")["signs"])
    assert "m_score" in report_quality(once, "Y tế")["steps"][2]["ids"] and "m_score_years" not in report_quality(once, "Y tế")["steps"][2]["ids"]


def test_the_m_score_is_not_evaluated_on_a_missing_line_or_a_tiny_asset_quality_base_owner_12_12_2026():
    s = sign(report_quality(STRONG, "x"), "m_score")
    assert s["flag"] is None and s["detail"].startswith("Thiếu ") and "2024–2025" in s["detail"]
    tiny = {y: dict(row) for y, row in JVC.items()}
    tiny["2024"].update(current_assets="1240", ppe_net="375.2", lt_investments="13.3")  # 1 − 1628,5/1630,2: 0,1% of total assets
    s = sign(report_quality(_bn_years(tiny), "x"), "m_score")
    assert s["flag"] is None and "AQI" in s["detail"] and "1%" in s["detail"]


def test_large_cash_earning_almost_nothing_while_borrowing_is_a_sign_owner_12_12_2026():
    """JVC to 31/03/2015: 503,4 tỷ in cash (56,6 a year before) earning 0,5 tỷ of financial income while 470,2 tỷ was borrowed short term;
    the cash was gone into prepayments the next period."""
    years = {y: dict(row) for y, row in JVC.items()}
    years["2024"].update(cash="56.6")
    years["2025"].update(cash="503.4", st_debt="470.2", fin_income="0.5")
    s = sign(report_quality(_bn_years(years), "Y tế"), "idle_cash")
    assert s["label"] == "Tiền lớn không sinh lãi mà vẫn vay" and s["flag"] is True and "1%" in s["rule"] and "10%" in s["rule"]
    assert s["detail"] == ("Năm 2025: tiền và tương đương tiền 503 tỷ (22,0% tổng tài sản), bình quân đầu và cuối năm 280 tỷ; doanh thu tài chính "
                           "0,5 tỷ, bằng 0,18% tiền bình quân; vay ngắn hạn 470 tỷ")
    years["2025"]["fin_income"] = "20"
    assert sign(report_quality(_bn_years(years), "x"), "idle_cash")["flag"] is False  # 7,1% on the average cash
    years["2025"].update(fin_income="0.5", st_debt="100")
    assert sign(report_quality(_bn_years(years), "x"), "idle_cash")["flag"] is False  # borrowing under half the cash
    assert sign(report_quality(STRONG, "x"), "idle_cash")["flag"] is None


def test_the_record_carries_cash_and_short_term_borrowing_for_the_idle_cash_sign_owner_12_12_2026():
    from investment_agent.market.fundamentals_vndirect import ANNUAL
    assert ANNUAL["cash"] == "cash" and ANNUAL["st_debt"] == "st_debt"


def test_cash_on_hand_above_a_fifth_of_cash_in_the_notes_is_a_sign_owner_12_12_2026():
    """The lesson's JVC: 465 of 496 tỷ held as cash on hand on 31/03/2015 (Vietcap's notes start in 2018, so the shape, not its source)."""
    def with_(now, total, before=None):
        out = {y: dict(r) for y, r in STRONG["annual"].items()}
        out["2025"].update(cash_on_hand=str(now * BN), cash_notes_total=str(total * BN))
        if before:
            out["2024"].update(cash_on_hand=str(before[0] * BN), cash_notes_total=str(before[1] * BN))
        return {**STRONG, "annual": out}
    s = sign(report_quality(with_(465, 496, (5, 57)), "Y tế"), "cash_on_hand")
    assert s["label"] == "Tiền mặt tại quỹ lớn" and s["flag"] is True and "20%" in s["rule"]
    assert s["detail"] == "Năm 2025: tiền mặt tại quỹ 465 tỷ, bằng 93,8% tiền và tương đương tiền 496 tỷ (thuyết minh); năm 2024: 8,8%"
    assert sign(report_quality(with_(8, 133), "x"), "cash_on_hand")["flag"] is False
    assert sign(report_quality(STRONG, "x"), "cash_on_hand")["flag"] is None


# TTF, VNDirect's annual statements (tỷ đồng) for 2012–2014 as 2023–2025: the inventory that proved half fictitious in 2016 (Behind the Numbers, buổi 1)
TTF = {"2023": dict(cash="6.3", current_assets="2539.1", current_liabilities="2318.3", inventory="1955.6", issue_cash="0", long_liabilities="192.4",
                    lt_debt="159.3", lt_investments="164.1", ppe_net="420.2", profit="-2.9", receivables="544.9", revenue="2620.4", st_debt="1682.1",
                    st_investments="6.3", total_assets="3297.7"),
       "2024": dict(cash="65.5", current_assets="2786.5", current_liabilities="2418.2", inventory="2245.3", issue_cash="170.6", long_liabilities="152.2",
                    lt_debt="122.6", lt_investments="169.6", ppe_net="390.3", profit="-4.7", receivables="390.0", revenue="1545.3", st_debt="1859.2",
                    st_investments="51.5", total_assets="3518.0"),
       "2025": dict(cash="85.9", current_assets="3101.6", current_liabilities="2628.8", inventory="2210.6", issue_cash="234.3", long_liabilities="133.3",
                    lt_debt="97.9", lt_investments="167.5", ppe_net="365.2", profit="67.2", receivables="752.5", revenue="1458.7", st_debt="1858.3",
                    st_investments="12.1", total_assets="4012.6")}


def test_a_dechow_f_score_above_1_85_is_a_sign_owner_12_12_2026():
    s = sign(report_quality(_bn_years(TTF), "Hàng cá nhân & Gia dụng"), "dechow_f")
    assert s["label"] == "F-Score (Dechow) cao" and s["flag"] is True and "1,85" in s["rule"] and "Mỹ" in s["rule"]
    assert s["detail"] == ("Năm 2025: F = 2,01, mức đáng kể (xác suất sai sót trọng yếu 0,74% so với 0,37% bình thường); dồn tích RSST 0,075 · "
                           "thay đổi phải thu 0,096 · thay đổi tồn kho −0,009 · tài sản mềm 88,8% · doanh thu thu tiền −35,5% · ROA +1,9 điểm % · "
                           "có phát hành cổ phiếu")
    quiet = {y: dict(r) for y, r in TTF.items()}
    quiet["2025"]["issue_cash"] = "0"
    s = sign(report_quality(_bn_years(quiet), "x"), "dechow_f")
    assert s["flag"] is False and s["detail"].startswith("Năm 2025: F = 0,72, mức bình thường") and s["detail"].endswith("không phát hành cổ phiếu")


def test_the_dechow_f_score_needs_three_years_of_its_lines_owner_12_12_2026():
    s = sign(report_quality(STRONG, "x"), "dechow_f")
    assert s["flag"] is None and s["detail"] == "Thiếu số liệu năm 2023–2025 để tính F-Score Dechow (có sau lần cập nhật báo cáo tới)"
    two = {y: r for y, r in TTF.items() if y != "2023"}
    assert sign(report_quality(_bn_years(two), "x"), "dechow_f")["flag"] is None


def test_the_record_carries_the_lines_of_the_dechow_f_score_owner_12_12_2026():
    from investment_agent.market.fundamentals_vndirect import ANNUAL
    assert all(ANNUAL[k] == k for k in ("st_investments", "lt_debt", "inventory"))


def test_the_two_model_signs_carry_their_score_owner_12_12_2026():
    assert sign(report_quality(_bn_years(JVC), "x"), "m_score")["value"] == "-1.46"
    assert sign(report_quality(_bn_years(TTF), "x"), "dechow_f")["value"] == "2.01"


def audit_year(nam, kind, *, emphasis=False, going=False, pages=(9, 10), quote=None, missing=None):
    return {"nam": nam, "tieu_de": f"BCTC hợp nhất năm {nam} (đã kiểm toán)", "nguon": f"https://x.vn/{nam}.pdf", "pages": list(pages),
            "kind": kind, "emphasis": emphasis, "going_concern": going, "quote": quote, "missing": missing}


def test_a_qualified_opinion_on_the_latest_year_is_a_sign_for_every_sector_with_the_streak_owner_13_12_2026():
    audit = {"years": [audit_year("2025", "ngoai_tru", emphasis=True, quote="Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi, ngoại trừ…"),
                       audit_year("2024", "ngoai_tru", pages=(7,)), audit_year("2023", "chap_nhan", pages=())],
             "qualified_streak": 2}
    for sector, kw in ((None, {}), ("Ngân hàng", {"ratios": BANK_RATIOS})):
        sign = next(s for s in report_quality(STRONG, sector, audit=audit, **kw)["signs"] if s["id"] == "audit_opinion")
        assert sign["flag"] is True and sign["label"] == "Ý kiến kiểm toán không phải chấp nhận toàn phần"
        assert sign["detail"] == ("Năm 2025: ngoại trừ, có vấn đề cần nhấn mạnh (trang 9–10); năm 2024: ngoại trừ (trang 7); năm 2023: chấp nhận "
                                  "toàn phần. Ngoại trừ 2 năm liền đến năm 2025. Đoạn ý kiến năm 2025: “Ý kiến kiểm toán ngoại trừ Theo ý kiến "
                                  "của chúng tôi, ngoại trừ…”")
        assert "3 năm liên tiếp" in sign["rule"] and "Điều 120" in sign["rule"]


def test_an_unmodified_opinion_is_no_sign_and_a_doubt_on_going_concern_is_named():
    audit = {"years": [audit_year("2025", "chap_nhan", emphasis=True, going=True)], "qualified_streak": 0}
    sign = next(s for s in report_quality(STRONG, None, audit=audit)["signs"] if s["id"] == "audit_opinion")
    assert sign["flag"] is False
    assert sign["detail"] == "Năm 2025: chấp nhận toàn phần, có vấn đề cần nhấn mạnh (nghi ngờ khả năng hoạt động liên tục) (trang 9–10)"


def test_a_latest_year_not_worked_out_or_no_year_read_is_not_judged():
    audit = {"years": [audit_year("2025", None, pages=(), missing="Không thấy báo cáo kiểm toán trong 20 trang đầu"),
                       audit_year("2024", "ngoai_tru")], "qualified_streak": 0}
    sign = next(s for s in report_quality(STRONG, None, audit=audit)["signs"] if s["id"] == "audit_opinion")
    assert sign["flag"] is None
    assert sign["detail"] == "Năm 2025: Không thấy báo cáo kiểm toán trong 20 trang đầu; năm 2024: ngoại trừ (trang 9–10)"
    none = next(s for s in report_quality(STRONG, None, audit={"years": [], "qualified_streak": 0})["signs"] if s["id"] == "audit_opinion")
    assert none["flag"] is None and "Chưa đọc báo cáo năm đã kiểm toán" in none["detail"]
    assert all(s["id"] != "audit_opinion" for s in report_quality(STRONG, None)["signs"])


def stored_quarters(revenue: dict, **lines) -> dict:
    """A data/statements record: revenue {year: [q1..q4]} in tỷ, and other lines {name: {"2025-Q4": tỷ}}."""
    quarters = {}
    for y, revs in revenue.items():
        for i, r in enumerate(revs, 1):
            quarters.setdefault(f"{y}-Q{i}", {})["revenue"] = str(r * 10**9)
    for name, values in lines.items():
        for q, v in values.items():
            quarters.setdefault(q, {})[name] = str(v * 10**9)
    return {"symbol": "AAA", "quarters": quarters}


def q4(sign_id, **kw):
    return next((s for s in report_quality(STRONG, None, **kw)["signs"] if s["id"] == sign_id), None)


def test_revenue_piled_into_q4_against_the_tickers_own_past_owner_13_12_2026():
    past = {y: [100, 100, 100, 100] for y in range(2020, 2025)}
    st = stored_quarters({**past, 2025: [100, 100, 100, 200]}, ar_customers={"2025-Q3": 50, "2025-Q4": 150})
    sign = q4("q4_revenue", quarters=st)
    assert sign["flag"] is True and sign["label"] == "Doanh thu dồn vào quý 4"
    assert sign["detail"] == ("Năm 2025: doanh thu quý 4 200 tỷ (40,0% cả năm 500 tỷ); trung vị 5 năm trước 25,0% (2020: 25,0%, 2021: 25,0%, "
                              "2022: 25,0%, 2023: 25,0%, 2024: 25,0%). Phải thu khách hàng cuối năm 150 tỷ, cuối quý 3 50 tỷ")
    assert "10 điểm %" in sign["rule"]
    seasonal = stored_quarters({y: [100, 100, 100, 200] for y in range(2020, 2026)})
    assert q4("q4_revenue", quarters=seasonal)["flag"] is False  # always a heavy fourth quarter: not a sign


def test_revenue_in_q4_needs_three_full_years_before_and_one_full_year():
    short = stored_quarters({2023: [1, 1, 1, 1], 2024: [1, 1, 1, 1], 2025: [1, 1, 1, 3]})
    sign = q4("q4_revenue", quarters=short)
    assert sign["flag"] is None and sign["detail"] == "Cần doanh thu đủ 4 quý của ít nhất 3 trong 5 năm trước năm 2025"
    none = q4("q4_revenue", quarters=stored_quarters({2025: [1, 1, 1]}))
    assert none["flag"] is None and none["detail"] == "Chưa có năm nào đủ doanh thu dương của 4 quý"


def test_a_year_saved_by_its_fourth_quarter_owner_13_12_2026():
    """YEG 2021 in the lesson: three quarters of losses, 360 tỷ of financial income in the fourth, other receivables up to 753 tỷ."""
    st = stored_quarters({2025: [100, 100, 100, 100]},
                         npat={"2025-Q1": -50, "2025-Q2": -150, "2025-Q3": -50, "2025-Q4": 280},
                         fin_income={"2025-Q4": 360}, other_profit={"2025-Q4": 0}, pbt={"2025-Q4": 330},
                         other_receivables={"2025-Q3": 178, "2025-Q4": 753})
    sign = q4("q4_rescue", quarters=st)
    assert sign["flag"] is True and sign["label"] == "Quý 4 cứu cả năm"
    assert sign["detail"] == ("Năm 2025: 9 tháng lỗ 250 tỷ, quý 4 lãi 280 tỷ, cả năm lãi 30 tỷ. Quý 4: thu nhập tài chính 360 tỷ, lợi nhuận "
                              "khác 0 tỷ, LNTT 330 tỷ; phải thu khác cuối năm 753 tỷ, cuối quý 3 178 tỷ")
    calm = q4("q4_rescue", quarters=stored_quarters({}, npat={"2025-Q1": 100, "2025-Q2": 100, "2025-Q3": 100, "2025-Q4": 100}))
    assert calm["flag"] is False and calm["detail"] == "Năm 2025: 9 tháng lãi 300 tỷ, cả năm lãi 400 tỷ"
    assert q4("q4_rescue", quarters=stored_quarters({}))["flag"] is None


def test_quarter_signs_are_for_non_financial_companies_given_their_quarters():
    st = stored_quarters({2025: [1, 1, 1, 1]})
    assert all(s["id"] not in ("q4_revenue", "q4_rescue") for s in report_quality(STRONG, None)["signs"])
    assert all(s["id"] not in ("q4_revenue", "q4_rescue") for s in report_quality({}, "Ngân hàng", ratios=BANK_RATIOS, quarters=st)["signs"])
    assert q4("q4_rescue", quarters=st) is not None and next(s for s in report_quality({}, None, quarters=st)["signs"] if s["id"] == "q4_revenue")


def stored_years(**years) -> dict:
    return {"symbol": "AAA", "lines_version": 17, "quarters": {},
            "years": {y: {k: str(v * 10**9) for k, v in row.items()} for y, row in years.items()}}


def test_construction_progress_receivables_large_against_revenue_owner_13_12_2026():
    """HBC 2021 in VNDirect's figures: 4.735 tỷ receivable on the contractor's own progress against 11.356 tỷ of revenue."""
    st = stored_years(**{"2020": {"revenue": 11225, "progress_receivable": 4082},
                         "2021": {"revenue": 11356, "progress_receivable": 4735, "progress_payable": 120, "cfo": 564, "st_debt": 4699}})
    sign = q4("progress_receivable", quarters=st)
    assert sign["flag"] is True and sign["label"] == "Phải thu theo tiến độ hợp đồng xây dựng lớn"
    assert sign["detail"] == ("Năm 2021: phải thu theo tiến độ 4.735 tỷ (41,7% doanh thu 11.356 tỷ; năm 2020 36,4%); phải trả theo tiến độ 120 tỷ; "
                              "dòng tiền kinh doanh 564 tỷ; vay ngắn hạn 4.699 tỷ")
    assert "20%" in sign["rule"] and "nghiệm thu" in sign["rule"]


def test_no_or_small_construction_progress_receivables_and_lines_not_synced():
    none = q4("progress_receivable", quarters=stored_years(**{"2025": {"revenue": 14558, "progress_receivable": 0}}))
    assert none["flag"] is False and none["detail"] == "Năm 2025: không có phải thu theo tiến độ hợp đồng xây dựng"
    small = q4("progress_receivable", quarters=stored_years(**{"2025": {"revenue": 1000, "progress_receivable": 150}}))
    assert small["flag"] is False and small["detail"].startswith("Năm 2025: phải thu theo tiến độ 150 tỷ (15,0% doanh thu 1.000 tỷ)")
    old = {**stored_years(**{"2025": {"revenue": 1000}}), "lines_version": 16}
    pending = q4("progress_receivable", quarters=old)
    assert pending["flag"] is None and pending["detail"] == "Chưa đồng bộ dòng phải thu theo tiến độ (có sau lượt 20:00 lấy lại lịch sử của mã)"


def losing(*profits):
    return {"annual": {str(2021 + i): year(100, 10, p, 100, 50, 40, 30, 10, 5) for i, p in enumerate(profits)}}


def test_two_losing_years_in_a_row_are_a_motive_owner_13_12_2026():
    """YEG in the lesson: losses in 2019 and 2020, a third would have meant compulsory delisting."""
    sign = next(s for s in report_quality(losing(3, -2, -5, -7), None)["signs"] if s["id"] == "loss_streak")
    assert sign["flag"] is True and sign["label"] == "Lỗ nhiều năm liền"
    assert sign["detail"] == ("Lỗ 3 năm liền đến năm 2024: 2022: lỗ 2 tỷ, 2023: lỗ 5 tỷ, 2024: lỗ 7 tỷ. Trường hợp hủy niêm yết bắt buộc "
                              "nếu đúng trên BCTC năm đã kiểm toán và năm 2024 là năm gần nhất (điểm e khoản 1 Điều 120 Nghị định "
                              "155/2020/NĐ-CP, sửa đổi bởi Nghị định 245/2025/NĐ-CP)")
    two = next(s for s in report_quality(losing(3, 4, -5, -7), None)["signs"] if s["id"] == "loss_streak")
    assert two["flag"] is True and "hủy niêm yết" not in two["detail"]
    assert "điểm e khoản 1 Điều 120" in sign["rule"] and "3 năm liên tục" in sign["rule"]
    one = next(s for s in report_quality(losing(3, 4, -1), None)["signs"] if s["id"] == "loss_streak")
    assert one["flag"] is False and one["detail"] == "Năm 2023: lỗ 1 tỷ; năm 2022: lãi 4 tỷ"
    alone = next(s for s in report_quality(losing(-1), None)["signs"] if s["id"] == "loss_streak")
    assert alone["flag"] is None and alone["detail"] == "Cần lợi nhuận của 2 năm gần nhất"


def test_signs_are_grouped_by_the_five_forensic_steps_owner_13_12_2026():
    st = stored_quarters({2025: [100, 100, 100, 100]}, npat={"2025-Q1": -50, "2025-Q2": -150, "2025-Q3": -50, "2025-Q4": 280})
    q = report_quality(STRONG, None, quarters=st, audit={"years": [], "qualified_streak": 0})
    steps = q["steps"]
    assert [s["step"] for s in steps] == [1, 2, 3, 4, 5]
    assert [s["title"] for s in steps] == ["Động cơ", "Khoanh vùng", "Dồn tích", "Biến đổi tài sản", "Chất lượng lợi nhuận"]
    assert "loss_streak" in steps[0]["ids"] and "audit_opinion" in steps[0]["ids"] and "q4_rescue" in steps[2]["ids"]
    assert steps[2]["flagged"] >= 1 and steps[4]["ids"] == []
    every = [i for s in steps for i in s["ids"]]
    assert sorted(every) == sorted(s["id"] for s in q["signs"]) and len(every) == len(set(every))  # each sign in exactly one step
    assert steps[4]["flagged"] == sum(s["flagged"] for s in steps[:4]) and steps[4]["evaluated"] == sum(s["evaluated"] for s in steps[:4])


def test_every_sign_the_module_can_give_has_a_step():
    import re
    from pathlib import Path

    from investment_agent.valuation import quality
    ids = set(re.findall(r'"id": "([a-z_0-9]+)"', Path(quality.__file__).read_text(encoding="utf-8")))
    criteria = set(re.findall(r'_criterion\("([a-z_]+)"', Path(quality.__file__).read_text(encoding="utf-8")))
    criteria |= set(re.findall(r'_missing\("([a-z_]+)"', Path(quality.__file__).read_text(encoding="utf-8")))
    assert ids - criteria - set(quality.STEP_OF) == set()


def test_esop_cost_from_ten_percent_of_profit_is_a_motive_sign_owner_13_12_2026():
    """Sổ ESOP nhập tay: the owner's entered issues of the latest three years against the stored profit; no entries, no sign."""
    from investment_agent.domain.esop import validate_entries
    rec = {"annual": {"2023": {"profit": str(40 * BN)}, "2024": {"profit": str(4800 * BN)}}}
    issue = {"year": "2024", "date": "2024-06-03", "shares": "25000000", "price": "10000", "market_price": "110000", "market_source": "VNDirect",
             "source": "NQ HĐQT"}
    q = report_quality(rec, "Bán lẻ", esop=validate_entries([issue]))
    s = {x["id"]: x for x in q["signs"]}["esop_cost"]
    assert s["flag"] is True and s["label"] == "Chi phí ESOP lớn so với lợi nhuận"
    assert s["detail"] == "2024: chi phí ESOP 2.500 tỷ = 52,1% LNST 4.800 tỷ, còn 2.300 tỷ nếu ghi vào chi phí"
    assert "10% LNST" in s["rule"] and "IFRS 2" in s["rule"]
    assert "esop_cost" in q["steps"][0]["ids"]
    small = validate_entries([{**issue, "shares": "100000"}])  # 10 tỷ = 0,2%
    assert {x["id"]: x for x in report_quality(rec, "Bán lẻ", esop=small)["signs"]}["esop_cost"]["flag"] is False
    unpriced = validate_entries([{**issue, "market_price": None}])
    u = {x["id"]: x for x in report_quality(rec, "Bán lẻ", esop=unpriced)["signs"]}["esop_cost"]
    assert u["flag"] is None and u["detail"] == "2024: Chưa có thị giá ngày 2024-06-03"
    old = validate_entries([{**issue, "year": "2020"}])
    o = {x["id"]: x for x in report_quality(rec, "Bán lẻ", esop=old)["signs"]}["esop_cost"]
    assert o["flag"] is False and o["detail"] == "Không có đợt ESOP nhập tay trong 2022–2024 (đợt gần nhất năm 2020)"
    assert "esop_cost" not in {x["id"] for x in report_quality(rec, "Bán lẻ", esop=[])["signs"]}
    assert "esop_cost" not in {x["id"] for x in report_quality(rec, "Bán lẻ")["signs"]}


def test_the_latest_half_year_review_conclusion_is_a_motive_sign_owner_13_12_2026():
    """Kết luận soát xét bán niên: the newest reviewed half-year read; only a modified conclusion is flagged."""
    def half(nam, kind, **kw):
        return {"nam": nam, "tieu_de": f"BCTC hợp nhất quý 2 năm {nam} (đã soát xét)", "nguon": None, "pages": [7, 8], "kind": kind,
                "emphasis": False, "going_concern": False, "quote": None, "missing": None, **kw}
    audit = {"years": [], "qualified_streak": 0,
             "ban_nien": [half("2026", "ngoai_tru", emphasis=True, going_concern=True, quote="Kết luận ngoại trừ Căn cứ trên kết quả soát xét"),
                          half("2025", "chap_nhan")]}
    s = {x["id"]: x for x in report_quality(None, "Thép", audit=audit)["signs"]}["review_opinion"]
    assert s["flag"] is True and s["label"] == "Kết luận soát xét bán niên không phải chấp nhận toàn phần"
    assert s["detail"] == ("6 tháng đầu năm 2026: ngoại trừ, có vấn đề cần nhấn mạnh (nghi ngờ khả năng hoạt động liên tục) (trang 7–8); "
                           "6 tháng đầu năm 2025: chấp nhận toàn phần (trang 7–8). Đoạn kết luận 6 tháng đầu năm 2026: “Kết luận ngoại trừ Căn cứ "
                           "trên kết quả soát xét”")
    assert "BCTC bán niên" in s["rule"]
    assert "review_opinion" in report_quality(None, "Thép", audit=audit)["steps"][0]["ids"]
    clean = {**audit, "ban_nien": [half("2026", "tu_choi"), half("2025", "chap_nhan")][1:]}
    assert {x["id"]: x for x in report_quality(None, "Thép", audit=clean)["signs"]}["review_opinion"]["flag"] is False
    assert {x["id"]: x for x in report_quality(None, "Thép", audit={**audit, "ban_nien": [half("2026", "tu_choi")]})["signs"]}[
        "review_opinion"]["detail"].startswith("6 tháng đầu năm 2026: từ chối đưa ra kết luận")
    none = {x["id"]: x for x in report_quality(None, "Thép", audit={"years": [], "qualified_streak": 0, "ban_nien": []})["signs"]}["review_opinion"]
    assert none["flag"] is None and none["detail"].startswith("Chưa đọc BCTC bán niên đã soát xét")
    blurred = {**audit, "ban_nien": [half("2026", None, missing="Không nhận ra loại kết luận trong báo cáo soát xét (chữ đọc bằng OCR có thể mờ)")]}
    b = {x["id"]: x for x in report_quality(None, "Thép", audit=blurred)["signs"]}["review_opinion"]
    assert b["flag"] is None and b["detail"] == "6 tháng đầu năm 2026: Không nhận ra loại kết luận trong báo cáo soát xét (chữ đọc bằng OCR có thể mờ)"


def test_esop_news_without_an_entered_issue_leave_the_esop_sign_unevaluated_owner_13_12_2026():
    """Gợi ý đợt ESOP từ tin công bố: a year with a result report on VNDirect but no issue in the book is said, never guessed."""
    from investment_agent.domain.esop import validate_entries
    rec = {"annual": {"2025": {"profit": str(100 * BN)}, "2026": {"profit": str(120 * BN)}}}
    hints = [{"nam": "2026", "tin": ["2"]}]
    s = {x["id"]: x for x in report_quality(rec, "Bán lẻ", esop_hints=hints)["signs"]}["esop_cost"]
    assert s["flag"] is None
    assert s["detail"] == "2026: có tin kết quả phát hành ESOP trên VNDirect nhưng Sổ ESOP chưa có đợt nào của năm này"
    small = validate_entries([{"year": "2025", "date": "2025-06-03", "shares": "1000", "price": "10000", "market_price": "20000",
                               "market_source": "Nhập tay", "source": "NQ"}])
    both = {x["id"]: x for x in report_quality(rec, "Bán lẻ", esop=small, esop_hints=hints)["signs"]}["esop_cost"]
    assert both["flag"] is None and both["detail"].startswith("2025: chi phí ESOP") and both["detail"].endswith(
        "2026: có tin kết quả phát hành ESOP trên VNDirect nhưng Sổ ESOP chưa có đợt nào của năm này")
    big = validate_entries([{"year": "2025", "date": "2025-06-03", "shares": "1000000", "price": "10000", "market_price": "30000",
                             "market_source": "Nhập tay", "source": "NQ"}])
    assert {x["id"]: x for x in report_quality(rec, "Bán lẻ", esop=big, esop_hints=hints)["signs"]}["esop_cost"]["flag"] is True
    old = [{"nam": "2020", "tin": ["9"]}]
    assert "esop_cost" not in {x["id"] for x in report_quality(rec, "Bán lẻ", esop_hints=old)["signs"]}
    # a year with only a resolution or notice (owner, 14/12/2026) is a reminder in the book, not a sign: the issue may not have happened
    unseen = [{"nam": "2026", "tin": ["1"], "loai": "chua_ket_qua"}]
    assert "esop_cost" not in {x["id"] for x in report_quality(rec, "Bán lẻ", esop_hints=unseen)["signs"]}
    assert {x["id"]: x for x in report_quality(rec, "Bán lẻ", esop=small, esop_hints=unseen)["signs"]}["esop_cost"]["flag"] is False


def test_losses_above_the_charter_capital_or_negative_equity_name_the_delisting_rule_nd_245_2025():
    """Nghị định 245/2025/NĐ-CP khoản 47 (read 13/12/2026 from the signed text): point e of Article 120(1) delists on three loss years,
    accumulated losses above the paid-in charter capital, or negative equity, on the latest audited annual statements."""
    over = sign(report_quality(equity_years(1000, 300, 20, retained=-950, capital=927), "x"), "accumulated_loss")
    assert over["flag"] is True and over["detail"].endswith(
        ". Lỗ lũy kế 950 tỷ vượt vốn góp 927 tỷ: trường hợp hủy niêm yết bắt buộc nếu đúng trên BCTC năm đã kiểm toán "
        "(điểm e khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP, sửa đổi bởi Nghị định 245/2025/NĐ-CP)")
    negative = sign(report_quality(equity_years(1000, -40, 20, retained=-500, capital=927), "x"), "accumulated_loss")
    assert "Vốn chủ sở hữu âm (−40 tỷ): trường hợp hủy niêm yết bắt buộc" in negative["detail"]
    plain = sign(report_quality(equity_years(1000, 450, 20, retained=-447, capital=927, minority=18), "x"), "accumulated_loss")
    assert "hủy niêm yết" not in plain["detail"]


def test_the_delisting_rules_cite_the_amended_decree():
    rec = {"annual": {"2022": {"profit": str(-2 * BN)}, "2023": {"profit": str(-5 * BN)}, "2024": {"profit": str(-7 * BN)}}}
    s = {x["id"]: x for x in report_quality(rec, "Thép")["signs"]}["loss_streak"]
    assert "sửa đổi bởi Nghị định 245/2025/NĐ-CP" in s["rule"] and "theo báo chí" not in s["rule"]
    audit = {"years": [{"nam": "2025", "tieu_de": None, "nguon": None, "pages": [], "kind": "ngoai_tru", "emphasis": False, "going_concern": False,
                        "quote": None, "missing": None}], "qualified_streak": 1}
    a = {x["id"]: x for x in report_quality(None, "Thép", audit=audit)["signs"]}["audit_opinion"]
    assert "Nghị định 245/2025/NĐ-CP không sửa điểm này" in a["rule"] and "bản trích" not in a["rule"]
    # point h read from the signed Nghị định 155/2020 (13/12/2026): an adverse or disclaimed opinion on the latest annual statements,
    # or an auditor refusing the audit, is a ground on its own; a qualified opinion needs 3 years in a row
    assert ("trái ngược hoặc từ chối cho ý kiến với BCTC năm gần nhất, hoặc tổ chức kiểm toán không chấp nhận kiểm toán, "
            "cũng là trường hợp hủy niêm yết bắt buộc") in a["rule"]


def test_banks_securities_firms_and_insurers_get_the_loss_streak_too_owner_13_12_2026():
    """Point e of Article 120(1) (Nghị định 245/2025) applies to every listed company: the loss sign reads their annual profit as well."""
    rec = {"annual": {"2023": {"profit": str(5 * BN)}, "2024": {"profit": str(-3 * BN)}, "2025": {"profit": str(-4 * BN)}}}
    for sector, ratios in (("Ngân hàng", BANK_RATIOS), ("Bảo hiểm", {**BANK_RATIOS, "kind": "insurance"}), ("Dịch vụ tài chính", None)):
        q = report_quality(rec, sector, ratios=ratios)
        s = {x["id"]: x for x in q["signs"]}["loss_streak"]
        assert s["flag"] is True and s["detail"] == "Lỗ 2 năm liền đến năm 2025: 2024: lỗ 3 tỷ, 2025: lỗ 4 tỷ"
        assert "loss_streak" in q["steps"][0]["ids"]
    one = {"annual": {"2024": {"profit": str(5 * BN)}, "2025": {"profit": str(-4 * BN)}}}
    assert {x["id"]: x for x in report_quality(one, "Ngân hàng", ratios=BANK_RATIOS)["signs"]}["loss_streak"]["flag"] is False
    assert report_quality({}, "Ngân hàng", ratios=BANK_RATIOS)["signs"] == []  # no annual profit stored: no sign


def test_the_audit_sign_names_the_delisting_ground_of_point_h_owner_13_12_2026():
    """Point h of Article 120(1), Nghị định 155/2020 (signed text read 13/12/2026): a qualified opinion on the annual statements 3 years in a
    row, or an adverse or disclaimed opinion on the latest one, is a mandatory delisting ground; the newest year read may not be the latest."""
    point = "(điểm h khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP)"
    three = {"years": [audit_year("2025", "ngoai_tru"), audit_year("2024", "ngoai_tru"), audit_year("2023", "ngoai_tru")], "qualified_streak": 3}
    s = next(x for x in report_quality(STRONG, None, audit=three)["signs"] if x["id"] == "audit_opinion")
    assert s["detail"].endswith(". Ngoại trừ 3 năm liền đến năm 2025: trường hợp hủy niêm yết bắt buộc nếu năm 2025 là BCTC năm gần nhất "
                                + point)
    for kind, name in (("trai_nguoc", "trái ngược"), ("tu_choi", "từ chối đưa ra ý kiến")):
        audit = {"years": [audit_year("2025", kind, quote="Cơ sở của ý kiến"), audit_year("2024", "chap_nhan")], "qualified_streak": 0}
        s = next(x for x in report_quality(STRONG, None, audit=audit)["signs"] if x["id"] == "audit_opinion")
        assert (f". Ý kiến kiểm toán BCTC năm 2025 là {name}: trường hợp hủy niêm yết bắt buộc nếu đây là BCTC năm gần nhất {point}. "
                "Đoạn ý kiến năm 2025: “Cơ sở của ý kiến”") in s["detail"]
    two = {"years": [audit_year("2025", "ngoai_tru"), audit_year("2024", "ngoai_tru"), audit_year("2023", "chap_nhan")], "qualified_streak": 2}
    s = next(x for x in report_quality(STRONG, None, audit=two)["signs"] if x["id"] == "audit_opinion")
    assert "hủy niêm yết" not in s["detail"]
    old = {"years": [audit_year("2025", "chap_nhan"), audit_year("2024", "trai_nguoc")], "qualified_streak": 0}
    s = next(x for x in report_quality(STRONG, None, audit=old)["signs"] if x["id"] == "audit_opinion")
    assert "hủy niêm yết" not in s["detail"]


def checked_year(nam, value, unit=1, page=11, missing=None):
    row = audit_year(nam, "chap_nhan")
    row["loi_nhuan"] = (None if value is None and missing is None else
                        {"value": None if value is None else Decimal(value), "unit": unit, "page": page if value is not None else None,
                         "line": None if value is None else f"Lợi nhuận sau thuế 60 {value}", "missing": missing})
    return row


def test_the_vndirect_profit_is_checked_against_the_audited_statements_owner_13_12_2026():
    """Lợi nhuận đối chiếu BCTC đã kiểm toán: each year read compared exactly, in the unit its page states; a page without a unit
    matches only when the figure is VNDirect's in đồng, thousands or millions, digit for digit."""
    rec = {"annual": {"2025": {"profit": "15624699000000"}, "2024": {"profit": "1228735173562"}, "2023": {"profit": "990761729138"}}}
    audit = {"years": [checked_year("2025", "15624699", unit=None, page=10), checked_year("2024", "1228735173562"),
                       checked_year("2023", None, missing="Không thấy trang báo cáo kết quả kinh doanh trong 20 trang đầu")],
             "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit=audit)["signs"]}["audited_profit"]
    assert s["flag"] is False and s["label"] == "Lợi nhuận VNDirect lệch BCTC năm đã kiểm toán"
    assert s["detail"] == ("Năm 2025: khớp, lãi 15.625 tỷ (trang 10, trang không ghi đơn vị: khớp khi tính theo triệu đồng); năm 2024: khớp, "
                           "lãi 1.229 tỷ (trang 11); năm 2023: Không thấy trang báo cáo kết quả kinh doanh trong 20 trang đầu")
    assert "mã số 60" in s["rule"] and "23003" in s["rule"]
    off = {"years": [checked_year("2025", "15600000", unit=1_000_000), checked_year("2024", "999", unit=None)], "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit=off)["signs"]}["audited_profit"]
    assert s["flag"] is True
    assert s["detail"] == ("Năm 2025: lệch, VNDirect 15.624.699.000.000 đồng, BCTC 15.600.000 triệu đồng (trang 11, dòng “Lợi nhuận sau thuế 60 "
                           "15600000”); năm 2024: không đối chiếu được, trang không ghi đơn vị (BCTC 999, VNDirect 1.228.735.173.562 đồng)")
    assert "audited_profit" in report_quality(rec, "Thép", audit=off)["steps"][0]["ids"]


def test_the_audited_profit_sign_waits_for_the_pages_and_needs_vndirects_year():
    rec = {"annual": {"2025": {"profit": "5"}}}
    old = {"years": [checked_year("2025", None)], "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit=old)["signs"]}["audited_profit"]
    assert s["flag"] is None and s["detail"].startswith("Chưa đọc trang báo cáo kết quả kinh doanh")
    gap = {"years": [checked_year("2026", "5")], "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit=gap)["signs"]}["audited_profit"]
    assert s["flag"] is None and s["detail"] == "Năm 2026: VNDirect chưa có lợi nhuận năm này"
    assert all(x["id"] != "audited_profit" for x in report_quality(rec, "Thép")["signs"])


def test_losses_matching_the_audited_statements_drop_the_if_from_the_delisting_sentence_owner_13_12_2026():
    rec = losing(3, -2, -5, -7)
    audit = {"years": [checked_year("2024", "-7000000000"), checked_year("2023", "-5000000000"), checked_year("2022", "-2000000000")],
             "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(rec, None, audit=audit)["signs"]}["loss_streak"]
    assert s["detail"].endswith(". Trường hợp hủy niêm yết bắt buộc nếu năm 2024 là năm gần nhất; lỗ của các năm 2022, 2023, 2024 khớp BCTC năm "
                                "đã kiểm toán (điểm e khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP, sửa đổi bởi Nghị định 245/2025/NĐ-CP)")
    part = {"years": audit["years"][:2], "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(rec, None, audit=part)["signs"]}["loss_streak"]
    assert "nếu đúng trên BCTC năm đã kiểm toán" in s["detail"]


def costs_year(revenue, selling, admin):
    return {"revenue": str(revenue), "selling": str(-selling), "admin": str(-admin), "profit": "1"}


def test_revenue_jumping_while_selling_and_admin_costs_stay_put_owner_13_12_2026():
    """Doanh thu tăng vọt, chi phí bán hàng không theo (Behind the Numbers buổi 3, SRA 2018 on VNDirect: revenue 39,3 → 391,9 tỷ, selling
    147 triệu both years): revenue at least doubled and selling plus admin costs against revenue at half of the year before or less."""
    rec = {"annual": {"2017": costs_year(39_259_000_000, 147_000_000, 3_306_000_000), "2018": costs_year(391_888_000_000, 147_000_000, 2_687_000_000)}}
    s = {x["id"]: x for x in report_quality(rec, "Thiết bị y tế")["signs"]}["revenue_jump_costs"]
    assert s["flag"] is True and s["label"] == "Doanh thu tăng vọt, chi phí bán hàng không theo"
    assert s["detail"] == ("Năm 2018: doanh thu 392 tỷ, +898,2% so với năm 2017 (39,3 tỷ); chi phí bán hàng và quản lý 2,8 tỷ, bằng 0,7% doanh "
                           "thu (năm 2017: 3,5 tỷ, 8,8%)")
    assert "100%" in s["rule"] and "một nửa" in s["rule"]
    assert "revenue_jump_costs" in report_quality(rec, "Thiết bị y tế")["steps"][2]["ids"]
    slow = {"annual": {"2017": costs_year(100, 5, 5), "2018": costs_year(190, 1, 1)}}  # +90%: not doubled
    assert {x["id"]: x for x in report_quality(slow, None)["signs"]}["revenue_jump_costs"]["flag"] is False
    kept = {"annual": {"2017": costs_year(100, 5, 5), "2018": costs_year(300, 6, 5)}}  # tripled, costs ratio 10% → 3,7%: a half or less
    assert {x["id"]: x for x in report_quality(kept, None)["signs"]}["revenue_jump_costs"]["flag"] is True
    grown = {"annual": {"2017": costs_year(100, 5, 5), "2018": costs_year(300, 10, 10)}}  # tripled, ratio 10% → 6,7%: more than a half
    assert {x["id"]: x for x in report_quality(grown, None)["signs"]}["revenue_jump_costs"]["flag"] is False


def test_the_revenue_jump_sign_needs_two_years_of_revenue_and_costs():
    alone = {"annual": {"2018": costs_year(300, 1, 1)}}
    s = {x["id"]: x for x in report_quality(alone, None)["signs"]}["revenue_jump_costs"]
    assert s["flag"] is None and s["detail"] == "Thiếu doanh thu hoặc chi phí bán hàng, quản lý năm 2017–2018 (có sau lần cập nhật báo cáo tới)"
    nothing = {"annual": {"2017": costs_year(100, 0, 0), "2018": costs_year(300, 1, 1)}}
    s = {x["id"]: x for x in report_quality(nothing, None)["signs"]}["revenue_jump_costs"]
    assert s["flag"] is None and s["detail"] == "Năm 2017: chi phí bán hàng và quản lý bằng 0, không so được tỷ lệ"
    assert all(x["id"] != "revenue_jump_costs" for x in report_quality(alone, "Ngân hàng")["signs"])


def issue_year(total_assets, issue=0, **parts):
    row = {"profit": "1", "total_assets": str(total_assets), "issue_cash": str(issue)}
    for k in ("prepay_suppliers", "lt_investments", "other_receivables", "other_receivables_lt", "st_loans_receivable", "lt_loans_receivable"):
        row[k] = str(parts.get(k, 0))
    return row


def test_cash_from_a_share_issue_running_into_prepayments_investments_and_loans_owner_13_12_2026():
    """Tiền tăng vốn chạy vào trả trước, đầu tư, cho vay (Behind the Numbers buổi 3, SRA 2019 on VNDirect: 160 tỷ raised, long-term
    investments 0 → 229,3 tỷ): the year's issue from 5% of opening total assets and those lines up by half of it or more."""
    rec = {"annual": {"2018": issue_year(174_719_000_000, prepay_suppliers=38_429_000_000),
                      "2019": issue_year(377_459_000_000, 160_000_000_000, prepay_suppliers=10_030_000_000, lt_investments=229_291_000_000)}}
    s = {x["id"]: x for x in report_quality(rec, "Thiết bị y tế")["signs"]}["issue_cash_outflow"]
    assert s["flag"] is True and s["label"] == "Tiền tăng vốn chạy vào trả trước, đầu tư, cho vay"
    assert s["detail"] == ("Năm 2019: tiền thu phát hành 160 tỷ (91,6% tổng tài sản đầu năm); trả trước người bán, đầu tư dài hạn, phải thu khác, cho "
                           "vay tăng 201 tỷ, bằng 125,6% số tiền đó (đầu tư dài hạn +229 tỷ, trả trước người bán −28,4 tỷ)")
    assert "50%" in s["rule"] and "5%" in s["rule"]
    assert "issue_cash_outflow" in report_quality(rec, "Thiết bị y tế")["steps"][0]["ids"]
    land = {x["id"]: x for x in report_quality(rec, "Bất động sản")["signs"]}["issue_cash_outflow"]
    assert land["flag"] is True and land["detail"].endswith(". Bất động sản: trả trước mua đất, góp vốn dự án là việc thường; đọc thuyết minh xem "
                                                            "trả trước cho ai, cho dự án nào")


def test_the_issue_cash_sign_stays_off_without_a_sizeable_issue_or_with_the_cash_kept():
    kept = {"annual": {"2024": issue_year(1000), "2025": issue_year(1200, 200, prepay_suppliers=90)}}  # 45% of the issue
    s = {x["id"]: x for x in report_quality(kept, None)["signs"]}["issue_cash_outflow"]
    assert s["flag"] is False and s["detail"].startswith("Năm 2025: tiền thu phát hành ")
    small = {"annual": {"2024": issue_year(1000), "2025": issue_year(1200, 40, prepay_suppliers=40)}}  # 4% of opening assets
    s = {x["id"]: x for x in report_quality(small, None)["signs"]}["issue_cash_outflow"]
    assert s["flag"] is False and "dưới 5% tổng tài sản đầu năm" in s["detail"]
    none = {"annual": {"2024": issue_year(1000), "2025": issue_year(1200)}}
    s = {x["id"]: x for x in report_quality(none, None)["signs"]}["issue_cash_outflow"]
    assert s["flag"] is False and s["detail"] == "Năm 2025: không có tiền thu từ phát hành cổ phiếu"
    missing = {"annual": {"2025": issue_year(1200, 200)}}
    s = {x["id"]: x for x in report_quality(missing, None)["signs"]}["issue_cash_outflow"]
    assert s["flag"] is None and s["detail"] == "Thiếu tổng tài sản năm 2024 hoặc tiền thu phát hành năm 2025 (có sau lần cập nhật báo cáo tới)"


def shift_year(total_assets, **lines):
    row = {"profit": "1", "total_assets": str(total_assets)}
    for k in ("ar_customers", "prepay_suppliers", "lt_investments", "cip", "other_receivables_lt", "lt_loans_receivable"):
        row[k] = str(lines.get(k, 0))
    return row


def test_receivables_and_prepayments_shifting_into_long_term_assets_owner_13_12_2026():
    """Dồn tích dịch chuyển (Behind the Numbers buổi 3, SRA 2019 on VNDirect): customer receivables and prepayments to suppliers down from
    5% of total assets while long-term investments, construction in progress, long-term other receivables and loans rose at least as much."""
    rec = {"annual": {"2018": shift_year(174_719_000_000, ar_customers=52_985_000_000, prepay_suppliers=38_429_000_000, cip=14_800_000_000),
                      "2019": shift_year(377_459_000_000, ar_customers=46_169_000_000, prepay_suppliers=10_030_000_000,
                                         lt_investments=229_291_000_000)}}
    s = {x["id"]: x for x in report_quality(rec, "Thiết bị y tế")["signs"]}["accrual_shift"]
    assert s["flag"] is True and s["label"] == "Dồn tích dịch chuyển sang tài sản dài hạn"
    assert s["detail"] == ("Năm 2019: phải thu khách hàng và trả trước người bán giảm 35,2 tỷ (9,3% tổng tài sản); đầu tư dài hạn, XDCB dở dang, "
                           "phải thu khác dài hạn, cho vay dài hạn tăng 214 tỷ (đầu tư dài hạn +229 tỷ, XDCB dở dang −14,8 tỷ)")
    assert "5%" in s["rule"]
    assert "accrual_shift" in report_quality(rec, "Thiết bị y tế")["steps"][3]["ids"]


def test_the_accrual_shift_sign_stays_off_when_receivables_grow_or_little_moves_on():
    up = {"annual": {"2024": shift_year(1000, ar_customers=100), "2025": shift_year(1000, ar_customers=200, lt_investments=300)}}
    s = {x["id"]: x for x in report_quality(up, None)["signs"]}["accrual_shift"]
    assert s["flag"] is False and s["detail"] == "Năm 2025: phải thu khách hàng và trả trước người bán không giảm (tăng 0,0 tỷ)"
    half = {"annual": {"2024": shift_year(1000, ar_customers=200), "2025": shift_year(1000, ar_customers=100, cip=60)}}  # 10% down, 6% up
    assert {x["id"]: x for x in report_quality(half, None)["signs"]}["accrual_shift"]["flag"] is False
    small = {"annual": {"2024": shift_year(1000, ar_customers=140), "2025": shift_year(1000, ar_customers=100, cip=60)}}  # 4% down
    assert {x["id"]: x for x in report_quality(small, None)["signs"]}["accrual_shift"]["flag"] is False
    alone = {"annual": {"2025": shift_year(1000)}}
    s = {x["id"]: x for x in report_quality(alone, None)["signs"]}["accrual_shift"]
    assert s["flag"] is None and s["detail"] == ("Thiếu phải thu khách hàng, trả trước người bán năm 2024–2025 hoặc tổng tài sản năm 2025 "
                                                 "(có sau lần cập nhật báo cáo tới)")


def test_the_m_score_over_five_years_with_what_pushed_it_owner_13_12_2026():
    """M-Score theo 5 năm (Behind the Numbers buổi 3, mục 4.3): each year's score and the index that pushed it up most."""
    calm, hot = JVC["2024"], JVC["2025"]
    once = _bn_years({"2020": calm, "2021": calm, "2022": calm, "2023": calm, "2024": calm, "2025": hot})
    s = sign(report_quality(once, "Y tế"), "m_score")
    assert s["detail"].endswith(". 5 năm: 2021: −2,70 · 2022: −2,70 · 2023: −2,70 · 2024: −2,70 · 2025: −1,46 (vượt, SGI); 1 trong 5 năm vượt −1,78")


def test_the_m_score_years_sign_says_which_years_could_not_be_scored():
    short = _bn_years({"2024": JVC["2024"], "2025": JVC["2025"]})
    s = sign(report_quality(short, "Y tế"), "m_score")
    assert s["flag"] is None and s["value"] == "-1.46"  # one year over, four unread: could still be two
    assert "5 năm: 2021: không tính được (thiếu số liệu) · 2022: không tính được (thiếu số liệu) · 2023: không tính được" in s["detail"]
    assert s["detail"].endswith("2025: −1,46 (vượt, SGI); 1 trong 1 năm tính được vượt −1,78, 4 năm không tính được")


def test_a_negative_depreciation_year_leaves_the_m_score_unevaluated_owner_13_12_2026():
    """KDH on VNDirect: depreciation −254,9 tỷ in 2022 and −4,5 tỷ in 2023 on the cash flow statement while accumulated depreciation kept
    rising about 9–10 tỷ a year: a source error that made DEPI 14,38. The absolute value is no depreciation, so the year is not scored."""
    bad = {y: dict(row) for y, row in JVC.items()}
    bad["2024"]["depreciation"] = "-254.9"
    s = sign(report_quality(_bn_years(bad), "Y tế"), "m_score")
    assert s["flag"] is None and s["detail"].startswith("Năm 2024: khấu hao trên lưu chuyển tiền tệ âm (−255 tỷ), không tính được M-Score; khấu "
                                                        "hao không thể âm, thường là lỗi nguồn. 5 năm: ")
    assert "value" not in s and "2025: không tính được (khấu hao âm)" in s["detail"]
    worse = {y: dict(row) for y, row in JVC.items()}
    worse["2025"]["depreciation"] = "-4.5"
    s = sign(report_quality(_bn_years(worse), "Y tế"), "m_score")
    assert s["flag"] is None and s["detail"].startswith("Năm 2025: khấu hao trên lưu chuyển tiền tệ âm (−4,5 tỷ)")


def divest_quarters(version: int = 18, **override) -> dict:
    """KDH Q4/2025–Q3/2026 in VNDirect's figures (tỷ): the deconsolidation of Bình Trưng Mới in Q2/2026, the An Lập acquisition in Q1."""
    keys = ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")
    lines = {"invest_gain": (-11.7, -292.3, -906.2, -135.8), "associates": (0, 0, 0, 132.7), "equity_back": (0, 0, -562.5, 0),
             "asset_sale_cash": (0, 0, 0, 0), "interest_received": (12.7, 7.2, 9.7, 3.3), "pbt": (983.5, 355.7, 802.1, 189.0), **override}
    quarters = {k: {name: str(Decimal(str(v)) * 10**9) for name, values in lines.items() for name, v in [(name, values[i])]}
                for i, k in enumerate(keys)}
    quarters["2025-Q3"] = {"pbt": str(653 * 10**9)}  # an older quarter without the new lines
    return {"symbol": "AAA", "lines_version": version, "quarters": quarters}


def test_investment_gain_without_cash_over_the_last_four_quarters_owner_13_12_2026():
    """KDH: 874,7 tỷ recycled from retained earnings on losing control of Bình Trưng Mới, cash from the sale negative after its cash left."""
    sign = q4("divest_gain_no_cash", quarters=divest_quarters())
    assert sign["flag"] is True and sign["label"] == "Lãi đầu tư không về tiền"
    assert sign["detail"] == ("Q4/2025–Q3/2026: lãi từ hoạt động đầu tư trên lưu chuyển tiền tệ 1.346 tỷ, trừ lãi công ty liên kết 133 tỷ "
                              "còn 1.213 tỷ (52,1% lợi nhuận trước thuế 2.330 tỷ); tiền thu về từ đầu tư −530 tỷ (thu hồi góp vốn −563 tỷ, "
                              "thanh lý tài sản 0 tỷ, lãi và cổ tức nhận 32,9 tỷ). Quý lớn nhất Q2/2026: 906 tỷ")
    assert "20%" in sign["rule"] and "50%" in sign["rule"] and "mất quyền kiểm soát" in sign["rule"]


def test_investment_gain_with_cash_small_or_unreadable():
    cashed = q4("divest_gain_no_cash", quarters=divest_quarters(equity_back=(0, 0, 1500, 0)))
    assert cashed["flag"] is False
    small = q4("divest_gain_no_cash", quarters=divest_quarters(invest_gain=(-1, -2, -3, -4)))
    assert small["flag"] is False
    losing = q4("divest_gain_no_cash", quarters=divest_quarters(pbt=(-500, -100, 10, 5)))
    assert losing["flag"] is None and losing["detail"] == "Q4/2025–Q3/2026: lợi nhuận trước thuế 4 quý không dương (−585 tỷ)"
    gap = divest_quarters()
    del gap["quarters"]["2026-Q1"]["equity_back"]
    missing = q4("divest_gain_no_cash", quarters=gap)
    assert missing["flag"] is None and missing["detail"] == "Thiếu tiền thu hồi góp vốn Q1/2026"
    pending = q4("divest_gain_no_cash", quarters=divest_quarters(version=17))
    assert pending["flag"] is None and pending["detail"] == "Chưa đồng bộ dòng lãi từ hoạt động đầu tư (có sau lượt 20:00 lấy lại lịch sử của mã)"
    assert q4("divest_gain_no_cash", quarters={"symbol": "AAA", "lines_version": 18, "quarters": {}})["flag"] is None


def test_investment_lines_are_kept_for_the_divestment_gain():
    """13/12/2026 (Lãi đầu tư không về tiền): 31110 Lãi, lỗ từ hoạt động đầu tư, 32600 Tiền thu hồi đầu tư góp vốn vào đơn vị khác, 32200 Tiền
    thu từ thanh lý, nhượng bán TSCĐ và các tài sản dài hạn khác; names checked in v4/financial_models the same day."""
    from investment_agent.market.statements import LINES, LINES_VERSION
    assert (LINES[(3, 31110)], LINES[(3, 32600)], LINES[(3, 32200)]) == ("invest_gain", "equity_back", "asset_sale_cash") and LINES_VERSION >= 18


def bath_years(**override) -> dict:
    """HNG 2020–2025 in VNDirect's figures (tỷ): lợi nhuận khác, tổng tài sản, lợi nhuận trước thuế; THACO wrote off 2.400 tỷ of orchard
    conversion costs in 2022 (Behind the Numbers buổi 4)."""
    lines = {"other_profit": {2020: -56, 2021: -124, 2022: -2258, 2023: -50, 2024: -598, 2025: -786},
             "total_assets": {2020: 24670, 2021: 14017, 2022: 12670, 2023: 14096, 2024: 16695, 2025: 19678},
             "pbt": {2020: 48, 2021: -1299, 2022: -3566, 2023: -1110, 2024: -1282, 2025: -980}}
    for name, values in override.items():
        lines[name] = {**lines[name], **values}
    years = {}
    for name, values in lines.items():
        for y, v in values.items():
            if v is not None:
                years.setdefault(str(y), {})[name] = str(Decimal(str(v)) * 10**9)
    return {"symbol": "AAA", "lines_version": 18, "quarters": {}, "years": years}


def test_a_big_bath_year_in_the_last_five_owner_13_12_2026():
    """Lợi nhuận khác lost at least 5% of the previous year-end's total assets (owner, 13/12/2026), loss or not that year."""
    sign = q4("big_bath", quarters=bath_years())
    assert sign["flag"] is True and sign["label"] == "Năm gột rửa (Take a Big Bath)"
    assert sign["detail"] == ("Năm 2022: lợi nhuận khác −2.258 tỷ, bằng 16,1% tổng tài sản cuối 2021 (14.017 tỷ); lợi nhuận trước thuế năm đó "
                              "−3.566 tỷ. Lợi nhuận trước thuế các năm sau: 2023 −1.110 tỷ · 2024 −1.282 tỷ · 2025 −980 tỷ")
    assert "5%" in sign["rule"] and "thuyết minh chi phí khác" in sign["rule"]
    two = q4("big_bath", quarters=bath_years(other_profit={2024: -900}, pbt={2022: 500}))
    assert two["flag"] is True and two["detail"].startswith("Năm 2022: lợi nhuận khác −2.258 tỷ, bằng 16,1% tổng tài sản cuối 2021 (14.017 tỷ); "
                                                            "lợi nhuận trước thuế năm đó 500 tỷ.")
    assert two["detail"].endswith("; cũng là năm gột rửa: 2024 (6,4%)")


def test_no_big_bath_or_unreadable():
    calm = q4("big_bath", quarters=bath_years(other_profit={2022: -500}))
    assert calm["flag"] is False and calm["detail"] == "2021–2025: lỗ khác lớn nhất năm 2025, bằng 4,7% tổng tài sản cuối năm trước"
    gains = q4("big_bath", quarters=bath_years(other_profit={y: 10 for y in range(2020, 2026)}))
    assert gains["flag"] is False and gains["detail"] == "2021–2025: không năm nào lỗ khác"
    gap = q4("big_bath", quarters=bath_years(other_profit={2022: -500, 2023: None}))
    assert gap["flag"] is None and gap["detail"] == "Thiếu lợi nhuận khác năm 2023"
    old = q4("big_bath", quarters=bath_years(other_profit={2022: -500}, total_assets={2020: None}))
    assert old["flag"] is None and old["detail"] == "Thiếu tổng tài sản cuối năm 2020"
    assert q4("big_bath", quarters={"symbol": "AAA", "quarters": {}, "years": {}})["flag"] is None
    assert report_quality(STRONG, "Ngân hàng", quarters=bath_years())["signs"] is not None
    assert all(s["id"] != "big_bath" for s in report_quality(STRONG, "Ngân hàng", quarters=bath_years())["signs"])


def test_big_bath_sits_in_the_narrowing_step():
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["big_bath"] == 2
BANK_RATIOS = {"kind": "bank", "quarters": {"2021-12-31": {"ROAA_TR_AVG4Q": "0.02"}}}


def _bank_groups(bad: tuple[int, int, int], loans: int) -> dict:
    """One quarter of Vietcap's notes (tỷ → đồng), groups 3–5 as given and group 1 taking the rest, adding up to the loans."""
    g3, g4, g5 = bad
    tn = 10**9
    return {"loans": str(loans * tn), "group1": str((loans - sum(bad) - 1000) * tn), "group2": str(1000 * tn),
            "group3": str(g3 * tn), "group4": str(g4 * tn), "group5": str(g5 * tn)}


def cookie_case(reserve_now=25740, bad_now=(1000, 710, 4411), reserve_ago=19243, bad_ago=(500, 320, 4410), pbt=(6000, 7000, 7000, 7486),
                entered=None):
    """VCB Q4/2020 → Q4/2021 in VNDirect's and Vietcap's figures (tỷ): reserve 19.243 → 25.740, groups 3–5 5.230 → 6.121, profit
    before tax 27.486 for the year (Behind the Numbers buổi 4)."""
    tn = 10**9
    quarters = {"2020-Q4": {"loan_reserve": str(-reserve_ago * tn)}}
    for i, p in enumerate(pbt, 1):
        if p is not None:
            quarters.setdefault(f"2021-Q{i}", {})["pbt"] = str(p * tn)
    if reserve_now is not None:
        quarters.setdefault("2021-Q4", {})["loan_reserve"] = str(-reserve_now * tn)
    notes = {"2021-12-31": _bank_groups(bad_now, 960750)}
    if bad_ago is not None:
        notes["2020-12-31"] = _bank_groups(bad_ago, 839788)
    statements = {"symbol": "AAA", "quarters": quarters, "years": {}}
    signs = report_quality({}, "Ngân hàng", ratios=BANK_RATIOS, bank=bank_ratio_rows(entered or {}, notes), statements=statements)["signs"]
    return next((s for s in signs if s["id"] == "cookie_jar"), None)


def test_cookie_jar_filled_vcb_2021_owner_13_12_2026():
    """Reserve beyond bad loans grew by 20% or more of the four quarters' profit before tax (owner, 13/12/2026)."""
    sign = cookie_case()
    assert sign["flag"] is True and sign["label"] == "Hộp bánh dự phòng (Cookie Jar)"
    assert sign["detail"] == ("Q4/2021 so với Q4/2020: dự phòng cho vay 25.740 tỷ, nợ xấu nhóm 3–5 6.121 tỷ (Vietcap), bao phủ 420,5%; phần "
                              "dự phòng vượt nợ xấu 19.619 tỷ so với 14.013 tỷ, tăng 5.606 tỷ, bằng 20,4% lợi nhuận trước thuế 4 quý "
                              "27.486 tỷ: nạp hộp, lợi nhuận được cất đi")
    assert "20%" in sign["rule"] and "xóa nợ" in sign["rule"]


def test_cookie_jar_drawn_and_no_jar_to_draw():
    drawn = cookie_case(reserve_now=20000, bad_now=(2000, 1000, 6714), reserve_ago=31183, bad_ago=(2000, 1672, 10292))
    assert drawn["flag"] is True and drawn["detail"].endswith(
        "phần dự phòng vượt nợ xấu 10.286 tỷ so với 17.219 tỷ, giảm 6.933 tỷ, bằng 25,2% lợi nhuận trước thuế 4 quý 27.486 tỷ: rút hộp, "
        "lợi nhuận được đỡ bằng dự phòng đã cất")
    thin = cookie_case(reserve_now=10000, bad_now=(5000, 5000, 10000), reserve_ago=15000, bad_ago=(4000, 4000, 8000))
    assert thin["flag"] is False and thin["detail"].endswith(
        "giảm 9.000 tỷ, bằng 32,7% lợi nhuận trước thuế 4 quý 27.486 tỷ; đầu kỳ dự phòng chưa vượt nợ xấu nên không có hộp để rút")
    small = cookie_case(reserve_now=21000)
    assert small["flag"] is False and "tăng 866 tỷ, bằng 3,2%" in small["detail"]


def test_cookie_jar_unreadable():
    assert cookie_case(bad_ago=None)["detail"] == "Thiếu nợ xấu nhóm 3–5 Q4/2020 (thuyết minh Vietcap hoặc số nhập tay)"
    assert cookie_case(bad_ago=None)["flag"] is None
    gap = cookie_case(pbt=(6000, None, 7000, 7486))
    assert gap["flag"] is None and gap["detail"] == "Thiếu lợi nhuận trước thuế Q2/2021"
    losing = cookie_case(pbt=(-9000, 1000, 1000, 1000))
    assert losing["flag"] is None and losing["detail"] == "Q1/2021–Q4/2021: lợi nhuận trước thuế 4 quý không dương (−6.000 tỷ)"
    none = cookie_case(reserve_now=None)
    assert none["flag"] is None and none["detail"] == "Thiếu dự phòng cho vay và nợ xấu nhóm 3–5 Q4/2019 (thuyết minh Vietcap hoặc số nhập tay)"
    nothing = report_quality({}, "Ngân hàng", ratios=BANK_RATIOS, bank=None, statements={"quarters": {}})["signs"]
    assert next(s for s in nothing if s["id"] == "cookie_jar")["detail"] == "Chưa có quý nào có cả dự phòng cho vay và nợ xấu nhóm 3–5"


def test_cookie_jar_reads_the_owners_entered_groups_first():
    entered = {"2021-Q4": {"group1": "950000", "group2": "1000", "group3": "1000", "group4": "710", "group5": "4411"}}
    sign = cookie_case(bad_now=(1, 1, 1), entered=entered)
    assert sign["flag"] is True and "nợ xấu nhóm 3–5 6.121 tỷ (số nhập tay)" in sign["detail"]


def test_cookie_jar_sits_in_the_narrowing_step():
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["cookie_jar"] == 2


def unpaid_years(version: int = 19, **override) -> dict:
    """HAG 2021–2025 in VNDirect's figures (tỷ): chi phí lãi vay, tiền lãi vay đã trả (negative), chi phí phải trả, nợ vay (Behind the
    Numbers buổi 4: lãi vay phải trả tích tụ 3.452 tỷ at the end of 2021)."""
    lines = {"interest": {2021: 972, 2022: 793, 2023: -271, 2024: 716, 2025: 742},
             "interest_paid": {2021: -66, 2022: -63, 2023: -436, 2024: -294, 2025: -1014},
             "accrued_st": {2021: 3089, 2022: 3858, 2023: 3382, 2024: 4005, 2025: 2283},
             "accrued_lt": {2021: 654, 2022: 490, 2023: 331, 2024: 170, 2025: 36},
             "st_debt": {2021: 2510, 2022: 4000, 2023: 4529, 2024: 5748, 2025: 6472},
             "lt_debt": {2021: 5777, 2022: 4165, 2023: 3340, 2024: 1217, 2025: 1430}}
    for name, values in override.items():
        lines[name] = {**lines[name], **values}
    years = {}
    for name, values in lines.items():
        for y, v in values.items():
            if v is not None:
                years.setdefault(str(y), {})[name] = str(Decimal(str(v)) * 10**9)
    return {"symbol": "AAA", "lines_version": version, "quarters": {}, "years": years}


def test_interest_booked_but_not_paid_owner_14_12_2026():
    """Tiền lãi vay đã trả under 50% of chi phí lãi vay (owner, 14/12/2026), in a year of at least 10 tỷ of interest, within five years."""
    sign = q4("interest_unpaid", quarters=unpaid_years())
    assert sign["flag"] is True and sign["label"] == "Lãi vay ghi nhận mà không trả"
    assert sign["detail"] == ("Năm 2021: chi phí lãi vay 972 tỷ, tiền lãi vay đã trả 66 tỷ (6,8%); cuối năm chi phí phải trả ngắn hạn 3.089 tỷ, "
                              "dài hạn 654 tỷ; nợ vay 8.287 tỷ; cũng bật: 2022 (7,9%), 2024 (41,1%)")
    assert "50%" in sign["rule"] and "10 tỷ" in sign["rule"] and "thuyết minh" in sign["rule"]


def test_interest_paid_or_unreadable():
    paid = q4("interest_unpaid", quarters=unpaid_years(interest_paid={2021: -900, 2022: -700, 2024: -700}))
    assert paid["flag"] is False and paid["detail"] == "2021–2025: tỷ lệ trả lãi thấp nhất năm 2022, 88,3%"
    small = q4("interest_unpaid", quarters=unpaid_years(interest={2021: 9, 2022: 5, 2023: 1, 2024: 2, 2025: 3}))
    assert small["flag"] is False and small["detail"] == "2021–2025: không năm nào chi phí lãi vay từ 10 tỷ"
    gap = q4("interest_unpaid", quarters=unpaid_years(interest_paid={2021: -900, 2022: None, 2024: -700}))
    assert gap["flag"] is None and gap["detail"] == "Thiếu tiền lãi vay đã trả năm 2022"
    pending = q4("interest_unpaid", quarters=unpaid_years(version=18))
    assert pending["flag"] is None and pending["detail"] == "Chưa đồng bộ dòng tiền lãi vay đã trả (có sau lượt 20:00 lấy lại lịch sử của mã)"
    assert q4("interest_unpaid", quarters={"symbol": "AAA", "lines_version": 19, "quarters": {}, "years": {}})["flag"] is None
    assert all(s["id"] != "interest_unpaid" for s in report_quality(STRONG, "Ngân hàng", quarters=unpaid_years())["signs"])


def test_interest_unpaid_sits_in_the_motive_step():
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["interest_unpaid"] == 1


def other_income_quarters(version: int = 20, **override) -> dict:
    """KDH Q4/2025–Q3/2026 in VNDirect's figures (tỷ): thu nhập khác (21900) with the An Lập bargain purchase in Q1 and the contract
    termination compensation in Q3, chi phí khác (22900), lợi nhuận khác (23900), lợi nhuận trước thuế."""
    keys = ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")
    lines = {"other_income": (30.563773, 290.522347, 12.249325, 141.432614), "other_expense": (4.740763, 11.382928, 35.079283, 14.800513),
             "other_profit": (25.82301, 279.139419, -22.829958, 126.632101), "pbt": (983.473798, 355.653178, 802.095106, 189.048866),
             **override}
    quarters = {k: {name: str(Decimal(str(values[i])) * 10**9) for name, values in lines.items() if values[i] is not None}
                for i, k in enumerate(keys)}
    quarters["2025-Q3"] = {"pbt": str(653 * 10**9)}  # an older quarter without the new lines
    return {"symbol": "AAA", "lines_version": version, "quarters": quarters}


def test_other_income_large_over_four_quarters_owner_14_12_2026():
    """Thu nhập khác of the last four quarters, from 10 tỷ, at least 20% of lợi nhuận trước thuế (owner, 14/12/2026)."""
    sign = q4("other_income_large", quarters=other_income_quarters())
    assert sign["flag"] is True and sign["label"] == "Thu nhập khác bất thường lớn"
    assert sign["detail"] == ("Q4/2025–Q3/2026: thu nhập khác 475 tỷ, bằng 20,4% lợi nhuận trước thuế 2.330 tỷ; chi phí khác 66,0 tỷ, "
                              "lợi nhuận khác 409 tỷ. Quý lớn nhất Q1/2026: thu nhập khác 291 tỷ (81,7% lợi nhuận trước thuế quý)")
    assert "20%" in sign["rule"] and "10 tỷ" in sign["rule"] and "thuyết minh thu nhập và chi phí khác" in sign["rule"]


def test_other_income_small_or_unreadable():
    calm = q4("other_income_large", quarters=other_income_quarters(other_income=(30, 100, 12, 141)))
    assert calm["flag"] is False and calm["detail"].startswith("Q4/2025–Q3/2026: thu nhập khác 283 tỷ, bằng 12,1% lợi nhuận trước thuế")
    tiny = q4("other_income_large", quarters=other_income_quarters(other_income=(1, 2, 3, 3), pbt=(10, 10, 10, 10)))
    assert tiny["flag"] is False and tiny["detail"] == "Q4/2025–Q3/2026: thu nhập khác 9 tỷ, dưới 10 tỷ"
    loss = q4("other_income_large", quarters=other_income_quarters(pbt=(-500, -10, -20, -30)))
    assert loss["flag"] is None and loss["detail"] == "Q4/2025–Q3/2026: lợi nhuận trước thuế 4 quý không dương (−560 tỷ)"
    gap = q4("other_income_large", quarters=other_income_quarters(other_income=(30, None, 12, 141)))
    assert gap["flag"] is None and gap["detail"] == "Thiếu thu nhập khác Q1/2026"
    pending = q4("other_income_large", quarters=other_income_quarters(version=19))
    assert pending["flag"] is None and pending["detail"] == "Chưa đồng bộ dòng thu nhập khác (có sau lượt 20:00 lấy lại lịch sử của mã)"
    assert all(s["id"] != "other_income_large" for s in report_quality(STRONG, "Ngân hàng", quarters=other_income_quarters())["signs"])


def test_other_income_sits_in_the_accrual_step():
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["other_income_large"] == 3


def test_statements_keep_other_income_and_expense():
    from investment_agent.market.statements import LINES, LINES_VERSION
    assert LINES[(2, 21900)] == "other_income" and LINES[(2, 22900)] == "other_expense" and LINES_VERSION >= 20


def capitalised_years(version: int = 19, **override) -> dict:
    """A developer's years in tỷ, shaped like KDH 2023–2025 (chi phí lãi vay 0 while tiền lãi vay đã trả 740–818 tỷ): interest
    capitalised into inventory and construction in progress."""
    lines = {"interest": {2021: 16, 2022: 9, 2023: 0, 2024: 0, 2025: 0},
             "interest_paid": {2021: -200, 2022: -300, 2023: -740, 2024: -745, 2025: -818},
             "pbt": {2021: 1540, 2022: 1411, 2023: 1069, 2024: 1051, 2025: 2039},
             "inventory": {2024: 22178}, "cip": {2024: 1028}}
    for name, values in override.items():
        lines[name] = {**lines.get(name, {}), **values}
    years = {}
    for name, values in lines.items():
        for y, v in values.items():
            if v is not None:
                years.setdefault(str(y), {})[name] = str(Decimal(str(v)) * 10**9)
    return {"symbol": "AAA", "lines_version": version, "quarters": {}, "years": years}


def test_interest_capitalised_owner_14_12_2026():
    """Tiền lãi vay đã trả less chi phí lãi vay, from 10 tỷ, at least 50% of lợi nhuận trước thuế (owner, 14/12/2026), within five years."""
    sign = q4("interest_capitalised", quarters=capitalised_years())
    assert sign["flag"] is True and sign["label"] == "Lãi vay vốn hoá lớn"
    assert sign["detail"] == ("Năm 2024: tiền lãi vay đã trả 745 tỷ, chi phí lãi vay 0 tỷ; phần chênh lệch (ước tính vốn hoá) 745 tỷ, bằng 70,9% "
                              "lợi nhuận trước thuế 1.051 tỷ; cuối năm hàng tồn kho 22.178 tỷ, XDCB dở dang 1.028 tỷ; cũng bật: 2023 (69,2%)")
    assert "50%" in sign["rule"] and "10 tỷ" in sign["rule"] and "vốn hoá" in sign["rule"] and "thuyết minh" in sign["rule"]


def test_interest_capitalised_in_a_losing_year():
    sign = q4("interest_capitalised", quarters=capitalised_years(pbt={2022: -50}))
    assert sign["flag"] is True
    assert sign["detail"].startswith("Năm 2022: tiền lãi vay đã trả 300 tỷ, chi phí lãi vay 9 tỷ; phần chênh lệch (ước tính vốn hoá) 291 tỷ, "
                                     "lợi nhuận trước thuế −50 tỷ (lỗ); ")
    assert sign["detail"].endswith("cũng bật: 2023 (69,2%), 2024 (70,9%)")


def test_interest_capitalised_calm_or_unreadable():
    calm = q4("interest_capitalised", quarters=capitalised_years(interest_paid={2023: -300, 2024: -400}))
    assert calm["flag"] is False and calm["detail"] == "2021–2025: phần chênh lệch lớn nhất năm 2025, 40,1% lợi nhuận trước thuế"
    expensed = capitalised_years(interest={2021: 200, 2022: 300, 2023: 740, 2024: 745, 2025: 818})
    none = q4("interest_capitalised", quarters=expensed)
    assert none["flag"] is False and none["detail"] == "2021–2025: không năm nào tiền lãi vay đã trả vượt chi phí lãi vay từ 10 tỷ"
    gap = q4("interest_capitalised", quarters=capitalised_years(interest_paid={2023: -300, 2024: -400}, pbt={2022: None}))
    assert gap["flag"] is None and gap["detail"] == "Thiếu lợi nhuận trước thuế năm 2022"
    pending = q4("interest_capitalised", quarters=capitalised_years(version=18))
    assert pending["flag"] is None and pending["detail"] == "Chưa đồng bộ dòng tiền lãi vay đã trả (có sau lượt 20:00 lấy lại lịch sử của mã)"
    assert q4("interest_capitalised", quarters={"symbol": "AAA", "lines_version": 19, "quarters": {}, "years": {}})["flag"] is None
    assert all(s["id"] != "interest_capitalised" for s in report_quality(STRONG, "Ngân hàng", quarters=capitalised_years())["signs"])


def test_interest_capitalised_sits_in_the_asset_step():
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["interest_capitalised"] == 4


SEC_RATIOS = {"kind": "securities", "quarters": _quarters({"ROAA_TR_AVG4Q": 0.03}, {"ROAA_TR_AVG4Q": 0.02})}


def reval_years(version: int = 5, **override) -> dict:
    """A securities firm's years in tỷ (statements-financial): lợi nhuận trước thuế, FVTPL gains and losses with their revaluation lines, AFS
    revaluation in other comprehensive income. Losses written negative in 2023 (the block's total negative too)."""
    lines = {"pbt": {2022: 400, 2023: 500, 2024: 600, 2025: 800},
             "fvtpl_gain": {2022: 900, 2023: 1000, 2024: 1200, 2025: 1500},
             "fvtpl_reval_up": {2022: 100, 2023: 300, 2024: 150, 2025: 520},
             "fvtpl_loss": {2022: 500, 2023: -400, 2024: 600, 2025: 700},
             "fvtpl_reval_down": {2022: 80, 2023: -50, 2024: 100, 2025: 60},
             "afs_oci": {2022: 10, 2023: -20, 2024: -90, 2025: 5}}
    for name, values in override.items():
        lines[name] = {**lines[name], **values}
    years = {}
    for name, values in lines.items():
        for y, v in values.items():
            if v is not None:
                years.setdefault(str(y), {})[name] = str(Decimal(str(v)) * 10**9)
    return {"symbol": "AAA", "kind": "securities", "lines_version": version, "quarters": {}, "years": years}


def sec_sign(id_, st):
    return next((s for s in report_quality({}, "Dịch vụ tài chính", ratios=SEC_RATIOS, statements=st)["signs"] if s["id"] == id_), None)


def test_revaluation_gains_make_most_of_a_securities_firm_s_profit_owner_14_12_2026():
    """Net unrealised FVTPL revaluation at least 50% of profit before tax (owner, 14/12/2026) in a year of the last four."""
    s = sec_sign("fvtpl_reval_profit", reval_years())
    assert s["flag"] is True and s["label"] == "Lãi đánh giá lại chiếm phần lớn lợi nhuận"
    assert s["detail"] == ("Năm 2025: lãi đánh giá lại FVTPL ròng 460 tỷ (tăng 520 tỷ, giảm 60 tỷ), bằng 57,5% lợi nhuận trước thuế 800 tỷ; "
                           "cũng bật: 2023 (50,0%)")
    assert "50%" in s["rule"] and "chưa thực hiện" in s["rule"]
    calm = sec_sign("fvtpl_reval_profit", reval_years(fvtpl_reval_up={2023: 150, 2025: 300}))
    assert calm["flag"] is False and calm["detail"] == "2022–2025: cao nhất năm 2025, 30,0% lợi nhuận trước thuế"
    losing = sec_sign("fvtpl_reval_profit", reval_years(pbt={2022: -1, 2023: -1, 2024: -1, 2025: -1}))
    assert losing["flag"] is False and losing["detail"] == "2022–2025: không năm nào lợi nhuận trước thuế dương"


def test_fvtpl_gains_beside_afs_losses_owner_14_12_2026():
    """FVTPL revaluation gains in profit while AFS revaluation loses at least 10% of profit before tax below the line (owner, 14/12/2026)."""
    s = sec_sign("afs_hidden_loss", reval_years())
    assert s["flag"] is True and s["label"] == "Lãi FVTPL, lỗ nằm ở AFS"
    assert s["detail"] == ("Năm 2024: lãi đánh giá lại FVTPL ròng 50 tỷ vào lợi nhuận, lỗ đánh giá lại AFS 90 tỷ vào thu nhập toàn diện khác "
                           "(15,0% lợi nhuận trước thuế 600 tỷ)")
    assert "10%" in s["rule"] and "dưới đường" in s["rule"]
    calm = sec_sign("afs_hidden_loss", reval_years(afs_oci={2024: -30}))
    assert calm["flag"] is False and calm["detail"] == "2022–2025: không năm nào vừa lãi đánh giá lại FVTPL vừa lỗ AFS từ 10% lợi nhuận trước thuế"


def test_revaluation_signs_unreadable_or_not_for_others():
    gap = sec_sign("fvtpl_reval_profit", reval_years(fvtpl_loss={2024: None}))
    assert gap["flag"] is True  # 2025 still lights
    gap = sec_sign("fvtpl_reval_profit", reval_years(fvtpl_loss={2024: None}, fvtpl_reval_up={2023: 200, 2025: 300}))
    assert gap["flag"] is None and gap["detail"] == "Thiếu lỗ FVTPL năm 2024"
    gap = sec_sign("afs_hidden_loss", reval_years(afs_oci={2024: None}))
    assert gap["flag"] is None and gap["detail"] == "Thiếu đánh giá lại AFS năm 2024"
    for id_ in ("fvtpl_reval_profit", "afs_hidden_loss"):
        pending = sec_sign(id_, reval_years(version=4))
        assert pending["flag"] is None and pending["detail"] == "Chưa đồng bộ dòng đánh giá lại FVTPL, AFS (có sau lượt 20:00 lấy lại lịch sử của mã)"
        assert sec_sign(id_, {"symbol": "AAA", "kind": "securities", "lines_version": 5, "quarters": {}, "years": {}})["flag"] is None
        bank = report_quality({}, "Ngân hàng", ratios=BANK_RATIOS, statements=reval_years())["signs"]
        assert all(x["id"] != id_ for x in bank)
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["fvtpl_reval_profit"] == 3 and STEP_OF["afs_hidden_loss"] == 3


def dress_quarters(**override) -> dict:
    """Quarters in tỷ: borrowings (short + long) dipping at each Q4 and back in Q1, cash and total assets (Repo 105, tiền mặt ảo: Behind the
    Numbers buổi 4). 2023-Q4 dips 33,3% under the lower of Q3 and the next Q1; 2025-Q4 dips 27,3%."""
    st = {"2021-Q3": 500, "2021-Q4": 480, "2022-Q1": 500, "2022-Q3": 500, "2022-Q4": 450, "2023-Q1": 500, "2023-Q3": 600, "2023-Q4": 300,
          "2024-Q1": 500, "2024-Q3": 500, "2024-Q4": 490, "2025-Q1": 500, "2025-Q3": 500, "2025-Q4": 300, "2026-Q1": 450}
    lines = {"st_debt": st, "lt_debt": {k: 100 for k in st}, "cash": {k: 50 for k in st} | {"2023-Q4": 250},
             "total_assets": {k: 2000 for k in st}}
    for name, values in override.items():
        lines[name] = {**lines[name], **values}
    quarters = {}
    for name, values in lines.items():
        for k, v in values.items():
            if v is not None:
                quarters.setdefault(k, {})[name] = str(Decimal(str(v)) * 10**9)
    return {"symbol": "AAA", "lines_version": 19, "quarters": quarters, "years": {}}


def test_borrowings_dressed_down_at_the_year_end_owner_14_12_2026():
    """Q4 borrowings at least 25% under the lower of Q3 and the next Q1 (owner, 14/12/2026), borrowings from 5% of Q3 assets, five years."""
    sign = q4("year_end_dressing", quarters=dress_quarters())
    assert sign["flag"] is True and sign["label"] == "Số dư đẹp đúng ngày chốt năm"
    assert sign["detail"] == ("Năm 2023: nợ vay quý 3 700 tỷ, quý 4 400 tỷ, quý 1/2024 600 tỷ: quý 4 thấp hơn 33,3%; tiền quý 3 50 tỷ, quý 4 250 tỷ, "
                              "quý 1/2024 50 tỷ; cũng bật: 2025 (27,3%)")
    assert "25%" in sign["rule"] and "Repo 105" in sign["rule"]


def test_no_year_end_dressing_or_unreadable():
    calm = q4("year_end_dressing", quarters=dress_quarters(st_debt={"2023-Q4": 550, "2025-Q4": 450}))
    assert calm["flag"] is False and calm["detail"] == "2021–2025: nợ vay quý 4 thấp nhất so với quý 3 và quý 1 năm sau ở năm 2022, 8,3%"
    flat = {k: 500 for k in dress_quarters()["quarters"]}
    up = q4("year_end_dressing", quarters=dress_quarters(st_debt=flat))
    assert up["flag"] is False and up["detail"] == "2021–2025: không năm nào nợ vay quý 4 thấp hơn cả quý 3 lẫn quý 1 năm sau"
    small = q4("year_end_dressing", quarters=dress_quarters(total_assets={k: 100000 for k in dress_quarters()["quarters"]}))
    assert small["flag"] is False and small["detail"] == "2021–2025: không năm nào nợ vay quý 3 từ 5% tổng tài sản"
    gap = q4("year_end_dressing", quarters=dress_quarters(st_debt={"2023-Q4": 550, "2025-Q4": 450}, lt_debt={"2024-Q1": None}))
    assert gap["flag"] is None and gap["detail"] == "Thiếu vay dài hạn Q1/2024"
    assert q4("year_end_dressing", quarters={"symbol": "AAA", "quarters": {}, "years": {}})["flag"] is None
    assert all(s["id"] != "year_end_dressing" for s in report_quality(STRONG, "Ngân hàng", quarters=dress_quarters())["signs"])
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["year_end_dressing"] == 4


def due_quarters(**latest) -> dict:
    """Two quarters in tỷ; the latest, Q3/2026, owes 900 tỷ within 12 months against 400 tỷ of cash and 200 tỷ of short-term investments."""
    rows = {"2026-Q2": {"st_debt": 100, "cash": 500, "st_investments": 200, "total_assets": 5000},
            "2026-Q3": {"st_debt": 900, "cash": 400, "st_investments": 200, "total_assets": 6000} | latest}
    quarters = {k: {n: str(Decimal(str(v)) * 10**9) for n, v in row.items() if v is not None} for k, row in rows.items()}
    return {"symbol": "AAA", "lines_version": 20, "quarters": quarters, "years": {}}


def test_debt_due_within_a_year_large_owner_14_12_2026():
    """Short-term borrowings (with long-term debt due in 12 months) from 1,5 times cash and short-term investments (owner, 14/12/2026),
    borrowings from 5% of total assets, the latest quarter."""
    sign = q4("debt_due_large", quarters=due_quarters())
    assert sign["flag"] is True and sign["label"] == "Nợ vay đến hạn trong 12 tháng lớn"
    assert sign["detail"] == ("Q3/2026: vay ngắn hạn (gồm vay dài hạn đến hạn trả) 900 tỷ, gấp 1,50 lần tiền 400 tỷ và đầu tư ngắn hạn 200 tỷ; "
                              "bằng 15,0% tổng tài sản 6.000 tỷ; đầu tư ngắn hạn từ 2026 có thể gồm cả khoản cho vay (Thông tư 99), không chắc rút được như tiền gửi")
    assert "1,5 lần" in sign["rule"] and "5% tổng tài sản" in sign["rule"]
    dry = q4("debt_due_large", quarters=due_quarters(cash=0, st_investments=0))
    assert dry["flag"] is True and dry["detail"].startswith("Q3/2026: vay ngắn hạn (gồm vay dài hạn đến hạn trả) 900 tỷ, không có tiền")
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["debt_due_large"] == 1


def test_debt_due_calm_small_or_unreadable():
    calm = q4("debt_due_large", quarters=due_quarters(st_debt=850))
    assert calm["flag"] is False and calm["detail"].startswith("Q3/2026: vay ngắn hạn (gồm vay dài hạn đến hạn trả) 850 tỷ, gấp 1,42 lần")
    small = q4("debt_due_large", quarters=due_quarters(st_debt=250))
    assert small["flag"] is False and small["detail"] == "Q3/2026: vay ngắn hạn 250 tỷ, dưới 5% tổng tài sản 6.000 tỷ"
    gap = q4("debt_due_large", quarters=due_quarters(st_investments=None))
    assert gap["flag"] is None and gap["detail"] == "Thiếu đầu tư ngắn hạn Q3/2026"
    assert q4("debt_due_large", quarters={"symbol": "AAA", "quarters": {}, "years": {}})["flag"] is None
    assert all(s["id"] != "debt_due_large" for s in report_quality(STRONG, "Ngân hàng", quarters=due_quarters())["signs"])


HPG_2017 = {"revenue": 46161, "pbt": 9288, "interest": 479, "current_assets": 33068, "total_assets": 53022, "current_liabilities": 18519,
            "liabilities": 20624, "retained": 13397}


def z_record(years: dict, closes: dict) -> dict:
    """Stored statements in tỷ, 1.516.909.673 shares at every year end; closes in thousand đồng by year."""
    rows = {y: {k: str(Decimal(str(v)) * 10**9) for k, v in row.items() if v is not None} | {"charter_capital": str(1516909673 * 10000)}
            for y, row in years.items()}
    return {"symbol": "AAA", "lines_version": 20, "quarters": {}, "years": rows,
            "year_end_close": {y: {"date": f"{y}-12-29", "close": c} for y, c in closes.items()}}


def test_altman_z_under_the_lessons_distress_cut_owner_15_12_2026():
    """Altman 4 biến under 1,1 (owner, 15/12/2026; CGBA tệp 2.3c, market value as in the lesson), the latest year; the lesson's HPG is safe."""
    sign = q4("altman_z", quarters=z_record({"2017": HPG_2017}, {"2017": "35"}))
    assert sign["flag"] is False and sign["label"] == "Điểm Z (Altman) vùng nguy hiểm" and sign["value"] == "6.56"
    assert sign["detail"] == ("Năm 2017: Altman 4 biến 6,56 (an toàn): vốn lưu động 1,80 · LNST chưa phân phối 0,82 · EBIT 1,24 · vốn hoá so "
                              "với nợ 2,70; Altman 5 biến 3,71 (an toàn); Taffler 0,68 (an toàn)")
    assert "1,1" in sign["rule"]
    weak = {**HPG_2017, "revenue": 10000, "pbt": -3000, "retained": -2000, "current_assets": 15000}
    bad = q4("altman_z", quarters=z_record({"2016": HPG_2017, "2017": weak}, {"2016": "35", "2017": "5"}))
    assert bad["flag"] is True and bad["detail"].startswith("Năm 2017: Altman 4 biến −0,49 (nguy hiểm)")
    assert bad["detail"].endswith("; năm trước: 2016: 6,56")
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["altman_z"] == 1


def test_altman_z_unreadable_without_a_close_or_a_line():
    no_close = q4("altman_z", quarters=z_record({"2017": HPG_2017}, {}))
    assert no_close["flag"] is None and no_close["detail"] == "Năm 2017: thiếu giá đóng cửa cuối năm, không tính được điểm Altman"
    no_line = q4("altman_z", quarters=z_record({"2017": {**HPG_2017, "retained": None}}, {"2017": "35"}))
    assert no_line["flag"] is None and no_line["detail"] == "Năm 2017: thiếu LNST chưa phân phối, không tính được điểm Altman"
    assert q4("altman_z", quarters={"symbol": "AAA", "quarters": {}, "years": {}})["flag"] is None
    assert all(s["id"] != "altman_z" for s in report_quality(STRONG, "Ngân hàng", quarters=z_record({"2017": HPG_2017}, {"2017": "35"}))["signs"])


def people(major=(0.6, 0.25), officers=(0.02, 0.001), fetched="2026-11-14T04:47:31+00:00"):
    holders = [{"name": f"Cổ đông {i}", "type": "Organization", "quantity": 1, "percent": p, "updated": f"202{5 + i % 2}-01-10"}
               for i, p in enumerate(major)]
    return {"symbol": "AAA", "shareholders": holders + [{"name": "Nhỏ", "type": "Individual", "quantity": 1, "percent": 0.01, "updated": None}],
            "officers": [{"name": f"Lãnh đạo {i}", "position": "Thành viên HĐQT", "percent": p, "quantity": 1} for i, p in enumerate(officers)],
            "fetched_at": fetched}


def test_ownership_concentrated_from_eighty_percent_held_by_major_holders_owner_15_12_2026():
    """Sở hữu cô đặc quá cao (owner, 15/12/2026; CGBA buổi 2 mục 5.4): the stakes from 5% add up to 80% or more."""
    sign = q4("ownership_concentrated", people=people())
    assert sign["flag"] is True and sign["label"] == "Sở hữu cô đặc quá cao"
    assert sign["detail"] == ("2 cổ đông từ 5% nắm tổng 85,0% (lớn nhất 60,0%); dòng công bố cũ nhất 10/01/2025; danh sách đọc ngày 14/11/2026")
    assert "80%" in sign["rule"]
    assert q4("ownership_concentrated", people=people(major=(0.5, 0.2)))["flag"] is False
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["ownership_concentrated"] == 1 and STEP_OF["officers_low_stake"] == 1


def test_officers_holding_under_five_percent_owner_15_12_2026():
    """Lãnh đạo nắm ít cổ phiếu (owner, 15/12/2026): the officers' own stakes add up to under 5%."""
    sign = q4("officers_low_stake", people=people(major=(0.4, 0.25)))
    assert sign["flag"] is True and sign["label"] == "Lãnh đạo nắm ít cổ phiếu"
    assert sign["detail"] == "2 lãnh đạo đang nắm cổ phiếu, tổng 2,1%; cổ đông lớn nhất 40,0%; danh sách đọc ngày 14/11/2026"
    assert "5%" in sign["rule"] and "50%" in sign["rule"]
    assert q4("officers_low_stake", people=people(major=(0.4, 0.25), officers=(0.04, 0.02)))["flag"] is False
    none = q4("officers_low_stake", people=people(major=(0.4,), officers=()))
    assert none["flag"] is True and none["detail"].startswith("Nguồn không liệt kê lãnh đạo nào đang nắm cổ phiếu")


def test_ownership_signs_need_the_stored_holders():
    assert q4("ownership_concentrated") is None and q4("officers_low_stake") is None  # no record kept: no sign
    empty = {"symbol": "AAA", "shareholders": [], "officers": [], "fetched_at": "2026-11-14T00:00:00+00:00"}
    assert q4("ownership_concentrated", people=empty)["flag"] is None and q4("officers_low_stake", people=empty)["flag"] is None
    bank = report_quality(STRONG, "Ngân hàng", people=people())["signs"]
    assert any(s["id"] == "ownership_concentrated" for s in bank)  # every sector


def test_officers_low_stake_not_judged_under_a_controlling_holder_or_in_finance_owner_15_12_2026():
    """Lãnh đạo nắm ít cổ phiếu (owner, 15/12/2026): not judged, with the reason, where the largest holder has 50% or more or the
    ticker is a bank, a securities firm or an insurer: officers there usually sit for the capital owner."""
    held = q4("officers_low_stake", people=people())
    assert held["flag"] is None and held["label"] == "Lãnh đạo nắm ít cổ phiếu"
    assert held["detail"] == ("Không đánh giá: cổ đông lớn nhất nắm 60,0% nên lãnh đạo thường là người đại diện vốn; 2 lãnh đạo đang nắm "
                              "cổ phiếu, tổng 2,1%; danh sách đọc ngày 14/11/2026")
    assert q4("officers_low_stake", people=people(major=(0.5,)))["flag"] is None
    for sector in ("Ngân hàng", "Dịch vụ tài chính", "Bảo hiểm"):
        sign = next(s for s in report_quality(STRONG, sector, people=people(major=(0.3,)))["signs"] if s["id"] == "officers_low_stake")
        assert sign["flag"] is None
        assert sign["detail"].startswith(f"Không đánh giá: ngành {sector.lower()} có lãnh đạo thường là người đại diện vốn; 2 lãnh đạo")
    assert q4("ownership_concentrated", people=people())["flag"] is True  # the other sign is still judged


def insider(*deals):
    """Stored HOSE notices (data/insider): (date, kind, shares, title)."""
    return {"symbol": "AAA", "fetched_at": "2026-12-01T00:00:00+00:00", "source": "vndirect:finfo",
            "deals": [{"date": d, "kind": k, "shares": n, "source": "HOSE", "title": t, "url": None, "doc_url": None} for d, k, n, t in deals]}


ESOP_RESULT = [{"id": "1", "ngay": "2025-08-15", "tieu_de": "Báo cáo kết quả đợt phát hành cổ phiếu ESOP", "kind": "ket_qua"},
               {"id": "2", "ngay": "2025-05-10", "tieu_de": "Nghị quyết HĐQT phát hành ESOP", "kind": "nghi_quyet"}]


def test_insiders_selling_around_an_esop_issue_owner_15_12_2026():
    """Bán ra quanh đợt ESOP (owner, 15/12/2026; CGBA buổi 2 mục 5.3): an insider's own sale or registered sale within 3 months either side of
    an ESOP issue (the owner's Sổ ESOP date or VNDirect's result report): new restricted shares in, free shares out."""
    deals = insider(("2025-10-01", "Đăng kí bán", 100000, "Thông báo giao dịch cổ phiếu của người nội bộ Nguyễn Văn A"),
                    ("2025-07-01", "Bán", 50000, "Báo cáo kết quả giao dịch cổ phiếu của tổ chức có liên quan đến người nội bộ CTCP B"),
                    ("2025-12-20", "Bán", 70000, "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ Trần Thị C"),  # more than 3 months after
                    ("2025-08-01", "Mua", 10000, "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ Lê D"),
                    ("2024-01-05", None, None, "Thông báo khác"))
    sign = q4("esop_rebalance", insider=deals, esop_news=ESOP_RESULT)
    assert sign["flag"] is True and sign["label"] == "Bán ra quanh đợt ESOP"
    assert sign["detail"] == ("Đợt ESOP 15/08/2025 (báo cáo kết quả phát hành): người nội bộ bán trong 3 tháng trước, sau: 01/10/2025 Nguyễn Văn A "
                              "đăng kí bán 100.000 cổ phiếu. Tin giao dịch nội bộ đã lưu từ 05/01/2024")
    assert "3 tháng" in sign["rule"] and "tái cân bằng" in sign["rule"]
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["esop_rebalance"] == 1


def test_esop_rebalance_reads_an_insiders_title_however_it_is_capitalised():  # owner's rule: every notice of the insider's own (31/12/2026)
    head = "Báo cáo kết quả giao dịch cổ phiếu của "
    deals = insider(("2025-08-01", "Bán", 700, head + "Người nội bộ Lê D"), ("2025-08-02", "Bán", 5, head + "người có liên quan của Người nội bộ B"),
                    ("2025-08-03", "Bán", 6, head + "người có liên quan của người nội bộ C"), ("2025-08-04", "Bán", 7, head + "tổ chức có liên quan đến Người nội bộ E"),
                    ("2025-08-05", None, None, head + "Người nội bộ G"), ("2024-01-05", None, None, "Tin"))
    sign = q4("esop_rebalance", insider=deals, esop_news=ESOP_RESULT)
    assert sign["flag"] is True and "trước, sau: 01/08/2025 Lê D bán 700 cổ phiếu. Tin" in sign["detail"]
    related = {**deals, "deals": deals["deals"][1:]}
    quiet = q4("esop_rebalance", insider=related, esop_news=ESOP_RESULT)
    assert quiet["flag"] is False and "(1 báo cáo của người nội bộ không ghi" in quiet["detail"]


def test_esop_rebalance_says_when_a_report_in_the_window_gives_no_kind():  # owner, 31/12/2026
    own = "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ "
    deals = insider(("2025-08-01", None, None, own + "Lê D"), ("2025-08-02", None, None, own + "Lê E"), ("2025-12-20", None, None, own + "Lê G"),
                    ("2025-08-01", None, None, "Báo cáo của tổ chức có liên quan đến người nội bộ B"), ("2025-08-04", None, None, "Thông báo giao dịch của người nội bộ H"),
                    ("2024-01-05", None, None, "Tin"))
    deals["deals"][1]["khong_giao_dich"] = True  # registered, nothing traded: known
    sign = q4("esop_rebalance", insider=deals, esop_news=ESOP_RESULT)
    assert sign["flag"] is False
    assert "không có tin người nội bộ bán trong 3 tháng trước, sau (1 báo cáo của người nội bộ không ghi loại hoặc khối lượng)" in sign["detail"]


def test_esop_rebalance_quiet_from_the_book_and_unread_without_notices():
    book = [{"year": "2025", "date": "2025-03-01", "shares": "1000", "price": "10000", "market_price": None, "market_source": None, "source": "BCTC"}]
    calm = q4("esop_rebalance", insider=insider(("2025-08-01", "Bán", 5, "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ Lê D"),
                                                ("2024-06-01", None, None, "Tin")), esop=book)
    assert calm["flag"] is False and calm["detail"].startswith("Đợt ESOP 01/03/2025 (Sổ ESOP): không có tin người nội bộ bán")
    none = q4("esop_rebalance", insider=insider(("2025-08-01", "Bán", 5, "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ Lê D")))
    assert none["flag"] is False and none["detail"].startswith("Không thấy đợt ESOP nào")
    early = q4("esop_rebalance", insider=insider(("2026-01-01", "Bán", 5, "Tin của người nội bộ Lê D")), esop_news=ESOP_RESULT)
    assert early["flag"] is None and "chưa lưu tin giao dịch nội bộ" in early["detail"]
    assert q4("esop_rebalance", esop_news=ESOP_RESULT) is None  # no notices kept: no sign


CEO = "AAA: Thông báo thay đổi nhân sự - Miễn nhiệm và bổ nhiệm Tổng Giám đốc"


def leaders(*news, since="2024-01-01"):
    """Stored personnel news (data/personnel-news): (date, title)."""
    return {"ma": "AAA", "tu_ngay": since, "tin": [{"id": str(i), "ngay": f"{d}T09:00:00", "tieu_de": t, "url": None} for i, (d, t) in enumerate(news)]}


def profits(**by_quarter):
    """A statements record whose quarters carry the parent's profit (and a bank's provision as 'prov'): Q4_2024=(180,) or (100, 60)."""
    out = {}
    for k, v in by_quarter.items():
        q, y = k.split("_")
        out[f"{y}-{q}"] = {"npat_parent": str(v[0]), **({"provision_expense": str(v[1])} if len(v) > 1 else {})}
    return {"symbol": "AAA", "quarters": out}


def test_leadership_change_shows_the_profit_before_and_after_owner_15_12_2026():
    """Đổi lãnh đạo (owner, 15/12/2026; CGBA buổi 3 mục 2.2): a new or departing chair or CEO; báo công when the parent's profit of the quarter
    before the news' quarter is up 50% or more on a year before, tắm lớn when the news' quarter or the next shows a loss, the profit down 50%
    or more, or a bank's provisions up 50% or more."""
    st = profits(Q4_2023=(100,), Q4_2024=(180,), Q1_2024=(100,), Q1_2025=(-10,), Q2_2024=(100,), Q2_2025=(100,))
    sign = q4("leadership_change", quarters=st, leadership=leaders(("2025-03-07", CEO)))
    assert sign["flag"] is True and sign["label"] == "Đổi lãnh đạo: báo công, tắm lớn"
    assert sign["detail"] == (f"07/03/2025 {CEO}: Q4/2024 LNST công ty mẹ +80,0% so cùng kỳ (báo công); Q1/2025 lỗ (tắm lớn); Q2/2025 LNST "
                              "công ty mẹ 0,0% so cùng kỳ. Tin nhân sự VNDirect đã lưu từ 01/01/2024")
    assert "50%" in sign["rule"] and "Vietcombank" in sign["rule"]
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["leadership_change"] == 1


def test_leadership_change_calm_unread_or_absent():
    calm = profits(Q4_2023=(100,), Q4_2024=(120,), Q1_2024=(100,), Q1_2025=(90,))
    sign = q4("leadership_change", quarters=calm, leadership=leaders(("2025-03-07", CEO)))
    assert sign["flag"] is False and sign["detail"].endswith("Q2/2025 chưa có số. Tin nhân sự VNDirect đã lưu từ 01/01/2024")
    unread = q4("leadership_change", quarters=profits(), leadership=leaders(("2025-03-07", CEO)))
    assert unread["flag"] is None and "Q4/2024 chưa có số" in unread["detail"]
    none = q4("leadership_change", quarters=calm, leadership=leaders())
    assert none["flag"] is False and none["detail"] == "Không có tin đổi Chủ tịch HĐQT hay Tổng Giám đốc từ 01/01/2024 (tin nhân sự VNDirect)"
    assert q4("leadership_change", quarters=calm) is None  # no news kept: no sign
    bank = profits(Q4_2023=(100, 50), Q4_2024=(110, 50), Q1_2024=(100, 50), Q1_2025=(100, 80))
    s = next(x for x in report_quality(STRONG, "Ngân hàng", statements=bank, leadership=leaders(("2025-03-07", CEO)))["signs"]
             if x["id"] == "leadership_change")
    assert s["flag"] is True and "Q1/2025 LNST công ty mẹ 0,0% so cùng kỳ, dự phòng +60,0% so cùng kỳ (tắm lớn)" in s["detail"]


def funding_quarters(rows: dict | None = None, **latest) -> dict:
    """Four quarters in tỷ to Q3/2026, short-term liabilities above short-term assets in each, with short-term borrowing."""
    base = {k: {"current_assets": 800, "current_liabilities": 1000, "st_debt": 300} for k in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")}
    for k, row in (rows or {}).items():
        base[k] = base.get(k, {}) | row
    base["2026-Q3"] |= latest
    quarters = {k: {n: str(Decimal(str(v)) * 10**9) for n, v in row.items() if v is not None} for k, row in base.items()}
    return {"symbol": "AAA", "lines_version": 20, "quarters": quarters, "years": {}}


def test_short_term_funds_paying_for_long_term_assets_owner_15_12_2026():
    """Cân đối tài sản – nguồn vốn (owner, 15/12/2026; CGBA buổi 4 phần IV mục 4): short-term liabilities above short-term assets in each of
    the last four quarters, with short-term borrowing in each: short-term money pays for long-term assets, a liquidity risk."""
    sign = q4("short_funds_long", quarters=funding_quarters())
    assert sign["flag"] is True and sign["label"] == "Vốn ngắn hạn tài trợ tài sản dài hạn"
    assert sign["detail"] == ("Q3/2026: nợ ngắn hạn 1.000 tỷ vượt tài sản ngắn hạn 800 tỷ 200 tỷ (hệ số thanh toán hiện hành 0,80 lần), "
                              "vay ngắn hạn 300 tỷ; nợ ngắn hạn vượt tài sản ngắn hạn 4/4 quý gần nhất")
    assert "4 quý" in sign["rule"] and "CGBA buổi 4" in sign["rule"]
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["short_funds_long"] == 1


def test_short_term_funding_calm_borrowing_free_or_unreadable():
    one_good = q4("short_funds_long", quarters=funding_quarters({"2026-Q1": {"current_assets": 1200}}))
    assert one_good["flag"] is False
    assert one_good["detail"] == ("Q3/2026: nợ ngắn hạn 1.000 tỷ vượt tài sản ngắn hạn 800 tỷ 200 tỷ (hệ số thanh toán hiện hành 0,80 lần), "
                                  "vay ngắn hạn 300 tỷ; nợ ngắn hạn vượt tài sản ngắn hạn 3/4 quý gần nhất")
    healthy = q4("short_funds_long", quarters=funding_quarters(current_assets=1500))
    assert healthy["flag"] is False and healthy["detail"].startswith("Q3/2026: tài sản ngắn hạn 1.500 tỷ, nợ ngắn hạn 1.000 tỷ (hệ số thanh toán "
                                                                     "hiện hành 1,50 lần)")
    advances = q4("short_funds_long", quarters=funding_quarters({"2026-Q2": {"st_debt": 0}}))
    assert advances["flag"] is False and advances["detail"].endswith(
        "; Q2/2026 không có vay ngắn hạn: phần thiếu đến từ chiếm dụng (người mua trả trước, phải trả), không phải vay")
    gap = q4("short_funds_long", quarters=funding_quarters({"2026-Q1": {"current_liabilities": None}}))
    assert gap["flag"] is None and gap["detail"] == "Thiếu nợ ngắn hạn Q1/2026"
    short = funding_quarters()
    del short["quarters"]["2025-Q4"]
    assert q4("short_funds_long", quarters=short)["detail"] == "Thiếu tài sản ngắn hạn Q4/2025"
    bank = next(s for s in report_quality(STRONG, "Ngân hàng", quarters=funding_quarters())["signs"] if s["id"] == "short_funds_long")
    assert bank["flag"] is None and bank["detail"].startswith("Không đánh giá: ngân hàng, chứng khoán, bảo hiểm")


def test_a_quarter_earning_more_than_the_whole_year_before_owner_16_12_2026():
    """Lợi nhuận quý đột biến: the latest quarter's parent profit above all of the previous year's; where the profit came from."""
    st = stored_quarters({}, npat_parent={"2025-Q1": 100, "2025-Q2": 100, "2025-Q3": 100, "2025-Q4": 100, "2026-Q1": 120, "2026-Q2": 130,
                                          "2026-Q3": 900},
                         fin_income={"2026-Q3": 700}, other_profit={"2026-Q3": 20}, pbt={"2026-Q3": 1000})
    sign = q4("quarter_spike", quarters=st)
    assert sign["flag"] is True and sign["label"] == "Lợi nhuận quý đột biến"
    assert sign["detail"] == ("Quý 3/2026 lãi 900 tỷ, bằng 2,25 lần cả năm 2025 (lãi 400 tỷ). Quý đó: thu nhập tài chính 700 tỷ, "
                              "lợi nhuận khác 20 tỷ, LNTT 1.000 tỷ")
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["quarter_spike"] == 3
    calm = stored_quarters({}, npat_parent={**{f"2025-Q{i}": 100 for i in range(1, 5)}, "2026-Q3": 150})
    assert q4("quarter_spike", quarters=calm)["flag"] is False
    loss = stored_quarters({}, npat_parent={**{f"2025-Q{i}": -10 for i in range(1, 5)}, "2026-Q3": 150})
    assert q4("quarter_spike", quarters=loss)["flag"] is None and q4("quarter_spike", quarters=loss)["detail"] == "Năm 2025 không lãi: không so được"


def test_preferred_shares_inside_equity_are_a_sign_to_read_their_terms_owner_18_12_2026():
    """CGBA buổi 5 (SBT – BHS): preferred shares sold at twice the market price with a fixed dividend and a buyback are a debt in all but name."""
    def with_(**more):
        out = {y: dict(r) for y, r in STRONG["annual"].items()}
        out["2025"].update({k: str(v * BN) for k, v in more.items()})
        return {**STRONG, "annual": out}
    s = sign(report_quality(with_(preferred_equity=300, redeemable_preferred=50), "x"), "preferred_equity")
    assert s["label"] == "Cổ phiếu ưu đãi trong vốn chủ" and s["flag"] is True
    assert s["detail"] == "Năm 2025: cổ phiếu ưu đãi trong vốn chủ 300 tỷ; cổ phiếu ưu đãi ghi là nợ phải trả 50 tỷ"
    assert "mua lại" in s["rule"] and "cổ tức cố định" in s["rule"]
    assert sign(report_quality(with_(preferred_equity=0), "x"), "preferred_equity")["flag"] is False
    assert sign(report_quality(STRONG, "x"), "preferred_equity")["flag"] is None
    from investment_agent.valuation.quality import STEPS
    assert any("preferred_equity" in step[3] for step in STEPS)


def test_supply_chain_financing_outside_borrowing_is_a_sign_with_the_lines_quoted_owner_18_12_2026():
    """CGBA buổi 5 mục 5.5 (TNT, 4.000 tỷ LC trả chậm): interest-bearing debt booked in payables, not in borrowing; quoted, not added to D."""
    supply = {"document": LEGAL_DOC, "matches": ["Thư tín dụng trả chậm (*) 680,434,377,359 531.842.704.872"]}
    def get(legal):
        return next((s for s in report_quality(STRONG, None, legal=legal)["signs"] if s["id"] == "supply_chain_debt"), None)
    s = get({"document": None, "matches": [], "supply": supply})
    assert s["label"] == "Nợ tài trợ chuỗi cung ứng ngoài dòng vay" and s["flag"] is True
    assert s["detail"] == "BCTC bán niên 2026 (14/08/2026), trang 31–32: “Thư tín dụng trả chậm (*) 680,434,377,359 531.842.704.872”"
    assert "nợ chịu lãi" in s["rule"] and "OCR" in s["rule"]
    calm = get({"document": None, "matches": [], "supply": {"document": {**LEGAL_DOC, "pages": []}, "matches": []}})
    assert calm["flag"] is False and calm["detail"].endswith("không nêu thư tín dụng trả chậm, UPAS hay bao thanh toán kèm số tiền")
    assert get({"document": None, "matches": [], "supply": {"document": None, "matches": []}})["flag"] is None
    assert get({"document": None, "matches": []}) is None  # a caller that does not read it: no sign
    from investment_agent.valuation.quality import STEPS
    assert any("supply_chain_debt" in step[3] for step in STEPS)


def one_off(invest_gain, associates, interest, dividends, pbt, earlier=None, notes=True):
    """STRONG's years with the cash flow's gain from investing activities (VNDirect, negative: taken out of profit), the associates' share,
    and the notes' deposit, loan interest and dividends (Vietcap); earlier: {year: (invest_gain, interest, pbt)}."""
    rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"]}
    rec["annual"]["2025"].update(invest_gain=str(-invest_gain * BN), associates=str(associates * BN), pbt=str(pbt * BN))
    if notes:
        rec["annual"]["2025"].update(fin_interest=str(interest * BN), fin_dividends=str(dividends * BN), fin_bond_interest="0")
    for y, (gain, interest_y, pbt_y) in (earlier or {}).items():
        rec["annual"][y].update(invest_gain=str(-gain * BN), associates="0", pbt=str(pbt_y * BN), fin_interest=str(interest_y * BN),
                                fin_dividends="0", fin_bond_interest="0")
    return next(s for s in report_quality(rec, "Xây dựng và Vật liệu")["signs"] if s["id"] == "one_off_investment_gain")


def test_a_large_gain_on_selling_investments_is_a_one_off_sign_from_thirty_percent_owner_19_12_2026():
    # VCG 2025: 3.743,6 tỷ of gain from investing activities, an associates' loss of 4,1 tỷ, 521,4 tỷ of interest and 3,5 tỷ of dividends:
    # 3.222,8 tỷ left, mostly the 3.220,2 tỷ on selling Vinaconex ITC, against 4.876,3 tỷ before tax
    s = one_off(3743.6, -4.1, 521.4, 3.5, 4876.3)
    assert (s["flag"], s["label"]) == (True, "Lãi bán khoản đầu tư một lần lớn")
    assert s["detail"] == ("Năm 2025: lãi từ hoạt động đầu tư trên lưu chuyển tiền tệ 3.744 tỷ, trừ lãi công ty liên kết −4,1 tỷ và lãi tiền gửi, "
                           "cho vay, cổ tức 525 tỷ (thuyết minh) còn 3.223 tỷ, bằng 66,1% lợi nhuận trước thuế 4.876 tỷ")
    assert s["rule"] == ("lãi từ hoạt động đầu tư trên lưu chuyển tiền tệ, trừ lãi công ty liên kết và lãi tiền gửi, cho vay, cổ tức (thuyết minh), "
                         "từ 30% lợi nhuận trước thuế của năm: phần còn lại chủ yếu là lãi bán khoản đầu tư, thoái vốn công ty con, thanh lý tài sản, "
                         "thường là khoản một lần nên EPS và P/E của năm đó không bền; lặp lại nhiều năm thì có thể là cách kinh doanh của mã; đọc "
                         "thuyết minh doanh thu tài chính và các sự kiện trong năm")
    assert one_off(35, 0, 6, 0, 100)["flag"] is False   # 29 of 100
    assert one_off(36, 0, 6, 0, 100)["flag"] is True    # 30 of 100


def test_earlier_years_over_the_line_are_named_so_a_habit_shows_owner_19_12_2026():
    s = one_off(150, 0, 10, 0, 100, earlier={"2023": (80, 0, 100), "2024": (20, 0, 100)})
    assert s["flag"] is True and s["detail"].endswith("; các năm trước cũng từ 30%: 2023 (80,0%)")


def test_without_the_notes_a_loss_or_the_cash_flow_line_the_one_off_sign_is_not_read_owner_19_12_2026():
    no_notes = one_off(150, 0, 10, 0, 100, notes=False)
    assert no_notes["flag"] is None and no_notes["detail"] == "Thiếu thuyết minh lãi tiền gửi, cho vay, cổ tức năm 2025 (Vietcap)"
    loss = one_off(150, 0, 10, 0, -20)
    assert loss["flag"] is None and "lỗ trước thuế" in loss["detail"]
    none = next(s for s in report_quality(STRONG, "Xây dựng và Vật liệu")["signs"] if s["id"] == "one_off_investment_gain")
    assert none["flag"] is None and "Thiếu lãi, lỗ từ hoạt động đầu tư" in none["detail"]



def paper_after_sale(income, received, pbt, invest_gain, interest):
    """paper() with the year's investing gain (VNDirect cash flow) and the notes' interest (Vietcap): the gain on selling investments is
    taken out of financial income before it is set against the interest and dividends received (owner, 19/12/2026, way C)."""
    rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"]}
    rec["annual"]["2025"].update(fin_income=str(income * BN), interest_received=str(received * BN), pbt=str(pbt * BN),
                                 invest_gain=str(-invest_gain * BN), associates="0", fin_interest=str(interest * BN), fin_dividends="0",
                                 fin_bond_interest="0")
    return next(s for s in report_quality(rec, "Xây dựng và Vật liệu")["signs"] if s["id"] == "paper_income")


def test_the_gain_on_selling_investments_leaves_financial_income_before_the_cash_is_compared_owner_19_12_2026():
    # VCG 2025: 3.766 tỷ of financial income, 3.223 tỷ of it the sale of Vinaconex ITC, cashed as capital returned (4.851 tỷ), not as interest
    s = paper_after_sale(3766, 347, 4876, 3748, 525)
    assert s["flag"] is False
    assert s["detail"] == ("Năm 2025: doanh thu tài chính 3.766 tỷ, không kể 3.223 tỷ lãi bán khoản đầu tư còn 543 tỷ; tiền thu lãi, cổ tức và lợi "
                           "nhuận được chia 347 tỷ (63,9%); lợi nhuận trước thuế 4.876 tỷ")
    # What is left still has to come in as cash: 200 of interest booked, 20 received
    assert paper_after_sale(500, 20, 400, 300, 200)["flag"] is True


def test_financial_income_that_is_all_a_sale_gain_leaves_nothing_to_collect_owner_19_12_2026():
    s = paper_after_sale(100, 0, 150, 120, 0)  # the investing gain also holds an asset sale booked in other income: capped at the income
    assert s["flag"] is False and s["detail"] == ("Năm 2025: doanh thu tài chính 100 tỷ, toàn bộ là lãi bán khoản đầu tư (120 tỷ); không còn lãi, "
                                                  "cổ tức phải thu tiền")


def restated_year(nam, found, page=12, line="Số cuối năm (trình bày lại)"):
    row = audit_year(nam, "chap_nhan")
    row["restated"] = None if found is None else {"found": found, "page": page if found else None, "line": line if found else None}
    return row


def test_comparative_figures_restated_in_the_latest_audited_year_is_a_sign_owner_21_12_2026():
    """Số liệu so sánh được trình bày lại (Đọc BCTC IV.1, HAG: equity 31/12/2019 16.808 → 11.751 tỷ restated): on for the latest annual
    statements read; earlier years are shown but do not turn it on."""
    audit = {"years": [restated_year("2025", True), restated_year("2024", False), restated_year("2023", True, page=8, line="Năm nay (trình bày lại)")],
             "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(STRONG, "Thép", audit=audit)["signs"]}["restated_comparatives"]
    assert s["label"] == "Số liệu so sánh được trình bày lại" and s["flag"] is True
    assert s["detail"] == ("BCTC năm 2025: “Số cuối năm (trình bày lại)” (trang 12) (chưa đọc trọn báo cáo; lượt 20:00 đọc dần, "
                           "4 bản một đêm); BCTC năm 2024: không thấy chữ trình bày lại; "
                           "BCTC năm 2023: “Năm nay (trình bày lại)” (trang 8)")
    assert "thuyết minh" in s["rule"] and "P/B" in s["rule"] and "một bản" in s["rule"]
    assert "restated_comparatives" in report_quality(STRONG, "Thép", audit=audit)["steps"][0]["ids"]
    old = {"years": [restated_year("2025", False), restated_year("2024", True)], "qualified_streak": 0}
    assert {x["id"]: x for x in report_quality(STRONG, "Thép", audit=old)["signs"]}["restated_comparatives"]["flag"] is False
    unread = {"years": [restated_year("2025", None)], "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(STRONG, "Thép", audit=unread)["signs"]}["restated_comparatives"]
    assert s["flag"] is None and s["detail"] == "BCTC năm 2025: chưa giữ trang nào để đọc"
    none = {"years": [], "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(STRONG, "Thép", audit=none)["signs"]}["restated_comparatives"]
    assert s["flag"] is None and s["detail"].startswith("Chưa đọc báo cáo năm đã kiểm toán")
    assert all(x["id"] != "restated_comparatives" for x in report_quality(STRONG, "Thép")["signs"])


def test_equity_outside_profit_names_a_restatement_in_that_year_or_the_next_owner_21_12_2026():
    rec = equity_years(1000, 450, 20)
    plain_ = {"years": [restated_year("2025", False)], "qualified_streak": 0}
    assert "trình bày lại" not in sign(report_quality(rec, "x", audit=plain_), "equity_outside_profit")["detail"]
    this = {"years": [restated_year("2025", True)], "qualified_streak": 0}
    assert sign(report_quality(rec, "x", audit=this), "equity_outside_profit")["detail"].endswith(
        ". BCTC năm 2025 trình bày lại số liệu so sánh (trang 12): phần còn lại có thể là điều chỉnh hồi tố, hoặc VNDirect giữ số "
        "trước hay sau khi trình bày lại; đọc thuyết minh số liệu so sánh")
    later = {"years": [restated_year("2026", True, page=7), restated_year("2025", True)], "qualified_streak": 0}
    assert "BCTC năm 2026, 2025 trình bày lại số liệu so sánh (trang 7, 12)" in sign(report_quality(rec, "x", audit=later), "equity_outside_profit")["detail"]


def test_published_figures_revised_by_vndirect_is_a_sign_owner_21_12_2026():
    """Số đã công bố bị sửa (owner, 21/12/2026; market/statement_revisions): a closed period's figure that changed between two reads, newest
    first; a revised equity says the P/B on the old figure is off."""
    revs = [{"period": "2024", "line": "bad_debt_st", "old": "-5000000000", "new": "-9000000000", "kind": "years", "seen_on": "2026-11-30"},
            {"period": "2025-Q2", "line": "equity", "old": "16808000000000", "new": "11751000000000", "kind": "quarters", "seen_on": "2026-12-10"}]
    s = {x["id"]: x for x in report_quality(STRONG, "Thép", revisions=revs)["signs"]}["published_revised"]
    assert s["label"] == "Số đã công bố bị sửa" and s["flag"] is True
    assert s["detail"] == ("Quý 2/2025, Vốn chủ sở hữu: 16.808 tỷ → 11.751 tỷ (thấy 10/12/2026); năm 2024, Dự phòng phải thu ngắn hạn: "
                           "−5 tỷ → −9 tỷ (thấy 30/11/2026). Vốn chủ đã bị sửa: P/B tính trên số cũ không còn đúng")
    assert "1%" in s["rule"] and "1 tỷ" in s["rule"] and "22/11/2026" in s["rule"]
    assert "published_revised" in report_quality(STRONG, "Thép", revisions=revs)["steps"][0]["ids"]
    s = {x["id"]: x for x in report_quality(STRONG, "Thép", revisions=[])["signs"]}["published_revised"]
    assert s["flag"] is False and s["detail"] == "Chưa thấy kỳ đã đóng nào bị VNDirect sửa số (ghi từ 22/11/2026)"
    assert "P/B" not in {x["id"]: x for x in report_quality(STRONG, "Thép", revisions=revs[:1])["signs"]}["published_revised"]["detail"]
    assert all(x["id"] != "published_revised" for x in report_quality(STRONG, "Thép")["signs"])


def test_the_whole_file_read_tells_an_earnings_per_share_restatement_from_one_of_the_figures_owner_21_12_2026():
    """Chỉ trình bày lại lãi trên cổ phiếu thì tắt, ghi rõ (owner, 21/12/2026); a whole file restating its figures quotes the lines and
    the Số liệu so sánh note."""
    eps = restated_year("2025", True, page=13, line="Chỉ tiêu Năm nay Năm trước (trình bày lại)")
    eps["restated_full"] = {"beyond_eps": False, "pages": [], "eps_pages": [13, 77], "lines": [], "note": None, "so_trang": 103}
    s = {x["id"]: x for x in report_quality(STRONG, "Thép", audit={"years": [eps], "qualified_streak": 0})["signs"]}["restated_comparatives"]
    assert s["flag"] is False
    assert s["detail"].startswith("BCTC năm 2025 (đọc trọn 103 trang): chỉ trình bày lại lãi trên cổ phiếu (trang 13, 77)")
    full = restated_year("2025", True)
    full["restated_full"] = {"beyond_eps": True, "pages": [10, 71, 72], "eps_pages": [], "so_trang": 138,
                             "lines": [{"page": 10, "line": "Số cuối năm (trình bày lại)"}],
                             "note": {"pages": [71, 72], "text": "52. SỐ LIỆU SO SÁNH Số liệu so sánh … đã được trình bày lại"}}
    s = {x["id"]: x for x in report_quality(STRONG, "Thép", audit={"years": [full], "qualified_streak": 0})["signs"]}["restated_comparatives"]
    assert s["flag"] is True
    assert s["detail"].startswith("BCTC năm 2025 (đọc trọn 138 trang): trình bày lại ở trang 10, 71, 72; “Số cuối năm (trình bày lại)” "
                                  "(trang 10). Thuyết minh số liệu so sánh (trang 71–72): “52. SỐ LIỆU SO SÁNH")
    assert "lãi trên cổ phiếu" in s["rule"]
    rec = equity_years(1000, 450, 20)
    assert "trình bày lại" not in sign(report_quality(rec, "x", audit={"years": [eps], "qualified_streak": 0}), "equity_outside_profit")["detail"]
    later = restated_year("2025", True)
    assert "(chưa đọc trọn báo cáo" in {x["id"]: x for x in report_quality(STRONG, "Thép", audit={"years": [later], "qualified_streak": 0})["signs"]}[
        "restated_comparatives"]["detail"]


def test_the_adjustment_table_rows_that_add_up_are_shown_as_printed_owner_21_12_2026():
    full = restated_year("2025", True)
    full["restated_full"] = {"beyond_eps": True, "pages": [71, 72], "eps_pages": [], "so_trang": 138, "lines": [], "note": None,
                             "dieu_chinh": {"unit": 1_000_000, "unread": [{"label": "Tổng Lợi nhuận trước thuế", "page": 72}],
                                            "rows": [{"key": "equity", "label": "Vốn và các quỹ", "old": "144911113", "adj": "73081", "new": "144984194", "page": 71},
                                                     {"key": "npat", "label": "Lợi nhuận sau thuế", "old": "25604037", "adj": "-73081", "new": "25530956", "page": 72}]}}
    s = {x["id"]: x for x in report_quality(STRONG, "Thép", audit={"years": [full], "qualified_streak": 0})["signs"]}["restated_comparatives"]
    assert (". Bảng điều chỉnh (triệu đồng): Vốn và các quỹ 144.911.113 → 144.984.194 (điều chỉnh +73.081, trang 71); Lợi nhuận sau thuế "
            "25.604.037 → 25.530.956 (điều chỉnh −73.081, trang 72); không cộng khớp nên không ghi (chữ OCR có thể lệch): Tổng Lợi nhuận "
            "trước thuế (trang 72)") in s["detail"]
    assert "cộng khớp" in s["rule"]
    rec = equity_years(1000, 450, 20)
    detail = sign(report_quality(rec, "x", audit={"years": [full], "qualified_streak": 0}), "equity_outside_profit")["detail"]
    assert detail.endswith("; bảng điều chỉnh ghi Vốn và các quỹ +73.081 triệu đồng (trang 71)")


def _equity_table(old, adj, new):
    full = restated_year("2025", True)
    full["restated_full"] = {"beyond_eps": True, "pages": [71], "eps_pages": [], "so_trang": 138, "lines": [], "note": None,
                             "dieu_chinh": {"unit": 1_000_000, "unread": [],
                                            "rows": [{"key": "equity", "label": "Vốn và các quỹ", "old": str(old), "adj": str(adj), "new": str(new), "page": 71}]}}
    return {"years": [full], "qualified_streak": 0}


def test_the_pb_at_the_restated_year_end_is_shown_on_both_equities_owner_21_12_2026():
    """P/B tính lại theo vốn chủ đã sửa (owner, 21/12/2026): the Định giá board's year-end P/B rests on VNDirect's equity; when that is
    one of the table's two figures exactly, the P/B on the other is the same price and shares over it. Nothing else is assumed."""
    def detail(vnd_equity, pb):
        rec = {**STRONG, "years": {"2024": {"equity": vnd_equity}}}
        return {x["id"]: x for x in report_quality(rec, "Thép", audit=_equity_table(1000, -200, 800), pb_history=pb)["signs"]}[
            "restated_comparatives"]["detail"]
    assert ("trang 71). P/B cuối năm 2024 trên bảng Định giá 2,00, tính trên vốn chủ VNDirect bằng số trình bày lại; theo vốn chủ đã "
            "trình bày trước khi sửa thì P/B là 1,60 (vốn chủ giảm 20,00% khi trình bày lại)") in detail(str(800 * 10**6), {2024: Decimal(2)})
    assert ("P/B cuối năm 2024 trên bảng Định giá 1,60, tính trên vốn chủ VNDirect bằng số đã trình bày trước khi sửa; theo vốn chủ "
            "trình bày lại thì P/B là 2,00 (vốn chủ giảm 20,00% khi trình bày lại)") in detail(str(1000 * 10**6), {2024: Decimal("1.6")})
    assert ". Vốn chủ VNDirect cuối năm 2024 khác cả hai số của bảng điều chỉnh, nên không tính lại P/B" in detail(str(900 * 10**6), {2024: Decimal(2)})
    assert ". Chưa có P/B cuối năm 2024 trên bảng Định giá (thiếu giá cuối năm hoặc vốn chủ), nên không tính lại" in detail(str(800 * 10**6), {})
    rec = {**STRONG, "years": {"2024": {"equity": str(800 * 10**6)}}}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit=_equity_table(1000, -200, 800))["signs"]}["restated_comparatives"]
    assert "P/B" not in s["detail"]  # no P/B history given (the quarter alerts): nothing said


def half_year(nam, full):
    row = restated_year(nam, True, page=4, line="Số đầu năm (trình bày lại)")
    row["restated_full"] = full
    return row


def test_a_newer_half_year_read_whole_turns_the_restated_sign_on_owner_21_12_2026():
    """Bật khi bán niên mới hơn (owner, 21/12/2026): the latest reviewed half-year, newer than the latest annual statements and read
    whole with figures other than the earnings per share restated, turns the sign on and comes first; its table's equity is at the
    year-end before it, as the annual table's is."""
    beyond = {"beyond_eps": True, "pages": [4, 30], "eps_pages": [], "so_trang": 50, "lines": [], "note": None,
              "dieu_chinh": {"unit": 1_000_000, "unread": [], "rows": [{"key": "equity", "label": "Vốn chủ sở hữu", "old": "1000", "adj": "-200",
                                                                     "new": "800", "page": 30}]}}
    audit = {"years": [restated_year("2025", False)], "ban_nien": [half_year("2026", beyond)], "qualified_streak": 0}
    rec = {**STRONG, "years": {"2025": {"equity": str(800 * 10**6)}}}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit=audit, pb_history={2025: Decimal(2)})["signs"]}["restated_comparatives"]
    assert s["flag"] is True
    assert s["detail"].startswith("BCTC bán niên 6 tháng 2026 (đọc trọn 50 trang): trình bày lại ở trang 4, 30. Bảng điều chỉnh (triệu đồng): "
                                  "Vốn chủ sở hữu 1.000 → 800 (điều chỉnh −200, trang 30). P/B cuối năm 2025 trên bảng Định giá 2,00")
    assert "; BCTC năm 2025: không thấy chữ trình bày lại" in s["detail"]
    eps = {**beyond, "beyond_eps": False, "pages": [], "eps_pages": [9], "dieu_chinh": None}
    audit = {"years": [restated_year("2025", False)], "ban_nien": [half_year("2026", eps)], "qualified_streak": 0}
    assert {x["id"]: x for x in report_quality(rec, "Thép", audit=audit)["signs"]}["restated_comparatives"]["flag"] is False
    unread = {"years": [restated_year("2025", False)], "ban_nien": [half_year("2026", None)], "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit=unread)["signs"]}["restated_comparatives"]
    assert s["flag"] is False and s["detail"].startswith("BCTC bán niên 6 tháng 2026: “Số đầu năm (trình bày lại)” (trang 4) (chưa đọc trọn")
    older = {"years": [restated_year("2026", False)], "ban_nien": [half_year("2026", beyond)], "qualified_streak": 0}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit=older)["signs"]}["restated_comparatives"]
    assert s["flag"] is False and "bán niên" not in s["detail"]  # the annual statements are newer


def test_equity_outside_profit_names_a_half_year_restating_that_years_equity_owner_21_12_2026():
    """Nêu bán niên trong Vốn chủ thay đổi ngoài lợi nhuận (owner, 21/12/2026): a half-year of year y or y + 1 restates the equity at the
    year-end before it, the sign year's opening or closing equity; one read whole restating only the earnings per share is not named."""
    rec = equity_years(1000, 450, 20)
    beyond = {"beyond_eps": True, "pages": [4, 30], "eps_pages": [], "so_trang": 50, "lines": [], "note": None,
              "dieu_chinh": {"unit": 1_000_000, "unread": [], "rows": [{"key": "equity", "label": "Vốn chủ sở hữu", "old": "1000", "adj": "-200",
                                                                     "new": "800", "page": 30}]}}
    only = {"years": [restated_year("2025", False)], "ban_nien": [half_year("2026", beyond)], "qualified_streak": 0}
    assert sign(report_quality(rec, "x", audit=only), "equity_outside_profit")["detail"].endswith(
        ". BCTC bán niên 6 tháng 2026 trình bày lại số liệu so sánh (trang 4): phần còn lại có thể là điều chỉnh hồi tố, hoặc VNDirect giữ "
        "số trước hay sau khi trình bày lại; đọc thuyết minh số liệu so sánh; bảng điều chỉnh ghi Vốn chủ sở hữu −200 triệu đồng (trang 30)")
    both = {"years": [restated_year("2025", True)], "ban_nien": [half_year("2026", beyond), half_year("2025", None)], "qualified_streak": 0}
    assert ". BCTC năm 2025 và BCTC bán niên 6 tháng 2026, 2025 trình bày lại số liệu so sánh (trang 12, 4, 4)" in sign(
        report_quality(rec, "x", audit=both), "equity_outside_profit")["detail"]
    eps = {**beyond, "beyond_eps": False, "pages": [], "eps_pages": [9], "dieu_chinh": None}
    none = {"years": [restated_year("2025", False)], "ban_nien": [half_year("2026", eps), half_year("2024", beyond)], "qualified_streak": 0}
    assert "trình bày lại" not in sign(report_quality(rec, "x", audit=none), "equity_outside_profit")["detail"]


def long_asset_years(assets: dict, current: dict, revenue: dict) -> dict:
    """STRONG's years with total assets, current assets and net revenue (tỷ) for the years given."""
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    for y in assets:
        out.setdefault(y, dict(STRONG["annual"]["2023"]))
        out[y].update(total_assets=str(assets[y] * BN), current_assets=str(current[y] * BN), revenue=str(revenue[y] * BN))
    return {**STRONG, "annual": out}


def test_long_term_assets_up_half_in_three_years_while_revenue_lags_30_points_is_a_sign_owner_21_12_2026():
    """Bảng cân đối kế toán (Long Phan): long-term assets are capacity bought with CAPEX; when they grow by half in three years and revenue
    lags 30 points behind, the new capacity has not sold yet (depreciation and interest come first)."""
    q = report_quality(long_asset_years({"2022": 200, "2025": 400}, {"2022": 100, "2025": 150}, {"2022": 100, "2025": 120}), "Tài nguyên Cơ bản")
    s = sign(q, "long_assets_outpace_revenue")  # long-term assets 100 → 250 (+150%), revenue +20%
    assert s["label"] == "Tài sản dài hạn tăng mà doanh thu chưa theo" and s["flag"] is True
    assert "1,5 lần" in s["rule"] and "3 năm" in s["rule"] and "30 điểm %" in s["rule"]
    assert s["detail"] == ("Tài sản dài hạn (tổng tài sản − tài sản ngắn hạn) năm 2022: 100 tỷ, năm 2025: 250 tỷ (+150,0%); "
                           "doanh thu thuần năm 2022: 100 tỷ, năm 2025: 120 tỷ (+20,0%)")
    # revenue keeps up (+130%, 20 points behind), or the assets grew less than half: no sign
    assert sign(report_quality(long_asset_years({"2022": 200, "2025": 400}, {"2022": 100, "2025": 150}, {"2022": 100, "2025": 230}), "x"),
                "long_assets_outpace_revenue")["flag"] is False
    assert sign(report_quality(long_asset_years({"2022": 200, "2025": 290}, {"2022": 100, "2025": 150}, {"2022": 100, "2025": 100}), "x"),
                "long_assets_outpace_revenue")["flag"] is False
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["long_assets_outpace_revenue"] == 4


def test_long_term_assets_without_the_year_three_years_back_are_not_read():
    s = sign(report_quality(STRONG, "Công nghệ Thông tin"), "long_assets_outpace_revenue")
    assert s["flag"] is None and "2022" in s["detail"]


def profit_years(profit, minority=None, parent=None, deferred=None):
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    out["2025"].update(profit=str(profit * BN))
    for key, v in (("minority_profit", minority), ("npat_parent", parent), ("tax_deferred", deferred)):
        if v is not None:
            out["2025"][key] = str(v * BN)
    return {**STRONG, "annual": out}


def test_most_of_the_consolidated_profit_going_to_minority_shareholders_is_a_sign_owner_22_12_2026():
    """Báo cáo kết quả kinh doanh (Đọc BCTC, Long Phan): the parent's profit is what the shareholders own; from a fifth of the profit to
    non-controlling shareholders the consolidated figure looks better than theirs."""
    s = sign(report_quality(profit_years(200, minority=50, parent=150), "x"), "minority_profit")
    assert s["label"] == "Lãi hợp nhất chảy nhiều cho cổ đông thiểu số" and s["flag"] is True and "20%" in s["rule"]
    assert s["detail"] == "Năm 2025: LNST hợp nhất 200 tỷ, trong đó cổ đông không kiểm soát 50 tỷ (25,0%); LNST công ty mẹ 150 tỷ"
    assert sign(report_quality(profit_years(200, minority=30, parent=170), "x"), "minority_profit")["flag"] is False  # 15%
    assert sign(report_quality(profit_years(-20, minority=10, parent=-30), "x"), "minority_profit")["flag"] is None  # a loss
    missing = sign(report_quality(profit_years(200), "x"), "minority_profit")
    assert missing["flag"] is None and "lần cập nhật báo cáo tới" in missing["detail"]
    assert STEP_OF["minority_profit"] == STEP_OF["deferred_tax_profit"] == 3


def test_profit_propped_up_by_deferred_tax_income_is_a_sign_owner_22_12_2026():
    """A deferred tax benefit lowers the tax charge without cash: from a tenth of the profit after tax."""
    s = sign(report_quality(profit_years(200, deferred=-30), "x"), "deferred_tax_profit")
    assert s["label"] == "Lợi nhuận nhờ thuế hoãn lại" and s["flag"] is True and "10%" in s["rule"]
    assert s["detail"] == "Năm 2025: thu nhập thuế hoãn lại 30 tỷ (chi phí thuế TNDN hoãn lại −30 tỷ) trên LNST 200 tỷ: 15,0%"
    assert sign(report_quality(profit_years(200, deferred=-10), "x"), "deferred_tax_profit")["flag"] is False  # 5%
    assert sign(report_quality(profit_years(200, deferred=30), "x"), "deferred_tax_profit")["flag"] is False  # a deferred charge
    assert sign(report_quality(profit_years(-20, deferred=-30), "x"), "deferred_tax_profit")["flag"] is None


def test_a_share_of_profit_shifting_to_minority_shareholders_over_three_years_is_a_sign_owner_22_12_2026():
    """Lãi dịch dần sang cổ đông thiểu số: the share to non-controlling shareholders up ten points or more on three years before (both
    profitable), whatever its level; read on the store 22/12/2026: one ticker from about 2% to 36% in a year, five rose that much."""
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    out["2022"] = {**out["2023"], "profit": str(100 * BN), "minority_profit": str(2 * BN)}
    out["2025"].update(profit=str(200 * BN), minority_profit=str(30 * BN))
    record = {**STRONG, "annual": out}
    s = sign(report_quality(record, "x"), "minority_profit_shift")
    assert s["label"] == "Lãi dịch dần sang cổ đông thiểu số" and s["flag"] is True and "10 điểm" in s["rule"]
    assert s["detail"] == "Năm 2025: 15,0% LNST hợp nhất thuộc cổ đông không kiểm soát; năm 2022: 2,0% (tăng 13,0 điểm)"
    assert sign(report_quality(record, "x"), "minority_profit")["flag"] is False  # 15%: under the level, still shifting
    out["2022"]["minority_profit"] = str(6 * BN)
    assert sign(report_quality({**STRONG, "annual": out}, "x"), "minority_profit_shift")["flag"] is False  # 9 points
    out["2022"]["profit"] = str(-10 * BN)
    assert sign(report_quality({**STRONG, "annual": out}, "x"), "minority_profit_shift")["flag"] is None  # a loss three years before
    assert STEP_OF["minority_profit_shift"] == 3


def test_living_on_outside_money_three_years_running_is_a_sign_owner_22_12_2026():
    """Báo cáo lưu chuyển tiền tệ (Đọc BCTC, Long Phan): operations do not pay for the investing (CFO + CFI below nought) and borrowing or
    issuing fills the gap (CFF above nought), each of the three latest years."""
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    for y, (o, i, f) in {"2023": (50, -120, 80), "2024": (-20, -60, 90), "2025": (40, -50, 15)}.items():
        out[y].update(cfo=str(o * BN), cfi=str(i * BN), cff=str(f * BN))
    s = sign(report_quality({**STRONG, "annual": out}, "x"), "outside_funding")
    assert s["label"] == "Sống nhờ tài trợ bên ngoài" and s["flag"] is True and "3 năm" in s["rule"]
    assert s["detail"] == ("2023: CFO 50 tỷ, CFI −120 tỷ, CFF 80 tỷ · 2024: CFO −20 tỷ, CFI −60 tỷ, CFF 90 tỷ · "
                           "2025: CFO 40 tỷ, CFI −50 tỷ, CFF 15 tỷ")
    out["2025"].update(cfi=str(-30 * BN))  # operations pay for 2025's investing
    assert sign(report_quality({**STRONG, "annual": out}, "x"), "outside_funding")["flag"] is False
    assert sign(report_quality(STRONG, "x"), "outside_funding")["flag"] is None
    assert STEP_OF["outside_funding"] == 1


def test_paying_suppliers_later_while_short_of_cash_is_a_sign_owner_22_12_2026():
    """Bộ chỉ số hoạt động (bài Vòng quay tài sản và chu kỳ tạo tiền), the bad side of DPO: days payable up 30 or more on the year before,
    in a year with operating cash flow below nought and cash with short-term investments under short-term borrowings."""
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    for y, (cogs, pay) in {"2023": (64, 10), "2024": (71, 10), "2025": (85, 40)}.items():
        out[y].update(cogs=str(cogs * BN), payables_st=str(pay * BN), cash=str(5 * BN), st_investments=str(2 * BN), st_debt=str(20 * BN))
    out["2025"].update(cfo=str(-3 * BN))
    s = sign(report_quality({**STRONG, "annual": out}, "x"), "supplier_stretch")
    # DPO 2024: 10 / 71 × 365 = 51 days; 2025: 25 / 85 × 365 = 107 days
    assert s["label"] == "Kéo dài trả người bán khi thiếu tiền" and s["flag"] is True
    assert s["detail"] == ("Năm 2025: số ngày trả người bán 107 ngày (năm 2024: 51 ngày, tăng 56 ngày); dòng tiền kinh doanh −3 tỷ; "
                           "tiền và đầu tư ngắn hạn 7 tỷ dưới vay ngắn hạn 20 tỷ")
    assert "30 ngày" in s["rule"]
    assert STEP_OF["supplier_stretch"] == 1
    out["2025"].update(cfo=str(3 * BN))  # cash from operations: a stronger hand with suppliers, not a sign
    assert sign(report_quality({**STRONG, "annual": out}, "x"), "supplier_stretch")["flag"] is False
    out["2025"].update(cfo=str(-3 * BN), cash=str(30 * BN))  # cash covers the short-term borrowings
    assert sign(report_quality({**STRONG, "annual": out}, "x"), "supplier_stretch")["flag"] is False
    missing = sign(report_quality(STRONG, "x"), "supplier_stretch")
    assert missing["flag"] is None and missing["detail"] == "Cần giá vốn và phải trả người bán ngắn hạn 2023–2025 (có sau lần cập nhật báo cáo tới)"


def test_inventory_piling_up_faster_than_sales_is_a_sign_owner_22_12_2026():
    """Bài Chỉ số hoạt động HPG (22/12/2026): days in inventory up 30 or more on the year before, with inventory growing at least 20 share
    points faster than revenue: goods not selling, or costs held in the stock; a point to read the inventory note, no verdict."""
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    for y, (cogs, inv) in {"2023": (64, 10), "2024": (71, 10), "2025": (85, 30)}.items():
        out[y].update(cogs=str(-cogs * BN), inventory=str(inv * BN))
    s = sign(report_quality({**STRONG, "annual": out}, "x"), "inventory_piling")
    # DIO 2024: 10 / 71 × 365 = 51 days; 2025: 20 / 85 × 365 = 86 days (85,9 − 51,4 = 34,5, rounded 34); inventory +200%, revenue +22,2%
    assert s["label"] == "Tồn kho phình nhanh hơn doanh thu" and s["flag"] is True
    assert s["detail"] == "Năm 2025: số ngày tồn kho 86 ngày (năm 2024: 51 ngày, tăng 34 ngày); tồn kho +200,0%, doanh thu +22,2%"
    assert "30 ngày" in s["rule"] and "20 điểm %" in s["rule"]
    assert STEP_OF["inventory_piling"] == 3
    out["2025"].update(revenue=str(300 * BN))  # sales grew with the stock: not a sign
    assert sign(report_quality({**STRONG, "annual": out}, "x"), "inventory_piling")["flag"] is False
    out["2025"].update(revenue=str(110 * BN), inventory=str(16 * BN))  # DIO 2025: 13 / 85 × 365 = 56 days, up 5: not a sign
    assert sign(report_quality({**STRONG, "annual": out}, "x"), "inventory_piling")["flag"] is False
    missing = sign(report_quality(STRONG, "x"), "inventory_piling")
    assert missing["flag"] is None and missing["detail"] == "Cần giá vốn và hàng tồn kho 2023–2025, doanh thu 2024–2025"


def test_debt_signs_name_the_cash_ratio_when_the_quarter_has_it_owner_22_12_2026():
    """Bài Bộ chỉ số thanh khoản (owner, 22/12/2026): both debt signs say (tiền + tương đương tiền) ÷ nợ ngắn hạn beside their own figures,
    with no threshold; a quarter without the lines keeps the detail as it was."""
    due = q4("debt_due_large", quarters=due_quarters(current_liabilities=2000))
    assert due["detail"].endswith("; bằng 15,0% tổng tài sản 6.000 tỷ; thanh toán bằng tiền (tiền ÷ nợ ngắn hạn 2.000 tỷ) 0,20 lần; đầu tư ngắn hạn từ 2026 có thể gồm cả khoản cho vay (Thông tư 99), không chắc rút được như tiền gửi")
    dry = q4("debt_due_large", quarters=due_quarters(cash=0, st_investments=0, current_liabilities=2000))
    assert dry["detail"].endswith("thanh toán bằng tiền (tiền ÷ nợ ngắn hạn 2.000 tỷ) 0,00 lần")
    assert "thanh toán bằng tiền" not in q4("debt_due_large", quarters=due_quarters(st_debt=250, current_liabilities=2000))["detail"]
    funding = q4("short_funds_long", quarters=funding_quarters(cash=50))
    assert "(hệ số thanh toán hiện hành 0,80 lần, thanh toán bằng tiền 0,05 lần)" in funding["detail"]
    assert "thanh toán bằng tiền" not in q4("short_funds_long", quarters=funding_quarters())["detail"]


def liquidity_years(rows: dict) -> dict:
    """Four years in tỷ of current assets, inventory, cash, short-term investments, current liabilities."""
    keys = ("current_assets", "inventory", "cash", "st_investments", "current_liabilities")
    out = {y: dict(r) for y, r in STRONG["annual"].items()} | {"2022": year(70, 14, 3, 95, 45, 40, 30, 9, 4)}
    for y, r in rows.items():
        out[y] = {k: v for k, v in out[y].items() if k not in keys} | {k: str(v * BN) for k, v in zip(keys, r) if v is not None}
    return {**STRONG, "annual": {y: r for y, r in out.items() if y in rows or y == "2025"}}


def test_liquidity_falling_three_years_in_two_ratios_owner_22_12_2026():
    """Bài Chỉ số thanh khoản HPG (owner, 22/12/2026): read the ratios as a time series; at least two of hiện hành, nhanh, tức thời falling
    each of the last three years is a sign (HPG tức thời 0,55 → 0,48 → 0,34 → 0,30 in 2022–2025)."""
    falling = liquidity_years({"2022": (129, 55, 8, 26, 100), "2023": (116, 48, 12, 22, 100), "2024": (115, 61, 7, 19, 100),
                               "2025": (110, 56, 8, 19, 100)})
    s = sign(report_quality(falling, "x"), "liquidity_falling")
    assert s["label"] == "Khả năng thanh toán giảm 3 năm liền" and s["flag"] is False  # only one ratio falls each year
    assert s["detail"] == ("Năm 2022–2025: thanh toán hiện hành 1,29 → 1,16 → 1,15 → 1,10; nhanh 0,74 → 0,68 → 0,54 → 0,54; "
                           "tức thời 0,34 → 0,34 → 0,26 → 0,27; giảm cả 3 năm: hiện hành")
    from investment_agent.valuation.quality import STEP_OF
    assert STEP_OF["liquidity_falling"] == 1 and "hai trong ba" in s["rule"]
    two = liquidity_years({"2022": (129, 55, 40, 26, 100), "2023": (116, 48, 30, 22, 100), "2024": (115, 50, 20, 19, 100),
                           "2025": (110, 40, 10, 19, 100)})
    s = sign(report_quality(two, "x"), "liquidity_falling")
    assert s["flag"] is True and s["detail"].endswith("giảm cả 3 năm: hiện hành, tức thời")
    short = sign(report_quality(liquidity_years({"2023": (1, 0, 0, 0, 1), "2024": (1, 0, 0, 0, 1), "2025": (1, 0, 0, 0, 1)}), "x"),
                 "liquidity_falling")
    assert short["flag"] is None and short["detail"] == "Cần tài sản ngắn hạn và nợ ngắn hạn 2022–2025"


def leverage_years(rows: dict) -> dict:
    """Four years in tỷ of short and long borrowings, cash, short-term investments, total equity."""
    keys = ("st_debt", "lt_debt", "cash", "st_investments", "equity")
    out = {y: dict(r) for y, r in STRONG["annual"].items()} | {"2022": year(70, 14, 3, 95, 45, 40, 30, 9, 4)}
    for y, r in rows.items():
        out[y] = {k: v for k, v in out[y].items() if k not in keys} | {k: str(v * BN) for k, v in zip(keys, r) if v is not None}
    return {**STRONG, "annual": {y: r for y, r in out.items() if y in rows or y == "2025"}}


def test_leverage_rising_three_years_while_borrowing_net_owner_23_12_2026():
    """Bài Chỉ số cấu trúc vốn HPG (owner, 23/12/2026): nợ vay ròng ÷ vốn chủ up each of the last three years and above nought at the end."""
    rising = leverage_years({"2022": (300, 100, 100, 100, 1000), "2023": (400, 100, 100, 100, 1000), "2024": (500, 150, 100, 100, 1000),
                             "2025": (600, 200, 100, 100, 1000)})
    s = sign(report_quality(rising, "x"), "leverage_rising")
    assert s["label"] == "Đòn bẩy ròng tăng 3 năm liền" and s["flag"] is True
    assert s["detail"] == "Năm 2022–2025: nợ vay ròng ÷ vốn chủ 0,20 → 0,30 → 0,45 → 0,60; D/E năm 2025 0,80 lần"
    assert STEP_OF["leverage_rising"] == 1 and "còn dương" in s["rule"]
    cash_rich = leverage_years({"2022": (100, 0, 500, 100, 1000), "2023": (200, 0, 500, 100, 1000), "2024": (300, 0, 500, 100, 1000),
                                "2025": (400, 0, 500, 100, 1000)})
    assert sign(report_quality(cash_rich, "x"), "leverage_rising")["flag"] is False  # rising, still more cash than borrowings
    dip = leverage_years({"2022": (300, 100, 100, 100, 1000), "2023": (200, 100, 100, 100, 1000), "2024": (500, 150, 100, 100, 1000),
                          "2025": (600, 200, 100, 100, 1000)})
    assert sign(report_quality(dip, "x"), "leverage_rising")["flag"] is False
    short = leverage_years({"2022": (300, 100, 100, 100, 0), "2023": (400, 100, 100, 100, 1000), "2024": (500, 150, 100, 100, 1000),
                            "2025": (600, 200, 100, 100, 1000)})
    s = sign(report_quality(short, "x"), "leverage_rising")
    assert s["flag"] is None and s["detail"] == "Cần vay, tiền, đầu tư tài chính ngắn hạn và vốn chủ dương 2022–2025"


def dividend_years(rows: dict) -> dict:
    """Three years in tỷ of dividends paid (negative, as the cash flow gives it), consolidated profit, its non-controlling part."""
    keys = ("dividends_paid", "profit", "minority_profit")
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    for y, r in rows.items():
        out[y] = {k: v for k, v in out[y].items() if k not in keys} | {k: str(v * BN) for k, v in zip(keys, r) if v is not None}
    return {**STRONG, "annual": out}


def test_dividends_over_profit_across_three_years_owner_23_12_2026():
    """Bài Cấu trúc vốn (mục tỷ lệ trả cổ tức; owner, 23/12/2026): cash dividends paid over three years above the parent's profit of
    those years; three years so that a dividend paid the year after it was earned evens out."""
    over = dividend_years({"2023": (-100, 85, 5), "2024": (-100, 60, 0), "2025": (-100, 50, 0)})
    s = sign(report_quality(over, "x"), "dividends_over_profit")
    assert s["label"] == "Chia cổ tức tiền vượt lợi nhuận 3 năm" and s["flag"] is True
    assert s["detail"] == ("Năm 2023–2025: cổ tức tiền đã trả 300 tỷ, LNST công ty mẹ 190 tỷ (cổ tức bằng 157,9% lợi nhuận); "
                           "từng năm 100 tỷ / 80 tỷ, 100 tỷ / 60 tỷ, 100 tỷ / 50 tỷ")
    assert STEP_OF["dividends_over_profit"] == 1 and "3 năm" in s["rule"]
    assert sign(report_quality(dividend_years({"2023": (-100, 200, 0), "2024": (-150, 60, 0), "2025": (0, 50, 0)}), "x"),
                "dividends_over_profit")["flag"] is False  # one year above, three years below
    assert sign(report_quality(dividend_years({"2023": (0, -50, 0), "2024": (0, -60, 0), "2025": (0, 10, 0)}), "x"),
                "dividends_over_profit")["flag"] is False  # no cash dividend, losses or not
    short = sign(report_quality(dividend_years({"2023": (-100, 85, None), "2024": (-100, 60, 0), "2025": (-100, 50, 0)}), "x"),
                 "dividends_over_profit")
    assert short["flag"] is None and short["detail"] == "Cần cổ tức đã trả, LNST và phần cổ đông không kiểm soát 2023–2025"


def ebitda_year(st, lt, cash, sti, pbt, interest, depreciation) -> dict:
    """The latest year in tỷ: borrowings, cash, short-term investments, and the profit before tax, interest and depreciation of EBITDA."""
    keys = ("st_debt", "lt_debt", "cash", "st_investments", "pbt", "interest", "depreciation")
    out = {y: dict(r) for y, r in STRONG["annual"].items()}
    out["2025"] |= {k: str(v * BN) for k, v in zip(keys, (st, lt, cash, sti, pbt, interest, depreciation)) if v is not None}
    return {**STRONG, "annual": out}


def test_net_debt_over_ebitda_from_three_years_owner_23_12_2026():
    """Bài Chỉ số cấu trúc vốn HPG (owner, 23/12/2026): the years of EBITDA the net borrowings take to repay, from three; borrowing net with
    EBITDA at or below nought cannot be repaid from it at all."""
    s = sign(report_quality(ebitda_year(300, 200, 50, 50, 60, 20, 20), "x"), "net_debt_ebitda_high")
    assert s["label"] == "Nợ vay ròng ÷ EBITDA cao" and s["flag"] is True
    assert s["detail"] == "Năm 2025: nợ vay ròng 400 tỷ, EBITDA 100 tỷ (LNTT + lãi vay + khấu hao): 4,00 năm EBITDA để trả hết nợ gốc"
    assert STEP_OF["net_debt_ebitda_high"] == 1 and "từ 3" in s["rule"]
    assert sign(report_quality(ebitda_year(300, 200, 50, 50, 100, 20, 20), "x"), "net_debt_ebitda_high")["flag"] is False  # 400 ÷ 140
    rich = sign(report_quality(ebitda_year(100, 0, 200, 50, 10, 5, 5), "x"), "net_debt_ebitda_high")
    assert rich["flag"] is False and rich["detail"] == "Năm 2025: tiền và đầu tư tài chính ngắn hạn 250 tỷ nhiều hơn nợ vay 100 tỷ"
    loss = sign(report_quality(ebitda_year(300, 200, 50, 50, -80, 20, 20), "x"), "net_debt_ebitda_high")
    assert loss["flag"] is True and loss["detail"].endswith("EBITDA −40 tỷ (LNTT + lãi vay + khấu hao): EBITDA không dương, không trả được nợ gốc từ EBITDA")
    short = sign(report_quality(ebitda_year(300, 200, 50, 50, 60, None, 20), "x"), "net_debt_ebitda_high")
    assert short["flag"] is None and short["detail"] == "Thiếu vay, tiền, đầu tư tài chính ngắn hạn, LNTT, lãi vay hoặc khấu hao năm 2025"


def test_a_year_with_two_annual_reports_is_named_when_a_sign_lacks_it_owner_23_12_2026():
    """Two annual reports for one year on VNDirect (dated 30/06 and 31/12) are a conflict, no figure chosen; a sign left unassessed by it
    says so (owner, 23/12/2026), and a year outside the sign's window is not named."""
    short = leverage_years({"2022": (300, 100, 100, 100, 1000), "2023": (None, None, None, None, None), "2024": (500, 150, 100, 100, 1000),
                            "2025": (600, 200, 100, 100, 1000)})
    statements = {"quarters": {}, "years_conflicts": [{"period": "2023", "line": "equity", "values": ["1", "2"]},
                                                      {"period": "2023", "line": "cash", "values": ["3", "4"]},
                                                      {"period": "2012", "line": "cash", "values": ["3", "4"]}]}
    s = sign(report_quality(short, "x", quarters=statements), "leverage_rising")
    assert s["flag"] is None and s["detail"] == ("Cần vay, tiền, đầu tư tài chính ngắn hạn và vốn chủ dương 2022–2025; năm 2023 VNDirect có "
                                                 "số mâu thuẫn (hai số khác nhau cho cùng một dòng, không chọn số nào)")
    assert "mâu thuẫn" not in sign(report_quality(short, "x"), "leverage_rising")["detail"]
    assert "mâu thuẫn" not in sign(report_quality(short, "x", quarters={"quarters": {}, "years_conflicts": [
        {"period": "2012", "line": "cash", "values": ["3", "4"]}]}), "leverage_rising")["detail"]


def borrowed_statements(rows: dict) -> dict:
    """The stored statements' years in tỷ: dividends paid (negative), CFO, capex (negative), parent profit, short and long borrowings."""
    keys = ("dividends_paid", "cfo", "capex", "npat_parent", "st_debt", "lt_debt")
    return {"quarters": {}, "years": {y: {k: str(v * BN) for k, v in zip(keys, r) if v is not None} for y, r in rows.items()}}


def test_dividends_borrowed_over_three_years_owner_23_12_2026():
    """Bài Cấu trúc vốn, tỷ lệ trả cổ tức (owner, 23/12/2026): three years of cash dividends above free cash flow (CFO − capex), borrowings
    up by at least the shortfall, and dividends from 30% of the parent's profit."""
    base = (0, 0, 0, 0, 300, 100)
    borrowed = borrowed_statements({"2022": base, "2023": (-40, 50, -60, 100, 350, 100), "2024": (-40, 40, -60, 100, 400, 100),
                                    "2025": (-40, 30, -50, 100, 480, 100)})
    s = sign(report_quality(STRONG, "x", quarters=borrowed), "borrowed_dividends")
    assert s["label"] == "Vay để chia cổ tức" and s["flag"] is True
    assert s["detail"] == ("Năm 2023–2025: cổ tức tiền đã trả 120 tỷ, dòng tiền tự do (CFO − capex) −50 tỷ, thiếu 170 tỷ; nợ vay tăng "
                           "180 tỷ (cuối 2022 → cuối 2025); cổ tức bằng 40,0% LNST công ty mẹ 3 năm")
    assert STEP_OF["borrowed_dividends"] == 1 and "30%" in s["rule"]
    small = borrowed_statements({"2022": base, "2023": (-10, 50, -60, 100, 350, 100), "2024": (-10, 40, -60, 100, 400, 100),
                                 "2025": (-5, 30, -50, 100, 430, 100)})
    assert sign(report_quality(STRONG, "x", quarters=small), "borrowed_dividends")["flag"] is False  # 25 tỷ is 8,3% of the profit
    funded = borrowed_statements({"2022": base, "2023": (-40, 50, -60, 100, 300, 100), "2024": (-40, 40, -60, 100, 310, 100),
                                  "2025": (-40, 30, -50, 100, 320, 100)})
    assert sign(report_quality(STRONG, "x", quarters=funded), "borrowed_dividends")["flag"] is False  # borrowings up 20, short 170
    short = borrowed_statements({"2022": base, "2023": (-40, 50, None, 100, 350, 100), "2024": (-40, 40, -60, 100, 400, 100),
                                 "2025": (-40, 30, -50, 100, 430, 100)})
    s = sign(report_quality(STRONG, "x", quarters=short), "borrowed_dividends")
    assert s["flag"] is None and s["detail"] == "Cần cổ tức đã trả, CFO, capex, LNST công ty mẹ 2023–2025 và vay cuối 2022–2025"
    assert "borrowed_dividends" not in {x["id"] for x in report_quality(STRONG, "x")["signs"]}  # no stored statements, no sign


def test_a_report_whose_year_ends_in_june_is_checked_against_the_four_quarters_of_that_year_owner_23_12_2026():
    """Lợi nhuận đối chiếu theo năm tài chính: VNDirect's year is the calendar year; a report ending 30/06/2025 is set against Q3/2024–Q2/2025."""
    rec = {"annual": {"2025": {"profit": "999"}, "2024": {"profit": "888"}}}
    quarters = {"quarters": {"2024-Q3": {"npat": "10"}, "2024-Q4": {"npat": "20"}, "2025-Q1": {"npat": "30"}, "2025-Q2": {"npat": "40"},
                             "2023-Q4": {"npat": "1"}, "2024-Q1": {"npat": "2"}, "2024-Q2": {"npat": "3"}}, "years": {}}
    june = lambda nam, value, end: {**checked_year(nam, value, unit=None), "ket_thuc": end}  # noqa: E731
    audit = {"years": [june("2024", "100", {"ngay": 30, "thang": 6, "nam": 2025}),  # CafeF's year is the one it starts in
                       june("2023", "7", {"ngay": 30, "thang": 6, "nam": 2024})],  # Q3/2023 missing
             "qualified_streak": 0, "fiscal_year_end": {"ngay": 30, "thang": 6, "nam": "2024"}}
    s = {x["id"]: x for x in report_quality(rec, "Thực phẩm và đồ uống", audit=audit, quarters=quarters)["signs"]}["audited_profit"]
    assert s["flag"] is False
    assert s["detail"] == ("Năm tài chính kết thúc 30/06/2025: khớp, lãi 0,0 tỷ (trang 11, trang không ghi đơn vị: khớp khi tính theo đồng; "
                           "VNDirect cộng 4 quý Q3/2024–Q2/2025); năm tài chính kết thúc 30/06/2024: không đối chiếu được, VNDirect thiếu quý Q3/2023")
    wrong = {**audit, "years": [june("2024", "101", {"ngay": 30, "thang": 6, "nam": 2025})]}
    s = {x["id"]: x for x in report_quality(rec, "Thực phẩm và đồ uống", audit=wrong, quarters=quarters)["signs"]}["audited_profit"]
    assert s["flag"] is None and "không đối chiếu được" in s["detail"]  # no unit on the page and no digit-for-digit match
    blind = {**audit, "years": [june("2024", "100", None)]}  # the company's year ends in June but this report's own end is not read
    s = {x["id"]: x for x in report_quality(rec, "Thực phẩm và đồ uống", audit=blind, quarters=quarters)["signs"]}["audited_profit"]
    assert s["flag"] is None and s["detail"] == "Năm 2024: không đối chiếu được, không đọc được ngày kết thúc năm trên trang báo cáo"


def test_a_company_whose_year_ends_in_june_is_judged_on_its_own_years_and_its_own_last_quarter_owner_23_12_2026():
    """Chất lượng báo cáo theo năm tài chính: the years are built from four quarters Q3–Q2 and named by the year they end in; the signs
    that read the last quarter of the year read Q2 (the quarter the books close), and their quarters are named as on the calendar."""
    b = 10**9
    cal = {"2023-Q3": -5, "2023-Q4": -5, "2024-Q1": -5, "2024-Q2": 30,  # the year to 30/06/2024: three quarters lost, Q2 rescues it
           "2024-Q3": 10, "2024-Q4": 10, "2025-Q1": 10, "2025-Q2": 10}
    quarters = {"quarters": {p: {"npat": str(v * b), "revenue": str(100 * b), "total_assets": str(1000 * b), "equity": str(500 * b),
                                 "fin_income": str(b), "pbt": str(v * b)} for p, v in cal.items()},
                "years": {"2024": {"npat": str(999 * b)}}, "years_conflicts": [{"period": "2024", "line": "eps", "values": ["1", "2"]}]}
    audit = {"years": [], "qualified_streak": 0, "ban_nien": [], "fiscal_year_end": {"ngay": 30, "thang": 6, "nam": "2025"}}
    record = {"annual": {"2024": {"profit": str(999 * b), "revenue": str(400 * b)}},
              "share_issues": [{"date": "2024-08-01", "kind": "raise", "ratio": "0.1"}]}  # in the year to 30/06/2025
    out = report_quality(record, "Thực phẩm và đồ uống", audit=audit, quarters=quarters)
    assert out["f_score"]["year"] == "2025"
    issue = next(c for c in out["f_score"]["criteria"] if c["id"] == "no_issue")
    assert issue["passed"] is False  # the raise of 01/08/2024 falls in the year to 30/06/2025
    assert out["fiscal_note"].startswith("Năm tài chính của công ty kết thúc 30/06: các năm ở đây là năm tài chính")
    out24 = report_quality(record, "Thực phẩm và đồ uống", audit=audit, quarters={**quarters, "quarters": {p: f for p, f in quarters["quarters"].items()
                                                                                                         if p <= "2024-Q2"}})
    rescue = {s["id"]: s for s in out24["signs"]}["q4_rescue"]
    assert rescue["flag"] is True
    assert rescue["detail"].startswith("Năm 2024: 9 tháng lỗ 15 tỷ, quý 4 NTC lãi 30 tỷ, cả năm lãi 15 tỷ") and "quý 4 NTC" in rescue["rule"]
    assert report_quality(record, "Thực phẩm và đồ uống", quarters=quarters)["f_score"]["year"] == "2024"  # no year end read: calendar years


def test_the_quarters_a_sign_names_are_named_back_as_on_the_calendar():
    from investment_agent.valuation.quality import _fiscal_text
    june = {"ngay": 30, "thang": 6}
    assert _fiscal_text("Quý 1/2027 lãi 156 tỷ; Q4/2026; quý 3/2025; quý 4 và Quý 1 năm sau", june) == (
        "Q3/2026 lãi 156 tỷ; Q2/2026; Q1/2025; quý 4 NTC và Quý 1 NTC năm sau")


def test_a_june_company_takes_the_notes_of_its_own_year_from_the_quarters_that_agreed_owner_23_12_2026():
    """Cash on hand at the closing quarter, the notes' interest and dividends added over the four quarters; a year missing one is left out."""
    from investment_agent.valuation.quality import _fiscal_inputs
    b = 10**9
    quarters = {"quarters": {p: {"npat": str(b)} for p in ("2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2")}}
    notes = {p: {"cash_on_hand": str(i * b), "cash_notes_total": str(100 * b), "fin_interest": str(b), "fin_dividends": "0", "fin_bond_interest": "0"}
             for i, p in enumerate(("2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2"), 1)}
    rec, _ = _fiscal_inputs({"notes_quarters": notes}, quarters, {"ngay": 30, "thang": 6})
    a = rec["annual"]["2025"]
    assert (a["cash_on_hand"], a["cash_notes_total"]) == (str(4 * b), str(100 * b))  # Q2/2025, the quarter the books close
    assert (a["fin_interest"], a["fin_dividends"], a["fin_bond_interest"]) == (str(4 * b), "0", "0")
    del notes["2024-Q4"]
    a = _fiscal_inputs({"notes_quarters": notes}, quarters, {"ngay": 30, "thang": 6})[0]["annual"]["2025"]
    assert "fin_interest" not in a and a["cash_on_hand"] == str(4 * b)  # three quarters of interest are not a year


def test_a_june_companys_missing_notes_say_which_quarters_and_why_owner_23_12_2026():
    b = 10**9
    cal = ("2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2")
    quarters = {"quarters": {p: {"npat": str(b), "pbt": str(b), "invest_gain": str(-b), "revenue": str(10 * b)} for p in cal}}
    ok = {"fin_interest": "0", "fin_dividends": "0", "fin_bond_interest": "0"}
    record = {"annual": {}, "notes_quarters": {"2024-Q3": ok, "2025-Q1": ok},
              "notes_quarters_off": {"2024-Q4": {"fin": "lech", "cash": "lech"}, "2025-Q2": {"fin": "thieu", "cash": "thieu"}}}
    audit = {"years": [], "qualified_streak": 0, "ban_nien": [], "fiscal_year_end": {"ngay": 30, "thang": 6, "nam": "2025"}}
    signs = {s["id"]: s for s in report_quality(record, "Thực phẩm và đồ uống", audit=audit, quarters=quarters)["signs"]}
    assert signs["one_off_investment_gain"]["flag"] is None
    assert signs["one_off_investment_gain"]["detail"] == (
        "Năm 2025: không cộng được lãi tiền gửi, cho vay, cổ tức của năm tài chính từ thuyết minh (Vietcap): Q4/2024 lệch doanh thu tài chính "
        "VNDirect cùng quý, Q2/2025 thuyết minh chưa có đủ số")
    assert signs["cash_on_hand"]["detail"] == (
        "Năm 2025: không có tiền mặt tại quỹ của quý chốt sổ từ thuyết minh (Vietcap): Q2/2025 thuyết minh chưa có đủ số")


def test_quarters_left_out_for_the_same_reason_are_named_together():
    from investment_agent.valuation.quality import _note_gaps
    off = {p: {"fin": "lech"} for p in ("2024-Q3", "2024-Q4", "2025-Q1")}
    sign = {"id": "one_off_investment_gain", "flag": None, "detail": "Thiếu thuyết minh lãi tiền gửi, cho vay, cổ tức năm 2025 (Vietcap)"}
    out = _note_gaps({"signs": [sign]}, {"notes_quarters": {}, "notes_quarters_off": off}, {"ngay": 30, "thang": 6})
    assert out["signs"][0]["detail"].endswith(": Q3/2024, Q4/2024, Q1/2025 lệch doanh thu tài chính VNDirect cùng quý, Q2/2025 thuyết minh chưa có quý này")


def test_a_parent_only_report_is_not_set_against_vndirects_consolidated_profit_owner_23_12_2026():
    """SBT's year to 30/06/2025: CafeF has only the parent company's statements (817 tỷ), VNDirect the group's (834 tỷ)."""
    rec = {"annual": {"2025": {"profit": "834"}}}
    row = {**checked_year("2025", "834", unit=1), "tieu_de": "Báo cáo tài chính công ty mẹ năm 2025 (đã kiểm toán)"}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit={"years": [row], "qualified_streak": 0})["signs"]}["audited_profit"]
    assert s["flag"] is None
    assert s["detail"] == ("Năm 2025: không đối chiếu được, BCTC đã lưu là bản công ty mẹ (CafeF chưa có bản hợp nhất năm này), "
                           "còn VNDirect là số hợp nhất")
    both = {**checked_year("2025", "834", unit=1), "tieu_de": "Báo cáo tài chính hợp nhất công ty mẹ và các công ty con năm 2025"}
    s = {x["id"]: x for x in report_quality(rec, "Thép", audit={"years": [both], "qualified_streak": 0})["signs"]}["audited_profit"]
    assert s["flag"] is False


def test_a_notes_year_left_out_says_how_far_it_was_from_vndirects_owner_23_12_2026():
    b = 10**9
    rec = {"annual": {"2025": {"profit": str(5 * b), "pbt": str(6 * b), "invest_gain": str(-b), "revenue": str(10 * b)}},
           "notes_years_off": {"2025": {"cash": {"notes": str(496 * b), "vndirect": str(500 * b)}, "fin": {"notes": str(1421 * b), "vndirect": str(1500 * b)}}}}
    signs = {s["id"]: s for s in report_quality(rec, "Thép")["signs"]}
    assert signs["cash_on_hand"]["flag"] is None and signs["cash_on_hand"]["detail"] == (
        "Năm 2025: thuyết minh (Vietcap) ghi tiền và tương đương tiền 496 tỷ, BCTC năm VNDirect 500 tỷ (lệch 4 tỷ): không dùng thuyết minh năm này")
    assert signs["one_off_investment_gain"]["flag"] is None and signs["one_off_investment_gain"]["detail"] == (
        "Năm 2025: các phần doanh thu tài chính của thuyết minh (Vietcap) cộng 1.421 tỷ, BCTC năm VNDirect 1.500 tỷ (lệch 79 tỷ): không dùng "
        "thuyết minh năm này")


def test_interest_from_the_audited_note_reads_the_one_off_sign_and_says_where_owner_23_12_2026():
    """Thuyết minh doanh thu tài chính từ kho toàn văn BCTC: a year whose Vietcap notes were left out takes the audited note's interest and
    dividends (fin_received_bctc), named with the statement's year and page."""
    def sign(cach):
        rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"],
               "notes_years_bctc": {"2025": {"nam": "2025", "trang": 44, "cach": cach}}}
        rec["annual"]["2025"].update(invest_gain=str(-200.5 * BN), associates="0", pbt=str(240.8 * BN), fin_received_bctc=str(100.3 * BN))
        return next(s for s in report_quality(rec, "Thép")["signs"] if s["id"] == "one_off_investment_gain")
    s = sign("cong")
    assert s["flag"] is True
    assert s["detail"] == ("Năm 2025: lãi từ hoạt động đầu tư trên lưu chuyển tiền tệ 201 tỷ, trừ lãi công ty liên kết 0 tỷ và lãi tiền gửi, "
                           "cho vay, cổ tức 100 tỷ (thuyết minh doanh thu tài chính, BCTC năm 2025 đã kiểm toán, trang 44) còn 100 tỷ, "
                           "bằng 41,6% lợi nhuận trước thuế 241 tỷ")
    assert "(thuyết minh doanh thu tài chính, BCTC năm 2025 đã kiểm toán, trang 44; bằng số Vietcap)" in sign("vietcap")["detail"]


# --- 25/12/2026: chặn phần trừ theo thuyết minh, và năm tài chính đọc từ BCTC ---
def _paper(**row):
    base = dict(pbt=str(240 * BN), fin_income=str(214 * BN), interest_received=str(91 * BN), invest_gain=str(-200 * BN), associates="0",
                fin_received_bctc=str(100 * BN))
    rec = {"annual": {k: dict(v) for k, v in STRONG["annual"].items()}, "share_issues": STRONG["share_issues"]}
    rec["annual"]["2025"].update({**base, **row})
    return {s["id"]: s for s in report_quality(rec, "Thép")["signs"]}


def test_a_gain_booked_in_other_income_does_not_leave_financial_income_owner_25_12_2026():
    """NKG 2025: 100 tỷ from handing leased land back and selling fixed assets sits in other income; the note has no sale of an investment."""
    signs = _paper(fin_sale_cap="0")
    assert signs["paper_income"]["flag"] is True and "không kể" not in signs["paper_income"]["detail"]
    assert "(42,5%)" in signs["paper_income"]["detail"]
    assert signs["one_off_investment_gain"]["flag"] is True  # still a one-off gain of the year
    assert "không kể 40 tỷ lãi bán khoản đầu tư còn 174 tỷ" in _paper(fin_sale_cap=str(40 * BN))["paper_income"]["detail"]
    assert "không kể 100 tỷ" in _paper(fin_sale_cap=str(900 * BN))["paper_income"]["detail"]  # never more than the gain
    assert "không kể 100 tỷ" in _paper()["paper_income"]["detail"]  # without the notes' figure, as before
    assert "không kể" not in _paper(fin_sale_cap=str(-5 * BN))["paper_income"]["detail"]


def test_a_june_companys_year_takes_the_audited_note_where_its_quarters_differ_owner_25_12_2026():
    cal = ("2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2")
    quarters = {"quarters": {p: {"npat": str(200 * BN), "pbt": str(250 * BN), "invest_gain": str(-100 * BN), "associates": "0",
                                 "revenue": str(900 * BN), "fin_income": str(101 * BN), "interest_received": str(20 * BN)} for p in cal}}
    record = {"annual": {}, "notes_quarters": {}, "notes_quarters_off": {p: {"fin": "lech"} for p in cal},
              "notes_quarters_sale": {p: "0" for p in cal},
              "notes_fiscal_bctc": {"2026": {"received": str(300 * BN), "nam": "2026", "trang": 58, "cach": "cong"}}}
    audit = {"years": [], "qualified_streak": 0, "ban_nien": [], "fiscal_year_end": {"ngay": 30, "thang": 6, "nam": "2026"}}
    signs = {s["id"]: s for s in report_quality(record, "Xây dựng và Vật liệu", audit=audit, quarters=quarters)["signs"]}
    one = signs["one_off_investment_gain"]
    assert one["flag"] is False and "300 tỷ (thuyết minh doanh thu tài chính, BCTC năm 2026 đã kiểm toán, trang 58) còn 100 tỷ" in one["detail"]
    assert "không kể" not in signs["paper_income"]["detail"]  # the four quarters' own notes show no sale


def net_debt_statements(rows: dict) -> dict:
    """Stored statements' years in tỷ: CFO, capex (negative), short borrowings, cash; equity 1.000."""
    return {"quarters": {}, "years": {y: {**{k: str(v * BN) for k, v in zip(("cfo", "capex", "st_debt", "cash"), r) if v is not None},
                                          "lt_debt": "0", "st_investments": "0", "equity": str(1000 * BN)} for y, r in rows.items()}}


def debt_funded(*years):
    rows = dict(zip(("2022", "2023", "2024", "2025"), years))
    return sign(report_quality(STRONG, "x", quarters=net_debt_statements(rows)), "debt_funded_capex")


def test_investment_mostly_paid_with_borrowing_owner_25_12_2026():
    """Bài Chỉ số cấu trúc vốn HPG: over three years capex above CFO, net borrowings up by half the gap or more and by a tenth of equity."""
    s = debt_funded((0, 0, 200, 100), (50, -150, 260, 80), (60, -150, 300, 60), (90, -100, 320, 60))  # gap 200, net 100 → 260
    assert s["label"] == "Đầu tư lớn chủ yếu bằng nợ vay" and s["flag"] is True and "50%" in s["rule"] and "10%" in s["rule"]
    assert s["detail"] == ("Năm 2023–2025: CAPEX 400 tỷ, dòng tiền kinh doanh 200 tỷ, thiếu 200 tỷ; nợ vay ròng tăng 160 tỷ (cuối 2022 100 tỷ → "
                           "cuối 2025 260 tỷ), bằng 80,0% phần thiếu và 16,0% vốn chủ")
    assert STEP_OF["debt_funded_capex"] == 1
    base = (0, 0, 200, 100)
    assert debt_funded(base, (50, -150, 200, 80), (60, -150, 200, 60), (90, -100, 199, 0))["flag"] is False  # up 99: under half of 200
    assert debt_funded(base, (50, -60, 200, 80), (60, -60, 200, 60), (90, -100, 199, 0))["flag"] is False  # up 99 covers 20, under a tenth of equity
    assert debt_funded(base, (150, -150, 260, 80), (60, -50, 300, 60), (90, -100, 320, 60))["flag"] is False  # operations paid for it
    burnt = debt_funded(base, (-100, -10, 260, 80), (-50, -10, 300, 60), (-50, -10, 320, 60))
    assert burnt["flag"] is False and "kinh doanh âm tiền" in burnt["detail"]  # the gap is lost in operations, not invested
    assert debt_funded((0, 0, 0, 500), (50, -150, 0, 400), (60, -150, 0, 350), (90, -100, 0, 300))["flag"] is False  # still more cash than debt


def test_investment_paid_with_borrowing_is_unassessed_without_a_line_owner_25_12_2026():
    s = debt_funded((0, 0, 200, 100), (50, None, 260, 80), (60, -150, 300, 60), (90, -100, 320, 60))
    assert s["flag"] is None and "2023–2025" in s["detail"]
    assert sign(report_quality(STRONG, "x", quarters=net_debt_statements({"2025": (1, 1, 1, 1)})), "debt_funded_capex")["flag"] is None


def scope(*changes, doc=True):
    return {"doc": {"tieu_de": "Báo cáo tài chính hợp nhất quý 3 năm 2026", "ngay": "2026-10-28", "nguon": "u", "ocr": True} if doc else None,
            "read": 4 if doc else 0, "changes": list(changes)}


def scope_change(loai, ngay, same=None, more=()):
    return {"loai": loai, "cau": "Câu nguyên văn.", "trang": 8, "trang_khac": list(more), "ngay": ngay, "cung_phuong_phap": same, "van_ban": scope()["doc"]}


def test_a_changed_scope_of_consolidation_is_a_sign_quoting_the_company_owner_26_12_2026():
    def read(changes):
        out = report_quality(STRONG, "Thép", scope=changes)
        return out, {x["id"]: x for x in out["signs"]}["consolidation_scope"]
    out, s = read(scope(scope_change("phuong_phap", "2026-01-01", same=9, more=(28, 33)), scope_change("ra", None)))
    assert s["label"] == "Đổi phạm vi hợp nhất" and s["flag"] is True and "consolidation_scope" in out["steps"][0]["ids"]
    assert s["detail"] == (
        "Đổi cách hợp nhất một công ty (01/01/2026): “Câu nguyên văn.” (Báo cáo tài chính hợp nhất quý 3 năm 2026, công bố 28/10/2026, trang 8, "
        "cũng nhắc ở trang 28, 33; chữ đọc từ bản quét). Số cùng kỳ tính theo cùng cách hợp nhất nằm ở trang 9 của báo cáo này: dùng số đó để so "
        "tăng giảm; Công ty con rời tập đoàn (ngày đọc từ bản quét không chắc, xem báo cáo): “Câu nguyên văn.” (Báo cáo tài chính hợp nhất quý 3 "
        "năm 2026, công bố 28/10/2026, trang 8; chữ đọc từ bản quét)")
    assert "cùng kỳ" in s["rule"] and "quy mô" in s["rule"]
    _, s = read(scope())
    assert s["flag"] is False and s["detail"] == ("Không thấy câu nào nói đổi phạm vi hợp nhất trong 4 báo cáo đã lưu "
                                                  "(mới nhất: Báo cáo tài chính hợp nhất quý 3 năm 2026, công bố 28/10/2026)")
    _, s = read(scope(doc=False))
    assert s["flag"] is None and s["detail"].startswith("Chưa lưu báo cáo tài chính hợp nhất nào")
    assert all(x["id"] != "consolidation_scope" for x in report_quality(STRONG, "Thép")["signs"])
