import pytest

from investment_agent.domain.related_receivables import RelatedError, borrowing_costs, parse_rate, review, validate_year


def row(name, amount, grouped=False, related=True, secured=None, interest=None, collect_within=None):
    return {"name": name, "amount": amount, "grouped": grouped, "related": related, "secured": secured, "interest": interest,
            "collect_within": collect_within}


def loan(name, amount, rate=None, accrued=None):
    return {**row(name, amount, interest=True), "kind": "loan", "rate": rate, "accrued_interest": accrued}


# In the shape of the VJC case in the owner's notes (11/2026); the figures here are made up.
YEARS = {
    "2019": {"source": "BCTC hợp nhất 2019, thuyết minh 7", "rows": [
        row("Công ty Alpha", "2820", secured=False, interest=False, collect_within="6–12 tháng"),
        row("Công ty Lữ hành Beta", "1309", related=False),
        row("Công ty Gamma", "500", collect_within="12 tháng")]},
    "2020": {"source": "BCTC hợp nhất 2020, thuyết minh 5 và 38", "rows": [
        row("Bên liên quan khác", "2953", grouped=True),
        row("Công ty liên kết", "2043", grouped=True),
        row("  công ty gamma ", "400", secured=False, interest=False)]},
}


def test_a_named_party_dropped_the_next_year_is_found_with_the_group_that_may_hold_it():
    found = review(YEARS)["findings"]
    gone = [f for f in found if f["kind"] == "vanished"]
    assert gone == [{"kind": "vanished", "year": "2020", "from_year": "2019", "name": "Công ty Alpha", "amount": "2820", "row_kind": None,
                     "group": {"name": "Bên liên quan khác", "amount": "2953"}}]  # the largest related group at least half its size


def test_a_balance_promised_within_a_term_and_still_half_there_is_not_collected():
    found = [f for f in review(YEARS)["findings"] if f["kind"] == "not_collected"]
    assert found == [{"kind": "not_collected", "year": "2020", "name": "Công ty Gamma", "before": "500", "now": "400", "promised": "12 tháng"}]


def test_unsecured_interest_free_related_balances_of_the_latest_year_are_named():
    found = [f for f in review(YEARS)["findings"] if f["kind"] == "unsecured_free"]
    assert found == [{"kind": "unsecured_free", "year": "2020", "name": "  công ty gamma ".strip(), "amount": "400"}]


def test_each_year_adds_its_related_balances_and_the_named_part():
    years = {y["year"]: y for y in review(YEARS)["years"]}
    assert (years["2019"]["related_total"], years["2019"]["named_related"]) == ("3320", "3320")  # the travel agent is a third party
    assert (years["2020"]["related_total"], years["2020"]["named_related"]) == ("5396", "400")
    assert [y["year"] for y in review(YEARS)["years"]] == ["2020", "2019"]  # newest first


@pytest.mark.parametrize("source, rows, code", [
    ("", [row("A", "1")], "invalid_source"),
    ("BCTC 2020", [], "no_rows"),
    ("BCTC 2020", [row("", "1")], "invalid_row"),
    ("BCTC 2020", [row("A", "-1")], "invalid_row"),
    ("BCTC 2020", [row("A", "abc")], "invalid_row"),
    ("BCTC 2020", [row("A", "1"), row(" a ", "2")], "duplicate_name"),
])
def test_a_year_needs_its_source_and_named_rows_with_amounts(source, rows, code):
    with pytest.raises(RelatedError) as exc:
        validate_year(source, rows)
    assert exc.value.code == code


def test_a_valid_year_is_kept_with_names_trimmed_and_amounts_as_typed():
    year = validate_year(" BCTC 2020 ", [row(" Công ty A ", "1.234,5")])
    assert year == {"source": "BCTC 2020", "rows": [{**row("Công ty A", "1234.5"), "kind": None, "rate": None, "accrued_interest": None, "term": None}]}


def test_each_row_may_say_which_receivable_it_is():
    year = validate_year("BCTC 2021, TM 6", [{**row("Công ty Wang Sea", "300", related=False), "kind": "prepay"}])
    assert year["rows"][0]["kind"] == "prepay"
    with pytest.raises(RelatedError) as exc:
        validate_year("BCTC 2021", [{**row("A", "1"), "kind": "khac"}])
    assert exc.value.code == "invalid_row"


def test_a_named_supplier_dropped_the_next_year_is_found_too():
    years = {"2021": {"source": "BCTC 2021", "rows": [{**row("Công ty Wang Sea", "300", related=False), "kind": "prepay"}]},
             "2022": {"source": "BCTC 2022", "rows": [{**row("Các nhà cung cấp khác", "1493", grouped=True, related=False), "kind": "prepay"}]}}
    gone = [f for f in review(years)["findings"] if f["kind"] == "vanished"]
    assert gone == [{"kind": "vanished", "year": "2022", "from_year": "2021", "name": "Công ty Wang Sea", "amount": "300", "row_kind": "prepay",
                     "group": {"name": "Các nhà cung cấp khác", "amount": "1493"}}]


def test_a_loan_keeps_its_rate_as_written_and_its_accrued_interest_in_ty():
    year = validate_year("BCTC 2021, TM 8 và 34", [loan("Công ty Lê Me", "4.120", rate=" 8% – 8,6%/năm ", accrued="256")])
    assert (year["rows"][0]["rate"], year["rows"][0]["accrued_interest"]) == ("8% – 8,6%/năm", "256")
    with pytest.raises(RelatedError) as exc:
        validate_year("BCTC 2021", [loan("A", "1", accrued="-5")])
    assert exc.value.code == "invalid_row"


def test_interest_piling_up_unpaid_on_a_loan_is_found():
    # in the shape of the HAG case in the owner's notes (11/2026); made-up figures
    years = {"2020": {"source": "BCTC 2020", "rows": [loan("Công ty Lê Me", "3900", rate="8%/năm", accrued="149")]},
             "2021": {"source": "BCTC 2021", "rows": [loan("Công ty Lê Me", "4120", rate="8%/năm", accrued="256")]}}
    found = [f for f in review(years)["findings"] if f["kind"] == "interest_piling"]
    assert found == [{"kind": "interest_piling", "year": "2021", "name": "Công ty Lê Me", "before": "149", "now": "256", "rate": "8%/năm"}]
    calm = {**years, "2021": {"source": "BCTC 2021", "rows": [loan("Công ty Lê Me", "4120", accrued="150")]}}
    assert not [f for f in review(calm)["findings"] if f["kind"] == "interest_piling"]  # up less than half: no finding
    years_view = {y["year"]: y for y in review(years)["years"]}
    assert years_view["2021"]["accrued_interest"] == "256"


# HAG 2021 on VNDirect (checked 29/11/2026): interest expense 972 tỷ; borrowing 18.103 tỷ at the end of 2020, 8.287 tỷ at the end of 2021
B = 10**9
HAG = {"2020": {"interest": str(1254 * B), "st_debt": str(8772 * B), "lt_debt": str(9331 * B)},
       "2021": {"interest": str(972 * B), "st_debt": str(2510 * B), "lt_debt": str(5777 * B)}}


def test_the_cost_of_borrowing_is_the_year_s_interest_over_the_average_borrowing_of_its_two_year_ends():
    costs = borrowing_costs(HAG)
    assert costs["2021"] == {"cost": "0.0737", "interest": "972", "avg_debt": "13195", "reason": None}
    assert costs["2020"] == {"cost": None, "interest": None, "avg_debt": None, "reason": "no_prior_year"}


def test_no_cost_is_given_from_missing_figures_no_borrowing_or_below_two_percent():
    assert borrowing_costs({"2020": HAG["2020"], "2021": {**HAG["2021"], "interest": None}})["2021"]["reason"] == "missing"
    zero = {y: {"interest": "0", "st_debt": "0", "lt_debt": "0"} for y in ("2020", "2021")}
    assert borrowing_costs(zero)["2021"]["reason"] == "no_debt"
    low = {"2020": HAG["2020"], "2021": {**HAG["2021"], "interest": str(100 * B)}}  # 0,8%: interest likely capitalised into projects
    assert borrowing_costs(low)["2021"] == {"cost": "0.0076", "interest": "100", "avg_debt": "13195", "reason": "below_floor"}


@pytest.mark.parametrize("text, read", [
    ("4,8%/năm", ("0.048", "0.048")), ("8%–8,6%/năm", ("0.08", "0.086")), ("8,0% - 8,6%", ("0.08", "0.086")), ("4.8 %", ("0.048", "0.048")),
    ("LIBOR + 3%", None), ("theo hợp đồng", None), ("8", None), ("9% - 8%", None), (None, None),
])
def test_a_rate_is_read_only_from_one_percentage_or_a_range(text, read):
    got = parse_rate(text)
    assert (None if got is None else tuple(format(v.normalize(), "f") for v in got)) == read


def test_each_row_may_say_whether_it_is_short_or_long_term():
    assert validate_year("BCTC 2021", [{**loan("A", "1"), "term": "long"}])["rows"][0]["term"] == "long"
    with pytest.raises(RelatedError) as exc:
        validate_year("BCTC 2021", [{**loan("A", "1"), "term": "medium"}])
    assert exc.value.code == "invalid_row"


def hag_2021(*rows):
    return {"2021": {"source": "BCTC hợp nhất 2021, thuyết minh 8 và 34", "rows": list(rows)}}


def test_a_related_loan_one_point_or_more_below_the_cost_of_borrowing_is_found():
    # the figures of the HAG 2021 lesson: 4,8% long term, 8,0–8,6% short term, against a cost of borrowing of 7,37%
    years = hag_2021({**loan("Công ty CP Lê Me", "213", rate="4,8%/năm"), "term": "long"},
                     {**loan("Công ty CP Gia súc LP", "500", rate="8,0% - 8,6%"), "term": "short"},
                     {**loan("Công ty Delta", "100", rate="6,5%/năm"), "related": False})
    found = [f for f in review(years, costs=borrowing_costs(HAG))["findings"] if f["kind"] == "cheap_to_related"]
    assert found == [{"kind": "cheap_to_related", "year": "2021", "name": "Công ty CP Lê Me", "amount": "213", "rate": "4,8%/năm", "cost": "0.0737"}]
    near = hag_2021(loan("Công ty Epsilon", "50", rate="6,5%/năm"))  # 0,87 point below: not found
    assert not [f for f in review(near, costs=borrowing_costs(HAG))["findings"] if f["kind"] == "cheap_to_related"]


def test_no_comparison_is_made_without_a_usable_cost():
    years = hag_2021(loan("Công ty CP Lê Me", "213", rate="4,8%/năm"))
    assert not [f for f in review(years)["findings"] if f["kind"] == "cheap_to_related"]
    low = borrowing_costs({"2020": HAG["2020"], "2021": {**HAG["2021"], "interest": str(100 * B)}})
    assert not [f for f in review(years, costs=low)["findings"] if f["kind"] == "cheap_to_related"]


def test_long_term_related_loans_cheaper_than_the_short_term_ones_of_the_same_year_are_found():
    years = hag_2021({**loan("Công ty CP Lê Me", "213", rate="4,8%/năm"), "term": "long"},
                     {**loan("Công ty CP Gia súc LP", "500", rate="8,0% - 8,6%"), "term": "short"},
                     {**loan("Công ty CP Lê Me (ngắn hạn)", "4120", rate="8%–8,6%/năm"), "term": "short"})
    found = [f for f in review(years)["findings"] if f["kind"] == "long_below_short"]
    assert found == [{"kind": "long_below_short", "year": "2021", "long": [{"name": "Công ty CP Lê Me", "rate": "4,8%/năm"}],
                      "short": [{"name": "Công ty CP Gia súc LP", "rate": "8,0% - 8,6%"}, {"name": "Công ty CP Lê Me (ngắn hạn)", "rate": "8%–8,6%/năm"}]}]
    overlap = hag_2021({**loan("A", "1", rate="8,2%"), "term": "long"}, {**loan("B", "1", rate="8% - 8,6%"), "term": "short"})
    assert not [f for f in review(overlap)["findings"] if f["kind"] == "long_below_short"]


def test_each_year_carries_its_cost_of_borrowing_and_the_rates_it_could_not_read():
    years = hag_2021(loan("Công ty CP Lê Me", "213", rate="LIBOR + 3%"), loan("Công ty B", "1", rate="5%"), loan("Công ty C", "1"))
    view = review(years, costs=borrowing_costs(HAG))["years"][0]
    assert view["borrowing_cost"] == borrowing_costs(HAG)["2021"]
    assert view["unread_rates"] == ["Công ty CP Lê Me"]
    assert review(years)["years"][0]["borrowing_cost"] is None


# HAG 2021 balance sheet on VNDirect (checked 29/11/2026), đồng
HAG_BS = {"2021": {"st_loans_receivable": str(6516 * B), "lt_loans_receivable": str(2453 * B), "other_receivables": str(786 * B),
                   "other_receivables_lt": str(650 * B), "ar_customers": str(900 * B), "equity": str(4673 * B)}}


def other(name, amount, term):
    return {**row(name, amount), "kind": "other", "term": term}


def lesson_2021():
    return hag_2021({**loan("CP Lê Me", "4120", rate="8,0% - 8,6%"), "term": "short"}, {**loan("HNG", "1351"), "term": "short"},
                    {**loan("Bên liên quan khác", "926", ), "term": "short", "grouped": True},
                    {**loan("DVNN Tây Nguyên", "665"), "term": "long"}, {**loan("HNG dài hạn", "636"), "term": "long"},
                    {**loan("Các bên khác", "1062"), "term": "long", "grouped": True},
                    other("CP Lê Me (lãi)", "404", "short"), other("Khác", "76", "short"), other("Lãi dài hạn", "639", "long"),
                    {**row("Công ty Ngoài", "50", related=False), "kind": "loan", "term": "short"}, row("Không rõ loại", "10"))


def test_each_related_part_is_set_against_its_line_on_the_balance_sheet():
    view = review(lesson_2021(), annual=HAG_BS)["years"][0]
    lines = {(x["row_kind"], x["term"]): x for x in view["lines"]}
    assert lines[("loan", "short")] == {"row_kind": "loan", "term": "short", "related": "6397", "line": "6516", "share": "0.9817", "not_split": False, "over": False}
    assert (lines[("loan", "long")]["related"], lines[("loan", "long")]["share"]) == ("2363", "0.9633")
    assert (lines[("other", "short")]["related"], lines[("other", "short")]["share"]) == ("480", "0.6107")
    assert (lines[("other", "long")]["related"], lines[("other", "long")]["share"]) == ("639", "0.9831")
    assert len(view["lines"]) == 4  # the third party is left out
    assert view["unplaced"] == ["Không rõ loại"]  # a related row without kind or term is named, not placed


def test_related_lending_from_30_percent_of_equity_is_found():
    out = review(lesson_2021(), annual=HAG_BS)
    assert out["years"][0]["related_lending"] == {"amount": "8760", "equity": "4673", "share": "1.8746"}
    assert [f for f in out["findings"] if f["kind"] == "related_lending_high"] == [
        {"kind": "related_lending_high", "year": "2021", "amount": "8760", "equity": "4673", "share": "1.8746"}]
    small = hag_2021({**loan("A", "1000"), "term": "short"})  # 21%: shown, not found
    out = review(small, annual=HAG_BS)
    assert out["years"][0]["related_lending"]["share"] == "0.214" and not [f for f in out["findings"] if f["kind"] == "related_lending_high"]
    poor = {"2021": {**HAG_BS["2021"], "equity": str(-5 * B)}}
    assert review(small, annual=poor)["years"][0]["related_lending"] == {"amount": "1000", "equity": "-5", "share": None}


def test_a_related_part_larger_than_its_line_is_called_a_typing_or_period_mismatch():
    years = hag_2021({**loan("A", "6000"), "term": "short"}, {**loan("B", "517"), "term": "short"})  # 6.517 against 6.516: within rounding
    assert not [f for f in review(years, annual=HAG_BS)["findings"] if f["kind"] == "over_line"]
    years = hag_2021({**loan("A", "6000"), "term": "short"}, {**loan("B", "600"), "term": "short"})
    assert [f for f in review(years, annual=HAG_BS)["findings"] if f["kind"] == "over_line"] == [
        {"kind": "over_line", "year": "2021", "row_kind": "loan", "term": "short", "related": "6600", "line": "6516"}]


def test_from_2026_related_loans_have_no_line_to_be_set_against_when_the_source_does_not_split_it():
    years = {"2026": {"source": "BCTC 2026", "rows": [{**loan("A", "300"), "term": "short"}, other("B", "100", "short")]}}
    bs = {"2026": {"other_receivables": str(800 * B), "equity": str(1000 * B)}}
    lines = review(years, annual=bs)["years"][0]["lines"]
    assert lines == [{"row_kind": "loan", "term": "short", "related": "300", "line": None, "share": None, "not_split": True, "over": False},
                     {"row_kind": "other", "term": "short", "related": "100", "line": "800", "share": "0.125", "not_split": False, "over": False}]


def test_without_the_year_s_statement_the_parts_are_shown_with_no_line():
    view = review(hag_2021({**loan("A", "300"), "term": "short"}))["years"][0]
    assert view["lines"] == [{"row_kind": "loan", "term": "short", "related": "300", "line": None, "share": None, "not_split": False, "over": False}]
    assert view["related_lending"] == {"amount": "300", "equity": None, "share": None}


# HAG 2021 on VNDirect (checked 29/11/2026): net revenue 2.097, cost of goods sold 1.590, cash lent 2.911 and collected 1.889,
# financial income 735 tỷ; the dealings with Gia súc LP from the lesson
HAG_FLOWS = {"2021": {**HAG_BS["2021"], "revenue": str(2097 * B), "cogs": str(1590 * B), "lend_out": str(-2911 * B), "lend_back": str(1889 * B),
                      "fin_income": str(735 * B)}}


def deal(name, kind, amount):
    return {"name": name, "type": kind, "amount": amount}


LESSON_DEALS = [deal("CP Gia súc LP", "sale", "390"), deal("CP Gia súc LP", "purchase", "220"), deal("CP Gia súc LP", "lend", "1000"),
                deal("CP Gia súc LP", "lend", "131"), deal("CP Gia súc LP", "buy_asset", "19"), deal("CP Gia súc LP", "sell_asset", "1"),
                deal("Các bên liên quan", "payable", "138")]


def test_a_year_keeps_its_dealings_with_related_parties():
    year = validate_year("BCTC 2021, TM 34", [loan("CP Lê Me", "4120")], [deal(" CP Gia súc LP ", "sale", "390"), deal("A", "payable", "1.234,5")])
    assert year["dealings"] == [deal("CP Gia súc LP", "sale", "390"), deal("A", "payable", "1234.5")]
    assert validate_year("BCTC 2021", [], [deal("A", "sale", "1")])["rows"] == []  # dealings alone make a year
    for bad in (deal("A", "gift", "1"), deal("", "sale", "1"), deal("A", "sale", "-1")):
        with pytest.raises(RelatedError) as exc:
            validate_year("BCTC 2021", [], [bad])
        assert exc.value.code == "invalid_dealing"
    with pytest.raises(RelatedError) as exc:
        validate_year("BCTC 2021", [], [])
    assert exc.value.code == "no_rows"


def test_the_year_s_dealings_are_set_against_revenue_cost_of_sales_cash_lent_and_financial_income():
    years = {"2021": {**validate_year("BCTC 2021, TM 34", [{**loan("CP Lê Me", "4120"), "term": "short"}], LESSON_DEALS)}}
    view = review(years, annual=HAG_FLOWS, related_interest={"2021": "378"})["years"][0]["dealings_view"]
    assert view["sale"] == {"amount": "390", "base": "2097", "share": "0.186"}
    assert view["purchase"] == {"amount": "220", "base": "1590", "share": "0.1384"}
    assert view["lend"] == {"amount": "1131", "base": "2911", "share": "0.3885"}
    assert view["collect"] is None  # nothing entered
    assert view["interest"] == {"amount": "378", "base": "735", "share": "0.5143"}  # from Doanh thu tài chính theo loại
    assert (view["buy_asset"], view["sell_asset"], view["payable"]) == ("19", "1", "138")
    assert view["net_receivable"] == "3982"  # related receivables 4.120 less payables 138


def test_selling_to_or_buying_from_related_parties_from_10_percent_is_found():
    years = {"2021": validate_year("BCTC 2021, TM 34", [], LESSON_DEALS)}
    found = [f for f in review(years, annual=HAG_FLOWS)["findings"] if f["kind"] == "related_trade_high"]
    assert found == [{"kind": "related_trade_high", "year": "2021", "type": "sale", "amount": "390", "base": "2097", "share": "0.186"},
                     {"kind": "related_trade_high", "year": "2021", "type": "purchase", "amount": "220", "base": "1590", "share": "0.1384"}]
    small = {"2021": validate_year("BCTC 2021", [], [deal("A", "sale", "200")])}  # 9,5%: shown, not found
    assert not [f for f in review(small, annual=HAG_FLOWS)["findings"] if f["kind"] == "related_trade_high"]


def test_without_the_year_s_statement_the_dealings_are_shown_with_no_base():
    view = review({"2021": validate_year("BCTC 2021", [], [deal("A", "sale", "200")])})["years"][0]["dealings_view"]
    assert view["sale"] == {"amount": "200", "base": None, "share": None} and view["interest"] is None
