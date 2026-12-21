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
