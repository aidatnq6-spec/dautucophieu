import json
from datetime import date

import pytest

from investment_agent.market.leading import (
    MacroError, MacroStore, evaluate, fetch_auto, load_indicators, macro_rows, parse_fred_csv, parse_stockbiz_series, parse_te_pmi, parse_topi_fx, parse_topi_rate, parse_vcb_xml,
)

FRED_CPI = "observation_date,CPIAUCSL\n2025-08-01,322.0\n2025-09-01,324.0\n2026-08-01,333.5\n2026-09-01,336.298\n"
FRED_10Y = "observation_date,DGS10\n2026-10-21,4.91\n2026-10-22,.\n2026-10-23,4.96\n"
# Shapes of the two Topi pages as served on 2026-10-25 (tags trimmed); values are those pages' figures.
TOPI_FX = ('<html><script>var x = "Tự do 1 2";</script><div>Tự do 26.080đ SBV 26.858đ</div><table><tr><th>Loại vàng</th><th>Mua (USD/VND)</th>'
           '<th>Bán (USD/VND)</th></tr><tr><td>Tự do</td><td>26.000</td><td>26.080</td></tr><tr><td>SBV</td><td>24.396</td><td>26.858</td></tr>'
           '<tr><td>NHTM</td><td>25.610</td><td>26.020</td></tr></table></html>')
TOPI_RATE = ('<html><div>NHTM Nhà nước 5.4% NHTM Khác 5.63%</div><table><tr><th>Kỳ hạn</th><th>NHTM Nhà nước</th><th>NHTM Lớn</th><th>NHTM Khác</th></tr>'
             '<tr><td>1 tháng</td><td>2.22%</td><td>4.03%</td><td>4.16%</td></tr>'
             '<tr><td>12 tháng</td><td>5.4%</td><td>5.81%</td><td>5.63%</td></tr></table></html>')
VCB = ('<ExrateList><DateTime>10/25/2026 9:30:00 PM</DateTime>'
       '<Exrate CurrencyCode="EUR" Buy="1" Transfer="1" Sell="2" />'
       '<Exrate CurrencyCode="USD" CurrencyName="US DOLLAR" Buy="25,610.00" Transfer="25,640.00" Sell="26,020.00" /></ExrateList>')


def test_stockbiz_series_uses_period_dates_and_converts_m2_to_billion_vnd():
    m2 = "Recent readings 7/2026 | 20.456 nghìn tỷ đồng 6/2026 | 20.415 nghìn tỷ đồng Source: State Bank of Vietnam"
    rate = "Recent readings 10/23/2026 | 4.49% 10/22/2026 | 4.48% Source: Hanoi Stock Exchange"
    assert parse_stockbiz_series(m2, monthly=True, scale="1000") == [(date(2026, 6, 30), "20415000"), (date(2026, 7, 31), "20456000")]
    assert parse_stockbiz_series(rate) == [(date(2026, 10, 22), "4.48"), (date(2026, 10, 23), "4.49")]


def test_pmi_aggregator_requires_value_and_named_publication_month():
    assert parse_te_pmi("Vietnam Manufacturing PMI decreased to 51.9 points in September.", year=2026) == [(date(2026, 9, 30), "51.9")]
    with pytest.raises(MacroError):
        parse_te_pmi("Manufacturing PMI data is coming soon", year=2026)


def test_indicators_config_lists_auto_and_manual_rows():
    ind = load_indicators()
    assert len(ind) == 42 and {i["id"] for i in ind if i["source"]["kind"] != "manual"} == {
        "dxy", "xau_usd", "sjc_gap_pct", "vn_ron95_price", "vn_diesel_price", "wti", "brent", "us_cpi_yoy", "us_core_cpi_yoy", "usd_vnd_vcb", "usd_vnd_central", "fed_effr", "sofr", "vn_interbank_1w", "vn_interbank_1m",
        "vn_trade_balance", "vn_trade_balance_ytd", "vn_fdi_disbursed", "vn_fdi_disbursed_yoy", "vn_retail_yoy", "vn_retail_real_ytd", "vn_retail_real_ytd_prior", "vn_unemployment", "vn_public_invest_yoy", "us10y", "usd_vnd_free", "usd_vnd_sbv", "deposit_12m",
        "foreign_net", "vnindex_value", "m2_vn", "vn_credit_ytd", "vn_cash_m2", "vn10y", "vn_interbank_on", "vn_pmi", "vn_cpi_yoy", "vn_cpi_avg_ytd", "vn_core_cpi_avg_ytd", "us10y_real", "vn_real_deposit"}  # us_pmi: manual since 26/10/2026 (sources block bots)


def test_fred_csv_skips_missing_values_and_cpi_becomes_year_on_year():
    assert parse_fred_csv(FRED_10Y) == [(date(2026, 10, 21), "4.91"), (date(2026, 10, 23), "4.96")]
    assert parse_fred_csv(FRED_CPI, transform="yoy") == [(date(2026, 8, 1), "3.57"), (date(2026, 9, 1), "3.80")]


def test_vcb_xml_gives_the_usd_sell_rate_and_publication_date():
    assert parse_vcb_xml(VCB, currency="USD", field="Sell") == (date(2026, 10, 25), "26020")
    with pytest.raises(MacroError):
        parse_vcb_xml("<html>maintenance</html>", currency="USD", field="Sell")


@pytest.mark.parametrize("rule, values, expected", [
    ("up", ["101.2", "101.8"], ("Tăng", "Xấu")), ("up", ["101.8", "101.2"], ("Giảm", "Tốt")), ("up", ["5", "5"], ("Đi ngang", "Trung tính")),
    ("down", ["19000000", "19974984"], ("Tăng", "Tốt")), ("sign", ["-100", "-535"], ("Giảm", "Xấu")), ("sign", ["-535", "120"], ("Tăng", "Tốt")),
    ("pmi", ["55.1", "55.9"], ("Tăng", "Tốt")), ("pmi", ["52.4", "51.9"], ("Giảm", "Xấu")), ("pmi", ["48.0", "49.0"], ("Tăng", "Xấu")),
    ("up", ["4.96"], (None, None)),
])
def test_trend_and_assessment_follow_the_owner_rules(rule, values, expected):
    assert evaluate(rule, values) == expected


def test_store_upserts_by_date_and_keeps_history(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("us10y", [(date(2026, 10, 21), "4.91"), (date(2026, 10, 23), "4.96")], entry="auto")
    store.upsert("us10y", [(date(2026, 10, 23), "4.97")], entry="auto")  # same date: the newer value replaces it
    assert [(o["date"], o["value"]) for o in store.read("us10y")] == [("2026-10-21", "4.91"), ("2026-10-23", "4.97")]
    assert json.loads((tmp_path / "macro" / "us10y.json").read_text(encoding="utf-8"))["indicator"] == "us10y"


def test_fetch_auto_uses_each_source_and_reports_failures_per_indicator(tmp_path):
    pages = {"https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10": FRED_10Y,
             "https://portal.vietcombank.com.vn/Usercontrols/TVPortal.TyGia/pXML.aspx": VCB}

    def get(url):
        if url not in pages:
            raise OSError("offline")
        return pages[url]
    store = MacroStore(tmp_path)
    result = fetch_auto(load_indicators(), store, get=get)
    assert result["us10y"] == "ok" and result["usd_vnd_vcb"] == "ok" and result["wti"] == "error:OSError"
    assert store.read("usd_vnd_vcb")[-1]["value"] == "26020"


def test_rows_show_value_trend_assessment_age_and_entry_kind(tmp_path):
    store = MacroStore(tmp_path)
    store.upsert("us10y", [(date(2026, 10, 21), "4.91"), (date(2026, 10, 23), "4.96")], entry="auto")
    store.upsert("vn_pmi", [(date(2026, 9, 1), "52.4"), (date(2026, 10, 1), "51.9")], entry="manual", source_url="https://example.vn/pmi")
    rows = {r["id"]: r for r in macro_rows(load_indicators(), store, today=date(2026, 10, 25))}
    assert {k: rows["us10y"][k] for k in ("value", "date", "previous", "trend", "assessment", "stale", "auto")} == {
        "value": "4.96", "date": "2026-10-23", "previous": "4.91", "trend": "Tăng", "assessment": "Xấu", "stale": False, "auto": True}
    assert rows["vn_pmi"]["trend"] == "Giảm" and rows["vn_pmi"]["assessment"] == "Xấu" and rows["vn_pmi"]["source_url"] == "https://example.vn/pmi"
    assert rows["m2_vn"]["value"] is None and rows["m2_vn"]["auto"] is True
    old = {r["id"]: r for r in macro_rows(load_indicators(), store, today=date(2026, 11, 20))}
    assert old["us10y"]["stale"] is True


def test_cli_macro_sync_writes_automatic_indicators(tmp_path, capsys):
    from investment_agent.cli import macro_sync
    assert macro_sync(tmp_path, get=lambda url: FRED_10Y if "DGS10" in url else (_ for _ in ()).throw(OSError("offline"))) == 1
    assert MacroStore(tmp_path).read("us10y")[-1]["value"] == "4.96"
    out = capsys.readouterr().out
    assert '"us10y": "ok"' in out and '"omo": "error:OSError"' in out  # the open-market page is read on every run too
    import json
    last = json.loads((tmp_path / "macro" / "_last_run.json").read_text(encoding="utf-8"))  # for Nhắc lỗi nguồn: every source of the run
    assert last["results"]["us10y"] == "ok" and last["results"]["omo"] == "error:OSError" and last["at"]
    assert "central_baseline" in last["results"]  # the start-of-year central rate is looked up in every run until found


def test_cli_macro_sync_records_the_status_of_every_series_it_reads(tmp_path):
    # 12/12/2026: commodities, US indices and the chain series were read beside the indicators but their status was never kept,
    # so danh_sach_vi_mo showed them with none
    from investment_agent.cli import macro_sync
    macro_sync(tmp_path, get=lambda url: FRED_10Y if "DGS10" in url else (_ for _ in ()).throw(OSError("offline")), sleep=lambda s: None)
    import json
    ran = json.loads((tmp_path / "macro" / "_last_run.json").read_text(encoding="utf-8"))["results"]
    statuses = MacroStore(tmp_path).statuses()
    series = {k for k in ran if k not in ("omo", "fiscal", "policy_rates", "quarterly", "bop", "central_baseline")}
    assert {"us_sp500", "factor_oil", "crack_321_us", "wb_vn_iip"} <= series
    assert {k: statuses.get(k, {}).get("status") for k in series} == {k: ran[k] for k in series}


def test_cli_macro_sync_does_not_count_a_hand_entered_indicator_as_failed(tmp_path, capsys):
    from investment_agent.cli import macro_sync
    ind = [{"id": "us_pmi", "label": "PMI", "unit": "điểm", "rule": "pmi", "max_age_days": 35, "source": {"kind": "manual"}, "url": "https://x"}]
    assert macro_sync(tmp_path, get=lambda url: "", sleep=lambda s: None, indicators=ind, extras=False) == 0
    import json
    out = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert out["results"]["us_pmi"] == "manual" and out["late"] == [] and out["stale"] == []


def test_backup_includes_macro_observations(tmp_path):
    from datetime import datetime, timezone
    from investment_agent.operations.backup import create_backup
    MacroStore(tmp_path / "data").upsert("vn_pmi", [(date(2026, 10, 1), "51.9")], entry="manual")
    manifest = create_backup(tmp_path / "data", tmp_path / "backups", personal_export=None, now=datetime(2026, 10, 25, tzinfo=timezone.utc), kind="manual")
    assert "data/macro/vn_pmi.json" in [f["path"] for f in manifest.files]



def test_topi_pages_give_the_sell_rates_and_the_deposit_rate_by_column():
    assert parse_topi_fx(TOPI_FX, row="Tự do") == "26080" and parse_topi_fx(TOPI_FX, row="SBV") == "26858"
    assert parse_topi_rate(TOPI_RATE, term="12 tháng", column="NHTM Khác") == "5.63"
    assert parse_topi_rate(TOPI_RATE, term="12 tháng", column="NHTM Lớn") == "5.81"
    for bad in ("<html>bảo trì</html>", TOPI_RATE.replace("NHTM Khác</th>", "Khác</th>")):
        with pytest.raises(MacroError):
            parse_topi_rate(bad, term="12 tháng", column="NHTM Khác")
    with pytest.raises(MacroError):
        parse_topi_fx("<html>bảo trì</html>", row="Tự do")


def test_topi_values_are_dated_on_the_fetch_day_and_failures_are_recorded(tmp_path):
    pages = {"https://online.topi.vn/market/ty-gia-usd-vnd": TOPI_FX}

    def get(url):
        if url not in pages:
            raise OSError("offline")
        return pages[url]
    store = MacroStore(tmp_path)
    fetch_auto(load_indicators(), store, get=get, today=date(2026, 10, 25))
    assert store.read("usd_vnd_free")[-1] == {**store.read("usd_vnd_free")[-1], "date": "2026-10-25", "value": "26080", "entry": "auto"}
    rows = {r["id"]: r for r in macro_rows(load_indicators(), store, today=date(2026, 10, 25))}
    assert rows["usd_vnd_free"]["source_error"] is None and rows["deposit_12m"]["source_error"] == "error:OSError"
    assert rows["deposit_12m"]["manual_allowed"] is True and rows["us10y"]["manual_allowed"] is False


# HOSE's foreign-trading report as served for 23/10/2026 (values in million đồng); weekends return no rows.
HOSE_2310 = json.dumps({"data": [
    {"trading_type_name": "Mua", "foreign_trading_value": "1,896,838.66", "market_value": "17,010,236.60", "percent": "11.15 %"},
    {"trading_type_name": "Bán", "foreign_trading_value": "2,374,562.09", "market_value": "", "percent": "13.96 %"},
    {"trading_type_name": "Mua - Bán", "foreign_trading_value": "-477,723.43", "market_value": "", "percent": ""}], "success": True, "message": None})
HOSE_EMPTY = json.dumps({"data": [], "success": True, "message": None})


def test_hose_report_gives_net_foreign_value_and_market_value_in_billions():
    from investment_agent.market.leading import parse_hose_foreign
    assert parse_hose_foreign(HOSE_2310) == {"net": "-477.72343", "market_value": "17010.2366"}
    assert parse_hose_foreign(HOSE_EMPTY) is None
    with pytest.raises(MacroError):
        parse_hose_foreign("<html>Request Rejected</html>")


def test_hose_indicators_collect_the_last_trading_days(tmp_path):
    seen = []

    def get(url):
        seen.append(url)
        if "api.hsx.vn" not in url:
            raise OSError("offline")
        return HOSE_2310 if "fromDate=2026-10-23&toDate=2026-10-23" in url or "fromDate=2026-10-22&toDate=2026-10-22" in url else HOSE_EMPTY
    store = MacroStore(tmp_path)
    result = fetch_auto(load_indicators(), store, get=get, today=date(2026, 10, 25))
    assert result["foreign_net"] == "ok" and result["vnindex_value"] == "ok"
    assert [(o["date"], o["value"]) for o in store.read("foreign_net")] == [("2026-10-22", "-477.72343"), ("2026-10-23", "-477.72343")]
    assert store.read("vnindex_value")[-1]["value"] == "17010.2366"
    assert len([u for u in seen if "api.hsx.vn" in u]) == 7  # one call per day, shared by both indicators


def test_reminders_name_manual_indicators_that_are_missing_or_overdue(tmp_path):
    from investment_agent.market.leading import macro_reminders
    store = MacroStore(tmp_path)
    store.upsert("vn_pmi", [(date(2026, 9, 20), "51.9")], entry="manual")   # 36 days old, monthly → overdue
    store.upsert("us_pmi", [(date(2026, 10, 1), "55.9")], entry="manual")   # 25 days old → fine
    store.upsert("vn10y", [(date(2026, 10, 25), "4.58")], entry="manual")   # fresh weekly value
    store.upsert("us10y", [(date(2026, 9, 1), "4.9")], entry="auto")       # automatic only: never a reminder
    got = macro_reminders(load_indicators(), store, today=date(2026, 10, 26))
    assert "PMI sản xuất Việt Nam đã 36 ngày chưa cập nhật" in got
    assert "Cung tiền M2 Việt Nam (tỷ đồng) chưa có số liệu" in got
    assert not any("PMI sản xuất Mỹ" in r or "10 năm của Việt Nam" in r or "Mỹ" in r and "Lợi suất" in r for r in got)


def test_monthly_and_weekly_update_rhythm_is_configured():
    ages = {i["id"]: i["max_age_days"] for i in load_indicators()}
    # M2 comes out two to three months after its month (owner raised 80 to 100 days, 21/11/2026)
    assert (ages["us_pmi"], ages["vn_pmi"], ages["m2_vn"], ages["vn10y"], ages["vn_interbank_on"]) == (35, 35, 100, 7, 7)


def news(title, published="2026-10-01T09:30:00+07:00"):
    return {"title": title, "url": "https://cafef.vn/x.chn", "source": "CafeF", "published": published}


def test_vietnam_pmi_is_read_from_news_headlines():
    from investment_agent.market.leading import parse_news_pmi
    items = [news("PMI ngành sản xuất Việt Nam tháng 9 đạt 51,9 điểm, cao nhất 6 tháng"),
             news("PMI tháng 8/2026 của Việt Nam giảm xuống 49,8 điểm", "2026-09-01T09:00:00+07:00"),
             news("PMI sản xuất Mỹ tháng 9 đạt 55,9 điểm"),               # another country
             news("PMI Trung Quốc tháng 9 tăng lên 50,3"),
             news("Chỉ số PMI của Việt Nam tiếp tục tăng"),                # no month or value
             news("PMI Việt Nam tháng 12 đạt 50,1 điểm", "2027-01-02T09:00:00+07:00")]
    assert parse_news_pmi(items) == [(date(2026, 8, 31), "49.8"), (date(2026, 9, 30), "51.9"), (date(2026, 12, 31), "50.1")]


def test_december_pmi_reported_in_january_is_dated_to_the_previous_year():
    from investment_agent.market.leading import parse_news_pmi
    assert parse_news_pmi([news("PMI Việt Nam tháng 12 ở mức 48,5 điểm", "2027-01-03T09:00:00+07:00")]) == [(date(2026, 12, 31), "48.5")]


def test_us_pmi_is_manual_and_vietnam_pmi_comes_from_the_news_feeds(tmp_path):
    rss = ('<rss><item><title>PMI ngành sản xuất Việt Nam tháng 9 đạt 51,9 điểm</title><link>https://cafef.vn/pmi.chn</link>'
           '<pubDate>Wed, 01 Oct 2026 09:30:00 +0700</pubDate></item></rss>')
    seen = []

    def get(url):
        seen.append(url)
        if url.endswith(".rss"):
            return rss
        raise OSError("offline")
    store = MacroStore(tmp_path)
    result = fetch_auto(load_indicators(), store, get=get, today=date(2026, 10, 2))
    assert result["vn_pmi"] == "ok" and store.read("vn_pmi")[-1]["value"] == "51.9" and store.read("vn_pmi")[-1]["date"] == "2026-09-30"
    assert result["us_pmi"] == "manual" and not any("tradingeconomics" in u for u in seen)  # nothing fetched, reported as hand-entered
    rows = {r["id"]: r for r in macro_rows(load_indicators(), store, today=date(2026, 10, 2))}
    assert rows["us_pmi"]["auto"] is False and rows["us_pmi"]["manual_allowed"] is True
    assert rows["vn_pmi"]["auto"] is True and rows["vn_pmi"]["manual_allowed"] is True


def test_no_pmi_headline_today_is_not_an_error(tmp_path):
    get = lambda url: "<rss></rss>" if url.endswith(".rss") else (_ for _ in ()).throw(OSError("offline"))
    result = fetch_auto(load_indicators(), MacroStore(tmp_path), get=get, today=date(2026, 10, 20))
    assert result["vn_pmi"] == "ok"  # nothing new to record; the overdue reminder covers a missed month


ECB = """<?xml version="1.0" encoding="UTF-8"?><gesmes:Envelope><Cube>
<Cube time="2026-10-23"><Cube currency="USD" rate="1.1623"/><Cube currency="JPY" rate="177.80"/><Cube currency="GBP" rate="0.87035"/>
<Cube currency="CAD" rate="1.6297"/><Cube currency="SEK" rate="10.9940"/><Cube currency="CHF" rate="0.9254"/></Cube>
<Cube time="2026-10-22"><Cube currency="USD" rate="1.1630"/><Cube currency="JPY" rate="177.40"/><Cube currency="GBP" rate="0.87100"/>
<Cube currency="CAD" rate="1.6310"/><Cube currency="SEK" rate="11.0010"/><Cube currency="CHF" rate="0.9260"/></Cube>
<Cube time="2026-10-21"><Cube currency="USD" rate="1.1650"/></Cube>
</Cube></gesmes:Envelope>"""


def test_dxy_is_computed_from_ecb_reference_rates_with_the_ice_formula():
    from investment_agent.market.leading import parse_ecb_dxy
    points = parse_ecb_dxy(ECB)
    assert [d for d, _ in points] == [date(2026, 10, 22), date(2026, 10, 23)]  # a day missing a currency is skipped
    # DXY = 50.14348112 × EURUSD^-0.576 × USDJPY^0.136 × GBPUSD^-0.119 × USDCAD^0.091 × USDSEK^0.042 × USDCHF^0.036
    eurusd, usdjpy, gbpusd = 1.1623, 177.80 / 1.1623, 1.1623 / 0.87035
    usdcad, usdsek, usdchf = 1.6297 / 1.1623, 10.9940 / 1.1623, 0.9254 / 1.1623
    expected = 50.14348112 * eurusd ** -0.576 * usdjpy ** 0.136 * gbpusd ** -0.119 * usdcad ** 0.091 * usdsek ** 0.042 * usdchf ** 0.036
    assert points[-1][1] == f"{expected:.2f}"
    with pytest.raises(MacroError):
        parse_ecb_dxy("<html>maintenance</html>")


def test_first_macro_row_is_dxy_from_ecb(tmp_path):
    ind = load_indicators()
    assert ind[0]["id"] == "dxy" and ind[0]["source"] == {"kind": "ecb_dxy"} and "dollar_broad" not in {i["id"] for i in ind}
    get = lambda url: ECB if "ecb.europa.eu" in url else (_ for _ in ()).throw(OSError("offline"))
    store = MacroStore(tmp_path)
    assert fetch_auto(ind, store, get=get, today=date(2026, 10, 26))["dxy"] == "ok"
    assert store.read("dxy")[-1]["date"] == "2026-10-23"


def test_vietnam_cpi_year_on_year_is_read_from_news_headlines():
    from investment_agent.market.leading import parse_news_cpi
    items = [news("CPI tháng 10 tăng 0,2% so với tháng trước, tăng 3,2% so với cùng kỳ", "2026-11-06T10:00:00+07:00"),
             news("Chỉ số giá tiêu dùng tháng 9/2026 tăng 3,38% so với cùng kỳ năm trước", "2026-10-06T10:00:00+07:00"),
             news("CPI bình quân 10 tháng tăng 3,3% so với cùng kỳ", "2026-11-06T10:05:00+07:00"),     # an average, not the month
             news("Lạm phát Mỹ tháng 9 tăng 3,1% so với cùng kỳ", "2026-10-15T20:00:00+07:00"),        # another country
             news("CPI Mỹ tháng 9 tăng 3,1% so với cùng kỳ", "2026-10-15T20:05:00+07:00"),             # another country, named
             news("CPI tháng 10 tăng nhẹ", "2026-11-06T11:00:00+07:00"),                                 # no year-on-year value
             news("CPI tháng 12 giảm 0,5% so với cùng kỳ", "2027-01-06T10:00:00+07:00")]
    assert parse_news_cpi(items) == [(date(2026, 9, 30), "3.38"), (date(2026, 10, 31), "3.2"), (date(2026, 12, 31), "-0.5")]


def test_one_feed_read_serves_both_pmi_and_cpi(tmp_path):
    rss = ('<rss><item><title>PMI ngành sản xuất Việt Nam tháng 10 đạt 50,8 điểm</title><link>https://cafef.vn/a.chn</link>'
           '<pubDate>Mon, 02 Nov 2026 09:30:00 +0700</pubDate></item>'
           '<item><title>CPI tháng 10 tăng 3,2% so với cùng kỳ</title><link>https://cafef.vn/b.chn</link>'
           '<pubDate>Fri, 06 Nov 2026 10:00:00 +0700</pubDate></item></rss>')
    seen = []

    def get(url):
        seen.append(url)
        return rss if url.endswith(".rss") or "rss" in url else (_ for _ in ()).throw(OSError("offline"))
    store = MacroStore(tmp_path)
    wanted = [i for i in load_indicators() if i["id"] in ("vn_pmi", "vn_cpi_yoy")]
    assert fetch_auto(wanted, store, get=get, today=date(2026, 11, 6)) == {"vn_pmi": "ok", "vn_cpi_yoy": "ok"}
    assert store.read("vn_cpi_yoy")[-1]["value"] == "3.2" and store.read("vn_pmi")[-1]["value"] == "50.8"
    assert len(seen) == len(set(seen))  # each feed fetched once


def test_factor_series_keep_five_years_of_fred_history(tmp_path):
    """Độ nhạy với giá dầu và đồng USD needs about three years of weekly moves; the macro table keeps only the latest 400 days."""
    from investment_agent.market.leading import FACTORS, fetch_factors
    asked = []

    def get(url):
        asked.append(url)
        rows = "".join(f"20{y:02d}-01-0{d},{70 + y}.{d}\n" for y in range(19, 27) for d in range(2, 9))
        return "observation_date,X\n" + rows + "2026-01-09,.\n"
    store = MacroStore(tmp_path)
    assert fetch_factors(store, get=get, today=date(2026, 10, 27)) == {"factor_oil": "ok", "factor_usd": "ok"}
    assert FACTORS == {"factor_oil": "DCOILWTICO", "factor_usd": "DTWEXBGS"}
    assert all("cosd=2021-10-27" in u for u in asked) and any("DCOILWTICO" in u for u in asked) and any("DTWEXBGS" in u for u in asked)
    oil = store.read("factor_oil")
    assert len(oil) == 56 and oil[0]["date"] == "2019-01-02" and oil[-1] == {**oil[-1], "date": "2026-01-08", "value": "96.8"}
    assert fetch_factors(store, get=lambda url: (_ for _ in ()).throw(OSError("offline")), today=date(2026, 10, 27)) == {
        "factor_oil": "error:OSError", "factor_usd": "error:OSError"}


def _status_error(url, code):
    import httpx
    request = httpx.Request("GET", url)
    return httpx.HTTPStatusError(f"{code}", request=request, response=httpx.Response(code, request=request))


def test_fetch_auto_retries_a_timeout_before_giving_up(tmp_path):
    """Stockbiz timed out on 2026-10-29 and 2026-10-30 for one page at a time; a second try usually answers."""
    import httpx
    wanted = [i for i in load_indicators() if i["id"] == "vn10y"]
    calls, waits = [], []

    def get(url):
        calls.append(url)
        if len(calls) < 3:
            raise httpx.ReadTimeout("timed out")
        return "Recent readings 10/29/2026 | 3.10% 10/30/2026 | 3.12% Source: Hanoi Stock Exchange"
    store = MacroStore(tmp_path)
    assert fetch_auto(wanted, store, get=get, today=date(2026, 10, 30), sleep=waits.append) == {"vn10y": "ok"}
    assert len(calls) == 3 and waits == [2, 5]
    assert store.read("vn10y")[-1]["value"] == "3.12"


def test_fetch_auto_does_not_retry_a_permanent_answer(tmp_path):
    wanted = [i for i in load_indicators() if i["id"] == "wti"]
    calls, waits = [], []

    def get(url):
        calls.append(url)
        raise _status_error(url, 404)
    assert fetch_auto(wanted, MacroStore(tmp_path), get=get, today=date(2026, 10, 30), sleep=waits.append) == {"wti": "error:HTTPStatusError"}
    assert len(calls) == 2 and waits == []  # oilprice, then its fallback FRED: each asked once


def test_fetch_auto_skips_the_rest_of_a_host_that_stays_down(tmp_path):
    """Three stockbiz pages behind one unreachable host cost one round of tries, not three; other hosts still update."""
    import httpx
    stockbiz = {i["id"] for i in load_indicators()  # stockbiz first, or as the fallback (M2: NHNN first since 16/11/2026)
                if "stockbiz" in (i["source"]["kind"], (i["source"].get("fallback") or {}).get("kind"))}
    calls, waits = [], []

    def get(url):
        calls.append(url)
        if "stockbiz.vn" in url:
            raise httpx.ReadTimeout("timed out")
        if "DGS10" in url:
            return FRED_10Y
        raise _status_error(url, 404)
    result = fetch_auto(load_indicators(), MacroStore(tmp_path), get=get, today=date(2026, 10, 30), sleep=waits.append)
    assert {k: v for k, v in result.items() if k in stockbiz} == {k: "error:ReadTimeout" for k in stockbiz} and len(stockbiz) >= 2
    assert sum("stockbiz.vn" in u for u in calls) == 3 and waits == [2, 5]
    assert result["us10y"] == "ok"


def test_factor_series_retry_a_server_error(tmp_path):
    from investment_agent.market.leading import fetch_factors
    failed, waits = set(), []

    def get(url):
        if url not in failed:
            failed.add(url)
            raise _status_error(url, 503)
        return "observation_date,X\n2026-10-27,61.2\n"
    assert fetch_factors(MacroStore(tmp_path), get=get, today=date(2026, 10, 30), sleep=waits.append) == {"factor_oil": "ok", "factor_usd": "ok"}
    assert waits == [2, 2]


def test_commodity_series_are_kept_under_their_own_keys_for_three_years(tmp_path):
    """Chuỗi giá trị needs world prices of coal, iron ore, rubber and the like; they never show on Vĩ mô."""
    from investment_agent.market.leading import COMMODITIES, fetch_commodities
    asked = []

    def get(url):
        asked.append(url)
        return "observation_date,X\n2026-08-01,150.5\n2026-09-01,153.84\n"
    store = MacroStore(tmp_path)
    result = fetch_commodities(store, get=get, today=date(2026, 10, 30), sleep=lambda s: None)
    # the other world prices come from the World Bank's sheet (fetch_chain_series); FRED keeps only US software investment (quarterly),
    # the stand-in for IT demand abroad (owner, 20/11/2026); shrimp went with Thủy sản, and US clothing stores' inventories to sales came
    # for Dệt may (owner, 21/11/2026), with the US crack spread worked out from three daily prices
    assert COMMODITIES == {"us_software_invest": "B985RC1Q027SBEA", "us_apparel_inv_ratio": "MRTSIR448USS"}
    assert result == {"us_software_invest": "ok", "us_apparel_inv_ratio": "ok", "crack_321_us": "ok"}
    assert store.read("us_software_invest")[-1]["value"] == "153.84"
    assert all("cosd=2023-10-30" in u for u in asked if not any(s in u for s in ("DGASNYH", "DDFUELNYH", "DCOILBRENTEU")))
    assert not any(i["id"].startswith("com_") for i in load_indicators())


def test_macro_sync_tries_timed_out_indicators_again_with_a_longer_wait(tmp_path, capsys):
    """The stockbiz pages (M2, 10-year yield, interbank) often time out: after the first pass they are asked once more, slowly."""
    import httpx
    from investment_agent.cli import macro_sync
    rate = "Recent readings 10/23/2026 | 4.49% 10/22/2026 | 4.48% Source: Hanoi Stock Exchange"
    m2 = "Recent readings 7/2026 | 20.456 nghìn tỷ đồng 6/2026 | 20.415 nghìn tỷ đồng Source: State Bank of Vietnam"
    waits, slow_calls = [], []

    def fast(url):
        if "stockbiz.vn" in url:
            raise httpx.ReadTimeout("timed out")
        if "DGS10" in url:
            return FRED_10Y
        raise _status_error(url, 404)

    def slow(url):
        slow_calls.append(url)
        return m2 if "money-supply" in url else rate
    macro_sync(tmp_path, get=fast, slow_get=slow, sleep=waits.append)
    results = json.loads(capsys.readouterr().out.strip().splitlines()[-1])["results"]
    assert results["vn10y"] == results["vn_interbank_on"] == results["m2_vn"] == "ok"
    assert MacroStore(tmp_path).read("vn10y")[-1]["value"] == "4.49"
    assert all("stockbiz.vn" in u or "sbv.gov.vn" in u for u in slow_calls) and 30 in waits  # only the timed-out ones, SBV first


# --- Nguồn vĩ mô sớm hơn: oilprice.com (WTI), SBV (liên ngân hàng), treasury.gov (lợi suất Mỹ); M2 đọc đúng hàng nghìn ---

OILPRICE = ("<tr class='stripe show_graph update_on_load'  data-name='WTI-Crude' data-id='45' data-spreadsheet='Crude Oil WTI'>"
            "<td><span class=\"blend_name_span\">WTI Crude</span></td><td class='last_price' data-price='85.72'>85.72</td>"
            "<td class='last_updated' data-stamp='1794323403'>(10-Minute Delay)</td></tr>"
            "<tr class='stripe' data-name='Brent-Crude'><td class='last_price' data-price='90.94'>90.94</td><td class='last_updated' data-stamp='1794323403'></td></tr>")


def test_oilprice_wti_is_read_from_its_row_and_dated_on_new_york_time():
    from investment_agent.market.leading import parse_oilprice
    # 1794323403 = 2026-11-10 05:10 UTC = 2026-11-10 00:10 in New York
    assert parse_oilprice(OILPRICE, blend="WTI-Crude") == [(date(2026, 11, 10), "85.72")]
    with pytest.raises(MacroError):
        parse_oilprice("<html>maintenance</html>", blend="WTI-Crude")


def _sbv_item(day_utc: str, rate: str) -> dict:
    return {"title": "Doanh số và lãi suất giao dịch", "contentFields": [
        {"label": "Ngày áp dụng", "contentFieldValue": {"data": day_utc}},
        {"label": "Lãi suất thị trường liên ngân hàng Field Set", "nestedContentFields": [
            {"label": "Thời hạn", "contentFieldValue": {"data": "Qua đêm"}},
            {"label": "Lãi suất BQ liên Ngân hàng (% năm)", "contentFieldValue": {"data": rate}}]},
        {"label": "Lãi suất thị trường liên ngân hàng Field Set", "nestedContentFields": [
            {"label": "Thời hạn", "contentFieldValue": {"data": "1 Tuần"}},
            {"label": "Lãi suất BQ liên Ngân hàng (% năm)", "contentFieldValue": {"data": "4,93"}}]}]}


def test_sbv_interbank_rates_are_read_per_vietnam_day_and_term():
    from investment_agent.market.leading import parse_sbv_interbank
    body = json.dumps({"items": [_sbv_item("2026-11-08T17:00:00Z", "4,65"), _sbv_item("2026-11-05T17:00:00Z", "6,07"),
                                 {"title": "khác", "contentFields": [{"label": "Ngày áp dụng", "contentFieldValue": {"data": "2026-11-04T17:00:00Z"}}]}]})
    assert parse_sbv_interbank(body, term="Qua đêm") == [(date(2026, 11, 6), "6.07"), (date(2026, 11, 9), "4.65")]
    assert parse_sbv_interbank(body, term="1 Tuần")[-1] == (date(2026, 11, 9), "4.93")
    with pytest.raises(MacroError):
        parse_sbv_interbank('{"items": []}', term="Qua đêm")


TREASURY = ('Date,"1 Mo","3 Mo","2 Yr","10 Yr","30 Yr"\n'
            "11/09/2026,4.04,4.24,4.56,4.88,5.26\n11/06/2026,4.02,4.19,4.51,4.86,5.26\n11/05/2026,4.01,4.18,4.50,N/A,5.25\n")


def test_treasury_yields_are_read_by_column():
    from investment_agent.market.leading import parse_treasury_csv
    assert parse_treasury_csv(TREASURY, column="10 Yr") == [(date(2026, 11, 6), "4.86"), (date(2026, 11, 9), "4.88")]
    with pytest.raises(MacroError):
        parse_treasury_csv(TREASURY, column="7 Yr")


def test_stockbiz_monthly_figures_with_comma_thousands_keep_their_size():
    english = "Recent readings Period Money Supply M2 8/2026 20,775 VND trillion 7/2026 20,456 VND trillion Source: State Bank of Vietnam"
    assert parse_stockbiz_series(english, monthly=True, scale="1000") == [(date(2026, 7, 31), "20456000"), (date(2026, 8, 31), "20775000")]
    assert parse_stockbiz_series("Recent readings 8/2026 | 1,5 %", monthly=True) == [(date(2026, 8, 31), "1.5")]  # a decimal comma stays one


def test_a_source_that_fails_falls_back_to_the_next_one(tmp_path):
    indicators = [{"id": "us10y", "label": "x", "unit": "%", "rule": "up", "max_age_days": 7,
                   "source": {"kind": "treasury", "column": "10 Yr", "fallback": {"kind": "fred", "series": "DGS10"}}}]

    def get(url):
        if "treasury.gov" in url:
            raise _status_error(url, 404)
        return FRED_10Y
    assert fetch_auto(indicators, MacroStore(tmp_path), get=get, today=date(2026, 11, 10), sleep=lambda s: None) == {"us10y": "ok"}
    assert MacroStore(tmp_path).read("us10y")[-1]["value"] == "4.96"


def test_the_configured_sources_for_wti_interbank_and_us10y_are_the_early_ones_with_a_fallback():
    by_id = {i["id"]: i["source"] for i in load_indicators()}
    assert by_id["wti"]["kind"] == "oilprice" and by_id["wti"]["fallback"]["kind"] == "fred"
    assert by_id["vn_interbank_on"]["kind"] == "sbv_interbank" and by_id["vn_interbank_on"]["fallback"]["kind"] == "stockbiz"
    assert by_id["us10y"]["kind"] == "treasury" and by_id["us10y"]["fallback"]["kind"] == "fred"


def test_a_hand_entered_indicator_never_shows_an_old_source_error(tmp_path):
    store = MacroStore(tmp_path)
    store.record_statuses({"us_pmi": "error:HTTPStatusError"})  # left from when it was read automatically
    rows = {r["id"]: r for r in macro_rows(load_indicators(), store, today=date(2026, 11, 11))}
    assert rows["us_pmi"]["auto"] is False and rows["us_pmi"]["source_error"] is None


def test_us_inflation_uses_the_unadjusted_index_of_the_headline_figure():
    """BLS's headline 12-month change uses the index before seasonal adjustment (CPIAUCNS); September 2026: 336.940 / 324.800 → 3.74%."""
    source = next(i for i in load_indicators() if i["id"] == "us_cpi_yoy")["source"]
    assert source == {"kind": "fred", "series": "CPIAUCNS", "transform": "yoy"}
    csv = "observation_date,CPIAUCNS\n2025-09-01,324.800\n2025-10-01,\n2026-09-01,336.940\n2026-10-01,337.511\n"
    assert parse_fred_csv(csv, transform="yoy") == [(date(2026, 9, 1), "3.74")]  # no October 2025 index: no October 2026 change


def test_m2_counts_as_old_only_after_the_state_banks_45_day_publication_window_and_a_month():
    m2 = next(i for i in load_indicators() if i["id"] == "m2_vn")
    assert m2["max_age_days"] >= 76  # end of August, out by mid-October, September due by mid-November


def _nso_post(date_, title, first):
    return {"date": date_, "title": {"rendered": title}, "content": {"rendered": f"<p>{first}</p><p>Những tín hiệu tích cực (12/10/2026)</p>"}}


def test_vietnam_cpi_is_read_from_the_statistics_office_monthly_post():
    from investment_agent.market.leading import parse_nso_cpi
    posts = [
        _nso_post("2026-11-03T09:01:54", "Chỉ số giá tiêu dùng, chỉ số giá vàng và chỉ số giá đô la Mỹ tháng Mười và mười tháng năm 2026",
                  "Chỉ số giá tiêu dùng (CPI) tháng Mười tăng 0,20% so với tháng trước; tăng 4,41% so với tháng 12/2025 và tăng 5,09% so với cùng kỳ năm "
                  "trước. Bình quân mười tháng năm 2026, CPI tăng 4,57% so với cùng kỳ năm trước"),
        _nso_post("2026-07-03T09:00:39", "Chỉ số giá tiêu dùng, chỉ số giá vàng và chỉ số giá đô la Mỹ tháng Sáu, quý II và 6 tháng đầu năm 2026",
                  "Chỉ số giá tiêu dùng (CPI) tháng Sáu giảm 0,39% so với tháng trước, chủ yếu do giá xăng dầu giảm. CPI tháng Sáu tăng 3,21% so với "
                  "tháng 12/2025 và tăng 4,69% so với cùng kỳ năm trước. CPI bình quân quý II/2026 tăng 5,25% so với quý II/2025."),
        _nso_post("2027-01-04T09:00:00", "Chỉ số giá tiêu dùng (CPI), chỉ số giá vàng và chỉ số giá đô la Mỹ tháng Mười hai và năm 2026",
                  "Chỉ số giá tiêu dùng (CPI) tháng Mười hai giảm 0,10% so với tháng trước và giảm 0,30% so với cùng kỳ năm trước."),
        _nso_post("2026-11-04T15:44:31", "Một số nét chính tình hình kinh tế – xã hội tháng 10 và 10 tháng năm 2026", "Trong mười tháng năm 2026, CPI tăng 9,99% so với cùng kỳ năm trước"),
        _nso_post("2026-10-03T08:00:00", "Chỉ số giá tiêu dùng tháng Chín năm 2026", "Bình quân chín tháng năm 2026, CPI tăng 4,52% so với cùng kỳ năm trước."),
    ]
    assert parse_nso_cpi(json.dumps(posts)) == [(date(2026, 6, 30), "4.69"), (date(2026, 10, 31), "5.09"), (date(2026, 12, 31), "-0.3")]


def test_vietnam_cpi_comes_from_the_statistics_office_with_the_news_as_fallback():
    ind = {i["id"]: i for i in load_indicators()}
    assert ind["vn_cpi_yoy"]["source"] == {"kind": "nso_cpi", "fallback": {"kind": "news_cpi"}, "manual_fallback": True}



def test_monthly_indicators_are_marked_so_hand_entry_asks_for_the_month():
    monthly = {i["id"] for i in load_indicators() if i.get("period") == "month"}
    assert monthly == {"m2_vn", "vn_credit_ytd", "vn_cash_m2", "vn_trade_balance", "vn_trade_balance_ytd", "vn_fdi_disbursed", "vn_fdi_disbursed_yoy", "vn_retail_yoy", "vn_retail_real_ytd", "vn_retail_real_ytd_prior", "vn_public_invest_yoy", "us_pmi", "vn_pmi", "vn_cpi_yoy", "vn_cpi_avg_ytd", "vn_core_cpi_avg_ytd"}



def test_session_indicators_are_marked_so_hand_entry_skips_days_without_a_session():
    assert {i["id"] for i in load_indicators() if i.get("period") == "session"} == {"vn10y", "vn_interbank_on", "vn_interbank_1w", "vn_interbank_1m", "foreign_net", "vnindex_value"}


def test_the_world_gold_price_is_read_from_gold_api_on_the_vietnam_day_it_was_taken():
    from investment_agent.market.leading import parse_gold_api
    text = '{"currency":"USD","name":"Gold","price":3875.469971,"symbol":"XAU","updatedAt":"2026-11-16T18:03:28Z"}'
    assert parse_gold_api(text) == [(date(2026, 11, 17), "3875.47")]  # 01:03 on 17/11 in Hà Nội
    import pytest
    from investment_agent.market.leading import MacroError
    with pytest.raises(MacroError):
        parse_gold_api('{"symbol":"XAG","price":31}')
    gold = next(i for i in load_indicators() if i["id"] == "xau_usd")
    assert gold["source"] == {"kind": "gold_api"} and gold["rule"] == "none" and gold["unit"] == "USD/oz"


MOIT_RELEASE = """<html><body><h1>Bộ Công Thương thông tin về điều hành giá xăng dầu ngày 22/10</h1>
<p>3.2. Giá bán xăng dầu</p><p>- Xăng E5RON92: không cao hơn 25.361 đồng/lít (giảm 1.610 đồng/lít so với giá bán tối đa hiện hành);</p>
<p>- Xăng E10RON95-III: không cao hơn 25.213 đồng/lít (giảm 1.816 đồng/lít so với giá bán tối đa hiện hành), thấp hơn xăng E5RON92 148 đồng/lít;</p>
<p>- Dầu điêzen 0.05S: không cao hơn 29.550 đồng/lít (tăng 444 đồng/lít so với giá bán tối đa hiện hành);</p>
<p>4. Thời gian thực hiện</p><p>- Trích lập ... Áp dụng từ 15 giờ 00’ ngày 22 tháng 10 năm 2026.</p></body></html>"""


def test_the_ministry_release_gives_the_fuel_price_ceilings_on_their_day():
    from investment_agent.market.leading import parse_moit_fuel, moit_release_links
    assert parse_moit_fuel(MOIT_RELEASE) == {"date": date(2026, 10, 22), "e5ron92": "25361", "ron95": "25213", "diesel": "29550"}
    page = ('<a href="/quan-ly-thi-truong/bo-cong-thuong-thong-tin-ve-dieu-hanh-gia-xang-dau-ngay-22-10.html">x</a>'
            '<a href="/tin-tuc/bao-dam-nguon-cung-xang-dau.html">y</a>')
    assert moit_release_links(page) == ["https://moit.gov.vn/quan-ly-thi-truong/bo-cong-thuong-thong-tin-ve-dieu-hanh-gia-xang-dau-ngay-22-10.html"]
    import pytest
    from investment_agent.market.leading import MacroError
    with pytest.raises(MacroError):
        parse_moit_fuel("<p>Bộ Công Thương họp về xăng dầu</p>")


def test_a_release_with_the_misspelt_link_is_found_and_an_unreadable_page_does_not_hide_the_others(tmp_path):
    """The 19/11/2026 release was posted under "dieu-hang-gia-xang-dau" and the ministry's letter of the same day (an attachment page,
    no ceilings in its text) under "dieu-hanh-gia-ban-xang-dau": neither was found, so the ceiling stayed at 22/10."""
    from investment_agent.market.leading import MOIT, MacroStore, fetch_auto, load_indicators, moit_release_links
    release = MOIT + "/tin-tuc/thong-tin-ve-viec-dieu-hang-gia-xang-dau-ngay-19-11-2026.html"
    letter = MOIT + "/van-ban-phap-luat/van-ban-dieu-hanh/van-ban-so-9846-bct-tttn-ve-viec-thong-bao-dieu-hanh-gia-ban-xang-dau.html"
    listing = f'<a href="{letter}">a</a><a href="/tin-tuc/thong-tin-ve-viec-dieu-hang-gia-xang-dau-ngay-19-11-2026.html">b</a>'
    assert moit_release_links(listing) == [letter, release]
    pages = {letter: "<p>Văn bản số 9846/BCT-TTTN</p>",
             release: MOIT_RELEASE.replace("22 tháng 10", "19 tháng 11").replace("25.213", "19.100")}
    get = lambda url: pages.get(url, listing)  # noqa: E731
    ron95 = [i for i in load_indicators() if i["id"] == "vn_ron95_price"]
    assert fetch_auto(ron95, MacroStore(tmp_path), get=get, today=date(2026, 11, 21), sleep=lambda s: None) == {"vn_ron95_price": "ok"}
    assert [(o["date"], o["value"]) for o in MacroStore(tmp_path).read("vn_ron95_price")] == [("2026-11-19", "19100")]


def test_the_sjc_gap_is_kept_as_a_daily_indicator(tmp_path):
    import json
    from investment_agent.market.leading import fetch_auto, MacroStore, GOLD_API, VCB_XML
    (tmp_path / "gold-price.json").write_text(json.dumps({"as_of": "2026-11-16T15:27:00+07:00", "kinds": {"Vàng miếng SJC": {"buy": "1", "sell": "13750000"}}}),
                                              encoding="utf-8")
    pages = {GOLD_API: '{"symbol":"XAU","currency":"USD","price":3876.62,"updatedAt":"2026-11-16T09:00:00Z"}'}

    def get(url):
        if url in pages:
            return pages[url]
        if url == VCB_XML:
            return VCB
        raise OSError(url)
    spec = next(i for i in load_indicators() if i["id"] == "sjc_gap_pct")
    out = fetch_auto([spec], MacroStore(tmp_path), get=get, today=date(2026, 11, 16), sleep=lambda s: None)
    assert out == {"sjc_gap_pct": "ok"}
    obs = MacroStore(tmp_path).read("sjc_gap_pct")
    assert obs[-1]["date"] == "2026-11-16" and spec["unit"] == "%"


# --- Lợi suất thực của Mỹ (TIPS 10 năm) và lãi suất tiền gửi thực của Việt Nam (chủ sở hữu chọn, 20/11/2026) ---
TREASURY_REAL = 'Date,"5 YR","7 YR","10 YR","20 YR","30 YR"\n11/19/2026,2.64,2.76,2.88,3.12,3.24\n11/18/2026,2.66,2.76,2.87,3.12,3.25\n'


def test_the_us_real_yield_is_read_from_the_treasury_real_curve_with_fred_as_fallback(tmp_path):
    spec = next(i for i in load_indicators() if i["id"] == "us10y_real")
    assert spec["source"] == {"kind": "treasury", "curve": "real", "column": "10 YR", "fallback": {"kind": "fred", "series": "DFII10"}}
    assert spec["rule"] == "up" and spec["unit"] == "%"
    asked = []

    def get(url):
        asked.append(url)
        return TREASURY_REAL
    assert fetch_auto([spec], MacroStore(tmp_path), get=get, today=date(2026, 11, 20), sleep=lambda s: None) == {"us10y_real": "ok"}
    assert asked and all("type=daily_treasury_real_yield_curve" in u for u in asked)
    assert MacroStore(tmp_path).read("us10y_real")[-1] == {**MacroStore(tmp_path).read("us10y_real")[-1], "date": "2026-11-19", "value": "2.88"}
    # the nominal curve is still asked for us10y
    nominal = next(i for i in load_indicators() if i["id"] == "us10y")
    fetch_auto([nominal], MacroStore(tmp_path), get=get, today=date(2026, 11, 20), sleep=lambda s: None)
    assert any("type=daily_treasury_yield_curve&" in u for u in asked)


def _real_deposit(tmp_path, deposit, cpi, today=date(2026, 11, 20)):
    store = MacroStore(tmp_path)
    if deposit:
        store.upsert("deposit_12m", [deposit], entry="auto")
    if cpi:
        store.upsert("vn_cpi_yoy", [cpi], entry="auto")
    spec = next(i for i in load_indicators() if i["id"] == "vn_real_deposit")
    return spec, fetch_auto([spec], store, get=lambda u: (_ for _ in ()).throw(OSError(u)), today=today, sleep=lambda s: None), store


def test_the_real_deposit_rate_is_the_deposit_rate_less_inflation_while_both_are_fresh(tmp_path):
    spec, out, store = _real_deposit(tmp_path, (date(2026, 11, 19), "5.2"), (date(2026, 10, 31), "3.25"))
    assert spec["source"] == {"kind": "real_rate", "rate": "deposit_12m", "inflation": "vn_cpi_yoy"} and spec["rule"] == "up"
    assert out == {"vn_real_deposit": "ok"}
    assert [(o["date"], o["value"]) for o in store.read("vn_real_deposit")] == [("2026-11-20", "1.95")]
    # computed after both inputs in a run, so it uses the figures fetched in that run
    ids = [i["id"] for i in load_indicators()]
    assert ids.index("vn_real_deposit") > max(ids.index("deposit_12m"), ids.index("vn_cpi_yoy"))


def test_the_real_deposit_rate_is_not_computed_from_a_missing_or_old_input(tmp_path):
    _, out, store = _real_deposit(tmp_path / "a", (date(2026, 11, 19), "5.2"), None)
    assert out["vn_real_deposit"].startswith("error:") and store.read("vn_real_deposit") == []
    _, out, store = _real_deposit(tmp_path / "b", (date(2026, 11, 19), "5.2"), (date(2026, 9, 30), "3.25"))  # CPI past its 40 days
    assert out["vn_real_deposit"].startswith("error:") and store.read("vn_real_deposit") == []


# --- 21/11/2026: hạn M2 và lý do CPI Mỹ thiếu số cùng kỳ ---
def test_m2_is_given_100_days_for_the_state_banks_two_to_three_month_lag():
    m2 = next(i for i in load_indicators() if i["id"] == "m2_vn")
    assert m2["max_age_days"] == 100


CPI_GAP = "observation_date,CPIAUCNS\n2025-09-01,324.800\n2025-10-01,\n2025-11-01,324.122\n2026-09-01,336.940\n2026-10-01,337.511\n"


def test_a_month_whose_year_ago_figure_is_blank_at_the_source_is_named_never_filled():
    from investment_agent.market.leading import fred_yoy_gap
    assert parse_fred_csv(CPI_GAP, transform="yoy")[-1][0] == date(2026, 9, 1)  # October 2026 cannot be computed
    assert fred_yoy_gap(CPI_GAP) == {"month": "2026-10", "base": "2025-10"}
    assert fred_yoy_gap(CPI_GAP.replace("2025-10-01,\n", "2025-10-01,325.0\n")) is None


def test_the_gap_is_kept_with_the_indicator_and_shown_on_its_row(tmp_path):
    store = MacroStore(tmp_path)
    only = [i for i in load_indicators() if i["id"] == "us_cpi_yoy"]
    results = fetch_auto(only, store, get=lambda url: CPI_GAP, today=date(2026, 11, 21), sleep=lambda s: None)
    assert results["us_cpi_yoy"] == "ok"
    row = next(r for r in macro_rows(only, store, today=date(2026, 11, 21)) if r["id"] == "us_cpi_yoy")
    assert row["date"] == "2026-09-01" and row["gap"] == {"month": "2026-10", "base": "2025-10"}
    fetch_auto(only, store, get=lambda url: CPI_GAP.replace("2025-10-01,\n", "2025-10-01,325.0\n"), today=date(2026, 11, 21), sleep=lambda s: None)
    assert next(r for r in macro_rows(only, store, today=date(2026, 11, 21)) if r["id"] == "us_cpi_yoy")["gap"] is None

def test_sources_on_different_hosts_are_read_at_the_same_time_and_the_real_rate_last(tmp_path):
    """macro-sync read 34 indicators one after another (about 58 s a run, 21/11/2026). Sources on different hosts now go side by side;
    the indicators of one host still go one after another, and the real rate, which reads two series of this run, goes last."""
    import threading
    from investment_agent.market.leading import source_group
    wanted = [i for i in load_indicators() if i["id"] in ("us10y", "vn10y")]
    assert source_group(wanted[0]) != source_group(wanted[1])
    both = threading.Barrier(2, timeout=60)  # only passes when the two hosts are asked at the same time
    met = set()

    def get(url):
        if threading.get_ident() not in met:  # each host's first call; one asked again has nobody left to wait for
            met.add(threading.get_ident())
            both.wait()
        if "fred" in url or "treasury" in url:
            return "observation_date,DGS10\n2026-10-29,4.10\n2026-10-30,4.12\n"
        return "Recent readings 10/29/2026 | 3.10% 10/30/2026 | 3.12% Source: Hanoi Stock Exchange"
    out = fetch_auto(wanted, MacroStore(tmp_path), get=get, today=date(2026, 10, 30), sleep=lambda s: None)
    assert out == {"us10y": "ok", "vn10y": "ok"}


def test_one_hosts_indicators_share_a_group():
    from investment_agent.market.leading import source_group
    by_id = {i["id"]: i for i in load_indicators()}
    sbv = {source_group(i) for i in by_id.values() if i["source"]["kind"].startswith("sbv_")}
    nso = {source_group(i) for i in by_id.values() if i["source"]["kind"].startswith("nso_")}
    assert len(sbv) == 1 and len(nso) == 1
    assert source_group(next(i for i in by_id.values() if i["source"]["kind"] == "real_rate")) is None  # run last, alone

def test_a_session_indicator_is_old_by_hose_sessions_missed_not_by_calendar_days(tmp_path):
    """Owner, 22/11/2026: a 4-day limit called the market figures old over every long holiday (Tết, 30/4–1/5, 2/9), then recovered:
    two Telegram notes saying nothing. A session indicator's age is the HOSE sessions after its figure up to today."""
    store = MacroStore(tmp_path)
    store.upsert("vnindex_value", [(date(2026, 4, 28), "20000")], entry="auto")  # Tuesday; HOSE shut 29/4 (in lieu), 30/4, 1/5
    holidays = {date(2026, 4, 29), date(2026, 4, 30), date(2026, 5, 1)}
    session = lambda d: d.weekday() < 5 and d not in holidays  # noqa: E731
    row = lambda today: next(r for r in macro_rows(load_indicators(), store, today=today, is_session=session) if r["id"] == "vnindex_value")  # noqa: E731
    assert row(date(2026, 5, 4))["stale"] is False   # six days, one session (Monday 4/5)
    assert row(date(2026, 5, 5))["stale"] is False   # two sessions missed: within the limit
    assert row(date(2026, 5, 6))["stale"] is True and row(date(2026, 5, 6))["age_sessions"] == 3
    assert {i["id"]: i.get("max_age_sessions") for i in load_indicators() if i.get("period") == "session"} == {
        "foreign_net": 2, "vnindex_value": 2, "vn10y": 5, "vn_interbank_on": 5, "vn_interbank_1w": 3, "vn_interbank_1m": 3}


def test_each_figure_keeps_the_time_it_was_first_seen(tmp_path):
    """Owner, 22/11/2026: recorded_at is rewritten on every run, so how late a source publishes was lost. first_seen stays from the
    first run that stored that date; a figure stored before has none (unknown, never filled in)."""
    import json
    store = MacroStore(tmp_path)
    path = tmp_path / "macro" / "m2_vn.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"indicator": "m2_vn", "observations": [
        {"date": "2026-07-31", "value": "1", "entry": "auto", "source_url": None, "recorded_at": "2026-11-01T00:00:00+00:00"}]}), encoding="utf-8")
    store.upsert("m2_vn", [(date(2026, 7, 31), "1"), (date(2026, 8, 31), "2")], entry="auto")
    first = {o["date"]: o.get("first_seen") for o in store.read("m2_vn")}
    assert first["2026-07-31"] is None and first["2026-08-31"] is not None
    store.upsert("m2_vn", [(date(2026, 8, 31), "2.1")], entry="auto")  # revised later: still first seen on the first run
    assert {o["date"]: o.get("first_seen") for o in store.read("m2_vn")}["2026-08-31"] == first["2026-08-31"]


def test_the_hose_calendar_is_read_once_per_file_not_once_per_day(monkeypatch):
    from investment_agent.market import sessions
    import investment_agent.cli as cli
    calls = []
    real = cli.load_calendar
    monkeypatch.setattr(cli, "load_calendar", lambda path: calls.append(path) or real(path))
    sessions._CACHE.clear()
    for d in range(1, 29):
        sessions.is_session(date(2026, 2, d))
    assert len(calls) == 1


def test_the_year_to_date_average_cpi_and_core_inflation_are_read_from_the_same_post():
    # MAI buổi 1 (owner 19/12/2026): Cục Thống kê's own "Bình quân N tháng năm YYYY, CPI tăng X%; lạm phát cơ bản tăng Y%" sentence
    from investment_agent.market.leading import parse_nso_cpi
    posts = [
        _nso_post("2026-12-03T09:00:43", "Chỉ số giá tiêu dùng, chỉ số giá vàng và chỉ số giá đô la Mỹ tháng Mười Một và mười một tháng năm 2026",
                  "Chỉ số giá tiêu dùng (CPI) tháng Mười Một giảm 1,41% so với tháng trước; tăng 3,14% so với cùng kỳ năm trước. Bình quân mười một "
                  "tháng năm 2026, CPI tăng 4,44%; lạm phát cơ bản tăng 4,19%. Bình quân mười một tháng năm 2026, chỉ số giá vàng tăng 32,25%"),
        _nso_post("2026-08-03T09:01:03", "Chỉ số giá tiêu dùng, chỉ số giá vàng và chỉ số giá đô la Mỹ tháng Bảy và 7 tháng năm 2026",
                  "CPI tháng Bảy tăng 4,45% so với cùng kỳ năm trước. Tính chung bảy tháng năm 2026, CPI tăng 4,39% so với cùng kỳ năm trước; "
                  "lạm phát cơ bản tăng 4,19%."),
        _nso_post("2026-07-03T09:00:39", "Chỉ số giá tiêu dùng, chỉ số giá vàng và chỉ số giá đô la Mỹ tháng Sáu, quý II và 6 tháng đầu năm 2026",
                  "CPI tháng Sáu tăng 4,69% so với cùng kỳ năm trước. CPI bình quân quý II/2026 tăng 5,25% so với quý II/2025. Bình quân sáu tháng "
                  "đầu năm 2026, CPI tăng 4,38% so với cùng kỳ năm trước; lạm phát cơ bản tăng 4,12%."),
        _nso_post("2027-01-04T09:00:00", "Chỉ số giá tiêu dùng (CPI), chỉ số giá vàng và chỉ số giá đô la Mỹ tháng Mười hai và năm 2026",
                  "CPI tháng Mười hai giảm 0,30% so với cùng kỳ năm trước. Bình quân năm 2026, CPI giảm 0,50% so với năm trước."),
        # the count of months must match the title's month, or the sentence is about something else
        _nso_post("2026-10-03T08:00:00", "Chỉ số giá tiêu dùng tháng Chín năm 2026", "Bình quân tám tháng năm 2026, CPI tăng 9,99% so với cùng kỳ năm trước."),
    ]
    text = json.dumps(posts)
    assert parse_nso_cpi(text, field="avg_ytd") == [(date(2026, 6, 30), "4.38"), (date(2026, 7, 31), "4.39"), (date(2026, 11, 30), "4.44"),
                                                     (date(2026, 12, 31), "-0.5")]
    assert parse_nso_cpi(text, field="core_avg_ytd") == [(date(2026, 6, 30), "4.12"), (date(2026, 7, 31), "4.19"), (date(2026, 11, 30), "4.19")]
    assert parse_nso_cpi(text)[-1] == (date(2026, 12, 31), "-0.3")  # the month's own figure is unchanged


def test_the_average_cpi_series_come_from_the_statistics_office_with_hand_entry_as_fallback():
    ind = {i["id"]: i for i in load_indicators()}
    assert ind["vn_cpi_avg_ytd"]["source"] == {"kind": "nso_cpi", "field": "avg_ytd", "manual_fallback": True}
    assert ind["vn_core_cpi_avg_ytd"]["source"] == {"kind": "nso_cpi", "field": "core_avg_ytd", "manual_fallback": True}
    assert ind["vn_cpi_avg_ytd"]["period"] == ind["vn_core_cpi_avg_ytd"]["period"] == "month"


def test_a_release_found_only_by_the_ministry_search_is_read_and_kept_with_its_link(tmp_path):
    """29/10, 3/11, 5/11, 12/11 and 3/12/2026 had releases on moit.gov.vn but on neither listing page: only its search found them."""
    from investment_agent.market.leading import MOIT, MOIT_SEARCH, MacroStore, fetch_auto, load_indicators
    release = MOIT + "/tin-tuc/thong-tin-dieu-hanh-gia-xang-dau-ngay-3-12-2026.html"
    pages = {MOIT_SEARCH: f'<a href="{release}">x</a>',
             release: MOIT_RELEASE.replace("22 tháng 10", "3 tháng 12").replace("25.213", "18.582")}
    get = lambda url: pages.get(url, "<p>trang chủ</p>")  # noqa: E731
    ron95 = [i for i in load_indicators() if i["id"] == "vn_ron95_price"]
    assert fetch_auto(ron95, MacroStore(tmp_path), get=get, today=date(2026, 12, 21), sleep=lambda s: None) == {"vn_ron95_price": "ok"}
    [o] = MacroStore(tmp_path).read("vn_ron95_price")
    assert (o["date"], o["value"], o["source_url"]) == ("2026-12-03", "18582", release)


def test_a_release_already_kept_is_not_asked_again_and_a_page_without_ceilings_waits(tmp_path):
    from investment_agent.market.leading import MOIT, MOIT_SEARCH, MacroStore, fetch_auto, load_indicators
    kept = MOIT + "/tin-tuc/thong-tin-ve-viec-dieu-hanh-gia-xang-dau-ngay-10-12-2026.html"
    letter = MOIT + "/van-ban-phap-luat/van-ban-dieu-hanh/van-ban-so-10714-bct-tttn-ve-viec-dieu-hanh-gia-ban-xang-dau.html"
    new = MOIT + "/tin-tuc/cong-thuong-cong-luan/mot-so-thong-tin-ve-viec-dieu-hanh-gia-xang-dau.html"
    pages = {MOIT_SEARCH: "".join(f'<a href="{u}">x</a>' for u in (kept, letter, new)),
             kept: MOIT_RELEASE.replace("22 tháng 10", "10 tháng 12").replace("25.213", "18.733"),
             letter: "<p>Văn bản số 10714/BCT-TTTN</p>",
             new: MOIT_RELEASE.replace("22 tháng 10", "17 tháng 12").replace("25.213", "18.044")}
    asked = []

    def get(url):
        asked.append(url)
        return pages.get(url, "<p>trang chủ</p>")
    store = MacroStore(tmp_path)
    store.upsert("vn_ron95_price", [(date(2026, 12, 10), "18733")], entry="auto", source_url=kept)
    ron95 = [i for i in load_indicators() if i["id"] == "vn_ron95_price"]
    assert fetch_auto(ron95, store, get=get, today=date(2026, 12, 21), sleep=lambda s: None) == {"vn_ron95_price": "ok"}
    assert kept not in asked and asked.count(letter) == 1
    assert [o["date"] for o in store.read("vn_ron95_price")] == ["2026-12-10", "2026-12-17"]
    asked.clear()  # the next run: the letter waits, the new release is kept with its link
    assert fetch_auto(ron95, store, get=get, today=date(2026, 12, 22), sleep=lambda s: None) == {"vn_ron95_price": "ok"}
    assert letter not in asked and new not in asked
    asked.clear()  # a month on, the letter is asked once more
    fetch_auto(ron95, store, get=get, today=date(2027, 1, 22), sleep=lambda s: None)
    assert letter in asked


def _report_post(title, body):
    return {"date": "2026-12-03T00:00:00", "title": {"rendered": title}, "content": {"rendered": f"<p>{body}</p>"}}


def test_the_ministry_report_gives_retail_sales_since_january_with_prices_taken_out_owner_21_12_2026():
    """Cục Thống kê gives no month's real retail sales, but each report gives the year to date with prices taken out, and January's own
    month is its year to date; the figure of the same period a year before follows in brackets when the report gives it."""
    import json
    from investment_agent.market.leading import parse_nso_report
    posts = [
        _report_post("Báo cáo tình hình kinh tế – xã hội tháng Mười Một và 11 tháng năm 2026",
                  "Tổng mức bán lẻ hàng hóa và doanh thu dịch vụ tiêu dùng theo giá hiện hành tháng Mười Một năm 2026 ước đạt 718,0 nghìn tỷ đồng, tăng 2,3% so "
                  "với tháng trước và tăng 16,7% so với cùng kỳ năm trước. Tính chung mười một tháng năm 2026, tổng mức bán lẻ hàng hóa và doanh thu dịch vụ "
                  "tiêu dùng theo giá hiện hành ước đạt 7.343,0 nghìn tỷ đồng, tăng 13,9% so với cùng kỳ năm trước, nếu loại trừ yếu tố giá tăng 8,4% "
                  "(cùng kỳ năm 2025 tăng 6,8%). b) Xuất, nhập khẩu. Doanh thu viễn thông tăng 6,86%, nếu loại trừ yếu tố giá tăng 6,94%."),
        _report_post("Báo cáo tình hình kinh tế – xã hội tháng Năm và 5 tháng đầu năm 2026",
                  "Tính chung năm tháng đầu năm 2026, tổng mức bán lẻ hàng hóa và doanh thu dịch vụ tiêu dùng theo giá hiện hành ước đạt 3.185,0 nghìn tỷ "
                  "đồng, tăng 11,2% so với cùng kỳ năm trước, nếu loại trừ yếu tố giá tăng 6,1%. b) Xuất, nhập khẩu hàng hóa"),
        _report_post("Báo cáo tình hình kinh tế – xã hội tháng Hai năm 2026",
                  "Tính chung hai tháng đầu năm 2026, tổng mức bán lẻ hàng hóa và doanh thu dịch vụ tiêu dùng theo giá hiện hành ước đạt 1.236,6 nghìn tỷ "
                  "đồng, tăng 7,9% so với cùng kỳ năm trước (cùng kỳ năm 2025 tăng 9,3%), nếu loại trừ yếu tố giá tăng 4,5% (cùng kỳ năm 2025 tăng 6,8%)."),
        _report_post("Báo cáo tình hình kinh tế – xã hội tháng Một năm 2026",
                  "Tổng mức bán lẻ hàng hóa và doanh thu dịch vụ tiêu dùng theo giá hiện hành tháng 01/2026 ước đạt 632,4 nghìn tỷ đồng, tăng 2,6% so với "
                  "tháng trước và tăng 9,3% so với cùng kỳ năm trước (tương đương mức tăng của cùng kỳ năm 2025), nếu loại trừ yếu tố giá tăng 6,3% "
                  "(cùng kỳ năm 2025 tăng 6,5%). b) Xuất, nhập khẩu"),
        _report_post("Báo cáo tình hình kinh tế – xã hội quý III và 9 tháng năm 2026",
                  "Tính chung chín tháng năm 2026, tổng mức bán lẻ hàng hóa và doanh thu dịch vụ tiêu dùng theo giá hiện hành ước đạt 5.925,7 nghìn tỷ đồng, "
                  "tăng 13,4% so với cùng kỳ năm trước, nếu loại trừ yếu tố giá tăng 7,8% (năm 2025 tăng 7,2%). Vận tải hành khách"),
    ]
    posts.append(_report_post("Báo cáo tình hình kinh tế – xã hội tháng Tư và 4 tháng đầu năm 2026",
                              "Tính chung bốn tháng đầu năm 2026, tổng mức bán lẻ hàng hóa và doanh thu dịch vụ tiêu dùng theo giá hiện hành ước đạt 2.546,6 "
                              "nghìn tỷ đồng, tăng 11,1% so với cùng kỳ năm trước. Doanh thu viễn thông tăng 6,3% (nếu loại trừ yếu tố giá tăng 6,6%)."))
    text = json.dumps(posts, ensure_ascii=False)
    assert parse_nso_report(text, field="retail_real_ytd") == [(date(2026, 1, 31), "6.3"), (date(2026, 2, 28), "4.5"), (date(2026, 5, 31), "6.1"),
                                                               (date(2026, 9, 30), "7.8"), (date(2026, 11, 30), "8.4")]
    assert parse_nso_report(text, field="retail_real_ytd_prior") == [(date(2026, 1, 31), "6.5"), (date(2026, 2, 28), "6.8"), (date(2026, 9, 30), "7.2"),
                                                                     (date(2026, 11, 30), "6.8")]


def test_real_retail_sales_are_read_with_the_monthly_reports():
    from investment_agent.market.leading import load_indicators
    specs = {i["id"]: i for i in load_indicators()}
    assert specs["vn_retail_real_ytd"]["source"] == {"kind": "nso_report", "field": "retail_real_ytd", "manual_fallback": True}
    assert specs["vn_retail_real_ytd_prior"]["source"]["field"] == "retail_real_ytd_prior"


def test_the_quarter_reports_give_the_unemployment_rate_of_working_age_owner_21_12_2026():
    """Each quarter's report or press release: "Tỷ lệ thất nghiệp trong độ tuổi lao động quý III/2026 là 2,22%", dated to the quarter's end.
    The rate since January ("chín tháng") and the youth rate are other figures and are never taken."""
    import json
    from investment_agent.market.leading import parse_nso_report
    posts = [
        _report_post("Báo cáo tình hình kinh tế – xã hội quý III và 9 tháng năm 2026",
                     "Tỷ lệ thất nghiệp của thanh niên chín tháng năm 2026 là 8,87%. Tỷ lệ thất nghiệp trong độ tuổi lao động quý III/2026 là 2,22%, "
                     "tương đương quý trước. Tỷ lệ thất nghiệp trong độ tuổi lao động chín tháng năm 2026 là 2,21%."),
        _report_post("Thông cáo báo chí về tình hình kinh tế – xã hội quý II và sáu tháng đầu năm 2026",
                     "Tỷ lệ thất nghiệp duy trì ở mức 2,22%. Tỷ lệ thất nghiệp trong độ tuổi lao động [27] quý II/2026 là 2,23%, trong đó khu vực thành thị là 2,49%."),
        _report_post("Báo cáo tình hình kinh tế – xã hội quý I năm 2026", "tỷ lệ thất nghiệp của thanh niên (từ 15-24 tuổi) quý I/2026 là 8,86%"),
        _report_post("Thông cáo báo chí tình hình kinh tế – xã hội quý I năm 2026",
                     "Tỷ lệ thất nghiệp trong độ tuổi lao động [29] quý I/2026 là 2,21%, hầu như không thay đổi so với quý trước"),
        _report_post("Một số nét chính tình hình kinh tế – xã hội quý III và 9 tháng năm 2026",
                     "Tỷ lệ thất nghiệp trong độ tuổi lao động quý III/2026 là 9,99%"),  # a summary post is not read
    ]
    text = json.dumps(posts, ensure_ascii=False)
    assert parse_nso_report(text, field="unemployment") == [(date(2026, 3, 31), "2.21"), (date(2026, 6, 30), "2.23"), (date(2026, 9, 30), "2.22")]
    from investment_agent.market.leading import load_indicators
    spec = next(i for i in load_indicators() if i["id"] == "vn_unemployment")
    assert spec["source"] == {"kind": "nso_report", "field": "unemployment", "manual_fallback": True}


def test_before_the_treasury_opens_the_new_years_file_last_years_is_read_owner_27_12_2026(tmp_path):
    """The file of 2027 answered 404 on 27/12/2026, and FRED, the fallback, refuses about half the time."""
    from investment_agent.market.leading import TREASURY_CSV, TREASURY_CURVES
    asked = []

    def get(url):
        asked.append(url)
        if "treasury.gov" in url and "2027" not in url:
            return TREASURY_REAL.replace("11/19/2026", "12/31/2026")
        raise _status_error(url, 404)
    spec = next(i for i in load_indicators() if i["id"] == "us10y_real")
    assert fetch_auto([spec], MacroStore(tmp_path), get=get, today=date(2027, 1, 4), sleep=lambda s: None) == {"us10y_real": "ok"}
    assert asked == [TREASURY_CSV.format(year=y, curve=TREASURY_CURVES["real"]) for y in (2027, 2026)]
    assert MacroStore(tmp_path).read("us10y_real")[-1]["date"] == "2026-12-31"
    late = fetch_auto([spec], MacroStore(tmp_path / "later"), get=get, today=date(2027, 1, 11), sleep=lambda s: None)
    assert late["us10y_real"].startswith("error")  # by then the new file must be there: its absence is told, not hidden
