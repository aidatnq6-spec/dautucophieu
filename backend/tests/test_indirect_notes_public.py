"""Thuyết minh gián tiếp cho Claude (owner, 11/12/2026; docs/superpowers/specs/2026-12-11-tranh-chap-tiem-tang-design.md, phụ lục):
the commitments and related-party notes of a ticker's stored statements, as read, with their pages, and the dispute sentences."""

import pytest

from investment_agent.market.filings import FilingStore, doc_id
from investment_agent.public_tools import PublicData

COMMIT = ("30. CÁC CAM KẾT VÀ CÁC KHOẢN NỢ TIỀM TÀNG\nCam kết vốn 1.200 tỷ đồng.\nTranh chấp với Công ty X theo hợp đồng hợp tác.\n"
          "31. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN\nCông ty mẹ A: bán hàng 120")


def save(store, url, ngay, loai, pages, tieu_de):
    store.save({"ma": "KDH", "id": doc_id(url), "loai": loai, "tieu_de": tieu_de, "ngay": ngay, "nguon": url, "lay_luc": "2026-11-28T13:00:00+00:00",
                "so_trang": len(pages), "ocr": len(pages), "trang_chua_doc": [], "trang": pages})


@pytest.fixture
def data(tmp_path):
    store = FilingStore(tmp_path / "filings")
    save(store, "https://x.vn/nam.pdf", "2026-03-30", "bctc", ["Bảng cân đối", COMMIT], "BCTC Hợp nhất năm 2025")
    save(store, "https://x.vn/q3.pdf", "2026-10-30", "bctc", ["31. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN\nCông ty con B: mua hàng 40"], "BCTC Hợp nhất Q3.2026")
    save(store, "https://x.vn/nq.pdf", "2026-11-05", "nghi_quyet", ["30. CÁC CAM KẾT KHÁC\nkhông phải BCTC"], "Nghị quyết")
    return PublicData(tmp_path)


def test_the_newest_statement_s_notes_come_as_read_with_pages_and_what_it_lacks(data):
    out = data.thuyet_minh_gian_tiep("kdh")
    assert out["ma"] == "KDH" and len(out["bao_cao"]) == 1
    newest = out["bao_cao"][0]
    assert (newest["tieu_de"], newest["ngay"], newest["nguon"]) == ("BCTC Hợp nhất Q3.2026", "2026-10-30", "https://x.vn/q3.pdf")
    assert newest["muc"] == [{"chu_de": "ben_lien_quan", "tieu_de_muc": "31. NGHIỆP VỤ VỚI CÁC BÊN LIÊN QUAN", "trang": [1],
                              "noi_dung": "Công ty con B: mua hàng 40", "bi_cat": False}]
    assert newest["khong_thay"] == ["cam_ket"] and "OCR" in out["luu_y"] and "báo cáo quý" in out["luu_y"]
    # the disputes come from the newest statement that has a commitments note, whatever so_bao_cao asks
    assert out["tranh_chap"] == {"tieu_de": "BCTC Hợp nhất năm 2025", "ngay": "2026-03-30", "trang": [2],
                                 "cau": ["Tranh chấp với Công ty X theo hợp đồng hợp tác."]}


def test_more_statements_and_one_topic_on_request(data):
    out = data.thuyet_minh_gian_tiep("KDH", chu_de="cam_ket", so_bao_cao=3)
    assert [b["tieu_de"] for b in out["bao_cao"]] == ["BCTC Hợp nhất Q3.2026", "BCTC Hợp nhất năm 2025"]  # statements only
    assert out["bao_cao"][0]["muc"] == [] and out["bao_cao"][0]["khong_thay"] == ["cam_ket"]
    [note] = out["bao_cao"][1]["muc"]
    assert note["chu_de"] == "cam_ket" and note["trang"] == [2] and note["noi_dung"].startswith("Cam kết vốn 1.200 tỷ đồng.")
    assert data.thuyet_minh_gian_tiep("KDH", so_bao_cao=9)["bao_cao"][-1]["tieu_de"] == "BCTC Hợp nhất năm 2025"  # at most three


def test_bad_arguments_and_tickers_without_statements_say_so(data):
    assert data.thuyet_minh_gian_tiep("KDH", chu_de="khac") == {"thieu": True, "ly_do": "chu_de cần là cam_ket hoặc ben_lien_quan."}
    assert data.thuyet_minh_gian_tiep("KDH", so_bao_cao="x") == {"thieu": True, "ly_do": "so_bao_cao cần là số nguyên từ 1 đến 3."}
    assert data.thuyet_minh_gian_tiep("ZZZ") == {"thieu": True, "ly_do": "Chưa có BCTC của ZZZ trong kho văn bản."}
    assert data.thuyet_minh_gian_tiep("??") == {"thieu": True, "ly_do": "Mã không hợp lệ."}


def test_each_statement_says_how_it_was_read_and_its_pages_not_read(tmp_path):
    """Cảnh báo chữ số OCR và trang hỏng (20/12/2026): a note not found may stand on one of these pages."""
    store = FilingStore(tmp_path / "filings")
    save(store, "https://x.vn/q3.pdf", "2026-10-30", "bctc", ["", COMMIT], "Quý 3")
    store.save({**store.records("KDH")[0], "trang_chua_doc": [1]})
    report = PublicData(tmp_path).thuyet_minh_gian_tiep("KDH")["bao_cao"][0]
    assert (report["ban_quet"], report["trang_chua_doc"], report["trang_kho_doc"]) == ("tất cả", [1], [])
