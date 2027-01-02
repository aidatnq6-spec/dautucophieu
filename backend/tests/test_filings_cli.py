"""Văn bản công bố: the filings-sync and filings-check commands."""

import json

from investment_agent.cli import filings_check, filings_sync, main

PAGE = ('<a href="/up/2026/07/20260729-bctc-hop-nhat.pdf">BCTC Hợp nhất Q2.2026 (29/07/2026)</a>'
        '<a href="/up/2026/07/20260729-bctc-me.pdf">BCTC Công ty Mẹ Q2.2026 (29/07/2026)</a>'
        '<a href="/up/2026/06/20260605-qd.pdf">Quyết định về việc chuyển nhượng phần vốn góp (05/06/2026)</a>')


def web(robots="User-agent: *\nDisallow: /wp-admin/\n"):
    def get_text(url):
        if url.endswith("/robots.txt"):
            return robots
        if url.startswith("https://www.example.vn/co-dong"):
            return PAGE
        if url.startswith("https://api-finfo"):
            return json.dumps({"data": []})
        raise OSError(url)
    return get_text


def test_filings_sync_prints_what_it_read_and_exits_1_on_errors(tmp_path, capsys):
    (tmp_path / "market-symbols.txt").write_text("KDH\n", encoding="utf-8")
    (tmp_path / "report-sources.json").write_text(json.dumps({"KDH": {"bctc": "https://www.example.vn/co-dong/bctc"}}), encoding="utf-8")
    files = {"https://www.example.vn/up/2026/07/20260729-bctc-hop-nhat.pdf": b"a"}

    def get_bytes(url):
        if url in files:
            return files[url]
        raise OSError(url)
    code = filings_sync(tmp_path, get_text=web(), get_bytes=get_bytes, read_pdf=lambda data: (["trang"], 0), sleep=lambda s: None)
    out = json.loads(capsys.readouterr().out)
    assert code == 1 and out["status"] == "partial" and len(out["read"]) == 1 and len(out["errors"]) == 1  # the decision's file fails
    assert (tmp_path / "filings" / "KDH").is_dir()
    assert out["goodwill"] == {"found": 0, "kept": 0, "missing": {}, "errors": {}}  # Lợi thế thương mại từ BCTC, after the files are read


def test_filings_sync_takes_a_file_limit_and_minutes_for_a_run_by_hand(tmp_path, capsys, monkeypatch):
    """Owner, 20/12/2026: the waiting filings are caught up once by day; the nightly step keeps 60 files and 25 minutes."""
    seen = []
    monkeypatch.setattr("investment_agent.market.filings.sync_filings",
                        lambda *a, **kw: seen.append((kw["max_files"], kw["budget_seconds"])) or {"read": [], "errors": {}})
    monkeypatch.setattr("investment_agent.insights.ocr.default_reader", lambda: object())
    monkeypatch.setattr("investment_agent.cli._held_tickers", lambda: set())
    (tmp_path / "market-symbols.txt").write_text("KDH\n", encoding="utf-8")
    for extra in ([], ["--limit", "700", "--minutes", "200"]):
        monkeypatch.setattr("sys.argv", ["cli", "filings-sync", "--data-dir", str(tmp_path), *extra])
        assert main() == 0
    assert seen == [(60, 1500), (700, 12000)]


def test_filings_check_lists_readable_links_and_robots(capsys):
    assert filings_check("https://www.example.vn/co-dong/bctc", get_text=web()) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["robots"] == "allow"
    assert out["bctc"] == [{"nhan": "BCTC Hợp nhất Q2.2026 (29/07/2026)", "ngay": "2026-07-29",
                            "url": "https://www.example.vn/up/2026/07/20260729-bctc-hop-nhat.pdf"}]
    assert [x["ngay"] for x in out["nghi_quyet"]] == ["2026-06-05"]
    assert filings_check("https://www.example.vn/co-dong/bctc", get_text=web("User-agent: *\nDisallow: /co-dong/\n")) == 1
    assert json.loads(capsys.readouterr().out)["robots"] == "disallow"

    def robots_fails(url):
        if url.endswith("/robots.txt"):
            raise OSError("403")
        return web()(url)
    assert filings_check("https://www.example.vn/co-dong/bctc", get_text=robots_fails) == 1  # unreadable robots.txt: not read
    assert json.loads(capsys.readouterr().out)["robots"] == "disallow"


def test_the_commands_are_registered(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr("investment_agent.cli.filings_sync", lambda data_dir, **kw: seen.setdefault("sync", data_dir) and 0)
    monkeypatch.setattr("investment_agent.cli.filings_check", lambda url, **kw: seen.setdefault("check", url) and 0)
    monkeypatch.setattr("sys.argv", ["cli", "filings-sync", "--data-dir", str(tmp_path)])
    assert main() == 0
    monkeypatch.setattr("sys.argv", ["cli", "filings-check", "--url", "https://www.example.vn/co-dong/bctc"])
    assert main() == 0
    assert seen == {"sync": tmp_path, "check": "https://www.example.vn/co-dong/bctc"}


def test_a_file_over_30_mb_stops_downloading_once_it_passes_the_limit():
    import httpx

    from investment_agent.cli import _filings_get_bytes
    from investment_agent.market.filings import MAX_BYTES
    sent = []

    def chunks():
        for _ in range(64):  # 64 MB offered
            sent.append(1)
            yield b"x" * (1024 * 1024)

    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, content=chunks())))
    data = _filings_get_bytes("https://cdn.example/big.pdf", client=client)
    assert len(data) > MAX_BYTES and len(sent) <= 32


def test_a_small_file_is_downloaded_whole():
    import httpx

    from investment_agent.cli import _filings_get_bytes
    client = httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, content=b"%PDF-1.7 nho")))
    assert _filings_get_bytes("https://cdn.example/a.pdf", client=client) == b"%PDF-1.7 nho"


def test_a_page_keeps_the_address_it_was_redirected_to():
    import httpx

    from investment_agent.cli import _filings_get_text

    def handler(request):
        if request.url.path == "/co-dong":
            return httpx.Response(301, headers={"Location": "https://www.example.vn/vi/co-dong/bctc/"})
        return httpx.Response(200, text="<a href='a.pdf'>x</a>")
    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    page = _filings_get_text("https://www.example.vn/co-dong", client=client)
    assert page == "<a href='a.pdf'>x</a>" and page.url == "https://www.example.vn/vi/co-dong/bctc/"


def test_filings_check_resolves_links_where_a_redirected_page_landed(capsys):
    from investment_agent.cli import _Page

    def get_text(url):
        if url.endswith("/robots.txt"):
            return ""
        page = _Page('<a href="20261030-bctc-hop-nhat.pdf">BCTC Hợp nhất Q3.2026 (30/10/2026)</a>')
        page.url = "https://www.example.vn/vi/co-dong/2026/"
        return page
    assert filings_check("https://www.example.vn/co-dong", get_text=get_text) == 0
    assert "https://www.example.vn/vi/co-dong/2026/20261030-bctc-hop-nhat.pdf" in capsys.readouterr().out


def test_filings_reread_reads_the_garbled_pages_of_stored_files_and_prints_counts(tmp_path, capsys, monkeypatch):
    from investment_agent.cli import filings_reread
    from investment_agent.market.filings import FilingStore
    bad = "gle s x sN li rS PS LH Lie Nghi SH bai sB AI wm sa LH SN z Com am ks " * 4
    FilingStore(tmp_path / "filings").save({"ma": "VIC", "id": "a" * 16, "nguon": "https://x.vn/a.pdf", "trang": [bad]})
    code = filings_reread(tmp_path, get_bytes=lambda url: b"pdf", read_pages=lambda data, pages, wanted: ["Lợi nhuận"], sleep=lambda s: None)
    out = json.loads(capsys.readouterr().out)
    assert code == 0 and out["status"] == "ok" and out["fixed"] == 1
    seen = []
    monkeypatch.setattr("investment_agent.cli.filings_reread", lambda data_dir, **kw: seen.append((data_dir, kw)) or 0)
    monkeypatch.setattr("sys.argv", ["cli", "filings-reread", "--data-dir", str(tmp_path), "--limit", "5"])
    assert main() == 0 and seen == [(tmp_path, {"limit": 5})]


def test_the_morning_catches_up_when_the_evening_left_files_waiting_in_a_season_or_not(tmp_path, capsys, monkeypatch):
    """Đọc bù văn bản (owner, 27/12/2026; outside a season too since 02/01/2027, for the audited annual statements of late March)."""
    from datetime import datetime, timezone
    left, runs = [45, 12, 0], []
    monkeypatch.setattr("investment_agent.market.filings.sync_filings",
                        lambda *a, **kw: runs.append(kw["now"]) or {"read": [], "errors": {}, "pending": left.pop(0)})
    (tmp_path / "market-symbols.txt").write_text("KDH\n", encoding="utf-8")
    season, between = datetime(2027, 1, 29, 1, 30, tzinfo=timezone.utc), datetime(2027, 3, 20, 1, 30, tzinfo=timezone.utc)

    def run(now, **kw):
        code = filings_sync(tmp_path, read_pdf=lambda data: (["x"], 0), now=now, **kw)
        return code, json.loads(capsys.readouterr().out)
    assert run(season, catch_up=True) == (0, {"status": "skipped", "reason": "nothing_waiting"})  # no evening has said anything yet
    assert run(season)[1]["pending"] == 45  # the evening
    assert run(between, catch_up=True)[1]["pending"] == 12
    assert run(season, catch_up=True)[1]["pending"] == 0
    assert run(season, catch_up=True) == (0, {"status": "skipped", "reason": "nothing_waiting"})  # a second logon that morning
    assert len(runs) == 3


def test_an_evening_in_a_season_has_forty_minutes_and_every_other_run_twenty_five(tmp_path, capsys, monkeypatch):
    """Owner, 02/01/2027: the fullest night of Q3/2026 left 20 of its statements for the next day in 25 minutes, 3 in 40."""
    from datetime import datetime, timezone
    budgets = []
    monkeypatch.setattr("investment_agent.market.filings.sync_filings",
                        lambda *a, **kw: budgets.append(kw["budget_seconds"] / 60) or {"read": [], "errors": {}, "pending": 1})
    (tmp_path / "market-symbols.txt").write_text("KDH\n", encoding="utf-8")
    season, between = datetime(2027, 1, 30, 13, 10, tzinfo=timezone.utc), datetime(2027, 3, 20, 13, 10, tzinfo=timezone.utc)
    for now, kw in ((season, {}), (between, {}), (season, {"catch_up": True}), (between, {"catch_up": True}), (season, {"minutes": 10})):
        assert filings_sync(tmp_path, read_pdf=lambda data: (["x"], 0), now=now, **kw) == 0
    assert budgets == [40, 25, 25, 25, 10]  # minutes given by hand stand


def test_the_morning_command_asks_for_the_catch_up(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr("investment_agent.cli.filings_sync", lambda data_dir, **kw: seen.append(kw["catch_up"]) or 0)
    for extra in ([], ["--catch-up"]):
        monkeypatch.setattr("sys.argv", ["cli", "filings-sync", "--data-dir", str(tmp_path), *extra])
        assert main() == 0
    assert seen == [False, True]


def test_held_tickers_are_read_first_in_each_round_and_never_named(tmp_path, capsys):
    """Owner, 27/12/2026: in a season night the reports of what is held come first; the order of groups and the turns stay."""
    from investment_agent.market.filings import _in_turns
    file = lambda ma, ngay, loai="bctc": {"ma": ma, "ngay": ngay, "loai": loai, "nhan": f"{ma} {ngay}", "url": f"u/{ma}/{ngay}"}  # noqa: E731
    todo = [file("AAA", "2027-01-30"), file("BBB", "2027-01-20"), file("BBB", "2026-10-20"), file("CCC", "2027-01-25"), file("BBB", "2027-01-31", "nghi_quyet")]
    order = lambda held: [(c["ma"], c["ngay"]) for c in _in_turns(todo, held)]  # noqa: E731
    assert order(frozenset()) == [("AAA", "2027-01-30"), ("CCC", "2027-01-25"), ("BBB", "2027-01-20"), ("BBB", "2026-10-20"), ("BBB", "2027-01-31")]
    assert order({"BBB"}) == [("BBB", "2027-01-20"), ("AAA", "2027-01-30"), ("CCC", "2027-01-25"), ("BBB", "2026-10-20"), ("BBB", "2027-01-31")]


def test_the_holdings_out_of_reach_leave_the_usual_order_and_are_said_without_names(tmp_path, capsys, monkeypatch):
    seen = []
    monkeypatch.setattr("investment_agent.market.filings.sync_filings", lambda *a, **kw: seen.append(kw["held"]) or {"read": [], "errors": {}, "pending": 0})
    (tmp_path / "market-symbols.txt").write_text("KDH\n", encoding="utf-8")

    def down():
        raise OSError("secret detail")
    for held in (lambda: {"KDH"}, down):
        assert filings_sync(tmp_path, read_pdf=lambda data: (["x"], 0), held=held) == 0
    first, second = capsys.readouterr().out.strip().splitlines()
    assert seen == [{"KDH"}, set()]
    assert "KDH" not in first and json.loads(first)["held_first"] is True
    assert json.loads(second)["held_first"] is False and "secret" not in second
