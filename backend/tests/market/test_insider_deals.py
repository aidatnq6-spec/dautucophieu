import json
from datetime import datetime, timezone

from investment_agent.market.insider_deals import InsiderStore, insider_deals

NOW = datetime(2026, 10, 31, tzinfo=timezone.utc)


def _row(date, kind, shares, title, code="ACB", url="https://dstock.vndirect.com.vn/tin-tuc/tin-tu-so/1"):
    return {"newsId": title[-3:], "tagCodes": code, "newsTitle": title, "newsDate": date, "newsSource": "HOSE", "numberOfShares": shares,
            "transType": kind, "dstockUrl": url}


PAGE = json.dumps({"data": [
    _row("2026-06-18", "Mua", 15746000.0, "ACB: Báo cáo về thay đổi sở hữu của cổ đông lớn Nguyễn Thiên Hương Jenny và NCLQ"),
    _row("2026-02-12", "Bán", 2219000.0, "ACB: Báo cáo kết quả giao dịch cổ phiếu của người có liên quan đến Người nội bộ Đặng Thu Hà"),
    _row("2026-01-30", "Đăng kí bán", 2219000.0, "ACB: Thông báo giao dịch cổ phiếu của người có liên quan của Người nội bộ Đặng Thu Hà"),
    _row("2025-12-15", None, None, "ACB: Báo cáo kết quả giao dịch cổ phiếu của Người nội bộ Đàm Văn Tuấn"),
    _row("2024-07-02", "Mua", 6000000.0, "ACB: Báo cáo kết quả giao dịch cổ phiếu của người có liên quan đến người nội bộ Nguyễn Thị Tố Lưu"),
    _row("2026-03-01", "Mua", 5.0, "XYZ: tagged for another ticker", code="XYZ"),
    _row("2026-03-02", "Mua", 5.0, "ACB: link elsewhere", url="javascript:alert(1)"),
]})


def test_notices_are_read_once_a_day_with_a_twelve_month_tally_that_counts_what_has_no_volume(tmp_path):
    urls = []

    def get(url):
        urls.append(url)
        return PAGE
    view = insider_deals(InsiderStore(tmp_path), "ACB", get=get, now=NOW)
    assert "q=tagCodes:ACB" in urls[0] and "sort=newsDate:desc" in urls[0]
    first = view["deals"][0]
    assert first == {"date": "2026-06-18", "kind": "Mua", "shares": 15746000, "source": "HOSE",
                     "title": "Báo cáo về thay đổi sở hữu của cổ đông lớn Nguyễn Thiên Hương Jenny và NCLQ",
                     "url": "https://dstock.vndirect.com.vn/tin-tuc/tin-tu-so/1", "doc_url": None}
    assert [d["date"] for d in view["deals"]] == ["2026-06-18", "2026-03-02", "2026-02-12", "2026-01-30", "2025-12-15", "2024-07-02"]
    assert view["deals"][1]["url"] is None  # only links to the VNDirect notice page
    # Done trades in the last 12 months; registrations are intentions, not trades; a result without kind or volume is counted apart.
    assert view["year"] == {"since": "2025-10-31", "bought": 15746005, "buy_reports": 2, "sold": 2219000, "sell_reports": 1, "esop": 0, "esop_reports": 0, "rights": 0, "rights_reports": 0, "rights_sold": 0, "rights_sold_reports": 0, "buyback": 0, "buyback_reports": 0, "gift_reports": 0, "transfer_reports": 0, "merged_reports": 0, "untraded_reports": 0, "without_volume": 1}
    insider_deals(InsiderStore(tmp_path), "ACB", get=get, now=datetime(2026, 10, 31, 20, tzinfo=timezone.utc))
    assert len(urls) == 2 and "/v4/news" in urls[1]  # the notice list and one news lookup; the second read of the day asks nothing


def test_a_failing_source_shows_the_saved_copy_or_a_reason(tmp_path):
    store = InsiderStore(tmp_path)
    insider_deals(store, "ACB", get=lambda url: PAGE, now=NOW)

    def broken(url):
        raise RuntimeError("down")
    later = insider_deals(store, "ACB", get=broken, now=datetime(2026, 11, 3, tzinfo=timezone.utc))
    assert later["stale"] is True and later["deals"]
    empty = insider_deals(InsiderStore(tmp_path / "e"), "FPT", get=broken, now=NOW)
    assert empty["deals"] == [] and empty["reason"] == "Không đọc được thông báo giao dịch (nguồn VNDirect lỗi)"


def test_a_notice_without_volume_gets_the_exchange_link_from_one_news_lookup(tmp_path):
    # insider_trans carries no link to the exchange's notice; v4/news gives it by newsId, for all such notices in one call (26/11/2026)
    rows = [{**_row("2026-11-11", None, None, "KDH: Báo cáo về thay đổi sở hữu của nhóm cổ đông lớn Longwoods", code="KDH"), "newsId": 11},
            {**_row("2026-11-10", None, None, "KDH: other", code="KDH"), "newsId": 12},
            {**_row("2026-10-14", "Mua", 10000.0, "KDH: Báo cáo kết quả giao dịch", code="KDH"), "newsId": 13}]
    news = {"data": [{"newsId": 11, "newsUrl": "https://www.hsx.vn/vi/tin-tuc/kdh-bao-cao/2515247"}, {"newsId": 12, "newsUrl": "javascript:alert(1)"}]}
    asked = []

    def get(url):
        asked.append(url)
        return json.dumps(news if "/v4/news" in url else {"data": rows})
    deals = insider_deals(InsiderStore(tmp_path), "KDH", get=get, now=NOW)["deals"]
    assert [d["doc_url"] for d in deals] == ["https://www.hsx.vn/vi/tin-tuc/kdh-bao-cao/2515247", None, None]
    assert len(asked) == 2 and "newsId:11,12" in asked[1]  # only the notices without volume are looked up


def test_a_failing_news_lookup_keeps_the_notices_without_links(tmp_path):
    rows = [{**_row("2026-11-11", None, None, "KDH: report", code="KDH"), "newsId": 11}]

    def get(url):
        if "/v4/news" in url:
            raise OSError("down")
        return json.dumps({"data": rows})
    deals = insider_deals(InsiderStore(tmp_path), "KDH", get=get, now=NOW)["deals"]
    assert len(deals) == 1 and deals[0]["doc_url"] is None


def test_one_trade_in_two_reports_counts_once_in_the_twelve_months_owner_26_11_2026(tmp_path):
    # A major shareholder's own report and its foreign group's report: same day, same kind, same shares
    store = InsiderStore(tmp_path)
    deal = {"source": "HOSE", "url": None, "doc_url": None}
    store.save("KDH", {"symbol": "KDH", "fetched_at": NOW.isoformat(), "source": "vndirect:finfo", "deals": [
        {**deal, "date": "2026-10-09", "kind": "Mua", "shares": 12500000, "title": "Cổ đông lớn"},
        {**deal, "date": "2026-10-09", "kind": "Mua", "shares": 12500000, "title": "Nhóm NĐTNN"},
        {**deal, "date": "2026-10-09", "kind": "Mua", "shares": 100, "title": "Khác số"},
        {**deal, "date": "2026-10-10", "kind": "Mua", "shares": 100, "title": "Khác ngày"}]})
    year = insider_deals(store, "KDH", get=None, now=NOW)["year"]
    assert (year["bought"], year["buy_reports"], year["merged_reports"]) == (12500200, 3, 1)
    assert len(insider_deals(store, "KDH", get=None, now=NOW)["deals"]) == 4  # the table still lists every report


def test_two_people_buying_the_same_number_of_esop_shares_on_one_day_count_twice():
    """Told apart by what each held before (owner, 31/12/2026); a purchase or sale still counts once, as a shareholder's and its group's reports do."""
    from datetime import datetime, timezone

    from investment_agent.market.insider_deals import _year

    def deal(kind, before):
        return {"date": "2026-05-07", "kind": kind, "shares": 15000, "title": "Báo cáo", "tu_van_ban": {"truoc": before}}

    def year(*deals):
        return _year(list(deals), datetime(2026, 12, 31, tzinfo=timezone.utc))
    for kind, total, reports in (("ESOP", "esop", "esop_reports"), ("Thực hiện quyền mua", "rights", "rights_reports"),
                                 ("Bán quyền mua", "rights_sold", "rights_sold_reports")):
        got = year(deal(kind, 275584), deal(kind, 0), deal(kind, 275584))
        assert (got[total], got[reports], got["merged_reports"]) == (30000, 2, 1)
        unknown = year(deal(kind, 275584), deal(kind, None))  # not known to be two people: once, as before
        assert (unknown[total], unknown["merged_reports"]) == (15000, 1)
    sold = year(deal("Bán", 275584), deal("Bán", 900000))
    assert (sold["sold"], sold["merged_reports"]) == (15000, 1)


def test_two_people_named_in_equal_esop_reports_of_one_day_are_two():  # owner, 31/12/2026 (REE 19/08/2026, 30.000 each)
    from datetime import datetime, timezone

    from investment_agent.market.insider_deals import _year

    def deal(name, before=None, kind="ESOP"):
        return {"date": "2026-08-19", "kind": kind, "shares": 30000, "title": f"Báo cáo kết quả giao dịch cổ phiếu ESOP của {name}", "tu_van_ban": {"truoc": before}}

    def tally(*deals):
        y = _year(list(deals), datetime(2026, 12, 31, tzinfo=timezone.utc))
        return y["esop"], y["merged_reports"]
    a, b = "người nội bộ Nguyễn A", "Người nội bộ Trần B"
    assert tally(deal(a), deal(b)) == (60000, 0) and tally(deal(a, 0), deal(b, 0)) == (60000, 0)
    assert tally(deal(a), deal("Người nội bộ  Nguyên A")) == (30000, 1)  # the same name, spaced or marked differently
    assert tally(deal(a), deal(b), deal(a)) == (60000, 1)
    assert tally(deal(a), deal("cán bộ")) == (30000, 1)  # a title that names nobody: not known to be another person
    assert tally(deal(a, 5), deal(a, 9)) == (60000, 0)  # as before: another holding before
    y = _year([deal(a, kind="Mua"), deal(b, kind="Mua")], datetime(2026, 12, 31, tzinfo=timezone.utc))
    assert (y["bought"], y["merged_reports"]) == (30000, 1)  # purchases keep the owner's rule of 26/11/2026
