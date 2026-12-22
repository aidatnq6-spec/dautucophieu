from decimal import Decimal

from investment_agent.market.ratio_benchmarks import BENCHMARKS, CASH, IMMEDIATE, QUICK, app_ratios, immediate_ratios, breach, cash_ratios, idle, mark, quick_ratios, rule_of


def test_the_owner_minimum_safety_thresholds_owner_22_12_2026():
    # Bài Các phương pháp phân tích BCTC, so với quy ước chuẩn: the "An toàn tối thiểu" set the owner chose
    assert set(BENCHMARKS) == {"CURRENT_RATIO_AQ", QUICK, "DEBT_TO_EQUITY_AQ", "INTEREST_COVERAGE_TR", "DEBT_EBITDA"}
    assert breach("CURRENT_RATIO_AQ", "0.99") is True and breach("CURRENT_RATIO_AQ", "1") is False
    assert breach(QUICK, "0.49") is True and breach(QUICK, "0.5") is False
    assert breach("DEBT_TO_EQUITY_AQ", "1.01") is True and breach("DEBT_TO_EQUITY_AQ", "1") is False
    assert breach("INTEREST_COVERAGE_TR", "1.49") is True and breach("INTEREST_COVERAGE_TR", "-2") is True
    assert breach("DEBT_EBITDA", "4.1") is True and breach("DEBT_EBITDA", "4") is False
    assert breach("DEBT_EBITDA", "-3") is True  # EBITDA below nought: the debt is never paid from operations
    assert breach("ROAE_TR_AVG4Q", "0.01") is None and breach("CURRENT_RATIO_AQ", None) is None


def test_mark_says_the_rule_in_words():
    m = mark("DEBT_EBITDA", "5")
    assert m == {"nguong": "nợ vay ÷ EBITDA 4 quý từ 4 lần trở xuống (EBITDA âm là vượt)", "vuot": True}
    assert mark("ROAE_TR_AVG4Q", "1") is None


def test_quick_ratio_from_the_statements_keyed_by_quarter_end():
    quarters = {"2026-Q2": {"current_assets": "300", "inventory": "100", "current_liabilities": "400"},
                "2026-Q3": {"current_assets": "300", "inventory": "100"},
                "2026-Q1": {"current_assets": "300", "inventory": "100", "current_liabilities": "0"}}
    assert quick_ratios(quarters) == {"2026-06-30": "0.50", "2026-09-30": None, "2026-03-31": None}
    assert Decimal(quick_ratios(quarters)["2026-06-30"]) == Decimal("0.5")


def test_cash_ratio_from_the_statements_without_a_threshold_owner_22_12_2026():
    # Bài Bộ chỉ số thanh khoản: (tiền + tương đương tiền) ÷ nợ ngắn hạn, shown without a mark (owner chose none)
    quarters = {"2026-Q2": {"cash": "50", "current_liabilities": "400"}, "2026-Q3": {"cash": "50"},
                "2026-Q1": {"cash": "50", "current_liabilities": "0"}}
    assert cash_ratios(quarters) == {"2026-06-30": "0.13", "2026-09-30": None, "2026-03-31": None}
    assert CASH not in BENCHMARKS and breach(CASH, "0.01") is None


def test_current_ratio_over_four_is_idle_money_apart_from_the_floor_owner_22_12_2026():
    # Bài Bộ chỉ số thanh khoản: trên 4 lần là đọng vốn; a separate mark from the safety floor, not a breach
    assert idle("CURRENT_RATIO_AQ", "4.01") is True and idle("CURRENT_RATIO_AQ", "4") is False and idle("CURRENT_RATIO_AQ", None) is None
    assert idle(QUICK, "9") is None and breach("CURRENT_RATIO_AQ", "5") is False
    m = mark("CURRENT_RATIO_AQ", "5")
    assert m["vuot"] is False and m["dong_von"] is True and m["nguong_tren"].startswith("trên 4 lần")
    assert "dong_von" not in mark("DEBT_EBITDA", "5")
    r = rule_of("CURRENT_RATIO_AQ")
    assert r["side"] == "min" and r["upper"] == "4" and r["upper_text"].startswith("trên 4 lần") and "upper" not in rule_of(QUICK)


def test_immediate_ratio_adds_short_term_investments_owner_22_12_2026():
    # Bài Chỉ số thanh khoản HPG: (tiền + đầu tư tài chính ngắn hạn) ÷ nợ ngắn hạn; HPG 2021 (22.471 + 18.236) ÷ 73.459 = 0,55
    quarters = {"2021-Q4": {"cash": "22471", "st_investments": "18236", "current_liabilities": "73459"},
                "2021-Q3": {"cash": "1", "current_liabilities": "4"}}
    assert immediate_ratios(quarters) == {"2021-12-31": "0.55", "2021-09-30": None}
    assert list(app_ratios(quarters)) == [QUICK, CASH, IMMEDIATE] and IMMEDIATE not in BENCHMARKS
    assert app_ratios(quarters)[IMMEDIATE][0].startswith("Thanh toán tức thời ((tiền + đầu tư tài chính ngắn hạn)")
