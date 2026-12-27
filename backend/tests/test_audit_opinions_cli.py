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

    def with_ocr(data, pages, *, read, max_pages, max_seconds, only, late):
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


def test_statement_texts_sync_reads_the_latest_annual_files_whole_owner_21_12_2026(tmp_path, capsys, monkeypatch):
    """Kho toàn văn BCTC (21/12/2026): the command keeps the latest annual file whole and prints counts; registered for the 08:30 slot."""
    from investment_agent.cli import statement_texts_sync
    from investment_agent.market.audit_opinions import AuditStore
    from investment_agent.market.statement_text import read_text
    (tmp_path / "market-symbols.txt").write_text("AAA\n", encoding="utf-8")
    AuditStore(tmp_path / "audit-opinions").save("AAA", {"ma": "AAA", "years": {"2025": {"nguon": "https://x.vn/25.pdf"}}})
    code = statement_texts_sync(tmp_path, get_text=get_text, get_bytes=lambda u: b"x", read_all=lambda d: ["Trang 1"], sleep=lambda s: None)
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["status"] == "ok" and out["read"] == 1 and read_text(tmp_path, "AAA")["trang"] == ["Trang 1"]
    seen = {}
    monkeypatch.setattr("investment_agent.cli.statement_texts_sync", lambda data_dir, **kw: seen.setdefault("sync", data_dir) and 0)
    monkeypatch.setattr("sys.argv", ["cli", "statement-texts-sync", "--data-dir", str(tmp_path)])
    assert main() == 0 and seen == {"sync": tmp_path}


def test_statement_texts_sync_also_reads_the_years_whose_notes_were_left_out_owner_23_12_2026(tmp_path, capsys):
    """Kho toàn văn năm cũ: the command passes the watched tickers' years whose financial income notes were left out."""
    from investment_agent.cli import statement_texts_sync
    from investment_agent.market.audit_opinions import AuditStore
    from investment_agent.market.statement_text import read_text
    (tmp_path / "market-symbols.txt").write_text("AAA\n", encoding="utf-8")
    (tmp_path / "fundamentals").mkdir()
    (tmp_path / "fundamentals" / "AAA.json").write_text(json.dumps({"notes_years_off": {"2023": {"fin": {}}}}), encoding="utf-8")
    AuditStore(tmp_path / "audit-opinions").save("AAA", {"ma": "AAA", "years": {"2025": {"nguon": "https://x.vn/25.pdf"},
                                                                                "2023": {"nguon": "https://x.vn/23.pdf"}}})
    statement_texts_sync(tmp_path, get_text=get_text, get_bytes=lambda u: u.encode(),
                         read_all=lambda d: ["cho năm tài chính kết thúc ngày 31/12/" + d.decode()[-6:-4]], sleep=lambda s: None)
    assert json.loads(capsys.readouterr().out)["read"] == 1  # the year's end is read from the latest file, kept first
    statement_texts_sync(tmp_path, get_text=get_text, get_bytes=lambda u: u.encode(), read_all=lambda d: ["x"], sleep=lambda s: None)
    assert json.loads(capsys.readouterr().out)["read"] == 1 and read_text(tmp_path, "AAA", "2023") is not None


def _two_tickers(tmp_path):
    """AAA and BBB watched, each with audited statements of two years; the file's address names its ticker."""
    (tmp_path / "market-symbols.txt").write_text("AAA\nBBB\n", encoding="utf-8")

    def text(url):
        if url.endswith("/robots.txt"):
            return "User-agent: *\nAllow: /\n"
        ma = "BBB" if "BBB" in url else "AAA"
        return json.dumps({"Data": [{**r, "Link": r["Link"].replace("x.vn/", f"x.vn/{ma}")} for r in ROWS]})
    return text


def test_held_tickers_reports_are_read_first_the_latest_year_still_before_older_ones(tmp_path, capsys):
    """Owner, 27/12/2026: in March, when the audited statements come together."""
    text, asked, whole = _two_tickers(tmp_path), [], []
    first = ["Trách nhiệm của Kiểm toán viên", "BÁO CÁO KẾT QUẢ KINH DOANH\nChỉ tiêu Năm nay Năm trước (trình bày lại)\nLợi nhuận sau thuế 60 5 4"]
    code = audit_opinions_sync(tmp_path, get_text=text, get_bytes=lambda u: asked.append(u[13:-4]) or u.encode(), read_pdf=lambda d: first,
                               read_all=lambda d: whole.append(d.decode()[13:-4]) or ["52. SỐ LIỆU SO SÁNH\nđã được trình bày lại"],
                               sleep=lambda s: None, held=lambda: {"BBB"})
    out = capsys.readouterr().out
    assert code == 0 and asked[:4] == ["BBB25", "AAA25", "BBB24", "AAA24"] and whole == ["BBB25", "AAA25"]
    assert json.loads(out)["held_first"] is True and "BBB" not in out


def test_held_tickers_statements_are_kept_whole_first_and_their_older_years_too(tmp_path, capsys, monkeypatch):
    from investment_agent.cli import statement_texts_sync
    from investment_agent.market.audit_opinions import AuditStore
    text, asked = _two_tickers(tmp_path), []
    for ma in ("AAA", "BBB"):
        AuditStore(tmp_path / "audit-opinions").save(ma, {"ma": ma, "years": {y: {"nguon": f"https://x.vn/{ma}{y[2:]}.pdf"} for y in ("2025", "2023")}})
    monkeypatch.setattr("investment_agent.market.fin_income_notes.wanted_years", lambda d, s: {"AAA": ["2023"], "BBB": ["2023"]})

    def down():
        raise OSError("secret detail")
    run = lambda held: statement_texts_sync(tmp_path, get_text=text, get_bytes=lambda u: asked.append(u[13:-4]) or b"x",  # noqa: E731
                                            read_all=lambda d: ["Trang"] * 30, sleep=lambda s: None, held=held)
    assert run(lambda: {"BBB"}) == 0 and asked == ["BBB25", "AAA25", "BBB23", "AAA23"]
    assert json.loads(capsys.readouterr().out)["held_first"] is True
    assert run(down) == 0
    out = capsys.readouterr().out
    assert json.loads(out)["held_first"] is False and "secret" not in out


def test_the_scheduled_commands_ask_for_the_holdings(tmp_path, monkeypatch):
    from investment_agent.cli import _held_tickers
    seen = []
    for name in ("audit_opinions_sync", "statement_texts_sync"):
        monkeypatch.setattr(f"investment_agent.cli.{name}", lambda data_dir, **kw: seen.append(kw["held"]) or 0)
        monkeypatch.setattr("sys.argv", ["cli", name.replace("_", "-"), "--data-dir", str(tmp_path)])
        assert main() == 0
    assert seen == [_held_tickers, _held_tickers]
