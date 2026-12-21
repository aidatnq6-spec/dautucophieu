"""Nhập khẩu dược theo tháng from Cục Hải quan's monthly import table (sơ bộ), for Chuỗi giá trị Dược phẩm (owner, 21/12/2026)."""
import json
from datetime import date

import pytest

from investment_agent.market.customs_imports import (CUSTOMS_RELEASES, fetch_customs_imports, parse_monthly_imports,
                                                     parse_release_list)
from investment_agent.market.leading import MacroError, MacroStore

FILES = "https://files.customs.gov.vn/CustomsCMS/TONG_CUC"


def _release(ma: int, title: str, url: str) -> dict:
    return {"MA": ma, "TIEU_DE": title, "FILE_SO_BO": url, "FILE_CHINH_THUC": "http://10.224.128.185:8080/resources/x.pdf"}


RELEASES = json.dumps({"d": {"arrTTMoiCongBo": [
    _release(8697, "Nhập khẩu hàng hóa của doanh nghiệp có vốn đầu tư trực tiếp nước ngoài (FDI) tháng 11/2026", f"{FILES}/2026/12/10/a.pdf"),
    _release(8693, "Nhập khẩu hàng hóa từ ngày 16/11/2026 đến hết ngày 30/11/2026", f"{FILES}/2026/12/4/b.pdf"),
    _release(8695, "Nhập khẩu hàng hóa tháng  11/2026", f"{FILES}/2026/12/4/2026-t11-2n(vn-sb).pdf"),
    _release(8741, "Nhập khẩu hàng hóa tháng 03/2026", f"{FILES}/2026/4/9/2026-T3-2N(VN-SB)-1.pdf"),
    _release(8490, "Nhập khẩu hàng hóa tháng 03/2026", f"{FILES}/2026/4/8/2026-T3-2N(VN-SB)-1.pdf"),
    _release(8716, "Nhập khẩu hàng hóa tháng 12/2026", "http://10.224.128.185:8080/resources/CTTDT/thang/2026-T12T-2N(VN-SB).pdf"),
]}})


def test_the_release_list_gives_each_month_s_public_import_table_once():
    """Only "Nhập khẩu hàng hóa tháng MM/YYYY" on the public file host; a month listed twice keeps the first (the newer upload);
    a link to the customs network inside (not yet released) is skipped."""
    assert parse_release_list(RELEASES) == {date(2026, 11, 30): f"{FILES}/2026/12/4/2026-t11-2n(vn-sb).pdf",
                                            date(2026, 3, 31): f"{FILES}/2026/4/9/2026-T3-2N(VN-SB)-1.pdf"}


def test_a_release_list_without_monthly_import_tables_is_unreadable():
    with pytest.raises(MacroError):
        parse_release_list(json.dumps({"d": {"arrTTMoiCongBo": []}}))


# The text pypdf gives for the table's first page (customs, Tháng 11 năm 2026): month value, year-to-date value, then the two %.
TABLE = """CỤC HẢI QUAN
BỘ TÀI CHÍNH
Tháng 11 năm 2026
NHẬP KHẨU HÀNG HÓA THEO THÁNG
Ban CNTT & Thống kê Hải quan
TỔNG TRỊ GIÁ USD  61.081.646.277  572.490.185.5646,5 39,5
 22 Sản phẩm hóa chất USD  716.050.394  7.508.474.9341,9 11,1
 23 Nguyên phụ liệu dược phẩm USD  35.673.408  424.592.9555,4 -4,4
 24 Dược phẩm USD  438.400.786  3.811.188.08424,2 -0,9
 25 Phân bón các loại Tấn 1.000 USD  20.116.146  253.825.378-10,1 -1,8"""


def test_the_monthly_table_gives_both_pharma_rows_for_its_month():
    assert parse_monthly_imports(TABLE) == {"vn_import_pharma_inputs": (date(2026, 11, 30), "35673408"),
                                            "vn_import_pharma": (date(2026, 11, 30), "438400786")}


@pytest.mark.parametrize("text", [
    TABLE.replace("NHẬP KHẨU HÀNG HÓA THEO THÁNG", "NHẬP KHẨU HÀNG HÓA THEO KỲ"),  # a half-month table
    TABLE.replace("Tháng 11 năm 2026", ""),  # no month
    TABLE.replace(" 24 Dược phẩm USD  438.400.786  3.811.188.08424,2 -0,9", ""),  # a row gone
    TABLE.replace("35.673.408  424.592.955", "435.673.408  24.592.955"),  # the month above the year so far: misread columns
])
def test_a_table_that_is_not_the_month_s_import_table_or_reads_wrong_is_unreadable(text):
    with pytest.raises(MacroError):
        parse_monthly_imports(text)


def test_january_s_month_equals_its_year_so_far():
    jan = TABLE.replace("Tháng 11 năm 2026", "Tháng 1 năm 2026").replace("424.592.9555,4", "35.673.408-24,2")
    assert parse_monthly_imports(jan)["vn_import_pharma_inputs"] == (date(2026, 1, 31), "35673408")


def _tables(months: dict[date, str]) -> dict[str, bytes]:
    return {url: TABLE.replace("Tháng 11 năm 2026", f"Tháng {d.month} năm {d.year}").encode() for d, url in months.items()}


def test_fetch_keeps_each_new_month_once_with_its_file(tmp_path):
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

    out = fetch_customs_imports(store, post=post, get_bytes=get_bytes, text_of=bytes.decode, sleep=lambda s: None)
    assert out == {"vn_import_pharma_inputs": "ok", "vn_import_pharma": "ok"}
    # moi_cong_bo_id -1 leaves the list of recent releases out of the answer (checked live, 21/12/2026)
    assert posts[0][0] == CUSTOMS_RELEASES and posts[0][1]["take"] >= 200 and posts[0][1]["moi_cong_bo_id"] == 0
    assert [(o["date"], o["value"], o["source_url"]) for o in store.read("vn_import_pharma")] == [
        ("2026-03-31", "438400786", months[date(2026, 3, 31)]), ("2026-11-30", "438400786", months[date(2026, 11, 30)])]
    gets.clear()
    fetch_customs_imports(store, post=post, get_bytes=get_bytes, text_of=bytes.decode, sleep=lambda s: None)
    assert gets == []  # a month already kept is not read again


def test_fetch_reports_a_failed_table_and_keeps_the_others(tmp_path):
    store = MacroStore(tmp_path)
    months = parse_release_list(RELEASES)
    tables = _tables(months)
    tables[months[date(2026, 3, 31)]] = b"not a table"
    out = fetch_customs_imports(store, post=lambda u, b: RELEASES, get_bytes=tables.__getitem__, text_of=bytes.decode, sleep=lambda s: None)
    assert out == {"vn_import_pharma_inputs": "error:MacroError", "vn_import_pharma": "error:MacroError"}
    assert [o["date"] for o in store.read("vn_import_pharma_inputs")] == ["2026-11-30"]


def test_fetch_reads_at_most_a_set_number_of_tables_a_run(tmp_path):
    many = json.dumps({"d": {"arrTTMoiCongBo": [_release(i, f"Nhập khẩu hàng hóa tháng {m:02d}/{y}", f"{FILES}/{y}/{m}.pdf")
                                                 for i, (y, m) in enumerate([(2025, m) for m in range(1, 13)] + [(2026, m) for m in range(1, 13)])]}})
    gets = []
    store = MacroStore(tmp_path)
    fetch_customs_imports(store, post=lambda u, b: many, get_bytes=lambda u: gets.append(u) or TABLE.encode(), text_of=bytes.decode,
                          sleep=lambda s: None, per_run=20)
    assert len(gets) == 20 and gets[0].endswith("/2026/12.pdf")  # newest first, so a gap fills from the present
