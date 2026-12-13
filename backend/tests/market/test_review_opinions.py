"""Kết luận soát xét bán niên (owner, 13/12/2026): the auditor's review report on the half-year statements, read like the annual opinion.
The texts follow real review reports read on 13/12/2026 (a clean conclusion, a qualified one, a disclaimer of conclusion, an emphasis on
going concern), shortened."""

import json
from datetime import datetime, timezone

from investment_agent.market.audit_opinions import AuditStore, audit_view, classify_review, review_reports, sync_audit_opinions

RESP = ("BÁO CÁO SOÁT XÉT THÔNG TIN TÀI CHÍNH GIỮA NIÊN ĐỘ Trách nhiệm của Kiểm toán viên Trách nhiệm của chúng tôi là đưa ra kết luận về "
        "báo cáo tài chính hợp nhất giữa niên độ dựa trên kết quả soát xét của chúng tôi. Công việc soát xét có phạm vi hẹp hơn một cuộc kiểm "
        "toán. Theo đó, chúng tôi không đưa ra ý kiến kiểm toán.")
CLEAN = ("Kết luận của Kiểm toán viên Căn cứ trên kết quả soát xét của chúng tôi, chúng tôi không thấy có vấn đề gì khiến chúng tôi cho rằng "
         "báo cáo tài chính hợp nhất giữa niên độ kèm theo không phản ánh trung thực và hợp lý.")
QUALIFIED = ("Cơ sở đưa ra kết luận ngoại trừ Tại ngày 30/6/2025, Công ty có tổng số dư nợ trái phiếu quá hạn. Kết luận ngoại trừ Căn cứ "
             "trên kết quả soát xét của chúng tôi, ngoại trừ các vấn đề được mô tả tại đoạn \"Cơ sở đưa ra kết luận ngoại trừ\", chúng tôi "
             "không thấy có vấn đề gì khiến chúng tôi cho rằng báo cáo tài chính hợp nhất giữa niên độ kèm theo không phản ánh trung thực.")
DISCLAIMER = ("Cơ sở của việc từ chối đưa ra kết luận Như được trình bày tại thuyết minh số 6, Nhóm Công ty ghi nhận khoản phải thu. Từ chối "
              "đưa ra kết luận Do tầm quan trọng của các vấn đề được trình bày tại phần \"Cơ sở của việc từ chối đưa ra kết luận\", chúng tôi "
              "không thể thu thập được đầy đủ bằng chứng thích hợp. Do đó, chúng tôi không đưa ra kết luận về báo cáo tài chính hợp nhất.")
GOING = (CLEAN + " Vấn đề cần nhấn mạnh Các điều kiện này cho thấy có sự tồn tại của yếu tố không chắc chắn trọng yếu có thể dẫn đến nghi "
         "ngờ đáng kể về khả năng hoạt động liên tục. Các vấn đề cần nhấn mạnh nêu trên không làm thay đổi kết luận soát xét đã trình bày.")


def test_the_standard_no_audit_opinion_sentence_is_not_a_disclaimer():
    c = classify_review([RESP, CLEAN])
    assert c["kind"] == "chap_nhan" and c["emphasis"] is False and c["quote"].startswith("Kết luận của Kiểm toán viên Căn cứ")


def test_kinds_of_review_conclusion():
    q = classify_review([RESP, QUALIFIED])
    assert q["kind"] == "ngoai_tru" and q["quote"].startswith("Kết luận ngoại trừ Căn cứ trên kết quả soát xét")
    assert classify_review([RESP, DISCLAIMER])["kind"] == "tu_choi"
    assert classify_review([RESP, "Cơ sở của kết luận trái ngược ... Kết luận trái ngược Căn cứ trên kết quả soát xét, do ảnh hưởng"]
                           )["kind"] == "trai_nguoc"
    g = classify_review([RESP, GOING])
    assert g["kind"] == "chap_nhan" and g["emphasis"] is True and g["going_concern"] is True
    assert classify_review([RESP, "Mặc dù không đưa ra kết luận ngoại trừ, chúng tôi lưu ý " + CLEAN])["kind"] == "chap_nhan"
    assert classify_review([RESP, "trang mờ"])["kind"] is None


def row(year, name, link, time=None):
    return {"Year": year, "Time": time or f"Q2/{year}", "Name": name, "Link": link}


def test_reviewed_half_year_statements_of_the_two_latest_years_consolidated_first():
    rows = [row(2026, "Báo cáo tài chính công ty mẹ quý 2 năm 2026 (đã soát xét)", "https://x/26me.pdf?v=1"),
            row(2026, "Báo cáo tài chính hợp nhất quý 2 năm 2026 (đã soát xét)", "https://x/26hn.pdf?v=1"),
            row(2026, "Báo cáo tài chính hợp nhất quý 2 năm 2026", "https://x/26q2.pdf"),
            row(2025, "Báo cáo tài chính hợp nhất quý 3 năm 2025 (đã soát xét)", "https://x/25q3.pdf", "Q3/2025"),
            row(2025, "Báo cáo tài chính công ty mẹ quý 2 năm 2025 (đã soát xét)", "https://x/25me.pdf"),
            row(2024, "Báo cáo tài chính hợp nhất quý 2 năm 2024 (đã soát xét)", "https://x/24hn.pdf")]
    assert review_reports(rows) == [{"nam": "2026", "url": "https://x/26hn.pdf", "nhan": "Báo cáo tài chính hợp nhất quý 2 năm 2026 (đã soát xét)"},
                                    {"nam": "2025", "url": "https://x/25me.pdf", "nhan": "Báo cáo tài chính công ty mẹ quý 2 năm 2025 (đã soát xét)"}]


NOW = datetime(2026, 12, 13, 13, tzinfo=timezone.utc)


def web(rows):
    def get_text(url):
        if url.endswith("/robots.txt"):
            return "User-agent: *\nAllow: /\n"
        return json.dumps({"Data": rows})
    return get_text


def test_sync_keeps_the_review_pages_beside_the_annual_ones_and_the_view_shows_the_newest_first(tmp_path):
    rows = [row(2026, "Báo cáo tài chính hợp nhất quý 2 năm 2026 (đã soát xét)", "https://x.vn/26.pdf"),
            row(2025, "Báo cáo tài chính hợp nhất quý 2 năm 2025 (đã soát xét)", "https://x.vn/25.pdf"),
            {"Year": 2025, "Time": "CN/2025", "Name": "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "Link": "https://x.vn/n25.pdf"}]
    files = {"https://x.vn/26.pdf": [RESP, QUALIFIED], "https://x.vn/25.pdf": [RESP, CLEAN], "https://x.vn/n25.pdf": ["Bảng cân đối"]}
    out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=lambda u: u.encode(), read_pdf=lambda d: files[d.decode()],
                              now=NOW, sleep=lambda s: None)
    assert out == {"read": 3, "errors": {}, "skipped": {}, "pending": 0}
    record = AuditStore(tmp_path / "audit-opinions").read("AAA")
    assert record["ban_nien"]["2026"]["trang"] == [1, 2] and record["ban_nien"]["2026"]["nguon"] == "https://x.vn/26.pdf"
    assert list(record["years"]) == ["2025"]
    view = audit_view(record)
    assert [(r["nam"], r["kind"]) for r in view["ban_nien"]] == [("2026", "ngoai_tru"), ("2025", "chap_nhan")]
    again = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=lambda u: u.encode(), read_pdf=lambda d: files[d.decode()],
                                now=NOW, sleep=lambda s: None)
    assert again["read"] == 0


def test_a_half_year_not_on_cafef_yet_is_listed_again_but_a_kept_one_is_not(tmp_path):
    from investment_agent.market.audit_opinions import _due
    done = {"kqkd": {"trang": [], "van_ban": []}}  # income statement pages kept (Lợi nhuận đối chiếu BCTC, 13/12/2026)
    kept = {"years": {"2025": done, "2024": done, "2023": done}, "ban_nien": {"2025": {}, "2024": {}}}
    assert _due(kept, NOW) is True  # December 2026: the 2026 half-year is due
    assert _due({**kept, "ban_nien": {"2026": {}, "2025": {}}}, NOW) is False
    assert _due({**kept, "ban_nien": {"2025": {}, "2024": {}}}, datetime(2026, 7, 1, tzinfo=timezone.utc)) is False  # not out before August


# OCR of real review reports read 13/12/2026: the auditor's headings garbled, the report's opening sentence legible
GARBLED_RESP = ("BÁO CÁO SOÁT XÉT THÔNG TIN TÀI CHÍNH GIỮA NIÊN ĐỘ Kính gửi: Quý Cổ đông. Chúng tôi đã soát xét báo cáo tài chính hợp nhất giữa "
                "niên độ kèm theo. Trách nhiệm của Ban Tổng Giám đốc ... Trách nhiệm của Kiểm tuan viên Trách nhiệm của chúng tôi là đưa ra kết luận.")
GARBLED_END = ("Theo đó, chúng tôi không đưa ra ý kiến kiểm toán. Kết luận cun Kiểm toán viên Căn cứ trên kết quả soát xét của chúng tôi, "
               "chúng tôi không thấy có vấn đề gì khiến chúng tôi cho rằng báo cáo tài chính không phản ánh trung thực.")
CONTENTS = "MỤC LỤC Báo cáo của Ban Tổng Giám đốc 1-3 Báo cáo soát xét thông tin tài chính hợp nhất giữa niên độ 4 Bảng cân đối kế toán 5"


def test_a_review_report_with_garbled_headings_is_found_by_its_opening_sentence():
    from investment_agent.market.audit_opinions import audit_section
    pages = [CONTENTS, "Báo cáo của Ban Tổng Giám đốc", GARBLED_RESP, GARBLED_END, "Bảng cân đối kế toán", "Kết quả", "Lưu chuyển"]
    sec = audit_section(pages)
    assert sec["pages"] == [3, 4, 5, 6]
    assert classify_review(sec["text"])["kind"] == "chap_nhan"
    assert audit_section([CONTENTS, "Bảng cân đối kế toán"]) is None


def test_a_file_read_before_without_its_report_is_read_again_once(tmp_path):
    rows = [row(2026, "Báo cáo tài chính hợp nhất quý 2 năm 2026 (đã soát xét)", "https://x.vn/26.pdf"),
            row(2025, "Báo cáo tài chính hợp nhất quý 2 năm 2025 (đã soát xét)", "https://x.vn/25.pdf")]
    store = AuditStore(tmp_path / "audit-opinions")
    old = {"tieu_de": "x", "nguon": "https://x.vn/26.pdf", "trang_nguon": "", "lay_luc": "", "so_trang_doc": 20, "trang": [], "van_ban": []}
    kept = {"tieu_de": "x", "nguon": "https://x.vn/25.pdf", "trang_nguon": "", "lay_luc": "", "so_trang_doc": 20, "trang": [1], "van_ban": [CLEAN]}
    full = {str(y): {"so_trang_doc": 20, "trang": [1], "van_ban": [CLEAN]} for y in (2025, 2024, 2023)}
    store.save("AAA", {"ma": "AAA", "years": full, "ban_nien": {"2026": old, "2025": kept}})
    got = []

    def get_bytes(url):
        got.append(url)
        return url.encode()
    pages = ["Bảng cân đối", GARBLED_RESP, GARBLED_END]
    out = sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=get_bytes, read_pdf=lambda d: pages, now=NOW, sleep=lambda s: None)
    assert out["read"] == 1 and got == ["https://x.vn/26.pdf"]
    again = store.read("AAA")["ban_nien"]["2026"]
    assert again["trang"] == [2, 3] and again["doc_lai"] == 2
    assert audit_view(store.read("AAA"))["ban_nien"][0]["kind"] == "chap_nhan"
    store.save("AAA", {**store.read("AAA"), "ban_nien": {**store.read("AAA")["ban_nien"], "2026": {**old, "doc_lai": 2}}})
    assert sync_audit_opinions(tmp_path, ["AAA"], get_text=web(rows), get_bytes=get_bytes, read_pdf=lambda d: pages, now=NOW,
                               sleep=lambda s: None)["read"] == 0  # read again once only


def test_a_clean_conclusion_with_ocr_slips_is_still_read():
    text = ("Theo đó, chúng tôi không đưa ra ý kiến kiểm toán. | Kết luận của Kiểm tuan viên Căn cứ trên kết quả soai xét của chúng tôi, chang "
            "tôi không thấy có vấn đề gì khiến chug lo4 cho rằng báo cáo tài chính không phản ánh trung thực.")
    assert classify_review([RESP, text])["kind"] == "chap_nhan"
    other = "Vấn đề khác Báo cáo tài chính năm trước được soát xét, báo cáo soát xét ngày 20/8 đưa ra kết luận chấp nhận toàn phần."
    assert classify_review([RESP, other])["kind"] is None  # the prior period's conclusion is not this one
