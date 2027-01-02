"""MCP dữ liệu công khai: synthetic files only; the server reads data/ and nothing personal."""

import ast
import json
from datetime import date, datetime, timezone
from pathlib import Path

import anyio
import pytest

from investment_agent.market.calendar import TradingCalendar
from investment_agent.market.prices import PriceBar, PriceStore, ingest
from investment_agent.public_tools import PublicData

SRC = Path(__file__).resolve().parents[1] / "src" / "investment_agent"
CAL = TradingCalendar(version="cal-test", source="synthetic", holidays=frozenset(), first=date(2026, 8, 3), last=date(2026, 12, 31))
OBSERVED = datetime(2026, 10, 24, 10, tzinfo=timezone.utc)


def write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def bar(entity, day, price):
    return PriceBar.model_validate({"entity_id": entity, "session_date": day, "open": str(price), "high": str(price + 100),
                                    "low": str(price - 100), "close": str(price), "volume": 1000, "currency": "POINT" if entity == "VNINDEX" else "VND",
                                    "source_id": "fixture", "observed_at": OBSERVED.isoformat(), "provenance_mode": "synthetic"})


@pytest.fixture
def data(tmp_path):
    write(tmp_path / "hose-listing.json", {"at": "2026-11-24T13:00:00+00:00", "listing": {"symbols": ["AAA", "BBB"]}})
    write(tmp_path / "industries.json", {"as_of": "2026-11-25", "source": "vndirect:finfo", "sectors": {"AAA": "Ngân hàng"}})
    write(tmp_path / "index-groups.json", {"as_of": "2026-11-23", "source": "vndirect:finfo", "groups": {"VN30": ["AAA"], "VN100": ["AAA", "BBB"]}})
    write(tmp_path / "statements" / "BBB.json", {"symbol": "BBB", "fetched_at": "2026-11-20T00:00:00+00:00", "source": "vndirect:finfo",
                                                 "quarters": {f"2026-Q{i}": {"cash": str(i)} for i in (1, 2, 3)},
                                                 "years": {"2024": {"cash": "7"}, "2025": {"cash": "8"}}})
    write(tmp_path / "statements-financial" / "AAA.json", {"symbol": "AAA", "fetched_at": "x", "source": "vndirect:finfo", "kind": "bank",
                                                           "quarters": {"2026-Q3": {"loans": "9"}}, "years": {}})
    write(tmp_path / "financial-ratios" / "AAA.json", {"symbol": "AAA", "kind": "bank", "fetched_at": "x", "source": "vndirect:finfo",
                                                       "quarters": {"2026-03-31": {"NIM": "1"}, "2026-06-30": {"NIM": "2"}}})
    write(tmp_path / "fundamentals" / "BBB.json", {"symbol": "BBB", "fetched_at": "x", "source": "vndirect", "years": {"2024": {"eps": "1"}, "2025": {"eps": "2"}},
                                                   "quarters": {"2026-Q3": {"npat": "3"}}, "annual": {}, "dividends": [{"year": "2025"}],
                                                   "shares_outstanding": "100", "shares_check": None})
    write(tmp_path / "events" / "BBB.json", {"symbol": "BBB", "fetched_at": "x", "events": [{"title": "Trả cổ tức"}]})
    write(tmp_path / "company" / "BBB.json", {"symbol": "BBB", "shareholders": [{"name": "Công ty X"}], "officers": [], "fetched_at": "x", "source": "vndirect"})
    write(tmp_path / "insider" / "BBB.json", {"symbol": "BBB", "deals": [], "fetched_at": "x", "source": "vndirect"})
    write(tmp_path / "macro" / "vn_cpi_yoy.json", {"indicator": "vn_cpi_yoy", "observations": [
        {"date": f"2026-0{m}-28", "value": str(m), "entry": "auto", "source_url": None, "recorded_at": "x"} for m in (6, 7, 8)]})
    write(tmp_path / "macro" / "_status.json", {"vn_cpi_yoy": {"status": "ok", "at": "x"}})
    write(tmp_path / "macro" / "asia-indices.json", {"status": "ok", "read_at": "x", "rows": [{"code": "KOSPI", "price": "1"}]})
    (tmp_path / "macro" / "vn_pmi.json.bak-2026-11-16").write_text("{}", encoding="utf-8")
    write(tmp_path / "index-valuation" / "VNINDEX-pe-1d.json", {"key": "VNINDEX-pe-1d", "points": [["2026-11-2" + str(i), str(10 + i)] for i in range(5)]})
    write(tmp_path / "gold-price.json", {"source": "Phú Quý", "unit": "chỉ", "as_of": "x", "kinds": {"SJC": {"buy": "1", "sell": "2"}}})
    write(tmp_path / "omo.json", {"sessions": [{"date": f"2026-11-1{i}", "rows": [], "total": str(i)} for i in range(4)]})
    write(tmp_path / "fund-nav.json", {"fetched_at": "t", "source": "Fmarket", "url": "u",
                                       "funds": {"QA": {"date": "2026-11-25", "name": "Quỹ A", "nav": "10"}, "QB": {"date": "2026-11-24", "name": "Quỹ B", "nav": "20"}},
                                       "profiles": {"QA": {"fee": "1", "kind": "STOCK", "manager": "M", "returns": {"m1": "2"}}}})
    write(tmp_path / "fund-nav-history.json", {"QA": {f"2026-11-1{i}": str(9 + i) for i in range(4)}})
    write(tmp_path / "fund-holdings.json", {"fetched_at": "t", "source": "Fmarket", "funds": {"QA": {"as_of": "2026-10", "stocks": [{"symbol": "AAA", "percent": "6"}]}}})
    write(tmp_path / "fund-scores.json", {"2026-11": {"QA": {"score": "9"}}})
    write(tmp_path / "gold-price-history.json", {"Vàng miếng SJC": {f"2026-11-1{i}": str(100 + i) for i in range(5)}, "Nhẫn": {"2026-11-14": "90"}})
    store = PriceStore(tmp_path)
    ingest(store, CAL, [bar("VNINDEX", d, 1000 + i) for i, d in enumerate(("2026-11-02", "2026-11-03", "2026-11-04"))], revision_id="r1")
    return PublicData(tmp_path)


def test_symbol_profile_reads_listing_sector_and_groups(data):
    assert data.thong_tin_ma("aaa") == {"ma": "AAA", "niem_yet_hose": True, "nganh_icb": "Ngân hàng", "nhom_chi_so": ["VN30", "VN100"],
                                        "nguon": {"niem_yet": "2026-11-24T13:00:00+00:00", "nganh": "2026-11-25", "nhom": "2026-11-23"}}
    assert data.thong_tin_ma("BBB")["nganh_icb"] is None


def test_bad_symbols_are_refused_before_any_file_is_read(data):
    for bad in ("../x", "A", "AB/CD", "", "TOOLONGSYMBOL1"):
        assert data.bao_cao_tai_chinh(bad) == {"thieu": True, "ly_do": "Mã không hợp lệ."}


def test_missing_file_says_so_instead_of_guessing(data):
    assert data.eps_co_tuc("ZZZ") == {"thieu": True, "ly_do": "Chưa có dữ liệu cơ bản của ZZZ trong kho."}
    assert data.gia_ngay("ZZZ") == {"thieu": True, "ly_do": "Chưa có giá ngày của ZZZ trong kho."}


def test_statements_keep_the_newest_periods_and_pick_the_financial_layout(data):
    out = data.bao_cao_tai_chinh("BBB", ky="quy", so_ky=2)
    assert out["ky"] == {"2026-Q2": {"cash": "2"}, "2026-Q3": {"cash": "3"}} and out["don_vi"] == "đồng" and out["nguon"] == "vndirect:finfo"
    assert "Thông tư 99" in out["khong_tach"] and "khong_tach" not in data.bao_cao_tai_chinh("BBB", ky="nam")  # 2026 only
    assert data.bao_cao_tai_chinh("BBB", ky="nam")["ky"] == {"2024": {"cash": "7"}, "2025": {"cash": "8"}}
    assert data.bao_cao_tai_chinh("AAA")["ky"] == {"2026-Q3": {"loans": "9"}}
    assert data.bao_cao_tai_chinh("BBB", ky="thang")["thieu"] is True


def test_ratios_fundamentals_and_company_files(data):
    assert data.chi_so_tai_chinh("AAA", so_ky=1)["ky"] == {"2026-06-30": {"NIM": "2"}}
    f = data.eps_co_tuc("BBB", so_ky=1)
    assert f["years"] == {"2025": {"eps": "2"}} and f["dividends"] == [{"year": "2025"}] and f["shares_outstanding"] == "100"
    assert data.su_kien_doanh_nghiep("BBB")["events"] == [{"title": "Trả cổ tức"}]
    assert "ngày được giao dịch" in data.su_kien_doanh_nghiep("BBB")["luu_y"]  # owner, 14/12/2026


def test_a_stored_listing_reads_as_the_day_its_shares_trade_owner_14_12_2026(data, tmp_path):
    write(tmp_path / "events" / "AAA.json", {"symbol": "AAA", "fetched_at": "x", "events": [
        {"id": "AAA-1.VN", "code": "LISTED", "kind": "listing", "title": "Niêm yết bổ sung - Số lượng 9,960,000 CP", "key_date": "2026-07-24"}]})
    assert data.su_kien_doanh_nghiep("AAA")["events"][0]["title"] == "Niêm yết bổ sung, ngày được giao dịch - Số lượng 9,960,000 CP"
    assert data.co_dong_ban_lanh_dao("BBB")["shareholders"] == [{"name": "Công ty X"}]
    assert data.giao_dich_noi_bo("BBB")["deals"] == []


def test_daily_prices_in_order_with_a_session_limit(data):
    out = data.gia_ngay("VNINDEX", so_phien=2)
    assert [r["ngay"] for r in out["phien"]] == ["2026-11-03", "2026-11-04"]
    assert out["phien"][-1] == {"ngay": "2026-11-04", "mo": "1002", "cao": "1102", "thap": "902", "dong": "1002", "khoi_luong": 1000}
    assert out["co_so_gia"] == "raw" and out["nguon"] == "fixture"
    assert [r["ngay"] for r in data.gia_ngay("VNINDEX", tu_ngay="2026-11-03", den_ngay="2026-11-03")["phien"]] == ["2026-11-03"]
    assert data.gia_ngay("VNINDEX", tu_ngay="hôm qua")["thieu"] is True


def test_a_series_no_source_reads_any_more_is_listed_as_stopped_with_what_replaced_it(tmp_path):
    # 12/12/2026: Drewry WCI (replaced by SCFI on 20/11) and the broad dollar (replaced by DXY on 26/10) were left in data/macro/,
    # and the broad dollar still said ok from its last read
    write(tmp_path / "data" / "macro" / "dollar_broad.json", {"indicator": "dollar_broad", "observations": [{"date": "2026-10-16", "value": "121.4"}]})
    write(tmp_path / "data" / "macro" / "dxy.json", {"indicator": "dxy", "observations": [{"date": "2026-12-11", "value": "105.19"}]})
    write(tmp_path / "data" / "macro" / "_status.json", {"dollar_broad": {"status": "ok", "at": "2026-10-26T11:30:27+00:00"},
                                                         "dxy": {"status": "ok", "at": "2026-12-11T23:39:23+00:00"}})
    write(tmp_path / "config" / "macro-indicators.json", {"indicators": [], "retired": [
        {"id": "dollar_broad", "since": "2026-10-26", "replaced_by": "dxy", "reason": "DXY tính từ tỷ giá ECB thay chỉ số USD rộng của FRED."}]})
    data = PublicData(tmp_path / "data", config_dir=tmp_path / "config")
    rows = {r["ma"]: r for r in data.danh_sach_vi_mo()["chi_bao"]}
    assert rows["dxy"] == {"ma": "dxy", "trang_thai": "ok", "cap_nhat": "2026-12-11T23:39:23+00:00"}
    assert rows["dollar_broad"] == {"ma": "dollar_broad", "trang_thai": "da_ngung", "cap_nhat": "2026-10-26T11:30:27+00:00",
                                    "da_ngung": {"tu_ngay": "2026-10-26", "thay_bang": "dxy", "so_cuoi": "2026-10-16",
                                                 "ghi_chu": "DXY tính từ tỷ giá ECB thay chỉ số USD rộng của FRED. Số trong kho dừng ở "
                                                            "2026-10-16, không phải số hiện hành; dùng dxy."}}
    point = data.chi_bao_vi_mo("dollar_broad")
    assert point["quan_sat"] == [{"date": "2026-10-16", "value": "121.4"}] and point["da_ngung"] == rows["dollar_broad"]["da_ngung"]
    assert "da_ngung" not in data.chi_bao_vi_mo("dxy")


def test_the_repository_names_the_two_series_it_stopped_reading():
    from investment_agent.market.leading import load_retired
    assert {r["id"]: r["replaced_by"] for r in load_retired()} == {"dollar_broad": "dxy", "com_container_wci": "com_container_scfi"}


def test_macro_lists_series_only_and_reads_the_newest_points(data):
    assert data.danh_sach_vi_mo() == {"chi_bao": [{"ma": "vn_cpi_yoy", "trang_thai": "ok", "cap_nhat": "x"}]}
    assert [o["value"] for o in data.chi_bao_vi_mo("vn_cpi_yoy", so_diem=2)["quan_sat"]] == ["7", "8"]
    assert data.chi_bao_vi_mo("_status")["thieu"] is True and data.chi_bao_vi_mo("../omo")["thieu"] is True
    assert data.chi_so_chau_a()["rows"] == [{"code": "KOSPI", "price": "1"}]
    assert data.gia_vang()["kinds"] == {"SJC": {"buy": "1", "sell": "2"}}
    assert [s["date"] for s in data.omo(so_phien=2)["sessions"]] == ["2026-11-12", "2026-11-13"]


def test_index_valuation(data):
    assert data.dinh_gia_chi_so("VNINDEX", "pe", so_diem=2)["diem"] == [["2026-11-23", "13"], ["2026-11-24", "14"]]
    assert data.dinh_gia_chi_so("VN30", "pb")["thieu"] is True
    assert data.dinh_gia_chi_so("HNX", "pe")["thieu"] is True


def test_open_funds_list_and_one_fund_without_the_apps_own_scores(data):
    listing = data.quy_mo()
    assert listing["nguon"] == "Fmarket" and listing["lay_luc"] == "t"
    assert listing["quy"] == [{"ma": "QA", "ten": "Quỹ A", "loai": "STOCK", "nav": "10", "ngay": "2026-11-25"},
                              {"ma": "QB", "ten": "Quỹ B", "loai": None, "nav": "20", "ngay": "2026-11-24"}]
    one = data.quy_mo("qa", so_ngay=2)
    assert one["nav"] == {"date": "2026-11-25", "name": "Quỹ A", "nav": "10"} and one["ho_so"]["manager"] == "M"
    assert one["lich_su_nav"] == {"2026-11-12": "11", "2026-11-13": "12"}
    assert one["danh_muc_cong_bo"] == {"as_of": "2026-10", "stocks": [{"symbol": "AAA", "percent": "6"}]}
    assert "score" not in json.dumps(one) and "score" not in json.dumps(listing)
    assert data.quy_mo("QB")["danh_muc_cong_bo"] is None and data.quy_mo("QB")["lich_su_nav"] == {}
    assert data.quy_mo("ZZ")["thieu"] is True and data.quy_mo("../x")["thieu"] is True


def test_gold_history_lists_kinds_then_reads_buy_prices(data, tmp_path):
    assert data.gia_vang_lich_su()["loai"] == ["Nhẫn", "Vàng miếng SJC"]
    out = data.gia_vang_lich_su("Vàng miếng SJC", so_ngay=2)
    assert {k: v for k, v in out.items() if k != "tep_cap_nhat_luc"} == {"loai": "Vàng miếng SJC", "gia": "mua", "don_vi": "đồng/chỉ", "nguon": "Phú Quý",
                   "diem": [["2026-11-13", "103"], ["2026-11-14", "104"]]}
    assert data.gia_vang_lich_su("Bạc")["thieu"] is True
    write(tmp_path / "gold-price-ngoc-thinh.json", {"source": "Ngọc Thịnh", "as_of": "y", "kinds": {"Ngọc Thịnh: Nhẫn": {"buy": "3", "sell": "4"}}})
    write(tmp_path / "gold-price-history.json", {"Ngọc Thịnh: Nhẫn": {"2026-12-29": "3"}, "SJC": {"2026-12-29": "1"}})
    assert data.gia_vang()["kinds"]["Ngọc Thịnh: Nhẫn"] == {"buy": "3", "sell": "4", "as_of": "y"}
    assert (data.gia_vang_lich_su("Ngọc Thịnh: Nhẫn")["nguon"], data.gia_vang_lich_su("SJC")["nguon"]) == ("Ngọc Thịnh", "Phú Quý")
    assert data.gia_vang_lich_su()["nguon"] == "Phú Quý, Ngọc Thịnh"


def test_server_exposes_exactly_the_approved_read_only_tools(data):
    from mcp import Client
    from investment_agent.mcp_server import build_server

    async def run():
        async with Client(build_server(data.root)) as client:
            tools = (await client.list_tools()).tools
            result = await client.call_tool("thong_tin_ma", {"ma": "AAA"})
            return tools, result

    tools, result = anyio.run(run)
    assert sorted(t.name for t in tools) == sorted([
        "thong_tin_ma", "gia_ngay", "dinh_gia_chi_so", "bao_cao_tai_chinh", "chi_so_tai_chinh", "eps_co_tuc", "su_kien_doanh_nghiep",
        "tai_khoa", "hanh_lang_lai_suat", "ap_luc_ty_gia", "bon_cu_soc", "dong_ho_dau_tu", "su_kien_vi_mo", "tuong_quan_nganh", "co_dong_ban_lanh_dao", "giao_dich_noi_bo", "danh_sach_vi_mo", "chi_bao_vi_mo", "chi_so_chau_a", "gia_vang", "omo",
        "quy_mo", "gia_vang_lich_su", "dinh_gia_ma", "lich_su_gia", "so_sanh_nganh", "thuyet_minh", "dinh_gia_lich_su", "tu_doanh", "khoi_ngoai", "cung_chieu",
        "chuoi_gia_tri", "lich_giao_dich", "van_ban_cong_bo", "thuyet_minh_gian_tiep",
        "lo_trinh_fed", "gdp_viet_nam", "dieu_chinh_hay_dao_chieu", "chat_luong_bao_cao", "nhom_chi_bao_vi_mo", "truyen_dan_tien_te",
        "xuat_nhap_khau", "bao_cao_bo_phan", "can_doi_ke_toan", "du_no_cho_vay", "day_mot_nam", "muc_roi_ca_san", "ma_roi_sau", "chien_su"])  # Văn bản công bố (28/11/2026), Thuyết minh gián tiếp, vĩ mô chu kỳ (11/12/2026), Chất lượng báo cáo (12/12/2026)
    assert all(t.annotations and t.annotations.read_only_hint for t in tools)
    assert "Ngân hàng" in result.content[0].text


@pytest.mark.parametrize("module", ["public_tools.py", "mcp_server.py", "mcp_remote.py"])
def test_server_code_never_imports_personal_data(module):
    tree = ast.parse((SRC / module).read_text(encoding="utf-8"))
    names = [a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names]
    names += [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    project = [m for m in names if m.startswith("investment_agent")]
    # mcp_remote serves mcp_server over HTTP; mcp_server is itself checked here
    # two pure calculations on public figures (Điều chỉnh hay đảo chiều, 11/12/2026); no other domain module
    # and Chất lượng báo cáo (12/12/2026), arithmetic on the stored annual lines; Beta theo nhiều khung (19/12/2026), arithmetic on public closes
    pure = ("investment_agent.domain.golden_rule", "investment_agent.domain.macro_shock", "investment_agent.domain.investment_clock", "investment_agent.domain.monetary_transmission", "investment_agent.domain.money_demand", "investment_agent.domain.fiscal_stance", "investment_agent.domain.public_debt", "investment_agent.domain.rate_corridor", "investment_agent.domain.fx_pressure", "investment_agent.domain.inflation_gap", "investment_agent.domain.liquidity", "investment_agent.domain.inflation_target", "investment_agent.domain.indicator_groups", "investment_agent.domain.market_phase", "investment_agent.domain.rate_cycle", "investment_agent.valuation.quality",
            "investment_agent.valuation.beta_profile", "investment_agent.valuation.sector_correlation", "investment_agent.valuation.sml",
            "investment_agent.domain.index_year_low",  # VN-Index at a year's low, arithmetic on public closes (day_mot_nam, 01/01/2027)
            "investment_agent.domain.market_falls", "investment_agent.domain.deep_stocks",  # the whole floor under its year's highs, public closes (01/01/2027)
            "investment_agent.domain.customs_table",  # Hải quan's public monthly trade figures by month (xuat_nhap_khau, 21/12/2026)
            "investment_agent.domain.balance_watch",  # Sức chịu đựng trả lãi, arithmetic on the stored public quarters (25/12/2026)
            "investment_agent.valuation.statement_table",  # the cash flow sign pattern of mau_dau_dong_tien, arithmetic only (22/12/2026)
            "investment_agent.valuation.reference")  # the year-end P/B of Định giá, from public closes and fundamentals (21/12/2026)
    assert project and all(m.startswith(("investment_agent.market", "investment_agent.public_tools", "investment_agent.mcp_server")) or m in pure
                           for m in project), project
    assert not any(m.startswith(("investment_agent.market.watchlist", "firebase", "google")) for m in names)


def test_files_without_a_fetch_time_report_when_the_file_was_last_written(data):
    # P/E-P/B series, gold history and OMO keep no fetch time inside the file; the file's own write time is the only honest stamp.
    import os
    stamp = datetime(2026, 11, 25, 13, 0, tzinfo=timezone.utc)
    for name in ("index-valuation/VNINDEX-pe-1d.json", "gold-price-history.json", "omo.json"):
        os.utime(data.root / name, (stamp.timestamp(), stamp.timestamp()))
    assert data.dinh_gia_chi_so("VNINDEX", "pe")["tep_cap_nhat_luc"] == "2026-11-25T13:00:00+00:00"
    assert data.gia_vang_lich_su("Nhẫn")["tep_cap_nhat_luc"] == "2026-11-25T13:00:00+00:00"
    assert data.gia_vang_lich_su()["tep_cap_nhat_luc"] == "2026-11-25T13:00:00+00:00"
    assert data.omo()["tep_cap_nhat_luc"] == "2026-11-25T13:00:00+00:00"


def test_statements_name_each_line_as_vndirect_does_and_say_what_equity_covers(data):
    write(data.root / "statements" / "CCC.json", {"symbol": "CCC", "fetched_at": "x", "source": "vndirect:finfo",
                                                  "quarters": {"2026-Q3": {"npat": "10", "npat_parent": "9", "equity": "100", "minority_equity": "7"}}, "years": {}})
    out = data.bao_cao_tai_chinh("CCC")
    assert out["ten_dong"] == {"npat": "Lợi nhuận sau thuế thu nhập doanh nghiệp", "npat_parent": "Lợi nhuận sau thuế của Công ty mẹ",
                               "equity": "Vốn chủ sở hữu", "minority_equity": "Lợi ích cổ đông không kiểm soát"}
    assert "không kiểm soát" in out["pham_vi"]["equity"] and "công ty mẹ" in out["pham_vi"]["npat_parent"]
    bank = data.bao_cao_tai_chinh("AAA")  # the financial layout names its own lines
    assert bank["ten_dong"] == {} and bank["loai"] == "bank"  # "loans" is not a stored bank line; nothing is named by guess


def test_fundamentals_say_profit_is_the_parents_and_equity_includes_minorities(data):
    write(data.root / "statements" / "BBB.json", {"symbol": "BBB", "fetched_at": "x", "source": "vndirect:finfo",
                                                  "quarters": {"2026-Q3": {"minority_equity": "5"}}, "years": {"2025": {"minority_equity": "4"}}})
    out = data.eps_co_tuc("BBB", so_ky=1)
    assert "công ty mẹ" in out["chu_thich"]["npat"] and "không kiểm soát" in out["chu_thich"]["equity"]
    assert out["loi_ich_thieu_so"] == {"years": {"2025": "4"}, "quarters": {"2026-Q3": "5"}}


def test_published_valuation_of_one_ticker(data):
    write(data.root / "valuation-check" / "BBB.json", {"fetched_at": "2026-11-25T13:04:50+00:00", "date": "2026-11-23", "market_cap": "191",
                                                        "pe": "11.26", "pb": "1.02", "shares": "1245", "profit_quarter": "2026-Q3", "ours": "never shown"})
    published = data.dinh_gia_ma("bbb")
    assert {k: published[k] for k in ("ma", "nguon", "ngay", "lay_luc", "von_hoa", "pe", "pb", "so_co_phieu", "quy_loi_nhuan")} == {"ma": "BBB", "nguon": "VNDirect", "ngay": "2026-11-23", "lay_luc": "2026-11-25T13:04:50+00:00",
                                       "von_hoa": "191", "pe": "11.26", "pb": "1.02", "so_co_phieu": "1245", "quy_loi_nhuan": "2026-Q3"}
    assert data.dinh_gia_ma("ZZZ") == {"thieu": True, "ly_do": "Chưa có định giá VNDirect công bố của ZZZ trong kho."}


def test_long_price_history_is_unadjusted_closes_with_the_share_events_that_break_it(data):
    write(data.root / "index-history" / "BBB.json", {"symbol": "BBB", "fetched_at": "2026-11-07T08:11:50+00:00", "source": "vndirect:finfo",
                                                     "closes": [["2016-12-30", "20.5"], ["2017-01-03", "21"], ["2024-09-30", "30"],
                                                                ["2024-10-31", "28"], ["2026-11-06", "15.1"]]})
    write(data.root / "fundamentals" / "BBB.json", {"symbol": "BBB", "share_issues": [{"date": "2016-07-01", "kind": "bonus", "ratio": "0.1"},
                                                                                       {"date": "2024-10-17", "kind": "bonus", "ratio": "0.1"},
                                                                                       {"date": "2025-01-05", "kind": "raise", "ratio": "0.2"}]})
    out = data.lich_su_gia("bbb", tu_ngay="2017-01-01")
    assert out["diem"] == [["2017-01-03", "21"], ["2024-09-30", "30"], ["2024-10-31", "28"], ["2026-11-06", "15.1"]]
    assert out["don_vi"] == "nghìn đồng" and out["dieu_chinh"] is False and out["nguon"] == "vndirect:finfo"
    assert out["ngay_cuoi"] == "2026-11-06" and out["lay_luc"] == "2026-11-07T08:11:50+00:00"
    assert "cuối tháng" in out["mat_do"] and "chưa điều chỉnh" in out["luu_y"]
    assert out["su_kien_co_phieu"] == [{"date": "2024-10-17", "kind": "bonus", "ratio": "0.1"}, {"date": "2025-01-05", "kind": "raise", "ratio": "0.2"}]
    assert data.lich_su_gia("BBB", tu_ngay="ngày mai")["thieu"] is True
    assert data.lich_su_gia("ZZZ") == {"thieu": True, "ly_do": "Chưa có lịch sử giá dài hạn của ZZZ trong kho."}


def test_long_prices_prefer_vndirects_adjusted_series_month_end_by_default(data):
    write(data.root / "price-history" / "BBB.json", {"symbol": "BBB", "fetched_at": "2026-11-26T13:00:00+00:00", "source": "vndirect:finfo",
                                                     "adjusted": True, "unit": "nghìn đồng",
                                                     "closes": [["2024-09-27", "27.1"], ["2024-09-30", "27.3"], ["2024-10-16", "27.349"],
                                                                ["2024-10-17", "27.563"], ["2024-10-31", "26.9"], ["2024-11-05", "26.5"]]})
    out = data.lich_su_gia("BBB", tu_ngay="2024-09-28")
    assert out["dieu_chinh"] is True and out["nguon"] == "vndirect:finfo" and out["lay_luc"] == "2026-11-26T13:00:00+00:00"
    assert out["diem"] == [["2024-09-30", "27.3"], ["2024-10-31", "26.9"], ["2024-11-05", "26.5"]]  # each month's last close in range
    assert out["ngay_cuoi"] == "2024-11-05" and "điều chỉnh" in out["luu_y"]
    daily = data.lich_su_gia("BBB", tu_ngay="2024-10-16", den_ngay="2024-10-17", mat_do="ngay")
    assert daily["diem"] == [["2024-10-16", "27.349"], ["2024-10-17", "27.563"]] and daily["mat_do"].startswith("Từng phiên")
    assert data.lich_su_gia("BBB", mat_do="tuan")["thieu"] is True


def test_dividends_paid_in_the_cash_flow_is_told_apart_from_the_dividends_shareholders_received(data):
    note = data.bao_cao_tai_chinh("BBB")["pham_vi"]["dividends_paid"]
    assert "cổ đông không kiểm soát" in note and "eps_co_tuc" in note


def test_ratios_missing_for_a_ticker_say_so(data):
    assert data.chi_so_tai_chinh("ZZZ") == {"thieu": True, "ly_do": "Chưa có chỉ số tài chính của ZZZ trong kho."}


def test_a_quarter_whose_profit_comes_mostly_from_outside_sales_is_flagged_above_thirty_percent(data):
    quarters = {"2025-Q4": {"pbt": "100", "fin_income": "5", "other_profit": "0"}, "2026-Q1": {"pbt": "100", "fin_income": "5", "other_profit": "5"},
                "2026-Q2": {"pbt": "1000", "fin_income": "900", "other_profit": "0"}, "2026-Q3": {"pbt": "100", "fin_income": "20", "other_profit": "5"}}
    write(data.root / "statements" / "KKK.json", {"symbol": "KKK", "fetched_at": "x", "source": "vndirect:finfo", "quarters": quarters, "years": {}})
    flag = data.bao_cao_tai_chinh("KKK", so_ky=1)["canh_bao_loi_nhuan_ngoai_ban_hang"]
    assert flag["nguong"] == "0.3" and flag["cong_thuc"] == "(fin_income + other_profit) / pbt"
    assert flag["quy_gan_nhat"] == {"ky": "2026-Q3", "ty_le": "0.25", "vuot_nguong": False}
    assert flag["bon_quy"] == {"ky": ["2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"], "ty_le": "0.7231", "vuot_nguong": True}  # (5+10+900+25) / 1300
    write(data.root / "statements" / "LLL.json", {"symbol": "LLL", "fetched_at": "x", "source": "vndirect:finfo",
                                                  "quarters": {"2026-Q3": {"pbt": "-5", "fin_income": "3", "other_profit": "0"}}, "years": {}})
    loss = data.bao_cao_tai_chinh("LLL")["canh_bao_loi_nhuan_ngoai_ban_hang"]
    assert loss["quy_gan_nhat"] == {"ky": "2026-Q3", "ty_le": None, "vuot_nguong": None, "ly_do": "LNTT không dương"}
    assert loss["bon_quy"] == {"ky": ["2026-Q3"], "ty_le": None, "vuot_nguong": None, "ly_do": "Chưa đủ 4 quý"}
    assert "canh_bao_loi_nhuan_ngoai_ban_hang" not in data.bao_cao_tai_chinh("KKK", ky="nam")
    assert "canh_bao_loi_nhuan_ngoai_ban_hang" not in data.bao_cao_tai_chinh("AAA")  # banks: their income is financial by nature


def test_ratios_of_a_general_company_come_from_vndirects_own_set(data):
    write(data.root / "financial-ratios-general" / "BBB.json", {"symbol": "BBB", "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                               "names": {"ROAE_TR_AVG4Q": "ROAE"},
                                                               "quarters": {"2026-06-30": {"ROAE_TR_AVG4Q": "0.09"}, "2026-09-30": {"ROAE_TR_AVG4Q": "0.08"}}})
    out = data.chi_so_tai_chinh("BBB", so_ky=1)
    assert out["loai"] == "general" and out["ten_chi_so"] == {"ROAE_TR_AVG4Q": "ROAE"} and out["ky"] == {"2026-09-30": {"ROAE_TR_AVG4Q": "0.08"}}
    assert "0,08 là 8%" in out["luu_y"] and out["lay_luc"] == "t"


def test_an_insider_notice_without_volume_points_to_its_document(data):
    write(data.root / "insider" / "BBB.json", {"symbol": "BBB", "fetched_at": "t", "source": "vndirect:finfo", "deals": [
        {"date": "2026-11-11", "kind": None, "shares": None, "source": "HOSE", "title": "Báo cáo thay đổi sở hữu", "url": "https://dstock.vndirect.com.vn/x",
         "doc_url": "https://www.hsx.vn/vi/tin-tuc/x/1"},
        {"date": "2026-10-14", "kind": "Mua", "shares": 10000, "source": "HOSE", "title": "Báo cáo kết quả", "url": "https://dstock.vndirect.com.vn/y"},
        {"date": "2026-10-01", "kind": None, "shares": None, "source": "HOSE", "title": "Cũ", "url": "https://dstock.vndirect.com.vn/z"}]})
    deals = data.giao_dich_noi_bo("BBB")["deals"]
    assert deals[0]["van_ban"] == "https://www.hsx.vn/vi/tin-tuc/x/1" and deals[0]["thieu_so_luong"] is True
    assert "van_ban" not in deals[1] and deals[2]["van_ban"] == "https://dstock.vndirect.com.vn/z"
    assert "không có chiều mua bán và số lượng" in data.giao_dich_noi_bo("BBB")["luu_y"]


def test_report_quality_sees_an_insiders_sale_read_from_its_document(tmp_path):  # Bán ra quanh đợt ESOP (owner, 31/12/2026)
    write(tmp_path / "fundamentals" / "CCC.json", {"symbol": "CCC", "annual": {}, "fetched_at": "t"})
    write(tmp_path / "industries.json", {"as_of": "x", "source": "t", "level": 2, "sectors": {"CCC": "Bất động sản"}})
    write(tmp_path / "insider" / "CCC.json", {"symbol": "CCC", "fetched_at": "2026-12-01T00:00:00+00:00", "deals": [
        {"date": "2025-10-01", "kind": None, "shares": None, "title": "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ Nguyễn Văn A", "url": None,
         "doc_url": "https://www.hsx.vn/vi/tin-tuc/x/7"},
        {"date": "2024-01-05", "kind": None, "shares": None, "title": "Tin", "url": None}]})
    write(tmp_path / "insider-docs" / "7.json", {"news_id": "7", "reader": 9, "result": {"kind": "Bán", "shares": 500, "before": 900, "after": 400, "files": 1, "rong": False}})
    write(tmp_path / "esop-news" / "CCC.json", {"tin": [{"id": "1", "ngay": "2025-08-15", "tieu_de": "Báo cáo kết quả", "kind": "ket_qua"}]})
    sign = next(s for s in PublicData(tmp_path).chat_luong_bao_cao("CCC")["dau_hieu"] if s["id"] == "esop_rebalance")
    assert sign["flag"] is True and "01/10/2025 Nguyễn Văn A bán 500 cổ phiếu" in sign["detail"]


def test_stored_notices_of_rights_sold_reach_every_tool_as_rights(data):  # chat_luong_bao_cao reads the file itself (31/12/2026)
    write(data.root / "insider" / "BBB.json", {"symbol": "BBB", "fetched_at": "t", "deals": [
        {"date": "2026-10-14", "kind": "Bán", "shares": 9, "title": "Báo cáo kết quả giao dịch quyền mua cổ phiếu của người nội bộ A"}]})
    assert [d["kind"] for d in data._json("insider", "BBB.json")["deals"]] == ["Bán quyền mua"]
    assert data._json("insider", "ZZZ.json") is None


def test_an_insider_notice_read_from_its_hose_document_carries_the_figures(data):
    write(data.root / "insider" / "BBB.json", {"symbol": "BBB", "fetched_at": "t", "source": "vndirect:finfo", "deals": [
        {"date": "2026-11-11", "kind": None, "shares": None, "source": "HOSE", "title": "Báo cáo kết quả ESOP", "url": None,
         "doc_url": "https://www.hsx.vn/vi/tin-tuc/x/77"}]})
    write(data.root / "insider-docs" / "77.json", {"news_id": "77", "read_at": "r", "reason": None,
                                                   "result": {"kind": "ESOP", "shares": 650000, "files": 1, "rong": False, "before": 1, "after": 650001}})
    out = data.giao_dich_noi_bo("BBB")
    deal = out["deals"][0]
    assert (deal["kind"], deal["shares"]) == ("ESOP", 650000) and "thieu_so_luong" not in deal
    assert deal["tu_van_ban"] == {"truoc": 1, "sau": 650001, "so_tep": 1, "rong": False, "doc_luc": "r"}
    assert "tu_van_ban" in out["luu_y"] and "ESOP" in out["luu_y"]


def test_an_insider_notice_whose_document_says_nothing_was_traded_is_not_missing_a_volume(data):
    write(data.root / "insider" / "BBB.json", {"symbol": "BBB", "fetched_at": "t", "source": "vndirect:finfo", "deals": [
        {"date": "2026-11-11", "kind": None, "shares": None, "source": "HOSE", "title": "Báo cáo kết quả", "url": None,
         "doc_url": "https://www.hsx.vn/vi/tin-tuc/x/78"}]})
    write(data.root / "insider-docs" / "78.json", {"news_id": "78", "read_at": "r", "reason": "không giao dịch cổ phiếu nào", "result": None, "reader": 7})
    out = data.giao_dich_noi_bo("BBB")
    deal = out["deals"][0]
    assert deal["khong_giao_dich"] is True and "thieu_so_luong" not in deal and deal["van_ban"] == "https://www.hsx.vn/vi/tin-tuc/x/78"
    assert "khong_giao_dich" in out["luu_y"]


def test_an_eps_that_moved_far_more_than_profit_is_flagged_above_three_times(data):
    write(data.root / "fundamentals" / "EEE.json", {"symbol": "EEE", "years": {
        "2022": {"npat": "1100", "eps": "1440"}, "2023": {"npat": "715", "eps": "840"}, "2024": {"npat": "810", "eps": "80"},
        "2025": {"npat": "1045", "eps": "870"}, "2021": {"npat": "-5", "eps": "-10"}}})
    flag = data.eps_co_tuc("EEE")["canh_bao_eps"]
    assert flag["nguong"] == "3" and [r["nam"] for r in flag["nam"]] == ["2024", "2025"]  # 2024 fell tenfold; 2025 rose back
    first = flag["nam"][0]
    assert first == {"nam": "2024", "eps": "80", "eps_nam_truoc": "840", "npat": "810", "npat_nam_truoc": "715", "lech": "0.084"}
    assert "giữ nguyên" in flag["y_nghia"]


def test_daily_prices_name_the_hose_sessions_the_store_lacks(data, tmp_path):
    out = data.gia_ngay("VNINDEX", tu_ngay="2026-11-02", den_ngay="2026-11-06")
    assert out["phien_thieu"] == ["2026-11-05", "2026-11-06"]  # the fixture stops on 04/11; 05 and 06/11 are HOSE sessions
    assert out["lich_kiem"].startswith("config/trading-calendar-hose-2026.json")


def test_sessions_before_the_official_calendar_are_checked_against_vnindex_days(data):
    from datetime import date as d
    from investment_agent.market.prices import PriceStore, ingest
    from investment_agent.market.calendar import TradingCalendar
    cal = TradingCalendar(version="t", source="synthetic", holidays=frozenset(), first=d(2025, 12, 1), last=d(2025, 12, 31))
    ingest(PriceStore(data.root), cal, [bar("BBB", day, 1000) for day in ("2025-12-29", "2025-12-31")], revision_id="r1")
    write(data.root / "index-sessions" / "VNINDEX.json", {"source": "vndirect:finfo", "fetched_at": "t", "dates": ["2025-12-29", "2025-12-30", "2025-12-31"]})
    out = data.gia_ngay("BBB", tu_ngay="2025-12-29", den_ngay="2025-12-31")
    assert out["phien_thieu"] == ["2025-12-30"]
    assert "phiên VN-Index của VNDirect" in out["lich_kiem"] and "không phải lịch chính thức" in out["lich_kiem"]


def test_daily_long_prices_name_the_vnindex_days_the_ticker_lacks(data):
    write(data.root / "price-history" / "BBB.json", {"symbol": "BBB", "fetched_at": "t", "source": "vndirect:finfo", "adjusted": True,
                                                     "closes": [["2015-03-02", "10"], ["2015-03-05", "11"]]})
    write(data.root / "index-sessions" / "VNINDEX.json", {"source": "vndirect:finfo", "fetched_at": "t",
                                                          "dates": ["2015-03-02", "2015-03-03", "2015-03-04", "2015-03-05"]})
    out = data.lich_su_gia("BBB", mat_do="ngay")
    assert out["phien_thieu"] == ["2015-03-03", "2015-03-04"] and "phiên VN-Index" in out["lich_kiem"]
    assert "phien_thieu" not in data.lich_su_gia("BBB")  # month-ends are a choice of days, not sessions


def test_a_ticker_set_against_its_icb_sector_on_the_same_quarter(data):
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": ["KKK", "PPA", "PPB", "PPC", "PPD", "BNK"],
                                                                  "icb_codes": {"KKK": "8600", "PPA": "8600", "PPB": "8600", "PPC": "8600", "PPD": "8600", "BNK": "8300"},
                                                                  "icb_names": {"8600": "Bất động sản", "8300": "Ngân hàng"}}})
    for sym, roe, q in (("KKK", "0.08", "2026-09-30"), ("PPA", "0.05", "2026-09-30"), ("PPB", "0.10", "2026-09-30"), ("PPC", "0.20", "2026-09-30"),
                        ("PPD", "0.30", "2026-06-30")):  # PPD has not reported Q3 yet: counted apart, its Q2 is not used
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                                      "names": {"ROAE_TR_AVG4Q": "ROAE"},
                                                                      "quarters": {q: {"ROAE_TR_AVG4Q": roe, **({"DSO_TR_AVG5Q": "40"} if sym == "KKK" else {})}}})
    out = data.so_sanh_nganh("kkk")
    assert out["nganh"] == "Bất động sản" and out["quy"] == "2026-09-30" and out["so_doanh_nghiep_nganh"] == 4
    assert out["chua_co_quy_nay"] == 1 and out["nguon"] == "vndirect:finfo"
    roe = next(c for c in out["chi_so"] if c["ma_chi_so"] == "ROAE_TR_AVG4Q")
    assert roe == {"ma_chi_so": "ROAE_TR_AVG4Q", "ten": "ROAE", "gia_tri": "0.08", "trung_vi": "0.1", "phan_vi_25": "0.075", "phan_vi_75": "0.15",
                   "so_doanh_nghiep": 3, "thu_hang": "3/4 (cao xuống thấp)", "nhom": "Sinh lợi"}  # lesson group (22/12/2026)
    dso = next(c for c in out["chi_so"] if c["ma_chi_so"] == "DSO_TR_AVG5Q")
    assert dso["gia_tri"] == "40" and dso["trung_vi"] is None and dso["ly_do"] == "Dưới 3 doanh nghiệp cùng ngành có số quý này"
    assert len(out["chi_so"]) == 26 and "không gắn nhãn tốt hay xấu" in out["luu_y"].lower()
    assert data.so_sanh_nganh("BNK")["thieu"] is True and "Chưa có chỉ số" in data.so_sanh_nganh("BNK")["ly_do"]  # a bank: its own ratios
    assert data.so_sanh_nganh("ZZZ")["thieu"] is True


def _level4_group(data, *, peers4: int, name: bool = True):
    """KKK in level 4 "2357" with peers4 others; PPx share only level 2 "2300". Every ticker has ROAE for Q3/2026."""
    in4 = [f"Q4{i}" for i in range(peers4)]
    level2 = ["PPA", "PPB", "PPC"]
    syms = ["KKK", *in4, *level2]
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": syms, "icb_codes": {s: "2300" for s in syms},
        "icb_names": {"2300": "Xây dựng và Vật liệu"}, "icb4_codes": {**{s: "2357" for s in ["KKK", *in4]}, **{s: "2353" for s in level2}},
        **({"icb4_names": {"2357": "Xây dựng công trình", "2353": "Vật liệu xây dựng"}} if name else {})}})
    values = {"KKK": "0.08", **{s: "0.10" for s in in4}, **{s: "0.50" for s in level2}}
    for sym, roe in values.items():
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
            "names": {"ROAE_TR_AVG4Q": "ROAE"}, "quarters": {"2026-09-30": {"ROAE_TR_AVG4Q": roe}, "2026-06-30": {"ROAE_TR_AVG4Q": roe}}})


def test_a_company_is_set_against_its_icb_level_four_group_with_five_peers_having_figures(data):
    _level4_group(data, peers4=5)
    out = data.so_sanh_nganh("KKK", so_quy=2)
    assert out["nganh"] == "Xây dựng công trình" and out["ma_nganh"] == "2357" and out["cap_nganh"] == 4 and out["so_doanh_nghiep_nganh"] == 5
    roe = next(c for c in out["chi_so"] if c["ma_chi_so"] == "ROAE_TR_AVG4Q")
    assert roe["trung_vi"] == "0.1" and roe["so_doanh_nghiep"] == 5  # level-2 peers (0.50) left out
    assert "ICB cấp 4" in out["luu_y"] and "ICB cấp 2" not in out["luu_y"]
    assert out["theo_quy"]["chi_so"]["ROAE_TR_AVG4Q"]["trung_vi"] == ["0.1", "0.1"]  # the same group every quarter


def test_a_level_four_group_under_five_peers_keeps_the_level_two_sector(data):
    _level4_group(data, peers4=4)
    out = data.so_sanh_nganh("KKK")
    assert out["nganh"] == "Xây dựng và Vật liệu" and out["ma_nganh"] == "2300" and out["cap_nganh"] == 2 and out["so_doanh_nghiep_nganh"] == 7
    assert "ICB cấp 2" in out["luu_y"]


def test_a_level_four_peer_without_a_ratios_file_is_not_counted_toward_five(data):
    _level4_group(data, peers4=5)
    (data.root / "financial-ratios-general" / "Q40.json").unlink()
    assert data.so_sanh_nganh("KKK")["cap_nganh"] == 2


def _level3_group(data, *, level2_extra: int):
    """KKK in level 4 "2723" (2 others) inside level 3 "2720" (5 others: 2723 and 2727); level 2 "2700" has level2_extra more in "2770"."""
    in4, in3, extra = ["BB1", "BB2"], ["CN1", "CN2", "CN3"], [f"VT{i}" for i in range(level2_extra)]
    syms = ["KKK", *in4, *in3, *extra]
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": syms, "icb_codes": {s: "2700" for s in syms},
        "icb_names": {"2700": "Hàng & Dịch vụ Công nghiệp"},
        "icb4_codes": {**{s: "2723" for s in ["KKK", *in4]}, **{s: "2727" for s in in3}, **{s: "2777" for s in extra}},
        "icb4_names": {"2723": "Bao bì & đóng gói"},
        "icb3_codes": {**{s: "2720" for s in ["KKK", *in4, *in3]}, **{s: "2770" for s in extra}},
        "icb3_names": {"2720": "Công nghiệp tổng hợp", "2770": "Giao thông công nghiệp"}}})
    values = {"KKK": "0.08", **{s: "0.10" for s in [*in4, *in3]}, **{s: "0.50" for s in extra}}
    for sym, roe in values.items():
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
            "names": {"ROAE_TR_AVG4Q": "ROAE"}, "quarters": {"2026-09-30": {"ROAE_TR_AVG4Q": roe}}})


def test_a_small_level_four_group_falls_back_to_its_level_three_group_with_five_peers(data):
    _level3_group(data, level2_extra=3)
    out = data.so_sanh_nganh("KKK")
    assert out["nganh"] == "Công nghiệp tổng hợp" and out["ma_nganh"] == "2720" and out["cap_nganh"] == 3 and out["so_doanh_nghiep_nganh"] == 5
    roe = next(c for c in out["chi_so"] if c["ma_chi_so"] == "ROAE_TR_AVG4Q")
    assert roe["trung_vi"] == "0.1" and roe["so_doanh_nghiep"] == 5 and "ICB cấp 3" in out["luu_y"]


def test_a_level_three_group_no_narrower_than_level_two_is_told_as_level_two(data):
    _level3_group(data, level2_extra=0)
    out = data.so_sanh_nganh("KKK")
    assert out["cap_nganh"] == 2 and out["nganh"] == "Hàng & Dịch vụ Công nghiệp" and out["ma_nganh"] == "2700"


def test_a_level_four_group_without_its_name_is_named_by_its_code(data):
    _level4_group(data, peers4=5, name=False)
    out = data.so_sanh_nganh("KKK")
    assert out["cap_nganh"] == 4 and out["nganh"] == "ICB 2357"


def test_a_bank_set_against_the_other_hose_banks_on_the_same_quarter(data):
    from investment_agent.market.financial_ratios import DISPLAY
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": ["BNK", "BAA", "BBB", "BCC", "BDD", "SEC"],
        "icb_codes": {"BNK": "8300", "BAA": "8300", "BBB": "8300", "BCC": "8300", "BDD": "8300", "SEC": "8700"},
        "icb_names": {"8300": "Ngân hàng", "8700": "Dịch vụ tài chính"}}})
    for sym, npl, q in (("BNK", "0.02", "2026-09-30"), ("BAA", "0.01", "2026-09-30"), ("BBB", "0.03", "2026-09-30"), ("BCC", "0.05", "2026-09-30"),
                        ("BDD", "0.09", "2026-06-30")):  # BDD has not reported Q3 yet: counted apart, its Q2 is not used
        write(data.root / "financial-ratios" / f"{sym}.json", {"symbol": sym, "kind": "bank", "fetched_at": "2026-11-27T01:00:00+00:00",
                                                              "source": "vndirect:finfo", "quarters": {q: {"BAD_LOANS_RATIO_AQ": npl}}})
    out = data.so_sanh_nganh("bnk")
    assert out["nganh"] == "Ngân hàng" and out["quy"] == "2026-09-30" and out["so_doanh_nghiep_nganh"] == 4 and out["chua_co_quy_nay"] == 1
    assert out["nguon"] == "vndirect:finfo"
    npl = next(c for c in out["chi_so"] if c["ma_chi_so"] == "BAD_LOANS_RATIO_AQ")
    assert npl == {"ma_chi_so": "BAD_LOANS_RATIO_AQ", "ten": "Tỷ lệ nợ xấu (NPL)", "gia_tri": "0.02", "trung_vi": "0.03",
                   "phan_vi_25": "0.02", "phan_vi_75": "0.04", "so_doanh_nghiep": 3, "thu_hang": "3/4 (cao xuống thấp)"}
    assert [c["ma_chi_so"] for c in out["chi_so"]] == [code for code, _, _ in DISPLAY["bank"]]
    sec = data.so_sanh_nganh("SEC")
    assert sec["thieu"] is True and "ICB cấp 4" in sec["ly_do"]  # securities firms compare on level 4 (27/11/2026)


def test_general_ratios_warn_that_per_share_figures_use_vndirects_quarter_end_share_count(data):
    write(data.root / "financial-ratios-general" / "BBB.json", {"symbol": "BBB", "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                               "names": {}, "quarters": {"2026-09-30": {"BVPS_AQ": "16737"}}})
    note = data.chi_so_tai_chinh("BBB")["luu_y"]
    assert "số cổ phiếu cuối quý" in note and "đợt thưởng" in note


def test_notes_split_financial_income_borrowings_and_inventory_with_the_pages_own_labels(data):
    write(data.root / "company-notes" / "BBB.json", {"symbol": "BBB", "fetched_at": "2026-11-25T14:06:24+00:00", "source": "vietcap:iq", "fields_version": 2,
        "quarters": {"2026-Q1": {"fin_interest": "7100000000"},
                     "2026-Q2": {"fin_interest": "9800000000", "fin_other": "896300000000", "fin_disposals": "0", "exp_interest": "19300000000",
                                 "bonds": "1000", "inv_property": "5000", "ppe_dep_add": "1"}},
        "years": {"2025": {"lt_bank": "3000"}}})
    out = data.thuyet_minh("bbb", so_ky=1)
    assert out["nguon"] == "vietcap:iq" and out["lay_luc"] == "2026-11-25T14:06:24+00:00" and out["don_vi"] == "đồng"
    q2 = out["ky"]["2026-Q2"]
    assert q2["doanh_thu_tai_chinh"] == {"fin_interest": "9800000000", "fin_disposals": "0", "fin_other": "896300000000"}
    assert q2["chi_phi_tai_chinh"] == {"exp_interest": "19300000000"} and q2["no_vay"] == {"bonds": "1000"} and q2["ton_kho"] == {"inv_property": "5000"}
    assert out["ten_dong"]["fin_other"] == "Doanh thu tài chính khác" and out["ten_dong"]["fin_disposals"] == "Lãi thanh lý đầu tư"
    assert "ppe_dep_add" not in json.dumps(out["ky"])  # only the named lines
    assert list(data.thuyet_minh("BBB", ky="nam")["ky"]) == ["2025"]
    assert data.thuyet_minh("ZZZ") == {"thieu": True, "ly_do": "Chưa có thuyết minh BCTC của ZZZ trong kho."}


def test_a_published_valuation_says_which_price_it_rests_on_and_how_far_the_latest_close_has_moved(data):
    write(data.root / "valuation-check" / "VNINDEX.json", {"fetched_at": "t", "date": "2026-11-02", "market_cap": "2000000", "pe": "10", "pb": "1",
                                                            "shares": "1000", "profit_quarter": "2026-Q3"})
    out = data.dinh_gia_ma("VNINDEX")
    assert out["gia_ngay_dinh_gia"] == "2000" and out["gia_moi_nhat"] == {"ngay": "2026-11-04", "gia": "1002"}
    assert out["lech_gia"] == "-0.499" and "5%" in out["luu_y"]  # (1002 − 2000) ÷ 2000


def test_a_tickers_own_pe_and_pb_history_by_month_end_with_medians_robust_to_tiny_profits(data):
    # 4 quarters' parent profit 100, parent equity 1000, 10 shares: P/E = 100 × close, P/B = 10 × close (close in thousand đồng)
    q = {k: {"npat_parent": "25", "equity_parent": "1000", "shares": "10"} for k in ("2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1")}
    q["2026-Q2"] = {"npat_parent": "-200", "equity_parent": "1000", "shares": "10"}  # four quarters to Q2/2026 lose money
    write(data.root / "index-history" / "BBB.json", {"symbol": "BBB", "fetched_at": "2026-11-07T08:11:50+00:00", "source": "vndirect:finfo", "quarters": q,
                                                     "closes": [["2025-05-30", "0.5"],   # Q1/2025 is out (15/05) but Q2–Q4/2024 are missing
                                                                ["2026-06-30", "0.1"], ["2026-07-31", "0.2"], ["2026-08-31", "0.3"]]})
    # a 10% bonus issue on 15/07/2026, after both quarters those months rest on: the close has fallen with it, so the shares must rise with it
    write(data.root / "fundamentals" / "BBB.json", {"symbol": "BBB", "share_issues": [{"date": "2026-07-15", "kind": "bonus", "ratio": "0.1"},
                                                                                      {"date": "2026-07-20", "kind": "raise", "ratio": "0.2"}]})
    out = data.dinh_gia_lich_su("bbb")
    pe, pb = out["cua_so"]["3_nam"]["pe"], out["cua_so"]["3_nam"]["pb"]
    assert pe["so_thang"] == 2 and pe["trung_vi"] == "16" and pe["bo_qua_lo"] == 1 and pe["bo_qua_thieu"] == 1  # 10 and 0.2 × 1000 × 11 ÷ 100 = 22
    assert (pe["thap_nhat"], pe["cao_nhat"]) == ("10", "22")
    assert pb["so_thang"] == 3 and pb["trung_vi"] == "2.2" and pb["bo_qua_thieu"] == 1
    assert out["hien_tai"] == {"ngay": "2026-08-31", "pe": None, "pb": "3.3", "gia": "0.3", "nguon_gia": "chuỗi tháng"} and pb["thang_thap_hon_hien_tai"] == "2/3"
    assert "thưởng" in out["cong_thuc"]
    assert out["ngay_cuoi"] == "2026-08-31" and "45 ngày" in out["cong_thuc"] and "tự tính" in out["nguon"]
    assert data.dinh_gia_lich_su("ZZZ")["thieu"] is True


def test_today_s_point_is_the_latest_session_close_when_it_is_newer_than_the_monthly_chain_owner_18_12_2026(data):
    # MBB 18/12/2026: the chain stopped at 14/12 (18.300 đ) while the session closed at 17.750 đ; Định giá now prices today on the latest session
    from datetime import datetime
    from investment_agent.market.series import SeriesStore
    q = {k: {"npat_parent": "25", "equity_parent": "1000", "shares": "10"} for k in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")}
    write(data.root / "index-history" / "CCC.json", {"symbol": "CCC", "fetched_at": "x", "source": "vndirect:finfo", "quarters": q,
                                                     "closes": [["2026-11-30", "0.2"], ["2026-12-14", "0.3"]]})
    write(data.root / "fundamentals" / "CCC.json", {"symbol": "CCC", "share_issues": [{"date": "2026-12-16", "kind": "bonus", "ratio": "0.1"}]})
    SeriesStore(data.root / "trend-sources").upsert("CCC-1d", [(datetime(2026, 12, 17), "0.26"), (datetime(2026, 12, 18), "0.25")])
    out = data.dinh_gia_lich_su("CCC")
    # 0,25 × 1000 × 10 × 1,1 (thưởng 16/12, sau quý 3) = 2.750: P/E 27,5 trên lợi nhuận 4 quý 100, P/B 2,75 trên vốn chủ 1000
    assert out["hien_tai"] == {"ngay": "2026-12-18", "pe": "27.5", "pb": "2.75", "gia": "0.25", "nguon_gia": "phiên mới nhất"}
    assert out["ngay_cuoi"] == "2026-12-14" and out["cua_so"]["3_nam"]["pe"]["thang_thap_hon_hien_tai"] == "1/2"  # 20 below, 30 not
    assert "phiên mới nhất" in out["luu_y"]
    SeriesStore(data.root / "trend-sources").upsert("DDD-1d", [(datetime(2026, 12, 10), "0.9")])  # older than the chain: the chain's close stays
    write(data.root / "index-history" / "DDD.json", {"symbol": "DDD", "fetched_at": "x", "source": "vndirect:finfo", "quarters": q,
                                                     "closes": [["2026-11-30", "0.2"], ["2026-12-14", "0.3"]]})
    assert data.dinh_gia_lich_su("DDD")["hien_tai"] == {"ngay": "2026-12-14", "pe": "30", "pb": "3", "gia": "0.3", "nguon_gia": "chuỗi tháng"}
    from investment_agent.market.valuation_history import cached_history_summary
    assert cached_history_summary(data.root, "DDD")["date"] == "2026-12-14"
    SeriesStore(data.root / "trend-sources").upsert("DDD-1d", [(datetime(2026, 12, 18), "0.25")])  # a new session: the board's cache is renewed
    assert cached_history_summary(data.root, "DDD")["date"] == "2026-12-18"


def test_every_time_the_tools_give_is_in_vietnam_time():
    from investment_agent.public_tools import vn_times
    out = vn_times({"lay_luc": "2026-11-26T08:30:05.123456+00:00", "fetched_at": "2026-11-25T13:04:50+00:00", "ngay": "2026-11-23",
                    "x": {"tep_cap_nhat_luc": "2026-11-26T01:31:00+00:00", "nested": [{"recorded_at": "2026-11-26T00:52:02+00:00"}]},
                    "fetched_at_bad": "not a time", "as_of": "2026-11-25T18:27:00+07:00", "lay_luc2": None})
    assert out["lay_luc"] == "2026-11-26T15:30:05+07:00" and out["fetched_at"] == "2026-11-25T20:04:50+07:00"
    assert out["x"]["tep_cap_nhat_luc"] == "2026-11-26T08:31:00+07:00" and out["x"]["nested"][0]["recorded_at"] == "2026-11-26T07:52:02+07:00"
    assert out["ngay"] == "2026-11-23" and out["fetched_at_bad"] == "not a time" and out["as_of"] == "2026-11-25T18:27:00+07:00"


def test_the_server_answers_in_vietnam_time(data):
    from mcp import Client
    from investment_agent.mcp_server import build_server

    async def run():
        async with Client(build_server(data.root)) as client:
            return await client.call_tool("gia_ngay", {"ma": "VNINDEX"})
    text = anyio.run(run).content[0].text
    assert '"lay_luc": "2026-10-24T17:00:00+07:00"' in text  # OBSERVED is 10:00 UTC


def test_fewer_daily_sessions_than_asked_point_to_the_long_daily_series(data):
    out = data.gia_ngay("VNINDEX", so_phien=60)
    assert len(out["phien"]) == 3 and "2026-11-02" in out["luu_y"] and "lich_su_gia" in out["luu_y"]
    assert "luu_y" not in data.gia_ngay("VNINDEX", so_phien=2)


def test_every_tool_answer_goes_through_vietnam_time():
    import re as _re
    source = (SRC / "mcp_server.py").read_text(encoding="utf-8")
    assert not _re.findall(r"^\s+return data\.", source, flags=_re.M)  # a new tool must wrap its answer in vn_times too


def test_a_securities_firm_set_against_the_other_hose_investment_services_firms(data):
    from investment_agent.market.financial_ratios import DISPLAY
    syms = ["SSA", "SSB", "SSC", "SSD", "SSE", "EVX"]
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": syms, "icb_codes": {s: "8700" for s in syms},
        "icb_names": {"8700": "Dịch vụ tài chính"}, "icb4_codes": {**{s: "8777" for s in syms[:5]}, "EVX": "8773"}}})
    for sym, roe, q in (("SSA", "0.12", "2026-09-30"), ("SSB", "0.08", "2026-09-30"), ("SSC", "0.10", "2026-09-30"), ("SSD", "0.20", "2026-09-30"),
                        ("SSE", "0.30", "2026-06-30"), ("EVX", "0.50", "2026-09-30")):  # SSE not out for Q3; EVX consumer finance, never a peer
        write(data.root / "financial-ratios" / f"{sym}.json", {"symbol": sym, "kind": "securities", "fetched_at": "2026-11-27T01:00:00+00:00",
                                                              "source": "vndirect:finfo", "quarters": {q: {"ROAE_TR_AVG4Q": roe}}})
    out = data.so_sanh_nganh("SSA")
    assert out["nganh"] == "Dịch vụ đầu tư (chứng khoán)" and out["ma_nganh"] == "8777" and out["quy"] == "2026-09-30"
    assert out["so_doanh_nghiep_nganh"] == 4 and out["chua_co_quy_nay"] == 1
    roe = next(c for c in out["chi_so"] if c["ma_chi_so"] == "ROAE_TR_AVG4Q")
    assert roe["ten"] == "ROAE" and roe["trung_vi"] == "0.1" and roe["so_doanh_nghiep"] == 3 and roe["thu_hang"] == "2/4 (cao xuống thấp)"
    assert [c["ma_chi_so"] for c in out["chi_so"]] == [code for code, _, _ in DISPLAY["securities"]]
    assert "ICB cấp 4" in out["luu_y"] and "cấp 2" not in out["luu_y"]
    evx = data.so_sanh_nganh("EVX")
    assert evx["thieu"] is True and "Dịch vụ đầu tư" in evx["ly_do"]


def test_a_securities_firm_without_level_four_codes_in_the_listing_says_so(data):
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": ["SSA"], "icb_codes": {"SSA": "8700"},
                                                                  "icb_names": {"8700": "Dịch vụ tài chính"}}})
    out = data.so_sanh_nganh("SSA")
    assert out["thieu"] is True and "ICB cấp 4" in out["ly_do"]


def _prop(data, day, stocks):
    rec = {"date": day, "source": "vndirect:finfo", "fetched_at": f"{day}T13:00:00+00:00", "khop": True,
           "index": {"buy_volume": "0", "sell_volume": "0", "buy_value": str(sum(b for _, b, _ in stocks)), "sell_value": str(sum(s for _, _, s in stocks))},
           "stocks": {c: {"buy_volume": "10", "sell_volume": "4", "buy_value": str(b), "sell_value": str(s)} for c, b, s in stocks}}
    write(data.root / "proprietary" / f"{day}.json", rec)


TU_DOANH_NOW = datetime(2026, 11, 27, 13, 30, tzinfo=timezone.utc)  # Friday 20:30 in Vietnam


def test_tu_doanh_sums_the_sessions_up_to_the_newest_stored_and_names_the_strongest_net_buys_and_sells(data):
    _prop(data, "2026-11-19", [("FPT", 5, 1), ("SSI", 1, 4)])
    write(data.root / "proprietary" / "2026-11-20.json", {"date": "2026-11-20", "thieu": True, "hoi_luc": "x"})
    _prop(data, "2026-11-23", [("FPT", 3, 0), ("HPG", 0, 2), ("VNM", 2, 2)])
    out = data.tu_doanh(so_phien=3, now=TU_DOANH_NOW)
    assert out["khoang"] == {"so_phien": 3, "so_phien_hoi": 3, "tu": "2026-11-19", "den": "2026-11-23", "phien_co_so": 2,
                             "phien_thieu": ["2026-11-20"], "chua_hoi": [], "phien_hong": [], "cham_phien": 3}  # 25, 26, 27/11 closed with no figures yet (24/11: holiday)
    assert out["toan_san"]["mua_gt"] == "11" and out["toan_san"]["ban_gt"] == "9" and out["toan_san"]["rong_gt"] == "2"
    assert [x["ma"] for x in out["mua_rong_manh"]] == ["FPT"] and out["mua_rong_manh"][0] == {
        "ma": "FPT", "mua_gt": "8", "ban_gt": "1", "rong_gt": "7", "mua_kl": "20", "ban_kl": "8", "rong_kl": "12", "so_phien": 2}
    assert [x["ma"] for x in out["ban_rong_manh"]] == ["SSI", "HPG"]  # VNM nets to zero: in neither list
    assert out["don_vi"].startswith("đồng") and out["nguon"].startswith("VNDirect") and out["phien_khong_khop"] == []


def test_tu_doanh_of_one_ticker_tells_a_session_without_its_trades_from_a_session_without_figures(data):
    _prop(data, "2026-11-19", [("FPT", 5, 1)])
    write(data.root / "proprietary" / "2026-11-20.json", {"date": "2026-11-20", "thieu": True, "hoi_luc": "x"})
    _prop(data, "2026-11-23", [("HPG", 1, 0)])
    out = data.tu_doanh(so_phien=3, ma="fpt", now=TU_DOANH_NOW)
    assert out["ma"] == "FPT" and out["phien"] == [
        {"ngay": "2026-11-19", "mua_gt": "5", "ban_gt": "1", "rong_gt": "4", "mua_kl": "10", "ban_kl": "4", "rong_kl": "6"},
        {"ngay": "2026-11-20", "thieu": True},
        {"ngay": "2026-11-23", "khong_giao_dich": True}]
    assert out["tong"]["rong_gt"] == "4" and out["tong"]["so_phien"] == 1


def test_tu_doanh_clamps_the_window_and_says_when_nothing_is_stored(data):
    assert data.tu_doanh(now=TU_DOANH_NOW)["thieu"] is True
    _prop(data, "2026-11-23", [("FPT", 1, 0)])
    assert data.tu_doanh(so_phien="x", now=TU_DOANH_NOW)["khoang"]["so_phien_hoi"] == 60
    assert data.tu_doanh(so_phien=9999, now=TU_DOANH_NOW)["khoang"]["so_phien_hoi"] == 250
    assert data.tu_doanh(so_phien=0, now=TU_DOANH_NOW)["khoang"]["so_phien_hoi"] == 1
    assert data.tu_doanh(ma="??", now=TU_DOANH_NOW)["thieu"] is True


def test_tu_doanh_tells_sessions_never_asked_from_sessions_vndirect_left_empty_and_gives_the_window_it_has(data):
    _prop(data, "2026-11-23", [("FPT", 1, 0)])
    write(data.root / "proprietary" / "2026-11-20.json", {"date": "2026-11-20", "thieu": True, "hoi_luc": "x"})  # 2026-11-19: no file
    out = data.tu_doanh(so_phien=3, now=TU_DOANH_NOW)
    assert out["khoang"]["phien_thieu"] == ["2026-11-20"] and out["khoang"]["chua_hoi"] == ["2026-11-19"]
    assert out["khoang"]["so_phien"] == 3 and out["khoang"]["so_phien_hoi"] == 3
    wide = data.tu_doanh(so_phien=250, now=TU_DOANH_NOW)  # only 2026 has a calendar here: the window says what it holds
    assert wide["khoang"]["so_phien_hoi"] == 250 and wide["khoang"]["so_phien"] < 250 and wide["khoang"]["tu"] >= "2026-01-01"
    assert "không khớp" in out["luu_y"]


def _foreign(data, day, stocks):
    write(data.root / "foreign" / f"{day}.json", {"date": day, "source": "vndirect:finfo", "fetched_at": f"{day}T13:00:00+00:00",
        "index": {"buy_volume": "0", "sell_volume": "0", "buy_value": "999", "sell_value": "0"},  # VNDirect's VNINDEX row: not the total
        "stocks": {c: {"buy_volume": "10", "sell_volume": "4", "buy_value": str(b), "sell_value": str(s)} for c, b, s in stocks}})


def test_khoi_ngoai_totals_are_the_sum_of_the_stocks_with_the_same_window_as_tu_doanh(data):
    _foreign(data, "2026-11-19", [("FPT", 5, 1), ("SSI", 1, 4)])
    write(data.root / "foreign" / "2026-11-20.json", {"date": "2026-11-20", "thieu": True, "ly_do": "VNDirect trả mọi mã bằng 0 cho phiên này"})
    _foreign(data, "2026-11-23", [("FPT", 3, 0), ("HPG", 0, 2)])
    out = data.khoi_ngoai(so_phien=3, now=TU_DOANH_NOW)
    assert out["khoang"]["phien_thieu"] == ["2026-11-20"] and out["khoang"]["cham_phien"] == 3 and out["khoang"]["so_phien"] == 3
    assert out["toan_san"] == {"mua_gt": "9", "ban_gt": "7", "rong_gt": "2", "mua_kl": "40", "ban_kl": "16", "rong_kl": "24"}
    assert [x["ma"] for x in out["mua_rong_manh"]] == ["FPT"] and [x["ma"] for x in out["ban_rong_manh"]] == ["SSI", "HPG"]
    assert "phien_khong_khop" not in out and out["nguon"].startswith("VNDirect (foreigns")
    one = data.khoi_ngoai(so_phien=3, ma="HPG", now=TU_DOANH_NOW)
    assert [r.get("khong_giao_dich") or r.get("thieu") or r["rong_gt"] for r in one["phien"]] == [True, True, "-2"]


def test_khoi_ngoai_gives_each_net_sold_tickers_share_of_the_foreign_net_selling_owner_15_12_2026(data):
    """Khối ngoại xả tập trung (owner, 15/12/2026; CGBA buổi 3 mục 2.1): a net-sold ticker's share of every net-sold ticker's sales over
    the window asked, 10% or more focused; the app's Dòng tiền board takes 20 sessions."""
    _foreign(data, "2026-11-19", [("FPT", 5, 1), ("SSI", 1, 4)])
    _foreign(data, "2026-11-23", [("FPT", 3, 0), ("HPG", 0, 2), ("VNM", 1000, 1001)])
    out = data.khoi_ngoai(so_phien=3, now=TU_DOANH_NOW)
    assert out["tong_ban_rong_gt"] == "6"  # SSI 3, HPG 2, VNM 1
    sells = {x["ma"]: (x["ty_trong_ban_rong"], x["xa_tap_trung"]) for x in out["ban_rong_manh"]}
    assert sells == {"SSI": ("0.5", True), "HPG": ("0.3333", True), "VNM": ("0.1667", True)}
    assert all("ty_trong_ban_rong" not in x for x in out["mua_rong_manh"])
    assert "10%" in out["luu_y"] and "20 phiên" in out["luu_y"]
    one = data.khoi_ngoai(so_phien=3, ma="HPG", now=TU_DOANH_NOW)
    assert (one["tong"]["ty_trong_ban_rong"], one["tong"]["xa_tap_trung"], one["tong_ban_rong_gt"]) == ("0.3333", True, "6")
    assert data.khoi_ngoai(so_phien=3, ma="FPT", now=TU_DOANH_NOW)["tong"]["ty_trong_ban_rong"] is None  # a net buyer


def test_the_mcp_focus_threshold_is_the_dong_tien_boards():
    from investment_agent.domain.flow_board import FOCUS
    from investment_agent.public_tools import FOREIGN_FOCUS
    assert FOREIGN_FOCUS == FOCUS


def test_khoi_ngoai_share_of_a_ticker_vndirect_left_empty_is_not_given(data):
    _foreign(data, "2026-11-19", [("SSI", 1, 4)])
    rec = json.loads((data.root / "foreign" / "2026-11-19.json").read_text(encoding="utf-8"))
    rec["bo_qua"] = ["HPG"]
    write(data.root / "foreign" / "2026-11-19.json", rec)
    one = data.khoi_ngoai(so_phien=1, ma="HPG", now=TU_DOANH_NOW)
    assert one["tong"]["ty_trong_ban_rong"] is None and one["tong"]["xa_tap_trung"] is None


def test_khoi_ngoai_with_an_empty_store_says_so(data):
    assert data.khoi_ngoai(now=TU_DOANH_NOW)["thieu"] is True


def test_a_ticker_vndirect_left_empty_is_named_and_never_read_as_no_trading(data):
    _foreign(data, "2026-11-19", [("FPT", 5, 1)])
    rec = json.loads((data.root / "foreign" / "2026-11-19.json").read_text(encoding="utf-8"))
    rec["bo_qua"] = ["HPG"]  # VNDirect served HPG with an empty figure that session
    write(data.root / "foreign" / "2026-11-19.json", rec)
    out = data.khoi_ngoai(so_phien=1, now=TU_DOANH_NOW)
    assert out["phien_bo_qua"] == [{"ngay": "2026-11-19", "ma": ["HPG"]}]
    one = data.khoi_ngoai(so_phien=1, ma="HPG", now=TU_DOANH_NOW)
    assert one["phien"] == [{"ngay": "2026-11-19", "thieu": True}]


def test_a_damaged_session_file_is_named_and_left_out_not_the_whole_answer(data):
    _foreign(data, "2026-11-19", [("FPT", 5, 1)])
    (data.root / "foreign" / "2026-11-20.json").write_text("{not json", encoding="utf-8")
    write(data.root / "foreign" / "2026-11-23.json", {"date": "2026-11-23", "stocks": {"FPT": {"buy_value": "1"}}})  # fields missing
    out = data.khoi_ngoai(so_phien=3, now=TU_DOANH_NOW)
    assert out["khoang"]["phien_hong"] == ["2026-11-20", "2026-11-23"] and out["khoang"]["den"] == "2026-11-19"
    assert out["toan_san"]["mua_gt"] == "5"
    _prop(data, "2026-11-19", [("FPT", 5, 1)])
    write(data.root / "proprietary" / "2026-11-23.json", {"date": "2026-11-23", "stocks": {}, "index": None})
    assert data.tu_doanh(so_phien=3, now=TU_DOANH_NOW)["khoang"]["phien_hong"] == ["2026-11-23"]


def test_an_insurer_set_against_the_other_hose_insurers(data):
    from investment_agent.market.financial_ratios import DISPLAY
    syms = ["BMI", "BVH", "MIG", "PGI", "BIC"]
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": syms, "icb_codes": {s: "8500" for s in syms},
                                                                  "icb_names": {"8500": "Bảo hiểm"}}})
    for sym, cr, q in (("BMI", "0.95", "2026-09-30"), ("BVH", "1.02", "2026-09-30"), ("MIG", "0.98", "2026-09-30"), ("PGI", "0.90", "2026-09-30"),
                       ("BIC", "0.80", "2026-06-30")):  # BIC not out for Q3
        write(data.root / "financial-ratios" / f"{sym}.json", {"symbol": sym, "kind": "insurance", "fetched_at": "t", "source": "vndirect:finfo",
                                                              "quarters": {q: {"COMBINED_RATIO_TR": cr}}})
    out = data.so_sanh_nganh("BMI")
    assert out["nganh"] == "Bảo hiểm" and out["chua_co_quy_nay"] == 1 and out["so_doanh_nghiep_nganh"] == 4
    cr = next(c for c in out["chi_so"] if c["ma_chi_so"] == "COMBINED_RATIO_TR")
    assert cr["ten"] == "Tỷ lệ kết hợp" and cr["trung_vi"] == "0.98" and cr["thu_hang"] == "3/4 (cao xuống thấp)"
    assert [c["ma_chi_so"] for c in out["chi_so"]] == [code for code, _, _ in DISPLAY["insurance"]]


def test_sector_history_gives_each_quarters_median_of_the_peers_reporting_it(data):
    from investment_agent.market.sector_compare import sector_history
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": ["KKK", "PPA", "PPB", "PPC"],
        "icb_codes": {s: "8600" for s in ("KKK", "PPA", "PPB", "PPC")}, "icb_names": {"8600": "Bất động sản"}}})
    q = {"KKK": {"2026-06-30": "0.1", "2026-09-30": "0.2"}, "PPA": {"2026-06-30": "0.05", "2026-09-30": "0.06"},
         "PPB": {"2026-06-30": "0.07", "2026-09-30": "0.08"}, "PPC": {"2026-09-30": "0.10"}}  # PPC has no Q2: two peers then
    for sym, by_q in q.items():
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                                      "quarters": {d: {"ROAE_TR_AVG4Q": v} for d, v in by_q.items()}})
    out = sector_history(data.root, "KKK", ["2026-06-30", "2026-09-30"], ("ROAE_TR_AVG4Q",))
    assert out == {"ROAE_TR_AVG4Q": [None, "0.08"]}  # Q2: under 3 peers, no point; never another quarter
    assert sector_history(data.root, "ZZZ", ["2026-09-30"]) == {}


def test_so_sanh_nganh_adds_the_tickers_own_quarters_beside_the_sector_median_of_each(data):
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": ["KKK", "PPA", "PPB", "PPC"],
        "icb_codes": {s: "8600" for s in ("KKK", "PPA", "PPB", "PPC")}, "icb_names": {"8600": "Bất động sản"}}})
    q = {"KKK": {"2026-03-31": "0.09", "2026-06-30": "0.1", "2026-09-30": "0.2"}, "PPA": {"2026-06-30": "0.05", "2026-09-30": "0.06"},
         "PPB": {"2026-06-30": "0.07", "2026-09-30": "0.08"}, "PPC": {"2026-06-30": "0.09", "2026-09-30": "0.10"}}
    for sym, by_q in q.items():
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                                      "names": {"ROAE_TR_AVG4Q": "ROAE"},
                                                                      "quarters": {d: {"ROAE_TR_AVG4Q": v} for d, v in by_q.items()}})
    out = data.so_sanh_nganh("KKK", so_quy=2)
    assert out["quy"] == "2026-09-30" and out["theo_quy"]["quy"] == ["2026-06-30", "2026-09-30"]
    assert out["theo_quy"]["chi_so"]["ROAE_TR_AVG4Q"] == {"gia_tri": ["0.1", "0.2"], "trung_vi": ["0.07", "0.08"]}
    assert data.so_sanh_nganh("KKK")["theo_quy"]["quy"] == ["2026-03-31", "2026-06-30", "2026-09-30"]  # default 4, only 3 exist
    assert data.so_sanh_nganh("KKK", so_quy=99)["theo_quy"]["chi_so"]["ROAE_TR_AVG4Q"]["trung_vi"][0] is None  # Q1: no peer, clamped to 8


def test_cung_chieu_gives_the_tickers_both_bought_or_both_sold_over_the_sessions_both_stores_have(data):
    _foreign(data, "2026-11-19", [("VPB", 5, 0), ("MCH", 0, 4), ("FPT", 3, 0)])
    _foreign(data, "2026-11-20", [("VPB", 5, 0), ("MCH", 0, 4), ("FPT", 3, 0)])
    _prop(data, "2026-11-19", [("VPB", 2, 0), ("MCH", 0, 1), ("FPT", 0, 1)])
    out = data.cung_chieu(so_phien=2, now=TU_DOANH_NOW)
    assert out["khoang"]["tu"] == "2026-11-18" and out["khoang"]["den"] == "2026-11-19" and out["khoang"]["phien_bo"] == 1
    assert out["khoang"]["cham_phien"] == 5  # 20, 23, 25–27/11 closed after the newest session both stores have (24/11: holiday)
    assert out["cung_mua_rong"] == [{"ma": "VPB", "ngoai_rong_gt": "5", "tu_doanh_rong_gt": "2"}]
    assert out["cung_ban_rong"] == [{"ma": "MCH", "ngoai_rong_gt": "-4", "tu_doanh_rong_gt": "-1"}]
    assert out["don_vi"].startswith("đồng") and "watched" not in str(out)


def test_cung_chieu_without_a_common_session_says_so(data):
    _foreign(data, "2026-11-19", [("VPB", 5, 0)])
    assert data.cung_chieu(now=TU_DOANH_NOW)["thieu"] is True


def test_notes_the_source_has_none_for_say_so_with_when_it_was_asked(data):
    write(data.root / "company-notes" / "_absent.json", {"NOO": "2026-12-10T13:13:49+00:00"})
    assert data.thuyet_minh("noo") == {"thieu": True, "ly_do": "Vietcap không có thuyết minh BCTC của NOO (hỏi lúc 2026-12-10T13:13:49+00:00)."}


def test_report_quality_reads_the_stored_annual_lines_and_names_what_each_sign_means(tmp_path):
    """Chất lượng báo cáo (12/12/2026): Piotroski, the warning signs, M-Score and F-Score Dechow of one ticker, from data/fundamentals only."""
    from investment_agent.public_tools import PublicData
    b = 10**9
    row = lambda **v: {k: str(x * b) for k, x in v.items()}  # noqa: E731
    write(tmp_path / "industries.json", {"as_of": "2026-11-25", "source": "vndirect:finfo", "sectors": {"CCC": "Công nghệ Thông tin"}})
    write(tmp_path / "fundamentals" / "CCC.json", {"symbol": "CCC", "fetched_at": "2026-12-12T13:00:00+00:00", "source": "vndirect:finfo", "annual": {
        "2024": row(revenue=90, gross_profit=19, profit=6, total_assets=100, current_assets=55, current_liabilities=40, long_liabilities=28, receivables=11, cfo=8),
        "2025": row(revenue=110, gross_profit=25, profit=9, total_assets=105, current_assets=60, current_liabilities=38, long_liabilities=25, receivables=12, cfo=12)}})
    out = PublicData(tmp_path).chat_luong_bao_cao("ccc")
    assert out["ma"] == "CCC" and out["nganh"] == "Công nghệ Thông tin" and out["lay_luc"] == "2026-12-12T13:00:00+00:00"
    assert out["diem"]["title"] == "F-Score" and out["diem"]["year"] == "2025"
    signs = {s["id"]: s for s in out["dau_hieu"]}
    assert signs["m_score"]["flag"] is None and signs["dechow_f"]["flag"] is None  # lines missing: not evaluated, never guessed
    assert "flag" in out["luu_y"] and "không kết luận gian lận" in out["luu_y"]
    # Quy trình điều tra 5 bước (13/12/2026): every sign sits in one of the five steps
    assert [s["title"] for s in out["quy_trinh"]] == ["Động cơ", "Khoanh vùng", "Dồn tích", "Biến đổi tài sản", "Chất lượng lợi nhuận"]
    assert sorted(i for s in out["quy_trinh"] for i in s["ids"]) == sorted(signs)
    assert "quy_trinh" in out["luu_y"]
    assert PublicData(tmp_path).chat_luong_bao_cao("ZZZ") == {"thieu": True, "ly_do": "Chưa có dữ liệu cơ bản của ZZZ trong kho."}


def test_report_quality_carries_the_auditors_opinion_read_from_the_stored_pages(tmp_path):
    """Ý kiến kiểm toán (13/12/2026): the sign is worked out from data/audit-opinions, like the Định giá board."""
    from investment_agent.public_tools import PublicData
    write(tmp_path / "fundamentals" / "CCC.json", {"symbol": "CCC", "fetched_at": "2026-12-12T13:00:00+00:00", "source": "vndirect:finfo",
                                                   "annual": {}})
    pages = ["Trách nhiệm của Kiểm toán viên ...", "Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi, ngoại trừ ảnh hưởng của vấn đề trên"]
    write(tmp_path / "audit-opinions" / "CCC.json", {"ma": "CCC", "years": {"2025": {
        "tieu_de": "BCTC hợp nhất năm 2025 (đã kiểm toán)", "nguon": "https://x.vn/25.pdf", "trang_nguon": "https://cafef.vn/x",
        "lay_luc": "2026-12-13T13:00:00+00:00", "so_trang_doc": 20, "trang": [8, 9], "van_ban": pages}}})
    signs = {s["id"]: s for s in PublicData(tmp_path).chat_luong_bao_cao("CCC")["dau_hieu"]}
    assert signs["audit_opinion"]["flag"] is True and signs["audit_opinion"]["detail"].startswith("Năm 2025: ngoại trừ (trang 8–9)")


def test_report_quality_carries_the_fourth_quarter_signs_from_the_stored_quarters(tmp_path):
    """Doanh thu dồn vào quý 4, Quý 4 cứu cả năm (13/12/2026): from data/statements, like the Định giá board."""
    from investment_agent.public_tools import PublicData
    write(tmp_path / "fundamentals" / "CCC.json", {"symbol": "CCC", "fetched_at": "2026-12-12T13:00:00+00:00", "source": "vndirect:finfo",
                                                   "annual": {}})
    q = {f"2025-Q{i}": {"npat": str(v * 10**9)} for i, v in enumerate([-50, -150, -50, 280], 1)}
    write(tmp_path / "statements" / "CCC.json", {"symbol": "CCC", "quarters": q})
    signs = {s["id"]: s for s in PublicData(tmp_path).chat_luong_bao_cao("CCC")["dau_hieu"]}
    assert signs["q4_rescue"]["flag"] is True


def test_report_quality_reads_a_banks_bad_loans_from_vietcaps_stored_notes_only(tmp_path):
    """Hộp bánh dự phòng (13/12/2026): groups 3–5 from data/bank-notes (public), never the owner's entered figures."""
    from investment_agent.public_tools import PublicData
    tn = 10**9
    write(tmp_path / "industries.json", {"as_of": "2026-11-25", "source": "vndirect:finfo", "sectors": {"AAA": "Ngân hàng"}})
    write(tmp_path / "fundamentals" / "AAA.json", {"symbol": "AAA", "fetched_at": "x", "source": "vndirect:finfo", "annual": {}})
    write(tmp_path / "financial-ratios" / "AAA.json", {"symbol": "AAA", "kind": "bank", "fetched_at": "x", "source": "vndirect:finfo",
                                                       "quarters": {"2021-12-31": {"ROAA_TR_AVG4Q": "0.02"}}})
    quarters = {"2020-Q4": {"loan_reserve": str(-19243 * tn)}, **{f"2021-Q{i}": {"pbt": str(p * tn)} for i, p in enumerate((6000, 7000, 7000, 7486), 1)}}
    quarters["2021-Q4"]["loan_reserve"] = str(-25740 * tn)
    write(tmp_path / "statements-financial" / "AAA.json", {"symbol": "AAA", "kind": "bank", "quarters": quarters, "years": {}})
    groups = lambda bad, loans: {"loans": str(loans * tn), "group1": str((loans - sum(bad) - 1000) * tn), "group2": str(1000 * tn),  # noqa: E731
                                 **{f"group{i}": str(v * tn) for i, v in zip((3, 4, 5), bad)}}
    write(tmp_path / "bank-notes" / "AAA.json", {"symbol": "AAA", "fetched_at": "x", "source": "vietcap",
                                                 "quarters": {"2020-12-31": groups((500, 320, 4410), 839788), "2021-12-31": groups((1000, 710, 4411), 960750)}})
    signs = {s["id"]: s for s in PublicData(tmp_path).chat_luong_bao_cao("AAA")["dau_hieu"]}
    assert signs["cookie_jar"]["flag"] is True and "nợ xấu nhóm 3–5 6.121 tỷ (Vietcap)" in signs["cookie_jar"]["detail"]


def _positioning_group(data, own_margin, own_turnover):
    """KKK and four peers of "Bất động sản"; peers' gross margins 0,2–0,5 (median 0,35) and turnovers 0,4–1,0 (median 0,7)."""
    syms = ["KKK", "PPA", "PPB", "PPC", "PPD"]
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": syms, "icb_codes": {s: "8600" for s in syms},
                                                                  "icb_names": {"8600": "Bất động sản"}}})
    values = {"KKK": (own_margin, own_turnover), "PPA": ("0.2", "0.4"), "PPB": ("0.3", "0.6"), "PPC": ("0.4", "0.8"), "PPD": ("0.5", "1.0")}
    for sym, (gm, at) in values.items():
        row = {k: v for k, v in (("GROSS_MARGIN_TR", gm), ("APP_ASSET_TURNOVER_TR", at)) if v is not None}
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                                      "names": {}, "quarters": {"2026-09-30": row}})


def test_strategy_positioning_sets_gross_margin_and_asset_turnover_against_the_sector_owner_15_12_2026(data):
    """Định vị chiến lược (owner, 15/12/2026; CGBA buổi 2, Porter's generic strategies): margin above the median and turnover below reads as
    differentiation, the reverse as cost leadership, both above as ahead on both, both below as stuck in the middle; a hint only."""
    _positioning_group(data, "0.45", "0.5")
    p = data.so_sanh_nganh("KKK")["dinh_vi"]
    assert p["nhom"] == "Gần chiến lược khác biệt hóa" and p["bien_gop"] == "cao" and p["vong_quay"] == "thấp"
    assert (p["bien_gop_gia_tri"], p["bien_gop_trung_vi"], p["vong_quay_gia_tri"], p["vong_quay_trung_vi"]) == ("0.45", "0.35", "0.5", "0.7")
    assert "gợi ý" in p["luu_y"]
    _positioning_group(data, "0.25", "0.9")
    assert data.so_sanh_nganh("KKK")["dinh_vi"]["nhom"] == "Gần chiến lược chi phí thấp"
    _positioning_group(data, "0.45", "0.9")
    assert data.so_sanh_nganh("KKK")["dinh_vi"]["nhom"] == "Vượt trội cả biên và vòng quay"
    _positioning_group(data, "0.25", "0.5")
    assert data.so_sanh_nganh("KKK")["dinh_vi"]["nhom"] == "Kẹt ở giữa (biên và vòng quay đều thấp hơn ngành)"
    _positioning_group(data, "0.25", None)
    p = data.so_sanh_nganh("KKK")["dinh_vi"]
    assert p["nhom"] is None and "vòng quay" in p["ly_do"]


def _share_group(data, sales):
    """KKK and four peers of "Bất động sản"; sales: {symbol: {quarter: NET_SALES_TR}}."""
    syms = ["KKK", "PPA", "PPB", "PPC", "PPD"]
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": syms, "icb_codes": {s: "8600" for s in syms},
                                                                  "icb_names": {"8600": "Bất động sản"}}})
    for sym in syms:
        quarters = {q: {"GROSS_MARGIN_TR": "0.3", **({"NET_SALES_TR": v} if v is not None else {})} for q, v in sales.get(sym, {}).items()}
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                                      "names": {}, "quarters": quarters})


def _sales(kkk, peers, quarter="2026-09-30"):
    return {"KKK": {quarter: kkk}, **{s: {quarter: v} for s, v in zip(["PPA", "PPB", "PPC", "PPD"], peers)}}


def _merge(*groups):
    out = {}
    for g in groups:
        for s, qs in g.items():
            out.setdefault(s, {}).update(qs)
    return out


def test_market_share_in_the_sector_with_the_pims_zone_owner_15_12_2026(data):
    """Thị phần trong ngành (owner, 15/12/2026; CGBA buổi 3 mục 6.2, PIMS): the ticker's four-quarter sales over those of every HOSE ticker of
    its sector group, itself included; five zones, 35–40% its own; a year and two years before with the same peers."""
    _share_group(data, _merge(_sales("300", ["100", "200", "200", "200"]), _sales("200", ["200"] * 4, "2025-09-30"),
                              _sales("50", ["150", "150", "100", "50"], "2024-09-30")))
    t = data.so_sanh_nganh("KKK")["thi_phan"]
    assert (t["quy"], t["ty_le"], t["doanh_thu"], t["tong_nganh"], t["so_doanh_nghiep"]) == ("2026-09-30", "0.3", "300", "1000", 5)
    assert t["vung"].startswith("Vùng nguy hiểm (20–35%)") and t["ly_do"] is None and t["thieu_quy_moi"] is None
    assert (t["mot_nam_truoc"]["quy"], t["mot_nam_truoc"]["ty_le"]) == ("2025-09-30", "0.2")
    assert t["mot_nam_truoc"]["vung"].startswith("Vùng nguy hiểm")
    assert (t["hai_nam_truoc"]["ty_le"], t["hai_nam_truoc"]["vung"]) == ("0.1", "Tăng tốc (10–20%)")
    assert "không phải thị phần cả thị trường" in t["luu_y"] and "PIMS" in t["luu_y"]
    for own, zone in (("40", "Khởi đầu (dưới 10%)"), ("540", "Chuyển tiếp (35–40%)"), ("700", "Chi phối (từ 40%)")):
        _share_group(data, _sales(own, ["200", "200", "200", "260"]))
        assert data.so_sanh_nganh("KKK")["thi_phan"]["vung"].startswith(zone), own


def test_market_share_only_where_every_peer_has_sales_else_an_earlier_quarter_owner_15_12_2026(data):
    """A peer without sales makes the total too small: the latest of the ticker's last four quarters where every peer has sales, naming the
    peers missing from the newer one; none of the four, no share and the peers named."""
    newer = _sales("300", ["100", "200", "200", "200"])
    del newer["PPA"]["2026-09-30"]
    _share_group(data, _merge(newer, _sales("100", ["100"] * 4, "2026-06-30")))
    t = data.so_sanh_nganh("KKK")["thi_phan"]
    assert (t["quy"], t["ty_le"]) == ("2026-06-30", "0.2")
    assert t["thieu_quy_moi"] == {"quy": "2026-09-30", "ma": ["PPA"]}
    assert t["mot_nam_truoc"]["ty_le"] is None and t["mot_nam_truoc"]["ly_do"] == "Thiếu doanh thu 4 quý của KKK quý 30/06/2025"
    _share_group(data, newer)
    t = data.so_sanh_nganh("KKK")["thi_phan"]
    assert t["ty_le"] is None and t["vung"] is None
    assert t["ly_do"] == ("Không có quý nào trong 1 quý gần nhất có số của KKK mà mọi mã cùng ngành đều có doanh thu 4 quý "
                          "(quý 30/09/2026 thiếu 1 mã: PPA)")
    _share_group(data, {"KKK": {"2026-09-30": None}})
    assert data.so_sanh_nganh("KKK")["thi_phan"]["ly_do"] == "KKK chưa có doanh thu 4 quý"


def _kkk_focus(data, growth, margin_now, margin_before="0.3"):
    path = data.root / "financial-ratios-general" / "KKK.json"
    rec = json.loads(path.read_text(encoding="utf-8"))
    rec["quarters"]["2026-09-30"].update({k: v for k, v in (("NET_SALES_TR_GRYOY", growth), ("GROSS_MARGIN_TR", margin_now)) if v is not None})
    rec["quarters"].setdefault("2025-09-30", {})["GROSS_MARGIN_TR"] = margin_before
    write(path, rec)


def test_market_share_warns_a_scale_push_in_the_pims_danger_zone_owner_15_12_2026(data):
    """PIMS và trọng tâm (owner, 15/12/2026; CGBA buổi 3 mục 5 và 6.2): in the 20–35% zone with four-quarter sales up 10% or more on a
    year before (Quy mô or Cả hai, as Trọng tâm on the statements), the profit tends to stall: big rivals strike back on price."""
    _share_group(data, _merge(_sales("300", ["100", "200", "200", "200"]), _sales("200", ["200"] * 4, "2025-09-30")))
    _kkk_focus(data, "0.18", "0.292")
    t = data.so_sanh_nganh("KKK")["thi_phan"]
    assert t["trong_tam"] == "Quy mô"
    assert t["nhac"] == ("Ở vùng nguy hiểm mà vẫn đẩy quy mô (doanh thu 4 quý +18% so cùng kỳ, biên gộp −0,8 điểm %): theo PIMS (CGBA buổi 3), "
                         "đối thủ lớn dễ đáp trả bằng giá và khuyến mại, chi phí giành khách tăng, lợi nhuận dễ chững; xem biên gộp các quý tới.")
    _kkk_focus(data, "0.18", "0.32")
    t = data.so_sanh_nganh("KKK")["thi_phan"]
    assert t["trong_tam"] == "Cả hai" and "biên gộp +2 điểm %" in t["nhac"]
    _kkk_focus(data, "0.05", "0.32")
    t = data.so_sanh_nganh("KKK")["thi_phan"]
    assert t["trong_tam"] == "Hiệu quả" and t["nhac"] is None
    _kkk_focus(data, "0.18", None, margin_before="x")  # no gross margin a year before: still a scale push, the margin said missing
    assert "biên gộp chưa có số cùng kỳ" in data.so_sanh_nganh("KKK")["thi_phan"]["nhac"]
    _share_group(data, _sales("40", ["200", "200", "200", "260"]))  # Khởi đầu: no reminder
    _kkk_focus(data, "0.5", "0.3")
    assert data.so_sanh_nganh("KKK")["thi_phan"]["nhac"] is None


def test_the_focus_cuts_match_the_statement_table():
    from investment_agent.market.sector_compare import FOCUS_MARGIN as M, FOCUS_SALES as S
    from investment_agent.valuation.statement_table import FOCUS_MARGIN, FOCUS_SALES
    assert (S, M) == (FOCUS_SALES, FOCUS_MARGIN)


def test_positioning_warns_when_the_ticker_lies_far_outside_its_sector_owner_15_12_2026(data):
    """A margin or turnover beyond the quartiles by more than 1,5 times their spread (Tukey's fences) says the group may not share the
    ticker's business (an integrated producer among traders, as HPG among Thép): the label is kept, a warning added."""
    _positioning_group(data, "0.45", "0.5")
    assert data.so_sanh_nganh("KKK")["dinh_vi"]["canh_bao"] is None
    _positioning_group(data, "0.95", "0.5")  # peers 0,2–0,5: quartiles 0,275 and 0,425, upper fence 0,65
    w = data.so_sanh_nganh("KKK")["dinh_vi"]["canh_bao"]
    assert w.startswith("Biên gộp 95% nằm xa ngoài khoảng của ngành (tứ phân vị 27,5%–42,5%)")
    assert "mô hình kinh doanh" in w
    _positioning_group(data, "0.45", "0.01")  # turnover peers 0,4–1,0: lower fence 0,05
    assert data.so_sanh_nganh("KKK")["dinh_vi"]["canh_bao"].startswith("Vòng quay tổng tài sản 0,01 lần nằm xa ngoài khoảng của ngành")


def test_bcg_cell_from_relative_share_and_sector_growth_owner_15_12_2026(data):
    """Ma trận BCG (owner, 15/12/2026; CGBA buổi 4 phần III): relative share = the ticker's four-quarter sales over its largest peer's (high
    from 1 time), sector growth = the group's four-quarter sales over a year before (high from 10%), both at the share's quarter."""
    from investment_agent.market.sector_compare import compare_sector

    _share_group(data, _merge(_sales("300", ["100", "200", "200", "200"]), _sales("200", ["150"] * 4, "2025-09-30")))
    b = compare_sector(data.root, "KKK")["thi_phan"]["bcg"]
    assert (b["quy"], b["o"], b["thi_phan_tuong_doi"], b["doi_thu_lon_nhat"], b["tang_truong_nganh"]) == ("2026-09-30", "Ngôi sao", "1.5", "PPB", "0.25")
    assert b["ly_do"] is None and "Máy hút tiền" in b["chien_luoc"] and "CGBA buổi 4" in b["luu_y"]
    _share_group(data, _merge(_sales("300", ["100", "200", "200", "200"]), _sales("300", ["100", "200", "200", "200"], "2025-09-30")))
    b = compare_sector(data.root, "KKK")["thi_phan"]["bcg"]
    assert (b["o"], b["tang_truong_nganh"]) == ("Bò sữa", "0") and "Máy sinh tiền" in b["chien_luoc"]
    _share_group(data, _merge(_sales("200", ["100", "200", "200", "300"]), _sales("200", ["150"] * 4, "2025-09-30")))
    b = compare_sector(data.root, "KKK")["thi_phan"]["bcg"]
    assert (b["o"], b["thi_phan_tuong_doi"], b["doi_thu_lon_nhat"]) == ("Dấu hỏi", "0.6667", "PPD")
    _share_group(data, _merge(_sales("200", ["100", "200", "200", "300"]), _sales("200", ["100", "200", "200", "300"], "2025-09-30")))
    b = compare_sector(data.root, "KKK")["thi_phan"]["bcg"]
    assert b["o"] == "Con chó" and "đổi mới" in b["chien_luoc"]
    _share_group(data, _merge(_sales("200", ["200", "100", "100", "100"]), _sales("100", ["100"] * 4, "2025-09-30")))
    assert compare_sector(data.root, "KKK")["thi_phan"]["bcg"]["o"] == "Ngôi sao"  # level with the largest peer: 1 time counts as high


def test_bcg_says_what_is_missing_owner_15_12_2026(data):
    """A peer without sales a year before leaves the growth unknown: no cell, the peers named; no share, no cell. Only Định giá shows the
    cell (owner): so_sanh_nganh leaves it out."""
    from investment_agent.market.sector_compare import compare_sector

    before = _sales("200", ["150"] * 4, "2025-09-30")
    del before["PPC"]["2025-09-30"]
    _share_group(data, _merge(_sales("300", ["100", "200", "200", "200"]), before))
    b = compare_sector(data.root, "KKK")["thi_phan"]["bcg"]
    assert b["o"] is None and b["thi_phan_tuong_doi"] == "1.5"
    assert b["ly_do"] == "Thiếu doanh thu 4 quý cùng kỳ năm trước (quý 30/09/2025) của 1 mã: PPC"
    _share_group(data, {"KKK": {"2026-09-30": None}})
    assert compare_sector(data.root, "KKK")["thi_phan"]["bcg"] is None


def _debt_group(data, kkk: dict, peers=("0.25", "0.4286", "0.6667")):
    """KKK and three peers of "Bất động sản" at Q3/2026; peers' debt-to-equity 0.25, 0.4286, 0.6667 give debt ratios 20%, 30%, 40%."""
    syms = ["KKK", "PPA", "PPB", "PPC"]
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": syms, "icb_codes": {s: "8600" for s in syms},
                                                                  "icb_names": {"8600": "Bất động sản"}}})
    rows = {"KKK": kkk, **{s: {"DEBT_TO_EQUITY_AQ": v} for s, v in zip(syms[1:], peers)}}
    for sym, row in rows.items():
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                                      "names": {}, "quarters": {"2026-09-30": {"ROAE_TR_AVG4Q": "0.1", **row}}})


def test_capital_structure_against_the_sector_median_owner_15_12_2026(data):
    """Cấu trúc vốn tối ưu (owner, 15/12/2026; CGBA buổi 4 phần V): debt ÷ (debt + equity) against the peers' median at the same quarter;
    over-leveraged from 15 points above it, room to borrow at half of it or below; at risk of bankruptcy when over-leveraged with interest
    cover under 1,5 times or EBIT negative."""
    from investment_agent.market.sector_compare import compare_sector

    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "1", "INTEREST_COVERAGE_TR": "1.2", "DIVIDEND_PAID_TR": "0"})
    c = compare_sector(data.root, "KKK")["cau_truc_von"]
    assert (c["quy"], c["ty_le_no"], c["trung_vi_nganh"], c["so_doanh_nghiep"]) == ("2026-09-30", "0.5", "0.3", 3)
    assert (c["nhom"], c["canh_bao"], c["ly_do"]) == ("Vay quá mức, có nguy cơ phá sản", True, None)
    assert c["cau"].startswith("Khả năng trả lãi 4 quý 1,2 lần: lợi nhuận hoạt động gần như chỉ đủ trả lãi; theo bài, bán bớt tài sản")
    assert "trung vị ngành làm mốc" in c["luu_y"]
    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "1", "INTEREST_COVERAGE_TR": "-0.5", "DIVIDEND_PAID_TR": "120000000000"})
    c = compare_sector(data.root, "KKK")["cau_truc_von"]
    assert c["nhom"] == "Vay quá mức, có nguy cơ phá sản" and c["cau"].endswith("Vẫn chia cổ tức tiền mặt 120 tỷ trong 4 quý.")
    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "1", "INTEREST_COVERAGE_TR": "5", "DIVIDEND_PAID_TR": "120000000000"})
    c = compare_sector(data.root, "KKK")["cau_truc_von"]
    assert (c["nhom"], c["canh_bao"]) == ("Vay quá mức, không có nguy cơ phá sản", True)
    assert c["cau"].startswith("Vay quá mức mà vẫn chia cổ tức tiền mặt 120 tỷ trong 4 quý: theo bài, nên giữ lại lợi nhuận")
    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "1", "INTEREST_COVERAGE_TR": "5", "DIVIDEND_PAID_TR": "0"})
    c = compare_sector(data.root, "KKK")["cau_truc_von"]
    assert (c["nhom"], c["canh_bao"]) == ("Vay quá mức, không có nguy cơ phá sản", False) and "đúng hướng của bài" in c["cau"]
    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "0.1765"})  # 15%: half the median
    c = compare_sector(data.root, "KKK")["cau_truc_von"]
    assert (c["nhom"], c["canh_bao"]) == ("Còn dư địa đòn bẩy", False) and "HPG 2017–2018" in c["cau"]
    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "0.6667"})
    c = compare_sector(data.root, "KKK")["cau_truc_von"]
    assert (c["ty_le_no"], c["nhom"], c["cau"]) == ("0.4", "Gần mức của ngành", None)


def test_capital_structure_says_what_is_missing_owner_15_12_2026(data):
    from investment_agent.market.sector_compare import compare_sector

    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "1"})
    c = compare_sector(data.root, "KKK")["cau_truc_von"]
    assert (c["nhom"], c["canh_bao"]) == ("Vay quá mức", False)
    assert c["cau"] == "Chưa có khả năng trả lãi 4 quý (VNDirect) để xét nguy cơ phá sản."
    _debt_group(data, {})
    c = compare_sector(data.root, "KKK")["cau_truc_von"]
    assert c["nhom"] is None and c["ly_do"] == "KKK chưa có vay ÷ vốn chủ quý 30/09/2026"
    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "-2"})
    assert compare_sector(data.root, "KKK")["cau_truc_von"]["ly_do"] == "Vay ÷ vốn chủ âm (vốn chủ âm): không tính được tỷ lệ nợ"
    _debt_group(data, {"DEBT_TO_EQUITY_AQ": "1"}, peers=("0.25", None, None))
    assert compare_sector(data.root, "KKK")["cau_truc_von"]["ly_do"] == "Dưới 3 doanh nghiệp cùng ngành có vay ÷ vốn chủ quý này"


def test_so_sanh_nganh_gives_the_bcg_cell_with_its_cash_flows_and_the_capital_structure_owner_15_12_2026(data):
    """Owner, 15/12/2026: Claude reads Ma trận BCG (with Dòng tiền khớp ô BCG from the stored statements) and Cấu trúc vốn too."""
    _share_group(data, _merge(_sales("300", ["100", "200", "200", "200"]), _sales("200", ["150"] * 4, "2025-09-30")))
    quarters = {q: {"capex": str(-10 * 10**9), "depreciation": str(30 * 10**9)} for q in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")}
    write(data.root / "statements" / "KKK.json", {"symbol": "KKK", "quarters": quarters, "years": {}})
    out = data.so_sanh_nganh("KKK")
    b = out["thi_phan"]["bcg"]
    assert b["o"] == "Ngôi sao" and b["dong_tien"]["canh_bao"] is True and b["dong_tien"]["cau"].startswith("Ngôi sao mà không đầu tư mở rộng")
    assert out["cau_truc_von"]["ly_do"] == "KKK chưa có vay ÷ vốn chủ quý 30/09/2026"
    (data.root / "statements" / "KKK.json").unlink()
    assert data.so_sanh_nganh("KKK")["thi_phan"]["bcg"]["dong_tien"] is None  # no statements kept: no cash-flow line


def test_published_valuation_carries_the_cost_of_capital_on_damodarans_premium_owner_16_12_2026(data):
    """Chi phí vốn (CGBA bài 3.2) for Claude: Ke, WACC and ROIC against WACC, on Damodaran's premium only (never the owner's setting)."""
    from investment_agent.market.leading import MacroStore
    write(data.root / "valuation-check" / "BBB.json", {"fetched_at": "2026-11-25T13:04:50+00:00", "date": "2026-11-23", "market_cap": "191",
                                                        "pe": "11.26", "pb": "1.02", "shares": "1245", "profit_quarter": "2026-Q3"})
    MacroStore(data.root).upsert("vn10y", [(date(2026, 11, 20), "4")], entry="auto")
    write(data.root / "beta.json", {"values": {"BBB": {"beta": "1", "date": "2026-11-20"}}, "market_caps": {"BBB": {"value": "1000000000000", "date": "2026-11-20"}}})
    write(data.root / "erp.json", {"erp": "0.08", "published": "2026-02-16"})
    write(data.root / "statements" / "BBB.json", {"symbol": "BBB", "quarters": {"2025-Q3": {"equity": "900"}, "2026-Q3": {"equity": "1000"}}})
    write(data.root / "financial-ratios-general" / "BBB.json", {"quarters": {"2026-09-30": {"ROIC_TR_AVG4Q": "0.15"}}})
    cost = data.dinh_gia_ma("BBB")["chi_phi_von"]
    assert cost["rf"] == {"gia_tri": "4", "ngay": "2026-11-20"} and cost["beta"] == {"gia_tri": "1", "ngay": "2026-11-20"}
    assert cost["erp"] == "8" and cost["nguon_erp"] == "Damodaran (Việt Nam), bảng ngày 2026-02-16"
    assert cost["wacc"]["ke"] == "0.1200" and cost["wacc"]["wacc"] == "0.12"  # no borrowing: WACC = Ke = 4% + 1 × 8%
    assert cost["roic_wacc"]["huy_gia_tri"] is False and cost["roic_wacc"]["chenh_lech"] == "0.03"


def test_published_valuation_carries_sector_multiples_and_ev_ebitda_history_owner_16_12_2026(data):
    """Định giá công ty (CGBA bài 4.1) for Claude: P/E, P/B of every HOSE peer with outliers out, and the ticker's own EV/EBITDA history."""
    write(data.root / "valuation-check" / "BBB.json", {"fetched_at": "2026-11-25T13:04:50+00:00", "date": "2026-11-23", "market_cap": "191",
                                                        "pe": "11.26", "pb": "1.02", "shares": "1245", "profit_quarter": "2026-Q3"})
    peers = ("CCC", "DDD", "EEE", "FFF", "GGG")
    write(data.root / "hose-listing.json", {"listing": {"icb_codes": {s: "2350" for s in ("BBB",) + peers}, "icb_names": {"2350": "Xây dựng"}}})
    write(data.root / "beta.json", {"multiples": {"CCC": {"pe": "8", "pb": "1", "date": "2026-12-15"}, "DDD": {"pe": "10", "pb": "2", "date": "2026-12-15"},
                                                  "EEE": {"pe": "12", "pb": "3", "date": "2026-12-15"}, "FFF": {"pe": "14", "pb": None, "date": "2026-12-15"},
                                                  "GGG": {"pe": "95", "pb": "-1", "date": "2026-12-15"}, "BBB": {"pe": "30", "pb": "2.5"}}})
    out = data.dinh_gia_ma("BBB")["boi_so_tham_chieu"]
    peer = out["cung_nganh"]
    assert peer["nhom"] == "Xây dựng (ICB cấp 2)" and peer["ngay"] == "2026-12-15"
    assert peer["pe"] == {"trung_vi": "11", "so_ma": 4, "bo_outlier": 1}  # 95 out by Tukey's fences
    assert peer["pb"] == {"trung_vi": "2", "so_ma": 3, "bo_outlier": 0}  # negative and missing P/B are not multiples
    # Bội số lệch ngành (16/12/2026): BBB's own VNDirect multiples against the log-scale fences of 8, 10, 12, 14, 95
    assert peer["lech_nganh"]["pe"] == {"cua_ma": "30", "rao_duoi": "6.0368", "rao_tren": "23.191", "muc": "cao bất thường", "reason": None,
                                        "roe_ngam_dinh": None, "roe_trung_vi_nhom": None, "q3_q1": "1.4", "phan_tan_rong": False,
                                        "loi_nhuan_4_quy_so_binh_quan_3_nam": None}
    assert peer["lech_nganh"]["pb"]["muc"] is None and peer["lech_nganh"]["pb"]["reason"].startswith("Cần ít nhất 4 mã")
    assert out["ev_ebitda_lich_su"]["reason"].startswith("Cần EV/EBITDA của ít nhất 12 quý") and out["ev_ebitda_lich_su"]["trung_vi"] is None


def test_published_valuation_says_why_there_is_no_sector_group(data):
    write(data.root / "valuation-check" / "BBB.json", {"fetched_at": "x", "date": "2026-11-23", "market_cap": "191", "pe": "11", "pb": "1",
                                                        "shares": "1245", "profit_quarter": "2026-Q3"})
    peer = data.dinh_gia_ma("BBB")["boi_so_tham_chieu"]["cung_nganh"]
    assert peer["pe"] is None and peer["reason"]


def test_published_valuation_carries_beta_over_several_windows_and_the_liquidity_check_owner_19_12_2026(data):
    """Beta theo nhiều khung (CGBA buổi 6) for Claude: 100/250/500 sessions and VN30 with R², from public closes; and the thin-trading flag."""
    from datetime import timedelta
    from investment_agent.market.series import SeriesStore
    write(data.root / "valuation-check" / "BBB.json", {"fetched_at": "2026-11-25T13:04:50+00:00", "date": "2026-11-23", "market_cap": "191",
                                                        "pe": "11.26", "pb": "1.02", "shares": "1245", "profit_quarter": "2026-Q3"})
    days = [datetime(2026, 1, 1) + timedelta(days=i) for i in range(120)]
    index = [1000 * (1 + 0.01 * ((i % 3) - 1)) + i for i in range(120)]
    store = SeriesStore(data.root / "trend-sources")
    store.upsert("VNINDEX-1d", [(d, str(v)) for d, v in zip(days, index)])
    store.upsert("BBB-1d", [(d, str(v / 10)) for d, v in zip(days, index)])
    cost = data.dinh_gia_ma("BBB")["chi_phi_von"]
    rows = {k["phien"]: k for k in cost["beta_khung"]["khung"]}
    assert rows[100]["beta"] == "1.0000" and rows[100]["r2"] == "1.0000" and rows[100]["rieng"] == "0.0000"
    assert rows[250]["ly_do"] == "Chưa đủ 250 phiên chung với VN-Index (có 119)"
    assert cost["beta_khung"]["vn30"]["ly_do"] == "Chưa có chuỗi giá VN30" and "R²" in cost["beta_khung"]["luu_y"]
    assert cost["thanh_khoan"]["ly_do"] == "Chưa có khối lượng khớp của mã" and cost["thanh_khoan"]["nguong"] == 100000
    assert cost["thanh_khoan"]["dlom"] == "0.01" and cost["thanh_khoan"]["ke_dlom"] is None and cost["beta_khung"]["canh_bao"] is None


def test_published_valuation_places_the_ticker_against_the_security_market_line_owner_19_12_2026(data):
    """Đường SML (CGBA buổi 6) for Claude, for the ticker asked about only: its 250-session return against Rf + β × (Rm − Rf)."""
    from datetime import timedelta
    from investment_agent.market.leading import MacroStore
    from investment_agent.market.series import SeriesStore
    write(data.root / "valuation-check" / "BBB.json", {"fetched_at": "2026-11-25T13:04:50+00:00", "date": "2026-11-23", "market_cap": "191",
                                                        "pe": "11.26", "pb": "1.02", "shares": "1245", "profit_quarter": "2026-Q3"})
    cost = data.dinh_gia_ma("BBB")["chi_phi_von"]
    assert cost["sml"]["ly_do"] == "Chưa có lợi suất trái phiếu Chính phủ 10 năm" and cost["sml"]["ma"] is None
    MacroStore(data.root).upsert("vn10y", [(date(2026, 11, 20), "4")], entry="auto")
    days = [datetime(2025, 9, 1) + timedelta(days=i) for i in range(300)]
    index = [1000 * (1 + 0.01 * ((i % 3) - 1)) + i for i in range(300)]
    store = SeriesStore(data.root / "trend-sources")
    store.upsert("VNINDEX-1d", [(d, str(v)) for d, v in zip(days, index)])
    store.upsert("BBB-1d", [(d, str(v / 10)) for d, v in zip(days, index)])
    sml = data.dinh_gia_ma("BBB")["chi_phi_von"]["sml"]
    assert sml["ly_do"] is None and sml["rf"] == {"value": "0.0400", "date": "2026-11-20"} and sml["phien"] == 250
    assert sml["ma"]["beta"] == "1.0000" and sml["ma"]["loai"] == "bang_thi_truong" and sml["ma"]["alpha"] == "0.0000"
    assert "rows" not in sml and "held" not in sml["ma"]  # one ticker, never the watchlist or the ledger


def test_report_quality_carries_the_published_figures_revised_from_the_stored_log(tmp_path):
    """Số đã công bố bị sửa (21/12/2026): from data/statement-revisions, like the Định giá board."""
    from investment_agent.public_tools import PublicData
    write(tmp_path / "fundamentals" / "CCC.json", {"symbol": "CCC", "fetched_at": "x", "source": "vndirect:finfo", "annual": {}})
    signs = {s["id"]: s for s in PublicData(tmp_path).chat_luong_bao_cao("CCC")["dau_hieu"]}
    assert signs["published_revised"]["flag"] is False
    write(tmp_path / "statement-revisions" / "CCC.json", {"symbol": "CCC", "revisions": [
        {"period": "2024", "line": "pbt", "old": "5000000000", "new": "9000000000", "kind": "years", "seen_on": "2026-11-30"}]})
    signs = {s["id"]: s for s in PublicData(tmp_path).chat_luong_bao_cao("CCC")["dau_hieu"]}
    assert signs["published_revised"]["flag"] is True and signs["published_revised"]["detail"].startswith("Năm 2024, LNTT: 5 tỷ → 9 tỷ")


def test_report_quality_gives_the_restated_sign_the_year_end_pb_like_the_board(tmp_path, monkeypatch):
    """P/B tính lại theo vốn chủ đã sửa (21/12/2026): the same year-end P/B as Định giá, from the stored closes and fundamentals."""
    import investment_agent.valuation.quality as quality
    from investment_agent.public_tools import PublicData
    seen = {}
    real = quality.report_quality
    monkeypatch.setattr(quality, "report_quality", lambda *a, **kw: (seen.setdefault("pb", kw.get("pb_history")), real(*a, **kw))[1])
    write(tmp_path / "fundamentals" / "CCC.json", {"symbol": "CCC", "fetched_at": "x", "source": "vndirect:finfo", "annual": {}, "years": {}, "quarters": {}})
    PublicData(tmp_path).chat_luong_bao_cao("CCC")
    assert seen["pb"] == {}  # no year with a price and equity: an empty history, never a guess


def test_statements_give_the_cash_flow_sign_pattern_of_each_period_owner_22_12_2026(tmp_path):
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "CCC.json").write_text(json.dumps({"source": "vndirect:finfo", "years": {
        "2024": {"cfo": "100", "cfi": "-150", "cff": "60"}, "2025": {"cfo": "-5", "cfi": "-10", "cff": "0"}, "2023": {"cfo": "1", "cfi": "2"}}}),
        encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=3)
    assert out["mau_dau_dong_tien"] == {"2024": "+ − +: kinh doanh tạo tiền, đầu tư nhiều hơn nên vay hoặc phát hành thêm",
                                         "2025": "− − +: kinh doanh âm mà vẫn đầu tư, nhờ vay hoặc phát hành"}
    assert "mau_dau_dong_tien" not in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")


def test_sector_comparison_adds_the_owner_safety_thresholds_apart_owner_22_12_2026(data):
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": ["KKK", "PPA", "PPB", "PPC"],
                                                                  "icb_codes": {s: "8600" for s in ("KKK", "PPA", "PPB", "PPC")},
                                                                  "icb_names": {"8600": "Bất động sản"}}})
    for sym in ("KKK", "PPA", "PPB", "PPC"):
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                                      "names": {"CURRENT_RATIO_AQ": "Thanh toán hiện thời"},
                                                                      "quarters": {"2026-09-30": {"CURRENT_RATIO_AQ": "0.8", "DEBT_TO_EQUITY_AQ": "0.5"}}})
    write(data.root / "statements" / "KKK.json", {"symbol": "KKK", "quarters": {"2026-Q3": {"current_assets": "300", "inventory": "200",
                                                                                           "current_liabilities": "400"}}})
    q = data.so_sanh_nganh("KKK")["quy_uoc_chuan"]
    by = {c["ma_chi_so"]: c for c in q["chi_so"]}
    assert list(by) == ["CURRENT_RATIO_AQ", "APP_QUICK_RATIO", "DEBT_TO_EQUITY_AQ", "INTEREST_COVERAGE_TR", "DEBT_EBITDA"]
    assert by["CURRENT_RATIO_AQ"] == {"ma_chi_so": "CURRENT_RATIO_AQ", "ten": "Thanh toán hiện thời", "gia_tri": "0.8",
                                      "nguong": "thanh toán hiện thời từ 1 lần", "vuot": True, "dong_von": False,
                                      "nguong_tren": by["CURRENT_RATIO_AQ"]["nguong_tren"]}
    assert by["CURRENT_RATIO_AQ"]["nguong_tren"].startswith("trên 4 lần") and "dong_von" not in by["DEBT_TO_EQUITY_AQ"]
    assert by["APP_QUICK_RATIO"]["gia_tri"] == "0.25" and by["APP_QUICK_RATIO"]["vuot"] is True
    assert by["DEBT_TO_EQUITY_AQ"]["vuot"] is False and by["DEBT_EBITDA"]["gia_tri"] is None and by["DEBT_EBITDA"]["vuot"] is None
    assert q["quy"] == "2026-09-30" and "Quy ước an toàn tối thiểu" in q["luu_y"]


def test_ratio_tools_name_the_lesson_group_of_each_general_ratio_owner_22_12_2026(data):
    write(data.root / "financial-ratios-general" / "BBB.json", {"symbol": "BBB", "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                               "names": {}, "quarters": {"2026-09-30": {"ROAE_TR_AVG4Q": "0.08"}}})
    groups = data.chi_so_tai_chinh("BBB")["nhom_chi_so"]
    assert list(groups)[:2] == ["Khả năng thanh toán", "Hoạt động"] and "CURRENT_RATIO_AQ" in groups["Khả năng thanh toán"]
    assert "APP_QUICK_RATIO" not in groups["Khả năng thanh toán"]  # the app's own quick ratio is not in this tool's VNDirect figures
    assert "APP_CASH_RATIO" not in groups["Khả năng thanh toán"]
    write(data.root / "hose-listing.json", {"at": "t", "listing": {"symbols": ["KKK", "PPA", "PPB", "PPC"],
                                                                  "icb_codes": {s: "8600" for s in ("KKK", "PPA", "PPB", "PPC")},
                                                                  "icb_names": {"8600": "Bất động sản"}}})
    for sym in ("KKK", "PPA", "PPB", "PPC"):
        write(data.root / "financial-ratios-general" / f"{sym}.json", {"symbol": sym, "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                                      "names": {}, "quarters": {"2026-09-30": {"ROAE_TR_AVG4Q": "0.1"}}})
    by = {c["ma_chi_so"]: c for c in data.so_sanh_nganh("KKK")["chi_so"]}
    assert by["ROAE_TR_AVG4Q"]["nhom"] == "Sinh lợi" and by["DEBT_EBITDA"]["nhom"] == "Nợ và đòn bẩy"


def test_yearly_statements_give_the_dupont_factors_of_each_year_owner_22_12_2026(tmp_path):
    (tmp_path / "statements").mkdir()
    year = lambda rev, npat, eq: {"revenue": str(rev), "npat_parent": str(npat), "total_assets": "2000", "equity": str(eq), "minority_equity": "10"}  # noqa: E731
    (tmp_path / "statements" / "CCC.json").write_text(json.dumps({"source": "vndirect:finfo", "years": {
        "2023": year(1000, 50, 1000), "2024": year(1000, 100, 1010)}}), encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=2)
    assert out["dupont"]["2024"] == {"bien_rong": "0.1000", "vong_quay": "0.50", "don_bay": "2.01", "roa": "0.0500", "roe": "0.1005",
                                     "don_bay_them": "0.0505", "nhan_to_doi": None}  # 2023 has no factors to change from
    assert out["dupont"]["2023"]["roe"] is None  # no year before for the averages
    assert "dupont" not in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")


def test_yearly_statements_give_the_profitability_ladder_of_each_year_owner_22_12_2026(tmp_path):
    (tmp_path / "statements").mkdir()
    year = lambda gp: {"revenue": "1000", "gross_profit": str(gp), "selling": "50", "admin": "30", "pbt": "100", "npat_parent": "80"}  # noqa: E731
    (tmp_path / "statements" / "CCC.json").write_text(json.dumps({"source": "vndirect:finfo", "years": {"2024": year(200), "2025": year(90)}}),
                                                     encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=2)
    assert out["sinh_loi"]["2024"] == {"bien_gop": "0.2000", "bien_lntt": "0.1000", "bien_rong": "0.0800", "dem_lai_gop": "0.4000",
                                       "lai_gop_mong": False}
    assert out["sinh_loi"]["2025"]["dem_lai_gop"] == "0.8889" and out["sinh_loi"]["2025"]["lai_gop_mong"] is True  # 80 of 90
    assert "sinh_loi" not in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")


def test_yearly_statements_give_the_growth_chain_with_eps_on_the_company_s_own_basis_owner_22_12_2026(tmp_path):
    (tmp_path / "statements").mkdir()
    (tmp_path / "audit-opinions").mkdir()
    year = lambda rev, npat, eps: {"revenue": str(rev), "npat_parent": str(npat), "eps": str(eps)}  # noqa: E731
    (tmp_path / "statements" / "CCC.json").write_text(json.dumps({"source": "vndirect:finfo", "years": {
        "2024": year(1000, 100, 1000), "2025": year(1500, 200, 1500)}}), encoding="utf-8")
    page = "BÁO CÁO KẾT QUẢ HOẠT ĐỘNG KINH DOANH\n70 Lãi cơ bản trên cổ phiếu 30 1.500 1.000"
    (tmp_path / "audit-opinions" / "CCC.json").write_text(json.dumps({"ma": "CCC", "years": {
        "2025": {"so_trang_doc": 20, "kqkd": {"trang": [8], "van_ban": [page]}}}}), encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=2)
    chain = out["chuoi_tang_truong"]["2025"]
    assert (chain["doanh_thu"], chain["lnst_cong_ty_me"], chain["eps_cung_co_so"], chain["lnst_hon_eps"], chain["khong_ve_co_phieu"]) \
        == ("0.5000", "1.0000", "0.5000", "0.5000", True)
    assert "2024" not in out["chuoi_tang_truong"]  # no year before it in the store
    assert "chuoi_tang_truong" not in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")


def test_yearly_statements_give_the_cash_cycle_of_each_year_owner_22_12_2026(tmp_path):
    """Bộ chỉ số hoạt động: the days of Bảng số tài chính, on average balances and 365 days."""
    (tmp_path / "statements").mkdir()
    year = lambda inv, ar, pay: {"revenue": "2000", "cogs": "1600", "inventory": str(inv), "ar_customers": str(ar), "payables_st": str(pay)}  # noqa: E731
    (tmp_path / "statements" / "CCC.json").write_text(json.dumps({"source": "vndirect:finfo", "years": {
        "2024": year(100, 50, 60), "2025": year(300, 150, 100)}}), encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=2)
    assert out["chu_ky_tien"]["2025"] == {"vong_quay_ton_kho": "8.00", "vong_quay_phai_thu": "20.00", "vong_quay_phai_tra": "20.00",
                                          "so_ngay_ton_kho": "45.6", "so_ngay_thu_tien": "18.3", "so_ngay_tra_nguoi_ban": "18.3",
                                          "chu_ky_tien_mat": "45.6"}
    assert out["chu_ky_tien"]["2024"]["so_ngay_ton_kho"] is None  # no year before for the averages
    assert "chu_ky_tien" not in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")


def test_ratio_tool_adds_the_app_quick_and_cash_ratios_by_quarter_owner_22_12_2026(data):
    write(data.root / "financial-ratios-general" / "BBB.json", {"symbol": "BBB", "kind": "general", "fetched_at": "t", "source": "vndirect:finfo",
                                                               "names": {}, "quarters": {"2026-09-30": {"CURRENT_RATIO_AQ": "1.2"}}})
    write(data.root / "statements" / "BBB.json", {"symbol": "BBB", "quarters": {
        "2026-Q3": {"current_assets": "300", "inventory": "100", "current_liabilities": "400", "cash": "60"},
        "2026-Q2": {"current_assets": "300", "inventory": "100", "current_liabilities": "400"}}})
    own = data.chi_so_tai_chinh("BBB")["chi_so_ung_dung"]
    assert own["APP_QUICK_RATIO"]["ky"] == {"2026-09-30": "0.50"} and own["APP_CASH_RATIO"]["ky"] == {"2026-09-30": "0.15"}
    assert own["APP_IMMEDIATE_RATIO"]["ky"] == {}  # no short-term investments line: blank, not cash alone
    assert own["APP_CASH_RATIO"]["ten"].startswith("Thanh toán bằng tiền") and own["APP_QUICK_RATIO"]["nhom"] == "Khả năng thanh toán"


def test_yearly_statements_give_the_liquidity_ratios_of_each_year_owner_22_12_2026(tmp_path):
    """Bài Chỉ số thanh khoản HPG: the four liquidity ratios of Bảng số tài chính, by year."""
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "CCC.json").write_text(json.dumps({"source": "vndirect:finfo", "years": {
        "2025": {"current_assets": "300", "inventory": "100", "cash": "40", "st_investments": "60", "current_liabilities": "200"}}}), encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=2)
    assert out["thanh_khoan"]["2025"] == {"hien_hanh": "1.50", "nhanh": "1.00", "bang_tien": "0.20", "tuc_thoi": "0.50"}
    assert "thanh_khoan" not in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")


def test_yearly_statements_give_the_capital_structure_of_each_year_owner_23_12_2026(tmp_path):
    """Bài Chỉ số cấu trúc vốn HPG: Cấu trúc vốn of Bảng số tài chính by year, with EBIT ÷ interest."""
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "CCC.json").write_text(json.dumps({"source": "vndirect:finfo", "years": {
        "2025": {"st_debt": "300", "lt_debt": "200", "cash": "40", "st_investments": "60", "equity": "1000", "total_assets": "2000",
                 "pbt": "150", "interest": "50", "depreciation": "100"}}}), encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=2)
    assert out["cau_truc_von"]["2025"] == {"d_e": "0.50", "no_rong_von_chu": "0.40", "vay_dai_han_von_chu": "0.20",
                                           "vay_dai_han_tong_tai_san": "0.1000", "no_rong_ebitda": "1.33", "tra_lai": "4.00"}
    assert "cau_truc_von" not in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")


def test_yearly_statements_give_the_cash_payout_of_each_year_owner_23_12_2026(tmp_path):
    """Bài Cấu trúc vốn (mục tỷ lệ trả cổ tức): Cổ tức tiền of Bảng số tài chính by year."""
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "CCC.json").write_text(json.dumps({"source": "vndirect:finfo", "years": {
        "2025": {"dividends_paid": "-40", "npat_parent": "100"}, "2024": {"npat_parent": "-5"}}}), encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=2)
    assert out["co_tuc"]["2025"] == {"co_tuc_tien_da_tra": "40", "ty_le_tra": "0.4000", "ty_le_giu_lai": "0.6000"}
    assert out["co_tuc"]["2024"] == {"co_tuc_tien_da_tra": None, "ty_le_tra": None, "ty_le_giu_lai": None}
    assert "co_tuc" not in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")


def test_a_company_whose_year_ends_in_june_is_told_its_years_are_calendar_years(tmp_path):
    from investment_agent.public_tools import PublicData
    b = 10**9
    row = lambda **v: {k: str(x * b) for k, x in v.items()}  # noqa: E731
    write(tmp_path / "industries.json", {"as_of": "2026-11-25", "source": "vndirect:finfo", "sectors": {"CCC": "Thực phẩm và đồ uống"}})
    write(tmp_path / "fundamentals" / "CCC.json", {"symbol": "CCC", "fetched_at": "2026-12-12T13:00:00+00:00", "source": "vndirect:finfo", "annual": {
        "2025": row(revenue=110, gross_profit=25, profit=9, total_assets=105, current_assets=60, current_liabilities=38, long_liabilities=25)}})
    write(tmp_path / "statements" / "CCC.json", {"symbol": "CCC", "source": "vndirect:finfo", "fetched_at": "2026-12-12T13:00:00+00:00",
                                                  "quarters": {}, "years": {"2025": {"revenue": "1"}}})
    data = PublicData(tmp_path)
    assert data.chat_luong_bao_cao("CCC")["ghi_chu_nam_tai_chinh"] is None and data.bao_cao_tai_chinh("CCC", ky="nam")["ghi_chu_nam_tai_chinh"] is None
    write(tmp_path / "audit-opinions" / "CCC.json", {"ma": "CCC", "years": {"2025": {"van_ban": ["cho năm tài chính kết thúc ngày 30 tháng 6 năm 2025"]}},
                                                      "ban_nien": {}})
    # Chất lượng báo cáo runs on the company's own years (23/12/2026); the calendar years of the statement tool are said to be such
    assert data.chat_luong_bao_cao("CCC")["ghi_chu_nam_tai_chinh"].startswith("Năm tài chính của công ty kết thúc 30/06: các năm ở đây là năm tài chính")
    note = data.bao_cao_tai_chinh("CCC", ky="nam")["ghi_chu_nam_tai_chinh"]
    assert note.startswith("Năm ở đây là năm dương lịch của VNDirect") and "30/06" in note
    assert "ghi_chu_nam_tai_chinh" not in data.bao_cao_tai_chinh("CCC", ky="quy")


def test_the_fiscal_year_note_of_the_statement_tool_also_reads_the_whole_statement_kept(tmp_path):
    import gzip
    from investment_agent.public_tools import PublicData
    write(tmp_path / "statements" / "CCC.json", {"symbol": "CCC", "source": "vndirect:finfo", "fetched_at": "2026-12-12T13:00:00+00:00",
                                                  "quarters": {}, "years": {"2025": {"revenue": "1"}}})
    (tmp_path / "bctc-text" / "CCC").mkdir(parents=True)
    with gzip.open(tmp_path / "bctc-text" / "CCC" / "2025.json.gz", "wt", encoding="utf-8") as f:
        json.dump({"ma": "CCC", "nam": "2025", "trang": ["cho năm tài chính kết thúc ngày 30 tháng 9 năm 2025"]}, f)
    assert "30/09" in PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam")["ghi_chu_nam_tai_chinh"]


def test_the_statement_tool_gives_a_june_company_its_own_years_named_by_their_end(tmp_path):
    """Chế độ Năm tài chính (owner, 23/12/2026): ky nam_tai_chinh, four quarters a year, named NTC 06/2025."""
    from investment_agent.public_tools import PublicData
    qs = {"2024-Q3": "10", "2024-Q4": "20", "2025-Q1": "30", "2025-Q2": "40"}
    write(tmp_path / "statements" / "CCC.json", {"symbol": "CCC", "source": "vndirect:finfo", "fetched_at": "2026-12-12T13:00:00+00:00",
                                                  "quarters": {p: {"revenue": v, "npat": v, "equity": "500", "eps": "1"} for p, v in qs.items()},
                                                  "years": {"2025": {"revenue": "1"}}})
    data = PublicData(tmp_path)
    assert data.bao_cao_tai_chinh("CCC", ky="nam_tai_chinh") == {"thieu": True, "ly_do": "Chưa đọc được ngày kết thúc năm tài chính của CCC."}
    write(tmp_path / "audit-opinions" / "CCC.json", {"ma": "CCC", "years": {"2025": {"van_ban": ["cho năm tài chính kết thúc ngày 30 tháng 6 năm 2025"]}},
                                                      "ban_nien": {}})
    out = data.bao_cao_tai_chinh("CCC", ky="nam_tai_chinh")
    assert out["ky"] == {"NTC 06/2025": {"equity": "500", "npat": "100", "revenue": "100"}}  # EPS left out: quarterly EPS do not add up
    assert out["ket_thuc"] == "30/06" and "4 quý" in out["cach_tinh"] and "EPS" in out["cach_tinh"]
    assert set(out["sinh_loi"]) <= {"NTC 06/2025"} and "ghi_chu_nam_tai_chinh" not in out
    write(tmp_path / "audit-opinions" / "CCC.json", {"ma": "CCC", "years": {"2025": {"van_ban": ["cho năm tài chính kết thúc ngày 31 tháng 12 năm 2025"]}},
                                                      "ban_nien": {}})
    assert data.bao_cao_tai_chinh("CCC", ky="nam_tai_chinh")["ly_do"] == "Năm tài chính của CCC kết thúc 31/12: dùng ky nam."
    assert data.bao_cao_tai_chinh("CCC", ky="thang")["ly_do"] == "Kỳ phải là quy, nam hoặc nam_tai_chinh."


def test_yearly_statements_split_ebit_and_stress_the_interest_cover_owner_25_12_2026(tmp_path):
    """EBIT chia cho ai of each year (and three years added up), and Sức chịu đựng trả lãi of the latest four quarters, as on the ticker's page."""
    (tmp_path / "statements").mkdir()
    year = {"pbt": "80", "interest": "20", "tax": "16", "npat": "64", "dividends_paid": "-14"}
    quarter = {"pbt": "50", "interest": "10", "st_debt": "300", "lt_debt": "200"}
    record = {"source": "vndirect:finfo", "years": {"2023": year, "2024": year, "2025": year},
              "quarters": {"2025-Q4": quarter, "2026-Q1": quarter, "2026-Q2": quarter, "2026-Q3": quarter}}
    path = tmp_path / "statements" / "CCC.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    out = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam", so_ky=1)
    parts = {"lai_vay": "0.2000", "thue": "0.1600", "co_tuc": "0.1400", "giu_lai": "0.5000"}
    assert out["chia_ebit"] == {"2025": {**parts, "ba_nam": parts}}  # three years added up even when one is asked for
    assert out["no_rong_doi"]["2025"] == {"doi": None, "kinh_doanh": None, "capex": None, "co_tuc": None, "phat_hanh": None, "con_lai": None,
                                          "ba_nam": dict.fromkeys(("doi", "kinh_doanh", "capex", "co_tuc", "phat_hanh", "con_lai"))}
    s = out["suc_chiu_dung_tra_lai"]
    assert (s["quy"], s["ebit_4_quy"], s["lai_vay_4_quy"], s["no_vay"], s["so_lan"]) == ("2026-Q3", "240", "40", "500", "6.0000")
    assert (s["ebit_giam_con_4_lan"], s["ebit_giam_vua_du_tra_lai"], s["lai_vay_tren_no"], s["ly_do"]) == ("0.3333", "0.8333", "0.0800", None)
    assert s["bang"][0] == {"ebit_giam": "0%", "lai_suat_tang_0": "6.0000", "lai_suat_tang_1": "5.3333", "lai_suat_tang_2": "4.8000", "lai_suat_tang_3": "4.3636"}
    assert "không phải dự báo" in s["cach_tinh"]
    quarterly = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="quy")
    assert "no_rong_doi" not in quarterly and "chia_ebit" not in quarterly and "suc_chiu_dung_tra_lai" not in quarterly
    del record["quarters"]["2026-Q1"]
    path.write_text(json.dumps(record), encoding="utf-8")
    s = PublicData(tmp_path).bao_cao_tai_chinh("CCC", ky="nam")["suc_chiu_dung_tra_lai"]
    assert s["so_lan"] is None and s["bang"] == [] and "2026-Q1" in s["ly_do"]


def test_report_quality_quotes_a_changed_scope_of_consolidation_from_the_stored_filings(tmp_path):
    """Đổi phạm vi hợp nhất (26/12/2026): from data/filings, like the Định giá board."""
    from investment_agent.public_tools import PublicData
    write(tmp_path / "fundamentals" / "CCC.json", {"symbol": "CCC", "fetched_at": "x", "source": "vndirect:finfo", "annual": {}})
    write(tmp_path / "filings" / "CCC" / "0000000000000001.json", {
        "ma": "CCC", "id": "0000000000000001", "loai": "bctc", "tieu_de": "Báo cáo tài chính hợp nhất quý 3 năm 2026", "ngay": "2026-10-28", "nguon": "u",
        "ocr": 0, "trang_chua_doc": [], "trang": ["Từ ngày 1/1/2026, Tập đoàn thay đổi phương pháp hợp nhất đối với VT."]})
    sign = next(s for s in PublicData(tmp_path).chat_luong_bao_cao("CCC")["dau_hieu"] if s["id"] == "consolidation_scope")
    assert sign["flag"] is True and "“Từ ngày 1/1/2026, Tập đoàn thay đổi phương pháp hợp nhất đối với VT.”" in sign["detail"]
