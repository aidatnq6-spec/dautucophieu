"""Monthly trade figures from Cục Hải quan's import and export tables (sơ bộ), for Chuỗi giá trị (owner, 21/12/2026): pharma imports,
then steel, rubber, fertiliser and garment exports, steel imports and the average import price of plastics."""
import json
from datetime import date

import pytest

from investment_agent.market.customs_imports import (CUSTOMS_RELEASES, MAX_AGE_DAYS, SERIES, fetch_customs_imports, parse_monthly_rows,
                                                     parse_monthly_table, parse_release_list, parse_releases)
from investment_agent.market.leading import CUSTOMS_SERIES, MacroError, MacroStore

FILES = "https://files.customs.gov.vn/CustomsCMS/TONG_CUC"


def _release(ma: int, title: str, url: str) -> dict:
    return {"MA": ma, "TIEU_DE": title, "FILE_SO_BO": url, "FILE_CHINH_THUC": "http://10.224.128.185:8080/resources/x.pdf"}


RELEASES = json.dumps({"d": {"arrTTMoiCongBo": [
    _release(8697, "Nhập khẩu hàng hóa của doanh nghiệp có vốn đầu tư trực tiếp nước ngoài (FDI) tháng 11/2026", f"{FILES}/2026/12/10/a.pdf"),
    _release(8693, "Nhập khẩu hàng hóa từ ngày 16/11/2026 đến hết ngày 30/11/2026", f"{FILES}/2026/12/4/b.pdf"),
    _release(8695, "Nhập khẩu hàng hóa tháng  11/2026", f"{FILES}/2026/12/4/2026-t11-2n(vn-sb).pdf"),
    _release(8694, "Xuất khẩu hàng hóa tháng 11/2026", f"{FILES}/2026/12/4/2026-t11-2x(vn-sb).pdf"),
    _release(8699, "Xuất khẩu hàng hóa sang một số nước/vùng lãnh thổ chia theo mặt hàng chủ yếu tháng 11/2026", f"{FILES}/2026/12/10/c.pdf"),
    _release(8741, "Nhập khẩu hàng hóa tháng 03/2026", f"{FILES}/2026/4/9/2026-T3-2N(VN-SB)-1.pdf"),
    _release(8490, "Nhập khẩu hàng hóa tháng 03/2026", f"{FILES}/2026/4/8/2026-T3-2N(VN-SB)-1.pdf"),
    _release(8716, "Nhập khẩu hàng hóa tháng 12/2026", "http://10.224.128.185:8080/resources/CTTDT/thang/2026-T12T-2N(VN-SB).pdf"),
]}})


def test_the_release_list_gives_each_month_s_public_import_and_export_tables_once():
    """Only "Nhập/Xuất khẩu hàng hóa tháng MM/YYYY" on the public file host; a month listed twice keeps the first (the newer upload);
    a link to the customs network inside (not yet released) is skipped."""
    assert parse_release_list(RELEASES) == {("n", date(2026, 11, 30)): f"{FILES}/2026/12/4/2026-t11-2n(vn-sb).pdf",
                                            ("x", date(2026, 11, 30)): f"{FILES}/2026/12/4/2026-t11-2x(vn-sb).pdf",
                                            ("n", date(2026, 3, 31)): f"{FILES}/2026/4/9/2026-T3-2N(VN-SB)-1.pdf"}


def test_a_release_list_without_monthly_tables_is_unreadable():
    with pytest.raises(MacroError):
        parse_release_list(json.dumps({"d": {"arrTTMoiCongBo": []}}))


def test_every_series_read_is_a_value_chain_series():
    assert set(SERIES) == set(CUSTOMS_SERIES)


# The text pypdf gives for the tables (customs, Tháng 11 năm 2026). A row in USD: the month's value, the year so far, then two %;
# a row in tonnes: the month's tonnes and value, the year's tonnes and value, then four %.
IMPORTS = """CỤC HẢI QUAN
BỘ TÀI CHÍNH
Tháng 11 năm 2026
NHẬP KHẨU HÀNG HÓA THEO THÁNG
Ban CNTT & Thống kê Hải quan
TỔNG TRỊ GIÁ USD  61.081.646.277  572.490.185.5646,5 39,5
 16 Than các loại Tấn  5.792.740  833.070.635  68.688.378  8.542.364.2978,3 17,4 13,4 41,1
 22 Sản phẩm hóa chất USD  716.050.394  7.508.474.9341,9 11,1
 23 Nguyên phụ liệu dược phẩm USD  35.673.408  424.592.9555,4 -4,4
 24 Dược phẩm USD  438.400.786  3.811.188.08424,2 -0,9
 28 Chất dẻo nguyên liệu Tấn  910.393  1.435.757.275  8.907.529  12.991.425.5065,1 9,7 1,7 13,9
 29 Sản phẩm từ chất dẻo USD  1.000.000  9.000.0001,0 1,0
 42 Sắt thép các loại Tấn  1.202.972  948.678.560  14.052.913  10.564.297.538-5,4 -3,1 -1,6 5,6
 43 Sản phẩm từ sắt thép USD  1.000.000  9.000.0001,0 1,0"""
EXPORTS = """CỤC HẢI QUAN
Tháng 11 năm 2026
XUẤT KHẨU HÀNG HÓA THEO THÁNG
 21 Phân bón các loại Tấn  134.922  71.862.604  2.491.798  1.350.509.664-18,4 -19,7 34,2 70,5
 24 Cao su Tấn  149.763  359.531.295  1.384.094  2.906.236.1321,9 3,2 -17,1 -0,6
 25 Sản phẩm từ cao su USD  1.000.000  9.000.0001,0 1,0
 31 Hàng dệt, may USD  3.181.662.116  36.925.752.951-6,4 2,6
 39 Sắt thép các loại Tấn  1.100.165  823.045.974  11.011.791  7.789.057.2685,8 2,9 19,5 28,1"""
NOV = date(2026, 11, 30)
TODAY = date(2026, 12, 21)


def test_the_import_table_gives_pharma_values_steel_tonnes_and_the_plastics_and_coal_prices():
    """The average import price of plastics, and of coal (all kinds, for Giá than luyện thép), is the month's value over its tonnes, in
    USD a tonne to two places (owner, 21/12/2026)."""
    assert parse_monthly_table(IMPORTS) == ("n", NOV, {"vn_import_pharma_inputs": "35673408", "vn_import_pharma": "438400786",
                                                       "vn_import_steel_qty": "1202972", "vn_import_plastic_price": "1577.07",
                                                       "vn_import_coal_price": "143.81"})


def test_the_export_table_gives_garment_value_and_steel_rubber_fertiliser_tonnes():
    assert parse_monthly_table(EXPORTS) == ("x", NOV, {"vn_export_garment": "3181662116", "vn_export_steel_qty": "1100165",
                                                       "vn_export_rubber_qty": "149763", "vn_export_fertiliser_qty": "134922"})


@pytest.mark.parametrize("text", [
    IMPORTS.replace("NHẬP KHẨU HÀNG HÓA THEO THÁNG", "NHẬP KHẨU HÀNG HÓA THEO KỲ"),  # a half-month table
    IMPORTS.replace("Tháng 11 năm 2026", ""),  # no month
    IMPORTS.replace(" 24 Dược phẩm USD  438.400.786  3.811.188.08424,2 -0,9", ""),  # a row gone
    IMPORTS.replace("35.673.408  424.592.955", "435.673.408  24.592.955"),  # the month above the year so far: misread columns
    IMPORTS.replace("1.202.972  948.678.560  14.052.913", "1.202.972  948.678.560  1.052.913"),  # tonnes above the year's
    EXPORTS.replace("Cao su Tấn", "Cao su USD"),  # a tonnage row without its tonnes
])
def test_a_table_that_is_not_the_month_s_table_or_reads_wrong_is_unreadable(text):
    with pytest.raises(MacroError):
        parse_monthly_table(text)


def test_january_s_month_equals_its_year_so_far():
    jan = IMPORTS.replace("Tháng 11 năm 2026", "Tháng 1 năm 2026").replace("424.592.9555,4", "35.673.408-24,2")
    assert parse_monthly_table(jan)[2]["vn_import_pharma_inputs"] == "35673408"


def _tables(months: dict) -> dict[str, bytes]:
    return {url: (IMPORTS if kind == "n" else EXPORTS).replace("Tháng 11 năm 2026", f"Tháng {d.month} năm {d.year}").encode()
            for (kind, d), url in months.items()}


def test_fetch_keeps_each_new_table_once_with_its_file(tmp_path):
    store = MacroStore(tmp_path)
    months = parse_release_list(RELEASES)
    tables = _tables(months)
    posts, gets = [], []

    def post(url, body):
        posts.append((url, body))
        return RELEASES

    def get_bytes(url):
        gets.append(url)
        return tables[url]

    out = fetch_customs_imports(store, post=post, get_bytes=get_bytes, text_of=bytes.decode, sleep=lambda s: None, today=TODAY)
    assert out == {k: "ok" for k in SERIES}
    # moi_cong_bo_id -1 leaves the list of recent releases out of the answer (checked live, 21/12/2026)
    assert posts[0][0] == CUSTOMS_RELEASES and posts[0][1]["take"] >= 200 and posts[0][1]["moi_cong_bo_id"] == 0
    assert [(o["date"], o["value"], o["source_url"]) for o in store.read("vn_import_pharma")] == [
        ("2026-03-31", "438400786", months[("n", date(2026, 3, 31))]), ("2026-11-30", "438400786", months[("n", NOV)])]
    assert {o["ban"] for o in store.read("vn_import_pharma")} == {"so_bo"}  # each figure says which release it is
    assert [(o["date"], o["source_url"]) for o in store.read("vn_export_rubber_qty")] == [("2026-11-30", months[("x", NOV)])]
    gets.clear()
    fetch_customs_imports(store, post=post, get_bytes=get_bytes, text_of=bytes.decode, sleep=lambda s: None)
    assert gets == []  # a table already kept is not read again


def test_a_month_kept_before_a_series_was_added_is_read_again(tmp_path):
    """Pharma imports were kept first (21/12/2026); the next run reads those months again for the series added since."""
    store = MacroStore(tmp_path)
    store.upsert("vn_import_pharma", [(NOV, "438400786")], entry="auto")
    store.upsert("vn_import_pharma_inputs", [(NOV, "35673408")], entry="auto")
    months = parse_release_list(RELEASES)
    gets = []
    fetch_customs_imports(store, post=lambda u, b: RELEASES, get_bytes=lambda u: gets.append(u) or _tables(months)[u], text_of=bytes.decode,
                          sleep=lambda s: None)
    assert months[("n", NOV)] in gets
    assert [o["date"] for o in store.read("vn_import_steel_qty")] == ["2026-03-31", "2026-11-30"]


def test_fetch_reports_a_failed_table_against_its_own_series_and_keeps_the_others(tmp_path):
    store = MacroStore(tmp_path)
    months = parse_release_list(RELEASES)
    tables = _tables(months)
    tables[months[("n", date(2026, 3, 31))]] = b"not a table"
    out = fetch_customs_imports(store, post=lambda u, b: RELEASES, get_bytes=tables.__getitem__, text_of=bytes.decode, sleep=lambda s: None,
                                today=TODAY)
    assert {k for k, v in out.items() if v != "ok"} == {k for k, (kind, _, _) in SERIES.items() if kind == "n"}
    assert set(out.values()) == {"ok", "error:customs_table_unreadable"}  # the reason, for Nhắc lỗi nguồn (owner, 21/12/2026)
    assert [o["date"] for o in store.read("vn_import_pharma_inputs")] == ["2026-11-30"]


def test_fetch_reads_at_most_a_set_number_of_tables_a_run(tmp_path):
    many = json.dumps({"d": {"arrTTMoiCongBo": [_release(i, f"Nhập khẩu hàng hóa tháng {m:02d}/{y}", f"{FILES}/{y}/{m}.pdf")
                                                 for i, (y, m) in enumerate([(2025, m) for m in range(1, 13)] + [(2026, m) for m in range(1, 13)])]}})
    gets = []
    store = MacroStore(tmp_path)
    fetch_customs_imports(store, post=lambda u, b: many, get_bytes=lambda u: gets.append(u) or IMPORTS.encode(), text_of=bytes.decode,
                          sleep=lambda s: None, per_run=20)
    assert len(gets) == 20 and gets[0].endswith("/2026/12.pdf")  # newest first, so a gap fills from the present


# Nhắc lỗi nguồn for Hải quan (owner, 21/12/2026): a renamed row fails only its own series, the reason is kept, and a series with no new
# month for MAX_AGE_DAYS is reported even when every listed table was read.

def test_a_renamed_row_fails_only_its_own_series_and_the_rest_of_the_table_is_kept(tmp_path):
    renamed = EXPORTS.replace("Hàng dệt, may", "Hàng dệt và may mặc")
    assert parse_monthly_rows(renamed)[3] == {"vn_export_garment": "customs_row_missing"}
    store = MacroStore(tmp_path)
    months = parse_release_list(RELEASES)
    tables = _tables(months) | {months[("x", NOV)]: renamed.encode()}
    out = fetch_customs_imports(store, post=lambda u, b: RELEASES, get_bytes=tables.__getitem__, text_of=bytes.decode, sleep=lambda s: None,
                                today=TODAY)
    assert out["vn_export_garment"] == "error:customs_row_missing"
    assert {k: v for k, v in out.items() if k != "vn_export_garment"} == {k: "ok" for k in SERIES if k != "vn_export_garment"}
    assert [o["date"] for o in store.read("vn_export_rubber_qty")] == ["2026-11-30"] and store.read("vn_export_garment") == []


def test_a_misread_row_keeps_its_reason():
    assert parse_monthly_rows(IMPORTS.replace("35.673.408  424.592.955", "435.673.408  24.592.955"))[3] == {
        "vn_import_pharma_inputs": "customs_row_misread"}


def test_an_unreadable_release_list_says_so_and_a_connection_error_keeps_its_type(tmp_path):
    store = MacroStore(tmp_path)
    empty = json.dumps({"d": {"arrTTMoiCongBo": []}})
    assert set(fetch_customs_imports(store, post=lambda u, b: empty, get_bytes=bytes, today=TODAY).values()) == {"error:customs_releases_unreadable"}

    def down(url, body):
        raise ConnectionError
    assert set(fetch_customs_imports(store, post=down, get_bytes=bytes, today=TODAY).values()) == {"error:ConnectionError"}


def test_a_series_without_a_new_month_for_75_days_is_reported_even_when_every_table_was_read(tmp_path):
    """Hải quan still answers but lists no new month: the run reads nothing and would say ok; past the Vĩ mô table's 75 days it is stale."""
    assert MAX_AGE_DAYS == 75
    store = MacroStore(tmp_path)
    months = parse_release_list(RELEASES)
    tables = _tables(months)
    fetch = lambda today: fetch_customs_imports(store, post=lambda u, b: RELEASES, get_bytes=tables.__getitem__, text_of=bytes.decode,  # noqa: E731
                                                sleep=lambda s: None, today=today)
    assert set(fetch(TODAY).values()) == {"ok"}
    assert set(fetch(date(2027, 2, 13)).values()) == {"ok"}  # 75 days after 30/11/2026
    assert fetch(date(2027, 2, 14)) == {k: "error:customs_stale" for k in SERIES}


# Số chính thức (owner, 21/12/2026): each month's table comes out sơ bộ early the next month, may be điều chỉnh months later, and
# chính thức about a year and a half on; a link to the customs network inside is a release not yet out.
INSIDE = "http://10.224.128.185:8080/resources/CTTDT/thang/x(VN-CT).pdf"


def _versions(ma, title, sb, dc="", ct=INSIDE):
    return {"MA": ma, "TIEU_DE": title, "FILE_SO_BO": sb, "FILE_DIEU_CHINH": dc, "FILE_CHINH_THUC": ct}


VERSIONS = json.dumps({"d": {"arrTTMoiCongBo": [
    _versions(1, "Xuất khẩu hàng hóa tháng 11/2026", f"{FILES}/2026/12/4/x11-sb.pdf"),
    _versions(2, "Xuất khẩu hàng hóa tháng 06/2026", f"{FILES}/2026/7/6/x06-sb.pdf", dc=f"{FILES}/2026/9/23/2026-T06T-2X(TV-DC).pdf"),
    _versions(3, "Nhập khẩu hàng hóa tháng 03/2026", f"{FILES}/2026/4/9/n03-sb-new.pdf"),
    _versions(4, "Nhập khẩu hàng hóa tháng 03/2026", f"{FILES}/2026/4/8/n03-sb.pdf", dc=f"{FILES}/2026/9/23/2026-T03T-2N(VN-DC).pdf"),
    _versions(5, "Nhập khẩu hàng hóa tháng 11/2025", f"{FILES}/2025/12/8/n11-sb.pdf", ct=f"{FILES}/2026/5/18/2025-T11T-2N(VN-CT).pdf"),
]}})


def test_each_month_takes_its_best_public_release_official_then_adjusted_then_preliminary():
    assert parse_releases(VERSIONS) == {
        ("x", NOV): (f"{FILES}/2026/12/4/x11-sb.pdf", "so_bo"),
        ("x", date(2026, 6, 30)): (f"{FILES}/2026/9/23/2026-T06T-2X(TV-DC).pdf", "dieu_chinh"),
        ("n", date(2026, 3, 31)): (f"{FILES}/2026/9/23/2026-T03T-2N(VN-DC).pdf", "dieu_chinh"),  # the better of a month listed twice
        ("n", date(2025, 11, 30)): (f"{FILES}/2026/5/18/2025-T11T-2N(VN-CT).pdf", "chinh_thuc")}
    assert parse_release_list(VERSIONS)[("n", date(2025, 11, 30))] == f"{FILES}/2026/5/18/2025-T11T-2N(VN-CT).pdf"


def test_a_month_kept_preliminary_is_read_again_once_when_a_better_release_is_out(tmp_path):
    store = MacroStore(tmp_path)
    old = date(2025, 11, 30)
    sb, ct = f"{FILES}/2025/12/8/n11-sb.pdf", f"{FILES}/2026/5/18/2025-T11T-2N(VN-CT).pdf"
    for key, (kind, _, _) in SERIES.items():
        if kind == "n":
            store.upsert(key, [(old, "1")], entry="auto", source_url=sb)
    seen = store.read("vn_import_pharma")[0]["first_seen"]
    listing = json.dumps({"d": {"arrTTMoiCongBo": [_versions(5, "Nhập khẩu hàng hóa tháng 11/2025", sb, ct=ct)]}})
    official = IMPORTS.replace("Tháng 11 năm 2026", "Tháng 11 năm 2025").encode()
    gets = []
    fetch = lambda: fetch_customs_imports(store, post=lambda u, b: listing, get_bytes=lambda u: gets.append(u) or official,  # noqa: E731
                                          text_of=bytes.decode, sleep=lambda s: None, today=date(2025, 12, 21))
    fetch()
    assert gets == [ct]
    point = store.read("vn_import_pharma")[0]
    assert (point["value"], point["source_url"], point["ban"], point["first_seen"]) == ("438400786", ct, "chinh_thuc", seen)
    fetch()
    assert gets == [ct]  # read once
