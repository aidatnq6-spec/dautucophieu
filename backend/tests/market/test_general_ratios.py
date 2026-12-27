"""Chỉ số tài chính doanh nghiệp thường: VNDirect's own quarterly ratios for every HOSE ticker outside banks, securities and insurance."""

import json
from datetime import datetime, timezone

from investment_agent.market.general_ratios import CODES, CODES_VERSION, GeneralRatioStore, sync_general_ratios

NOW = datetime(2026, 11, 26, 13, tzinfo=timezone.utc)


def _setup(tmp_path, symbols, sectors):
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"symbols": symbols}}), encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"sectors": sectors}), encoding="utf-8")


def answer(symbol):
    return json.dumps({"data": [
        {"code": symbol, "ratioCode": "ROAE_TR_AVG4Q", "itemName": "ROAE ", "reportDate": "2026-09-30", "value": 0.08199},
        {"code": symbol, "ratioCode": "GROSS_MARGIN_QR", "itemName": "Biên lợi nhuận gộp quý", "reportDate": "2026-09-30", "value": 0.1485},
        {"code": symbol, "ratioCode": "ROAE_TR_AVG4Q", "itemName": "ROAE ", "reportDate": "2026-06-30", "value": 0.09},
        {"code": symbol, "ratioCode": "PRICE_CHG_PCT_CR_1D", "itemName": "not asked", "reportDate": "2026-09-30", "value": 1},
        {"code": "OTHER", "ratioCode": "ROAE_TR_AVG4Q", "itemName": "ROAE", "reportDate": "2026-09-30", "value": 5}]})


def test_every_non_financial_hose_ticker_is_fetched_with_vndirects_names(tmp_path):
    _setup(tmp_path, ["ACB", "KDH", "SSI", "BVH", "ZZZ"], {"ACB": "Ngân hàng", "SSI": "Dịch vụ tài chính", "BVH": "Bảo hiểm", "KDH": "Bất động sản"})
    asked, urls = [], []

    def get(url):
        symbol = url.split("code:")[1].split("~")[0]
        asked.append(symbol)
        urls.append(url)
        return answer(symbol)

    out = sync_general_ratios(tmp_path, get=get, now=NOW, limit=10, sleep=lambda s: None)
    assert asked == ["KDH", "ZZZ"]  # banks, securities firms and insurers keep their own ratios; an unsectored ticker is asked too
    assert out == {"status": "ok", "due": 2, "updated": 2, "empty": 0, "failed": {}}
    assert all("ROAE_TR_AVG4Q" in u and "reportDate:gte:2017-01-01" in u for u in urls)
    rec = GeneralRatioStore(tmp_path).read("KDH")
    assert rec["kind"] == "general" and rec["source"] == "vndirect:finfo" and rec["fetched_at"] == NOW.isoformat()
    assert rec["names"] == {"GROSS_MARGIN_QR": "Biên lợi nhuận gộp quý", "ROAE_TR_AVG4Q": "ROAE"}
    assert rec["quarters"] == {"2026-06-30": {"ROAE_TR_AVG4Q": "0.09"}, "2026-09-30": {"ROAE_TR_AVG4Q": "0.08199", "GROSS_MARGIN_QR": "0.1485"}}


def test_a_ticker_refreshed_this_week_waits_and_an_empty_answer_keeps_the_file(tmp_path):
    _setup(tmp_path, ["KDH", "HPG"], {})
    store = GeneralRatioStore(tmp_path)
    store.save("KDH", {"symbol": "KDH", "fetched_at": "2026-11-24T00:00:00+00:00", "codes_version": CODES_VERSION, "quarters": {"x": {}}})
    out = sync_general_ratios(tmp_path, get=lambda url: json.dumps({"data": []}), now=NOW, sleep=lambda s: None)
    assert out == {"status": "ok", "due": 1, "updated": 0, "empty": 1, "failed": {}}
    assert store.read("KDH")["quarters"] == {"x": {}} and store.read("HPG") is None


def test_the_codes_are_quarterly_company_ratios_not_daily_market_ones():
    assert "ROAE_TR_AVG4Q" in CODES and "DEBT_TO_EQUITY_AQ" in CODES and "INTEREST_COVERAGE_TR" in CODES
    # one request of size 2000: HPG's 31 codes since 2017 were 1011 rows on 14/12/2026; a cut answer is refused (below)
    assert not any(c.startswith(("PRICE_", "NMV", "FOREIGN_", "DOMESTIC_")) for c in CODES) and len(CODES) <= 35


def test_an_answer_cut_short_by_the_page_size_is_reported_not_saved(tmp_path):
    _setup(tmp_path, ["KDH"], {})
    cut = json.dumps({"data": json.loads(answer("KDH"))["data"], "totalElements": 2500})
    out = sync_general_ratios(tmp_path, get=lambda url: cut, now=NOW, sleep=lambda s: None)
    assert out["failed"] == {"KDH": "TruncatedAnswer"} and GeneralRatioStore(tmp_path).read("KDH") is None


def test_revenue_growth_over_three_years_is_fetched_shown_and_compared_with_the_sector():
    """Tăng trưởng doanh thu 3 năm (CGBA buổi 1, 14/12/2026): VNDirect's NET_SALES_TR_GR3YR, the mean of the three yearly growths of
    four-quarter net revenue (checked against HPG's statements at five quarter ends)."""
    from investment_agent.market.general_ratios import GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "NET_SALES_TR_GR3YR" in CODES and "NET_SALES_TR_GR3YR" in SECTOR_CODES
    label = next(label for code, label, fmt in GENERAL_DISPLAY if code == "NET_SALES_TR_GR3YR")
    assert "trung bình 3 năm" in label


def test_a_file_saved_before_the_codes_changed_is_fetched_again_within_the_week(tmp_path):
    from investment_agent.market.general_ratios import CODES_VERSION
    _setup(tmp_path, ["KDH", "HPG"], {})
    store = GeneralRatioStore(tmp_path)
    store.save("KDH", {"symbol": "KDH", "fetched_at": "2026-11-24T00:00:00+00:00", "quarters": {"x": {}}})  # no codes version: the first set
    store.save("HPG", {"symbol": "HPG", "fetched_at": "2026-11-24T00:00:00+00:00", "codes_version": CODES_VERSION, "quarters": {"x": {}}})
    asked = []
    out = sync_general_ratios(tmp_path, get=lambda url: asked.append(url.split("code:")[1].split("~")[0]) or answer(asked[-1]), now=NOW,
                              sleep=lambda s: None)
    assert asked == ["KDH"] and out["updated"] == 1 and store.read("KDH")["codes_version"] == CODES_VERSION


def test_profit_growth_over_three_years_is_fetched_shown_and_compared_with_the_sector():
    """Tăng trưởng LN ròng 3 năm (14/12/2026): VNDirect's NET_PROFIT_TR_GR3YR, the mean of the three yearly growths of four-quarter parent
    profit (checked against HPG's statements at five quarter ends); a year that dips makes it overstate (HPG Q3/2025: +160% while profit
    was below three years before), so the label says it is a mean."""
    from investment_agent.market.general_ratios import CODES_VERSION, GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "NET_PROFIT_TR_GR3YR" in CODES and CODES_VERSION >= 3
    assert SECTOR_CODES.index("NET_PROFIT_TR_GR3YR") == SECTOR_CODES.index("NET_PROFIT_TR_GRYOY") + 1
    label = next(label for code, label, fmt in GENERAL_DISPLAY if code == "NET_PROFIT_TR_GR3YR")
    assert "trung bình 3 năm" in label and "công ty mẹ" in label


def test_eps_growth_over_three_years_is_shown_beside_the_sector():
    """Tăng trưởng EPS 3 năm (14/12/2026): VNDirect's EPS_TR_GR3YR, already in So sánh ngành, now on Bảng số tài chính too; the same mean of
    three yearly growths, on four-quarter EPS that VNDirect does not adjust for bonus shares (HPG 2021 7.708 đ, 2024 1.879 đ)."""
    from investment_agent.market.general_ratios import GENERAL_DISPLAY
    label = next(label for code, label, fmt in GENERAL_DISPLAY if code == "EPS_TR_GR3YR")
    assert "trung bình 3 năm" in label and "chưa điều chỉnh" in label


def test_dividend_growth_over_three_years_is_worked_out_from_vndirects_dividends_paid(tmp_path):
    """Tăng trưởng cổ tức 3 năm (owner, 14/12/2026): VNDirect has none, so the application takes DIVIDEND_PAID_TR (cash dividends the
    parent paid over four quarters) and works out the mean of its three yearly growths, as VNDirect does for its own three-year codes;
    none unless all four quarter ends are there and paid at least 1 tỷ đồng (owner: less is no cash dividend)."""
    from decimal import Decimal
    from investment_agent.market.general_ratios import CODES_VERSION, GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "DIVIDEND_PAID_TR" in CODES and CODES_VERSION >= 4 and "APP_DIVIDEND_PAID_TR_GR3YR" in SECTOR_CODES
    assert any(code == "APP_DIVIDEND_PAID_TR_GR3YR" and "ứng dụng tính" in label for code, label, _ in GENERAL_DISPLAY)
    _setup(tmp_path, ["KDH"], {})
    paid = {"2022-12-31": 100, "2023-12-31": 150, "2024-12-31": 120, "2025-12-31": 180, "2023-09-30": 0.9, "2024-09-30": 90,
            "2025-09-30": 99, "2026-09-30": 120, "2022-06-30": 0.5, "2023-06-30": 90, "2024-06-30": 99, "2025-06-30": 120}
    paid = {d: v * 10**9 for d, v in paid.items()}
    text = json.dumps({"data": [{"code": "KDH", "ratioCode": "DIVIDEND_PAID_TR", "itemName": "Số tiền công ty mẹ trả cổ tức 4 quý liền kề",
                                 "reportDate": d, "value": v} for d, v in paid.items()]})
    sync_general_ratios(tmp_path, get=lambda url: text, now=NOW, sleep=lambda s: None)
    rec = GeneralRatioStore(tmp_path).read("KDH")
    q = rec["quarters"]
    expected = (Decimal(150) / 100 + Decimal(120) / 150 + Decimal(180) / 120 - 3) / 3  # (0,5 − 0,2 + 0,5) / 3
    assert Decimal(q["2025-12-31"]["APP_DIVIDEND_PAID_TR_GR3YR"]) == expected.quantize(Decimal("1e-10"))
    assert "APP_DIVIDEND_PAID_TR_GR3YR" not in q["2024-12-31"]  # no 2021 figure
    assert "APP_DIVIDEND_PAID_TR_GR3YR" not in q["2026-09-30"]  # 2023-09-30 paid 0,9 tỷ: no cash dividend
    assert "APP_DIVIDEND_PAID_TR_GR3YR" not in q["2025-06-30"]  # 2022-06-30 paid 0,5 tỷ
    assert "ứng dụng tính" in rec["names"]["APP_DIVIDEND_PAID_TR_GR3YR"]


def test_equity_growth_over_three_years_is_worked_out_for_every_quarter(tmp_path):
    """Tăng trưởng vốn chủ sở hữu 3 năm (14/12/2026): VNDirect gives OWNERS_EQUITY_AQ_GR3YR only at year ends, so the application works it out
    from the quarter-end equity (OWNERS_EQUITY_AQ, minority interests included) for every quarter, with the same mean that matched HPG's year
    ends; none when one of the four is missing or not above zero."""
    from decimal import Decimal
    from investment_agent.market.general_ratios import CODES_VERSION, GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "OWNERS_EQUITY_AQ" in CODES and CODES_VERSION >= 5 and "APP_OWNERS_EQUITY_AQ_GR3YR" in SECTOR_CODES
    assert any(code == "APP_OWNERS_EQUITY_AQ_GR3YR" and "ứng dụng tính" in label for code, label, _ in GENERAL_DISPLAY)
    _setup(tmp_path, ["KDH"], {})
    equity = {"2022-09-30": 1000, "2023-09-30": 1100, "2024-09-30": 1210, "2025-09-30": 1331, "2023-06-30": -5, "2024-06-30": 900,
              "2025-06-30": 950, "2026-06-30": 990}
    text = json.dumps({"data": [{"code": "KDH", "ratioCode": "OWNERS_EQUITY_AQ", "itemName": "Vốn chủ sở hữu", "reportDate": d, "value": v * 10**9}
                                for d, v in equity.items()]})
    sync_general_ratios(tmp_path, get=lambda url: text, now=NOW, sleep=lambda s: None)
    q = GeneralRatioStore(tmp_path).read("KDH")["quarters"]
    assert Decimal(q["2025-09-30"]["APP_OWNERS_EQUITY_AQ_GR3YR"]) == Decimal("0.1")
    assert "APP_OWNERS_EQUITY_AQ_GR3YR" not in q["2026-06-30"]  # negative equity in 2023


def test_total_asset_growth_over_three_years_is_worked_out_for_every_quarter(tmp_path):
    """Tăng trưởng tổng tài sản 3 năm (14/12/2026): as equity, from the quarter-end total assets (TOTAL_ASSETS_AQ), because VNDirect's
    TOTAL_ASSETS_AQ_GR3YR is there only at year ends (matched HPG's year ends 2023–2025)."""
    from decimal import Decimal
    from investment_agent.market.general_ratios import CODES_VERSION, GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "TOTAL_ASSETS_AQ" in CODES and CODES_VERSION >= 6 and "APP_TOTAL_ASSETS_AQ_GR3YR" in SECTOR_CODES
    assert any(code == "APP_TOTAL_ASSETS_AQ_GR3YR" and "ứng dụng tính" in label for code, label, _ in GENERAL_DISPLAY)
    _setup(tmp_path, ["KDH"], {})
    assets = {"2022-03-31": 2000, "2023-03-31": 2400, "2024-03-31": 1800, "2025-03-31": 2700}
    text = json.dumps({"data": [{"code": "KDH", "ratioCode": "TOTAL_ASSETS_AQ", "itemName": "Tổng tài sản", "reportDate": d, "value": v * 10**9}
                                for d, v in assets.items()]})
    sync_general_ratios(tmp_path, get=lambda url: text, now=NOW, sleep=lambda s: None)
    q = GeneralRatioStore(tmp_path).read("KDH")["quarters"]
    assert Decimal(q["2025-03-31"]["APP_TOTAL_ASSETS_AQ_GR3YR"]) == Decimal("0.15")  # (0,2 − 0,25 + 0,5) / 3


def test_gross_profit_growth_over_three_years_is_fetched_shown_and_compared_with_the_sector():
    """Tăng trưởng LN gộp 3 năm (14/12/2026): VNDirect's GROSS_PROFIT_TR_GR3YR, every quarter, the same mean of three yearly growths of
    four-quarter gross profit (matched HPG at eleven quarter ends; Q2/2024 +62% while the compound rate was −17%)."""
    from investment_agent.market.general_ratios import CODES_VERSION, GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "GROSS_PROFIT_TR_GR3YR" in CODES and CODES_VERSION >= 7
    assert SECTOR_CODES.index("GROSS_PROFIT_TR_GR3YR") == SECTOR_CODES.index("NET_SALES_TR_GR3YR") + 1
    assert any(code == "GROSS_PROFIT_TR_GR3YR" and "trung bình 3 năm" in label for code, label, _ in GENERAL_DISPLAY)


def test_operating_cash_flow_growth_over_three_years_is_fetched_shown_and_compared_with_the_sector():
    """Tăng trưởng dòng tiền HĐKD 3 năm (14/12/2026): VNDirect's CFO_TR_GR3YR, every quarter, the same mean of three yearly growths of
    four-quarter operating cash flow (matched HPG); VNDirect leaves it out when one of the four is negative (four such cases checked)."""
    from investment_agent.market.general_ratios import CODES_VERSION, GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "CFO_TR_GR3YR" in CODES and CODES_VERSION >= 8 and "CFO_TR_GR3YR" in SECTOR_CODES
    assert any(code == "CFO_TR_GR3YR" and "trung bình 3 năm" in label for code, label, _ in GENERAL_DISPLAY)


def test_operating_ebitda_growth_over_three_years_is_fetched_shown_and_compared_with_the_sector():
    """Tăng trưởng EBITDA 3 năm (14/12/2026): VNDirect's OPERATING_EBITDA_TR_GR3YR, every quarter: the same mean of three yearly growths
    of four-quarter operating EBITDA = gross profit − selling − administrative expenses + depreciation (matched HPG), not the table's
    EBITDA (EBIT + depreciation, financial income included), so the label names it."""
    from investment_agent.market.general_ratios import CODES_VERSION, GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "OPERATING_EBITDA_TR_GR3YR" in CODES and CODES_VERSION >= 9 and "OPERATING_EBITDA_TR_GR3YR" in SECTOR_CODES
    assert any(code == "OPERATING_EBITDA_TR_GR3YR" and "LN HĐKD lõi + khấu hao" in label for code, label, _ in GENERAL_DISPLAY)


def test_asset_turnover_is_worked_out_from_four_quarter_revenue_over_average_total_assets(tmp_path):
    """Vòng quay tổng tài sản (owner, 15/12/2026; CGBA buổi 2, định vị chiến lược Porter): VNDirect's four-quarter net revenue (NET_SALES_TR)
    over the average of the quarter-end total assets and those a year before, as DuPont's in Bảng số tài chính; none without both ends or
    with an average not above zero."""
    from decimal import Decimal
    from investment_agent.market.general_ratios import GENERAL_DISPLAY
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "NET_SALES_TR" in CODES and CODES_VERSION >= 10 and "APP_ASSET_TURNOVER_TR" in SECTOR_CODES
    assert any(code == "APP_ASSET_TURNOVER_TR" and "ứng dụng tính" in label for code, label, _ in GENERAL_DISPLAY)
    _setup(tmp_path, ["KDH"], {})
    rows = [("NET_SALES_TR", "2026-09-30", 1200), ("TOTAL_ASSETS_AQ", "2026-09-30", 1400), ("TOTAL_ASSETS_AQ", "2025-09-30", 1000),
            ("NET_SALES_TR", "2026-06-30", 900), ("TOTAL_ASSETS_AQ", "2026-06-30", 1300)]  # no total assets at 30/06/2025
    text = json.dumps({"data": [{"code": "KDH", "ratioCode": c, "itemName": c, "reportDate": d, "value": v * 10**9} for c, d, v in rows]})
    sync_general_ratios(tmp_path, get=lambda url: text, now=NOW, sleep=lambda s: None)
    q = GeneralRatioStore(tmp_path).read("KDH")["quarters"]
    assert Decimal(q["2026-09-30"]["APP_ASSET_TURNOVER_TR"]) == Decimal("1")  # 1200 / ((1400 + 1000) / 2)
    assert "APP_ASSET_TURNOVER_TR" not in q["2026-06-30"]


def test_every_shown_ratio_sits_in_one_of_the_lesson_groups_in_the_lesson_order_owner_22_12_2026():
    # Bài Các phương pháp phân tích BCTC: thanh toán, hoạt động, nợ và đòn bẩy, sinh lợi, cổ tức và thị trường; then cash and growth
    from investment_agent.market.general_ratios import GENERAL_DISPLAY, RATIO_GROUPS, group_of
    from investment_agent.market.ratio_benchmarks import CASH, IMMEDIATE, QUICK
    names = [g for g, _ in RATIO_GROUPS]
    assert names == ["Khả năng thanh toán", "Hoạt động", "Nợ và đòn bẩy", "Sinh lợi", "Cổ tức và thị trường", "Dòng tiền", "Tăng trưởng"]
    codes = [c for _, cs in RATIO_GROUPS for c in cs]
    assert len(codes) == len(set(codes)) and {c for c, _, _ in GENERAL_DISPLAY} | {QUICK, CASH, IMMEDIATE} == set(codes)
    assert group_of("CURRENT_RATIO_AQ") == "Khả năng thanh toán" and group_of(QUICK) == "Khả năng thanh toán"
    assert group_of("DEBT_EBITDA") == "Nợ và đòn bẩy" and group_of("DIVIDEND_PAYOUT_TR") == "Cổ tức và thị trường"
    assert group_of("NET_SALES_TR_GR3YR") == "Tăng trưởng" and group_of("XYZ") is None


def test_payable_days_are_compared_with_the_sector_after_inventory_days_owner_22_12_2026():
    """Bài Chỉ số hoạt động HPG (22/12/2026): số ngày trả người bán so với ngành, beside the receivable and inventory days and before the
    cash conversion cycle = DIO + DSO − DPO; VNDirect's DPO_TR_AVG5Q, fetched for every HOSE ticker from the first set of codes."""
    from investment_agent.market.sector_compare import SECTOR_CODES
    assert "DPO_TR_AVG5Q" in CODES
    assert SECTOR_CODES.index("DPO_TR_AVG5Q") == SECTOR_CODES.index("DIO_TR_AVG5Q") + 1
    assert SECTOR_CODES.index("CASH_CONVERSION_CYCLE_TR_AVG5Q") == SECTOR_CODES.index("DPO_TR_AVG5Q") + 1


def test_a_ticker_whose_connection_dropped_is_asked_once_more_at_the_end_owner_27_12_2026(tmp_path):
    """Three of four evenings to 26/12/2026 ended partial for one or two tickers of sixty that timed out."""
    import httpx
    _setup(tmp_path, ["AAA", "BBB", "CCC", "DDD"], {})
    asked, waits = [], []

    def get(url):
        symbol = url.split("code:")[1].split("~")[0]
        asked.append(symbol)
        if symbol == "DDD":
            raise ValueError("bad answer")
        if symbol == "CCC" or (symbol == "AAA" and asked.count("AAA") == 1):
            raise httpx.ConnectTimeout("slow")
        return answer(symbol)
    out = sync_general_ratios(tmp_path, get=get, now=NOW, limit=10, sleep=waits.append)
    assert asked == ["AAA", "BBB", "CCC", "DDD", "AAA", "CCC"]  # a bad answer is not asked again
    assert out == {"status": "partial", "due": 4, "updated": 2, "empty": 0, "failed": {"CCC": "ConnectTimeout", "DDD": "ValueError"}}
    assert GeneralRatioStore(tmp_path).read("AAA")["quarters"] and max(waits) == 10


def test_a_source_that_is_down_is_not_asked_all_over_again_owner_27_12_2026(tmp_path):
    import httpx
    _setup(tmp_path, [f"A{i:02}" for i in range(11)], {})
    asked = []

    def get(url):
        asked.append(url)
        raise httpx.ConnectTimeout("down")
    out = sync_general_ratios(tmp_path, get=get, now=NOW, limit=60, sleep=lambda s: None)
    assert len(asked) == 11 and len(out["failed"]) == 11
