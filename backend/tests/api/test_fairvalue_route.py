import json
from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.view import PricePoint, SyntheticMarket
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def test_fairvalue_lists_every_watched_ticker_with_methods(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\nVCB\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2,
                                                         "sectors": {"FPT": "Công nghệ Thông tin", "VCB": "Ngân hàng"}}), encoding="utf-8")
    years = {str(y): {"npat": "1000000000", "eps": "1000", "equity": "10000000000"} for y in range(2020, 2026)}
    quarters = {q: {"npat": "250000000", "equity": "10000000000"} for q in ("2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2")}
    divs = [{"date": f"{y}-07-01", "cash": "500"} for y in range(2021, 2026)] + [{"date": "2026-07-01", "cash": "500"}]
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
                                                      "years": years, "quarters": quarters, "dividends": divs, "issues": []})
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(y, 12, 31), "12") for y in range(2020, 2026)])
    market = SyntheticMarket(prices={"FPT": PricePoint(Decimal(9000), date(2027, 1, 14))})
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=market, data_dir=tmp_path)
    body = call(TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock, "GET", "/internal/fairvalue").json()
    rows = {r["symbol"]: r for r in body["rows"]}
    assert rows["FPT"]["fair"] is not None and rows["FPT"]["verdict"] in {"cheap", "fair", "expensive"}
    assert all(isinstance(m["value"], (str, type(None))) for m in rows["FPT"]["methods"])
    assert rows["VCB"]["verdict"] == "insufficient" and rows["VCB"]["reason"] == "Chưa có báo cáo tài chính"
    assert body["settings"]["threshold"] == "0.2"


def test_history_gives_monthly_pe_pb_for_a_watched_ticker_only(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    years = {str(y): {"npat": "1000000000", "eps": "1000", "equity": "10000000000"} for y in range(2018, 2026)}
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
                                                      "years": years, "quarters": {}, "dividends": [], "issues": []})
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2025, m, 28), "12") for m in range(1, 13)])
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    body = call(client, clock, "GET", "/internal/fairvalue/history/FPT").json()
    assert body["symbol"] == "FPT" and len(body["pe"]["points"]) == 12 and body["pe"]["latest"] == "12.00" and body["pb"]["latest"] == "1.20"
    assert call(client, clock, "GET", "/internal/fairvalue/history/ZZZ").status_code == 404


def test_fairvalue_values_the_two_indices_from_their_stored_multiples(tmp_path):
    from datetime import timedelta
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    clock = Clock()
    today = date(2027, 1, 15)  # the signed client's clock
    days = [datetime.combine(today - timedelta(days=i), datetime.min.time()) for i in range(1, 6 * 365) if (today - timedelta(days=i)).weekday() < 5][::-1]
    store = SeriesStore(tmp_path / "index-valuation")
    store.upsert("VNINDEX-pe-1d", [(d, "15") for d in days[:-1]] + [(days[-1], "12")])
    store.upsert("VNINDEX-pb-1d", [(d, "2") for d in days])
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(days[-1], "1800")])
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    body = call(TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock, "GET", "/internal/fairvalue").json()
    rows = {r["symbol"]: r for r in body["indices"]}
    assert rows["VNINDEX"]["fair"] == "2025.00" and rows["VNINDEX"]["close"] == "1800.00" and rows["VNINDEX"]["verdict"] == "fair"
    assert rows["VN30"]["verdict"] == "insufficient" and {m["reason"] for m in rows["VN30"]["methods"]} == {"Chưa có số liệu"}


def test_history_of_an_index_charts_its_stored_daily_multiples(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    store = SeriesStore(tmp_path / "index-valuation")
    store.upsert("VN30-pe-1d", [(datetime(2025, m, 28), "12") for m in range(1, 13)])
    store.upsert("VN30-pb-1d", [(datetime(2025, m, 28), "2") for m in range(1, 13)])
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    body = call(TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock, "GET", "/internal/fairvalue/history/VN30").json()
    assert body["symbol"] == "VN30" and body["kind"] == "index" and len(body["pe"]["points"]) == 12 and body["pb"]["latest"] == "2.00"


def test_fairvalue_rows_carry_report_quality_and_a_new_quarter_mark(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\nVCB\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2,
                                                         "sectors": {"FPT": "Công nghệ Thông tin", "VCB": "Ngân hàng"}}), encoding="utf-8")
    annual = {str(y): {"revenue": "100", "gross_profit": "30", "profit": "10", "total_assets": "100", "cfo": "12"} for y in (2024, 2025)}
    store = FundamentalsStore(tmp_path / "fundamentals")
    store.save({"symbol": "FPT", "fetched_at": "2027-01-14T00:00:00+00:00", "source": "t", "years": {}, "quarters": {}, "dividends": [], "issues": [],
                "annual": annual, "share_issues": [], "latest_quarter_seen": {"quarter": "2026-Q4", "on": "2027-01-12"}})
    store.save({"symbol": "VCB", "fetched_at": "2027-01-14T00:00:00+00:00", "source": "t", "years": {}, "quarters": {}, "dividends": [], "issues": [],
                "latest_quarter_seen": {"quarter": "2026-Q3", "on": "2026-10-20"}})
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    rows = {r["symbol"]: r for r in call(TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock, "GET",
                                          "/internal/fairvalue").json()["rows"]}
    assert rows["FPT"]["quality"]["f_score"]["year"] == "2025" and rows["FPT"]["new_quarter"] == "2026-Q4"  # seen 3 days before the clock
    assert rows["VCB"]["quality"]["f_score"] is None and rows["VCB"]["new_quarter"] is None  # a bank without sector ratios yet


def test_fairvalue_scores_a_bank_from_its_stored_sector_ratios(tmp_path):
    from investment_agent.market.financial_ratios import FinancialRatioStore
    (tmp_path / "market-symbols.txt").write_text("VCB\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2, "sectors": {"VCB": "Ngân hàng"}}),
                                              encoding="utf-8")
    FinancialRatioStore(tmp_path / "financial-ratios").save({"symbol": "VCB", "kind": "bank", "fetched_at": "2026-10-31T00:00:00+00:00", "source": "t",
                                                             "quarters": {"2025-09-30": {"BAD_LOANS_RATIO_AQ": "0.0103"},
                                                                          "2026-09-30": {"BAD_LOANS_RATIO_AQ": "0.0071"}}})
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    [row] = call(TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock, "GET", "/internal/fairvalue").json()["rows"]
    assert row["quality"]["f_score"]["kind"] == "health" and row["quality"]["f_score"]["score"] == 1


def test_forward_scenario_is_saved_per_ticker_and_priced_on_its_own_monthly_bands(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    years = {str(y): {"npat": "1000000000", "eps": "1000", "equity": "10000000000"} for y in range(2018, 2026)}
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
                                                      "years": years, "quarters": {}, "dividends": [], "issues": []})
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2025, m, 28), str(10 + m % 3)) for m in range(1, 13)])
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={"FPT": PricePoint(Decimal(12000), date(2027, 1, 14))}), data_dir=tmp_path)
    c = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    empty = call(c, clock, "GET", "/internal/fairvalue/forward/FPT").json()
    assert empty["version"] == 0 and empty["assumptions"] is None and empty["base"]["eps"] == "1000.00" and empty["years"] == []
    body = {"assumptions": {"profit_growth": ["0.1", "0.1"], "equity_growth": ["0.1", "0.1"], "dilution": ["0", "0"]}, "custom": {"pe": "10", "pb": None},
            "expected_version": 0, "request_id": "f1"}
    out = call(c, clock, "PUT", "/internal/fairvalue/forward/FPT", body).json()
    assert out["version"] == 1 and [y["year"] for y in out["years"]] == ["2026", "2027"] and out["years"][0]["eps"] == "1100.00"
    assert out["years"][0]["custom"]["pe"] == "11000.00" and len(out["years"][0]["pe"]) == 7
    assert call(c, clock, "GET", "/internal/fairvalue/forward/FPT").json()["assumptions"]["profit_growth"] == ["0.1", "0.1"]
    bad = {**body, "assumptions": {**body["assumptions"], "profit_growth": ["9", "0.1"]}, "expected_version": 1, "request_id": "f2"}
    assert call(c, clock, "PUT", "/internal/fairvalue/forward/FPT", bad).status_code == 422
    assert call(c, clock, "GET", "/internal/fairvalue/forward/ZZZ").status_code == 404


def _app(tmp_path, prices=None):
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices=prices or {}), data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000)), clock


def test_sector_ratios_list_a_financial_ticker_quarters_oldest_first_with_labels(tmp_path):
    from investment_agent.market.financial_ratios import FinancialRatioStore
    (tmp_path / "market-symbols.txt").write_text("VCB\nFPT\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2,
                                                         "sectors": {"VCB": "Ngân hàng", "FPT": "Công nghệ Thông tin"}}), encoding="utf-8")
    FinancialRatioStore(tmp_path / "financial-ratios").save({"symbol": "VCB", "kind": "bank", "fetched_at": "2026-10-31T00:00:00+00:00", "source": "t",
                                                             "quarters": {"2026-09-30": {"BAD_LOANS_RATIO_AQ": "0.0071"}, "2026-06-30": {"BAD_LOANS_RATIO_AQ": "0.0061"},
                                                                          **{f"{y}-12-31": {"BAD_LOANS_RATIO_AQ": "0.01"} for y in range(2017, 2026)}}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/VCB").json()
    assert body["kind"] == "bank" and len(body["quarters"]) == 11 and [q["label"] for q in body["quarters"]][-2:] == ["Q2/2026", "Q3/2026"]
    assert body["quarters"][0] == {"date": "2017-12-31", "label": "Q4/2017"}  # every quarter kept, for the chart's Tất cả
    npl = next(m for m in body["metrics"] if m["code"] == "BAD_LOANS_RATIO_AQ")
    assert npl["label"] == "Tỷ lệ nợ xấu (NPL)" and npl["format"] == "pct2" and npl["values"][-2:] == ["0.0061", "0.0071"]
    assert call(c, clock, "GET", "/internal/fairvalue/ratios/FPT").status_code == 404


def test_a_banks_ratios_add_casa_and_group2_share_from_the_owners_entered_figures_and_leave_other_quarters_blank(tmp_path):
    from investment_agent.market.financial_ratios import FinancialRatioStore
    (tmp_path / "market-symbols.txt").write_text("VCB\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2, "sectors": {"VCB": "Ngân hàng"}}),
                                              encoding="utf-8")
    FinancialRatioStore(tmp_path / "financial-ratios").save({"symbol": "VCB", "kind": "bank", "fetched_at": "2026-10-31T00:00:00+00:00", "source": "t",
                                                             "quarters": {"2026-06-30": {"BAD_LOANS_RATIO_AQ": "0.0061"},
                                                                          "2026-09-30": {"BAD_LOANS_RATIO_AQ": "0.0071"}}})
    c, clock = _app(tmp_path)
    figures = {"group1": "447734", "group2": "7808", "group3": "1517", "group4": "1220", "group5": "2293",
               "demand_deposits": "166971", "margin_deposits": "10354", "customer_deposits": "537304.578", "car": None}
    for rid, (quarter, version) in enumerate((("2026-Q3", 0), ("2016-Q4", 1))):
        r = call(c, clock, "PUT", f"/internal/bank-figures/VCB/{quarter}",
                 {"values": figures, "source": {"kind": "manual"}, "expected_version": version, "request_id": f"f{rid}"})
        assert r.status_code == 200
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/VCB").json()
    assert [q["date"] for q in body["quarters"]] == ["2016-12-31", "2026-06-30", "2026-09-30"]  # an entered quarter VNDirect lacks is added
    codes = [m["code"] for m in body["metrics"]]
    assert codes.index("GROUP2_RATIO") == codes.index("BAD_LOANS_RATIO_AQ") + 1 and codes.index("CASA") == codes.index("NET_INTEREST_MARGIN_TR_AVG5Q") + 1
    by = {m["code"]: m for m in body["metrics"]}
    assert by["CASA"]["values"] == ["0.3300", None, "0.3300"] and by["CASA"]["format"] == "pct1"  # Q2/2026 not entered: blank, not filled
    assert by["GROUP2_RATIO"]["values"] == ["0.0170", None, "0.0170"] and by["GROUP2_RATIO"]["format"] == "pct2"
    assert by["CASA"]["label"] == "CASA" and by["BAD_LOANS_RATIO_AQ"]["values"] == [None, "0.0061", "0.0071"]
    assert body["notes"] == []


def test_a_banks_group2_share_and_casa_come_from_vietcaps_notes_with_entered_quarters_first_and_every_gap_said(tmp_path):
    from investment_agent.market.bank_notes import BankNoteStore
    from investment_agent.market.financial_ratios import FinancialRatioStore
    (tmp_path / "market-symbols.txt").write_text("MBB\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2, "sectors": {"MBB": "Ngân hàng"}}),
                                              encoding="utf-8")
    FinancialRatioStore(tmp_path / "financial-ratios").save({"symbol": "MBB", "kind": "bank", "fetched_at": "2026-11-08T00:00:00+00:00", "source": "t",
                                                             "quarters": {"2026-09-30": {"BAD_LOANS_RATIO_AQ": "0.0167"}}})
    mbb = {"loans": "1288128443000000", "group1": "1249640585000000", "group2": "17013532000000", "group3": "7230947000000",
           "group4": "4778315000000", "group5": "9465064000000", "deposits": "993988042000000", "demand": "326388841000000",
           "term": "653687908000000", "savings": "0", "margin": "11576830000000", "special": "2334463000000"}
    BankNoteStore(tmp_path / "bank-notes").save({"symbol": "MBB", "fetched_at": "2026-11-08T13:00:00+00:00", "source": "vietcap:iq", "quarters": {
        "2026-06-30": {**mbb, "group4": "4773315000000"},  # parts miss the total: no group-2 share that quarter, CASA still there
        "2026-09-30": mbb}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/MBB").json()
    by = {m["code"]: m for m in body["metrics"]}
    assert [q["date"] for q in body["quarters"]] == ["2026-06-30", "2026-09-30"]
    assert by["GROUP2_RATIO"]["values"] == [None, "0.0132"] and by["CASA"]["values"] == ["0.3400", "0.3400"]
    assert body["notes_fetched_at"] == "2026-11-08T13:00:00+00:00"
    assert body["notes"] == ["Q2/2026 · Vietcap: nợ nhóm 1–5 cộng ra 1.288.123.443, khác tổng dư nợ 1.288.128.443 triệu đồng; để trống."]
    # A quarter the owner entered keeps the entered figures; where they differ from Vietcap's, both are listed.
    figures = {"group1": "1249640.585", "group2": "17013.532", "group3": "7230.947", "group4": "4778.315", "group5": "9465.064",
               "demand_deposits": "326388.841", "margin_deposits": "11578.83", "customer_deposits": "993988.042", "car": None}
    assert call(c, clock, "PUT", "/internal/bank-figures/MBB/2026-Q3",
                {"values": figures, "source": {"kind": "manual"}, "expected_version": 0, "request_id": "m1"}).status_code == 200
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/MBB").json()
    by = {m["code"]: m for m in body["metrics"]}
    assert by["GROUP2_RATIO"]["values"][-1] == "0.0132" and by["CASA"]["values"][-1] == "0.3400"  # same to four places: no note
    assert len(body["notes"]) == 1
    figures["demand_deposits"] = "300000"
    call(c, clock, "PUT", "/internal/bank-figures/MBB/2026-Q3", {"values": figures, "source": {"kind": "manual"}, "expected_version": 1, "request_id": "m2"})
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/MBB").json()
    assert {m["code"]: m for m in body["metrics"]}["CASA"]["values"][-1] == "0.3135"
    assert "Q3/2026 · CASA nhập tay 31,4% so với Vietcap 34,0%; bảng dùng số nhập tay." in body["notes"]


def test_a_banks_year_end_car_sits_in_its_q4_column_from_vietcap_with_vndirect_and_entered_figures_checked(tmp_path):
    from investment_agent.market.bank_notes import BankNoteStore
    from investment_agent.market.financial_ratios import FinancialRatioStore
    (tmp_path / "market-symbols.txt").write_text("BID\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2, "sectors": {"BID": "Ngân hàng"}}),
                                              encoding="utf-8")
    FinancialRatioStore(tmp_path / "financial-ratios").save({"symbol": "BID", "kind": "bank", "fetched_at": "2026-11-08T00:00:00+00:00", "source": "t",
                                                             "quarters": {"2021-12-31": {"BANK_CAR_AQ": "0.0905"},  # Vietcap lacks 2021
                                                                          "2022-12-31": {"BANK_CAR_AQ": "0.08"},  # VNDirect's 8% placeholder
                                                                          "2023-12-31": {"BANK_CAR_AQ": "0.0841"},
                                                                          "2026-09-30": {"BAD_LOANS_RATIO_AQ": "0.017"}}})
    BankNoteStore(tmp_path / "bank-notes").save({"symbol": "BID", "fetched_at": "2026-11-08T13:00:00+00:00", "source": "vietcap:iq", "quarters": {},
                                                 "car_years": {"2022": "0.0934", "2023": "0.086", "2024": "0.0903", "2025": "0.0903"}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/BID").json()
    dates = [q["date"] for q in body["quarters"]]
    car = {m["code"]: m for m in body["metrics"]}["CAR"]
    codes = [m["code"] for m in body["metrics"]]
    assert car["label"] == "CAR (cuối năm)" and car["format"] == "pct2" and codes.index("CAR") == codes.index("EQUITY_TO_ASSET_AQ") + 1
    assert "BANK_CAR_AQ" not in codes  # VNDirect's figure only checks Vietcap's
    assert dict(zip(dates, car["values"])) == {"2021-12-31": "0.0905", "2022-12-31": "0.0934", "2023-12-31": "0.086", "2024-12-31": "0.0903",
                                               "2025-12-31": "0.0903", "2026-09-30": None}  # VNDirect only where Vietcap has no year
    assert body["notes"] == ["2023 · CAR Vietcap 8,60% so với VNDirect 8,41%; bảng dùng số Vietcap.",
                             "2025 · CAR Vietcap 9,03% trùng đúng năm 2024; kiểm tra lại với báo cáo."]
    figures = {"group1": None, "group2": None, "group3": None, "group4": None, "group5": None, "demand_deposits": None, "margin_deposits": None,
               "customer_deposits": None, "car": "9.25"}
    assert call(c, clock, "PUT", "/internal/bank-figures/BID/2025-Q4",
                {"values": figures, "source": {"kind": "manual"}, "expected_version": 0, "request_id": "c1"}).status_code == 200
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/BID").json()
    car = {m["code"]: m for m in body["metrics"]}["CAR"]
    assert dict(zip([q["date"] for q in body["quarters"]], car["values"]))["2025-12-31"] == "0.0925"  # the entered figure wins
    assert "Q4/2025 · CAR nhập tay 9,25% so với Vietcap 9,03%; bảng dùng số nhập tay." in body["notes"]


def test_peers_of_a_bank_are_its_watched_sector_side_by_side_with_vietcaps_figures_and_a_lone_ticker_says_so(tmp_path):
    from investment_agent.market.bank_notes import BankNoteStore
    from investment_agent.market.financial_ratios import FinancialRatioStore
    (tmp_path / "market-symbols.txt").write_text("VCB\nACB\nFPT\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2,
                                                         "sectors": {"VCB": "Ngân hàng", "ACB": "Ngân hàng", "FPT": "Công nghệ Thông tin"}}), encoding="utf-8")
    store = FinancialRatioStore(tmp_path / "financial-ratios")
    for sym, npl in (("VCB", "0.0071"), ("ACB", "0.0120")):
        store.save({"symbol": sym, "kind": "bank", "fetched_at": "2026-11-08T00:00:00+00:00", "source": "t",
                    "quarters": {"2026-06-30": {"BAD_LOANS_RATIO_AQ": "0.0100"}, "2026-09-30": {"BAD_LOANS_RATIO_AQ": npl}}})
    quarter = {"loans": "1000", "group1": "980", "group2": "15", "group3": "2", "group4": "1", "group5": "2",
               "deposits": "1000", "demand": "300", "term": "680", "savings": "0", "margin": "20", "special": "0"}
    BankNoteStore(tmp_path / "bank-notes").save({"symbol": "ACB", "fetched_at": "2026-11-08T00:00:00+00:00", "source": "vietcap:iq",
                                                 "quarters": {"2026-09-30": quarter}, "car_years": {"2025": "0.1245"}})
    q = {k: {"npat_parent": "25", "equity_parent": "1000", "shares": "10"} for k in ("2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2")}
    (tmp_path / "index-history").mkdir()  # VCB's own monthly P/E 10, 20, 30 and P/B 1, 2, 3: today 30 against a median of 20
    (tmp_path / "index-history" / "VCB.json").write_text(json.dumps({"symbol": "VCB", "fetched_at": "x", "source": "vndirect:finfo", "quarters": q,
        "closes": [["2026-06-30", "0.1"], ["2026-07-31", "0.2"], ["2026-08-31", "0.3"]]}), encoding="utf-8")
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/peers/VCB").json()
    own = {r["symbol"]: r for r in body["rows"]}
    assert own["VCB"]["values"]["pe_vs_5y"] == "0.5000" and own["VCB"]["values"]["pb_vs_5y"] == "0.5000" and own["ACB"]["values"]["pe_vs_5y"] is None
    assert body["sector"] == "Ngân hàng" and body["kind"] == "bank" and body["focus"] == "VCB" and body["reason"] is None
    assert body["period"] == "2026-Q3" and [r["symbol"] for r in body["rows"]] == ["ACB", "VCB"]
    rows = {r["symbol"]: r for r in body["rows"]}
    assert rows["VCB"]["values"]["BAD_LOANS_RATIO_AQ"] == "0.0071" and body["best"]["BAD_LOANS_RATIO_AQ"] == ["VCB"]
    assert rows["ACB"]["values"]["CASA"] == "0.3200" and rows["ACB"]["values"]["GROUP2_RATIO"] == "0.0150"  # from Vietcap's notes
    assert rows["ACB"]["values"]["CAR"] == "0.1245" and rows["VCB"]["values"]["CAR"] is None and body["car_year"] == "2025"
    q2 = call(c, clock, "GET", "/internal/fairvalue/peers/VCB/2026-Q2").json()
    assert q2["period"] == "2026-Q2" and {r["symbol"]: r for r in q2["rows"]}["ACB"]["values"]["BAD_LOANS_RATIO_AQ"] == "0.0100"
    lone = call(c, clock, "GET", "/internal/fairvalue/peers/FPT").json()
    assert lone["rows"] == [] and lone["reason"] == "Chỉ có 1 mã ngành Công nghệ Thông tin trong danh sách theo dõi"
    assert call(c, clock, "GET", "/internal/fairvalue/peers/ZZZ").status_code == 404


def test_dividend_history_route_uses_the_stored_record_and_the_current_price(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("ACB\n", encoding="utf-8")
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "ACB", "fetched_at": "2027-01-14T00:00:00+00:00", "source": "t",
                                                      "years": {"2025": {"eps": "5000"}}, "quarters": {}, "issues": [],
                                                      "dividends": [{"date": "2026-06-15", "cash": "700"}],
                                                      "share_issues": [{"date": "2026-06-15", "kind": "bonus", "ratio": "0.13"}]})
    c, clock = _app(tmp_path, {"ACB": PricePoint(Decimal(21000), date(2027, 1, 14))})
    body = call(c, clock, "GET", "/internal/fairvalue/dividends/ACB").json()
    assert body["years"][0] == {"year": "2026", "cash": "700", "stock": "0.13", "eps_prev": "5000", "payout": "0.1400", "stock_note": None}
    assert body["ttm"]["cash"] == "700" and body["ttm"]["yield"] == "0.0333"
    assert call(c, clock, "GET", "/internal/fairvalue/dividends/ZZZ").status_code == 404


def test_capm_hint_uses_stored_bond_yield_and_beta_and_the_owner_premium(tmp_path):
    from investment_agent.market.beta import BetaStore
    from investment_agent.market.leading import MacroStore
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    MacroStore(tmp_path).upsert("vn10y", [(date(2026, 10, 30), "4.49")], entry="auto")
    BetaStore(tmp_path).save({"values": {"FPT": {"beta": "0.73", "date": "2026-10-30"}}})
    c, clock = _app(tmp_path)
    market = call(c, clock, "GET", "/internal/fairvalue/capm").json()
    assert market["ke"] is None and market["reason"] == "Chưa có ERP: chưa nhập trong Cài đặt và chưa tải được bảng Damodaran"
    assert market["rf"] == {"value": "4.49", "date": "2026-10-30"}
    saved = call(c, clock, "PUT", "/internal/fairvalue/capm", {"erp": "7.8", "expected_version": 0, "request_id": "k1"}).json()
    assert saved["erp"] == "7.8" and saved["ke"] == "0.1229" and saved["version"] == 1  # 4,49% + 1 × 7,8%
    fpt = call(c, clock, "GET", "/internal/fairvalue/capm/FPT").json()
    assert fpt["beta"] == {"value": "0.73", "date": "2026-10-30"} and fpt["ke"] == "0.1018" and fpt["required_return"] is not None
    assert fpt["wacc"]["reason"] == "Chưa có báo cáo theo quý (chỉ doanh nghiệp thường)"  # Chi phí vốn (WACC) rides along, 16/12/2026
    assert "wacc" not in market
    assert call(c, clock, "PUT", "/internal/fairvalue/capm", {"erp": "40", "expected_version": 1, "request_id": "k2"}).status_code == 422
    for bad in ("", "abc"):
        assert call(c, clock, "PUT", "/internal/fairvalue/capm", {"erp": bad, "expected_version": 1, "request_id": "k3"}).json()["code"] == "invalid_erp"



def test_capm_falls_back_to_damodaran_for_vietnam_until_the_owner_enters_a_premium(tmp_path):
    from investment_agent.market.erp import ErpStore
    from investment_agent.market.leading import MacroStore
    MacroStore(tmp_path).upsert("vn10y", [(date(2026, 10, 30), "4.49")], entry="auto")
    ErpStore(tmp_path).save({"erp": "0.0813", "erp_cds": "0.0632", "rating": "Ba2", "published": "2026-02-16", "fetched_at": "2026-10-31T00:00:00+00:00"})
    c, clock = _app(tmp_path)
    auto = call(c, clock, "GET", "/internal/fairvalue/capm").json()
    assert auto["erp"] == "8.13" and auto["erp_source"] == "damodaran" and auto["owner_erp"] is None and auto["ke"] == "0.1262"
    assert auto["damodaran"] == {"erp": "8.13", "erp_cds": "6.32", "rating": "Ba2", "published": "2026-02-16"}
    own = call(c, clock, "PUT", "/internal/fairvalue/capm", {"erp": "7,8", "expected_version": 0, "request_id": "o1"}).json()
    assert own["erp"] == "7.8" and own["erp_source"] == "owner" and own["ke"] == "0.1229"
    back = call(c, clock, "PUT", "/internal/fairvalue/capm", {"erp": None, "expected_version": 1, "request_id": "o2"}).json()
    assert back["erp_source"] == "damodaran" and back["owner_erp"] is None and back["ke"] == "0.1262"


def test_people_route_reads_through_the_cache(tmp_path, monkeypatch):
    from investment_agent.api.routes import fairvalue
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    monkeypatch.setattr(fairvalue, "_people_fetcher", lambda data_dir: lambda s: {"shareholders": [{"name": "A", "type": "Individual", "quantity": 1,
                                                                                                     "percent": 0.1, "updated": "2026-08-03"}], "officers": []})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/people/FPT").json()
    assert body["shareholders"][0]["name"] == "A" and body["stale"] is False
    assert call(c, clock, "GET", "/internal/fairvalue/people/ZZZ").status_code == 404


def test_insider_route_reads_vndirect_notices_for_a_watched_ticker(tmp_path, monkeypatch):
    import json
    from investment_agent.api.routes import fairvalue
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    monkeypatch.setattr(fairvalue, "_get_text", lambda url: json.dumps({"data": [
        {"tagCodes": "FPT", "newsTitle": "FPT: Báo cáo kết quả giao dịch cổ phiếu của Người nội bộ Bùi Quang Ngọc", "newsDate": "2026-02-14",
         "newsSource": "HOSE", "numberOfShares": 2000000.0, "transType": "Bán", "dstockUrl": "https://dstock.vndirect.com.vn/tin-tuc/tin-tu-so/9"}]}))
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/insider/FPT").json()
    assert body["deals"][0]["kind"] == "Bán" and body["deals"][0]["shares"] == 2000000 and body["reason"] is None
    assert call(c, clock, "GET", "/internal/fairvalue/insider/ZZZ").status_code == 404


def test_weekly_gives_pe_pb_by_week_for_a_watched_ticker_only(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    years = {str(y): {"npat": "1000000000", "eps": "1000", "equity": "10000000000"} for y in range(2018, 2026)}
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
                                                      "years": years, "quarters": {}, "dividends": [], "issues": []})
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2025, 6, d), "12") for d in (2, 3, 9, 16)])
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    body = call(client, clock, "GET", "/internal/fairvalue/weekly/FPT").json()
    assert body["symbol"] == "FPT" and [p["date"] for p in body["pe"]["points"]] == ["2025-06-03", "2025-06-09", "2025-06-16"]
    assert body["pe"]["points"][-1]["value"] == "12.00" and body["pe"]["points"][-1]["basis"] == "năm" and "2025-Q1" in body["missing_quarters"]
    bands = body["bands"]["pb"]
    assert bands["current"] == "1.20" and [w["label"] for w in bands["windows"]] == ["3 năm", "5 năm", "Toàn bộ"]
    assert bands["windows"][2]["reason"] == "Chỉ có 3 tuần có số, cần ít nhất 52" and body["bands"]["pe"]["date"] == "2025-06-16"
    assert call(client, clock, "GET", "/internal/fairvalue/weekly/ZZZ").status_code == 404


def test_what_if_prices_both_multiples_at_a_typed_price_for_a_watched_ticker_only(tmp_path):
    from datetime import timedelta
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    years = {str(y): {"npat": "1000000000", "eps": "1000", "equity": "10000000000"} for y in range(2018, 2026)}
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
                                                      "years": years, "quarters": {}, "dividends": [], "issues": []})
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2023, 1, 6) + timedelta(weeks=i), "15") for i in range(150)])
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    body = call(client, clock, "GET", "/internal/fairvalue/whatif/FPT/12000").json()
    assert body["symbol"] == "FPT" and body["price"] == "12000"
    assert body["pb"]["multiple"] == "1.20" and body["pe"]["multiple"] == "12.00" and body["pb"]["change"] == "-0.2000"
    assert body["pb"]["windows"][2]["rank"] == 0 and body["pb"]["episodes"]["done"] == 0
    assert call(client, clock, "GET", "/internal/fairvalue/whatif/FPT/0").status_code == 422
    assert call(client, clock, "GET", "/internal/fairvalue/whatif/ZZZ/12000").status_code == 404


def test_milestones_list_past_troughs_for_a_watched_ticker_with_the_owner_s_threshold(tmp_path):
    from datetime import timedelta
    (tmp_path / "market-symbols.txt").write_text("FPT" + chr(10), encoding="utf-8")
    years = {str(y): {"npat": "1000000000", "eps": "1000", "equity": "10000000000"} for y in range(2018, 2026)}
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
                                                      "years": years, "quarters": {}, "dividends": [], "issues": []})
    prices = [10, 13, 6.5, 9, 11, 9]
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2025, 6, 6) + timedelta(weeks=i), str(p)) for i, p in enumerate(prices)])
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    body = call(client, clock, "GET", "/internal/fairvalue/milestones/FPT/15").json()
    assert body["symbol"] == "FPT" and body["threshold"] == "0.1500" and body["close"] == "9000" and body["peak"]["price"] == "11000"
    assert [r["kind"] for r in body["rows"]] == ["current", "trough", "pb_floor"] and body["rows"][1]["price"] == "6500"
    assert call(client, clock, "GET", "/internal/fairvalue/milestones/FPT/3").status_code == 422
    assert call(client, clock, "GET", "/internal/fairvalue/milestones/ZZZ/15").status_code == 404


def test_statements_give_the_quarterly_and_yearly_tables_of_a_watched_non_financial_ticker(tmp_path):
    from investment_agent.market.statements import StatementStore
    (tmp_path / "market-symbols.txt").write_text("FPT" + chr(10) + "VCB" + chr(10) + "BVH" + chr(10), encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2,
                                                         "sectors": {"FPT": "Công nghệ Thông tin", "VCB": "Ngân hàng", "BVH": "Bảo hiểm"}}),
                                              encoding="utf-8")
    years = {str(y): {"npat": "1000000000", "eps": "1000", "equity": "10000000000"} for y in range(2018, 2026)}
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
                                                      "years": years, "quarters": {}, "dividends": [], "issues": []})
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2025, 12, 31), "12")])
    StatementStore(tmp_path / "statements").save({"symbol": "FPT", "fetched_at": "2026-11-07T00:00:00+00:00", "source": "vndirect:finfo",
                                                  "quarters": {"2025-Q4": {"revenue": "5000000000", "npat_parent": "250000000"}},
                                                  "years": {"2025": {"revenue": "20000000000", "npat_parent": "1000000000", "equity": "10000000000",
                                                                     "charter_capital": "10000000000"}},
                                                  "quarters_conflicts": [], "years_conflicts": [],
                                                  "year_end_close": {"2025": {"date": "2025-12-31", "close": "12"}}})
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    body = call(client, clock, "GET", "/internal/fairvalue/statements/FPT").json()
    assert body["reason"] is None and body["years"]["periods"] == ["2025"] and body["quarters"]["periods"] == ["2025-Q4"]
    pe = next(r for r in body["years"]["rows"] if r["key"] == "pe")
    assert pe["values"] == ["12.00"]  # 12,000 đ × 1 million shares / 1 tỷ
    assert body["kind"] is None
    vcb = call(client, clock, "GET", "/internal/fairvalue/statements/VCB").json()
    assert vcb["kind"] == "bank" and vcb["reason"].startswith("Chưa có số liệu VNDirect")
    StatementStore(tmp_path / "statements-financial").save({"symbol": "VCB", "kind": "bank", "fetched_at": "2026-11-07T00:00:00+00:00",
                                                            "source": "vndirect:finfo", "quarters": {}, "quarters_conflicts": [], "years_conflicts": [],
                                                            "years": {"2025": {"npat_parent": "1000000000", "equity": "10000000000",
                                                                               "charter_capital": "10000000000"}},
                                                            "year_end_close": {"2025": {"date": "2025-12-31", "close": "12"}}})
    vcb = call(client, clock, "GET", "/internal/fairvalue/statements/VCB").json()
    assert vcb["reason"] is None and vcb["kind"] == "bank" and next(r for r in vcb["years"]["rows"] if r["key"] == "pb")["values"] == ["1.20"]
    bvh = call(client, clock, "GET", "/internal/fairvalue/statements/BVH").json()
    assert bvh["kind"] == "insurance" and bvh["reason"].startswith("Chưa có số liệu VNDirect")
    assert call(client, clock, "GET", "/internal/fairvalue/statements/ZZZ").status_code == 404


def test_the_weekly_series_takes_vndirect_quarters_when_the_ticker_has_them(tmp_path):
    from datetime import timedelta
    from investment_agent.market.statements import StatementStore
    (tmp_path / "market-symbols.txt").write_text("FPT" + chr(10), encoding="utf-8")
    years = {str(y): {"npat": "1000000000", "eps": "1000", "equity": "10000000000"} for y in range(2018, 2026)}
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "FPT", "fetched_at": "2026-10-26T00:00:00+00:00", "source": "t",
                                                      "years": years, "quarters": {}, "dividends": [], "issues": []})
    SeriesStore(tmp_path / "trend-sources").upsert("FPT-1d", [(datetime(2025, 6, 6) + timedelta(weeks=i), "12") for i in range(3)])
    quarters = {q: {"npat_parent": "500000000", "equity": "20000000000", "minority_equity": "0"} for q in ("2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1")}
    StatementStore(tmp_path / "statements").save({"symbol": "FPT", "fetched_at": "2026-11-07T00:00:00+00:00", "source": "vndirect:finfo",
                                                  "quarters": quarters, "years": {}, "quarters_created": {"2025-Q1": "2025-04-25"}, "years_created": {}})
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    body = call(client, clock, "GET", "/internal/fairvalue/weekly/FPT").json()
    assert body["source"] == "vndirect"
    first = body["pe"]["points"][0]
    assert (first["basis"], first["period"], first["value"]) == ("4 quý", "2025-Q1", "6.00")  # 12,000 × 1 million / 2 tỷ; listed 25/04
    assert call(client, clock, "GET", "/internal/fairvalue/whatif/FPT/6000").json()["pe"]["multiple"] == "3.00"
    assert call(client, clock, "GET", "/internal/fairvalue/milestones/FPT/15").json()["source"] == "vndirect"
    monthly = call(client, clock, "GET", "/internal/fairvalue/history/FPT").json()
    assert monthly["source"] == "vndirect" and (monthly["pe"]["points"][0]["basis"], monthly["pe"]["points"][0]["year"]) == ("4 quý", "2025-Q1")


def test_a_general_company_gets_twenty_two_ratios_and_one_without_them_still_404s(tmp_path):
    from investment_agent.market.general_ratios import GeneralRatioStore
    (tmp_path / "market-symbols.txt").write_text("FPT\nHPG\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "2026-10-25", "source": "t", "level": 2,
                                                         "sectors": {"FPT": "Công nghệ Thông tin", "HPG": "Tài nguyên Cơ bản"}}), encoding="utf-8")
    GeneralRatioStore(tmp_path).save("FPT", {"symbol": "FPT", "kind": "general", "fetched_at": "2026-11-26T13:00:00+00:00", "source": "vndirect:finfo",
                                             "names": {}, "quarters": {"2026-09-30": {"ROAE_TR_AVG4Q": "0.28", "DSO_TR_AVG5Q": "61.4"},
                                                                       "2026-06-30": {"ROAE_TR_AVG4Q": "0.27"}}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/FPT").json()
    assert body["kind"] == "general" and [q["label"] for q in body["quarters"]] == ["Q2/2026", "Q3/2026"]
    by = {m["code"]: m for m in body["metrics"]}
    # 22, then Nợ vay / EBITDA, Thanh toán nhanh, Tỷ lệ chi trả cổ tức and Số ngày phải trả; in the lesson's groups, Khả năng thanh toán
    # first (22/12/2026)
    assert len(body["metrics"]) == 28 and list(by)[:5] == ["CURRENT_RATIO_AQ", "APP_QUICK_RATIO", "APP_CASH_RATIO", "APP_IMMEDIATE_RATIO",
                                                                    "APP_ASSET_TURNOVER_TR"]
    assert by["CURRENT_RATIO_AQ"]["group"] == "Khả năng thanh toán" and by["ROAE_TR_AVG4Q"]["group"] == "Sinh lợi"
    assert by["ROAE_TR_AVG4Q"] == {"code": "ROAE_TR_AVG4Q", "label": "ROAE", "format": "pct1", "values": ["0.27", "0.28"], "group": "Sinh lợi"}
    assert by["DSO_TR_AVG5Q"]["format"] == "days" and by["DSO_TR_AVG5Q"]["values"] == [None, "61.4"]  # a quarter the source lacks stays blank
    assert by["DEBT_TO_EQUITY_AQ"]["format"] == "times" and body["fetched_at"] == "2026-11-26T13:00:00+00:00"
    assert call(c, clock, "GET", "/internal/fairvalue/ratios/HPG").status_code == 404


def test_general_ratios_carry_the_owner_safety_thresholds_and_the_app_quick_ratio_owner_22_12_2026(tmp_path):
    from investment_agent.market.general_ratios import GeneralRatioStore
    from investment_agent.market.statements import StatementStore
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    GeneralRatioStore(tmp_path).save("FPT", {"symbol": "FPT", "kind": "general", "fetched_at": "t", "source": "vndirect:finfo", "names": {},
                                             "quarters": {"2026-09-30": {"CURRENT_RATIO_AQ": "0.9", "DEBT_EBITDA": "-2"}, "2026-06-30": {}}})
    StatementStore(tmp_path / "statements").save({"symbol": "FPT", "fetched_at": "t", "source": "vndirect:finfo", "years": {}, "quarters": {
        "2026-Q3": {"current_assets": "300", "inventory": "200", "current_liabilities": "400", "cash": "40"}}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/FPT").json()
    by = {m["code"]: m for m in body["metrics"]}
    codes = list(by)
    assert codes.index("APP_QUICK_RATIO") == codes.index("CURRENT_RATIO_AQ") + 1 == codes.index("APP_CASH_RATIO") - 1
    assert by["APP_CASH_RATIO"]["values"] == [None, "0.10"] and by["APP_CASH_RATIO"]["group"] == "Khả năng thanh toán"
    assert "benchmark" not in by["APP_CASH_RATIO"]  # bài Bộ chỉ số thanh khoản: shown without a mark (owner, 22/12/2026)
    assert by["APP_QUICK_RATIO"]["values"] == [None, "0.25"] and by["APP_QUICK_RATIO"]["format"] == "times"
    assert {k: by["CURRENT_RATIO_AQ"]["benchmark"][k] for k in ("side", "value", "text", "upper")} == {
        "side": "min", "value": "1", "text": "thanh toán hiện thời từ 1 lần", "upper": "4"}
    assert by["DEBT_EBITDA"]["benchmark"]["side"] == "max" and "benchmark" not in by["ROAE_TR_AVG4Q"]
    assert "An toàn tối thiểu" not in body["benchmark_note"] and "Quy ước an toàn tối thiểu" in body["benchmark_note"]


def test_statements_of_a_general_company_carry_the_outside_sales_and_eps_flags(tmp_path):
    from investment_agent.market.fundamentals import FundamentalsStore
    from investment_agent.market.statements import StatementStore
    (tmp_path / "market-symbols.txt").write_text("KKK\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "x", "source": "t", "level": 2, "sectors": {"KKK": "Bất động sản"}}), encoding="utf-8")
    quarters = {q: {"pbt": "100", "fin_income": "60", "other_profit": "0", "revenue": "10"} for q in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")}
    StatementStore(tmp_path / "statements").save({"symbol": "KKK", "fetched_at": "2026-11-25T00:00:00+00:00", "source": "vndirect:finfo",
                                                   "lines_version": 14, "quarters": quarters, "years": {}})
    FundamentalsStore(tmp_path / "fundamentals").save({"symbol": "KKK", "fetched_at": "x", "source": "vndirect",
                                                       "years": {"2023": {"npat": "715", "eps": "840"}, "2024": {"npat": "810", "eps": "80"}}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/statements/KKK").json()
    assert body["flags"]["outside_sales"]["quy_gan_nhat"] == {"ty_le": "0.6", "vuot_nguong": True, "ky": "2026-Q3"}
    assert body["flags"]["outside_sales"]["bon_quy"]["vuot_nguong"] is True
    assert [r["nam"] for r in body["flags"]["eps"]] == ["2024"]


def test_a_general_companys_ratios_carry_its_sector_medians_for_the_same_quarter(tmp_path):
    from investment_agent.market.general_ratios import GeneralRatioStore
    (tmp_path / "market-symbols.txt").write_text("KKK\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "x", "source": "t", "level": 2, "sectors": {"KKK": "Bất động sản"}}), encoding="utf-8")
    (tmp_path / "hose-listing.json").write_text(json.dumps({"at": "t", "listing": {"symbols": ["KKK", "PPA", "PPB", "PPC"],
        "icb_codes": {"KKK": "8600", "PPA": "8600", "PPB": "8600", "PPC": "8600"}, "icb_names": {"8600": "Bất động sản"}}}), encoding="utf-8")
    for sym, roe in (("KKK", "0.08"), ("PPA", "0.05"), ("PPB", "0.10"), ("PPC", "0.20")):
        GeneralRatioStore(tmp_path).save(sym, {"symbol": sym, "kind": "general", "fetched_at": "2026-11-26T13:00:00+00:00", "source": "vndirect:finfo",
                                               "names": {}, "quarters": {"2026-09-30": {"ROAE_TR_AVG4Q": roe}}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/KKK").json()
    sector = body["sector"]
    assert sector["name"] == "Bất động sản" and sector["quarter"] == "2026-09-30" and sector["peers"] == 3
    assert sector["medians"]["ROAE_TR_AVG4Q"] == "0.1" and sector["counts"]["ROAE_TR_AVG4Q"] == 3
    assert sector["medians"]["DSO_TR_AVG5Q"] is None and set(sector["medians"]) == {m["code"] for m in body["metrics"]}


def test_statements_carry_the_tickers_own_pe_and_pb_history(tmp_path):
    from investment_agent.market.statements import StatementStore
    (tmp_path / "market-symbols.txt").write_text("KKK\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "x", "source": "t", "level": 2, "sectors": {"KKK": "Bất động sản"}}), encoding="utf-8")
    StatementStore(tmp_path / "statements").save({"symbol": "KKK", "fetched_at": "x", "source": "vndirect:finfo", "lines_version": 14,
                                                   "quarters": {"2026-Q2": {"revenue": "10"}}, "years": {}})
    q = {k: {"npat_parent": "25", "equity_parent": "1000", "shares": "10"} for k in ("2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2")}
    (tmp_path / "index-history").mkdir()
    (tmp_path / "index-history" / "KKK.json").write_text(json.dumps({"symbol": "KKK", "fetched_at": "x", "source": "vndirect:finfo", "quarters": q,
        "closes": [["2026-06-30", "0.1"], ["2026-07-31", "0.2"], ["2026-08-31", "0.3"]]}), encoding="utf-8")
    c, clock = _app(tmp_path)
    own = call(c, clock, "GET", "/internal/fairvalue/statements/KKK").json()["own_history"]
    assert own["date"] == "2026-08-31"
    assert own["pe"] == {"now": "30", "median_3y": "20", "median_5y": "20", "lower_3y": "2/3"}
    assert own["pb"] == {"now": "3", "median_3y": "2", "median_5y": "2", "lower_3y": "2/3"}


def _banks(tmp_path, npls):
    from investment_agent.market.financial_ratios import FinancialRatioStore
    (tmp_path / "market-symbols.txt").write_text("VCB\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "x", "source": "t", "level": 2, "sectors": {"VCB": "Ngân hàng"}}), encoding="utf-8")
    (tmp_path / "hose-listing.json").write_text(json.dumps({"at": "t", "listing": {"symbols": list(npls), "icb_codes": {s: "8300" for s in npls},
                                                                                  "icb_names": {"8300": "Ngân hàng"}}}), encoding="utf-8")
    for sym, npl in npls.items():
        FinancialRatioStore(tmp_path / "financial-ratios").save({"symbol": sym, "kind": "bank", "fetched_at": "2026-11-27T01:00:00+00:00",
                                                                 "source": "vndirect:finfo", "quarters": {"2026-09-30": {"BAD_LOANS_RATIO_AQ": npl}}})


def test_a_banks_ratios_carry_the_median_of_the_other_hose_banks(tmp_path):
    _banks(tmp_path, {"VCB": "0.02", "ACB": "0.01", "BID": "0.03", "CTG": "0.05"})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/VCB").json()
    sector = body["sector"]
    assert sector["name"] == "Ngân hàng" and sector["quarter"] == "2026-09-30" and sector["peers"] == 3
    assert sector["medians"]["BAD_LOANS_RATIO_AQ"] == "0.03" and sector["counts"]["BAD_LOANS_RATIO_AQ"] == 3
    assert set(sector["medians"]) == {m["code"] for m in body["metrics"]}  # CASA, nhóm 2 included, with no median
    assert sector["medians"]["CASA"] is None and sector["medians"]["GROUP2_RATIO"] is None


def test_a_bank_with_too_few_others_reporting_gets_a_column_of_blanks(tmp_path):
    # as the 26/11/2026 spec says for general companies: under 3 peers the median is "—", the column stays
    _banks(tmp_path, {"VCB": "0.02", "ACB": "0.01"})
    c, clock = _app(tmp_path)
    sector = call(c, clock, "GET", "/internal/fairvalue/ratios/VCB").json()["sector"]
    assert sector["name"] == "Ngân hàng" and sector["peers"] == 1 and set(sector["medians"].values()) == {None}


def test_a_bank_without_a_listed_sector_gets_no_column(tmp_path):
    _banks(tmp_path, {"VCB": "0.02", "ACB": "0.01"})
    (tmp_path / "hose-listing.json").unlink()
    c, clock = _app(tmp_path)
    assert call(c, clock, "GET", "/internal/fairvalue/ratios/VCB").json()["sector"] is None


def test_a_securities_firms_ratios_carry_the_median_of_the_other_investment_services_firms(tmp_path):
    from investment_agent.market.financial_ratios import FinancialRatioStore
    roe = {"SSI": "0.12", "VND": "0.08", "VCI": "0.10", "HCM": "0.20"}
    (tmp_path / "market-symbols.txt").write_text("SSI\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "x", "source": "t", "level": 2, "sectors": {"SSI": "Dịch vụ tài chính"}}), encoding="utf-8")
    (tmp_path / "hose-listing.json").write_text(json.dumps({"at": "t", "listing": {"symbols": list(roe), "icb_codes": {s: "8700" for s in roe},
        "icb_names": {"8700": "Dịch vụ tài chính"}, "icb4_codes": {s: "8777" for s in roe}}}), encoding="utf-8")
    for sym, v in roe.items():
        FinancialRatioStore(tmp_path / "financial-ratios").save({"symbol": sym, "kind": "securities", "fetched_at": "2026-11-27T01:00:00+00:00",
                                                                 "source": "vndirect:finfo", "quarters": {"2026-09-30": {"ROAE_TR_AVG4Q": v}}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/SSI").json()
    sector = body["sector"]
    assert sector["name"] == "Dịch vụ đầu tư (chứng khoán)" and sector["peers"] == 3 and sector["medians"]["ROAE_TR_AVG4Q"] == "0.1"
    assert sector["level"] == 4
    assert set(sector["medians"]) == {m["code"] for m in body["metrics"]}


def test_an_insurers_ratios_carry_the_median_of_the_other_hose_insurers(tmp_path):
    from investment_agent.market.financial_ratios import FinancialRatioStore
    cr = {"BMI": "0.95", "BVH": "1.02", "MIG": "0.98", "PGI": "0.90"}
    (tmp_path / "market-symbols.txt").write_text("BMI\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "x", "source": "t", "level": 2, "sectors": {"BMI": "Bảo hiểm"}}), encoding="utf-8")
    (tmp_path / "hose-listing.json").write_text(json.dumps({"at": "t", "listing": {"symbols": list(cr), "icb_codes": {s: "8500" for s in cr},
                                                                                  "icb_names": {"8500": "Bảo hiểm"}}}), encoding="utf-8")
    for sym, v in cr.items():
        FinancialRatioStore(tmp_path / "financial-ratios").save({"symbol": sym, "kind": "insurance", "fetched_at": "2026-11-27T01:00:00+00:00",
                                                                 "source": "vndirect:finfo", "quarters": {"2026-09-30": {"COMBINED_RATIO_TR": v}}})
    c, clock = _app(tmp_path)
    sector = call(c, clock, "GET", "/internal/fairvalue/ratios/BMI").json()["sector"]
    assert sector["name"] == "Bảo hiểm" and sector["peers"] == 3 and sector["medians"]["COMBINED_RATIO_TR"] == "0.98"
    assert sector["level"] == 2


def test_a_banks_sector_carries_each_quarters_median_in_the_order_of_its_quarters(tmp_path):
    from investment_agent.market.financial_ratios import FinancialRatioStore
    _banks(tmp_path, {"VCB": "0.02", "ACB": "0.01", "BID": "0.03", "CTG": "0.05"})
    store = FinancialRatioStore(tmp_path / "financial-ratios")
    for sym in ("VCB", "ACB", "BID", "CTG"):
        rec = store.read(sym)
        rec["quarters"]["2026-06-30"] = {"BAD_LOANS_RATIO_AQ": "0.04"}
        store.save(rec)
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/VCB").json()
    assert [q["date"] for q in body["quarters"]] == ["2026-06-30", "2026-09-30"]
    assert body["sector"]["history"]["BAD_LOANS_RATIO_AQ"] == ["0.04", "0.03"]


def test_the_yearly_table_takes_the_lease_payments_entered_in_the_commitment_book(tmp_path):
    """Vay nếu tính cả tiền thuê (owner, 29/11/2026): the book's lease total reaches the yearly Bảng số tài chính."""
    from investment_agent.market.statements import StatementStore
    (tmp_path / "market-symbols.txt").write_text("VIC" + chr(10), encoding="utf-8")
    StatementStore(tmp_path / "statements").save({"symbol": "VIC", "fetched_at": "2026-11-07T00:00:00+00:00", "source": "vndirect:finfo", "quarters": {},
                                                  "years": {"2021": {"revenue": "125306000000000", "equity": "100000000000000",
                                                                     "st_debt": "50000000000000", "lt_debt": "80000000000000"}},
                                                  "quarters_conflicts": [], "years_conflicts": [], "year_end_close": {}})
    clock = Clock()
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock, personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()),
                     market=SyntheticMarket(prices={}), data_dir=tmp_path)
    client = TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
    assert "lease_pay" not in [r["key"] for r in call(client, clock, "GET", "/internal/fairvalue/statements/VIC").json()["years"]["rows"]]
    call(client, clock, "PUT", "/internal/commitment-book/VIC/2021", {"source": "BCTC 2021, TM 39", "fields": {"lease_pay_total": "19944"},
                                                                      "contingent": [], "expected_version": 0, "request_id": "lb1"})
    rows = {r["key"]: r["values"] for r in call(client, clock, "GET", "/internal/fairvalue/statements/VIC").json()["years"]["rows"]}
    assert rows["debt_to_equity"] == ["1.30"] and rows["lease_pay"] == ["19944000000000"] and rows["lease_debt_to_equity"] == ["1.50"]


def test_each_board_row_carries_its_own_pe_and_pb_against_five_years_like_the_indices_owner_11_12_2026(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("KKK\nNNN\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "x", "source": "t", "level": 2, "sectors": {"KKK": "Bất động sản"}}), encoding="utf-8")
    q = {k: {"npat_parent": "25", "equity_parent": "1000", "shares": "10"} for k in ("2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1", "2026-Q2")}
    (tmp_path / "index-history").mkdir()
    path = tmp_path / "index-history" / "KKK.json"
    path.write_text(json.dumps({"symbol": "KKK", "fetched_at": "x", "source": "vndirect:finfo", "quarters": q,
                                "closes": [["2026-06-30", "0.1"], ["2026-07-31", "0.2"], ["2026-08-31", "0.3"]]}), encoding="utf-8")
    c, clock = _app(tmp_path)
    rows = {r["symbol"]: r for r in call(c, clock, "GET", "/internal/fairvalue").json()["rows"]}
    own = rows["KKK"]["own_history"]
    assert own["date"] == "2026-08-31" and own["pe"]["now"] == "30" and own["pe"]["median_5y"] == "20" and own["pb"]["median_5y"] == "2"
    assert rows["NNN"]["own_history"] is None  # no long history: nothing to set the price against
    # a new reading of the history file is used on the next load (the board keeps each reading until its files change)
    path.write_text(json.dumps({"symbol": "KKK", "fetched_at": "y", "source": "vndirect:finfo", "quarters": q,
                                "closes": [["2026-06-30", "0.1"], ["2026-07-31", "0.2"], ["2026-08-31", "0.3"], ["2026-09-30", "0.5"]]}), encoding="utf-8")
    import os
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 1_000_000_000))
    again = {r["symbol"]: r for r in call(c, clock, "GET", "/internal/fairvalue").json()["rows"]}
    assert again["KKK"]["own_history"]["date"] == "2026-09-30" and again["KKK"]["own_history"]["pe"]["now"] == "50"


def test_a_general_companys_bcg_cell_carries_whether_its_cash_flows_fit_owner_15_12_2026(tmp_path):
    """Dòng tiền khớp ô BCG (CGBA buổi 4): the four quarters to the BCG quarter from the ticker's statements, under the cell on Định giá."""
    from investment_agent.market.general_ratios import GeneralRatioStore
    from investment_agent.market.statements import StatementStore
    (tmp_path / "market-symbols.txt").write_text("KKK\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"as_of": "x", "source": "t", "level": 2, "sectors": {"KKK": "Bất động sản"}}), encoding="utf-8")
    (tmp_path / "hose-listing.json").write_text(json.dumps({"at": "t", "listing": {"symbols": ["KKK", "PPA", "PPB", "PPC"],
        "icb_codes": {"KKK": "8600", "PPA": "8600", "PPB": "8600", "PPC": "8600"}, "icb_names": {"8600": "Bất động sản"}}}), encoding="utf-8")
    for sym, now, then in (("KKK", "300", "200"), ("PPA", "100", "100"), ("PPB", "200", "100"), ("PPC", "100", "100")):
        GeneralRatioStore(tmp_path).save(sym, {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo", "names": {},
                                               "quarters": {"2026-09-30": {"NET_SALES_TR": now, "ROAE_TR_AVG4Q": "0.1"}, "2025-09-30": {"NET_SALES_TR": then}}})
    quarters = {q: {"capex": "-10", "depreciation": "30"} for q in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")}
    StatementStore(tmp_path / "statements").save({"symbol": "KKK", "fetched_at": "t", "source": "vndirect:finfo", "lines_version": 14,
                                                   "quarters": quarters, "years": {}})
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/ratios/KKK").json()
    bcg = body["sector"]["share"]["bcg"]
    assert bcg["o"] == "Ngôi sao" and bcg["dong_tien"]["khop"] is False and bcg["dong_tien"]["canh_bao"] is True
    assert bcg["dong_tien"]["cau"].startswith("Ngôi sao mà không đầu tư mở rộng")
    assert body["sector"]["capital"]["ly_do"] == "KKK chưa có vay ÷ vốn chủ quý 30/09/2026"  # Cấu trúc vốn tối ưu rides along


def test_a_tickers_capm_view_carries_its_wacc_from_the_quarterly_statements_owner_16_12_2026(tmp_path):
    from investment_agent.market.beta import BetaStore
    from investment_agent.market.leading import MacroStore
    from investment_agent.market.statements import StatementStore
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    MacroStore(tmp_path).upsert("vn10y", [(date(2026, 10, 30), "4.49")], entry="auto")
    # market cap equal to book equity: the 50/50 weights stand (E at market value since 18/12/2026)
    BetaStore(tmp_path).save({"values": {"FPT": {"beta": "1", "date": "2026-10-30"}}, "market_caps": {"FPT": {"value": str(1000 * 10 ** 9), "date": "2026-10-30"}}})
    bn = lambda n: str(n * 10 ** 9)
    quarters = {"2025-Q3": {"st_debt": bn(1000), "equity": bn(900)}, "2025-Q4": {"interest": bn(25)}, "2026-Q1": {"interest": bn(25)},
                "2026-Q2": {"interest": bn(25)}, "2026-Q3": {"st_debt": bn(1000), "equity": bn(1000), "interest": bn(25)}}
    StatementStore(tmp_path / "statements").save({"symbol": "FPT", "quarters": quarters})
    c, clock = _app(tmp_path)
    call(c, clock, "PUT", "/internal/fairvalue/capm", {"erp": "7.8", "expected_version": 0, "request_id": "w1"})
    from investment_agent.market.general_ratios import GeneralRatioStore
    GeneralRatioStore(tmp_path).save("FPT", {"quarters": {"2026-09-30": {"ROIC_TR_AVG4Q": "0.0912"}}})
    body = call(c, clock, "GET", "/internal/fairvalue/capm/FPT").json()
    w = body["wacc"]
    assert body["roic_wacc"]["roic"] == "0.0912" and body["roic_wacc"]["huy_gia_tri"] is True and body["roic_wacc"]["chenh_lech"] == "-0.0103"
    assert body["dcf"]["reason"] == "Cần FCFF của 3 năm gần nhất: mới có báo cáo của 0 năm"  # DCF ngược rides along (16/12/2026)
    # Ke 4,49% + 1 × 7,8% = 12,29%; Kd 100 ÷ 1.000 = 10%; 0,5 × 10% × 0,8 + 0,5 × 12,29% = 10,145%
    assert w["kd"] == "0.1" and w["ty_le_no"] == "0.5" and w["ke"] == "0.1229" and w["wacc"] == "0.1015" and w["quy"] == "2026-Q3"


def test_capm_ticker_carries_beta_over_several_windows_from_the_stored_closes(tmp_path):
    from datetime import timedelta
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    days = [datetime(2026, 1, 1) + timedelta(days=i) for i in range(120)]
    index = [1000 * (1 + 0.01 * ((i % 3) - 1)) + i for i in range(120)]
    store = SeriesStore(tmp_path / "trend-sources")
    store.upsert("VNINDEX-1d", [(d, str(v)) for d, v in zip(days, index)])
    store.upsert("FPT-1d", [(d, str(v / 10)) for d, v in zip(days, index)])
    c, clock = _app(tmp_path)
    body = call(c, clock, "GET", "/internal/fairvalue/capm/FPT").json()["beta_khung"]
    rows = {k["phien"]: k for k in body["khung"]}
    assert rows[100]["beta"] == "1.0000" and rows[100]["r2"] == "1.0000"
    assert rows[250]["ly_do"] == "Chưa đủ 250 phiên chung với VN-Index (có 119)"
    assert body["vn30"]["ly_do"] == "Chưa có chuỗi giá VN30" and body["den_ngay"] == "2026-04-30"


def test_capm_ticker_flags_a_beta_on_thin_trading(tmp_path):
    from datetime import timedelta
    from investment_agent.market.prices import PriceBar, PriceStore
    (tmp_path / "market-symbols.txt").write_text("FPT\n", encoding="utf-8")
    c, clock = _app(tmp_path)
    assert call(c, clock, "GET", "/internal/fairvalue/capm/FPT").json()["thanh_khoan"]["ly_do"] == "Chưa có khối lượng khớp của mã"
    bar = lambda i: PriceBar(entity_id="FPT", session_date=date(2026, 12, 1) + timedelta(days=i), open="1", high="1", low="1", close="1",  # noqa: E731
                             volume=80_000, currency="VND", source_id="t", observed_at=datetime(2026, 12, 19, tzinfo=timezone.utc),
                             provenance_mode="latest_restated", price_basis="adjusted")
    PriceStore(tmp_path).write_revision("FPT", "r1", [bar(i) for i in range(20)])
    body = call(c, clock, "GET", "/internal/fairvalue/capm/FPT").json()["thanh_khoan"]
    assert body["kem_tin_cay"] is True and body["khop_binh_quan"] == 80000 and body["so_phien"] == 20
    assert body["dlom"] == "0.01" and "ke_dlom" in body  # Ke + 1 điểm % (owner 19/12/2026); no Ke here, so none
    assert call(c, clock, "GET", "/internal/fairvalue/capm/FPT").json()["beta_khung"]["beta_am"] == []


def test_sml_board_places_each_watched_ticker_against_the_capm_line(tmp_path):
    from datetime import timedelta
    from investment_agent.market.leading import MacroStore
    (tmp_path / "market-symbols.txt").write_text("FPT\nVCB\n", encoding="utf-8")
    c, clock = _app(tmp_path)
    assert call(c, clock, "GET", "/internal/fairvalue/sml").json()["ly_do"] == "Chưa có lợi suất trái phiếu Chính phủ 10 năm"
    MacroStore(tmp_path).upsert("vn10y", [(date(2026, 10, 30), "4.00")], entry="auto")
    days = [datetime(2025, 9, 1) + timedelta(days=i) for i in range(300)]
    index = [1000 * (1 + 0.01 * ((i % 3) - 1)) + i for i in range(300)]
    store = SeriesStore(tmp_path / "trend-sources")
    store.upsert("VNINDEX-1d", [(d, str(v)) for d, v in zip(days, index)])
    store.upsert("FPT-1d", [(d, str(v / 10)) for d, v in zip(days, index)])
    body = call(c, clock, "GET", "/internal/fairvalue/sml").json()
    assert body["ly_do"] is None and body["rf"] == {"value": "0.0400", "date": "2026-10-30"}
    rows = {r["symbol"]: r for r in body["rows"]}
    assert set(rows) == {"FPT", "VCB"} and rows["FPT"]["beta"] == "1.0000" and rows["FPT"]["alpha"] == "0.0000"
    assert rows["VCB"]["ly_do"] == "Chưa có chuỗi giá ngày của mã"
    assert rows["FPT"]["held"] is False and rows["VCB"]["held"] is False  # Lọc mã đang nắm (19/12/2026): the ledger is empty here
    assert rows["FPT"]["nganh"] is None  # no sector file yet
    import json as _json
    (tmp_path / "industries.json").write_text(_json.dumps({"as_of": "2026-12-19", "source": "VNDirect", "level": 2,
                                                           "sectors": {"FPT": "Công nghệ Thông tin", "VCB": "Ngân hàng"}}), encoding="utf-8")
    rows = {r["symbol"]: r for r in call(c, clock, "GET", "/internal/fairvalue/sml").json()["rows"]}
    assert rows["FPT"]["nganh"] == "Công nghệ Thông tin" and rows["VCB"]["nganh"] == "Ngân hàng"  # Lọc theo ngành (19/12/2026)
