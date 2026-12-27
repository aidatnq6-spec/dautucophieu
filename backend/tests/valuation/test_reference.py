from datetime import date, datetime
from decimal import Decimal

from investment_agent.valuation.reference import (
    Settings, metrics, methods_for, reference_board, value_ticker, year_end_prices,
)

TODAY = date(2026, 10, 26)
PRICES = {2021: Decimal(15000), 2022: Decimal(14400), 2023: Decimal(10000), 2024: Decimal(21000), 2025: Decimal(26000)}


def record(issues=()):
    years = {"2021": ("1000000000", "1000", "10000000000"), "2022": ("1200000000", "1200", "11000000000"),
             "2023": ("1000000000", "1000", "12000000000"), "2024": ("1500000000", "1500", "13000000000"),
             "2025": ("2000000000", "2000", "15000000000")}
    quarters = {q: {"npat": "550000000"} for q in ("2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2")}
    quarters["2025-Q2"] = {"npat": "500000000", "equity": "14000000000"}
    quarters["2026-Q2"]["equity"] = "16000000000"
    divs = [{"date": f"{y}-07-01", "cash": "1000"} for y in (2021, 2022, 2023, 2024)] + [
        {"date": "2025-12-01", "cash": "1000"}, {"date": "2026-05-28", "cash": "1000"}]
    return {"symbol": "AAA", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
            "years": {y: {"npat": n, "eps": e, "equity": q} for y, (n, e, q) in years.items()},
            "quarters": dict(sorted(quarters.items())), "dividends": divs, "issues": list(issues)}


def test_metrics_derive_shares_ttm_eps_bvps_roe_and_history():
    m = metrics(record(), today=TODAY, year_end_prices=PRICES)
    assert (m["shares"], m["eps_ttm"], m["bvps"]) == (Decimal(1000000), Decimal(2200), Decimal(16000))
    assert m["roe"].quantize(Decimal("0.0001")) == Decimal("0.1467")
    assert m["pe_history"] == {2021: 15, 2022: 12, 2023: 10, 2024: 14, 2025: 13}
    assert m["pb_history"][2021] == Decimal("1.5") and m["dividend_avg3"] == Decimal(1000) and m["paying_years"] == 5
    assert m["latest_year"] == "2025" and m["latest_quarter"] == "2026-Q2"


def test_share_issues_after_the_annual_report_raise_the_share_count():
    m = metrics(record([{"date": "2026-09-21", "ratio": "0.1"}, {"date": "2025-07-01", "ratio": "0.5"}]), today=TODAY, year_end_prices=PRICES)
    assert m["shares"] == Decimal(1100000)  # only the 2026 issue is after FY2025


def test_the_cross_checked_listed_shares_stand_in_for_profit_over_eps_owner_18_12_2026():
    # MBB 18/12/2026: LNST 2025 ÷ EPS 2025 = 8,05 tỷ × 1,15 (thưởng 11/08/2026) = 9,26 tỷ missed the 10% paid issue of the same day; HOSE
    # and VNDirect both list 10,07 tỷ. The listed count, once both sources agree, is today's count: no issue is added on top of it.
    r = record([{"date": "2026-09-21", "ratio": "0.1"}])
    r["shares_outstanding"] = "1250000"
    r["shares_check"] = {"held": "1250000", "hose": "1250000", "vndirect": "1250000", "decision": "unchanged"}
    m = metrics(r, today=TODAY, year_end_prices=PRICES)
    assert m["shares"] == Decimal(1250000) and m["eps_ttm"] == Decimal(1760) and m["bvps"] == Decimal(12800)
    assert m["pe_history"][2025] == Decimal("16.25")  # 26.000 × 1,25 triệu ÷ 2 tỷ
    assert m["shares_basis"] == "doi_chieu" and value_ticker("AAA", None, m, Decimal(1), {"pe": [], "pb": []}, Settings())["shares_basis"] == "doi_chieu"


def test_hoses_count_a_document_confirms_is_used_while_vndirect_lags_owner_25_12_2026():
    r = record([{"date": "2026-09-21", "ratio": "0.1"}])
    r["shares_outstanding"] = "1250000"
    r["shares_check"] = {"held": "1000000", "hose": "1250000", "vndirect": "1000000", "decision": "document"}
    r["shares_document"] = {"shares": "1250000", "id": "1"}
    m = metrics(r, today=TODAY, year_end_prices=PRICES)
    assert m["shares"] == Decimal(1250000) and m["shares_basis"] == "van_ban"


def test_vndirects_count_after_a_free_issue_is_used_while_hose_lags_owner_25_12_2026():
    r = record([{"date": "2026-09-21", "ratio": "0.1"}])
    r["shares_outstanding"] = "1100000"
    r["shares_check"] = {"held": "1000000", "hose": "1000000", "vndirect": "1100000", "decision": "issue"}
    r["shares_issue"] = {"shares": "1100000", "ngay": "2026-09-21", "ty_le": "0.1"}
    m = metrics(r, today=TODAY, year_end_prices=PRICES)
    assert m["shares"] == Decimal(1100000) and m["shares_basis"] == "dot_phat_hanh"


def test_a_listed_count_the_two_sources_disagree_on_is_not_used_owner_18_12_2026():
    # 18/12/2026: two tickers kept HOSE's count while VNDirect already listed the new shares (+18%, +100%; market cap ÷ price agreed
    # with VNDirect). Without agreement, profit ÷ EPS and the issues after the year stay, and so does a record never checked.
    r = record([{"date": "2026-09-21", "ratio": "0.1"}])
    r["shares_outstanding"] = "1000000"
    r["shares_check"] = {"held": "1000000", "hose": "1000000", "vndirect": "2000000", "decision": "unchanged"}
    assert metrics(r, today=TODAY, year_end_prices=PRICES)["shares"] == Decimal(1100000)
    del r["shares_check"]
    m = metrics(r, today=TODAY, year_end_prices=PRICES)
    assert m["shares"] == Decimal(1100000) and m["shares_basis"] == "eps"


def test_each_method_on_the_hand_computed_case():
    m = metrics(record(), today=TODAY, year_end_prices=PRICES)
    peers = {"pe": [Decimal(10), Decimal(12), Decimal(14)], "pb": [Decimal(1), Decimal(2), Decimal(3)]}
    got = {x["method"]: x["value"] for x in methods_for(["pe_history", "pb_history", "pe_peers", "pb_peers", "justified_pb", "ddm", "pe_normalized"],
                                                        m, peers, Settings())}
    assert got == {"pe_history": Decimal(28600), "pb_history": Decimal(24000), "pe_peers": Decimal(26400), "pb_peers": Decimal(32000),
                   "justified_pb": Decimal(19333), "ddm": Decimal(13125), "pe_normalized": Decimal(17420)}


def test_methods_explain_why_they_do_not_apply():
    m = metrics(record(), today=TODAY, year_end_prices={2025: Decimal(26000)})
    out = {x["method"]: x for x in methods_for(["pe_history", "pe_peers", "justified_pb"], m, {"pe": [Decimal(10)], "pb": []},
                                               Settings(required_return=Decimal("0.13"), long_term_growth=Decimal("0.20")))}
    assert out["pe_history"]["value"] is None and "4 năm" in out["pe_history"]["reason"]
    assert out["pe_peers"]["value"] is None and "3 mã" in out["pe_peers"]["reason"]
    assert out["justified_pb"]["value"] is None


def test_verdict_uses_the_median_of_sector_methods_and_the_threshold():
    m = metrics(record(), today=TODAY, year_end_prices=PRICES)
    peers = {"pe": [Decimal(10), Decimal(12), Decimal(14)], "pb": [Decimal(1), Decimal(2), Decimal(3)]}
    tech = lambda price: value_ticker("AAA", "Công nghệ Thông tin", m, price, peers, Settings())  # noqa: E731
    assert tech(Decimal(20000))["fair"] == "26400" and tech(Decimal(20000))["verdict"] == "cheap"
    assert tech(Decimal(30000))["verdict"] == "fair" and tech(Decimal(32000))["verdict"] == "expensive"
    bank = value_ticker("AAA", "Ngân hàng", m, Decimal(26300), peers, Settings())
    assert (bank["fair"], bank["low"], bank["high"], bank["verdict"]) == ("26300", "19333", "32000", "fair")
    lonely = value_ticker("AAA", "Bất động sản", metrics(record(), today=TODAY, year_end_prices={}), Decimal(1), peers, Settings())
    assert lonely["verdict"] == "insufficient" and lonely["fair"] is None
    assert value_ticker("AAA", "Ngân hàng", m, None, peers, Settings())["verdict"] == "insufficient"


def test_year_end_prices_take_the_last_close_of_each_finished_year_in_dong():
    pts = [(datetime(2024, 12, 30), 20.5), (datetime(2024, 12, 31), 21.0), (datetime(2025, 12, 31), 26.0), (datetime(2026, 10, 23), 57.0)]
    assert year_end_prices(pts, today=TODAY) == {2024: Decimal("21000"), 2025: Decimal("26000")}


def test_board_values_every_symbol_with_peers_from_the_same_sector():
    recs = {s: record() for s in ("AAA", "BBB", "CCC", "DDD")}
    board = reference_board(["AAA", "BBB", "CCC", "DDD", "EEE"], sectors={s: "Ngân hàng" for s in recs},
                            records=recs, prices={s: Decimal(26000) for s in recs}, year_end={s: PRICES for s in recs},
                            settings=Settings(), today=TODAY, held={"AAA"})
    rows = {r["symbol"]: r for r in board["rows"]}
    assert rows["AAA"]["held"] is True and rows["AAA"]["verdict"] in {"cheap", "fair", "expensive"}
    assert rows["EEE"]["verdict"] == "insufficient" and rows["EEE"]["sector"] == "Chưa phân ngành"
    assert board["settings"] == {"required_return": "0.13", "long_term_growth": "0.05", "threshold": "0.2"}


def test_listed_shares_stand_in_when_eps_is_not_reported():
    r = record()
    for y in r["years"].values():
        del y["eps"]
    r["shares_outstanding"] = "1000000"
    m = metrics(r, today=TODAY, year_end_prices=PRICES)
    assert m is not None and m["shares"] == Decimal(1000000) and m["eps_ttm"] == Decimal(2200) and m["shares_basis"] == "niem_yet"


def test_dividends_use_the_average_of_the_last_three_full_years():
    # NT2's real schedule: payouts fall just outside a 12-month window (21/10/2025, 29/10/2026 not yet ex-right).
    r = record()
    r["dividends"] = [{"date": "2023-03-23", "cash": "1000"}, {"date": "2023-09-14", "cash": "1500"}, {"date": "2024-03-14", "cash": "700"},
                      {"date": "2025-01-17", "cash": "800"}, {"date": "2025-10-21", "cash": "700"}, {"date": "2026-10-29", "cash": "1000"},
                      {"date": "2021-02-05", "cash": "1000"}, {"date": "2022-04-04", "cash": "1000"}]
    m = metrics(r, today=TODAY, year_end_prices=PRICES)
    assert m["dividend_avg3"].quantize(Decimal("0.01")) == Decimal("1566.67")  # (2,500 + 700 + 1,500) / 3
    [ddm] = methods_for(["ddm"], m, {"pe": [], "pb": []}, Settings())
    assert ddm["value"] == Decimal(20563)  # 1,566.67 × 1.05 / 0.08
    y = TODAY.year  # Ghi khung năm của cổ tức (owner, 27/12/2026): the frame moves on 1 January without any news of the company
    assert list(ddm["inputs"].items())[:4] == [("dividend_avg3", "1566.6667"), ("dividend_years", f"{y - 3}–{y - 1}"),
                                               ("dividend_avg3_before", "1400.0000"), ("dividend_years_before", f"{y - 4}–{y - 2}")]


def test_a_bank_s_stored_statements_reach_its_quality_signs():
    """Ngoại bảng ngân hàng, bước 2 (owner, 29/11/2026): the board hands each bank its stored statements for the off-balance sign."""
    b = 1_000_000_000
    st = {"kind": "bank", "quarters": {"2025-Q3": {"offbal_contingent": str(60 * b), "loans_gross": str(1500 * b)},
                                       "2026-Q3": {"offbal_contingent": str(138 * b), "loans_gross": str(1800 * b)}}}
    ratios = {"kind": "bank", "quarters": {"2025-09-30": {"ROAA_TR_AVG4Q": "0.015"}, "2026-09-30": {"ROAA_TR_AVG4Q": "0.016"}}}
    board = reference_board(["AAA"], sectors={"AAA": "Ngân hàng"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), ratios={"AAA": ratios}, statements={"AAA": st})
    flags = {s["id"]: s["flag"] for s in board["rows"][0]["quality"]["signs"]}
    assert flags == {"contingent_outpace_loans": True, "cookie_jar": None}  # no groups of loans handed in: the cookie jar is not judged


def test_each_tickers_dispute_reading_reaches_its_quality_signs():
    """Tranh chấp, kiện tụng (owner, 11/12/2026)."""
    legal = {"document": {"id": "a" * 16, "tieu_de": "BCTC năm 2025", "ngay": "2026-03-30", "pages": [40]}, "matches": ["Tranh chấp với X."]}
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), legal={"AAA": legal})
    sign = board["rows"][0]["quality"]["signs"][-1]
    assert sign["id"] == "legal_matters" and sign["flag"] is True and sign["detail"].endswith("trang 40: “Tranh chấp với X.”")


def test_each_tickers_audit_opinions_reach_its_quality_signs():
    """Ý kiến kiểm toán (owner, 13/12/2026)."""
    audit = {"years": [{"nam": "2025", "tieu_de": "BCTC năm 2025", "nguon": None, "pages": [], "kind": "tu_choi", "emphasis": False,
                        "going_concern": False, "quote": None, "missing": None}], "qualified_streak": 0}
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), audit={"AAA": audit})
    sign = next(s for s in board["rows"][0]["quality"]["signs"] if s["id"] == "audit_opinion")
    assert sign["id"] == "audit_opinion" and sign["flag"] is True and sign["detail"] == (
        "Năm 2025: từ chối đưa ra ý kiến. Ý kiến kiểm toán BCTC năm 2025 là từ chối đưa ra ý kiến: trường hợp hủy niêm yết bắt buộc nếu đây là "
        "BCTC năm gần nhất (điểm h khoản 1 Điều 120 Nghị định 155/2020/NĐ-CP)")


def test_each_tickers_stored_quarters_reach_its_fourth_quarter_signs():
    """Doanh thu dồn vào quý 4, Quý 4 cứu cả năm (owner, 13/12/2026)."""
    q = {f"2025-Q{i}": {"npat": str(v * 10**9)} for i, v in enumerate([-50, -150, -50, 280], 1)}
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), quarters={"AAA": {"quarters": q}})
    signs = {s["id"]: s for s in board["rows"][0]["quality"]["signs"]}
    assert signs["q4_rescue"]["flag"] is True and signs["q4_revenue"]["flag"] is None


def test_each_tickers_entered_esop_issues_reach_its_esop_sign():
    """Sổ ESOP nhập tay (owner, 13/12/2026)."""
    issue = {"year": "2025", "date": "2025-06-03", "shares": "1000000", "price": "10000", "market_price": "40000", "market_source": "Nhập tay",
             "source": "NQ"}
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), esop={"AAA": [issue]})
    assert board["rows"][0]["quality"]["signs"][-1]["id"] == "esop_cost"


def test_each_tickers_esop_news_hints_reach_its_esop_sign():
    """Gợi ý đợt ESOP từ tin công bố (owner, 13/12/2026)."""
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(),
                            esop_hints={"AAA": [{"nam": str(TODAY.year - 1), "tin": ["1"]}]})
    sign = board["rows"][0]["quality"]["signs"][-1]
    assert sign["id"] == "esop_cost" and sign["flag"] is None


def test_peer_methods_say_which_group_and_how_many_outliers_were_left_out_owner_16_12_2026():
    from investment_agent.valuation.reference import _method
    m = {"eps_ttm": Decimal("2000"), "bvps": Decimal("15000"), "eps_normalized": None, "pe_history": {}, "pb_history": {}, "roe": None,
         "dividend_avg3": None, "paying_years": 0}
    peers = {"pe": [Decimal("8"), Decimal("10"), Decimal("12")], "pb": [], "removed_pe": 2, "removed_pb": 0, "group": "Thép (ICB cấp 4)"}
    out = _method("pe_peers", m, peers, Settings())
    assert out["value"] == Decimal("20000") and out["inputs"]["peers"] == 3 and out["inputs"]["outliers"] == 2
    assert out["inputs"]["group"] == "Thép (ICB cấp 4)"
    assert _method("pb_peers", m, peers, Settings())["reason"] == "Cần ít nhất 3 mã cùng ngành có số liệu"


def test_each_row_carries_its_multiples_against_the_groups_tukey_fences_owner_16_12_2026():
    """Bội số lệch ngành on Định giá tham khảo: the ticker's VNDirect P/E, P/B beside its HOSE group's fences, high, low or within."""
    gap = {"own": Decimal("30"), "median": Decimal("10"), "low": Decimal("6"), "high": Decimal("14"), "level": "high", "reason": None}
    none = {"own": None, "median": None, "low": None, "high": None, "level": None, "reason": "Chưa có P/B VNDirect của mã"}
    peers = {"AAA": {"pe": [Decimal("10")] * 4, "pb": [], "removed_pe": 0, "removed_pb": 0, "group": "Thép (ICB cấp 4)", "gap_pe": gap, "gap_pb": none}}
    board = reference_board(["AAA", "BBB"], sectors={"AAA": "Thép", "BBB": "Thép"}, records={"AAA": record(), "BBB": record()},
                            prices={"AAA": Decimal(26000)}, year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), market_peers=peers)
    rows = {r["symbol"]: r for r in board["rows"]}
    assert rows["AAA"]["peer_gap"] == {"group": "Thép (ICB cấp 4)",
                                       "pe": {"own": "30", "median": "10", "low": "6", "high": "14", "level": "high", "reason": None},
                                       "pb": {"own": None, "median": None, "low": None, "high": None, "level": None, "reason": "Chưa có P/B VNDirect của mã"}}
    assert rows["BBB"]["peer_gap"] is None  # no group: nothing to compare


def test_the_row_gives_the_implied_roe_when_a_high_pb_is_explained_by_it_owner_16_12_2026():
    gap = {"own": Decimal("3"), "median": Decimal("1"), "low": Decimal("0.6"), "high": Decimal("1.4"), "level": "high_roe", "reason": None,
           "roe": Decimal("0.3"), "roe_median": Decimal("0.1")}
    within = {"own": Decimal("10"), "median": Decimal("10"), "low": Decimal("6"), "high": Decimal("14"), "level": "within", "reason": None,
              "roe": None, "roe_median": None}
    peers = {"AAA": {"pe": [], "pb": [], "group": "Thép", "gap_pe": within, "gap_pb": gap}}
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), market_peers=peers)
    pb = board["rows"][0]["peer_gap"]["pb"]
    assert pb["level"] == "high_roe" and pb["roe"] == "0.3" and pb["roe_median"] == "0.1"


def test_a_peer_method_of_a_widely_spread_group_carries_the_spread_owner_16_12_2026():
    from investment_agent.valuation.reference import _method
    m = {"eps_ttm": Decimal("2000"), "bvps": Decimal("15000"), "eps_normalized": None, "pe_history": {}, "pb_history": {}, "roe": None,
         "dividend_avg3": None, "paying_years": 0}
    peers = {"pe": [Decimal("5"), Decimal("10"), Decimal("20")], "pb": [], "removed_pe": 0, "removed_pb": 0, "group": "Thép",
             "spread_pe": Decimal("3.71"), "spread_pb": None}
    out = _method("pe_peers", m, peers, Settings())
    assert out["value"] == Decimal("20000") and out["inputs"]["dispersion"] == "3.7100"  # still counted, labelled
    calm = _method("pe_peers", m, {**peers, "spread_pe": Decimal("1.9")}, Settings())
    assert "dispersion" not in calm["inputs"]


def test_the_row_gives_the_profit_ratio_behind_a_high_drop_pe_owner_16_12_2026():
    gap = {"own": Decimal("86"), "median": Decimal("10"), "low": Decimal("2.6"), "high": Decimal("20.7"), "level": "high_drop", "reason": None,
           "roe": None, "roe_median": None, "spread": Decimal("1.9"), "dispersed": False, "profit_ratio": Decimal("0.19")}
    within = {**gap, "own": Decimal("1"), "level": "within", "profit_ratio": None}
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(),
                            market_peers={"AAA": {"pe": [], "pb": [], "group": "Thép", "gap_pe": gap, "gap_pb": within}})
    assert board["rows"][0]["peer_gap"]["pe"]["profit_ratio"] == "0.19"


def test_the_board_passes_each_tickers_revised_figures_to_report_quality_owner_21_12_2026():
    revs = [{"period": "2024", "line": "equity", "old": "5000000000", "new": "9000000000", "kind": "years", "seen_on": "2026-11-30"}]
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), revisions={"AAA": revs})
    sign = next(s for s in board["rows"][0]["quality"]["signs"] if s["id"] == "published_revised")
    assert sign["flag"] is True


def test_the_board_gives_report_quality_the_year_end_pb_owner_21_12_2026(monkeypatch):
    import investment_agent.valuation.reference as ref
    seen = {}
    real = ref.report_quality
    monkeypatch.setattr(ref, "report_quality", lambda *a, **kw: (seen.setdefault("pb", kw.get("pb_history")), real(*a, **kw))[1])
    reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                    year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set())
    assert seen["pb"] and all(isinstance(v, Decimal) for v in seen["pb"].values())


def test_the_board_passes_each_tickers_scope_changes_to_report_quality_owner_26_12_2026():
    board = reference_board(["AAA"], sectors={"AAA": "Thép"}, records={"AAA": record()}, prices={"AAA": Decimal(26000)},
                            year_end={"AAA": PRICES}, settings=Settings(), today=TODAY, held=set(), scope={"AAA": {"doc": None, "read": 0, "changes": []}})
    assert next(s for s in board["rows"][0]["quality"]["signs"] if s["id"] == "consolidation_scope")["flag"] is None
