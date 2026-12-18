from datetime import date

from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.statements import StatementStore
from investment_agent.valuation.sources import publication_dates, valuation_record

FUND = {"symbol": "HPG", "fetched_at": "2026-11-01T00:00:00+00:00", "source": "t",
        "years": {"2025": {"npat": "1000000000", "eps": "1000", "equity": "10000000000"}},
        "quarters": {"2026-Q2": {"npat": "250000000", "equity": "11000000000"}}, "dividends": [], "issues": []}
STATEMENTS = {"symbol": "HPG", "fetched_at": "2026-11-07T00:00:00+00:00", "source": "vndirect:finfo",
              "quarters": {"2015-Q1": {"npat_parent": "100", "equity": "1000", "minority_equity": "10"},
                           "2026-Q2": {"npat_parent": "300", "npat": "320", "equity": "2000", "minority_equity": "50"},
                           "2026-Q3": {"npat": "330"}},  # no parent profit or equity: left out, not filled
              "years": {"2025": {"npat_parent": "1200", "equity": "1900", "minority_equity_outside": "40"}},
              "quarters_created": {"2015-Q1": "2019-12-01", "2026-Q2": "2026-07-18", "2026-Q3": "2026-10-29"},
              "years_created": {"2025": "2026-01-30"}}


def test_vndirect_parent_profit_and_parent_equity_feed_the_series_when_the_ticker_has_them(tmp_path):
    FundamentalsStore(tmp_path / "fundamentals").save(FUND)
    StatementStore(tmp_path / "statements").save(STATEMENTS)
    out = valuation_record(tmp_path, "HPG", today=date(2026, 11, 7))
    assert out["source"] == "vndirect" and out["shares"] == 1000000  # today's share count still from the reference valuation
    assert out["record"]["quarters"] == {"2015-Q1": {"npat": "100", "equity": "990"}, "2026-Q2": {"npat": "300", "equity": "1950"}}
    assert out["record"]["years"] == {"2025": {"npat": "1200", "equity": "1900"}}  # before 2015 minorities sat outside equity


def test_without_vndirect_statements_the_free_vnstock_figures_and_the_fixed_rule_stay(tmp_path):
    FundamentalsStore(tmp_path / "fundamentals").save(FUND)
    out = valuation_record(tmp_path, "HPG", today=date(2026, 11, 7))
    assert out["source"] == "vnstock" and out["record"]["quarters"] == FUND["quarters"] and out["published"] is None
    assert valuation_record(tmp_path, "ZZZ", today=date(2026, 11, 7))["record"] is None


def test_a_period_counts_as_out_from_the_day_vndirect_listed_it_when_that_is_within_120_days_of_its_end():
    pub = publication_dates(STATEMENTS)
    assert pub("2026-Q2") == date(2026, 7, 18)  # earlier than the 45-day rule (14 August)
    assert pub("2026-Q3") == date(2026, 10, 29)
    assert pub("2025") == date(2026, 1, 30)
    assert pub("2015-Q1") == date(2015, 5, 15)  # 2019-12-01 is VNDirect's loading day for old figures: the 45-day rule stays
    assert pub("2024-Q4") == date(2025, 2, 14)  # no day listed: the rule


def test_a_listed_day_after_the_rule_is_kept_so_a_late_report_is_not_used_early():
    pub = publication_dates({"quarters_created": {"2026-Q1": "2026-06-20"}, "years_created": {}})
    assert pub("2026-Q1") == date(2026, 6, 20)  # the rule would say 15 May


def test_the_fundamentals_record_takes_vndirect_parent_figures_and_keeps_everything_else(tmp_path):
    from investment_agent.valuation.sources import merged_fundamentals
    fund = {**FUND, "years": {"2025": {"npat": "999", "eps": "1000", "equity": "1"}, "2024": {"npat": "5", "eps": "500", "equity": "2"}},
            "dividends": [{"date": "2025-07-01", "cash": "500"}], "issues": [], "annual": {"2025": {"revenue": "9"}}, "shares_outstanding": "7"}
    FundamentalsStore(tmp_path / "fundamentals").save(fund)
    StatementStore(tmp_path / "statements").save(STATEMENTS)
    rec, source = merged_fundamentals(tmp_path, "HPG")
    assert source == "vndirect"
    assert rec["years"] == {"2025": {"npat": "1200", "equity": "1900", "eps": "1000"}}  # Vnstock's EPS kept for the share count
    assert rec["quarters"] == {"2015-Q1": {"npat": "100", "equity": "990"}, "2026-Q2": {"npat": "300", "equity": "1950"}}
    assert rec["dividends"] == fund["dividends"] and rec["annual"] == fund["annual"] and rec["shares_outstanding"] == "7"
    assert merged_fundamentals(tmp_path, "ZZZ") == (None, None)


def test_without_vndirect_the_fundamentals_record_is_vnstock_s_unchanged(tmp_path):
    from investment_agent.valuation.sources import merged_fundamentals
    FundamentalsStore(tmp_path / "fundamentals").save(FUND)
    assert merged_fundamentals(tmp_path, "HPG") == (FundamentalsStore(tmp_path / "fundamentals").read("HPG"), "vnstock")


BANK = {"symbol": "MBB", "fetched_at": "2026-12-18T00:00:00+00:00", "source": "vndirect:finfo", "kind": "bank",
        "quarters": {"2026-Q2": {"npat_parent": "300", "npat": "310", "equity": "2000", "minority_equity": "80"},
                     "2026-Q3": {"npat_parent": "320", "equity": "2100"}},  # no minority line: nothing to take off
        "years": {"2025": {"npat_parent": "1200", "equity": "1900", "minority_equity": "70"}},
        "quarters_created": {"2026-Q2": "2026-07-20", "2026-Q3": "2026-10-25"}, "years_created": {"2025": "2026-01-25"}}


def test_a_bank_takes_parent_profit_and_parent_equity_from_its_financial_statements_owner_18_12_2026(tmp_path):
    # MBB 18/12/2026: the bands' P/B 1,00 stood on equity with its 7,1 nghìn tỷ of minorities (164,1), Định giá's 1,17 on parent equity (157,0)
    from investment_agent.valuation.sources import merged_fundamentals
    FundamentalsStore(tmp_path / "fundamentals").save({**FUND, "symbol": "MBB", "shares_outstanding": "7"})
    StatementStore(tmp_path / "statements-financial").save(BANK)
    out = valuation_record(tmp_path, "MBB", today=date(2026, 12, 18))
    assert out["source"] == "vndirect" and out["published"]("2026-Q3") == date(2026, 10, 25)
    assert out["record"]["quarters"] == {"2026-Q2": {"npat": "300", "equity": "1920"}, "2026-Q3": {"npat": "320", "equity": "2100"}}
    rec, source = merged_fundamentals(tmp_path, "MBB")
    assert source == "vndirect" and rec["years"] == {"2025": {"npat": "1200", "equity": "1830", "eps": "1000"}}
    assert rec["shares_outstanding"] == "7"


def test_a_securities_firm_or_insurer_keeps_its_fundamentals_record(tmp_path):
    FundamentalsStore(tmp_path / "fundamentals").save({**FUND, "symbol": "SSI"})
    StatementStore(tmp_path / "statements-financial").save({**BANK, "symbol": "SSI", "kind": "securities"})
    assert valuation_record(tmp_path, "SSI", today=date(2026, 12, 18))["source"] == "vnstock"


def test_a_bank_whose_statements_have_no_years_keeps_its_fundamentals_record(tmp_path):
    # The reference valuation works on annual figures: a bank stored with quarters only (a new listing) would lose its fair value
    from investment_agent.valuation.sources import merged_fundamentals
    FundamentalsStore(tmp_path / "fundamentals").save({**FUND, "symbol": "ACB"})
    StatementStore(tmp_path / "statements-financial").save({**BANK, "symbol": "ACB", "years": {}})
    assert valuation_record(tmp_path, "ACB", today=date(2026, 12, 18))["source"] == "vnstock"
    rec, source = merged_fundamentals(tmp_path, "ACB")
    assert source == "vnstock" and rec["years"] == FUND["years"]
