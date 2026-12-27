"""Kho toàn văn BCTC (owner, 21/12/2026; docs/superpowers/specs/2026-12-21-bao-cao-bo-phan-design.md)."""

from datetime import datetime, timezone

from investment_agent.market.audit_opinions import AuditStore
from investment_agent.market.statement_text import read_text, sync_statement_texts

NOW = datetime(2026, 12, 22, 2, tzinfo=timezone.utc)


def web(robots="User-agent: *\nAllow: /\n"):
    return lambda url: robots


def kept(tmp_path, ma, years):
    AuditStore(tmp_path / "audit-opinions").save(ma, {"ma": ma, "years": {n: {"nguon": url, "tieu_de": f"BCTC hợp nhất năm {n}"}
                                                                          for n, url in years.items()}})


def test_the_latest_annual_file_of_each_ticker_is_kept_whole_once(tmp_path):
    kept(tmp_path, "AAA", {"2025": "https://x.vn/A25.pdf", "2024": "https://x.vn/A24.pdf"})
    kept(tmp_path, "BBB", {"2025": "https://x.vn/B25.pdf"})
    got = []
    out = sync_statement_texts(tmp_path, ["AAA", "BBB", "CCC", "bad!"], get_text=web(), get_bytes=lambda u: got.append(u) or u.encode(),
                               read_all=lambda d: ["Trang 1", "37. BÁO CÁO BỘ PHẬN"], now=NOW, sleep=lambda s: None)
    assert out == {"read": 2, "errors": {}, "skipped": {}, "pending": 0} and got == ["https://x.vn/A25.pdf", "https://x.vn/B25.pdf"]
    text = read_text(tmp_path, "AAA")
    assert text == {"ma": "AAA", "nam": "2025", "nguon": "https://x.vn/A25.pdf", "tieu_de": "BCTC hợp nhất năm 2025", "lay_luc": NOW.isoformat(),
                    "trang": ["Trang 1", "37. BÁO CÁO BỘ PHẬN"]}
    assert (tmp_path / "bctc-text" / "AAA" / "2025.json.gz").is_file()
    again = sync_statement_texts(tmp_path, ["AAA", "BBB"], get_text=web(), get_bytes=lambda u: got.append(u) or u.encode(),
                                 read_all=lambda d: ["x"], now=NOW, sleep=lambda s: None)
    assert again["read"] == 0 and len(got) == 2
    kept(tmp_path, "BBB", {"2025": "https://x.vn/B25-v2.pdf"})  # the source file changed: read again
    sync_statement_texts(tmp_path, ["BBB"], get_text=web(), get_bytes=lambda u: got.append(u) or u.encode(), read_all=lambda d: ["v2"],
                         now=NOW, sleep=lambda s: None)
    assert got[-1] == "https://x.vn/B25-v2.pdf" and read_text(tmp_path, "BBB")["trang"] == ["v2"]
    assert read_text(tmp_path, "CCC") is None and read_text(tmp_path, "../x") is None


def test_the_day_stops_at_its_budget_retries_three_days_and_respects_robots(tmp_path):
    for ma in ("AAA", "BBB", "CCC"):
        kept(tmp_path, ma, {"2025": f"https://x.vn/{ma}.pdf"})
    ticks = iter([0, 0, 1000, 1600, 1700])
    out = sync_statement_texts(tmp_path, ["AAA", "BBB", "CCC"], get_text=web(), get_bytes=lambda u: u.encode(), read_all=lambda d: ["x"],
                               now=NOW, sleep=lambda s: None, clock=lambda: next(ticks), budget_seconds=1800, file_seconds=300)
    assert out["read"] == 2 and out["pending"] == 1

    def boom(url):
        raise OSError("down")
    kept(tmp_path, "DDD", {"2025": "https://x.vn/DDD.pdf"})
    for _ in range(4):
        out = sync_statement_texts(tmp_path, ["DDD"], get_text=web(), get_bytes=boom, read_all=lambda d: [], now=NOW, sleep=lambda s: None)
    assert out == {"read": 0, "errors": {}, "skipped": {}, "pending": 0}
    kept(tmp_path, "EEE", {"2025": "https://x.vn/EEE.pdf"})
    out = sync_statement_texts(tmp_path, ["EEE"], get_text=web("User-agent: *\nDisallow: /\n"), get_bytes=boom, read_all=lambda d: [],
                               now=NOW, sleep=lambda s: None)
    assert out["read"] == 0 and list(out["skipped"]) == ["EEE 2025"]


def test_the_restated_whole_read_uses_the_kept_text_instead_of_reading_again(tmp_path):
    from investment_agent.market.audit_opinions import sync_comparative_notes
    income = "BÁO CÁO KẾT QUẢ\nChỉ tiêu Năm nay Năm trước (trình bày lại)\nLợi nhuận sau thuế 5 4"
    AuditStore(tmp_path / "audit-opinions").save("AAA", {"ma": "AAA", "years": {"2025": {
        "nguon": "https://x.vn/A25.pdf", "trang": [9], "van_ban": ["Ý kiến"], "kqkd": {"trang": [12], "van_ban": [income]}}}})
    sync_statement_texts(tmp_path, ["AAA"], get_text=web(), get_bytes=lambda u: u.encode(), read_all=lambda d: ["Bìa", income], now=NOW,
                         sleep=lambda s: None)
    out = sync_comparative_notes(tmp_path, ["AAA"], get_text=web(), get_bytes=lambda u: (_ for _ in ()).throw(AssertionError("read")),
                                 read_all=lambda d: (_ for _ in ()).throw(AssertionError("read")), now=NOW, sleep=lambda s: None)
    assert out["read"] == 1
    assert AuditStore(tmp_path / "audit-opinions").read("AAA")["years"]["2025"]["toan_van"]["trang"] == [2]


def test_years_whose_notes_are_left_out_have_their_own_files_read_after_the_latest_owner_23_12_2026(tmp_path):
    """Kho toàn văn năm cũ: after every ticker's latest file, the files of the years whose notes were left out (wanted), each giving its
    own year and, from its prior-year column, the year before; from the audit store, else from CafeF's list of the ticker."""
    import json
    kept(tmp_path, "AAA", {"2025": "https://x.vn/A25.pdf", "2024": "https://x.vn/A24.pdf", "2023": "https://x.vn/A23.pdf"})
    kept(tmp_path, "BBB", {"2025": "https://x.vn/B25.pdf"})
    cafef = {"Data": [{"Time": "CN/2021", "Name": "BCTC hợp nhất năm 2021 (đã kiểm toán)", "Link": "https://x.vn/B21.pdf"},
                      {"Time": "CN/2020", "Name": "BCTC hợp nhất năm 2020 (đã kiểm toán)", "Link": "https://x.vn/B20.pdf"},
                      {"Time": "CN/2019", "Name": "BCTC hợp nhất năm 2019 (đã kiểm toán)", "Link": "https://x.vn/B19.pdf"}]}
    asked, got = [], []

    def get_text(url):
        asked.append(url)
        return json.dumps(cafef) if "FileBCTC" in url else "User-agent: *\nAllow: /\n"
    out = sync_statement_texts(tmp_path, ["AAA", "BBB"], get_text=get_text, get_bytes=lambda u: got.append(u) or u.encode(),
                               read_all=lambda d: ["x"], now=NOW, sleep=lambda s: None,
                               wanted={"AAA": ["2025", "2024", "2023", "2022"], "BBB": ["2021", "2020", "2019", "2018", "2017"]})
    # AAA: 2025 gives 2025 and 2024; 2023 gives 2023 and 2022. BBB: 2021 gives 2021, 2020; 2019 gives 2019, 2018; no file has 2017
    assert got == ["https://x.vn/A25.pdf", "https://x.vn/B25.pdf", "https://x.vn/A23.pdf", "https://x.vn/B21.pdf", "https://x.vn/B19.pdf"]
    assert out["read"] == 5 and read_text(tmp_path, "BBB", "2019")["tieu_de"] == "BCTC hợp nhất năm 2019 (đã kiểm toán)"
    assert read_text(tmp_path, "BBB")["nam"] == "2025"  # the latest file stays the one read without a year
    lists = [u for u in asked if "FileBCTC" in u]
    assert len(lists) == 1  # AAA had its files in the audit store
    sync_statement_texts(tmp_path, ["AAA", "BBB"], get_text=get_text, get_bytes=lambda u: got.append(u) or u.encode(), read_all=lambda d: ["x"],
                         now=NOW, sleep=lambda s: None, wanted={"BBB": ["2017"]})
    assert len(got) == 5 and len([u for u in asked if "FileBCTC" in u]) == 1  # CafeF's list is asked again after 30 days, not daily


def test_a_statement_kept_too_short_to_hold_its_notes_covers_no_year_owner_25_12_2026(tmp_path):
    """DGW 2023: CafeF's file has 7 pages (the three tables, no notes), so 2023 comes from the next year's file and 2022 from its own."""
    import json
    kept(tmp_path, "AAA", {"2025": "https://x.vn/A25.pdf", "2024": "https://x.vn/A24.pdf", "2023": "https://x.vn/A23.pdf"})
    cafef = {"Data": [{"Time": f"CN/{y}", "Name": f"BCTC hợp nhất năm {y} (đã kiểm toán)", "Link": f"https://x.vn/A{y[2:]}.pdf"}
                      for y in ("2023", "2022", "2021")]}
    got = []

    def run(wanted):
        sync_statement_texts(tmp_path, ["AAA"], get_text=lambda u: json.dumps(cafef) if "FileBCTC" in u else "User-agent: *\nAllow: /\n",
                             get_bytes=lambda u: got.append(u) or u.encode(), read_all=lambda d: ["x"] * (7 if b"A23" in d else 40), now=NOW,
                             sleep=lambda s: None, wanted={"AAA": wanted})
    run(["2023"])
    assert got == ["https://x.vn/A25.pdf", "https://x.vn/A23.pdf"] and len(read_text(tmp_path, "AAA", "2023")["trang"]) == 7
    run(["2023", "2022"])
    assert got[2:] == ["https://x.vn/A24.pdf", "https://x.vn/A22.pdf"]
    run(["2023", "2022"])
    assert len(got) == 4  # neither the short file nor the two others are read again


def test_a_short_file_is_read_again_only_when_its_source_changes(tmp_path):
    kept(tmp_path, "AAA", {"2025": "https://x.vn/A25.pdf", "2023": "https://x.vn/A23.pdf"})
    got = []

    def run():
        sync_statement_texts(tmp_path, ["AAA"], get_text=lambda u: '{"Data": []}' if "FileBCTC" in u else "User-agent: *\nAllow: /\n",
                             get_bytes=lambda u: got.append(u) or u.encode(), read_all=lambda d: ["x"] * 7, now=NOW, sleep=lambda s: None,
                             wanted={"AAA": ["2023"]})
    run()
    run()
    assert got == ["https://x.vn/A25.pdf", "https://x.vn/A23.pdf"]
    kept(tmp_path, "AAA", {"2025": "https://x.vn/A25.pdf", "2023": "https://x.vn/A23-day-du.pdf"})
    run()
    assert got[2:] == ["https://x.vn/A23-day-du.pdf"]


def test_a_file_read_over_several_days_is_not_counted_as_failing_owner_27_12_2026(tmp_path):
    """VIC's half-year file ran out of time at three tries on a busy machine and was left for good: a run that read new pages uses up no try."""
    from investment_agent.insights.whole_file import StillReading
    kept(tmp_path, "AAA", {"2025": "https://x.vn/AAA.pdf"})
    runs = iter(range(1, 6))

    def read_all(data):
        if (n := next(runs)) < 5:
            raise StillReading(f"đã đọc {n * 20}/100 trang dạng ảnh")
        return ["x"]
    for n in range(1, 5):
        out = sync_statement_texts(tmp_path, ["AAA"], get_text=web(), get_bytes=lambda u: b"x", read_all=read_all, now=NOW, sleep=lambda s: None)
        assert out == {"read": 0, "errors": {}, "skipped": {}, "pending": 0, "dang_doc": {"AAA 2025": f"đã đọc {n * 20}/100 trang dạng ảnh"}}
    out = sync_statement_texts(tmp_path, ["AAA"], get_text=web(), get_bytes=lambda u: b"x", read_all=read_all, now=NOW, sleep=lambda s: None)
    assert out == {"read": 1, "errors": {}, "skipped": {}, "pending": 0}


def test_a_failed_read_says_why_owner_27_12_2026(tmp_path):
    kept(tmp_path, "AAA", {"2025": "https://x.vn/AAA.pdf"})

    def read_all(data):
        raise RuntimeError("Nhận dạng được chữ 0/9 trang dạng ảnh")
    out = sync_statement_texts(tmp_path, ["AAA"], get_text=web(), get_bytes=lambda u: b"x", read_all=read_all, now=NOW, sleep=lambda s: None)
    assert out["errors"] == {"AAA 2025": "error:RuntimeError: Nhận dạng được chữ 0/9 trang dạng ảnh"}
