"""Ý kiến kiểm toán (13/12/2026): the audit-opinions-sync command."""

import json

from investment_agent.cli import audit_opinions_sync, main

ROWS = [{"Year": 2025, "Time": "CN/2025", "Name": "Báo cáo tài chính hợp nhất năm 2025 (đã kiểm toán)", "Link": "https://x.vn/25.pdf"},
        {"Year": 2024, "Time": "CN/2024", "Name": "Báo cáo tài chính hợp nhất năm 2024 (đã kiểm toán)", "Link": "https://x.vn/24.pdf"}]


def get_text(url):
    if url.endswith("/robots.txt"):
        return "User-agent: *\nAllow: /\n"
    return json.dumps({"Data": ROWS})


def test_audit_opinions_sync_prints_counts_and_exits_1_on_errors(tmp_path, capsys):
    (tmp_path / "market-symbols.txt").write_text("AAA\n", encoding="utf-8")

    def get_bytes(url):
        if url.endswith("25.pdf"):
            return b"x"
        raise OSError(url)
    code = audit_opinions_sync(tmp_path, get_text=get_text, get_bytes=get_bytes, read_pdf=lambda d: ["Trách nhiệm của Kiểm toán viên"],
                               sleep=lambda s: None)
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["status"] == "partial" and out["read"] == 1 and list(out["errors"]) == ["AAA 2024"]
    assert (tmp_path / "audit-opinions" / "AAA.json").is_file()


def test_the_command_is_registered(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr("investment_agent.cli.audit_opinions_sync", lambda data_dir, **kw: seen.setdefault("sync", data_dir) and 0)
    monkeypatch.setattr("sys.argv", ["cli", "audit-opinions-sync", "--data-dir", str(tmp_path)])
    assert main() == 0 and seen == {"sync": tmp_path}


def test_pages_with_only_a_stamp_line_are_read_by_ocr(monkeypatch, tmp_path, capsys):
    """Live run 13/12/2026: a signed file whose pages carry only "Văn bản này được xác thực tại …" over a scanned page."""
    import investment_agent.insights.ocr as ocr
    import investment_agent.insights.pdf as pdf
    seen = {}
    monkeypatch.setattr(ocr, "default_reader", lambda: (lambda image: "x"))
    monkeypatch.setattr(pdf, "pages_or_blank", lambda data, max_pages: ["Văn bản này được xác thực tại https://e.vn với số định danh: 1",
                                                                         "Đây là một trang báo cáo dài " * 40])

    def with_ocr(data, pages, *, read, max_pages, max_seconds):
        seen["pages"] = pages
        return pages, frozenset(), []
    monkeypatch.setattr(ocr, "with_ocr", with_ocr)
    (tmp_path / "market-symbols.txt").write_text("AAA\n", encoding="utf-8")
    audit_opinions_sync(tmp_path, get_text=get_text, get_bytes=lambda u: b"x", sleep=lambda s: None)
    assert seen["pages"][0] == "" and seen["pages"][1].startswith("Đây là")


def test_the_command_then_reads_whole_the_latest_restated_file_owner_21_12_2026(tmp_path, capsys):
    (tmp_path / "market-symbols.txt").write_text("AAA\n", encoding="utf-8")
    first = ["Trách nhiệm của Kiểm toán viên", "BÁO CÁO KẾT QUẢ KINH DOANH\nChỉ tiêu Năm nay Năm trước (trình bày lại)\nLợi nhuận sau thuế 60 5 4"]
    whole = []
    code = audit_opinions_sync(tmp_path, get_text=get_text, get_bytes=lambda u: u.encode(), read_pdf=lambda d: first,
                               read_all=lambda d: whole.append(d) or ["Bìa", "52. SỐ LIỆU SO SÁNH\nđã được trình bày lại theo văn bản"],
                               sleep=lambda s: None)
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["doc_tron"] == {"read": 1, "errors": {}, "skipped": {}, "pending": 0} and whole == [b"https://x.vn/25.pdf"]
    kept = json.loads((tmp_path / "audit-opinions" / "AAA.json").read_text(encoding="utf-8"))["years"]["2025"]["toan_van"]
    assert kept["trang"] == [2] and kept["so_trang"] == 2
