from datetime import date

from fastapi.testclient import TestClient

from investment_agent.api.app import create_app
from investment_agent.api.auth import InternalAuthSettings
from investment_agent.market.leading import MacroStore
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import SECRET, TOKEN, Clock, call


def client(tmp_path, clock, repo=True):
    app = create_app(InternalAuthSettings("owner-1", TOKEN, SECRET), clock=clock,
                     personal_repository=PersonalRepository("owner-1", MemoryDocumentStore()) if repo else None, data_dir=tmp_path)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))


def test_macro_lists_every_indicator(tmp_path):
    clock = Clock()
    MacroStore(tmp_path).upsert("us10y", [(date(2026, 10, 21), "4.91"), (date(2026, 10, 23), "4.96")], entry="auto")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro").json()
    rows = {r["id"]: r for r in body["rows"]}
    assert len(rows) == 42 and {"us10y_real", "vn_real_deposit"} <= set(rows) and "us_core_cpi_yoy" in rows and rows["us10y"]["assessment"] == "Xấu" and rows["vn_pmi"]["value"] is None


def test_owner_enters_a_manual_value_with_its_source(tmp_path):
    clock = Clock()
    c = client(tmp_path, clock)
    r = call(c, clock, "POST", "/internal/macro/vn_pmi/observations", {"month": "2026-10", "value": "51,9", "source_url": "https://example.vn/pmi"})
    assert r.status_code == 200 and r.json() == {"indicator": "vn_pmi", "date": "2026-10-31", "value": "51.9"}  # a monthly figure: the month's end
    assert MacroStore(tmp_path).read("vn_pmi")[-1]["entry"] == "manual"


def test_a_monthly_figure_is_entered_by_month_never_by_the_day_it_was_typed(tmp_path):
    clock = Clock()  # 2027-01-15
    c = client(tmp_path, clock)
    by_day = call(c, clock, "POST", "/internal/macro/vn_pmi/observations", {"date": "2026-10-25", "value": "51,9"})
    assert by_day.status_code == 422 and by_day.json()["code"] == "month_required"
    assert call(c, clock, "POST", "/internal/macro/vn_pmi/observations", {"month": "2027-01", "value": "51"}).json()["code"] == "future_date"  # not over yet
    assert call(c, clock, "POST", "/internal/macro/vn_pmi/observations", {"month": "2026-13", "value": "51"}).status_code == 422
    daily = call(c, clock, "POST", "/internal/macro/deposit_12m/observations", {"month": "2026-10", "value": "5"})
    assert daily.status_code == 422 and daily.json()["code"] == "date_required"  # a daily figure keeps its day
    rows = {r["id"]: r for r in call(c, clock, "GET", "/internal/macro").json()["rows"]}
    assert rows["vn_pmi"]["period"] == "month" and rows["deposit_12m"]["period"] is None


def test_manual_entry_is_refused_for_automatic_or_unknown_indicators_and_bad_input(tmp_path):
    clock = Clock()
    c = client(tmp_path, clock)
    assert call(c, clock, "POST", "/internal/macro/us10y/observations", {"date": "2026-10-01", "value": "4"}).status_code == 409
    assert call(c, clock, "POST", "/internal/macro/nope/observations", {"date": "2026-10-01", "value": "4"}).status_code == 404
    assert call(c, clock, "POST", "/internal/macro/vn_pmi/observations", {"month": "2099-01", "value": "4"}).status_code == 422
    assert call(c, clock, "POST", "/internal/macro/vn_pmi/observations", {"month": "2026-10", "value": "abc"}).status_code == 422
    assert call(c, clock, "POST", "/internal/macro/vn_pmi/observations",
                {"month": "2026-10", "value": "4", "source_url": "javascript:alert(1)"}).status_code == 422


def test_macro_without_personal_store_is_unavailable(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, clock, repo=False), clock, "GET", "/internal/macro").status_code == 503


def test_scraped_indicators_also_accept_a_manual_value(tmp_path):
    clock = Clock()
    c = client(tmp_path, clock)
    assert call(c, clock, "POST", "/internal/macro/deposit_12m/observations", {"date": "2026-10-01", "value": "9,55"}).status_code == 200


def test_rate_cycle_uses_the_us_as_a_labelled_reference_until_vietnam_has_six_months(tmp_path):
    clock = Clock()  # 2027-01-15
    store = MacroStore(tmp_path)
    store.upsert("deposit_12m", [(date(2026, 10, 25), "5.63"), (date(2027, 1, 14), "5.60")], entry="auto")
    store.upsert("fed_effr", [(date(2026, 7, 1), "4.33"), (date(2027, 1, 14), "3.80")], entry="auto")
    store.upsert("us10y", [(date(2026, 7, 1), "4.40"), (date(2027, 1, 14), "4.30")], entry="auto")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/cycle").json()
    assert body["basis"] == "us_reference" and body["phase"] == "down"
    assert body["vietnam_since"] == "2026-10-25" and body["vietnam_ready_on"] == "2027-04-25"


def test_macro_chain_reads_the_stored_series_and_the_vn_index(tmp_path):
    from datetime import datetime
    from investment_agent.market.series import SeriesStore
    clock = Clock()  # 2027-01-15
    store = MacroStore(tmp_path)
    store.upsert("wti", [(date(2026, 12, 1), "100"), (date(2027, 1, 14), "90")], entry="auto")
    store.upsert("foreign_net", [(date(2027, 1, 13), "300"), (date(2027, 1, 14), "120.5")], entry="auto")
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2026, 12, 10), "1600"), (datetime(2027, 1, 14), "1700")])
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/chain").json()
    n = {x["id"]: x for x in body["nodes"]}
    assert (n["oil"]["direction"], n["oil"]["effect"]) == ("down", "support")
    assert (n["foreign"]["direction"], n["foreign"]["latest"]["value"]) == ("buy", "420.5")
    assert (n["vnindex"]["direction"], n["vnindex"]["latest"]["value"]) == ("up", "1700")
    assert body["missing"] == ["fuel", "inflation", "liquidity", "rates"]
    assert body["cash_rich"] == []  # no watched ticker with statements here



def test_a_session_figure_is_refused_on_a_day_without_a_session_with_the_nearest_one_named(tmp_path):
    clock = Clock()  # 2027-01-15
    c = client(tmp_path, clock)
    sunday = call(c, clock, "POST", "/internal/macro/vn10y/observations", {"date": "2026-10-25", "value": "4,58"})
    assert sunday.status_code == 422 and sunday.json()["code"] == "not_a_session"
    assert sunday.json()["message"] == "Ngày 25/10/2026 là ngày nghỉ, không có phiên giao dịch: chọn phiên gần nhất (23/10/2026)."
    holiday = call(c, clock, "POST", "/internal/macro/vn_interbank_on/observations", {"date": "2026-09-02", "value": "4"})
    assert holiday.json()["code"] == "not_a_session" and "28/08/2026" in holiday.json()["message"]  # 31/8–2/9 off on HOSE's calendar
    assert call(c, clock, "POST", "/internal/macro/vn10y/observations", {"date": "2026-10-23", "value": "4,49"}).status_code == 200
    # a year without HOSE's calendar: weekends only
    assert call(c, clock, "POST", "/internal/macro/vn10y/observations", {"date": "2027-01-09", "value": "4"}).json()["message"].endswith("(08/01/2027).")
    assert call(c, clock, "POST", "/internal/macro/vn10y/observations", {"date": "2027-01-11", "value": "4"}).status_code == 200
    # the central rate is published on weekends too: not checked
    assert call(c, clock, "POST", "/internal/macro/usd_vnd_central/observations", {"date": "2026-10-25", "value": "25100"}).status_code == 200
    rows = {r["id"]: r for r in call(c, clock, "GET", "/internal/macro").json()["rows"]}
    assert rows["vn10y"]["period"] == "session" and rows["usd_vnd_central"]["period"] is None


def test_the_us_macro_calendar_lists_the_coming_events_in_vietnam_time(tmp_path):
    import json
    clock = Clock()  # 2027-01-15
    (tmp_path / "macro").mkdir(exist_ok=True)
    (tmp_path / "macro" / "us-calendar.json").write_text(json.dumps({"updated_on": "2027-01-15", "errors": [], "events": [
        {"kind": "fomc", "et": "2027-01-27T14:00:00-05:00", "detail": "Two-day meeting, January 26 - 27",
         "source": "https://www.federalreserve.gov/newsevents/2027-january.htm"},
        {"kind": "cpi", "et": "2027-01-13T08:30:00-05:00", "detail": "December 2026", "source": "https://www.bls.gov/schedule/news_release/cpi.htm"}]}),
        encoding="utf-8")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/us-calendar").json()
    assert body["updated_on"] == "2027-01-15"
    assert [(e["on"], e["at"], e["text"]) for e in body["events"]] == [("2027-01-28", "02:00", "Fed công bố quyết định lãi suất (họp 26–27/1)")]


def test_the_week_chain_reads_us_inflation_rates_dxy_gold_and_the_dong(tmp_path):
    import json
    from datetime import timedelta
    clock = Clock()  # 2027-01-15
    store, today = MacroStore(tmp_path), date(2027, 1, 15)
    store.upsert("us_cpi_yoy", [(date(2026, 11, 1), "3.4"), (date(2026, 12, 1), "3.7")], entry="auto")
    store.upsert("us10y", [(today - timedelta(days=8), "4.1"), (today, "4.3")], entry="auto")
    store.upsert("dxy", [(today - timedelta(days=8), "101"), (today, "103.38")], entry="auto")
    store.upsert("usd_vnd_vcb", [(today - timedelta(days=8), "26300"), (today, "26302")], entry="auto")
    (tmp_path / "gold-price-history.json").write_text(json.dumps({"Vàng miếng SJC": {"2027-01-07": "13900000", "2027-01-15": "13450000"}}),
                                                     encoding="utf-8")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/us-chain").json()
    assert body["mode"] == "tightening" and body["with"] == ["us_rates", "dxy", "gold"] and body["flat"] == ["usd_vnd"]
    gold = {n["id"]: n for n in body["nodes"]}["gold"]
    assert gold["label"] == "Vàng miếng SJC (giá mua vào của Phú Quý)" and gold["unit"] == "đ/chỉ" and gold.get("premium") is None


def test_the_week_chain_takes_the_world_gold_price_once_a_week_of_it_is_kept_and_shows_the_sjc_gap(tmp_path):
    import json
    from datetime import timedelta
    clock = Clock()  # 2027-01-15
    store, today = MacroStore(tmp_path), date(2027, 1, 15)
    store.upsert("xau_usd", [(today - timedelta(days=8), "3950"), (today, "3875.47")], entry="auto")
    store.upsert("usd_vnd_vcb", [(today - timedelta(days=8), "25900"), (today, "25950")], entry="auto")
    (tmp_path / "gold-price.json").write_text(json.dumps({"as_of": "2027-01-15T18:00:00+07:00", "unit": "chỉ",
                                                          "kinds": {"Vàng miếng SJC": {"buy": "13450000", "sell": "13750000"}}}), encoding="utf-8")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/us-chain").json()
    gold = {n["id"]: n for n in body["nodes"]}["gold"]
    assert gold["unit"] == "USD/oz" and gold["label"] == "Giá vàng thế giới XAU/USD (gold-api.com)" and gold["direction"] == "down"
    assert gold["premium"]["world_per_chi"] == "12125065" and gold["premium"]["gap_pct"] == "0.1340"


def test_the_sjc_gap_history_and_the_owners_threshold(tmp_path):
    clock = Clock()
    MacroStore(tmp_path).upsert("sjc_gap_pct", [(date(2027, 1, 14), "13.10"), (date(2027, 1, 15), "13.35")], entry="auto")
    c = client(tmp_path, clock)
    body = call(c, clock, "GET", "/internal/macro/sjc-gap").json()
    assert body["points"] == [{"date": "2027-01-14", "value": "13.10"}, {"date": "2027-01-15", "value": "13.35"}]
    assert body["threshold"] is None and body["version"] == 0
    saved = call(c, clock, "PUT", "/internal/macro/sjc-gap", {"threshold": "12,5", "expected_version": 0, "request_id": "g1"}).json()
    assert saved["threshold"] == "12.5" and saved["version"] == 1
    bad = call(c, clock, "PUT", "/internal/macro/sjc-gap", {"threshold": "-3", "expected_version": 1, "request_id": "g2"})
    assert bad.status_code == 422
    off = call(c, clock, "PUT", "/internal/macro/sjc-gap", {"threshold": None, "expected_version": 1, "request_id": "g3"}).json()
    assert off["threshold"] is None


def test_the_gold_prices_by_day_are_served(tmp_path):
    import json
    clock = Clock()
    (tmp_path / "gold-price-ngoc-thinh.json").write_text(json.dumps({"as_of": "2027-01-15T15:56:00+07:00", "kinds": {"Ngọc Thịnh: Nhẫn": {"buy": "100", "sell": "110"}}}), encoding="utf-8")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/gold-prices").json()
    assert body["rows"][0]["spread_ratio"] == "0.100" and body["series"] == []


def test_the_asian_markets_last_read_is_served_with_its_line(tmp_path):
    import json
    clock = Clock()
    (tmp_path / "macro").mkdir(exist_ok=True)
    (tmp_path / "macro" / "asia-indices.json").write_text(json.dumps({"status": "ok", "read_at": "2027-01-15T15:32:00+07:00", "seen": {}, "rows": [
        {"code": "HANGSENG", "name": "Hang Seng", "price": "23637.6", "change_pct": "-0.0155", "unchanged_since": None, "fred_date": None}]}),
        encoding="utf-8")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/asia").json()
    assert body["rows"][0]["code"] == "HANGSENG" and "seen" not in body
    assert body["line"] == "Châu Á (VNDirect, đọc 15:32 15/01): Hang Seng −1,55%"
    empty = call(client(tmp_path / "x", clock), clock, "GET", "/internal/macro/asia").json()
    assert empty == {"status": "missing", "line": None}


def test_the_sjc_gap_section_carries_the_gold_drawdowns_and_the_thirty_day_pass_through(tmp_path):
    import json
    from investment_agent.market.series import SeriesStore
    clock = Clock()  # 15/01/2027
    from datetime import datetime
    SeriesStore(tmp_path / "trend-sources").upsert("GOLD-1d", [(datetime(2026, 1, 28), "5534.2"), (datetime(2027, 1, 14), "3600")])
    (tmp_path / "gold-price-history.json").write_text(json.dumps({"Vàng miếng SJC": {"2026-12-14": "15000000", "2027-01-15": "14000000"},
                                                                  "Nhẫn tròn Phú Quý 999.9": {"2027-01-15": "1"}}), encoding="utf-8")
    store = MacroStore(tmp_path)
    store.upsert("xau_usd", [(date(2026, 12, 14), "4000"), (date(2027, 1, 15), "3600")], entry="auto")
    store.upsert("usd_vnd_vcb", [(date(2026, 12, 12), "26000"), (date(2027, 1, 15), "26000")], entry="auto")
    moves = call(client(tmp_path, clock), clock, "GET", "/internal/macro/sjc-gap").json()["moves"]
    assert (moves["world"]["peak"], moves["world"]["peak_date"], moves["world"]["change"], moves["world"]["stale"]) == ("5534.2", "2026-01-28", "-0.3495", False)
    assert (moves["sjc"]["since"], moves["sjc"]["peak"], moves["sjc"]["change"]) == ("2026-12-14", "15000000", "-0.0667")
    assert (moves["pass_through"]["from"], moves["pass_through"]["to"], moves["pass_through"]["sjc_change"],
            moves["pass_through"]["world_change"]) == ("2026-12-14", "2027-01-15", "-0.0667", "-0.1000")


def test_the_gold_moves_say_what_is_missing(tmp_path):
    clock = Clock()
    moves = call(client(tmp_path, clock), clock, "GET", "/internal/macro/sjc-gap").json()["moves"]
    assert moves["world"]["missing"] == moves["sjc"]["missing"] == moves["pass_through"]["missing"] == "no_data"


def test_macro_signals_show_each_light(tmp_path):
    """Đèn tín hiệu rủi ro vĩ mô (spec 21/11/2026), read on the clock's day (2027-01-15)."""
    clock = Clock()
    store = MacroStore(tmp_path)
    store.upsert("factor_oil", [(date(2026, 12, 1), "100"), (date(2027, 1, 14), "121")], entry="auto")
    store.upsert("vn_interbank_on", [(date(2027, 1, 14), "5.5")], entry="auto")
    store.upsert("foreign_net", [(date(2026, 12, 30), "-5")], entry="auto")  # 16 days old
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/signals").json()
    lights = {s["id"]: s for s in body["signals"]}
    assert [s["id"] for s in body["signals"]] == ["oil", "usd", "fx_gap", "fx_ceiling", "us10y", "foreign", "interbank", "pe", "pmi"]
    assert (lights["oil"]["level"], lights["interbank"]["level"], lights["usd"]["level"], lights["foreign"]["level"]) == \
        ("red", "yellow", "missing", "stale")


def test_the_us_indices_are_served_with_their_session_dates(tmp_path):
    clock = Clock()  # 15/01/2027
    MacroStore(tmp_path).upsert("us_sp500", [(date(2027, 1, 13), "6100"), (date(2027, 1, 14), "6200")], entry="auto")
    out = call(client(tmp_path, clock), clock, "GET", "/internal/macro/us").json()
    assert out["source"] == "FRED" and [r["name"] for r in out["rows"]] == ["S&P 500"]
    assert out["rows"][0]["date"] == "2027-01-14" and out["rows"][0]["day_pct"] == "0.0164" and out["rows"][0]["stale"] is False

def test_the_fed_path_shows_the_latest_projections_against_the_range_and_effr(tmp_path):
    import json
    clock = Clock()  # 2027-01-15
    MacroStore(tmp_path).upsert("fed_effr", [(date(2027, 1, 14), "4.13")], entry="auto")
    year = lambda y, m: {"year": y, "median": m, "low": None, "high": None, "gdp": None, "pce": None, "core_pce": None,  # noqa: E731
                         "unemployment": None}
    (tmp_path / "macro").mkdir(exist_ok=True)
    (tmp_path / "macro" / "fed-path.json").write_text(json.dumps({
        "updated_on": "2027-01-15", "source": "https://fred.stlouisfed.org/release/tables?rid=326",
        "target": {"date": "2026-12-10", "lower": "4.00", "upper": "4.25"}, "told": "2026-12-09",
        "projections": [{"date": "2026-09-16", "longer_run": "3.2", "years": [year(2026, "4.1"), year(2027, "4.1")]},
                        {"date": "2026-12-09", "longer_run": "3.4", "years": [year(2026, "4.1"), year(2027, "4.6")]}]}), encoding="utf-8")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/fed-path").json()
    assert body["date"] == "2026-12-09" and body["effr"] == {"date": "2027-01-14", "value": "4.13"}
    assert [(y["year"], y["median"], y["previous"], y["steps"]) for y in body["years"]] == [(2026, "4.1", "4.1", 0), (2027, "4.6", "4.1", 2)]


def test_the_fed_path_says_it_is_not_read_yet(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, clock), clock, "GET", "/internal/macro/fed-path").json() == {"status": "missing"}


def test_gdp_shows_the_years_and_the_forecasts_the_owner_saves(tmp_path):
    import json
    clock = Clock()
    c = client(tmp_path, clock)
    (tmp_path / "macro").mkdir(exist_ok=True)
    (tmp_path / "macro" / "vn-gdp.json").write_text(json.dumps({"updated_on": "2027-01-15", "lastupdated": "2026-11-11", "years": [
        {"year": 1996, "value": "9.34"}, {"year": 2022, "value": "8.54"}, {"year": 2025, "value": "8.02"}]}), encoding="utf-8")
    body = call(c, clock, "GET", "/internal/macro/gdp").json()
    assert body["version"] == 0 and body["latest"]["rank"] == 3 and body["forecasts"] == []
    assert body["nguyen_tac_vang"]["ly_do"] == "Chưa có năm nào đủ cả GDP và 12 tháng CPI trong kho"  # MAI buổi 1 (19/12/2026)
    MacroStore(tmp_path).upsert("wb_vn_cpi_yoy", [(date(2025, m, 28), "3.3") for m in range(1, 13)], entry="auto")
    rule = call(c, clock, "GET", "/internal/macro/gdp").json()["nguyen_tac_vang"]
    assert rule["nam"] == [{"nam": 2025, "gdp": "8.02", "cpi": "3.3", "chenh": "4.72", "bao_mon": False}]
    entry = {"id": "wb27", "indicator": "gdp", "year": 2027, "value": "8,6", "source_name": "World Bank", "source_url": None, "published": "2026-12-10"}
    saved = call(c, clock, "PUT", "/internal/macro/gdp-forecasts", {"forecasts": [entry], "expected_version": 0}).json()
    assert saved["version"] == 1 and saved["forecasts"][0]["value"] == "8.6" and saved["forecasts"][0]["highest_since"]["year"] == 1996
    stale = call(c, clock, "PUT", "/internal/macro/gdp-forecasts", {"forecasts": [], "expected_version": 0})
    assert stale.status_code == 409 and stale.json()["code"] == "version_conflict"
    bad = call(c, clock, "PUT", "/internal/macro/gdp-forecasts", {"forecasts": [{**entry, "source_name": ""}], "expected_version": 1})
    assert bad.status_code == 422


def test_gdp_compares_the_year_to_date_average_cpi_with_the_target_the_owner_saves(tmp_path):
    # CPI bình quân so với chỉ tiêu (MAI buổi 1, owner 19/12/2026)
    clock = Clock()
    c = client(tmp_path, clock)
    body = call(c, clock, "GET", "/internal/macro/gdp").json()
    assert body["lam_phat_chi_tieu"]["ly_do"] == "Chưa có CPI bình quân từ đầu năm của Cục Thống kê trong kho"
    assert body["indicators"]["cpi_target"] == "Chỉ tiêu lạm phát"
    MacroStore(tmp_path).upsert("vn_cpi_avg_ytd", [(date(2026, 11, 30), "4.44")], entry="auto")
    MacroStore(tmp_path).upsert("vn_core_cpi_avg_ytd", [(date(2026, 11, 30), "4.19")], entry="auto")
    target = {"id": "qh26", "indicator": "cpi_target", "year": 2026, "value": "4,5", "source_name": "Nghị quyết Quốc hội", "source_url": None,
              "published": "2025-11-13"}
    assert call(c, clock, "PUT", "/internal/macro/gdp-forecasts", {"forecasts": [target], "expected_version": 0}).status_code == 200
    row = call(c, clock, "GET", "/internal/macro/gdp").json()["lam_phat_chi_tieu"]["nam"][0]
    assert (row["nam"], row["so_thang"], row["cpi_binh_quan"], row["lam_phat_co_ban"], row["chi_tieu"], row["chenh"], row["vuot"]) == \
        (2026, 11, "4.44", "4.19", "4.5", "-0.06", False)
    body = call(c, clock, "GET", "/internal/macro/gdp").json()
    assert body["nguyen_tac_vang"]["chi_tieu"] is None  # no GDP target yet
    gdp = {**target, "id": "qh26g", "indicator": "gdp_target", "value": "10"}
    assert call(c, clock, "PUT", "/internal/macro/gdp-forecasts", {"forecasts": [target, gdp], "expected_version": 1}).status_code == 200
    rule = call(c, clock, "GET", "/internal/macro/gdp").json()["nguyen_tac_vang"]
    assert (rule["chi_tieu"]["chenh_chi_tieu"], rule["chi_tieu"]["chenh_thuc_te"], rule["chi_tieu"]["so_thang"]) == ("5.5", "5.56", 11)


def test_the_phase_reads_vn_index_and_the_rate_cycle(tmp_path):
    from datetime import datetime

    from investment_agent.market.series import SeriesStore
    clock = Clock()  # 2027-01-15
    SeriesStore(tmp_path / "trend-sources").upsert("VNINDEX-1d", [(datetime(2026, 12, 31), "1700"), (datetime(2027, 1, 10), "1800"),
                                                                  (datetime(2027, 1, 14), "1620")])
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/phase").json()
    assert body["year"]["change"] == "-0.0471" and body["deepest"]["depth"] == "-0.1000" and body["band"] == "correction"
    assert body["rates"] == {"basis": None, "phase": None}


def test_the_phase_without_vn_index_says_so(tmp_path):
    clock = Clock()
    assert call(client(tmp_path, clock), clock, "GET", "/internal/macro/phase").json() == {"status": "missing"}


def test_indicator_groups_sort_the_vietnam_series_by_the_lesson_owner_19_12_2026(tmp_path):
    """Chỉ báo Dẫn dắt / Trùng / Trễ (MAI buổi 1) on Vĩ mô."""
    clock = Clock()
    c = client(tmp_path, clock)
    MacroStore(tmp_path).upsert("vn_cpi_yoy", [(date(2026, 10, 31), "5.09"), (date(2026, 11, 30), "3.14")], entry="auto")
    body = call(c, clock, "GET", "/internal/macro/indicator-groups").json()
    late = {r["ma"]: r for r in body["nhom"][2]["chi_bao"]}
    assert body["nhom"][2]["ma"] == "tre" and late["vn_cpi_yoy"]["gia_tri"] == "3.14" and late["vn_cpi_yoy"]["huong"] == "giam"
    assert late["gdp"]["ly_do"] == "Chưa có số trong kho"


def test_transmission_shows_the_short_long_spread_and_the_label_from_the_owner_s_threshold(tmp_path):
    """Lãi suất ngắn–dài và truyền dẫn tiền tệ (MAI buổi 1, bước 4 và 5, owner 19/12/2026) on Vĩ mô."""
    from datetime import timedelta
    clock = Clock()  # 2027-01-15
    c = client(tmp_path, clock)
    body = call(c, clock, "GET", "/internal/macro/transmission").json()
    assert body["lai_suat_ngan_dai"]["ly_do"].startswith("Chưa có ngày nào") and body["truyen_dan"]["nhan"] is None
    days = [date(2026, 12, 1) + timedelta(days=i) for i in range(25)]
    MacroStore(tmp_path).upsert("vn10y", [(d, "4.45") for d in days], entry="auto")
    MacroStore(tmp_path).upsert("vn_interbank_on", [(d, "2.16") for d in days], entry="auto")
    MacroStore(tmp_path).upsert("vn_interbank_1m", [(d, str(6 + i * 0.1)[:4]) for i, d in enumerate(days)], entry="auto")
    body = call(c, clock, "GET", "/internal/macro/transmission").json()
    assert body["lai_suat_ngan_dai"]["moi_nhat"]["chenh_mot_thang"] == "-3.95" and body["lai_suat_ngan_dai"]["canh_bao"]
    assert body["truyen_dan"]["nhan"] == "thắt chặt" and body["truyen_dan"]["lien_ngan_hang"]["mot_thang"]["thay_doi"] == "2"


def test_transmission_sets_credit_against_m2_and_m2_against_the_owner_s_targets(tmp_path):
    """Tín dụng, tiền mặt và thước đo Fisher (MAI buổi 3, owner 19/12/2026) on Vĩ mô."""
    clock = Clock()
    c = client(tmp_path, clock)
    store = MacroStore(tmp_path)
    store.upsert("m2_vn", [(date(2025, 12, 31), "20000000"), (date(2026, 9, 30), "21600000")], entry="auto")
    store.upsert("vn_credit_ytd", [(date(2026, 9, 30), "11.5")], entry="auto")
    store.upsert("vn_cash_m2", [(date(2026, 9, 30), "9.4")], entry="auto")
    body = call(c, clock, "GET", "/internal/macro/transmission").json()
    assert body["tin_dung_tien_mat"]["tin_dung"]["so_sanh"]["chenh"] == "3.5" and body["tin_dung_tien_mat"]["tien_mat"]["ty_le"] == "9.4"
    assert body["fisher"]["ly_do"].startswith("Chưa nhập chỉ tiêu GDP năm 2026")
    row = {"id": "a1", "indicator": "gdp_target", "year": 2026, "value": "10", "source_name": "Nguồn thử", "published": "2026-01-10"}
    rows = [row, {**row, "id": "a2", "indicator": "cpi_target", "value": "4.5"}]
    assert call(c, clock, "PUT", "/internal/macro/gdp-forecasts", {"forecasts": rows, "expected_version": 0}).status_code == 200
    body = call(c, clock, "GET", "/internal/macro/transmission").json()
    assert body["fisher"]["muc_tham_chieu"] == "14.5" and body["fisher"]["nhan"] is None


def test_the_corridor_sets_overnight_money_against_the_refinancing_rate(tmp_path):
    """Hành lang lãi suất điều hành (MAI buổi 3, owner 19/12/2026) on Vĩ mô."""
    from datetime import timedelta

    from investment_agent.market.policy_rates import PolicyRateStore
    clock = Clock()
    c = client(tmp_path, clock)
    assert call(c, clock, "GET", "/internal/macro/corridor").json() == {"ly_do": "Chưa có lãi suất tái cấp vốn trong kho"}
    rate = {"value": "4.5", "decision": "1/QĐ-NHNN", "decided": "2023-06-16", "applied": "2023-06-19"}
    PolicyRateStore(tmp_path).add("rates", {"refinancing": rate, "discount": {**rate, "value": "3"}})
    MacroStore(tmp_path).upsert("vn_interbank_on", [(date(2026, 12, 1) + timedelta(days=i), "5") for i in range(20)], entry="auto")
    body = call(c, clock, "GET", "/internal/macro/corridor").json()
    assert (body["nhan"], body["so_phien_vuot"], body["tai_chiet_khau"]["value"]) == ("căng thẳng", 20, "3")


def test_the_budget_is_set_beside_the_monetary_label(tmp_path):
    """Tài khóa và phối hợp chính sách (MAI buổi 3, owner 19/12/2026) on Vĩ mô."""
    from datetime import timedelta

    from investment_agent.market.fiscal import FiscalStore
    clock = Clock()  # 2027-01-15
    c = client(tmp_path, clock)
    body = call(c, clock, "GET", "/internal/macro/fiscal").json()
    assert body["tai_khoa"]["ly_do"].startswith("Chưa có số thu chi") and body["phoi_hop"]["ly_do"] == "Chưa có nhãn tiền tệ và nhãn tài khóa"
    FiscalStore(tmp_path).upsert({"2026-11-30": {"thu": "2600", "chi": "2300.4", "chi_cung_ky": "12", "dau_tu_cung_ky": "15"}})
    MacroStore(tmp_path).upsert("vn_interbank_1m", [(date(2026, 12, 1) + timedelta(days=i), str(6 + i * 0.1)[:4]) for i in range(25)], entry="auto")
    body = call(c, clock, "GET", "/internal/macro/fiscal").json()
    assert (body["tai_khoa"]["can_doi"], body["phoi_hop"]["tien_te"], body["phoi_hop"]["tai_khoa"]) == ("299.6", "thắt chặt", "mở rộng")


def test_the_shocks_are_read_from_the_stored_quarters(tmp_path):
    """Bốn cú sốc cung – cầu (MAI buổi 3, owner 19/12/2026) on Vĩ mô."""
    from investment_agent.market.quarterly import QuarterStore
    clock = Clock()
    c = client(tmp_path, clock)
    assert call(c, clock, "GET", "/internal/macro/shocks").json()["ly_do_quy"] == "Chưa có GDP và CPI theo quý trong kho"
    QuarterStore(tmp_path).upsert({"2026-Q2": {"gdp": "6", "cpi": "5"}, "2026-Q3": {"gdp": "7", "cpi": "4"}})
    assert call(c, clock, "GET", "/internal/macro/shocks").json()["hien_tai"]["loai"] == "cung tích cực"


def test_the_cpi_basket_is_served_with_its_source(tmp_path):
    clock = Clock()
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/cpi-basket").json()
    assert len(body["nhom"]) == 13 and body["nam_goc"] == 2024


def test_the_summary_gathers_the_labels_and_marks_an_old_figure(tmp_path):
    """Bảng tóm tắt vĩ mô (spec 2026-12-20) on Vĩ mô: the same labels as the blocks below it."""
    from datetime import timedelta

    from investment_agent.market.fiscal import FiscalStore
    from investment_agent.market.quarterly import QuarterStore
    clock = Clock()  # 2027-01-15
    c = client(tmp_path, clock)
    empty = call(c, clock, "GET", "/internal/macro/summary").json()["dong"]
    assert len(empty) == 8 and all(r["nhan"] is None and r["ly_do"] and r["cu"] is False for r in empty)
    MacroStore(tmp_path).upsert("vn_interbank_1m", [(date(2026, 12, 1) + timedelta(days=i), str(6 + i * 0.1)[:4]) for i in range(25)], entry="auto")
    FiscalStore(tmp_path).upsert({"2026-11-30": {"chi_cung_ky": "12", "dau_tu_cung_ky": "15"}})
    QuarterStore(tmp_path).upsert({"2026-Q1": {"gdp": "6", "cpi": "5"}, "2026-Q2": {"gdp": "7", "cpi": "4"}})
    rows = {r["id"]: r for r in call(c, clock, "GET", "/internal/macro/summary").json()["dong"]}
    assert (rows["tien_te"]["nhan"], rows["tien_te"]["cu"]) == ("thắt chặt", True)  # the last session is 25/12, far over 3 sessions ago
    assert (rows["tai_khoa"]["nhan"], rows["tai_khoa"]["cu"]) == ("mở rộng", False)
    assert (rows["cu_soc"]["nhan"], rows["cu_soc"]["cu"]) == ("cung tích cực", True)  # the quarter ended 199 days ago


def test_the_summary_without_a_data_folder_is_unavailable():
    clock = Clock()
    assert call(client(None, clock), clock, "GET", "/internal/macro/summary").status_code == 503


def test_the_budget_block_carries_the_public_debt(tmp_path):
    """Nợ công (spec 2026-12-20) on Vĩ mô."""
    clock = Clock()
    debt = call(client(tmp_path, clock), clock, "GET", "/internal/macro/fiscal").json()["no_cong"]
    assert next(y for y in debt["nam"] if y["nam"] == 2024)["no_cong"] == ["34.0"]
    assert debt["nuoc_ngoai_khu_vuc_cong"]["ly_do"].startswith("Chưa đọc được")


def test_the_exchange_rate_pressure_is_read_from_the_stores(tmp_path):
    """Áp lực tỷ giá và cán cân thanh toán (MAI buổi 4, 20/12/2026) on Vĩ mô."""
    from datetime import timedelta

    from investment_agent.market.balance_of_payments import BopStore
    clock = Clock()
    c = client(tmp_path, clock)
    body = call(c, clock, "GET", "/internal/macro/fx-pressure").json()
    assert body["can_can"] == {"ly_do": "Chưa có cán cân thanh toán trong kho"} and body["ap_luc"]["nhan"] is None
    line = {k: "0" for k in ("hang_hoa", "dich_vu", "thu_nhap_dau_tu", "chuyen_giao", "von", "truc_tiep", "gian_tiep", "khac")}
    BopStore(tmp_path).add_quarters({"2026-Q1": {**line, "vang_lai": "2207", "tai_chinh": "764", "loi_sai_sot": "-4049", "tong_the": "-1078", "nhap_khau": "131645"}}, "IMF")
    days = [date(2026, 12, 1) + timedelta(days=i) for i in range(20)]
    MacroStore(tmp_path).upsert("vn_interbank_1w", [(d, "3") for d in days], entry="auto")
    MacroStore(tmp_path).upsert("sofr", [(d, "4.17") for d in days], entry="auto")
    body = call(c, clock, "GET", "/internal/macro/fx-pressure").json()
    assert (body["ap_luc"]["nhan"], body["chenh_lai_suat"]["so_phien_am"]) == ("áp lực, nghi găm giữ", 20)
    assert body["lam_phat"]["ly_do"].startswith("Chưa có tháng nào")
    MacroStore(tmp_path).upsert("vn_cpi_yoy", [(date(2026, 11, 30), "3.14")], entry="auto")
    MacroStore(tmp_path).upsert("us_cpi_yoy", [(date(2026, 11, 1), "3.68")], entry="auto")
    after = call(c, clock, "GET", "/internal/macro/fx-pressure").json()
    assert after["lam_phat"]["moi_nhat"]["chenh"] == "-0.54" and after["ap_luc"] == body["ap_luc"]  # background: the label does not move


def test_the_investment_clock_reads_the_shocks_and_the_sectors_years(tmp_path):
    """Đồng hồ đầu tư (MAI buổi 5, 20/12/2026) on Vĩ mô."""
    import json

    from investment_agent.market.price_history import PriceHistoryStore
    from investment_agent.market.quarterly import QuarterStore
    clock = Clock()
    c = client(tmp_path, clock)
    empty = call(c, clock, "GET", "/internal/macro/clock").json()
    assert empty["hien_tai"] is None and empty["nganh"] == [] and len(empty["cac_pha"]) == 4
    QuarterStore(tmp_path).upsert({"2026-Q2": {"gdp": "6", "cpi": "5"}, "2026-Q3": {"gdp": "7", "cpi": "4"}})
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"symbols": ["AAA"], "icb_codes": {"AAA": "8300"}, "icb_names": {"8300": "Ngân hàng"}}}),
                                                encoding="utf-8")
    PriceHistoryStore(tmp_path).save("AAA", {"closes": [["2024-12-31", "10"], ["2025-12-31", "12"]]})
    body = call(c, clock, "GET", "/internal/macro/clock").json()
    assert body["hien_tai"]["pha"] == "phục hồi" and [r["nganh"] for r in body["nganh"]] == ["Ngân hàng"]


def test_sector_impact_lists_each_group_of_variables_with_the_chains_it_reaches(tmp_path):
    """Sự kiện vĩ mô → ngành (MAI buổi 5 mục 8): the committed chains, with the raw reading for the page."""
    clock = Clock()
    c = client(tmp_path, clock)
    MacroStore(tmp_path).upsert("usd_vnd_vcb", [(date(2026, 9, 20), "25980"), (date(2026, 10, 21), "26250")], entry="auto")
    body = call(c, clock, "GET", "/internal/macro/sector-impact").json()
    assert [g["id"] for g in body["nhom"]] == ["lai_suat", "ty_gia", "gia_dau", "cau_trong_nuoc", "xuat_nhap_khau", "khac"]
    fx = body["nhom"][1]
    assert len(fx["dong"]) == 9 and fx["dong"][0]["trong_so"] == "chinh" and fx["dong"][0]["reading"]["kind"] == "ratio"


def test_the_clock_carries_the_value_chains_of_each_phase(tmp_path):
    """Đồng hồ đầu tư → Chuỗi giá trị (Chu kỳ ngành bước 4): every phase's lesson sectors with their chains."""
    clock = Clock()
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/clock").json()
    part = body["chuoi_theo_pha"]
    assert list(part["pha"]) == ["phục hồi", "tăng nóng", "đình lạm", "suy thoái"] and part["pha_mac_dinh"] is None
    bank = part["pha"]["phục hồi"][0]
    assert bank["nganh"] == "Ngân hàng" and [c["ten"] for c in bank["chuoi"]] == ["Ngân hàng"]
    assert set(bank["chuoi"][0]["ty_trong"]) == {"tot", "xau", "trung_tinh", "chua_danh_gia"}


def test_customs_table_lists_every_series_with_the_chains_that_read_it(tmp_path):
    """Xuất nhập khẩu theo tháng (Hải quan) on Vĩ mô (owner, 21/12/2026): rows from the store, chains from the committed config."""
    clock = Clock()
    MacroStore(tmp_path).upsert("vn_export_rubber_qty", [(date(2026, 11, 30), "149763")], entry="auto",
                                source_url="https://files.customs.gov.vn/x.pdf")
    body = call(client(tmp_path, clock), clock, "GET", "/internal/macro/customs").json()
    rows = {r["id"]: r for r in body["dong"]}
    assert len(rows) == 9 and body["thang"] == ["2026-11-30"]
    assert rows["vn_export_rubber_qty"]["so"] == ["149763"] and rows["vn_export_rubber_qty"]["chuoi"] == ["Cao su tự nhiên"]
    assert rows["vn_export_steel_qty"]["chuoi"] == ["Thép", "Tôn mạ"] and rows["vn_import_pharma"]["ly_do"] == "chưa có số trong kho"


def test_the_war_block_reads_the_kept_headlines_and_asks_the_live_source_once_a_minute(tmp_path, monkeypatch):
    """Chiến sự (spec 2027-01-02-nhac-chien-su-design.md) on Vĩ mô."""
    import json

    from investment_agent.market import war_board
    asked = []
    monkeypatch.setattr(war_board, "fetch_live", lambda url: asked.append(url) or json.dumps({"last": "10"}))
    clock = Clock()
    c = client(tmp_path, clock)
    body = call(c, clock, "GET", "/internal/macro/war").json()
    assert body["headlines"] == [] and [r["value"] for r in body["prices"] if r["live"]] == ["10", "10"]
    call(c, clock, "GET", "/internal/macro/war")
    assert len(asked) == 2
