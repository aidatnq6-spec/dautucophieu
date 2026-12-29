from investment_agent.domain.balance_watch import (
    borrowing_flag, carry, liquidity_rows, net_debt_rows, property_cash, raise_prepay, receivables_view, sector_debt,
)

B = 10**9


def q(**values) -> dict:
    return {k: str(v * B) for k, v in values.items()}


def quarters_from(start_year: int, rows: list[dict]) -> dict:
    out, y, n = {}, start_year, 1
    for r in rows:
        out[f"{y}-Q{n}"] = r
        y, n = (y + 1, 1) if n == 4 else (y, n + 1)
    return out


def test_net_debt_is_borrowing_less_cash_and_short_term_investments_and_a_negative_one_is_net_cash():
    qs = {"2026-Q2": q(st_debt=100, lt_debt=300, cash=50, st_investments=20, equity=800, total_assets=2000),
          "2026-Q3": q(st_debt=50, lt_debt=100, cash=150, st_investments=100, equity=900, total_assets=2000)}
    rows = net_debt_rows(qs)
    assert [r["quarter"] for r in rows] == ["2026-Q2", "2026-Q3"]
    assert rows[0]["debt"] == str(400 * B) and rows[0]["net_debt"] == str(330 * B) and rows[0]["net_cash"] is False
    assert rows[0]["debt_to_equity"] == "0.5000"
    assert rows[1]["net_debt"] == str(-100 * B) and rows[1]["net_cash"] is True


def test_a_missing_line_leaves_net_debt_blank():
    rows = net_debt_rows({"2026-Q3": q(st_debt=50, lt_debt=100, cash=150, equity=900)})  # no short-term investments line
    assert rows[0]["debt"] == str(150 * B) and rows[0]["net_debt"] is None and rows[0]["net_cash"] is None


def test_borrowing_that_doubled_in_two_years_is_flagged_only_when_it_matters():
    base = [q(st_debt=100, lt_debt=100, total_assets=1000)] * 8
    doubled = quarters_from(2024, base + [q(st_debt=250, lt_debt=200, total_assets=1500)])
    flag = borrowing_flag(doubled)
    assert flag["kind"] == "fast_borrowing" and flag["quarter"] == "2026-Q1" and flag["ratio"] == "2.2500"
    small = quarters_from(2024, [q(st_debt=1, lt_debt=1, total_assets=1000)] * 8 + [q(st_debt=10, lt_debt=10, total_assets=1000)])
    assert borrowing_flag(small)["kind"] is None  # 2% of assets: not worth a warning
    steady = quarters_from(2024, base + [q(st_debt=120, lt_debt=120, total_assets=1000)])
    assert borrowing_flag(steady)["kind"] is None and borrowing_flag(steady)["ratio"] == "1.2000"


def test_no_quarter_two_years_back_means_no_comparison():
    flag = borrowing_flag({"2026-Q3": q(st_debt=100, lt_debt=100, total_assets=1000)})
    assert flag["kind"] is None and flag["ratio"] is None


def test_sector_debt_adds_the_tickers_that_report_each_quarter_and_compares_two_years_on_those_with_both():
    a = quarters_from(2024, [q(st_debt=100, lt_debt=0, cash=10, st_investments=0)] * 8 + [q(st_debt=300, lt_debt=0, cash=10, st_investments=0)])
    b = quarters_from(2025, [q(st_debt=50, lt_debt=0, cash=60, st_investments=0)] * 5)  # listed later: no two-year comparison
    view = sector_debt({"AAA": a, "BBB": b})
    last = view["quarters"][-1]
    assert last["quarter"] == "2026-Q1" and last["count"] == 2 and last["debt"] == str(350 * B) and last["net_debt"] == str(280 * B)
    assert view["growth_2y"] == "2.0000" and view["compared"] == 1 and view["top"] == "AAA"


def test_property_cash_reads_handover_when_profit_jumps_as_customer_advances_fall():
    rows = [q(advances_st=1000, advances_lt=200, inventory=5000, cfo=100, npat_parent=40)] * 4 + \
           [q(advances_st=600, advances_lt=100, inventory=4000, cfo=-50, npat_parent=500)]
    view = property_cash(quarters_from(2025, rows))
    assert view["rows"][-1]["advances"] == str(700 * B) and view["rows"][-1]["inventory"] == str(4000 * B)
    assert view["signal"]["kind"] == "handover" and view["signal"]["advances_yoy"] == "-0.4167"


def test_property_cash_reads_collecting_when_advances_rise_and_says_nothing_otherwise():
    rising = [q(advances_st=1000, advances_lt=0, inventory=5000, cfo=100, npat_parent=40)] * 4 + \
             [q(advances_st=1500, advances_lt=0, inventory=5200, cfo=400, npat_parent=30)]
    assert property_cash(quarters_from(2025, rising))["signal"]["kind"] == "collecting"
    flat = [q(advances_st=1000, advances_lt=0, inventory=5000, cfo=100, npat_parent=40)] * 5
    assert property_cash(quarters_from(2025, flat))["signal"]["kind"] is None


def test_property_cash_without_the_advances_lines_says_so_rather_than_guessing():
    view = property_cash(quarters_from(2025, [q(inventory=5000, cfo=100, npat_parent=40)] * 5))
    assert view["rows"][-1]["advances"] is None and view["signal"]["kind"] is None and view["signal"]["advances_yoy"] is None


# T3 Thang thanh khoản: cash and short-term investments against short-term borrowing, and their share of total assets.
def test_liquidity_rows_set_cash_against_short_term_borrowing():
    qs = {"2026-Q2": q(cash=40, st_investments=160, st_debt=100, lt_debt=50, total_assets=1000),
          "2026-Q3": q(cash=30, st_investments=20, st_debt=0, lt_debt=50, total_assets=1000),
          "2026-Q4": q(cash=30, st_debt=100, total_assets=1000)}  # short-term investments missing
    r2, r3, r4 = liquidity_rows(qs)
    assert r2 == {"quarter": "2026-Q2", "cash": str(40 * B), "st_investments": str(160 * B), "cash_like": str(200 * B), "st_debt": str(100 * B),
                  "cover": "2.0000", "cash_share": "0.2000"}
    assert r3["cover"] is None and r3["st_debt"] == "0"  # no short-term borrowing: nothing to cover, not infinitely covered
    assert (r4["cash_like"], r4["cover"], r4["cash_share"]) == (None, None, None)


def year_of_quarters(**over):
    """Five quarter ends 2025-Q3 … 2026-Q3; the last four carry their quarter's financial income and interest."""
    base = dict(cash=100, st_investments=300, st_debt=150, lt_debt=50, total_assets=2000)
    out = {"2025-Q3": q(**base)}
    for p in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"):
        out[p] = q(**{**base, "fin_income": 7, "interest": 2, **over})
    return out


# T1 Chênh lệch lãi vay – lãi gửi over the last four quarters, on the averages of the five quarter ends around them.
def test_carry_reads_four_quarters_of_financial_income_and_interest_on_average_balances():
    c = carry(year_of_quarters())
    assert c == {"quarter": "2026-Q3", "kind": "carry", "missing": [], "fin_income": str(28 * B), "interest": str(8 * B), "net": str(20 * B),
                 "avg_cash_like": str(400 * B), "avg_debt": str(200 * B), "yield": "0.0700", "cost": "0.0400", "spread": "0.0300"}


def test_carry_is_named_only_when_both_borrowing_and_cash_are_material_and_the_spread_is_positive():
    small_debt = year_of_quarters()
    for p in small_debt:
        small_debt[p] = {**small_debt[p], "st_debt": str(10 * B), "lt_debt": "0"}  # 0.5% of total assets
    assert carry(small_debt)["kind"] is None and carry(small_debt)["spread"] is not None
    dear = year_of_quarters(interest=10)  # 40 on 200 borrowed: 20% against 7% earned
    assert carry(dear)["kind"] is None and carry(dear)["spread"] == "-0.1300"
    no_debt = year_of_quarters(interest=0)
    for p in no_debt:
        no_debt[p] = {**no_debt[p], "st_debt": "0", "lt_debt": "0"}
    assert (carry(no_debt)["kind"], carry(no_debt)["cost"], carry(no_debt)["yield"]) == ("no_debt", None, "0.0700")


def test_figures_no_deposit_pays_or_no_loan_costs_are_named_instead_of_carry():
    rich = year_of_quarters(fin_income=30)  # 120 on 400: 30% a year, no deposit pays that (exchange gains, gains on investments)
    assert (carry(rich)["kind"], carry(rich)["yield"]) == ("unusual_income", "0.3000")
    cheap = year_of_quarters(interest=0.5)  # 2 on 200: 1% a year, interest likely capitalised into projects or assets being built
    assert (carry(cheap)["kind"], carry(cheap)["cost"]) == ("low_interest", "0.0100")
    edge = year_of_quarters(fin_income=10, interest=1)  # exactly 10% earned and 2% paid: still carry
    assert carry(edge)["kind"] == "carry"


def test_carry_with_a_quarter_missing_names_it_and_computes_nothing():
    qs = year_of_quarters()
    del qs["2026-Q1"]["interest"]
    del qs["2025-Q3"]
    c = carry(qs)
    assert c["quarter"] == "2026-Q3" and c["missing"] == ["2025-Q3", "2026-Q1"] and c["yield"] is None and c["kind"] is None
    assert carry({})["quarter"] is None


def ar_quarter(customers=100, prepay=20, loans=0, other=30, provision=-10, total_st=140, lt_total=50, lt_customers=0, lt_loans=0,
               lt_other=50, lt_provision=0, revenue=91.25, assets=1000):
    return q(ar_customers=customers, prepay_suppliers=prepay, st_loans_receivable=loans, other_receivables=other, bad_debt_st=provision,
             receivables=total_st, receivables_lt=lt_total, ar_customers_lt=lt_customers, lt_loans_receivable=lt_loans,
             other_receivables_lt=lt_other, bad_debt_lt=lt_provision, revenue=revenue, total_assets=assets)


# R1 Bóc tách phải thu: short and long-term parts side by side, each row adding the two.
def test_receivable_rows_add_short_and_long_term_parts_and_their_share_of_total_assets():
    qs = quarters_from(2025, [ar_quarter() for _ in range(8)])
    row = receivables_view(qs)["rows"][-1]
    assert row == {"quarter": "2026-Q4", "customers": str(100 * B), "prepay": str(20 * B), "loans": str(0), "other": str(80 * B),
                   "provision": str(-10 * B), "total": str(190 * B), "gross": str(200 * B), "coverage": "0.0500", "total_share": "0.1900",
                   "other_share": "0.0800", "dso": "100", "prepay_days": None, "progress": None}


# R2 Số ngày thu tiền: short-term customer receivables at the quarter's end against the last four quarters' revenue, × 365.
def test_days_to_collect_on_four_quarters_of_revenue_and_against_the_sector_median():
    qs = quarters_from(2025, [ar_quarter(customers=100 + 10 * i) for i in range(8)])
    v = receivables_view(qs, peers={"AAA": quarters_from(2025, [ar_quarter(customers=50)] * 8),
                                    "BBB": quarters_from(2025, [ar_quarter(customers=80)] * 8),
                                    "CCC": quarters_from(2025, [ar_quarter(customers=200)] * 8)})
    assert v["dso"] == {"quarter": "2026-Q4", "days": "170", "year_ago": "130", "change": "40", "sector_median": "80", "sector_count": 3}
    assert receivables_view(quarters_from(2026, [ar_quarter()] * 3))["dso"]["days"] is None  # fewer than four quarters of revenue


# R3 Dự phòng phải thu khó đòi: its share of gross short-term receivables, and a jump against a year before.
def test_bad_debt_provision_share_and_a_jump_from_a_year_before():
    qs = quarters_from(2025, [ar_quarter(provision=-10)] * 4 + [ar_quarter(provision=-10)] * 3 + [ar_quarter(provision=-20, total_st=130)])
    p = receivables_view(qs)["provision"]
    assert p == {"quarter": "2026-Q4", "amount": str(20 * B), "share": "0.1333", "year_ago": str(10 * B), "kind": "jump"}  # 20 of 150 gross
    calm = receivables_view(quarters_from(2025, [ar_quarter()] * 8))["provision"]
    assert (calm["kind"], calm["share"]) == (None, "0.0667")
    none = receivables_view(quarters_from(2025, [ar_quarter(provision=0, total_st=150)] * 8))["provision"]
    assert (none["kind"], none["amount"]) == ("none", "0")


def test_missing_receivable_lines_leave_their_cells_blank():
    v = receivables_view({"2026-Q3": q(receivables=100, total_assets=1000)})
    row = v["rows"][-1]
    assert (row["customers"], row["other"], row["total"], row["dso"]) == (None, None, None, None)
    assert v["provision"]["amount"] is None and v["dso"]["days"] is None


def with_cogs(rows, cogs=73):
    return [{**r, "cogs": str(cogs * B)} for r in rows]


# P2 Số ngày ứng trước: prepayments to suppliers at the quarter's end against the last four quarters' cost of sales, × 365.
def test_days_of_prepayment_on_four_quarters_of_cost_of_sales_and_against_the_sector():
    qs = quarters_from(2025, with_cogs([ar_quarter(prepay=20 + 2 * i) for i in range(8)]))  # cost of sales 73 a quarter: 292 a year
    v = receivables_view(qs, peers={"AAA": quarters_from(2025, with_cogs([ar_quarter(prepay=8)] * 8)),
                                    "BBB": quarters_from(2025, with_cogs([ar_quarter(prepay=16)] * 8))})
    assert v["prepay_days"] == {"quarter": "2026-Q4", "days": "43", "year_ago": "33", "change": "10", "sector_median": "15", "sector_count": 2}
    assert v["rows"][-1]["prepay_days"] == "43"  # 34 of 292 × 365
    assert receivables_view(quarters_from(2025, [ar_quarter()] * 8))["prepay_days"]["days"] is None  # no cost of sales kept


def cap_quarters(charter, prepay):
    return quarters_from(2025, [q(charter_capital=c, prepay_suppliers=p, total_assets=1000) for c, p in zip(charter, prepay)])


# P1 Trả trước tăng cùng đợt huy động vốn: money raised that goes straight back out as prepayments to suppliers.
def test_prepayments_rising_by_half_the_capital_just_raised_are_flagged():
    qs = cap_quarters([100, 100, 150, 150, 150], [10, 10, 25, 40, 40])  # 50 raised in 2025-Q3; prepayments 10 → 40 by the next quarter
    r = raise_prepay(qs, [{"date": "2025-08-20", "kind": "raise"}, {"date": "2025-08-20", "kind": "raise"}])
    assert r == {"flag": True, "events": [{"issue_date": "2025-08-20", "quarter": "2025-Q3", "capital_added": str(50 * B),
                                           "prepay_before": str(10 * B), "prepay_after": str(40 * B), "after_quarter": "2025-Q4",
                                           "prepay_added": str(30 * B), "flag": True}]}


def test_a_raise_spent_elsewhere_a_bonus_issue_or_old_raises_are_not_flagged():
    qs = cap_quarters([100, 100, 150, 150, 150], [10, 10, 11, 12, 12])
    assert raise_prepay(qs, [{"date": "2025-08-20", "kind": "raise"}])["events"][0]["flag"] is False
    assert raise_prepay(qs, [{"date": "2025-08-20", "kind": "bonus"}]) == {"flag": False, "events": []}  # bonus shares bring no money
    late = cap_quarters([100, 100, 100, 150, 150], [10, 10, 10, 10, 40])  # booked the quarter after the issue date
    assert raise_prepay(late, [{"date": "2025-09-29", "kind": "raise"}])["events"][0]["quarter"] == "2025-Q4"
    assert raise_prepay(qs, [{"date": "2020-03-01", "kind": "raise"}])["events"] == []  # outside the stored quarters


# L3 Phải thu khác so với ngành: other receivables and loans against total assets, latest quarter,
# against the median of the sector's watched tickers; "high" at twice the median or more and 5% of total assets or more.
def test_other_receivables_and_loans_against_the_sector_median():
    def one(other, loans=0):
        return {"2026-Q3": q(other_receivables=other, other_receivables_lt=0, st_loans_receivable=loans, lt_loans_receivable=0, total_assets=1000)}
    v = receivables_view(one(150, loans=50), peers={"A": one(40), "B": one(60), "C": one(90)})
    assert v["other_vs_sector"] == {"quarter": "2026-Q3", "share": "0.2000", "sector_median": "0.0600", "sector_count": 3, "high": True, "with_loans": True}
    usual = receivables_view(one(70), peers={"A": one(40), "B": one(60), "C": one(90)})["other_vs_sector"]
    assert (usual["share"], usual["high"]) == ("0.0700", False)
    assert v["other_vs_sector"]["with_loans"] is True
    alone = receivables_view(one(70))["other_vs_sector"]
    assert (alone["sector_median"], alone["sector_count"], alone["high"]) == (None, 0, None)


def test_from_2026_the_sector_is_compared_on_other_receivables_alone_when_any_loans_line_is_gone():
    # Thông tư 99 (owner, 29/12/2026): one side with its loans and the other without would not be like for like
    def one(other, **loans):
        return {"2026-Q3": q(other_receivables=other, other_receivables_lt=0, total_assets=1000, **loans)}
    with_loans = dict(st_loans_receivable=300, lt_loans_receivable=0)
    v = receivables_view(one(70), peers={"A": one(40, **with_loans), "B": one(60)})["other_vs_sector"]
    assert (v["share"], v["sector_median"], v["with_loans"]) == ("0.0700", "0.0500", False)
    v = receivables_view(one(70, **with_loans), peers={"A": one(40)})["other_vs_sector"]
    assert (v["share"], v["with_loans"]) == ("0.0700", False)


def test_from_2026_lending_without_the_loans_line_is_a_floor_and_never_called_off():
    from investment_agent.domain.balance_watch import lending_view
    old = {"st_loans_receivable": "50", "lt_loans_receivable": "0", "other_receivables": "10", "other_receivables_lt": "0", "equity": "100"}
    new = {"other_receivables": "12", "other_receivables_lt": "0", "equity": "100"}
    out = lending_view({"2025-Q3": old, "2026-Q3": new})
    assert [r["partial"] for r in out["rows"]] == [False, True] and out["partial"] is True
    assert (out["share"], out["year_ago"], out["flag"]) == ("0.1200", "0.6000", None)


def test_loans_and_other_receivables_against_equity_flag_from_30_percent_or_up_10_points():
    """Cho vay và phải thu khác so với vốn chủ (owner, 22/11/2026): the HAG lesson, money lent out against what the owners put in."""
    from investment_agent.domain.balance_watch import lending_view
    B = 10**9
    q = lambda loans, other, equity, lt=0: {"st_loans_receivable": str(loans * B), "lt_loans_receivable": str(lt * B),  # noqa: E731
                                            "other_receivables": str(other * B), "other_receivables_lt": "0", "equity": str(equity * B)}
    quarters = {"2025-Q1": q(50, 50, 1000), "2025-Q2": q(50, 60, 1000), "2025-Q3": q(60, 60, 1000), "2025-Q4": q(70, 60, 1000)}
    quarters["2026-Q1"] = {"other_receivables": str(210 * B), "other_receivables_lt": "0", "equity": str(1000 * B)}  # Thông tư 99: no loans line
    out = lending_view(quarters)
    assert out["rows"][-1] == {"quarter": "2026-Q1", "lent": str(210 * B), "equity": str(1000 * B), "share": "0.2100", "equity_not_positive": False, "partial": True}
    assert out["share"] == "0.2100" and out["year_ago"] == "0.1000" and out["flag"] == "rising"  # +11 points on a year
    high = lending_view({**quarters, "2026-Q1": {**quarters["2026-Q1"], "other_receivables": str(300 * B)}})
    assert high["flag"] == "high"
    old_gap = lending_view({"2025-Q1": {"other_receivables": "1", "other_receivables_lt": "0", "equity": "10"}})
    assert old_gap["rows"][0]["lent"] is None and old_gap["flag"] is None  # before 2026 a missing loans line is not taken as nothing
    negative = lending_view({"2026-Q1": {"other_receivables": "1", "other_receivables_lt": "0", "equity": "-5"}})
    assert negative["rows"][0]["share"] is None and negative["rows"][0]["equity_not_positive"] is True


def test_the_change_of_the_provision_balance_is_set_against_the_quarters_profit_before_tax():
    """Dự phòng đi vào lợi nhuận (owner, 22/11/2026): the balance is accumulated, so only its change reaches the quarter; a fall from 20%
    of a positive profit is flagged, said to be a release or a write-off, which public figures cannot tell apart."""
    from investment_agent.domain.balance_watch import provision_flow
    B = 10**9
    q = lambda st, lt, pbt: {"bad_debt_st": str(-st * B), "bad_debt_lt": str(-lt * B), "pbt": str(pbt * B)}  # noqa: E731
    out = provision_flow({"2025-Q3": q(47, 0, 100), "2025-Q4": q(66, 0, 160), "2026-Q1": q(26, 0, 200)})
    rows = {r["quarter"]: r for r in out["rows"]}
    assert rows["2025-Q3"]["change"] is None  # no quarter before it
    assert (rows["2025-Q4"]["balance"], rows["2025-Q4"]["change"], rows["2025-Q4"]["share"], rows["2025-Q4"]["release"]) == (
        str(66 * B), str(19 * B), "0.1188", False)  # 66 − 47 = 19 tỷ, 11.9% of 160
    assert rows["2026-Q1"]["change"] == str(-40 * B) and rows["2026-Q1"]["share"] == "0.2000" and rows["2026-Q1"]["release"] is True
    assert out["flag"] is True and out["quarter"] == "2026-Q1"
    loss = provision_flow({"2025-Q4": q(66, 0, 10), "2026-Q1": q(26, 0, -5)})
    assert loss["rows"][-1]["share"] is None and loss["flag"] is False  # no share of a loss


def test_each_quarter_gives_receivables_before_provision_and_how_much_of_it_is_provided_for():
    """Giá trị thuần và mức bao phủ (owner, 22/11/2026): the total is already net of the provision (the HAG note: 553 − 66 = 487 tỷ);
    before it = net + provision, coverage = provision ÷ before."""
    from investment_agent.domain.balance_watch import receivables_view
    B = 10**9
    q = {"receivables": str(487 * B), "receivables_lt": "0", "bad_debt_st": str(-66 * B), "bad_debt_lt": "0", "total_assets": str(5000 * B)}
    row = receivables_view({"2021-Q4": q})["rows"][-1]
    assert row["total"] == str(487 * B) and row["gross"] == str(553 * B) and row["coverage"] == "0.1193"
    blank = receivables_view({"2021-Q4": {**q, "bad_debt_lt": None}})["rows"][-1]
    assert blank["gross"] is None and blank["coverage"] is None  # a provision line missing: blank, never taken as 0


def test_inventory_rows_give_cost_provision_net_coverage_and_share_of_assets():
    """Khối Tồn kho (owner, 22/11/2026): MWG 31/12/2021, 29.850 at cost, 683 provided for, 29.167 net, 62.971 total assets."""
    from investment_agent.domain.balance_watch import inventory_view
    B = 10**9
    q = {"inventory_gross": str(29850 * B), "inventory_provision": str(-683 * B), "inventory": str(29167 * B), "total_assets": str(62971 * B)}
    row = inventory_view({"2021-Q4": q})["rows"][-1]
    assert row == {"quarter": "2021-Q4", "gross": str(29850 * B), "provision": str(683 * B), "net": str(29167 * B), "coverage": "0.0229",
                   "share": "0.4632", "spike": False}
    old = inventory_view({"2021-Q4": {"inventory": str(29167 * B), "total_assets": str(62971 * B)}})["rows"][-1]
    assert old["gross"] is None and old["coverage"] is None and old["share"] == "0.4632"  # cost not fetched yet: blank, not worked back


def test_inventory_days_and_a_stock_growing_faster_than_cost_of_sales():
    """Tồn kho tăng nhanh hơn sức bán (owner, 22/11/2026): days = net inventory ÷ four quarters' cost of sales × 365, against a year before
    and the sector; flagged when inventory grows 20 points faster than four quarters' cost of sales and the days rise. Property: no flag."""
    from investment_agent.domain.balance_watch import inventory_pace
    B = 10**9
    q = lambda inv, cogs: {"inventory": str(inv * B), "cogs": str(cogs * B), "total_assets": str(1000 * B)}  # noqa: E731
    qs = {f"2024-Q{n}": q(200, 100) for n in range(1, 5)} | {f"2025-Q{n}": q(300, 110) for n in range(1, 5)}
    out = inventory_pace(qs, {"PEER": {f"2025-Q{n}": q(100, 100) for n in range(1, 5)}})
    assert (out["days"], out["year_ago"], out["sector_median"]) == ("249", "183", "91")  # 300×365/440; 200×365/400; 100×365/400
    assert (out["inventory_growth"], out["cogs_growth"], out["flag"]) == ("0.5000", "0.1000", True)  # +50% against +10%
    assert inventory_pace(qs, None, property=True)["flag"] is False  # projects, not goods: the figure shows, no flag
    calm = {**qs, **{f"2025-Q{n}": q(220, 110) for n in range(1, 5)}}
    assert inventory_pace(calm, None)["flag"] is False  # +10% against +10%
    assert inventory_pace({"2025-Q4": q(300, 110)}, None)["flag"] is None  # no year before: not read


def test_the_change_of_the_inventory_provision_against_the_quarters_profit_both_ways():
    """Dự phòng giảm giá tồn kho đi vào lợi nhuận (owner, 22/11/2026): from 20% of a positive profit a fall is "release", a rise "charge"."""
    from investment_agent.domain.balance_watch import inventory_provision_flow
    B = 10**9
    q = lambda p, pbt: {"inventory_provision": str(-p * B), "pbt": str(pbt * B)}  # noqa: E731
    out = inventory_provision_flow({"2025-Q2": q(504, 1000), "2025-Q3": q(682, 800), "2025-Q4": q(600, 1000), "2026-Q1": q(400, 1000)})
    rows = {r["quarter"]: r for r in out["rows"]}
    assert rows["2025-Q2"]["change"] is None
    assert (rows["2025-Q3"]["change"], rows["2025-Q3"]["share"], rows["2025-Q3"]["kind"]) == (str(178 * B), "0.2225", "charge")
    assert (rows["2025-Q4"]["change"], rows["2025-Q4"]["kind"]) == (str(-82 * B), None)  # 8.2%: under 20%
    assert (rows["2026-Q1"]["change"], rows["2026-Q1"]["share"], rows["2026-Q1"]["kind"]) == (str(-200 * B), "0.2000", "release")
    assert out["kind"] == "release" and out["quarter"] == "2026-Q1"
    assert inventory_provision_flow({"2025-Q4": q(600, 10), "2026-Q1": q(100, -50)})["kind"] is None  # a loss: no share, no flag


def test_inventory_under_10_percent_of_total_assets_is_not_flagged_owner_22_11_2026():
    """12 of 41 tickers were flagged, ports with 1–2% of assets among them: the flag needs inventory from 10% of total assets."""
    from investment_agent.domain.balance_watch import inventory_pace
    B = 10**9
    q = lambda inv, cogs, assets: {"inventory": str(inv * B), "cogs": str(cogs * B), "total_assets": str(assets * B)}  # noqa: E731
    fast = lambda assets: {f"2024-Q{n}": q(200, 100, assets) for n in range(1, 5)} | {f"2025-Q{n}": q(300, 110, assets) for n in range(1, 5)}  # noqa: E731
    assert inventory_pace(fast(3000), None)["flag"] is True                     # 10%: material
    small = inventory_pace(fast(3001), None)
    assert small["flag"] is False and small["days"] == "249" and small["share"] == "0.1000"  # just under 10%: the figure, no flag
    no_assets = {k: {**v, "total_assets": None} for k, v in fast(3000).items()}
    assert inventory_pace(no_assets, None)["flag"] is None  # materiality not read: not flagged, said not read


def test_construction_progress_receivables_have_their_own_column_owner_13_12_2026():
    """Phải thu theo tiến độ kế hoạch hợp đồng xây dựng (HBC against CTD in the lesson): revenue booked on the contractor's own estimate."""
    qs = quarters_from(2025, [{**ar_quarter(), "progress_receivable": str(40 * B)} for _ in range(8)])
    assert receivables_view(qs)["rows"][-1]["progress"] == str(40 * B)


def _stress_quarters(**last):
    base = {"pbt": "50", "interest": "10", "st_debt": "300", "lt_debt": "200"}
    return {"2025-Q4": base, "2026-Q1": base, "2026-Q2": base, "2026-Q3": {**base, **last}}


def test_interest_stress_says_how_far_ebit_can_fall_and_what_a_rate_rise_leaves_owner_25_12_2026():
    """Sức chịu đựng trả lãi: four quarters of EBIT 240 over interest 40 = 6 lần, borrowing 500 at the latest quarter's end."""
    from investment_agent.domain.balance_watch import interest_stress
    s = interest_stress(_stress_quarters())
    assert (s["quarter"], s["kind"], s["ebit"], s["interest"], s["debt"], s["cover"]) == ("2026-Q3", "ok", "240", "40", "500", "6.0000")
    assert (s["fall_to_4"], s["fall_to_1"], s["cost"]) == ("0.3333", "0.8333", "0.0800")
    assert s["rates"] == ["0", "1", "2", "3"] and [r["fall"] for r in s["grid"]] == ["0", "20", "30", "50"]
    assert s["grid"][0]["cover"] == ["6.0000", "5.3333", "4.8000", "4.3636"]  # 240 ÷ (40 + 5, 10, 15)
    assert s["grid"][2]["cover"] == ["4.2000", "3.7333", "3.3600", "3.0545"]


def test_interest_stress_under_four_times_has_no_room_left_to_it():
    from investment_agent.domain.balance_watch import interest_stress
    s = interest_stress(_stress_quarters(pbt="-70"))  # EBIT 120: 3 lần
    assert (s["cover"], s["fall_to_4"], s["fall_to_1"]) == ("3.0000", None, "0.6667")
    s = interest_stress(_stress_quarters(pbt="-160"))  # EBIT 30: 0,75 lần
    assert (s["kind"], s["fall_to_4"], s["fall_to_1"]) == ("ok", None, None)


def test_interest_stress_says_why_it_cannot_be_read():
    from investment_agent.domain.balance_watch import interest_stress
    kind = lambda qs: interest_stress(qs)["kind"]  # noqa: E731
    assert interest_stress({})["quarter"] is None
    assert kind(_stress_quarters(pbt="-300")) == "loss"
    assert kind({p: {**v, "interest": "0", "st_debt": "0", "lt_debt": "0"} for p, v in _stress_quarters().items()}) == "no_debt"
    assert kind({p: {**v, "interest": "0"} for p, v in _stress_quarters().items()}) == "no_interest"
    gap = _stress_quarters()
    del gap["2026-Q1"]
    assert interest_stress(gap)["missing"] == ["2026-Q1"] and interest_stress(gap)["grid"] == []
    no_debt_line = _stress_quarters()
    del no_debt_line["2026-Q3"]["lt_debt"]
    assert interest_stress(no_debt_line)["missing"] == ["2026-Q3"]
