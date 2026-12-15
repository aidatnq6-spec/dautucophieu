"""Đổi lãnh đạo (owner, 15/12/2026; CGBA buổi 3 mục 2.2): VNDirect personnel news naming a change of the board chair or the CEO."""
import json
from datetime import datetime, timezone

from investment_agent.market.personnel_news import leadership_items, stored_personnel_news, sync_personnel_news


def row(title, date="2025-03-07T10:00:00", tags="AAA", nid=1):
    return {"newsId": nid, "newsTitle": title, "newsDate": date, "tagCodes": tags, "newsUrl": f"https://x/{nid}"}


def test_only_a_new_or_departing_chair_or_ceo_counts():
    titles = [
        "AAA: Thông báo thay đổi nhân sự - Miễn nhiệm và bầu bổ sung thành viên HĐQT, Tổng Giám đốc",  # kept
        "AAA: Thông báo thay đổi nhân sự - Bổ nhiệm Tổng Giám đốc kiêm Người đại diện theo pháp luật",  # kept
        "AAA: Nghị quyết HĐQT về việc bầu Chủ tịch HĐQT",  # kept
        "AAA: Thông báo thay đổi nhân sự - Từ nhiệm Chủ tịch Hội đồng quản trị",  # kept
        "AAA: Thông báo thay đổi nhân sự - Bổ nhiệm 03 Phó Tổng Giám đốc",  # a deputy
        "AAA: Quyết định của HĐQT về việc tái bổ nhiệm Tổng Giám đốc nhiệm kỳ 2025-2030",  # the same person again
        "AAA: Quyết định về việc bổ nhiệm lại Tổng Giám đốc",  # the same person again
        "AAA: Thông báo thay đổi nhân sự - Miễn nhiệm Kế toán trưởng",  # not the chair or the CEO
        "AAA: Thông báo thay đổi nhân sự - Bầu Phó Chủ tịch HĐQT",  # a deputy
    ]
    rows = [row(t, nid=i) for i, t in enumerate(titles)] + [row(titles[0], tags="BBB", nid=99)]  # another ticker's news
    items = leadership_items("AAA", rows)
    assert [i["id"] for i in items] == ["0", "1", "2", "3"]
    assert items[0] == {"id": "0", "ngay": "2025-03-07T10:00:00", "tieu_de": titles[0], "url": "https://x/0"}


def test_sync_keeps_the_changes_since_two_years_back_and_a_failing_ticker_keeps_its_copy(tmp_path):
    now = datetime(2026, 12, 15, 13, 0, tzinfo=timezone.utc)
    urls = []

    def get_text(url):
        urls.append(url)
        if "BBB" in url:
            raise OSError("down")
        return json.dumps({"data": [row("AAA: Thông báo thay đổi nhân sự - Bổ nhiệm Tổng Giám đốc")]})
    (tmp_path / "personnel-news").mkdir()
    (tmp_path / "personnel-news" / "BBB.json").write_text(json.dumps({"ma": "BBB", "tin": []}), encoding="utf-8")
    out = sync_personnel_news(tmp_path, ["AAA", "BBB"], get_text=get_text, now=now, sleep=lambda s: None)
    assert out == {"tickers": 1, "with_news": 1, "errors": {"BBB": "error:OSError"}}
    assert "newsType:personnel" in urls[0] and "newsDate:gte:2024-01-01" in urls[0]
    saved = stored_personnel_news(tmp_path, "AAA")
    assert saved["tu_ngay"] == "2024-01-01" and saved["nguon"] == "vndirect:news" and len(saved["tin"]) == 1
    assert stored_personnel_news(tmp_path, "BBB") == {"ma": "BBB", "tin": []}
    assert stored_personnel_news(tmp_path, "../x") is None
