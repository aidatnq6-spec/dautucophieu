import json
from datetime import datetime, timezone

from investment_agent.market.fundamentals_vndirect import VndirectFundamentals, build_record

NOW = datetime(2026, 11, 13, 14, tzinfo=timezone.utc)
B = 10**9


def statements():
    year = {"npat_parent": str(9000 * B), "eps": "5200", "equity": str(40000 * B), "revenue": str(60000 * B), "gross_profit": str(23000 * B),
            "selling": str(2000 * B), "admin": str(3500 * B), "npat": str(10000 * B), "total_assets": str(80000 * B), "current_assets": str(50000 * B),
            "current_liabilities": str(30000 * B), "long_liabilities": str(5000 * B), "receivables": str(15000 * B), "cfo": str(11000 * B),
            "fin_income": str(1500 * B), "fin_expense": str(700 * B), "pbt": str(12000 * B), "other_receivables": str(800 * B),
            "other_receivables_lt": str(200 * B), "prepay_suppliers": str(300 * B), "st_loans_receivable": str(40 * B), "lt_loans_receivable": str(60 * B),
            "interest_received": str(900 * B)}
    return {"symbol": "FPT", "years": {"2025": year}, "quarters": {"2026-Q3": {"npat_parent": str(2600 * B), "equity": str(45000 * B)}}}


EVENTS = [{"id": "1", "code": "FPT", "type": "DIVIDEND", "dividend": 1000.0, "effectiveDate": "2026-05-28"},
          {"id": "2", "code": "FPT", "type": "STOCKDIV", "ratio": 15.0, "effectiveDate": "2026-05-25"},
          {"id": "3", "code": "FPT", "type": "KINDDIV", "ratio": 10.0, "effectiveDate": "2025-06-10"},
          {"id": "4", "code": "FPT", "type": "ISSUE", "ratio": 2.0, "effectiveDate": "2024-04-04"},
          {"id": "5", "code": "FPT", "type": "MEETING", "effectiveDate": "2026-03-26"}]


def test_the_record_has_the_shape_and_signs_the_valuation_reads():
    rec = build_record("FPT", statements(), EVENTS, shares="1885727648", now=NOW)
    assert rec["source"] == "vndirect:finfo" and rec["shares_outstanding"] == "1885727648"
    assert rec["years"]["2025"] == {"npat": str(9000 * B), "eps": "5200", "equity": str(40000 * B)}
    assert rec["quarters"]["2026-Q3"] == {"npat": str(2600 * B), "equity": str(45000 * B)}
    annual = rec["annual"]["2025"]
    assert annual["selling"] == str(-2000 * B) and annual["admin"] == str(-3500 * B)  # costs negative, as Vnstock served them
    assert annual["profit"] == str(10000 * B) and annual["receivables"] == str(15000 * B) and annual["cfo"] == str(11000 * B)
    # for Lợi nhuận phụ thuộc thu nhập tài chính: both as VNDirect gives them (the expense positive)
    assert (annual["fin_income"], annual["fin_expense"], annual["pbt"]) == (str(1500 * B), str(700 * B), str(12000 * B))
    assert (annual["other_receivables"], annual["other_receivables_lt"]) == (str(800 * B), str(200 * B))  # for Phải thu khác lớn
    assert annual["prepay_suppliers"] == str(300 * B)  # for Trả trước người bán lớn
    assert (annual["st_loans_receivable"], annual["lt_loans_receivable"]) == (str(40 * B), str(60 * B))  # cho vay, merged into other from 2026
    assert annual["interest_received"] == str(900 * B)  # for Thu nhập tài chính chưa thu được tiền
    assert rec["dividends"] == [{"date": "2026-05-28", "cash": "1000"}]
    assert rec["issues"] == [{"date": "2025-06-10", "ratio": "0.1"}, {"date": "2026-05-25", "ratio": "0.15"}]
    assert rec["share_issues"] == [{"date": "2024-04-04", "kind": "raise", "ratio": "0.02"}, {"date": "2025-06-10", "kind": "bonus", "ratio": "0.1"},
                                   {"date": "2026-05-25", "kind": "bonus", "ratio": "0.15"}]


def test_a_missing_line_is_left_out_not_filled():
    rec = build_record("FPT", {"symbol": "FPT", "years": {"2025": {"npat_parent": "1"}}, "quarters": {}}, [], shares=None, now=NOW)
    assert rec["years"]["2025"] == {"npat": "1"} and rec["annual"]["2025"] == {} and rec["shares_outstanding"] is None


def test_the_source_reads_the_stored_statements_events_and_shares(tmp_path):
    from investment_agent.market.statements import StatementStore
    StatementStore(tmp_path / "statements").save(statements())

    def get(url):
        if "events?" in url:
            return json.dumps({"data": EVENTS})
        if "ratios/latest" in url:
            return json.dumps({"data": [{"itemCode": "51004", "value": 1.885727648e9, "reportDate": "2026-12-31"}]})
        raise AssertionError(url)
    hose = lambda url: json.dumps({"data": {"list": [{"code": "FPT", "outStanding": "1,885,727,648", "listingVolume": "1,885,727,648"}]}})  # noqa: E731
    rec = VndirectFundamentals(tmp_path, get=get, hose_get=hose).record("FPT", NOW)
    assert rec["shares_outstanding"] == "1885727648" and rec["shares_hose"] == "1885727648" and rec["years"]["2025"]["eps"] == "5200"


def test_hose_outstanding_is_read_from_its_listing_api():
    from investment_agent.market.providers.hose_data import outstanding
    payload = {"data": {"list": [{"code": "SHB", "outStanding": "5,343,703,838", "listingVolume": "4,594,200,024"}]}}
    assert outstanding("SHB", get=lambda url: json.dumps(payload)) == "5343703838"
    assert outstanding("SHB", get=lambda url: json.dumps({"data": {"list": []}})) is None


def test_sync_uses_a_source_that_builds_the_record_itself(tmp_path):
    from investment_agent.market.fundamentals import FundamentalsStore, sync_fundamentals
    from investment_agent.market.series import SeriesStore

    class Source:
        def record(self, sym, now):
            return build_record(sym, statements(), EVENTS, shares="1885727648", now=now)

        def fetch_closes(self, sym, start, end, *, interval, index):
            return [(datetime(2026, 11, 13), "50.1")]
    store = FundamentalsStore(tmp_path / "fundamentals")
    out = sync_fundamentals(store, SeriesStore(tmp_path / "trend-sources"), ["FPT"], provider=Source(), now=NOW, limit=None, sleep=lambda s: None)
    assert out == {"updated": ["FPT"], "errors": {}} and store.read("FPT")["years"]["2025"]["eps"] == "5200"
    assert store.read("FPT")["latest_quarter_seen"]["quarter"] == "2026-Q3"


def test_a_source_paces_the_sync_with_its_own_pause(tmp_path):
    """The 15 s pause was Vnstock's rate limit; VNDirect's public API has none, so its source asks for 1 s (17 tickers: 255 s of waiting
    became 16 s, 21/11/2026). A source without its own pause keeps the old one."""
    from investment_agent.market.fundamentals import PACE_SECONDS, FundamentalsStore, sync_fundamentals
    from investment_agent.market.fundamentals_vndirect import VndirectFundamentals
    from investment_agent.market.series import SeriesStore

    class Source:
        pace_seconds = 1

        def record(self, sym, now):
            return build_record(sym, statements(), EVENTS, shares="1885727648", now=now)

        def fetch_closes(self, sym, start, end, *, interval, index):
            return [(datetime(2026, 11, 13), "50.1")]
    waits = []
    sync_fundamentals(FundamentalsStore(tmp_path / "f"), SeriesStore(tmp_path / "t"), ["FPT", "VNM", "HPG"], provider=Source(), now=NOW, limit=None,
                      sleep=waits.append)
    assert waits == [1, 1]
    old = Source()
    del Source.pace_seconds
    waits.clear()
    sync_fundamentals(FundamentalsStore(tmp_path / "g"), SeriesStore(tmp_path / "u"), ["FPT", "VNM"], provider=old, now=NOW, limit=None, sleep=waits.append)
    assert waits == [PACE_SECONDS]
    assert VndirectFundamentals.pace_seconds == 1


def test_a_ticker_without_stored_statements_fails_at_once_without_the_65_s_wait(tmp_path):
    """No wait brings statements that were never fetched: 19 unwatched tickers once took 19 x 65 s and passed the 15-minute step
    limit (28/11/2026)."""
    from investment_agent.market.fundamentals import FundamentalsStore, sync_fundamentals
    from investment_agent.market.series import SeriesStore

    waits = []
    source = VndirectFundamentals(tmp_path, get=lambda url: "{}")
    out = sync_fundamentals(FundamentalsStore(tmp_path / "fundamentals"), SeriesStore(tmp_path / "trend-sources"), ["SAB", "VJC"],
                            provider=source, now=NOW, limit=None, sleep=waits.append)
    assert out == {"updated": [], "errors": {"SAB": "error:NoStoredStatements", "VJC": "error:NoStoredStatements"}}
    assert waits == [1]  # the pause between the two tickers, no retry wait


def test_figures_vndirect_lacks_stay_as_fetched_before(tmp_path):
    from investment_agent.market.fundamentals import FundamentalsStore, sync_fundamentals
    from investment_agent.market.series import SeriesStore
    store = FundamentalsStore(tmp_path / "fundamentals")
    store.save({"symbol": "ACB", "fetched_at": "2026-11-01T00:00:00+00:00", "source": "vnstock:vci", "years": {"2025": {"npat": "1", "eps": "3022"}},
                "quarters": {}, "annual": {"2025": {"cfo": "28160074000000"}}, "dividends": [], "issues": [], "share_issues": []})

    class Source:
        def record(self, sym, now):
            return build_record(sym, {"years": {"2025": {"npat_parent": "2"}}, "quarters": {}}, [], shares="1", now=now)

        def fetch_closes(self, sym, start, end, *, interval, index):
            return []
    sync_fundamentals(store, SeriesStore(tmp_path / "trend-sources"), ["ACB"], provider=Source(), now=NOW, limit=None, sleep=lambda s: None)
    rec = store.read("ACB")
    assert rec["years"]["2025"] == {"npat": "2", "eps": "3022"} and rec["annual"]["2025"] == {"cfo": "28160074000000"}  # new wins, old kept


def test_the_share_count_already_held_stays_and_vndirects_is_kept_beside_it(tmp_path):
    from investment_agent.market.fundamentals import FundamentalsStore, sync_fundamentals
    from investment_agent.market.series import SeriesStore
    store = FundamentalsStore(tmp_path / "fundamentals")
    store.save({"symbol": "SHB", "fetched_at": "2026-11-01T00:00:00+00:00", "source": "vnstock:vci", "years": {}, "quarters": {}, "annual": {},
                "dividends": [], "issues": [], "share_issues": [], "shares_outstanding": "5343703838"})

    class Source:
        def record(self, sym, now):
            return build_record(sym, {"years": {}, "quarters": {}}, [], shares="4884333454", now=now)

        def fetch_closes(self, sym, start, end, *, interval, index):
            return []
    sync_fundamentals(store, SeriesStore(tmp_path / "trend-sources"), ["SHB"], provider=Source(), now=NOW, limit=None, sleep=lambda s: None)
    rec = store.read("SHB")
    assert rec["shares_outstanding"] == "5343703838" and rec["shares_vndirect"] == "4884333454"


def _sync_shares(tmp_path, held, hose, vndirect, document=None, before=None):
    from investment_agent.market.fundamentals import FundamentalsStore, sync_fundamentals
    from investment_agent.market.series import SeriesStore
    store = FundamentalsStore(tmp_path / "fundamentals")
    if held:
        store.save({"symbol": "TCB", "fetched_at": "2026-11-01T00:00:00+00:00", "source": "vnstock:vci", "years": {}, "quarters": {}, "annual": {},
                    "dividends": [], "issues": [], "share_issues": [], "shares_outstanding": held, **({"shares_document": document} if document else {}), **(before or {})})

    class Source:
        def record(self, sym, now):
            return {**build_record(sym, {"years": {}, "quarters": {}}, [], shares=vndirect, now=now), "shares_hose": hose}

        def fetch_closes(self, sym, start, end, *, interval, index):
            return []
    sync_fundamentals(store, SeriesStore(tmp_path / "trend-sources"), ["TCB"], provider=Source(), now=NOW, limit=None, sleep=lambda s: None)
    return store.read("TCB")


def test_a_share_count_changes_only_when_hose_and_vndirect_agree(tmp_path):
    rec = _sync_shares(tmp_path, "1460374611", "1534951081", "1534951081")
    assert rec["shares_outstanding"] == "1534951081" and rec["shares_check"]["decision"] == "both_sources"


def test_hose_matching_the_held_count_keeps_it(tmp_path):
    rec = _sync_shares(tmp_path, "5343703838", "5343703838", "4884333454")
    assert rec["shares_outstanding"] == "5343703838" and rec["shares_check"]["decision"] == "unchanged"


def test_two_sources_giving_the_same_count_to_the_share_replace_a_held_one_however_close_owner_26_12_2026(tmp_path):
    rec = _sync_shares(tmp_path / "a", "1000000500", "1000000000", "1000000000")
    assert rec["shares_outstanding"] == "1000000000" and rec["shares_check"]["decision"] == "both_sources"
    # within 0.1% of each other but not the same: neither is certain, so the held count stays
    near = _sync_shares(tmp_path / "b", "1000000500", "1000000000", "1000000001")
    assert near["shares_outstanding"] == "1000000500" and near["shares_check"]["decision"] == "unchanged"


def test_sources_that_disagree_keep_the_held_count_and_say_so(tmp_path):
    rec = _sync_shares(tmp_path, "10629360621", "7086240414", "10629355539")
    assert rec["shares_outstanding"] == "10629360621"
    assert rec["shares_check"] == {"held": "10629360621", "hose": "7086240414", "vndirect": "10629355539", "decision": "conflict"}


def test_a_count_a_document_confirmed_keeps_its_document_while_hose_still_gives_it(tmp_path):
    """Nhận số HOSE khi có văn bản xác nhận (25/12/2026): VNDirect may lag for weeks; the evidence must survive the next syncs."""
    from investment_agent.market.fundamentals import confirmed_by_document, cross_checked_shares
    doc = {"shares": "5322306454", "id": "2522829", "cach": "ghi_dung_so"}
    rec = _sync_shares(tmp_path / "a", "5322306454", "5322306454", "5343703838", document=doc)
    assert rec["shares_outstanding"] == "5322306454" and rec["shares_document"] == doc
    assert confirmed_by_document(rec) == "5322306454" and cross_checked_shares(rec) is None
    moved = _sync_shares(tmp_path / "b", "5322306454", "5500000000", "5500000000", document=doc)
    assert moved["shares_outstanding"] == "5500000000" and "shares_document" not in moved and confirmed_by_document(moved) is None


def test_a_dispute_keeps_the_day_it_began_until_it_ends(tmp_path):
    """Báo khi số cổ phiếu mâu thuẫn kéo dài (owner, 25/12/2026)."""
    from investment_agent.market.fundamentals import FundamentalsStore
    first = _sync_shares(tmp_path, "100000000", "150000000", "100000000")
    assert first["shares_conflict_since"] == NOW.date().isoformat()
    store = FundamentalsStore(tmp_path / "fundamentals")
    began = {**first, "shares_conflict_since": "2026-10-01", "fetched_at": "2026-10-01T00:00:00+00:00"}
    assert _sync_shares(tmp_path, "100000000", "150000000", "100000000", before=began)["shares_conflict_since"] == "2026-10-01"
    assert "shares_conflict_since" not in _sync_shares(tmp_path, "100000000", "150000000", "150000000", before=began)
    assert store.read("TCB")["shares_outstanding"] == "150000000"


def test_a_new_ticker_takes_hoses_count(tmp_path):
    rec = _sync_shares(tmp_path, None, "3000500833", None)
    assert rec["shares_outstanding"] == "3000500833" and rec["shares_check"]["decision"] == "hose"


def test_the_record_carries_the_fixed_asset_lines_of_the_construction_signs_owner_25_11_2026():
    s = statements()
    s["years"]["2025"].update({"cip": str(10721 * B), "ppe_net": str(133421 * B), "ppe_gross": str(182309 * B), "depreciation": str(8000 * B)})
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]
    assert (annual["cip"], annual["ppe_net"], annual["ppe_gross"], annual["depreciation"]) == (str(10721 * B), str(133421 * B), str(182309 * B), str(8000 * B))


def test_the_record_carries_goodwill_and_equity_for_the_goodwill_sign_owner_25_11_2026():
    s = statements()
    s["years"]["2025"].update({"goodwill": str(5104 * B), "minority_equity": str(6000 * B)})
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]
    assert (annual["goodwill"], annual["equity"], annual["minority_equity"]) == (str(5104 * B), str(40000 * B), str(6000 * B))


def test_the_record_carries_interest_expense_for_the_cover_sign_owner_25_11_2026():
    s = statements()
    s["years"]["2025"]["interest"] = str(2526 * B)
    assert build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]["interest"] == str(2526 * B)


def test_the_record_carries_the_equity_lines_of_the_two_equity_signs_owner_25_11_2026():
    s = statements()
    s["years"]["2025"].update({"charter_capital": str(9274 * B), "retained": str(-4467 * B), "issue_cash": "0", "buyback_cash": "0", "dividends_paid": str(-5 * B)})
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]
    assert (annual["charter_capital"], annual["retained"], annual["issue_cash"], annual["buyback_cash"], annual["dividends_paid"]) == (
        str(9274 * B), str(-4467 * B), "0", "0", str(-5 * B))


def test_the_record_carries_the_tax_lines_of_the_tax_rate_sign_owner_25_11_2026():
    s = statements()
    s["years"]["2025"].update({"tax": str(2536 * B), "tax_current": str(2855 * B), "tax_deferred": str(-319 * B)})
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]
    assert (annual["tax"], annual["tax_current"], annual["tax_deferred"]) == (str(2536 * B), str(2855 * B), str(-319 * B))


def test_the_record_carries_convertible_bonds_for_the_dilution_sign_owner_25_11_2026():
    s = statements()
    s["years"]["2025"].update({"convertible_bonds": str(500 * B), "conversion_option": "0"})
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]
    assert (annual["convertible_bonds"], annual["conversion_option"]) == (str(500 * B), "0")


def test_the_record_takes_the_year_s_additions_to_fixed_assets_from_the_company_notes_owner_25_11_2026():
    """Thuyết minh tự động: Vietcap's 'tăng trong kỳ' of tangible fixed assets joins the year where the notes have it."""
    notes = {"years": {"2025": {"ppe_cost_add": str(9767 * B)}, "2019": {"ppe_cost_add": "1"}}}
    annual = build_record("FPT", statements(), EVENTS, shares=None, now=NOW, notes=notes)["annual"]
    assert annual["2025"]["ppe_cost_add"] == str(9767 * B) and "2019" not in annual  # only years the statements have
    assert "ppe_cost_add" not in build_record("FPT", statements(), EVENTS, shares=None, now=NOW)["annual"]["2025"]


def test_an_english_twin_of_an_event_is_not_counted_again():
    twins = EVENTS + [{"id": "1.EN_GB", "code": "FPT", "type": "DIVIDEND", "dividend": 1000.0, "effectiveDate": "2026-05-28"},
                      {"id": "2.EN_GB", "code": "FPT", "type": "STOCKDIV", "ratio": 15.0, "effectiveDate": "2026-05-25"}]
    rec = build_record("FPT", statements(), twins, shares=None, now=NOW)
    assert rec["dividends"] == [{"date": "2026-05-28", "cash": "1000"}]
    assert rec["issues"] == [{"date": "2025-06-10", "ratio": "0.1"}, {"date": "2026-05-25", "ratio": "0.15"}]


def test_the_record_carries_customer_receivables_and_long_term_investments_for_the_m_score_owner_12_12_2026():
    s = statements()
    s["years"]["2025"].update({"ar_customers": str(685 * B), "lt_investments": str(13 * B)})
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]
    assert (annual["ar_customers"], annual["lt_investments"]) == (str(685 * B), str(13 * B))


def test_the_record_carries_cash_on_hand_from_the_notes_owner_12_12_2026():
    notes = {"years": {"2025": {"cash_on_hand": str(465 * B), "cash_total": str(496 * B), "cash_bank": str(31 * B)}}}
    s = statements()
    s["years"]["2025"]["cash"] = str(496 * B)  # the notes' total is VNDirect's cash and equivalents (Kiểm thuyết minh năm, 23/12/2026)
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW, notes=notes)["annual"]["2025"]
    assert (annual["cash_on_hand"], annual["cash_notes_total"]) == (str(465 * B), str(496 * B)) and "cash_bank" not in annual


def test_the_record_carries_preferred_shares_for_the_preferred_equity_sign_owner_18_12_2026():
    s = statements()
    s["years"]["2025"].update({"preferred_equity": str(300 * B), "redeemable_preferred": "0"})
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]
    assert (annual["preferred_equity"], annual["redeemable_preferred"]) == (str(300 * B), "0")


def test_the_record_carries_the_investing_gain_and_the_notes_interest_for_the_one_off_sign_owner_19_12_2026():
    s = statements()
    s["years"]["2025"].update({"invest_gain": str(-3744 * B), "associates": str(-4 * B)})
    zero = {k: "0" for k in ("fin_disposals", "fin_fx_sale", "fin_fx_realised", "fin_fx_unrealised")}
    notes = {"years": {"2025": {"fin_interest": str(521 * B), "fin_dividends": str(3 * B), "fin_bond_interest": "0", "fin_other": str(976 * B), **zero}}}
    # the eight parts add up to VNDirect's financial income of the year, 1.500 tỷ (Kiểm thuyết minh năm, 23/12/2026)
    annual = build_record("FPT", s, EVENTS, shares=None, now=NOW, notes=notes)["annual"]["2025"]
    assert (annual["invest_gain"], annual["associates"]) == (str(-3744 * B), str(-4 * B))
    assert (annual["fin_interest"], annual["fin_dividends"], annual["fin_bond_interest"]) == (str(521 * B), str(3 * B), "0")
    assert "fin_other" not in annual


def test_the_record_keeps_each_quarter_of_the_notes_that_agrees_with_vndirects_quarter_owner_23_12_2026():
    """Thuyết minh theo năm tài chính: the notes' cash of a quarter is kept when its total is VNDirect's cash and equivalents; its financial
    income parts when they add up to VNDirect's financial income of the quarter. Nothing of a quarter that does not agree."""
    s = statements()
    s["quarters"] = {"2025-Q1": {"cash": str(100 * B), "fin_income": str(10 * B)}, "2025-Q2": {"cash": str(200 * B), "fin_income": str(20 * B)}}
    parts = {"fin_interest": str(6 * B), "fin_bond_interest": "0", "fin_dividends": str(1 * B), "fin_disposals": "0", "fin_fx_sale": "0",
             "fin_fx_realised": "0", "fin_fx_unrealised": "0", "fin_other": str(3 * B)}
    notes = {"years": {}, "quarters": {"2025-Q1": {"cash_total": str(100 * B), "cash_on_hand": str(5 * B), **parts},  # agrees: 6 + 1 + 3 = 10
                                       "2025-Q2": {"cash_total": str(199 * B), "cash_on_hand": str(5 * B), **parts}}}  # 199 ≠ 200, 10 ≠ 20
    kept = build_record("FPT", s, EVENTS, shares=None, now=NOW, notes=notes)["notes_quarters"]
    assert kept == {"2025-Q1": {"cash_on_hand": str(5 * B), "cash_notes_total": str(100 * B), "fin_interest": str(6 * B),
                                "fin_dividends": str(1 * B), "fin_bond_interest": "0"}}
    assert build_record("FPT", statements(), EVENTS, shares=None, now=NOW)["notes_quarters"] == {}


def test_a_quarter_of_the_notes_left_out_is_kept_with_why_owner_23_12_2026():
    s = statements()
    s["quarters"] = {"2025-Q1": {"cash": str(100 * B), "fin_income": str(10 * B)}, "2025-Q2": {"cash": str(200 * B), "fin_income": str(20 * B)}}
    notes = {"years": {}, "quarters": {"2025-Q1": {"cash_total": str(99 * B), "cash_on_hand": str(5 * B), "fin_interest": str(6 * B)},
                                       "2025-Q2": {"cash_total": str(200 * B), "cash_on_hand": str(5 * B)}}}
    off = build_record("FPT", s, EVENTS, shares=None, now=NOW, notes=notes)["notes_quarters_off"]
    assert off == {"2025-Q1": {"cash": "lech", "fin": "thieu"}, "2025-Q2": {"fin": "thieu"}}


def test_a_year_of_the_notes_that_differs_from_vndirects_year_is_left_out_with_both_figures_owner_23_12_2026():
    """Kiểm thuyết minh năm: the notes' year is used only where it agrees with VNDirect's annual statements, as their quarters are."""
    zero = {k: "0" for k in ("fin_bond_interest", "fin_disposals", "fin_fx_sale", "fin_fx_realised", "fin_fx_unrealised")}
    s = statements()
    s["years"]["2025"]["cash"] = str(500 * B)
    notes = {"years": {"2025": {"cash_on_hand": str(465 * B), "cash_total": str(496 * B), "fin_interest": str(521 * B), "fin_dividends": "0",
                                "fin_other": str(900 * B), **zero}}}  # 1.421 tỷ against VNDirect's 1.500
    rec = build_record("FPT", s, EVENTS, shares=None, now=NOW, notes=notes)
    assert not {"cash_on_hand", "cash_notes_total", "fin_interest", "fin_dividends", "fin_bond_interest"} & set(rec["annual"]["2025"])
    assert rec["notes_years_off"] == {"2025": {"cash": {"notes": str(496 * B), "vndirect": str(500 * B)},
                                               "fin": {"notes": str(1421 * B), "vndirect": str(1500 * B)}}}


def test_a_notes_year_left_out_does_not_linger_from_the_record_before_owner_23_12_2026(tmp_path):
    """Kiểm thuyết minh năm: the figures kept from an earlier fetch do not bring back notes the check now leaves out."""
    from investment_agent.market.fundamentals import FundamentalsStore, sync_fundamentals
    from investment_agent.market.series import SeriesStore
    store = FundamentalsStore(tmp_path / "fundamentals")
    store.save({"symbol": "FPT", "fetched_at": "2026-11-01T00:00:00+00:00", "source": "vndirect:finfo", "years": {}, "quarters": {},
                "annual": {"2025": {"cfo": "1", "cash_on_hand": "465", "cash_notes_total": "496", "fin_interest": "521"}},
                "dividends": [], "issues": [], "share_issues": []})

    class Source:
        def record(self, sym, now):
            s = statements()
            s["years"]["2025"]["cash"] = "500"
            return build_record(sym, s, [], shares="1", now=now, notes={"years": {"2025": {"cash_on_hand": "465", "cash_total": "496"}}})

        def fetch_closes(self, sym, start, end, *, interval, index):
            return []
    sync_fundamentals(store, SeriesStore(tmp_path / "trend-sources"), ["FPT"], provider=Source(), now=NOW, limit=None, sleep=lambda s: None)
    annual = store.read("FPT")["annual"]["2025"]
    assert "cash_on_hand" not in annual and "cash_notes_total" not in annual
    assert annual["fin_interest"] == "521" and annual["cfo"] == str(11000 * B)  # no financial income check failed: kept as before


def test_a_year_left_out_takes_interest_and_dividends_from_the_audited_note_owner_23_12_2026():
    """Thuyết minh doanh thu tài chính từ kho toàn văn BCTC: the year's financial income note of the audited statement kept, asked with
    VNDirect's financial income and Vietcap's interest and dividends, gives the interest and dividends the one-off sign takes out."""
    zero = {k: "0" for k in ("fin_bond_interest", "fin_disposals", "fin_fx_sale", "fin_fx_realised", "fin_fx_unrealised")}
    notes = {"years": {"2025": {"fin_interest": str(521 * B), "fin_dividends": "0", "fin_other": str(900 * B), **zero}}}  # 1.421 ≠ 1.500
    asked = []

    def text_note(year, fin_income, vietcap):
        asked.append((year, fin_income, vietcap))
        return {"received": str(525 * B), "nam": "2025", "trang": 44, "cach": "cong"}
    rec = build_record("FPT", statements(), EVENTS, shares=None, now=NOW, notes=notes, text_note=text_note)
    assert asked == [("2025", str(1500 * B), str(521 * B))]
    assert rec["annual"]["2025"]["fin_received_bctc"] == str(525 * B) and "fin_interest" not in rec["annual"]["2025"]
    assert rec["notes_years_bctc"] == {"2025": {"nam": "2025", "trang": 44, "cach": "cong"}}
    none = build_record("FPT", statements(), EVENTS, shares=None, now=NOW, notes=notes, text_note=lambda *a: None)
    assert "fin_received_bctc" not in none["annual"]["2025"] and none["notes_years_bctc"] == {}
    assert build_record("FPT", statements(), EVENTS, shares=None, now=NOW, notes=notes)["notes_years_bctc"] == {}


def test_interest_from_the_audited_note_does_not_linger_when_no_longer_found_owner_23_12_2026(tmp_path):
    from investment_agent.market.fundamentals import FundamentalsStore, sync_fundamentals
    from investment_agent.market.series import SeriesStore
    store = FundamentalsStore(tmp_path / "fundamentals")
    store.save({"symbol": "FPT", "fetched_at": "2026-11-01T00:00:00+00:00", "source": "vndirect:finfo", "years": {}, "quarters": {},
                "annual": {"2025": {"cfo": "1", "fin_received_bctc": "525"}}, "dividends": [], "issues": [], "share_issues": []})

    class Source:
        def record(self, sym, now):
            return build_record(sym, statements(), [], shares="1", now=now)

        def fetch_closes(self, sym, start, end, *, interval, index):
            return []
    sync_fundamentals(store, SeriesStore(tmp_path / "trend-sources"), ["FPT"], provider=Source(), now=NOW, limit=None, sleep=lambda s: None)
    assert "fin_received_bctc" not in store.read("FPT")["annual"]["2025"]


def test_the_record_carries_what_the_notes_put_under_sales_and_other_financial_income_owner_25_12_2026():
    """Even where the notes' year is left out: it only caps what leaves the financial income (quality._paper_sign)."""
    s = statements()
    s["quarters"] = {"2025-Q1": {"fin_income": str(10 * B)}}
    row = {"fin_disposals": str(4 * B), "fin_other": str(3 * B)}
    rec = build_record("FPT", s, EVENTS, shares=None, now=NOW, notes={"years": {"2025": row}, "quarters": {"2025-Q1": row, "2025-Q2": {"fin_other": "1"}}})
    assert rec["annual"]["2025"]["fin_sale_cap"] == str(7 * B)
    assert rec["notes_quarters_sale"] == {"2025-Q1": str(7 * B)}
    assert "fin_sale_cap" not in build_record("FPT", s, EVENTS, shares=None, now=NOW)["annual"]["2025"]


# Số cổ phiếu hai chiều (owner, 25/12/2026): HOSE can lag as VNDirect can. Shapes of a 1:1 bonus and a 10% stock dividend of 12/2026.
def settle(previous, hose, vndirect, issues=(), today="2026-12-25"):
    from datetime import date
    from investment_agent.market.fundamentals import settle_shares
    return settle_shares(previous, hose, vndirect, list(issues), date.fromisoformat(today))


BONUS10 = {"date": "2026-12-23", "kind": "bonus", "ratio": "0.1"}
HELD = {"shares_outstanding": "232891908"}


def test_vndirects_count_is_taken_when_it_is_hoses_times_a_free_issue_just_past_its_ex_date():
    out = settle(HELD, "232891908", "256181099", [BONUS10])
    assert out["shares_outstanding"] == "256181099" and out["shares_check"]["decision"] == "issue"
    assert out["shares_issue"] == {"shares": "256181099", "ngay": "2026-12-23", "ty_le": "0.1"} and "shares_conflict_since" not in out
    again = settle({**HELD, **out}, "232891908", "256181099", [BONUS10])  # the next sync, HOSE still behind
    assert again["shares_outstanding"] == "256181099" and again["shares_check"]["decision"] == "issue"
    two = settle(HELD, "232891908", "281799209", [BONUS10, {**BONUS10, "date": "2026-11-02"}])
    assert two["shares_issue"]["ty_le"] == "0.21"  # two issues HOSE has not listed


def test_a_paid_future_or_old_issue_never_moves_the_count_by_itself():
    for issue, today in (({**BONUS10, "kind": "raise"}, "2026-12-25"), (BONUS10, "2026-12-22"), (BONUS10, "2027-05-01"),
                         ({**BONUS10, "ratio": "0.2"}, "2026-12-25"), ({**BONUS10, "ratio": None}, "2026-12-25")):
        out = settle(HELD, "232891908", "256181099", [issue], today)
        assert out["shares_outstanding"] == "232891908" and out["shares_conflict_since"] == today and "shares_issue" not in out


def test_hose_behind_vndirect_is_a_dispute_too_and_keeps_its_first_day():
    out = settle({**HELD, "shares_conflict_since": "2026-12-01"}, "232891908", "300000000")
    assert out["shares_conflict_since"] == "2026-12-01" and out["shares_check"]["decision"] == "unchanged"
    assert "shares_conflict_since" not in settle(HELD, "232891908", None) and "shares_conflict_since" not in settle(HELD, "232891908", "232891908")


def test_a_document_speaks_for_its_count_only_while_the_lagging_source_has_not_moved():
    doc = {"shares": "173771864", "id": "2521387", "cach": "ghi_dung_so", "nguon": "VNDirect", "other": "86885932"}
    before = {"shares_outstanding": "173771864", "shares_document": doc}
    kept = settle(before, "86885932", "173771864")
    assert kept["shares_outstanding"] == "173771864" and kept["shares_check"]["decision"] == "document" and kept["shares_document"] == doc
    moved = settle(before, "200000000", "173771864")  # HOSE moved past it: a newer issue the document does not know
    assert "shares_document" not in moved and moved["shares_conflict_since"] == "2026-12-25"
    caught_up = settle(before, "173771864", "173771864")
    assert caught_up["shares_check"]["decision"] == "unchanged" and "shares_document" not in caught_up
