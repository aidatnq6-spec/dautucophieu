"""Văn bản công bố cho Claude (docs/superpowers/specs/2026-11-28-van-ban-cong-bo-design.md)."""

import pytest

from investment_agent.market.filings import FilingStore, doc_id
from investment_agent.public_tools import PublicData


def save(store, url, ngay, loai, pages, tieu_de, unread=()):
    store.save({"ma": "KDH", "id": doc_id(url), "loai": loai, "tieu_de": tieu_de, "ngay": ngay, "nguon": url,
                "trang_nguon": "https://www.example.vn/co-dong", "lay_luc": "2026-11-28T13:00:00+00:00", "so_trang": len(pages),
                "ocr": len(pages), "trang_chua_doc": list(unread), "trang": pages})


@pytest.fixture
def data(tmp_path):
    store = FilingStore(tmp_path / "filings")
    save(store, "https://x.vn/q2.pdf", "2026-07-29", "bctc",
         ["Bảng cân đối", "26.2 Doanh thu hoạt động tài chính: Lãi từ thoái vón công ty con 896.333.984"], "BCTC Hợp nhất Q2.2026")
    save(store, "https://x.vn/q3.pdf", "2026-10-30", "bctc", ["", "Vay dài hạn ngân hàng 16.125.462.490"], "BCTC Hợp nhất Q3.2026",
         unread=[1])
    save(store, "https://x.vn/qd.pdf", "2026-06-05", "nghi_quyet", ["Quyết định chuyển nhượng 51% vốn Bình Trưng Mới"], "Quyết định")
    return PublicData(tmp_path)


def test_without_a_keyword_the_tool_lists_filings_newest_first(data):
    out = data.van_ban_cong_bo("kdh")
    assert out["ma"] == "KDH" and [v["tieu_de"] for v in out["van_ban"]] == ["BCTC Hợp nhất Q3.2026", "BCTC Hợp nhất Q2.2026", "Quyết định"]
    assert all("trang" not in v for v in out["van_ban"]) and "OCR" in out["luu_y"]
    assert out["van_ban"][0]["trang_chua_doc"] == [1]  # pages OCR could not read are said, not hidden
    assert [v["tieu_de"] for v in data.van_ban_cong_bo("KDH", loai="nghi_quyet")["van_ban"]] == ["Quyết định"]
    assert [v["tieu_de"] for v in data.van_ban_cong_bo("KDH", tu_ngay="2026-07-01")["van_ban"]] == ["BCTC Hợp nhất Q3.2026", "BCTC Hợp nhất Q2.2026"]


def test_a_keyword_returns_passages_with_page_and_source(data):
    out = data.van_ban_cong_bo("KDH", tu_khoa="thoái vốn")
    assert out["tu_khoa"] == "thoái vốn" and out["con_nua"] is False and len(out["doan"]) == 1
    hit = out["doan"][0]
    assert (hit["tieu_de"], hit["ngay"], hit["loai"], hit["trang"], hit["nguon"]) == (
        "BCTC Hợp nhất Q2.2026", "2026-07-29", "bctc", 2, "https://x.vn/q2.pdf")
    assert "896.333.984" in hit["doan"]
    assert data.van_ban_cong_bo("KDH", tu_khoa="cổ tức tiền mặt")["doan"] == []


def test_a_ticker_without_filings_is_missing_with_one_reason(data):
    assert data.van_ban_cong_bo("FPT") == {"thieu": True, "ly_do": "Chưa có văn bản công bố của FPT trong kho."}
    assert data.van_ban_cong_bo("FPT", tu_khoa="vay") == {"thieu": True, "ly_do": "Chưa có văn bản công bố của FPT trong kho."}
    assert data.van_ban_cong_bo("!!") == {"thieu": True, "ly_do": "Mã không hợp lệ."}


def test_bad_type_or_date_is_missing(data):
    assert data.van_ban_cong_bo("KDH", loai="khac") == {"thieu": True, "ly_do": "loai cần là bctc hoặc nghi_quyet."}
    assert data.van_ban_cong_bo("KDH", tu_ngay="28/11/2026") == {"thieu": True, "ly_do": "Ngày không hợp lệ (cần YYYY-MM-DD)."}


def test_bo_qua_reads_on_from_where_the_last_answer_stopped(tmp_path):
    store = FilingStore(tmp_path / "filings")
    save(store, "https://x.vn/q3.pdf", "2026-10-30", "bctc", [f"Trang {n}: vay ngắn hạn {n}" for n in range(1, 31)], "BCTC Hợp nhất Q3.2026")
    tool = PublicData(tmp_path)
    first = tool.van_ban_cong_bo("KDH", tu_khoa="vay")
    assert [d["trang"] for d in first["doan"]] == list(range(1, 13)) and first["con_nua"] is True and first["bo_qua_tiep"] == 12
    second = tool.van_ban_cong_bo("KDH", tu_khoa="vay", bo_qua=first["bo_qua_tiep"])
    assert [d["trang"] for d in second["doan"]] == list(range(13, 25)) and second["bo_qua_tiep"] == 24
    last = tool.van_ban_cong_bo("KDH", tu_khoa="vay", bo_qua=24)
    assert [d["trang"] for d in last["doan"]] == list(range(25, 31)) and last["con_nua"] is False and "bo_qua_tiep" not in last
    past = tool.van_ban_cong_bo("KDH", tu_khoa="vay", bo_qua=99)
    assert past["doan"] == [] and past["con_nua"] is False


@pytest.mark.parametrize("bad", [-1, "abc", 1.5, True])
def test_bo_qua_that_is_not_a_whole_number_from_0_is_refused(data, bad):
    out = data.van_ban_cong_bo("KDH", tu_khoa="vay", bo_qua=bad)
    assert out["thieu"] is True and out["ly_do"] == "bo_qua cần là số nguyên từ 0."


NOISE = ("gle s x sN tì gì xỉ ox œ bsSs hy li rS PS LH dụ Lie Nghi SH bai tổ sB Ñ AI lại wm mÌ sa LH Ê SN z Ế Com am ks " * 3)


def test_the_list_says_how_each_filing_was_read_and_which_pages_need_the_original(tmp_path):
    """Cảnh báo chữ số OCR và trang hỏng (20/12/2026)."""
    store = FilingStore(tmp_path / "filings")
    save(store, "https://x.vn/q3.pdf", "2026-10-30", "bctc", ["", "Vay ngân hàng 16.125", NOISE], "Quét", unread=[1])
    store.save({**store.records("KDH")[0], "id": "b" * 16, "tieu_de": "Có lớp chữ", "ngay": "2026-10-01", "ocr": 0, "trang_chua_doc": [], "trang": ["Vay 1", "", "x"]})
    store.save({**store.records("KDH")[0], "id": "c" * 16, "tieu_de": "Lẫn", "ngay": "2026-09-01", "ocr": 2, "trang_chua_doc": [], "trang": ["Vay 1", "", "x"]})
    tool = PublicData(tmp_path)
    assert [(v["ban_quet"], v["trang_chua_doc"], v["trang_kho_doc"]) for v in tool.van_ban_cong_bo("KDH")["van_ban"]] == [
        ("tất cả", [1], [3]), ("không", [], []), ("một phần", [], [])]


def test_a_search_names_the_pages_it_could_not_see_even_when_nothing_matches(tmp_path):
    store = FilingStore(tmp_path / "filings")
    save(store, "https://x.vn/q3.pdf", "2026-10-30", "bctc", ["", "Vay ngân hàng 16.125", NOISE + "vay 99"], "Quý 3", unread=[1])
    save(store, "https://x.vn/q2.pdf", "2026-07-30", "bctc", ["Vay ngân hàng 5"], "Quý 2")
    tool = PublicData(tmp_path)
    unseen = [{"tieu_de": "Quý 3", "ngay": "2026-10-30", "nguon": "https://x.vn/q3.pdf", "trang_chua_doc": [1], "trang_kho_doc": [3]}]
    out = tool.van_ban_cong_bo("KDH", tu_khoa="thoái vốn")
    assert out["doan"] == [] and out["chua_tim_het"] == unseen
    hits = tool.van_ban_cong_bo("KDH", tu_khoa="vay")["doan"]
    assert [(h["trang"], h["ban_quet"], h.get("trang_kho_doc", False)) for h in hits] == [(2, "tất cả", False), (3, "tất cả", True), (1, "tất cả", False)]
    assert "chua_tim_het" not in tool.van_ban_cong_bo("KDH", tu_khoa="vay", tu_ngay="2026-12-01")


def test_the_note_tells_to_check_figures_against_the_pdf_and_what_a_hard_page_is(data):
    note = data.van_ban_cong_bo("KDH")["luu_y"]
    assert "PDF gốc" in note and "trang_kho_doc" in note and "trang_chua_doc" in note


def test_a_page_listed_unread_that_has_words_was_read(tmp_path):
    """20/12/2026: the nightly read lists every page with few accented letters, so English pages read well were said to be unread
    (211 of 325); only a listed page without a word is."""
    english = "The General Meeting of Shareholders must be recorded in minutes. " * 8
    store = FilingStore(tmp_path / "filings")
    save(store, "https://x.vn/nq.pdf", "2026-07-15", "nghi_quyet", [english, "Nghị quyết HĐQT", " | : 7\n", ""], "NQ", unread=[1, 2, 3, 4])
    store.save({**store.records("KDH")[0], "id": "d" * 16, "tieu_de": "Lẫn", "ngay": "2026-07-01", "ocr": 2, "trang_chua_doc": [1, 2],
                "trang": [english, english, "Vay 1", "Vay 2"]})
    tool = PublicData(tmp_path)
    assert [(v["ban_quet"], v["trang_chua_doc"]) for v in tool.van_ban_cong_bo("KDH")["van_ban"]] == [("tất cả", [3, 4]), ("một phần", [])]
    found = tool.van_ban_cong_bo("KDH", tu_khoa="shareholders")
    assert found["doan"] and [u["trang_chua_doc"] for u in found["chua_tim_het"]] == [[3, 4]]


def test_a_sure_page_of_names_carries_no_warning(tmp_path):
    """20/12/2026: lists of related persons read well have hardly a common word either."""
    store = FilingStore(tmp_path / "filings")
    save(store, "https://x.vn/qt.pdf", "2026-07-15", "nghi_quyet", [NOISE + "Nguyễn", NOISE + "Nguyễn"], "BCQT", unread=[])
    store.save({**store.records("KDH")[0], "trang_ro": [1]})
    tool = PublicData(tmp_path)
    assert tool.van_ban_cong_bo("KDH")["van_ban"][0]["trang_kho_doc"] == [2]
    assert [h.get("trang_kho_doc", False) for h in tool.van_ban_cong_bo("KDH", tu_khoa="nguyễn")["doan"]] == [False, True]
