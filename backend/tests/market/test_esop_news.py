"""Gợi ý đợt ESOP từ tin công bố (owner, 13/12/2026): VNDirect's disclosure news of watched tickers whose title names an ESOP issue, kept
for the Sổ ESOP; titles only, no figure is taken from them. Titles follow real ones read on 13/12/2026."""

import json
from datetime import datetime, timezone

from investment_agent.market.esop_news import esop_hints, esop_items, stored_esop_news, sync_esop_news

NOW = datetime(2026, 12, 13, 13, tzinfo=timezone.utc)


def news(i, date, title, kind="issue", tag="AAA"):
    return {"newsId": str(i), "newsType": kind, "tagCodes": tag, "newsTitle": title, "newsDate": date, "newsSource": "HOSE",
            "newsUrl": f"https://www.hsx.vn/vi/tin-tuc/x/{i}", "attachments": [{"url": f"https://www.vndirect.com.vn/a/{i}.pdf"}]}


ROWS = [news(1, "2026-07-13", "AAA: Điều lệ Công ty được cập nhật sau phát hành ESOP", "charter"),
        news(2, "2026-06-29", "AAA: Báo cáo kết quả phát hành CP ESOP cho Cán bộ nhân viên", "os"),
        news(3, "2026-06-15", "AAA: Thông báo phát hành cổ phiếu theo chương trình lựa chọn cho người lao động trong công ty"),
        news(4, "2026-05-20", "AAA: Nghị quyết HĐQT về việc phát hành cổ phiếu ESOP", "resolutions"),
        news(5, "2026-10-28", "AAA: Nghị quyết HĐQT số 02.10-2026 ngày 27/10/2026", "resolutions"),
        news(6, "2024-10-14", "AAA: Báo cáo kết quả phát hành cổ phiếu theo chương trình lựa chọn cho người lao động", "os"),
        news(7, "2026-06-01", "BBB: Báo cáo kết quả phát hành cổ phiếu ESOP", "os", tag="BBB")]


def test_only_titles_naming_an_esop_issue_of_the_ticker_are_kept_with_their_kind():
    items = esop_items("AAA", ROWS)
    assert [(i["id"], i["kind"]) for i in items] == [("1", "khac"), ("2", "ket_qua"), ("3", "thong_bao"), ("4", "nghi_quyet"), ("6", "ket_qua")]
    assert esop_items("AAA", [news(8, "2025-05-12", "AAA: Báo cáo kết quả đợt phát hành cổ phiếu ESOP", "os")])[0]["kind"] == "ket_qua"
    assert items[1] == {"id": "2", "ngay": "2026-06-29", "tieu_de": "AAA: Báo cáo kết quả phát hành CP ESOP cho Cán bộ nhân viên", "kind": "ket_qua",
                        "url": "https://www.hsx.vn/vi/tin-tuc/x/2", "tep": "https://www.vndirect.com.vn/a/2.pdf"}


def test_a_year_with_a_result_report_but_no_issue_in_the_book_is_a_hint():
    items = esop_items("AAA", ROWS)
    assert esop_hints(items, []) == [{"nam": "2026", "tin": ["2"]}, {"nam": "2024", "tin": ["6"]}]
    entered = [{"year": "2026", "date": "2026-06-20"}]
    assert esop_hints(items, entered) == [{"nam": "2024", "tin": ["6"]}]
    assert esop_hints(items, [{"year": "2025", "date": "2024-09-30"}]) == [{"nam": "2026", "tin": ["2"]}]  # issued in 2024, booked as 2025


def test_sync_keeps_three_years_of_esop_news_per_ticker_and_pages_through(tmp_path):
    asked = []

    def get_text(url):
        asked.append(url)
        page = int(url.split("page=")[1].split("&")[0])
        if "tagCodes:AAA" in url:
            return json.dumps({"data": ROWS if page == 1 else []})
        return json.dumps({"data": [news(100 + k, "2026-01-01", "BBB: Nghị quyết", "resolutions", "BBB") for k in range(100)] if page == 1
                           else [news(7, "2026-06-01", "BBB: Báo cáo kết quả phát hành cổ phiếu ESOP", "os", "BBB")]})
    out = sync_esop_news(tmp_path, ["AAA", "BBB", "bad!"], get_text=get_text, now=NOW, sleep=lambda s: None)
    assert out == {"tickers": 2, "with_news": 2, "errors": {}}
    assert "newsType:issue,os,charter,resolutions" in asked[0] and "newsDate:gte:2024-01-01" in asked[0]
    assert len([u for u in asked if "tagCodes:BBB" in u]) == 2
    kept = stored_esop_news(tmp_path, "AAA")
    assert kept["nguon"] == "vndirect:news" and kept["lay_luc"] == NOW.isoformat() and len(kept["tin"]) == 5
    assert [i["id"] for i in stored_esop_news(tmp_path, "BBB")["tin"]] == ["7"]


def test_a_failing_ticker_keeps_what_was_stored(tmp_path):
    sync_esop_news(tmp_path, ["AAA"], get_text=lambda u: json.dumps({"data": ROWS if "page=1&" in u else []}), now=NOW, sleep=lambda s: None)

    def boom(url):
        raise OSError("down")
    out = sync_esop_news(tmp_path, ["AAA"], get_text=boom, now=NOW, sleep=lambda s: None)
    assert out["errors"] == {"AAA": "error:OSError"} and len(stored_esop_news(tmp_path, "AAA")["tin"]) == 5
    assert stored_esop_news(tmp_path, "ZZZ") is None
