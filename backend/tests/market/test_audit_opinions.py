"""Ý kiến kiểm toán (owner, 13/12/2026; docs/superpowers/specs/2026-12-13-y-kien-kiem-toan-design.md)."""

import json
from datetime import datetime, timezone

from investment_agent.market.audit_opinions import (AuditStore, annual_reports, audit_section, audit_view, classify,
                                                    stored_audit_view, sync_audit_opinions)

LETTER = ("Giải trình: Ban Tổng Giám đốc đã điều chỉnh dự phòng nhằm giúp cho BCTC năm 2020 không tiếp tục bị ý kiến kiểm toán ngoại trừ. "
          "Trách nhiệm của Ban Giám đốc.")
TOC = "MỤC LỤC Báo cáo của Ban Giám đốc 1 Báo cáo kiểm toán độc lập 3 - 4 Bảng cân đối kế toán 5"
REPORT = ("BÁO CÁO KIỂM TOÁN ĐỘC LẬP Kính gửi: Quý Cổ đông. Trách nhiệm của Ban Giám đốc ... Trách nhiệm của Kiểm toán viên Trách nhiệm "
          "của chúng tôi là đưa ra ý kiến về báo cáo tài chính hợp nhất.")
QUALIFIED = ("Cơ sở của ý kiến kiểm toán ngoại trừ Như trình bày tại Thuyết minh 34.3, chúng tôi đã không thể thu thập đầy đủ bằng chứng. "
             "Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi, ngoại trừ ảnh hưởng có thể có của vấn đề nêu tại đoạn trên, báo cáo "
             "tài chính hợp nhất đã phản ánh trung thực và hợp lý. Vấn đề cằn nhấn mạnh Chúng tôi xin lưu ý đến Thuyết minh 2.1.")
CLEAN = ("Ý kiến của Kiểm toán viên Theo ý kiến của chúng tôi, báo cáo tài chính hợp nhất đã phản ánh trung thực và hợp lý, trên các khía "
         "cạnh trọng yếu, tình hình tài chính hợp nhất của Tập đoàn.")
GOING = (CLEAN + " Các vấn đề cần nhắn mạnh Các điều kiện này cho thấy có sự tồn tại của yếu tố không chắc chắn trọng yếu có thể dẫn đến "
         "nghi ngờ đáng kể về khả năng hoạt động liên tục của Tập đoàn. Ý kiến kiểm toán của chúng tôi không liên quan đến vấn đề này.")
NUANCE = (CLEAN + " Vấn đề cần nhấn mạnh Mặc dù không đưa ra ý kiến ngoại trừ, chúng tôi lưu ý người đọc đến Thuyết minh số 39.")


def test_the_auditors_report_is_found_by_the_auditors_responsibilities_not_by_the_letter_or_contents():
    pages = [LETTER, TOC, "Báo cáo của Ban Giám đốc", REPORT, QUALIFIED, "Bảng cân đối kế toán", "Thuyết minh"]
    assert audit_section(pages) == {"pages": [4, 5, 6, 7], "text": pages[3:7]}
    assert audit_section([LETTER, TOC, "Bảng cân đối"]) is None
    assert audit_section([REPORT + " " + CLEAN])["pages"] == [1]


def test_kinds_of_opinion():
    q = classify([REPORT, QUALIFIED])
    assert q["kind"] == "ngoai_tru" and q["emphasis"] is True and q["going_concern"] is False
    assert q["quote"].startswith("Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi, ngoại trừ") and len(q["quote"]) <= 401
    c = classify([REPORT, CLEAN])
    assert c["kind"] == "chap_nhan" and c["emphasis"] is False and c["quote"].startswith("Ý kiến của Kiểm toán viên")
    g = classify([REPORT, GOING])
    assert g["kind"] == "chap_nhan" and g["emphasis"] is True and g["going_concern"] is True
    assert classify([REPORT, "Cơ sở của ý kiến trái ngược ... Ý kiến trái ngược Theo ý kiến của chúng tôi, do ảnh hưởng"])["kind"] == "trai_nguoc"
    assert classify([REPORT, "Cơ sở của việc từ chối đưa ra ý kiến ... Từ chối đưa ra ý kiến Chúng tôi không đưa ra ý kiến về báo cáo"]
                    )["kind"] == "tu_choi"


def test_a_negated_qualification_is_not_a_qualified_opinion():
    n = classify([REPORT, NUANCE])
    assert n["kind"] == "chap_nhan" and n["emphasis"] is True


def test_an_unrecognised_report_says_so():
    assert classify([REPORT, "trang mờ không đọc được"]) == {"kind": None, "emphasis": False, "going_concern": False, "quote": None}


def cafef_row(year, name, link, time=None):
    return {"Year": year, "Time": time or f"CN/{year}", "Name": name, "Link": link}


def test_annual_audited_reports_of_the_three_latest_years_consolidated_first():
    rows = [cafef_row(2026, "Báo cáo tài chính hợp nhất quý 3 năm 2026", "https://x/q3.pdf", "Q3/2026"),
            cafef_row(2025, "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "https://x/25hn.pdf?v=1"),
            cafef_row(2025, "Báo cáo tài chính công ty mẹ năm 2025 (đã kiểm toán)", "https://x/25me.pdf"),
            cafef_row(2024, "Báo cáo tài chính công ty mẹ năm 2024 (đã kiểm toán)", "https://x/24me.pdf"),
            cafef_row(2023, "Báo cáo tài chính hợp nhất năm 2023 (đã kiểm toán)", "https://x/23hn.pdf"),
            cafef_row(2022, "Báo cáo tài chính hợp nhất năm 2022 (đã kiểm toán)", "https://x/22hn.pdf"),
            cafef_row(2021, "Báo cáo tài chính hợp nhất năm 2021", "https://x/21.doc")]
    assert annual_reports(rows) == [{"nam": "2025", "url": "https://x/25hn.pdf", "nhan": "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)"},
                                    {"nam": "2024", "url": "https://x/24me.pdf", "nhan": "Báo cáo tài chính công ty mẹ năm 2024 (đã kiểm toán)"},
                                    {"nam": "2023", "url": "https://x/23hn.pdf", "nhan": "Báo cáo tài chính hợp nhất năm 2023 (đã kiểm toán)"}]


NOW = datetime(2026, 12, 13, 13, tzinfo=timezone.utc)


def web(rows, robots="User-agent: *\nAllow: /\n"):
    def get_text(url):
        if url.endswith("/robots.txt"):
            return robots
        if "FileBCTC.ashx" in url:
            return json.dumps({"Data": rows})
        raise OSError(url)
    return get_text


def test_sync_keeps_the_auditors_pages_by_year_and_does_not_read_a_year_twice(tmp_path):
    rows = [cafef_row(2025, "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "https://x.vn/25.pdf"),
            cafef_row(2024, "Báo cáo tài chính hợp nhất năm 2024 (đã kiểm toán)", "https://x.vn/24.pdf")]
    files = {"https://x.vn/25.pdf": [LETTER, REPORT, QUALIFIED], "https://x.vn/24.pdf": ["Bảng cân đối"]}
    got = []

    def get_bytes(url):
        got.append(url)
        return url.encode()
    out = sync_audit_opinions(tmp_path, ["AAA", "bad!"], get_text=web(rows), get_bytes=get_bytes, read_pdf=lambda d: files[d.decode()],
                              now=NOW, sleep=lambda s: None)
    assert out == {"read": 2, "errors": {}, "skipped": {}, "pending": 0}
    record = AuditStore(tmp_path / "audit-opinions").read("AAA")
    y25 = record["years"]["2025"]
    assert y25["trang"] == [2, 3] and y25["van_ban"] == [REPORT, QUALIFIED] and y25["nguon"] == "https://x.vn/25.pdf"
    assert y25["tieu_de"] == "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)" and y25["so_trang_doc"] == 3
    assert record["years"]["2024"]["trang"] == [] and record["years"]["2024"]["van_ban"] == []
    again = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=get_bytes, read_pdf=lambda d: files[d.decode()],
                                now=NOW, sleep=lambda s: None)
    assert again["read"] == 0 and len(got) == 2


def test_sync_respects_robots_and_retries_a_failing_file_three_times(tmp_path):
    rows = [cafef_row(2025, "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "https://x.vn/25.pdf")]
    out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows, "User-agent: *\nDisallow: /\n"), get_bytes=lambda u: b"",
                              read_pdf=lambda d: [], now=NOW, sleep=lambda s: None)
    assert out["read"] == 0 and "AAA cafef" in out["skipped"]

    def boom(url):
        raise OSError("down")
    for _ in range(4):
        out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=boom, read_pdf=lambda d: [], now=NOW, sleep=lambda s: None)
    assert out == {"read": 0, "errors": {}, "skipped": {}, "pending": 0}  # the fourth night leaves it


def test_sync_stops_at_the_file_limit_and_leaves_the_rest_pending(tmp_path):
    rows = [cafef_row(y, f"Báo cáo tài chính hợp nhất năm {y} (đã kiểm toán)", f"https://x.vn/{y}.pdf") for y in (2025, 2024, 2023)]
    out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=lambda u: b"", read_pdf=lambda d: [REPORT, CLEAN],
                              now=NOW, sleep=lambda s: None, max_files=2)
    assert out["read"] == 2 and out["pending"] == 1


def test_view_newest_first_with_the_qualified_streak(tmp_path):
    store = AuditStore(tmp_path / "audit-opinions")
    year = lambda y, pages: {"tieu_de": f"BCTC hợp nhất năm {y}", "nguon": f"https://x.vn/{y}.pdf", "trang": [5, 6] if pages else [],  # noqa: E731
                             "van_ban": pages, "so_trang_doc": 20, "lay_luc": NOW.isoformat()}
    store.save("AAA", {"ma": "AAA", "years": {"2023": year(2023, [REPORT, CLEAN]), "2024": year(2024, [REPORT, QUALIFIED]),
                                                "2025": year(2025, [REPORT, QUALIFIED])}})
    view = stored_audit_view(tmp_path, "AAA")
    assert [y["nam"] for y in view["years"]] == ["2025", "2024", "2023"]
    assert [y["kind"] for y in view["years"]] == ["ngoai_tru", "ngoai_tru", "chap_nhan"] and view["qualified_streak"] == 2
    assert view["years"][0]["pages"] == [5, 6] and view["years"][0]["tieu_de"] == "BCTC hợp nhất năm 2025"
    assert audit_view({"years": {"2025": year(2025, [])}})["years"][0]["missing"] == "Không thấy báo cáo kiểm toán trong 20 trang đầu"
    assert stored_audit_view(tmp_path, "BBB") == {"years": [], "qualified_streak": 0, "ban_nien": []}


def test_ocr_slips_in_the_opinion_heading_are_still_read():
    """Live run 13/12/2026: "Ý hiển của Kiểm toán viên The ÿ kiến", "y kin cua kim toan vien"."""
    slip = "Ý hiển của Kiểm toán viên The ÿ kiến của chúng tôi, báo cáo tài chính hợp nhất đã phản ánh trung thực và hợp lý"
    assert classify([REPORT, slip])["kind"] == "chap_nhan"
    assert audit_section(["Mục lục", "y kin cua kim toan vien theo ' kien coa chung tol, bao cao"])["pages"] == [2]
    assert classify(["y kin cua kim toan vien theo ' kien coa chung tol, bao cao"])["kind"] == "chap_nhan"


def test_a_long_independent_auditors_report_page_is_found_when_the_responsibilities_are_garbled_but_not_the_contents_page():
    garbled = "BÁO CÁO KIỂM TOÁN ĐỘC LẬP " + "chữ méo " * 200
    assert audit_section([TOC, "Bảng cân đối", garbled, "Ý kiến ..."])["pages"] == [3, 4, 5, 6][:2]
    assert audit_section([TOC, "Bảng cân đối"]) is None


def test_the_quote_is_the_opinion_paragraph_not_an_earlier_mention():
    text = ("Trách nhiệm của Kiểm toán viên ... cơ sở cho ý kiến kiểm toán ngoại trừ của chúng tôi. Cơ sở của ý kiến kiểm toán ngoại trừ "
            "Như trình bày tại Thuyết minh 6(a). Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi, ngoại trừ ảnh hưởng")
    q = classify([text])
    assert q["kind"] == "ngoai_tru" and q["quote"].startswith("Ý kiến kiểm toán ngoại trừ Theo ý kiến của chúng tôi")


def test_a_short_source_file_is_said_to_be_short():
    view = audit_view({"years": {"2023": {"tieu_de": "BCTC 2023", "nguon": "u", "trang": [], "van_ban": [], "so_trang_doc": 7}}})
    assert view["years"][0]["missing"] == "Tệp nguồn chỉ có 7 trang, không có báo cáo kiểm toán"
