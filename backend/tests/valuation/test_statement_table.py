from datetime import datetime
from decimal import Decimal

from investment_agent.valuation.statement_table import statement_table

B = 10**9


def q(revenue, npat, **more):
    """A quarter in tỷ đồng: costs positive, cash paid negative, as VNDirect gives them."""
    base = {"revenue": revenue, "cogs": revenue * 0.8, "gross_profit": revenue * 0.2, "selling": 10, "admin": 5, "fin_income": 2,
            "fin_expense": 8, "interest": 6, "associates": 0, "other_profit": 1, "pbt": npat * 1.25, "tax": npat * 0.25, "npat": npat,
            "npat_parent": npat, "depreciation": 20, "cfo": 50, "capex": -30, "equity": 1000, "minority_equity": 10, "st_debt": 300,
            "lt_debt": 200, "cash": 40, "st_investments": 60}
    base.update(more)
    return {k: str(Decimal(str(v)) * B) for k, v in base.items()}


QUARTERS = {f"{y}-Q{k}": q(100 * (y - 2023) + 10 * k, 20 * (y - 2023) + k) for y in (2024, 2025) for k in (1, 2, 3, 4)}
YEARS = {"2024": q(1000, 84, equity=900, cfo=200, capex=-120, interest=24, depreciation=80, charter_capital=100),
         "2025": q(2000, 164, equity=1000, cfo=210, capex=-130, interest=24, depreciation=80, charter_capital=100)}  # 10 million shares
RECORD = {"symbol": "AAA", "fetched_at": "2026-11-07T00:00:00+00:00", "source": "vndirect:finfo", "quarters": QUARTERS, "years": YEARS,
          "quarters_conflicts": [], "years_conflicts": [{"period": "2012", "line": "depreciation", "values": ["1", "2"]}],
          "year_end_close": {"2024": {"date": "2024-12-31", "close": "20"}, "2025": {"date": "2025-12-31", "close": "30"}}}
# Adjusted closes in thousand đồng; 10,000,000 shares today.
CLOSES = [(datetime(2024, 12, 31), 20.0), (datetime(2025, 12, 31), 30.0), (datetime(2026, 11, 6), 25.0)]


def rows(table, part):
    return {r["key"]: r["values"] for r in table[part]["rows"]}


def test_quarters_carry_the_income_statement_core_profit_ebit_ebitda_and_their_growth_and_margins():
    t = statement_table(RECORD, closes=CLOSES, vnstock=None)
    assert t["quarters"]["periods"][-1] == "2025-Q4" and len(t["quarters"]["periods"]) == 8
    r = rows(t, "quarters")
    i = t["quarters"]["periods"].index("2025-Q4")
    assert r["revenue"][i] == "240000000000" and r["revenue_yoy"][i] == "0.7143"  # 240 against 140 a year before
    assert r["cogs"][i] == "-192000000000" and r["selling"][i] == "-10000000000"  # costs shown negative
    assert r["core_profit"][i] == "33000000000"  # gross 48 − selling 10 − admin 5
    assert r["gross_margin"][i] == "0.2000"
    assert r["ebit"][i] == "61000000000" and r["ebitda"][i] == "81000000000"  # profit before tax 55 + interest 6 ; + depreciation 20
    assert r["revenue_yoy"][0] is None  # 2024-Q1 has no quarter a year before it


def test_years_add_scale_and_valuation_on_the_year_end_close_and_that_year_s_share_count():
    t = statement_table(RECORD, closes=CLOSES, vnstock=None)
    r = rows(t, "years")
    i = t["years"]["periods"].index("2025")
    assert r["market_cap"][i] == "300000000000"  # unadjusted 30,000 đ × charter capital 100 tỷ ÷ 10,000 đ
    assert r["net_debt"][i] == "400000000000"  # 300 + 200 − 40 − 60
    assert r["ev"][i] == "710000000000"  # 300 + 400 + minority 10
    assert r["pe"][i] == "1.83" and r["pb"][i] == "0.30"  # 300 / 164 ; 300 / (1000 − 10)
    assert r["ev_ebitda"][i] == "2.30"  # 710 / (205 + 24 + 80)
    assert r["fcff"][i] == "99200000000"  # 210 + 24 × (1 − 0.2) − 130, effective tax 41 / 205
    assert r["fcff_yield"][i] == "0.1397"
    assert r["roe"][i] == "0.1745"  # 164 / average(990, 890)
    assert r["roe"][t["years"]["periods"].index("2024")] is None  # no year before 2024 to average with


def test_fcff_of_a_loss_year_takes_a_zero_tax_rate_and_valuation_needs_a_price_owner_16_12_2026():
    """A loss before tax pays no tax, so interest carries no tax shield: the whole interest is added back (owner, 16/12/2026)."""
    years = {**YEARS, "2025": q(2000, -10, pbt=-12, tax=-2)}
    t = statement_table({**RECORD, "years": years, "year_end_close": {}}, closes=[], vnstock=None)
    r = rows(t, "years")
    i = t["years"]["periods"].index("2025")
    assert r["fcff"][i] == "26000000000"  # 50 + 6 × (1 − 0) − 30
    assert r["pe"][i] is None and r["market_cap"][i] is None


def test_fcff_still_needs_a_tax_rate_within_0_to_100_percent_when_profitable():
    years = {**YEARS, "2025": q(2000, 10, pbt=12, tax=20)}
    t = statement_table({**RECORD, "years": years, "year_end_close": {}}, closes=[], vnstock=None)
    assert rows(t, "years")["fcff"][t["years"]["periods"].index("2025")] is None


def test_the_summary_uses_the_last_four_quarters_and_today_s_close():
    quarters = {p: {**f, "charter_capital": str(100 * B)} for p, f in QUARTERS.items()}
    record = {**RECORD, "quarters": quarters, "quarter_end_close": {"2025-Q4": {"date": "2025-12-31", "close": "30"}}}
    # 10 million shares from the charter capital, 30,000 đ at the quarter's end, then 30 → 25 on the adjusted series. A share count passed in
    # from profit and EPS no longer reaches the cards: it missed by up to double.
    s = statement_table(record, closes=CLOSES, vnstock=None)["summary"]
    assert s["period"] == "2025-Q4" and s["market_cap"] == "250000000000" and s["npat_ttm"] == "170000000000"  # 41 + 42 + 43 + 44 tỷ
    assert s["pe"] == "1.47" and s["roe"] == "0.1717"  # 250 / 170 ; 170 / average(990, 990)
    # A bonus issue after the quarter halves the adjusted close of that session: the market value is unaffected.
    halved = [(datetime(2025, 12, 31), 15.0), (datetime(2026, 11, 6), 12.5)]
    assert statement_table(record, closes=halved, vnstock=None)["summary"]["market_cap"] == "250000000000"
    # No close on the quarter's last session: price-based cards blank, profit cards still there.
    s = statement_table(record, closes=[(datetime(2026, 11, 6), 25.0)], vnstock=None)["summary"]
    assert s["market_cap"] is None and s["pe"] is None and s["ev"] is None and s["npat_ttm"] == "170000000000"


def test_checks_flag_quarters_that_do_not_add_up_to_the_year_and_a_second_source_that_differs():
    quarters = {**QUARTERS, "2025-Q4": q(240, 24, gross_profit=50)}  # 240 − 192 ≠ 50
    t = statement_table({**RECORD, "quarters": quarters}, closes=CLOSES,
                        vnstock={"2025-Q3": {"npat": str(43 * B)}, "2025-Q2": {"npat": str(30 * B)}})
    found = {(c["period"], c["check"]) for c in t["checks"]}
    assert ("2025-Q4", "gross_profit") in found
    assert ("2025", "revenue") in found  # 210 + 220 + 230 + 240 ≠ 2000
    assert ("2025-Q2", "vnstock_npat") in found and ("2025-Q3", "vnstock_npat") not in found
    assert t["conflicts"] == [{"period": "2012", "line": "depreciation", "values": ["1", "2"]}]


def test_a_year_without_an_unadjusted_close_or_a_charter_capital_has_no_valuation():
    years = {**YEARS, "2025": {k: v for k, v in YEARS["2025"].items() if k != "charter_capital"}}
    r = rows(statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None), "years")
    assert r["market_cap"] == ["200000000000", None] and r["pe"][1] is None  # 2024 still valued; 2025 lacks the share count


QUARTER_CLOSES = {"2024-Q4": {"date": "2024-12-31", "close": "20"}, "2025-Q3": {"date": "2025-09-30", "close": "28"},
                  "2025-Q4": {"date": "2025-12-31", "close": "30"}}


def test_quarters_carry_the_valuation_block_on_the_quarter_end_close_and_the_four_quarters_to_it():
    quarters = {p: {**f, "charter_capital": str(100 * B)} for p, f in QUARTERS.items()}
    t = statement_table({**RECORD, "quarters": quarters, "quarter_end_close": QUARTER_CLOSES}, closes=CLOSES, vnstock=None)
    labels = [r["label"] for r in t["quarters"]["rows"] if r["kind"] == "group"]
    assert labels[-3] == "Quy mô và định giá"  # then Phân rã ROE (DuPont) and Điểm Z
    r = rows(t, "quarters")
    i = t["quarters"]["periods"].index("2025-Q4")
    assert r["market_cap"][i] == "300000000000"  # unadjusted 30,000 đ at the quarter's last session × 10 million shares
    assert r["net_debt"][i] == "400000000000" and r["ev"][i] == "710000000000"  # quarter-end balance: 300 + 200 − 40 − 60 ; + minority 10
    assert r["pe"][i] == "1.76"  # 300 / (41 + 42 + 43 + 44)
    assert r["pb"][i] == "0.30"  # 300 / (1000 − 10)
    assert r["ev_ebitda"][i] == "2.24"  # 710 / four quarters of (pbt + 6 + 20): 212.5 + 104
    assert r["ev_revenue"][i] == "0.79"  # 710 / (210 + 220 + 230 + 240)
    assert r["roe"][i] == "0.1717"  # 170 / average(990, 990)
    assert r["debt_to_equity"][i] == "0.50"  # borrowings (300 + 200) / equity with minority (1000), as for a securities firm
    assert r["debt_to_equity"][t["quarters"]["periods"].index("2025-Q2")] == "0.50"  # the balance sheet alone: no price needed
    assert r["fcff_yield"][i] is not None
    assert r["market_cap"][t["quarters"]["periods"].index("2025-Q2")] is None  # no close kept for that quarter
    assert r["pe"][t["quarters"]["periods"].index("2024-Q4")] is not None and r["roe"][t["quarters"]["periods"].index("2024-Q4")] is None
    assert r["pe"][t["quarters"]["periods"].index("2025-Q3")] == "1.87"  # 280 / (24 + 41 + 42 + 43)


def test_a_quarter_without_four_quarters_behind_it_has_no_earnings_multiples():
    quarters = {p: {**f, "charter_capital": str(100 * B)} for p, f in QUARTERS.items() if p != "2025-Q2"}
    r = rows(statement_table({**RECORD, "quarters": quarters, "quarter_end_close": QUARTER_CLOSES}, closes=CLOSES,
                             vnstock=None), "quarters")
    periods = sorted(quarters)
    i = periods.index("2025-Q4")
    assert r["market_cap"][i] == "300000000000" and r["pb"][i] == "0.30"
    assert r["pe"][i] is None and r["ev_ebitda"][i] is None and r["roe"][i] is None and r["fcff_yield"][i] is None


def fin(npat, **more):
    """A bank or securities firm's period in tỷ đồng: equity with 10 tỷ of non-controlling interests, 10 million shares."""
    base = {"npat_parent": npat, "equity": 1000, "minority_equity": 10, "charter_capital": 100, "ppop": 2 * npat, "operating_income": 3 * npat,
            "operating_revenue": 4 * npat, "st_debt": 300, "lt_debt": 200}
    base.update(more)
    return {k: str(Decimal(str(v)) * B) for k, v in base.items()}


FIN_RECORD = {"symbol": "BBB", "fetched_at": "2026-11-07T00:00:00+00:00", "source": "vndirect:finfo", "kind": "bank",
              "quarters": {f"{y}-Q{k}": fin(20 * (y - 2023) + k) for y in (2024, 2025) for k in (1, 2, 3, 4)},
              "years": {"2024": fin(84, equity=900), "2025": fin(164)}, "quarters_conflicts": [], "years_conflicts": [],
              "year_end_close": {"2025": {"date": "2025-12-31", "close": "30"}}, "quarter_end_close": QUARTER_CLOSES}


def test_a_bank_gets_only_its_scale_and_valuation_block_on_four_quarters_and_on_the_year():
    t = statement_table(FIN_RECORD, closes=CLOSES, vnstock=None, kind="bank")
    assert [r["label"] for r in t["quarters"]["rows"]][0] == "Quy mô và định giá" and t["summary"] is None
    assert [r["key"] for r in t["quarters"]["rows"][1:9]] == ["market_cap", "parent_equity", "bvps", "pb", "pe", "roe", "p_ppop", "p_toi"]
    assert t["quarters"]["rows"][9]["label"] == "Ngoại bảng (nợ tiềm tàng và cam kết)"  # then the off-balance group (29/11/2026)
    r = rows(t, "quarters")
    i = t["quarters"]["periods"].index("2025-Q4")
    assert r["market_cap"][i] == "300000000000" and r["parent_equity"][i] == "990000000000"
    assert r["bvps"][i] == "99000"  # 990 tỷ ÷ 10 million shares
    assert r["pb"][i] == "0.30" and r["pe"][i] == "1.76" and r["roe"][i] == "0.1717"  # 300 / 990 ; 300 / 170 ; 170 / 990
    assert r["p_ppop"][i] == "0.88" and r["p_toi"][i] == "0.59"  # 300 / 340 ; 300 / 510
    y = rows(t, "years")
    j = t["years"]["periods"].index("2025")
    assert y["pe"][j] == "1.83" and y["p_ppop"][j] == "0.91" and y["roe"][j] == "0.1745"  # 300 / 164 ; 300 / 328 ; 164 / average(990, 890)
    assert y["market_cap"][t["years"]["periods"].index("2024")] is None  # no close kept for 2024


def test_a_securities_firm_gets_borrowings_to_equity_and_capitalisation_to_operating_revenue():
    t = statement_table({**FIN_RECORD, "kind": "securities"}, closes=CLOSES, vnstock=None, kind="securities")
    assert [r["key"] for r in t["quarters"]["rows"][1:9]] == ["market_cap", "parent_equity", "bvps", "pb", "pe", "roe", "debt_to_equity", "p_revenue"]
    r = rows(t, "quarters")
    i = t["quarters"]["periods"].index("2025-Q4")
    assert r["debt_to_equity"][i] == "0.50" and r["p_revenue"][i] == "0.44"  # (300 + 200) / 1000 ; 300 / 680


def test_a_bank_s_checks_compare_four_quarters_with_the_year_and_with_vnstock():
    years = {**FIN_RECORD["years"], "2025": fin(164, npat_parent=200)}  # 41 + 42 + 43 + 44 = 170, not 200
    t = statement_table({**FIN_RECORD, "years": years}, closes=CLOSES, vnstock={"2025-Q2": {"npat": str(30 * B)}}, kind="bank")
    assert {(c["period"], c["check"]) for c in t["checks"]} >= {("2025", "npat_parent"), ("2025-Q2", "vnstock_npat")}


def ins(npat, **more):
    """An insurer's period in tỷ đồng whose parts add up to its profit before tax: 2 × npat from investments, the rest from insurance."""
    pbt = npat * 1.25
    base = {"npat_parent": npat, "pbt": pbt, "equity": 1000, "minority_equity": 10, "charter_capital": 100, "net_premium": 10 * npat,
            "fin_profit": 2 * npat, "other_ops": 0, "other_profit": 1, "associates_before": 2, "associates": 0, "ins_result": pbt - 2 * npat - 3,
            "cash": 50, "st_investments": 4000, "lt_investments": 5950}
    base.update(more)
    return {k: str(Decimal(str(v)) * B) for k, v in base.items()}


INS_RECORD = {**FIN_RECORD, "kind": "insurance", "quarters": {f"{y}-Q{k}": ins(20 * (y - 2023) + k) for y in (2024, 2025) for k in (1, 2, 3, 4)},
              "years": {"2024": ins(84, equity=900), "2025": ins(164)}}


def test_an_insurer_gets_premium_and_investment_multiples_and_where_its_profit_comes_from():
    t = statement_table(INS_RECORD, closes=CLOSES, vnstock=None, kind="insurance")
    assert [r["key"] for r in t["quarters"]["rows"][1:]] == ["market_cap", "parent_equity", "bvps", "pb", "pe", "roe", "p_premium",
                                                             "investments_to_equity", "ins_result", "fin_profit"]
    labels = {r["key"]: r["label"] for r in t["quarters"]["rows"]}
    assert labels["ins_result"] == "Kết quả kinh doanh bảo hiểm (4 quý)"
    assert {r["key"]: r["label"] for r in t["years"]["rows"]}["ins_result"] == "Kết quả kinh doanh bảo hiểm"
    r = rows(t, "quarters")
    i = t["quarters"]["periods"].index("2025-Q4")
    assert r["p_premium"][i] == "0.18" and r["investments_to_equity"][i] == "10.00"  # 300 / 1700 ; (50 + 4000 + 5950) / 1000
    assert r["fin_profit"][i] == "340000000000" and r["ins_result"][i] == "-139500000000"  # 2 × 170 ; 212.5 − 340 − 4 × 3
    assert not [c for c in t["checks"] if c["check"] == "ins_reconcile"]  # every period adds up


def test_an_insurer_s_result_is_left_blank_where_its_parts_do_not_add_up_to_profit_before_tax():
    quarters = {**INS_RECORD["quarters"], "2025-Q2": ins(42, ins_result=-200)}  # an older layout: the parts miss the profit before tax
    t = statement_table({**INS_RECORD, "quarters": quarters}, closes=CLOSES, vnstock=None, kind="insurance")
    r = rows(t, "quarters")
    assert r["ins_result"][t["quarters"]["periods"].index("2025-Q4")] is None and r["fin_profit"][t["quarters"]["periods"].index("2025-Q4")] is not None
    assert r["ins_result"][t["quarters"]["periods"].index("2025-Q1")] is not None
    assert ("2025-Q2", "ins_reconcile") in {(c["period"], c["check"]) for c in t["checks"]}


def test_every_kind_gets_its_multiples_at_the_latest_close_from_the_quarter_end_market_value():
    quarters = {p: {"npat_parent": str(2 * B), "equity": str(50 * B), "charter_capital": str(5 * B)} for p in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")}
    record = {**RECORD, "quarters": quarters, "years": {}, "year_end_close": {}, "quarter_end_close": {"2026-Q3": {"date": "2026-09-30", "close": "30"}}}
    # 500,000 shares × 30,000 đ = 15 tỷ at the quarter's end; the price has since fallen by a third: 10 tỷ, on 8 tỷ profit and 50 tỷ equity.
    closes = [(datetime(2026, 9, 30), 30.0), (datetime(2026, 11, 6), 20.0)]
    t = statement_table(record, closes=closes, vnstock=None, kind="bank")
    assert t["current"] == {"pe": "1.25", "pb": "0.20", "market_cap": "10000000000", "close_date": "2026-11-06", "shares_from_vndirect": False} and t["summary"] is None
    # A bonus issue after the quarter: the adjusted series has the quarter's close at half, so the market value has not moved.
    t = statement_table(record, closes=[(datetime(2026, 9, 30), 15.0), (datetime(2026, 11, 6), 15.0)], vnstock=None, kind="bank")
    assert t["current"]["pb"] == "0.30"
    # No close on the quarter's last session: left blank, not worked out some other way.
    t = statement_table(record, closes=[(datetime(2026, 11, 6), 20.0)], vnstock=None, kind="bank")
    assert t["current"] == {"pe": None, "pb": None, "market_cap": None, "close_date": "2026-11-06", "shares_from_vndirect": False}
    assert statement_table(record, closes=[], vnstock=None, kind="bank")["current"] == {"pe": None, "pb": None, "market_cap": None, "close_date": None, "shares_from_vndirect": False}


def test_roic_is_core_profit_after_the_effective_tax_over_average_invested_capital():
    s = statement_table(RECORD, closes=CLOSES, vnstock=None)["summary"]
    # Core profit of the four quarters of 2025: gross 42 + 44 + 46 + 48, less 15 a quarter = 120; tax 42,5 on 212,5 = 20%: 96.
    # Invested capital at both ends: equity 1000 (minority included) + borrowings 500 - cash and short-term investments 100 = 1400.
    assert s["roic"] == "0.0686"
    missing = {p: f for p, f in QUARTERS.items() if p != "2024-Q4"}  # no balance sheet a year before: no average, no figure
    assert statement_table({**RECORD, "quarters": missing}, closes=CLOSES, vnstock=None)["summary"]["roic"] is None
    odd = {p: {**f, "tax": str(900 * B)} for p, f in QUARTERS.items()}  # tax above the profit is no rate to use
    assert statement_table({**RECORD, "quarters": odd}, closes=CLOSES, vnstock=None)["summary"]["roic"] is None
    loss = {p: {**f, "pbt": str(-1 * B)} for p, f in QUARTERS.items()}  # no effective tax rate from a loss
    assert statement_table({**RECORD, "quarters": loss}, closes=CLOSES, vnstock=None)["summary"]["roic"] is None


def test_vndirects_current_shares_replace_the_quarter_end_count_only_when_the_market_value_is_more_than_a_tenth_away():
    quarters = {p: {"npat_parent": str(2 * B), "equity": str(50 * B), "charter_capital": str(5 * B)} for p in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")}
    record = {**RECORD, "quarters": quarters, "years": {}, "year_end_close": {}, "quarter_end_close": {"2026-Q3": {"date": "2026-09-30", "close": "20"}}}
    closes = [(datetime(2026, 9, 30), 20.0), (datetime(2026, 11, 6), 20.0)]  # 500,000 shares at 20,000 đ = 10 tỷ; shares issued later left the adjusted series alone
    t = statement_table(record, closes=closes, vnstock=None, kind="bank", check={"market_cap": str(18 * B), "shares": "900000"})
    assert t["current"] == {"pe": "2.25", "pb": "0.36", "market_cap": "18000000000", "close_date": "2026-11-06", "shares_from_vndirect": True}  # 900,000 × 20,000 đ
    near = statement_table(record, closes=closes, vnstock=None, kind="bank", check={"market_cap": str(10.5 * B), "shares": "900000"})["current"]
    assert near["market_cap"] == "10000000000" and near["shares_from_vndirect"] is False  # within a tenth: the differences are expected
    none = statement_table(record, closes=closes, vnstock=None, kind="bank", check={"market_cap": str(18 * B), "shares": None})["current"]
    assert none["market_cap"] == "10000000000" and none["shares_from_vndirect"] is False  # nothing to use instead: left as worked out, and the comparison shows it
    general = statement_table({**RECORD, "quarters": {p: {**f, "charter_capital": str(100 * B)} for p, f in QUARTERS.items()}, "quarter_end_close": {"2025-Q4": {"date": "2025-12-31", "close": "30"}}},
                              closes=CLOSES, vnstock=None, check={"market_cap": str(500 * B), "shares": "20000000"})
    assert general["summary"]["market_cap"] == "500000000000" and general["summary"]["shares_from_vndirect"] is True  # the cards follow: 20 million × 25,000 đ


def test_the_table_gives_four_quarter_parent_profit_at_each_of_the_latest_quarters():
    t = statement_table(RECORD, closes=CLOSES, vnstock=None)
    assert t["ttm_parent"]["2025-Q4"] == "170000000000" and t["ttm_parent"]["2025-Q3"] == str(int((24 + 41 + 42 + 43) * B))



def fixed(ppe_net, ppe_gross, cip, **more):
    """Balance sheet lines of fixed assets in tỷ đồng (accumulated depreciation negative, as VNDirect gives it)."""
    return {"ppe_net": ppe_net, "ppe_gross": ppe_gross, "ppe_depreciation": ppe_net - ppe_gross, "intangible_net": 5, "intangible_gross": 8,
            "intangible_amortisation": -3, "property_net": 7, "property_gross": 9, "property_depreciation": -2, "cip": cip, **more}


def test_the_fixed_assets_group_gives_balances_wear_pipeline_reinvestment_and_turnover_owner_25_11_2026():
    years = {"2024": q(1000, 84, **fixed(400, 600, 100)), "2025": q(2000, 164, **fixed(600, 1000, 150), capex=-120, depreciation=80)}
    quarters = {p: q(100, 10, **fixed(400, 600, 100)) for p in ("2024-Q4", "2025-Q1", "2025-Q2", "2025-Q3")}
    quarters["2025-Q4"] = q(100, 10, **fixed(600, 1000, 150))
    t = statement_table({**RECORD, "years": years, "quarters": quarters, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("fcff") < keys.index("ppe_net") < keys.index("market_cap")  # after Dòng tiền, before Quy mô và định giá
    r, i = rows(t, "years"), t["years"]["periods"].index("2025")
    assert r["ppe_net"][i] == "600000000000" and r["ppe_gross"][i] == "1000000000000" and r["ppe_depreciation"][i] == "-400000000000"
    assert r["intangible_net"][i] == "5000000000" and r["property_net"][i] == "7000000000" and r["cip"][i] == "150000000000"
    assert r["ppe_wear"][i] == "0.4000"  # 400 / 1000
    assert r["cip_to_ppe"][i] == "0.2500"  # 150 / 600
    assert r["capex_to_depreciation"][i] == "1.50"  # 120 / 80
    assert r["ppe_turnover"][i] == "4.00"  # 2000 / average(600, 400)
    assert r["ppe_turnover"][t["years"]["periods"].index("2024")] is None  # no year before to average with
    rq, j = rows(t, "quarters"), t["quarters"]["periods"].index("2025-Q4")
    assert {r["key"]: r["label"] for r in t["quarters"]["rows"]}["capex_to_depreciation"] == "Capex ÷ khấu hao (4 quý)"
    assert rq["capex_to_depreciation"][j] == "1.50"  # four quarters: 4 × 30 / (4 × 20)
    assert rq["ppe_turnover"][j] == "0.80"  # 400 of four quarters / average(600, 400 a year before)
    assert rq["capex_to_depreciation"][0] is None  # 2024-Q4 has no four quarters to it
    assert t["fixed_assets_pending"] is False and t["finance_lease"] == []


def test_fixed_asset_ratios_stay_blank_without_their_parts_and_balances_that_do_not_add_up_are_checks():
    years = {"2024": q(1000, 84, ppe_net=0, ppe_gross=0, cip=10, depreciation=0),
             "2025": q(2000, 164, ppe_net=600, ppe_gross=1000, ppe_depreciation=-300, ppe_lease_net=12)}
    t = statement_table({**RECORD, "years": years, "quarters": {}}, closes=CLOSES, vnstock=None)
    r = rows(t, "years")
    assert r["ppe_wear"][0] is None and r["cip_to_ppe"][0] is None and r["capex_to_depreciation"][0] is None  # nothing to divide by
    assert r["ppe_turnover"][1] == "6.67"  # 2000 / average(600, 0): the average is positive
    assert any(c["period"] == "2025" and c["check"] == "ppe_net" for c in t["checks"])  # 600 ≠ 1000 − 300
    assert t["finance_lease"] == ["2025"]
    assert t["fixed_assets_pending"] is True  # a record kept before the lines came


def test_the_prepaid_group_gives_both_parts_their_total_and_its_weight_against_assets_and_profit_owner_25_11_2026():
    years = {"2025": q(2000, 164, prepaid_st=30, prepaid_lt=170, prepaid_change=-50, total_assets=4000)}
    quarters = {p: q(100, 10, prepaid_st=30, prepaid_lt=170, total_assets=4000) for p in ("2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4")}
    t = statement_table({**RECORD, "years": years, "quarters": quarters, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("ppe_turnover") < keys.index("prepaid_st") < keys.index("market_cap")  # after Tài sản cố định
    r = rows(t, "years")
    assert r["prepaid_st"][0] == "30000000000" and r["prepaid_lt"][0] == "170000000000" and r["prepaid_total"][0] == "200000000000"
    assert r["prepaid_to_assets"][0] == "0.0500"  # 200 / 4000
    assert r["prepaid_to_pbt"][0] == "0.98"  # 200 / (164 × 1.25)
    assert r["prepaid_change"][0] == "-50000000000"
    rq = rows(t, "quarters")
    assert rq["prepaid_to_pbt"][-1] == "4.00"  # 200 / four quarters of 12.5
    assert {x["key"]: x["label"] for x in t["quarters"]["rows"]}["prepaid_to_pbt"].endswith("(4 quý)")
    assert t["fixed_assets_pending"] is False
    assert statement_table({**RECORD, "lines_version": 8}, closes=CLOSES, vnstock=None)["fixed_assets_pending"] is True


def test_goodwill_against_parent_equity_and_book_value_without_it_owner_25_11_2026():
    years = {"2025": q(2000, 164, goodwill=99, goodwill_amort=11, equity=1000, charter_capital=100)}
    t = statement_table({**RECORD, "years": years, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("property_net") < keys.index("goodwill") < keys.index("cip")
    assert keys.index("pb") < keys.index("pb_ex_goodwill") < keys.index("ev_ebitda")
    r = rows(t, "years")
    assert r["goodwill"][0] == "99000000000" and r["goodwill_amort"][0] == "11000000000"
    assert r["goodwill_to_equity"][0] == "0.1000"  # 99 / (1000 − minority 10)
    assert r["pb"][0] == "0.30" and r["pb_ex_goodwill"][0] == "0.34"  # 300 / 990 ; 300 / 891
    none = statement_table({**RECORD, "years": {"2025": q(2000, 164, charter_capital=100)}, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None)
    assert rows(none, "years")["pb_ex_goodwill"][0] is None  # no goodwill line: blank, not taken as nil
    assert statement_table({**RECORD, "lines_version": 9}, closes=CLOSES, vnstock=None)["fixed_assets_pending"] is True


def test_the_borrowing_group_gives_the_split_the_average_rate_cover_and_cash_against_short_debt_owner_25_11_2026():
    years = {"2024": YEARS["2024"], "2025": {**YEARS["2025"], **q(2000, 164, borrow_in=500, borrow_out=-450, fx_unrealised=-3, interest=24, equity=1000,
                                                                    cfo=210, capex=-130, depreciation=80, charter_capital=100)}}
    t = statement_table({**RECORD, "years": years, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("prepaid_change") < keys.index("st_debt") < keys.index("market_cap")  # after Chi phí trả trước
    r, i = rows(t, "years"), t["years"]["periods"].index("2025")
    assert r["st_debt"][i] == "300000000000" and r["lt_debt"][i] == "200000000000" and r["st_debt_share"][i] == "0.6000"
    assert r["avg_rate"][i] == "0.0480"  # 24 / average(500, 500)
    assert r["avg_rate"][t["years"]["periods"].index("2024")] is None  # no year before to average with
    assert r["icr"][i] == "9.54"  # (205 + 24) / 24
    assert r["cash_to_st_debt"][i] == "0.33"  # (40 + 60) / 300
    assert r["net_borrowing"][i] == "50000000000" and r["fx_unrealised"][i] == "-3000000000"
    rq, j = rows(t, "quarters"), t["quarters"]["periods"].index("2025-Q4")
    assert rq["icr"][j] == "9.85"  # (212,5 + 24) / 24 over four quarters
    assert rq["avg_rate"][j] == "0.0480"
    labels = {x["key"]: x["label"] for x in t["quarters"]["rows"]}
    assert labels["icr"].endswith("(4 quý)") and labels["avg_rate"].endswith("(4 quý)")
    assert statement_table({**RECORD, "lines_version": 10}, closes=CLOSES, vnstock=None)["fixed_assets_pending"] is True


def test_the_equity_group_gives_its_parts_parent_equity_against_capital_and_the_change_outside_profit_owner_25_11_2026():
    """HAG 2021 shape: equity fell far more than profit and cash to and from shareholders explain."""
    years = {"2024": q(1000, 84, equity=1000, minority_equity=400, charter_capital=900),
             "2025": q(2000, 50, equity=500, minority_equity=20, charter_capital=900, share_premium=0, treasury_shares=-1, equity_fx=-60, dev_fund=28,
                       retained=-450, issue_cash=10, buyback_cash=-2, dividends_paid=-5)}
    t = statement_table({**RECORD, "years": years, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("fx_unrealised") < keys.index("charter_capital") < keys.index("market_cap")  # after Nợ vay
    r, i = rows(t, "years"), t["years"]["periods"].index("2025")
    assert r["share_premium"][i] == "0" and r["treasury_shares"][i] == "-1000000000" and r["retained"][i] == "-450000000000"
    assert r["nci"][i] == "20000000000"
    assert r["parent_to_capital"][i] == "0.53"  # (500 − 20) / 900
    assert r["nci_share"][i] == "0.0400"  # 20 / 500
    assert r["equity_other"][i] == "-553000000000"  # 500 − 1000 − 50 − 10 − (−2) − (−5)
    assert r["equity_other"][t["years"]["periods"].index("2024")] is None  # no year before
    gap = {**years, "2025": {k: v for k, v in years["2025"].items() if k != "issue_cash"}}
    assert rows(statement_table({**RECORD, "years": gap, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None), "years")["equity_other"][1] is None
    assert statement_table({**RECORD, "lines_version": 11}, closes=CLOSES, vnstock=None)["fixed_assets_pending"] is True


def test_gross_margin_against_the_four_years_before_and_deductions_against_gross_revenue_owner_25_11_2026():
    margins = {"2021": 30, "2022": 40, "2023": 30, "2024": 40, "2025": 11}  # HAG 2019 shape: a margin far under the years before
    years = {y: q(1000, 84, gross_profit=m * 10, gross_revenue=1010, deductions=10) for y, m in margins.items()}
    t = statement_table({**RECORD, "years": years, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("gross_margin") < keys.index("gross_margin_vs_avg") < keys.index("deductions_share") < keys.index("selling")
    r = rows(t, "years")
    assert r["gross_margin_vs_avg"][4] == "-0.2400"  # 11% against the average 35% of 2021–2024
    assert r["gross_margin_vs_avg"][3] is None  # 2024 has only three years before it
    assert r["deductions_share"][4] == "0.0099"  # 10 / 1010


def test_net_financial_income_other_financial_costs_and_cash_received_against_financial_income_owner_25_11_2026():
    years = {"2025": q(2000, 164, fin_income=100, fin_expense=80, interest=60, interest_received=34)}
    t = statement_table({**RECORD, "years": years, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("interest") < keys.index("net_financial") < keys.index("fin_expense_other") < keys.index("fin_cash_share") < keys.index("associates")
    r = rows(t, "years")
    assert r["net_financial"][0] == "20000000000" and r["fin_expense_other"][0] == "-20000000000" and r["fin_cash_share"][0] == "0.3400"
    none = rows(statement_table({**RECORD, "years": {"2025": q(2000, 164, fin_income=0)}, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None), "years")
    assert none["fin_cash_share"][0] is None


def test_the_tax_group_gives_current_and_deferred_the_effective_rate_and_tax_paid_against_the_charge_owner_25_11_2026():
    """HPG 2021 shape: current 2.855,3, deferred −319,5 (a benefit), 2.535,8 in all on 37.056,8 before tax: 6,8%."""
    years = {"2025": q(2000, 164, tax=41, tax_current=45, tax_deferred=-4, tax_paid=-39, deferred_tax_assets=5, deferred_tax_liabilities=2)}
    quarters = {p: q(100, 10, tax=2.5) for p in ("2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4")}
    t = statement_table({**RECORD, "years": years, "quarters": quarters, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("equity_other") < keys.index("tax_current") < keys.index("market_cap")  # after Vốn chủ sở hữu
    r = rows(t, "years")
    assert r["tax_current"][0] == "-45000000000" and r["tax_deferred"][0] == "4000000000"  # costs negative, a deferred benefit positive
    assert r["etr"][0] == "0.2000"  # 41 / 205
    assert r["tax_paid_share"][0] == "0.9512"  # 39 / 41
    assert r["deferred_tax_assets"][0] == "5000000000" and r["deferred_tax_liabilities"][0] == "2000000000"
    rq = rows(t, "quarters")
    assert rq["etr"][-1] == "0.2000"  # 4 × 2,5 / (4 × 12,5)
    assert {x["key"]: x["label"] for x in t["quarters"]["rows"]}["etr"].endswith("(4 quý)")
    assert statement_table({**RECORD, "lines_version": 12}, closes=CLOSES, vnstock=None)["fixed_assets_pending"] is True


def test_the_per_share_group_sets_reported_eps_against_parent_profit_over_year_end_shares_owner_25_11_2026():
    """VNM 2020 shape: EPS 4.770 đ against 11.098,9 tỷ over 2.089,96 million shares (5.311 đ): the bonus and welfare fund and the weighting."""
    years = {"2025": {**q(2000, 164, charter_capital=1000, convertible_bonds=50), "eps": "1500"}}  # 100 million shares; EPS in đồng
    t = statement_table({**RECORD, "years": years, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("deferred_tax_liabilities") < keys.index("eps") < keys.index("market_cap")  # after Thuế TNDN
    r = rows(t, "years")
    assert r["eps_implied"][0] == "1640"  # 164 tỷ / 100 million shares
    assert r["eps_ratio"][0] == "0.91"  # 1.500 / 1.640
    assert r["convertible_bonds"][0] == "50000000000"
    assert statement_table({**RECORD, "lines_version": 13}, closes=CLOSES, vnstock=None)["fixed_assets_pending"] is True


def test_a_bank_shows_its_off_balance_balances_and_two_shares_of_its_loans():
    """Ngoại bảng ngân hàng (owner, 29/11/2026): period-end balances, never added over four quarters, and two lines over gross loans."""
    off = {"offbal_contingent": 60, "offbal_loan_guarantee": 10, "offbal_other_guarantee": 50, "offbal_lc": 40, "offbal_credit": 400,
           "offbal_fx": 300, "offbal_other": 0, "loans_gross": 2000}
    record = {**FIN_RECORD, "quarters": {**FIN_RECORD["quarters"], "2025-Q4": fin(80, **off), "2025-Q3": fin(79, offbal_credit=1, loans_gross=0)},
              "years": {**FIN_RECORD["years"], "2025": fin(164, **off)}}
    t = statement_table(record, closes=CLOSES, vnstock=None, kind="bank")
    keys = [r["key"] for r in t["quarters"]["rows"]]
    group = next(i for i, r in enumerate(t["quarters"]["rows"]) if r["label"] == "Ngoại bảng (nợ tiềm tàng và cam kết)")
    assert keys[group + 1:] == ["offbal_contingent", "offbal_loan_guarantee", "offbal_other_guarantee", "offbal_lc", "offbal_credit", "offbal_fx",
                                "offbal_other", "contingent_to_loans", "credit_to_loans"]
    indent = {r["key"]: r["indent"] for r in t["quarters"]["rows"]}
    assert indent["offbal_loan_guarantee"] == indent["offbal_other_guarantee"] == 1 and indent["offbal_contingent"] == 0
    r = rows(t, "quarters")
    i, k = t["quarters"]["periods"].index("2025-Q4"), t["quarters"]["periods"].index("2025-Q3")
    assert r["offbal_credit"][i] == "400000000000" and r["offbal_other"][i] == "0"  # the balance at the quarter's end, not four quarters
    assert r["contingent_to_loans"][i] == "0.0300" and r["credit_to_loans"][i] == "0.2000"  # 60 / 2000 ; 400 / 2000
    assert r["credit_to_loans"][k] is None and r["offbal_contingent"][k] is None  # no loans to divide by; a line not read stays empty
    y = rows(t, "years")
    assert y["credit_to_loans"][t["years"]["periods"].index("2025")] == "0.2000"


def test_a_year_with_lease_payments_in_the_commitment_book_shows_borrowings_with_them_over_equity():
    """Vay nếu tính cả tiền thuê (owner, 29/11/2026): IFRS 16 read roughly, undiscounted, only for the years the owner entered."""
    t = statement_table(RECORD, closes=CLOSES, vnstock=None, leases={"2025": "700"})
    keys = [r["key"] for r in t["years"]["rows"]]
    i = keys.index("debt_to_equity")
    assert keys[i + 1:i + 3] == ["lease_pay", "lease_debt_to_equity"]
    assert t["years"]["rows"][i + 2]["label"] == "Vay + tiền thuê phải trả / vốn chủ (chưa chiết khấu)"
    y = rows(t, "years")
    j, k = t["years"]["periods"].index("2025"), t["years"]["periods"].index("2024")
    assert y["debt_to_equity"][j] == "0.50" and y["lease_pay"][j] == "700000000000" and y["lease_debt_to_equity"][j] == "1.20"  # (500 + 700) / 1000
    assert y["lease_pay"][k] is None and y["lease_debt_to_equity"][k] is None  # 2024 not entered
    assert "lease_pay" not in [r["key"] for r in t["quarters"]["rows"]]  # the book is yearly
    assert "lease_pay" not in [r["key"] for r in statement_table(RECORD, closes=CLOSES, vnstock=None)["years"]["rows"]]  # nothing entered


def test_the_debt_group_gives_interest_paid_against_the_charge_and_accrued_expenses_owner_14_12_2026():
    """Lãi vay ghi nhận mà không trả (Behind the Numbers buổi 4, HAG 2021: 972 tỷ of interest expense, 66 tỷ paid, 3.089 + 654 tỷ accrued)."""
    years = {"2025": q(2000, 164, interest=972, interest_paid=-66, accrued_st=3089, accrued_lt=654),
             "2024": q(2000, 164, interest=0, interest_paid=-5)}
    t = statement_table({**RECORD, "years": years, "quarters": {}, "lines_version": 19}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("icr") < keys.index("interest_paid") < keys.index("interest_paid_share") < keys.index("accrued_st") < keys.index("accrued_lt") \
        < keys.index("cash_to_st_debt")
    labels = {r["key"]: r["label"] for r in t["years"]["rows"]}
    assert labels["interest_paid"] == "Tiền lãi vay đã trả (dòng tiền)" and labels["interest_paid_share"] == "Lãi vay đã trả ÷ chi phí lãi vay"
    assert labels["accrued_st"] == "Chi phí phải trả ngắn hạn" and labels["accrued_lt"] == "Chi phí phải trả dài hạn"
    r = rows(t, "years")
    i25, i24 = t["years"]["periods"].index("2025"), t["years"]["periods"].index("2024")
    assert r["interest_paid"][i25] == "-66000000000" and r["interest_paid_share"][i25] == "0.0679"  # 66 / 972
    assert r["accrued_st"][i25] == "3089000000000" and r["accrued_lt"][i25] == "654000000000"
    assert r["interest_paid_share"][i24] is None  # no interest expense: blank


def test_other_income_and_expense_under_other_profit_owner_14_12_2026():
    """Thu nhập khác bất thường lớn (KDH Q3/2026: 141,4 tỷ of other income, 129,4 of it contract termination compensation, against 189,0
    tỷ of profit before tax): the two parts of LN khác and other income against profit before tax, each period on its own."""
    years = {"2025": q(2000, 164, other_income=141, other_expense=15, other_profit=126, pbt=189),
             "2024": q(2000, 164, other_income=5, other_expense=2, other_profit=3, pbt=-10)}
    t = statement_table({**RECORD, "years": years, "quarters": {}, "lines_version": 20}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("other_profit") + 1 == keys.index("other_income") == keys.index("other_expense") - 1 == keys.index("other_income_share") - 2
    assert keys.index("other_income_share") < keys.index("pbt")
    labels = {r["key"]: r["label"] for r in t["years"]["rows"]}
    assert labels["other_income"] == "trong đó: thu nhập khác" and labels["other_expense"] == "chi phí khác"
    assert labels["other_income_share"] == "Thu nhập khác ÷ lợi nhuận trước thuế"
    r = rows(t, "years")
    i25, i24 = t["years"]["periods"].index("2025"), t["years"]["periods"].index("2024")
    assert r["other_income"][i25] == "141000000000" and r["other_expense"][i25] == "15000000000"
    assert r["other_income_share"][i25] == "0.7460"  # 141 / 189
    assert r["other_income_share"][i24] is None  # a loss before tax: blank


def test_interest_paid_and_accrued_lines_are_kept_owner_14_12_2026():
    """31170 Tiền lãi vay đã trả, 13160 Chi phí phải trả, 13312 Chi phí phải trả dài hạn; names checked in v4/financial_models on 14/12/2026."""
    from investment_agent.market.statements import LINES, LINES_VERSION
    assert (LINES[(3, 31170)], LINES[(1, 13160)], LINES[(1, 13312)]) == ("interest_paid", "accrued_st", "accrued_lt") and LINES_VERSION >= 19


def test_a_securities_firm_gets_its_fvtpl_revaluation_and_afs_rows_owner_14_12_2026():
    """Lãi đánh giá lại (Behind the Numbers buổi 4, mục 9): each revaluation line read by the sign of its block's total; four quarters summed."""
    quarters = {p: fin(10, pbt=20, fvtpl_gain=30, fvtpl_reval_up=12, fvtpl_loss=5, fvtpl_reval_down=2, afs_oci=-3) for p in FIN_RECORD["quarters"]}
    quarters["2025-Q4"] = fin(10, pbt=20, fvtpl_gain=30, fvtpl_reval_up=-4, fvtpl_loss=-5, fvtpl_reval_down=-2, afs_oci=-3)  # gain reversed; losses written negative
    years = {"2025": fin(164, pbt=200, fvtpl_gain=300, fvtpl_reval_up=150, fvtpl_loss=-60, fvtpl_reval_down=-40, afs_oci=-25), "2024": fin(84, pbt=-10)}
    t = statement_table({**FIN_RECORD, "kind": "securities", "quarters": quarters, "years": years}, closes=CLOSES, vnstock=None, kind="securities")
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys[keys.index("p_revenue") + 1:] == [None, "fvtpl_reval_net", "fvtpl_reval_share", "afs_oci"]
    assert t["years"]["rows"][keys.index("p_revenue") + 1]["label"] == "Lãi đánh giá lại (FVTPL, AFS)"
    y = rows(t, "years")
    j, k = t["years"]["periods"].index("2025"), t["years"]["periods"].index("2024")
    assert y["fvtpl_reval_net"][j] == "110000000000" and y["fvtpl_reval_share"][j] == "0.5500"  # 150 − 40 ; 110 / 200
    assert y["afs_oci"][j] == "-25000000000" and y["fvtpl_reval_net"][k] is None and y["fvtpl_reval_share"][k] is None
    q = rows(t, "quarters")
    i = t["quarters"]["periods"].index("2025-Q4")
    assert q["fvtpl_reval_net"][i] == "24000000000"  # 3 × (12 − 2) + (−4 − 2)
    assert q["fvtpl_reval_share"][i] == "0.3000" and q["afs_oci"][i] == "-12000000000"  # 24 / 80 ; 4 × −3
    labels = {r["key"]: r["label"] for r in t["quarters"]["rows"]}
    assert labels["fvtpl_reval_net"].endswith("(4 quý)") and labels["afs_oci"].endswith("(4 quý)")


def test_the_securities_layout_keeps_the_revaluation_lines_owner_14_12_2026():
    from investment_agent.market.statements import FIN_LINES_VERSION, LAYOUTS
    lines = LAYOUTS["securities"]["lines"]
    assert [lines[(90, c)] for c in (700039, 700041, 700046, 700048, 700076)] == \
        ["fvtpl_gain", "fvtpl_reval_up", "fvtpl_loss", "fvtpl_reval_down", "afs_oci"] and FIN_LINES_VERSION >= 5


def _dupont_record(years):
    return {**RECORD, "years": {y: q(rev, npat, total_assets=2000, equity=eq) for y, (rev, npat, eq) in years.items()}}


def test_dupont_splits_roe_into_margin_turnover_and_leverage_on_yearly_averages():
    # Phân rã ROE (DuPont), CGBA buổi 1 (14/12/2026): parent equity = equity − 10 of minority interests
    t = statement_table(_dupont_record({"2022": (1000, 50, 1000), "2023": (1000, 50, 1000), "2024": (1000, 100, 1010),
                                        "2025": (2000, 180, 1010)}), closes=CLOSES, vnstock=None)
    r = rows(t, "years")
    assert r["dupont_margin"] == ["0.0500", "0.0500", "0.1000", "0.0900"]  # the margin needs no year before
    assert r["asset_turnover"] == [None, "0.50", "0.50", "1.00"]  # the first year has no year before for the averages
    assert r["equity_multiplier"] == [None, "2.02", "2.01", "2.00"]  # 2000 over (990 + 1000) / 2
    m, a, e = (Decimal("0.1"), Decimal("0.5"), Decimal(2000) / Decimal(995))
    assert Decimal(r["roe"][2]) == (m * a * e).quantize(Decimal("0.0001"))
    # the factor whose log changed most against the year before, with its direction
    assert r["dupont_driver"] == [None, None, "Biên ↑", "Vòng quay ↑"]
    group = [row for row in t["years"]["rows"] if row["kind"] == "group"][-2]  # before Điểm Z
    assert group["label"].startswith("Phân rã ROE (DuPont)")
    assert next(row for row in t["years"]["rows"] if row["key"] == "dupont_driver")["kind"] == "text"


def test_strategy_focus_scale_from_ten_percent_sales_efficiency_from_one_point_of_gross_margin_owner_15_12_2026():
    """Trọng tâm chiến lược (owner, 15/12/2026; CGBA buổi 3 mục 5.1 và 6.1): against a year before, sales up 10% or more is scale, the gross
    margin up one point or more is efficiency; both, either or neither; blank without both years' sales above zero and gross profit."""
    years = {"2021": q(1000, 50), "2022": q(1000, 50), "2023": q(1200, 50, gross_profit=252),  # +20% sales, margin 20% → 21%: both
             "2024": q(1260, 50, gross_profit=289.8),  # +5% sales, margin 21% → 23%: efficiency
             "2025": q(1386, 50, gross_profit=290), "2026": q(1386, 50, gross_profit=290)}  # +10% sales, margin falls: scale; flat: neither
    t = statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None)
    assert rows(t, "years")["strategy_focus"] == [None, "Chưa rõ", "Cả hai", "Hiệu quả", "Quy mô", "Chưa rõ"]
    row = next(r for r in t["years"]["rows"] if r["key"] == "strategy_focus")
    assert row["kind"] == "text" and "+10%" in row["label"] and "+1 điểm %" in row["label"]
    no_gross = {**years, "2022": {k: v for k, v in years["2022"].items() if k != "gross_profit"}}
    assert rows(statement_table({**RECORD, "years": no_gross}, closes=CLOSES, vnstock=None), "years")["strategy_focus"][1:3] == [None, None]
    tq = statement_table({**RECORD, "quarters": QUARTERS}, closes=CLOSES, vnstock=None)
    labels = {r["key"]: r["label"] for r in tq["quarters"]["rows"]}
    assert labels["strategy_focus"].endswith("(4 quý)")


def test_dupont_shows_a_loss_margin_but_no_driver_across_a_loss():
    t = statement_table(_dupont_record({"2022": (1000, 50, 1000), "2023": (1000, 50, 1000), "2024": (1000, -10, 1000),
                                        "2025": (1000, 50, 1000)}), closes=CLOSES, vnstock=None)
    r = rows(t, "years")
    assert r["dupont_margin"][2] == "-0.0100"
    assert r["dupont_driver"] == [None, None, None, None]


def test_dupont_quarters_use_four_quarters_over_the_quarter_end_and_the_same_quarter_a_year_before():
    quarters = {p: {**f, "total_assets": str(2000 * B)} for p, f in QUARTERS.items()}
    t = statement_table({**RECORD, "quarters": quarters}, closes=CLOSES, vnstock=None)
    r = rows(t, "quarters")
    i, j = t["quarters"]["periods"].index("2025-Q4"), t["quarters"]["periods"].index("2024-Q4")
    assert (r["dupont_margin"][i], r["asset_turnover"][i], r["equity_multiplier"][i]) == ("0.1889", "0.45", "2.02")  # 170 / 900
    assert (r["dupont_margin"][j], r["asset_turnover"][j], r["dupont_driver"][i]) == ("0.1800", None, None)  # no 2023-Q4 to average with
    labels = {row["key"]: row["label"] for row in t["quarters"]["rows"]}
    assert labels["asset_turnover"].endswith("(4 quý)") and not labels["dupont_driver"].endswith("(4 quý)")


def test_ebit_split_shows_interest_tax_and_profit_as_shares_of_ebit_that_add_up_to_one():
    # Phân bổ EBIT, CGBA buổi 1 (14/12/2026): EBIT = interest + tax + profit after tax (minority interests included)
    t = statement_table(RECORD, closes=CLOSES, vnstock=None)
    y = rows(t, "years")
    j = t["years"]["periods"].index("2025")  # EBIT 229 = 24 of interest + 41 of tax + 164 of profit
    assert (y["interest_to_ebit"][j], y["tax_to_ebit"][j], y["npat_to_ebit"][j]) == ("0.1048", "0.1790", "0.7162")
    rq = rows(t, "quarters")
    i = t["quarters"]["periods"].index("2025-Q4")  # four quarters: 24 + 42,5 + 170 = 236,5
    assert (rq["interest_to_ebit"][i], rq["tax_to_ebit"][i], rq["npat_to_ebit"][i]) == ("0.1015", "0.1797", "0.7188")
    assert rq["interest_to_ebit"][t["quarters"]["periods"].index("2024-Q3")] is None  # 2023 quarters are missing
    labels = {r["key"]: r["label"] for r in t["quarters"]["rows"]}
    assert labels["npat_to_ebit"].endswith("(4 quý)")
    groups = [r["label"] for r in t["years"]["rows"] if r["kind"] == "group"]
    assert groups[groups.index("EBIT · EBITDA") + 1].startswith("Phân bổ EBIT")


def test_ebit_split_is_blank_when_ebit_is_not_positive():
    years = {**YEARS, "2025": q(2000, -40, interest=24, pbt=-50, tax=-10)}  # EBIT −26
    y = rows(statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None), "years")
    assert y["interest_to_ebit"][-1] is None and y["tax_to_ebit"][-1] is None and y["npat_to_ebit"][-1] is None


def test_three_year_compound_growth_of_revenue_and_parent_profit():
    # Tăng trưởng kép 3 năm (owner, 14/12/2026): beside VNDirect's mean of three yearly growths, which overstates after a dip
    years = {str(y): q(rev, npat) for y, rev, npat in ((2021, 1000, 100), (2022, 1100, 20), (2023, 1200, 60), (2024, 1331, 125),
                                                         (2025, 1500, -5))}
    t = statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None)
    y = rows(t, "years")
    assert y["revenue_cagr3"] == [None, None, None, "0.1000", "0.1089"]  # 1331 / 1000 ; (1500 / 1100)^(1/3) − 1
    assert y["npat_parent_cagr3"][3] == "0.0772" and y["npat_parent_cagr3"][4] is None  # (125 / 100)^(1/3) − 1 ; a loss now
    rq = rows(t, "quarters")
    assert all(v is None for v in rq["revenue_cagr3"])  # quarters of 2024–2025 only: no four quarters three years before
    labels = {r["key"]: r["label"] for r in t["quarters"]["rows"]}
    assert labels["revenue_cagr3"] == "Tăng trưởng kép 3 năm (CAGR) (4 quý)"


def test_quarterly_compound_growth_uses_four_quarters_against_the_four_three_years_before():
    quarters = {f"{y}-Q{k}": q(100 * (y - 2020), 10 * (y - 2020)) for y in (2021, 2022, 2023, 2024) for k in (1, 2, 3, 4)}
    rq = rows(statement_table({**RECORD, "quarters": quarters}, closes=CLOSES, vnstock=None), "quarters")
    i = sorted(quarters).index("2024-Q4")
    assert rq["revenue_cagr3"][i] == "0.5874"  # (1600 / 400)^(1/3) − 1


# Điểm Z, CGBA tệp 2.3c (15/12/2026): the lesson's HPG figures, which are VNDirect's year 2017 (labelled 31/12/2018 in the lesson), at its
# price 35.000 đ and 1.516.909.673 shares: Altman 4 biến 6,56, Altman 5 biến 3,71, Taffler 0,68.
HPG_2017 = {"revenue": "46161", "pbt": "9288", "interest": "479", "current_assets": "33068", "total_assets": "53022",
            "current_liabilities": "18519", "liabilities": "20624", "retained": "13397"}


def _z_record(lines=HPG_2017, close="35", period="2017"):
    year = {k: str(Decimal(v) * B) for k, v in lines.items()} | {"charter_capital": str(1516909673 * 10000)}
    return {**RECORD, "years": {period: year}, "year_end_close": {period: {"date": "2017-12-29", "close": close}} if close else {}}


def test_z_scores_match_the_lessons_hpg_sheet_owner_15_12_2026():
    t = statement_table(_z_record(), closes=CLOSES, vnstock=None)
    y = rows(t, "years")
    assert (y["z_altman4"], y["z_altman5"], y["z_taffler"]) == (["6.56"], ["3.71"], ["0.68"])
    assert (y["z_altman4_zone"], y["z_altman5_zone"], y["z_taffler_zone"]) == (["an toàn"], ["an toàn"], ["an toàn"])
    groups = [r["label"] for r in t["years"]["rows"] if r["kind"] == "group"]
    assert groups[-1].startswith("Điểm Z")


def test_z_score_zones_follow_the_lessons_cut_offs():
    # Altman 4 biến: above 2,6 safe, 1,1 to 2,6 grey, under 1,1 distress; Altman 5 biến: from 3,0 safe, 2,7 caution, 1,8 grey, under 1,8
    # distress; Taffler: above 0,3 safe, 0,2 to 0,3 grey, under 0,2 distress. A loss-making, thinly capitalised year falls in distress.
    weak = {**HPG_2017, "revenue": "10000", "pbt": "-3000", "retained": "-2000", "current_assets": "15000"}
    y = rows(statement_table(_z_record(weak, close="5"), closes=CLOSES, vnstock=None), "years")
    assert Decimal(y["z_altman4"][0]) < Decimal("1.1") and y["z_altman4_zone"] == ["nguy hiểm"]
    assert Decimal(y["z_altman5"][0]) < Decimal("1.8") and y["z_altman5_zone"] == ["nguy hiểm"]
    assert Decimal(y["z_taffler"][0]) < Decimal("0.2") and y["z_taffler_zone"] == ["nguy hiểm"]


def test_z_scores_stay_blank_without_their_parts():
    # no year-end close: no market value, so neither Altman score; Taffler needs no price
    y = rows(statement_table(_z_record(close=None), closes=CLOSES, vnstock=None), "years")
    assert y["z_altman4"] == [None] and y["z_altman5"] == [None] and y["z_altman4_zone"] == [None] and y["z_taffler"] == ["0.68"]
    # no retained earnings line: no Altman score
    lines = {k: v for k, v in HPG_2017.items() if k != "retained"}
    y = rows(statement_table(_z_record(lines), closes=CLOSES, vnstock=None), "years")
    assert y["z_altman4"] == [None] and y["z_altman5"] == [None] and y["z_taffler"] == ["0.68"]
    # no liabilities: nothing to divide by
    y = rows(statement_table(_z_record({**HPG_2017, "liabilities": "0"}), closes=CLOSES, vnstock=None), "years")
    assert y["z_altman4"] == [None] and y["z_taffler"] == [None]


def test_quarterly_z_scores_use_four_quarters_of_flows_and_the_quarter_end():
    flows = ("revenue", "pbt", "interest")
    quarters = {}
    for k in (1, 2, 3, 4):  # each quarter a quarter of the year's revenue, profit and interest; the balance sheet at every quarter end
        quarters[f"2017-Q{k}"] = {key: str(Decimal(v) * B / (4 if key in flows else 1)) for key, v in HPG_2017.items()} \
            | {"charter_capital": str(1516909673 * 10000)}
    record = {**RECORD, "quarters": quarters, "quarter_end_close": {"2017-Q4": {"date": "2017-12-29", "close": "35"}}}
    t = statement_table(record, closes=CLOSES, vnstock=None)
    r = rows(t, "quarters")
    i = t["quarters"]["periods"].index("2017-Q4")
    assert (r["z_altman4"][i], r["z_altman5"][i], r["z_taffler"][i]) == ("6.56", "3.71", "0.68")
    assert r["z_taffler"][t["quarters"]["periods"].index("2017-Q3")] is None  # 2016 quarters are missing
    labels = {row["key"]: row["label"] for row in t["quarters"]["rows"]}
    assert labels["z_altman4"].endswith("(4 quý)")


def test_profit_to_minority_deferred_tax_eps_on_par_and_net_working_capital_owner_22_12_2026():
    """Báo cáo kết quả kinh doanh (Đọc BCTC, Long Phan): the consolidated profit and the part of it outside the parent, the deferred tax
    in it, EPS on the 10.000 đ par (VNM: 5.478 đ, 54,78%), and net working capital (current assets − current liabilities) with the
    revenue it turns."""
    def with_npat(base, npat, **more):  # q() sets the consolidated profit to the parent's
        return {**base, **{k: str(Decimal(str(v)) * B) for k, v in {"npat": npat, **more}.items()}}
    years = {"2024": with_npat(q(1000, 80), 100, minority_profit=20, current_assets=700, current_liabilities=500),
             "2025": {**with_npat(q(2000, 150), 200, minority_profit=50, tax_deferred=-30, current_assets=900, current_liabilities=500), "eps": "5478"}}
    quarters = {p: with_npat(q(100, 10), 12, minority_profit=2, current_assets=900, current_liabilities=1000) for p in ("2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4")}
    t = statement_table({**RECORD, "years": years, "quarters": quarters, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("pbt") < keys.index("npat") < keys.index("minority_profit") < keys.index("minority_profit_share") < keys.index("npat_parent")
    assert keys.index("tax_deferred") < keys.index("deferred_tax_share") and keys.index("eps") < keys.index("eps_to_par")
    r = rows(t, "years")
    assert r["npat"][1] == "200000000000" and r["minority_profit"][1] == "50000000000" and r["minority_profit_share"][1] == "0.2500"
    assert r["deferred_tax_share"][1] == "0.1500"  # a 30 tỷ deferred benefit in 200 tỷ of profit
    assert r["deferred_tax_share"][0] is None  # no deferred line that year
    assert r["eps_to_par"][1] == "0.5478"
    assert r["nwc"][1] == "400000000000" and r["nwc_turnover"][1] == "5.00"  # 2000 / 400
    rq = rows(t, "quarters")
    assert rq["minority_profit_share"][-1] == "0.1667"  # 2 / 12
    assert rq["nwc"][-1] == "-100000000000" and rq["nwc_turnover"][-1] is None  # negative: no turnover
    loss = {"2025": with_npat(q(2000, -50), -40, minority_profit=10)}
    assert rows(statement_table({**RECORD, "years": loss, "quarters": {}, "lines_version": 14}, closes=CLOSES, vnstock=None), "years")["minority_profit_share"][0] is None


def test_the_parent_profit_left_out_of_eps_is_shown_for_years_owner_22_12_2026():
    """In Vietnam basic EPS takes the bonus and welfare fund off the parent's profit and divides by the weighted shares: VNM 2019, 10.581 tỷ
    against 5.478 đ × 1.741,4 million shares (9.540 tỷ). VNDirect gives the fund's balance only, so the gap is shown whole, not split."""
    years = {"2025": {**q(2000, 164, charter_capital=1000), "eps": "1500"}}  # 100 million shares
    quarters = {"2025-Q4": {**q(100, 10, charter_capital=1000), "eps": "1500"}}
    t = statement_table({**RECORD, "years": years, "quarters": quarters, "lines_version": 14}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("eps_ratio") < keys.index("eps_gap") < keys.index("eps_to_par")
    assert rows(t, "years")["eps_gap"][0] == "14000000000"  # 164 tỷ − 1.500 đ × 100 million shares
    assert rows(t, "quarters")["eps_gap"][0] is None  # years only: the fund is set aside from the year's profit


def test_the_cash_flow_group_has_the_three_flows_their_signs_and_the_cash_they_move_owner_22_12_2026():
    """Báo cáo lưu chuyển tiền tệ (Đọc BCTC, Long Phan): CFO, CFI, CFF and the cash at the start, the exchange effect and the end; VJC 2018:
    6.862 + 237 + 67 = 7.165 tỷ (one tỷ of rounding is within the check). 2019: operations −2.027, investing −3.101, financing +3.400."""
    vjc = {"2018": {**q(53577, 5000), "cfo": "4429", "cfi": "-178", "cff": "-4015", "net_cash_flow": "237", "cash_begin": "6862",
                    "cash_fx": "67", "cash_end": "7165"},
           "2019": {**q(50603, 3800), "cfo": "-2027", "cfi": "-3101", "cff": "3400", "net_cash_flow": "-1728", "cash_begin": "7165",
                    "cash_fx": "-73", "cash_end": "6000"}}  # 7.165 − 1.728 − 73 = 5.364, not 6.000: a check
    years = {y: {k: (str(Decimal(v) * B) if k in ("cfo", "cfi", "cff", "net_cash_flow", "cash_begin", "cash_fx", "cash_end") else v)
                 for k, v in f.items()} for y, f in vjc.items()}
    t = statement_table({**RECORD, "years": years, "quarters": {}, "lines_version": 23}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("cfo") < keys.index("cfi") < keys.index("cff") < keys.index("net_cash_flow") < keys.index("cash_begin") \
        < keys.index("cash_fx") < keys.index("cash_end") < keys.index("cash_pattern") < keys.index("capex")
    r = rows(t, "years")
    assert r["cfi"] == ["-178000000000", "-3101000000000"] and r["cash_end"][0] == "7165000000000"
    assert r["cash_pattern"] == ["+ − −: kinh doanh tạo tiền đủ đầu tư và trả nợ, cổ tức",
                                 "− − +: kinh doanh âm mà vẫn đầu tư, nhờ vay hoặc phát hành"]
    cash = [c for c in t["checks"] if c["check"] == "cash_end"]
    assert cash == [{"period": "2019", "check": "cash_end", "label": "Tiền đầu kỳ + lưu chuyển thuần + ảnh hưởng tỷ giá ≠ tiền cuối kỳ",
                     "a": "5364000000000", "b": "6000000000000"}]


def test_costs_and_core_profit_as_shares_of_net_revenue_with_the_change_on_a_year_before_owner_22_12_2026():
    # Bài Các phương pháp phân tích BCTC, so sánh dọc: each cost line over net revenue, and the change in points on the same period a year before
    years = {"2024": q(1000, 84, fin_expense=30, interest=24), "2025": q(2000, 164, fin_expense=30, interest=24)}
    t = statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    shares = ["cogs_share", "cogs_share_pts", "selling_share", "selling_share_pts", "admin_share", "admin_share_pts", "interest_share",
              "fin_other_share", "core_margin"]
    assert keys[keys.index("cogs_share"):keys.index("cogs_share") + len(shares)] == shares
    r = rows(t, "years")
    assert [r[k][1] for k in shares] == ["0.8000", "0.0000", "0.0050", "-0.0050", "0.0025", "-0.0025", "0.0120", "0.0030", "0.1925"]
    assert r["selling_share_pts"][0] is None  # 2024 has no year before it
    labels = {row["key"]: row["label"] for row in t["years"]["rows"]}
    assert labels["cogs_share"] == "Giá vốn ÷ doanh thu thuần" and labels["core_margin"] == "LN HĐKD lõi ÷ doanh thu thuần"
    assert labels["selling_share_pts"] == "so cùng kỳ (điểm %)"
    qr = rows(statement_table(RECORD, closes=CLOSES, vnstock=None), "quarters")
    assert qr["selling_share"][-1] == "0.0417" and qr["selling_share_pts"][-1] == "-0.0298"  # 10 / 240 against 10 / 140


def test_dupont_two_factors_roa_times_leverage_gives_roe_owner_22_12_2026():
    # Bài Phân tích DuPont: ROE = ROA × đòn bẩy; ROA = biên ròng × vòng quay; the leverage adds ROE − ROA
    t = statement_table(_dupont_record({"2023": (1000, 50, 1000), "2024": (1000, 100, 1010)}), closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys[keys.index("equity_multiplier") + 1:keys.index("equity_multiplier") + 4] == ["dupont_roa", "dupont_roe", "dupont_lift"]
    r = rows(t, "years")
    assert r["dupont_roa"] == [None, "0.0500"]  # 0.1 × 0.5
    assert r["dupont_roe"] == [None, "0.1005"] and r["dupont_roe"][1] == r["roe"][1]  # 0.05 × 2000 / 995
    assert r["dupont_lift"] == [None, "0.0505"]
    labels = {row["key"]: row["label"] for row in t["years"]["rows"]}
    assert labels["dupont_roa"].startswith("ROA") and labels["dupont_roe"].startswith("ROE = ROA × đòn bẩy")
    tq = statement_table(RECORD, closes=CLOSES, vnstock=None)
    assert {r["key"]: r["label"] for r in tq["quarters"]["rows"]}["dupont_roa"].endswith("(4 quý)")


def test_pretax_margin_and_the_gross_profit_cushion_owner_22_12_2026():
    # Bài Bộ chỉ số sinh lợi: lợi nhuận biên = LNTT ÷ doanh thu; lãi gộp là nguồn trả chi phí bán hàng, quản lý
    years = {"2024": q(1000, 84), "2025": q(2000, 164, gross_profit=20)}  # 2025: selling 10 + admin 5 eat 75% of a gross profit of 20
    t = statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None)
    keys = [r["key"] for r in t["years"]["rows"]]
    assert keys.index("pbt_margin") == keys.index("pbt") + 1
    assert keys.index("sga_to_gross") == keys.index("core_margin") + 1
    r = rows(t, "years")
    assert r["pbt_margin"] == ["0.1050", "0.1025"]  # 105 / 1000; 205 / 2000
    assert r["sga_to_gross"] == ["0.0750", "0.7500"]  # 15 / 200; 15 / 20
    labels = {row["key"]: row["label"] for row in t["years"]["rows"]}
    assert labels["pbt_margin"].startswith("Biên LNTT") and "đệm lãi gộp" in labels["sga_to_gross"]
    no_gross = rows(statement_table({**RECORD, "years": {"2025": q(2000, 164, gross_profit=-5)}}, closes=CLOSES, vnstock=None), "years")
    assert no_gross["sga_to_gross"] == [None]  # a gross loss leaves no cushion to measure


def test_a_thin_gross_profit_cushion_carries_the_owner_threshold_owner_22_12_2026():
    t = statement_table(RECORD, closes=CLOSES, vnstock=None)
    for part in ("years", "quarters"):
        row = next(r for r in t[part]["rows"] if r["key"] == "sga_to_gross")
        assert row["benchmark"] == {"side": "ceil", "value": "0.8",
                                    "text": "chi phí bán hàng + quản lý dưới 80% lợi nhuận gộp (từ 80% là lãi gộp mỏng)"}
    assert "benchmark" not in next(r for r in t["years"]["rows"] if r["key"] == "pbt_margin")


def test_years_carry_eps_growth_on_the_company_s_own_basis_with_the_reason_of_each_blank_year():
    """EPS cùng cơ sở (bài Chỉ số sinh lợi HPG, owner 22/12/2026): from the audited income statement, as market/audit_opinions reads it."""
    basis = {"2025": {"growth": "0.2500", "missing": None}, "2024": {"growth": None, "missing": "Không thấy dòng lãi cơ bản trên cổ phiếu (trang 9)"}}
    table = statement_table(RECORD, closes=CLOSES, vnstock=None, eps_basis=basis)
    row = next(r for r in table["years"]["rows"] if r["key"] == "eps_same_growth")
    assert row["label"] == "EPS % so cùng kỳ (cùng cơ sở cổ phiếu, BCTC kiểm toán)"
    assert row["values"] == [None, "0.2500"]
    assert row["notes"] == ["Không thấy dòng lãi cơ bản trên cổ phiếu (trang 9)", None]
    quarter = next(r for r in table["quarters"]["rows"] if r["key"] == "eps_same_growth")
    assert set(quarter["values"]) == {None} and "notes" not in quarter
    plain = next(r for r in statement_table(RECORD, closes=CLOSES, vnstock=None)["years"]["rows"] if r["key"] == "eps_same_growth")
    assert plain["values"] == [None, None] and plain["notes"] == ["Chưa đọc trang báo cáo kết quả kinh doanh đã kiểm toán của năm này"] * 2


def test_growth_chain_reads_revenue_profit_and_eps_growth_of_each_year():
    """Chuỗi tăng trưởng (bài Chỉ số sinh lợi HPG, owner 22/12/2026): LNST công ty mẹ against revenue (net margin wider or narrower), EPS on
    its own basis against LNST, marked from 10 points slower (profit not reaching each share)."""
    from investment_agent.valuation.statement_table import growth_chain
    years = {"2023": {"revenue": "100", "npat_parent": "10"}, "2024": {"revenue": "150", "npat_parent": "20"},
             "2025": {"revenue": "120", "npat_parent": "21"}}
    basis = {"2024": {"growth": "0.7500", "missing": None}, "2025": {"growth": None, "missing": "Không thấy dòng lãi cơ bản trên cổ phiếu (trang 9)"}}
    chain = growth_chain(years, basis)
    assert chain["2024"] == {"doanh_thu": "0.5000", "lnst_cong_ty_me": "1.0000", "eps_cung_co_so": "0.7500", "lnst_hon_eps": "0.2500",
                             "khong_ve_co_phieu": True, "eps_thieu": None,
                             "doc": "Doanh thu +50,0% → LNST công ty mẹ +100,0% → EPS +75,0%: biên ròng mở rộng; "
                                    "EPS chậm hơn LNST 25,0 điểm %, lợi nhuận không về tới từng cổ phiếu (phát hành thêm, ESOP, chuyển đổi)"}
    assert chain["2025"]["doc"] == ("Doanh thu −20,0% → LNST công ty mẹ +5,0%: biên ròng mở rộng; "
                                    "chưa có EPS cùng cơ sở (Không thấy dòng lãi cơ bản trên cổ phiếu (trang 9))")
    assert chain["2025"]["khong_ve_co_phieu"] is None and chain["2025"]["eps_thieu"] == "Không thấy dòng lãi cơ bản trên cổ phiếu (trang 9)"
    assert "2023" not in chain  # no year before it
    near = growth_chain(years, {"2024": {"growth": "0.9500", "missing": None}})["2024"]
    assert near["khong_ve_co_phieu"] is False and near["doc"].endswith("EPS theo kịp LNST (chậm hơn 5,0 điểm %)")
    fast = growth_chain(years, {"2024": {"growth": "1.2000", "missing": None}})["2024"]
    assert fast["doc"].endswith("EPS tăng nhanh hơn LNST 20,0 điểm % (mua lại cổ phiếu, số cổ phiếu bình quân giảm, hoặc trích quỹ khen thưởng phúc lợi ít đi)")


def test_the_table_marks_eps_lagging_profit_from_10_points_and_gives_a_short_reading():
    basis = {"2025": {"growth": "0.5000", "missing": None}}
    table = statement_table(RECORD, closes=CLOSES, vnstock=None, eps_basis=basis)
    r = {x["key"]: x for x in table["years"]["rows"]}
    assert r["eps_lag"]["values"][1] == str((Decimal(164) / 84 - 1 - Decimal("0.5")).quantize(Decimal("0.0001")))
    assert r["eps_lag"]["benchmark"] == {"side": "ceil", "value": "0.1",
                                             "text": "EPS cùng cơ sở tăng chậm hơn LNST công ty mẹ dưới 10 điểm % (từ 10 điểm: lợi nhuận không về tới cổ phiếu)"}
    assert r["growth_chain"]["values"] == [None, "biên ròng thu hẹp · EPS chậm hơn"]


def test_activity_ratios_run_on_average_balances_and_365_days_owner_22_12_2026():
    """Bộ chỉ số hoạt động (bài Vòng quay tài sản và chu kỳ tạo tiền): inventory turnover, DIO, DSO on customer receivables, DPO on
    short-term trade payables over cost of sales, CCC = DIO + DSO − DPO; years over the average of the year's end and the year before's."""
    years = {"2024": q(1000, 84, inventory=100, ar_customers=50, payables_st=60),
             "2025": q(2000, 164, inventory=300, ar_customers=150, payables_st=100)}
    record = {**RECORD, "years": years}
    r = rows(statement_table(record, closes=CLOSES, vnstock=None), "years")
    # 2025: cost of sales 1600, average inventory 200, receivables 100, payables 80, revenue 2000
    assert r["inventory_turnover"] == [None, "8.00"]
    assert r["receivables_turnover"] == [None, "20.00"]  # 2000 / 100 (bài Chỉ số hoạt động HPG: vòng quay phải thu, lần/năm)
    assert r["payables_turnover"] == [None, "20.00"]     # 1600 / 80
    assert r["dio"] == [None, "45.6"]       # 200 / 1600 × 365
    assert r["dso"] == [None, "18.3"]       # 100 / 2000 × 365
    assert r["dpo"] == [None, "18.3"]       # 80 / 1600 × 365
    assert r["ccc"] == [None, "45.6"]       # 45.625 + 18.25 − 18.25
    table = statement_table(record, closes=CLOSES, vnstock=None)
    labels = {x["key"]: x["label"] for x in table["years"]["rows"]}
    assert labels["ccc"] == "Chu kỳ chuyển đổi tiền mặt (CCC = DIO + DSO − DPO)"
    assert next(x for x in table["quarters"]["rows"] if x["key"] == "dio")["label"].endswith("(4 quý)")


def test_activity_ratios_are_blank_without_a_balance_or_a_positive_flow():
    years = {"2024": q(1000, 84, inventory=100, ar_customers=50), "2025": q(2000, 164, inventory=300, ar_customers=150, payables_st=100)}
    r = rows(statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None), "years")
    assert r["dpo"] == [None, None] and r["ccc"] == [None, None]  # no payables the year before
    assert r["payables_turnover"] == [None, None] and r["receivables_turnover"][1] == "20.00"
    assert r["dio"][1] == "45.6"


def test_liquidity_ratios_at_each_period_end_owner_22_12_2026():
    """Bài Chỉ số thanh khoản HPG: hiện hành, nhanh, bằng tiền, tức thời at the period's end, years and quarters alike, as a time series;
    HPG 2021 1,28 / 0,71 / 0,31 / 0,55."""
    hpg = {"current_assets": "94155", "inventory": "42134", "cash": "22471", "st_investments": "18236", "current_liabilities": "73459"}
    record = {**RECORD, "years": {"2021": hpg, "2020": {"current_assets": "1", "current_liabilities": "0"}}, "quarters": {"2021-Q4": hpg}}
    table = statement_table(record, closes=CLOSES, vnstock=None)
    r = rows(table, "years")
    assert [r[k] for k in ("current_ratio", "quick_ratio", "cash_ratio", "immediate_ratio")] == [
        [None, "1.28"], [None, "0.71"], [None, "0.31"], [None, "0.55"]]  # 2020: no positive current liabilities
    assert rows(table, "quarters")["immediate_ratio"] == ["0.55"]
    labels = {x["key"]: x["label"] for x in table["quarters"]["rows"]}
    assert labels["immediate_ratio"] == "Thanh toán tức thời ((tiền + đầu tư ngắn hạn) ÷ nợ ngắn hạn)"  # a balance at the end: no (4 quý)
    groups = [x["label"] for x in table["years"]["rows"] if x["kind"] == "group"]
    assert groups.index("Khả năng thanh toán") == groups.index("Vốn lưu động ròng") - 1


def test_capital_structure_at_each_period_end_owner_23_12_2026():
    """Bài Chỉ số cấu trúc vốn HPG: D/E, nợ vay ròng ÷ vốn chủ, vay dài hạn ÷ vốn chủ và ÷ tổng tài sản, nợ vay ròng ÷ EBITDA at the
    period's end; HPG 2021 57.211 ÷ 90.780 = 0,63 (the lesson writes 0,49), 16.504 ÷ 90.780 = 0,18, 16.504 ÷ 45.657 = 0,36."""
    hpg = {"st_debt": "43747", "lt_debt": "13464", "cash": "22471", "st_investments": "18236", "equity": "90780", "total_assets": "178236",
           "pbt": "37054", "interest": "2526", "depreciation": "6077"}
    rich = {**hpg, "cash": "60000"}
    record = {**RECORD, "years": {"2021": hpg, "2020": {**hpg, "equity": "0"}, "2022": rich}, "quarters": {"2021-Q4": hpg}}
    table = statement_table(record, closes=CLOSES, vnstock=None)
    r = rows(table, "years")
    assert r["debt_equity_book"] == [None, "0.63", "0.63"]  # 2020: no positive equity
    assert r["net_debt_equity"] == [None, "0.18", "-0.23"]  # 2022: more cash than borrowings
    assert r["lt_debt_equity"] == [None, "0.15", "0.15"]
    assert r["lt_debt_assets"][1] == "0.0755"
    assert r["net_debt_ebitda"][1] == "0.36"
    q = {x["key"]: x for x in table["quarters"]["rows"]}
    assert q["net_debt_ebitda"]["label"].endswith("(4 quý)") and q["net_debt_ebitda"]["values"] == [None]  # one quarter: no four-quarter EBITDA
    assert q["debt_equity_book"]["values"] == ["0.63"]
    groups = [x["label"] for x in table["years"]["rows"] if x["kind"] == "group"]
    assert groups.index("Cấu trúc vốn (nợ chịu lãi)") == groups.index("Nợ vay") + 1


def test_cash_payout_and_retention_by_year_and_four_quarters_owner_23_12_2026():
    """Bài Cấu trúc vốn (mục tỷ lệ trả cổ tức): cổ tức tiền đã trả ÷ LNST công ty mẹ and 1 − that; HPG 2021 1.693 ÷ 34.478 = 4,91%."""
    years = {"2021": {"dividends_paid": "-1693", "npat_parent": "34478"}, "2022": {"dividends_paid": "0", "npat_parent": "8484"},
             "2023": {"dividends_paid": "-8", "npat_parent": "-10"}, "2024": {"npat_parent": "100"}}
    quarters = {f"2025-Q{k}": {"dividends_paid": "-10", "npat_parent": "50"} for k in (1, 2, 3, 4)}
    table = statement_table({**RECORD, "years": years, "quarters": quarters}, closes=CLOSES, vnstock=None)
    r = rows(table, "years")
    assert r["dividends_cash"] == ["1693", "0", "8", None]
    assert r["payout_cash"] == ["0.0491", "0.0000", None, None]  # 2023: a loss; 2024: no dividend line
    assert r["retention"] == ["0.9509", "1.0000", None, None]
    q = {x["key"]: x for x in table["quarters"]["rows"]}
    assert q["payout_cash"]["values"] == [None, None, None, "0.2000"] and q["payout_cash"]["label"].endswith("(4 quý)")
    assert q["dividends_cash"]["values"][-1] == "10"
    groups = [x["label"] for x in table["years"]["rows"] if x["kind"] == "group"]
    assert groups.index("Cổ tức tiền") == groups.index("Vốn chủ sở hữu") + 1


def test_a_years_figure_kept_because_its_quarters_give_it_is_shown_as_checked():
    checked = [{"period": "2023", "line": "revenue", "values": ["1", "2"], "kept": "2", "by": "sum4"}]
    assert statement_table({**RECORD, "years_checked": checked}, closes=CLOSES, vnstock={})["checked"] == checked
    assert statement_table(RECORD, closes=CLOSES, vnstock={})["checked"] == []


def test_the_table_carries_the_fiscal_year_note_it_is_given():
    assert statement_table(RECORD, closes=CLOSES, vnstock={}, fiscal_note="Năm ở đây là năm dương lịch")["fiscal_note"] == "Năm ở đây là năm dương lịch"
    assert statement_table(RECORD, closes=CLOSES, vnstock={})["fiscal_note"] is None


def test_a_company_whose_year_ends_in_june_gets_its_own_years_from_four_quarters_owner_23_12_2026():
    """Chế độ Năm tài chính: flows the four quarters Q3–Q2, balances the last quarter's, cash at the start the first's; EPS left blank
    (quarterly EPS do not add up); only years with all four quarters; named by their end (NTC 06/2025)."""
    from investment_agent.valuation.statement_table import fiscal_year_figures
    quarters = {"2024-Q2": q(1, 1), "2024-Q3": q(10, 1, cash=41, cash_begin=5, eps=100), "2024-Q4": q(20, 2, cash=42, eps=200),
                "2025-Q1": q(30, 3, cash=43, eps=300), "2025-Q2": q(40, 4, cash=44, cash_end=9, eps=400), "2025-Q3": q(50, 5)}
    fy = fiscal_year_figures(quarters, {"ngay": 30, "thang": 6})
    assert list(fy) == ["2025"]  # Q3/2023–Q2/2024 and Q3/2025– are not whole
    f = fy["2025"]
    assert f["revenue"] == str(100 * B) and f["npat"] == str(10 * B) and f["cfo"] == str(200 * B)
    assert f["cash"] == str(44 * B) and f["equity"] == str(1000 * B) and f["cash_end"] == str(9 * B) and f["cash_begin"] == str(5 * B)
    assert "eps" not in f
    rec = {**RECORD, "quarters": quarters, "quarter_end_close": {"2025-Q2": {"date": "2025-06-30", "close": "30"}}}
    t = statement_table(rec, closes=CLOSES, vnstock={}, fiscal_end={"ngay": 30, "thang": 6, "nam": "2025"})
    assert t["fiscal_years"]["periods"] == ["2025"] and t["fiscal_end"] == {"ngay": 30, "thang": 6}
    assert rows(t, "fiscal_years")["revenue"] == [str(100 * B)]
    assert statement_table(rec, closes=CLOSES, vnstock={})["fiscal_years"] is None
    assert statement_table(rec, closes=CLOSES, vnstock={}, fiscal_end={"ngay": 31, "thang": 12, "nam": "2025"})["fiscal_years"] is None


def test_ebit_split_goes_on_to_dividends_and_the_part_kept_by_year_and_three_years_owner_25_12_2026():
    """Bài Cấu trúc vốn (IV.3): EBIT goes to interest, tax, dividends and the part kept; three years added up, a year's dividend being mostly
    the year before's."""
    def y(pbt, interest, tax, paid=None):
        return {"pbt": str(pbt), "interest": str(interest), "tax": str(tax), "npat": str(pbt - tax), **({} if paid is None else {"dividends_paid": str(paid)})}
    years = {"2021": y(80, 20, 16, -10), "2022": y(30, 20, 6, -50), "2023": y(130, 20, 26, 0), "2024": y(100, 0, 20), "2025": y(-90, 20, 0, 0)}
    quarters = {f"2025-Q{k}": y(20, 5, 4, -5) for k in (1, 2, 3, 4)}
    table = statement_table({**RECORD, "years": years, "quarters": quarters}, closes=CLOSES, vnstock=None)
    r = rows(table, "years")
    assert r["dividends_to_ebit"] == ["0.1000", "1.0000", "0.0000", None, None]  # 2024: no dividend line; 2025: no positive EBIT
    assert r["kept_to_ebit"] == ["0.5400", "-0.5200", "0.6933", None, None]  # 2022: paid out more than the year's profit
    assert (r["interest_to_ebit"][3], r["npat_to_ebit"][3]) == ("0.0000", "0.8000")  # the parts already shown stay without a dividend line
    three = [r[f"{k}_to_ebit3"][2] for k in ("interest", "tax", "dividends", "kept")]
    assert three == ["0.2000", "0.1600", "0.2000", "0.4400"] and sum(map(Decimal, three)) == 1  # EBIT 100 + 50 + 150
    assert [r["kept_to_ebit3"][i] for i in (0, 1, 3, 4)] == [None] * 4 and r["interest_to_ebit3"][3] == "0.1333"  # 40 ÷ 300
    q = {x["key"]: x for x in table["quarters"]["rows"]}
    assert q["kept_to_ebit"]["values"] == [None, None, None, "0.4400"] and q["kept_to_ebit"]["label"].endswith("(4 quý)")
    assert "kept_to_ebit3" not in q


def test_three_years_of_ebit_split_need_three_years_running_owner_25_12_2026():
    one = {"pbt": "80", "interest": "20", "tax": "16", "npat": "64", "dividends_paid": "-10"}
    r = rows(statement_table({**RECORD, "years": {"2021": one, "2023": one, "2024": one}}, closes=CLOSES, vnstock=None), "years")
    assert r["interest_to_ebit3"] == [None, None, None]


def _net_debt_year(st, cash, cfo, capex, paid=0, issue=0, buyback=0, lt=100, inv=0, **more):
    return {k: str(v) for k, v in dict(st_debt=st, lt_debt=lt, cash=cash, st_investments=inv, cfo=cfo, capex=capex, dividends_paid=paid,
                                       issue_cash=issue, buyback_cash=buyback, equity=1000, **more).items() if v is not None}


NET_DEBT_YEARS = {"2021": _net_debt_year(200, 100, 0, 0), "2022": _net_debt_year(300, 50, 80, -200, paid=-20),
                  "2023": _net_debt_year(350, 60, 100, -150, issue=30, buyback=-10), "2024": _net_debt_year(300, 100, 150, -60, paid=-10)}
ND = ("nd_change", "nd_cfo", "nd_capex", "nd_dividends", "nd_issue", "nd_other")


def test_why_net_debt_changed_adds_up_by_year_and_three_years_owner_25_12_2026():
    """Bài Chỉ số cấu trúc vốn HPG: net borrowings go from 200 to 350, 390 and 300; each part carries its effect on them, and what the cash flow
    lines do not explain stays in its own row."""
    t = statement_table({**RECORD, "years": NET_DEBT_YEARS}, closes=CLOSES, vnstock=None)
    y = rows(t, "years")
    at = lambda i, tail="": [None if (v := y[k + tail][i]) is None else int(Decimal(v)) for k in ND]  # noqa: E731
    assert at(0) == [None] * 6  # no year before
    assert at(1) == [150, -80, 200, 20, 0, 10]
    assert at(2) == [40, -100, 150, 0, -20, 10]
    assert at(3) == [-90, -150, 60, 10, 0, -10]
    assert at(3, "3") == [100, -330, 410, 30, -20, 10] and at(2, "3") == [None] * 6
    assert "nd_change" not in rows(t, "quarters")
    groups = [r["label"] for r in t["years"]["rows"] if r["kind"] == "group"]
    assert groups[groups.index("Cấu trúc vốn (nợ chịu lãi)") + 1].startswith("Vì sao nợ vay ròng đổi")


def test_a_line_the_source_lacks_is_blank_and_stays_in_the_rest_owner_25_12_2026():
    years = {**NET_DEBT_YEARS, "2022": _net_debt_year(300, 50, 80, -200, paid=None)}
    y = rows(statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None), "years")
    assert y["nd_dividends"][1] is None and int(Decimal(y["nd_other"][1])) == 30
    years["2022"] = _net_debt_year(300, 50, None, -200)
    y = rows(statement_table({**RECORD, "years": years}, closes=CLOSES, vnstock=None), "years")
    assert [y[k][1] for k in ND] == [None] * 6  # nothing to split without the operating cash flow
