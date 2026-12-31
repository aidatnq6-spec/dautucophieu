"""Số lượng giao dịch nội bộ đọc từ văn bản HOSE (docs/superpowers/specs/2026-11-26-so-luong-tu-van-ban-hose-design.md)."""

import json
from datetime import datetime, timezone

from investment_agent.market.insider_deals import InsiderStore, insider_deals
from investment_agent.market.insider_docs import (READER, DocStore, fill_from_docs, news_id, parse_report, read_notice,
                                                  sync_insider_docs)

NOW = datetime(2026, 11, 26, 13, tzinfo=timezone.utc)

# What OCR gives for an insider's result report: noisy accents, the English half after a slash, two "after" figures.
INSIDER = """BÁO CÁO KẾT QUÁ GIAO DỊCH CÔ PHIẾU CỦA NGƯỜI NỘI BỘ
- Số lượng, tỷ lệ cổ phiếu mà người nội bộ đang nắm giữ/Xmber of shares held: 2.425.159 cô phiêu/shares, chiêm 0,22%
5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch/Àzznber, ownership percenfage oƒ
| shares held before the transacHion: {before} cô phiều/shares, chiêm 1,84% vôn điều
6. Số lượng cổ phiếu đăng ký mua/Xzber of shares registered to puychase:
- Loại giao dịch đăng ký/7ype oƒ transacftion registered: Mua/Purchase
| - Số lượng cổ phiếu đăng ký giao dịch/ðVu/mber oƒ shares registered for trading: 650.000 cổ
7. Số lượng cổ phiếu đã giao dịch/W/nber oƒ shares being traded:
- Loại giao dịch đã thực hiện/73/5e oƒ 1ranSaction executed: {kind}/Purchase
- Số lượng cổ phiếu đã giao dịch/Xz?ber: of shares íraded: {traded} cổ phiếu/s#:ares
8. Giá trị đã giao dịch (tính theo mệnh giá): 6.500.000.000 đồông/VND 6,500,000,000
9 Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch của người thực hiện giao dịch/Xz/nber,
Ownership perceniage oƒ shares afer the transaction:
{after} cô phiêu/s#ares, chiêm 1,90% vôn điều lệ
Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch của người thực hiện giao dịch và
người có liên quan: 149.825.932 cô phiêu/sbares, chiêm 13,35% vôn điều lệ
11. Phương thức giao dịch/Ä/erhod oƒ itransacfion: {method}
12. Thời gian thực hiện giao dịch/ 7rading íizne: 06/10/2026
"""

# A major shareholder group's report: one fund bought, another sold; the figures checked are the group's totals.
GROUP = """BÁO CÁO VỀ THAY ĐỔI SỞ HỮU CỦA CỔ ĐÔNG LỚN, NHÀ ĐẦU TƯ NẮM GIỮ TỪ 5% TRỞ LÊN CỔ PHIẾU
5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch/Number, ownership
pDercentage of shares owned before the transaction: 19.508.271 cổ phiếu/shares (1,5666%)
se Quỹ A: 13.500.000 (1,0841%)
6. Số lượng cổ phiếu đã mua/bán (làm tỷ lệ sở hữu có thay đổi qua ngưỡng một phần trăm
(1%)/Number of shares bought/sold: {traded} cổ phiếu/shares
se Quỹ A: mua/purchased 2.500.000
se Quỹ B: mua/purchased 1.280.000
se Quỹ C: bán/sold 398.910
7. Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch /Number, ownership
percentage of shares owned after the transaction: {after} cổ phiếu/shares (1,8381%)
8. Số lượng, tỷ lệ cổ phiếu người có liên quan đang nắm giữ: 1.000.000
"""


def insider(before="20.623.635", kind="Mua", traded="650.000", after="21.273.635", method="Khớp lệnh"):
    return INSIDER.format(before=before, kind=kind, traded=traded, after=after, method=method)


def test_an_insider_report_counts_only_when_before_plus_traded_is_after():
    assert parse_report(insider(), "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ A") == {
        "kind": "Mua", "shares": 650000, "before": 20623635, "after": 21273635, "rong": False}
    sold = parse_report(insider(kind="Bán", before="21.273.635", after="20.623.635"), "Báo cáo kết quả giao dịch")
    assert (sold["kind"], sold["shares"]) == ("Bán", 650000)
    # One misread digit and the figures no longer add up: nothing is taken
    assert parse_report(insider(after="21.273.685"), "Báo cáo kết quả") == {"reason": "cộng trừ không khớp"}
    # The figures add up the other way round from the kind the report states
    assert parse_report(insider(kind="Bán"), "Báo cáo kết quả") == {"reason": "chiều không khớp"}
    assert parse_report(insider(traded="sáu trăm"), "Báo cáo kết quả") == {"reason": "thiếu số trước, đã giao dịch hoặc sau"}
    assert parse_report("", "Báo cáo kết quả") == {"reason": "thiếu số trước, đã giao dịch hoặc sau"}


ORGANISATION = """1. Tổ chức thực hiện giao dịch: Quỹ X
5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch: 1.638.114 cổ phiều (0,162%)
6. Số lượng cổ phiếu đăng ký Mua: 500.000 cổ phiếu
7. Số lượng cổ phiếu đã {kind}: 141.000 cổ phiếu
8. Giá trị đã giao dịch (tính theo mệnh giá): 1.410.000.000 đồng
9, Số lượng, tỷ lệ cổ phiều nắm giữ sau khi thực hiện giao dịch: {after} cổ phiếu (0,1738%)
"""


def test_an_organisations_report_states_the_kind_in_the_traded_line():
    assert parse_report(ORGANISATION.format(kind="Mua", after="1.779.114"), "Báo cáo kết quả") == {
        "kind": "Mua", "shares": 141000, "before": 1638114, "after": 1779114, "rong": False}
    # A stock dividend received during the trading window: the holding moved by more than the trade, so nothing is taken
    assert parse_report(ORGANISATION.format(kind="Mua", after="1.949.925"), "Báo cáo kết quả") == {"reason": "cộng trừ không khớp"}
    assert parse_report(ORGANISATION.format(kind="Bán", after="1.779.114"), "Báo cáo kết quả") == {"reason": "chiều không khớp"}


def test_an_unreadable_kind_line_leaves_the_direction_to_the_figures():
    text = insider().replace("Loại giao dịch đã thực hiện/73/5e oƒ 1ranSaction executed: Mua/Purchase", "Loai g1ao d|ch: M ua")
    assert parse_report(text, "Báo cáo kết quả")["kind"] == "Mua"


def test_gifts_are_their_own_kinds_and_a_report_of_nothing_traded_says_so():
    given = insider(kind="Cho/tặng", before="18.825.159", traded="17.700.000", after="1.125.159",
                    method="Chuyên quyền sở hữu chứng khoán do cho/tặng qua Tổng Công ty").replace("Cho/tặng/Purchase", "Cho/tặng")
    assert parse_report(given, "Báo cáo kết quả")["kind"] == "Cho tặng"
    got = insider(kind="Được cho/tặng", before="129.383", traded="17.700.000", after="17.829.383").replace("Được cho/tặng/Purchase", "Được cho/tặng")
    assert parse_report(got, "Báo cáo kết quả")["kind"] == "Nhận tặng"
    # the kind line unreadable, the method still says it was a gift
    unread = given.replace("Loại giao dịch đã thực hiện/73/5e oƒ 1ranSaction executed: Cho/tặng", "")
    assert parse_report(unread, "Báo cáo kết quả")["kind"] == "Cho tặng"
    assert parse_report(ORGANISATION.format(kind="Mua", after="1.638.114").replace("141.000", "0"), "Báo cáo kết quả") == {
        "reason": "không giao dịch cổ phiếu nào"}


def test_negotiated_transfers_are_their_own_kinds():
    # A transfer agreed between two parties and settled through VSDC (owner, 26/11/2026): not a trade on the exchange
    received = insider(kind="Nhận chuyển nhượng", before="6.485.439", traded="198.391", after="6.683.830").replace(
        "Nhận chuyển nhượng/Purchase", "nhận chuyển nhượng/to be transferred")
    assert parse_report(received, "Báo cáo kết quả")["kind"] == "Nhận chuyển nhượng"
    given = insider(kind="Chuyển nhượng", before="6.683.830", traded="198.391", after="6.485.439").replace(
        "Chuyển nhượng/Purchase", "chuyển nhượng/transfer")
    assert parse_report(given, "Báo cáo kết quả")["kind"] == "Chuyển nhượng"
    # the stated kind and the figures disagree: nothing is taken
    assert parse_report(received.replace("6.683.830", "6.287.048"), "Báo cáo") == {"reason": "chiều không khớp"}


def test_esop_is_its_own_kind():
    via_title = parse_report(insider(), "Báo cáo kết quả giao dịch cổ phiếu ESOP của Người nội bộ A")
    via_method = parse_report(insider(method="Mua trực tiếp từ tổ chức phát hành/Pzrchase directiy ƒrom the iSsuer"), "Báo cáo kết quả")
    assert via_title["kind"] == via_method["kind"] == "ESOP" and via_title["shares"] == 650000


def test_a_group_report_gives_the_groups_net_change():
    assert parse_report(GROUP.format(traded="3.381.090", after="22.889.361"), "Báo cáo về thay đổi sở hữu của nhóm cổ đông lớn") == {
        "kind": "Mua", "shares": 3381090, "before": 19508271, "after": 22889361, "rong": True}
    down = parse_report(GROUP.format(traded="1.000.000", after="18.508.271"), "Báo cáo về thay đổi sở hữu")
    assert (down["kind"], down["shares"]) == ("Bán", 1000000)
    assert parse_report(GROUP.format(traded="3.381.090", after="22.889.351"), "Báo cáo") == {"reason": "cộng trừ không khớp"}


# The long form (Phụ lục XV) as OCR gives it: labels broken across lines, the covered-warrant lines left empty, the English half
# with commas.
LONG = """*: mục này chỉ dành cho trường hợp sau khi đăng ký giao dịch, đối tượng đăng ký không
còn là người nội bộ
5. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm nắm giữ trước khi {thuc}
hiện giao dịch/ number, ownership percentage oƒ shares/fund certificates/covered warrants
held before the transaction: {before} cổ phần, chiếm tỷ lệ 2,86% vốn điều lệ/ 14,644,221
shares, accounting for 2.86% oƒ charter capital
Số lượng, tỷ lệ chứng khoán cơ sở (nếu tại mục 3) nắm giữ trước khi thực hiện chứng
quyền có bảo đảm (đối với chứng quyền có bảo đảm)/number oƒ underlying securities:
7. Số lượng cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm đã giao dịch (mua /bán/
cho/được cho/tặng/được tặng/thừa kế/chuyển nhượng/nhận chuyển nhượng/hoán đổi)/number
oƒ shares/fund certificates/covered warrants being traded (purchase/sell/present)-
- Loại giao dịch đã thực hiện/type oƒ transaction executed: Bán/Sell
- Số lượng cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm đã giao dịch/ number oƒ
shares/fund certificates/covered warrants traded: {traded} cổ phần/ 2,940,000 shares
8. Giá trị đã giao dịch (tính theo mệnh giá)/the value oƒ executed transaction: 29.400.000.000 đồng
9, Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm nắm giữ sau khi thực
hiện giao dịch của người thực hiện giao dịch/number, ownership percentage oƒ shares/fund
certificates/covered warrants after the transaction held by the person executing the transaction:
{after} cổ phần, chiếm tỷ lệ 2,29% vốn điều lệ/ 11,704,221 shares, accounting for
10. Số lượng, tỷ lệ chứng khoán cơ sở dự kiến nắm giữ sau khi thực hiện chứng quyền có bảo
đảm/number of underlying securities held after trading the covered warrants:
11. Phương thức giao dịch/ method oƒ transaction: Khớp lệnh
"""


def test_the_long_form_with_labels_broken_across_lines_is_read():
    text = LONG.format(thuc="thực", before="14.644.221", traded="2.940.000", after="11.704.221")
    assert parse_report(text, "BC giao dịch cp (Phụ lục XV)") == {
        "kind": "Bán", "shares": 2940000, "before": 14644221, "after": 11704221, "rong": False}
    # OCR reads "thực hiện" as "thực biện", and prints thousands with commas
    misread = LONG.format(thuc="thực", before="564,696", traded="350,000", after="214,696").replace("thực\nhiện", "thực\nbiện")
    assert parse_report(misread, "Báo cáo kết quả")["shares"] == 350000
    # a percentage with a comma is never a share count
    percent = LONG.format(thuc="thực", before="564,696%", traded="350,000", after="214,696").replace("14,644,221\nshares", "").replace("11,704,221 shares", "")
    assert "kind" not in parse_report(percent, "Báo cáo")
    wrong = LONG.format(thuc="thực", before="14.644.221", traded="2.940.000", after="11.704.231")
    assert parse_report(wrong, "Báo cáo")["after"] == 11704221  # the English half prints the figure that adds up (28/12/2026)
    assert parse_report(wrong.replace("11,704,221", "11,704,231"), "Báo cáo") == {"reason": "cộng trừ không khớp"}
    # The executor's own "after" left blank: the next line's total with related persons is not taken in its place
    blank = (LONG.format(thuc="thực", before="564.696", traded="350.000", after="")
             .replace(" cổ phần, chiếm tỷ lệ 2,29% vốn điều lệ/ 11,704,221 shares, accounting for", "")
             .replace("10. Số lượng, tỷ lệ chứng khoán", "Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch của người thực hiện "
                      "giao dịch và người có liên quan: 214.696 cổ phiếu\n10. Số lượng, tỷ lệ chứng khoán"))
    assert parse_report(blank, "Báo cáo") == {"reason": "thiếu số trước, đã giao dịch hoặc sau"}


def test_news_id_only_from_hose_notice_links():
    assert news_id("https://www.hsx.vn/vi/tin-tuc/kdh-bao-cao-ket-qua/2502523") == "2502523"
    assert news_id("https://hnx.vn/vi-vn/tin/1234567") is None
    assert news_id(None) is None


MEDIA = {"data": {"list": [
    {"fileName": "a sign.pdf", "fileType": ".pdf", "filePath": "~/Uploads/UploadDocuments/2502523/a sign.pdf"},
    {"fileName": "b sign.pdf", "fileType": ".pdf", "filePath": "~/Uploads/UploadDocuments/2502523/b sign.pdf"}]}, "success": True}


def _reader(texts, calls):
    def get_json(url):
        calls.append(url)
        return MEDIA

    def get_bytes(url):
        calls.append(url)
        return url.encode()

    def pdf_text(data):
        return [texts[data.decode().rsplit("/", 1)[1]]]
    return get_json, get_bytes, pdf_text


def test_a_notice_with_one_file_per_person_sums_them_and_needs_every_file():
    calls = []
    get_json, get_bytes, pdf_text = _reader({"a%20sign.pdf": insider(), "b%20sign.pdf": insider(before="không rõ", traded="100.000", after="100.000")}, calls)
    rec = read_notice("2502523", "Báo cáo kết quả giao dịch cổ phiếu ESOP", get_json=get_json, get_bytes=get_bytes, pdf_text=pdf_text,
                      sleep=lambda s: None, now=NOW)
    assert calls[0] == "https://api.hsx.vn/m/api/v1/1/mediafiles/1/2502523?pageIndex=1&pageSize=100&year=0"
    assert calls[1] == "https://staticfile.hsx.vn/Uploads/UploadDocuments/2502523/a%20sign.pdf"
    # The second file's "before" is unreadable (the registered 650.000 two lines down is another item); the notice stays without a volume
    assert rec["result"] is None and rec["reason"] == "b sign.pdf: thiếu số trước, đã giao dịch hoặc sau"
    # Holding nothing before (a first ESOP grant) is a plain 0
    get_json, get_bytes, pdf_text = _reader({"a%20sign.pdf": insider(), "b%20sign.pdf": insider(before="0", traded="100.000", after="100.000")}, [])
    rec = read_notice("2502523", "Báo cáo kết quả giao dịch cổ phiếu ESOP", get_json=get_json, get_bytes=get_bytes, pdf_text=pdf_text,
                      sleep=lambda s: None, now=NOW)
    assert rec["result"] == {"kind": "ESOP", "shares": 750000, "files": 2, "rong": False, "before": None, "after": None}
    assert rec["reason"] is None and rec["read_at"] == NOW.isoformat()


def test_a_notice_without_files_is_kept_without_a_volume():
    def none(url):
        return {"data": {"list": []}, "success": True}
    rec = read_notice("1", "Báo cáo", get_json=none, get_bytes=None, pdf_text=None, sleep=lambda s: None, now=NOW)
    assert rec["result"] is None and rec["reason"] == "không có tệp đính kèm"


def _mixed(third=None):
    texts = {"a.pdf": insider(), "b.pdf": insider(kind="Bán", before="900.000", traded="400.000", after="500.000"), "c.pdf": third}
    files = [{"fileType": ".pdf", "fileName": n, "filePath": f"~/{n}"} for n, t in texts.items() if t]
    return read_notice("2502523", "Báo cáo kết quả", get_json=lambda u: {"data": {"list": files}}, get_bytes=lambda u: u.encode(),
                       pdf_text=lambda b: [texts[b.decode().rsplit("/", 1)[1]]], sleep=lambda s: None, now=NOW)


def test_a_notice_of_buyers_and_sellers_is_kept_as_one_part_per_kind():  # owner, 28/12/2026
    bought = {"kind": "Mua", "shares": 650000, "files": 1, "rong": False, "before": 20623635, "after": 21273635}
    sold = {"kind": "Bán", "shares": 400000, "files": 1, "rong": False, "before": 900000, "after": 500000}
    rec = _mixed()
    assert rec["result"] == {"parts": [bought, sold]} and rec["reason"] is None
    more = _mixed(insider(before="0", traded="100.000", after="100.000"))["result"]["parts"]
    assert more == [{**bought, "shares": 750000, "files": 2, "before": None, "after": None}, sold]
    bad = _mixed(insider(after="1.000"))  # one file that does not add up: nothing is taken, the others neither
    assert bad["result"] is None and bad["reason"] == "c.pdf: cộng trừ không khớp"


def test_a_mixed_notice_becomes_a_line_for_each_kind(tmp_path):
    docs, store = DocStore(tmp_path), InsiderStore(tmp_path)
    docs.save("101", {**_mixed(), "news_id": "101"})
    mixed, stated = _deal("2026-11-20", "Người A mua, người B bán", DOC.format(101)), _deal("2026-11-19", "VNDirect ghi bán", DOC.format(101), kind="Bán")
    out = fill_from_docs([mixed, stated], docs)
    assert [(d["kind"], d["shares"], d["title"]) for d in out] == [("Mua", 650000, mixed["title"]), ("Bán", 400000, mixed["title"]), ("Bán", None, stated["title"])]
    assert out[1]["tu_van_ban"] == {"truoc": 900000, "sau": 500000, "so_tep": 1, "rong": False, "doc_luc": NOW.isoformat(), "tach": True}
    store.save("KDH", {"symbol": "KDH", "fetched_at": NOW.isoformat(), "deals": [mixed], "source": "vndirect:finfo"})
    year = insider_deals(store, "KDH", get=None, now=NOW)["year"]
    assert (year["bought"], year["buy_reports"], year["sold"], year["sell_reports"], year["without_volume"]) == (650000, 1, 400000, 1, 0)


def test_a_notice_refused_for_mixed_kinds_is_read_again():
    from investment_agent.market.insider_docs import _due
    assert _due({"reader": READER, "result": None, "reason": "các tệp khác loại"}) and not _due({**_mixed()})


def test_one_file_keeps_before_and_after():
    get_json, get_bytes, pdf_text = _reader({"a%20sign.pdf": insider()}, [])

    def one(url):
        return {"data": {"list": MEDIA["data"]["list"][:1]}}
    rec = read_notice("2502523", "Báo cáo", get_json=one, get_bytes=get_bytes, pdf_text=pdf_text, sleep=lambda s: None, now=NOW)
    assert rec["result"] == {"kind": "Mua", "shares": 650000, "files": 1, "rong": False, "before": 20623635, "after": 21273635}


def _deal(date, title, doc, kind=None, shares=None):
    return {"date": date, "kind": kind, "shares": shares, "source": "HOSE", "title": title, "url": None, "doc_url": doc}


DOC = "https://www.hsx.vn/vi/tin-tuc/x/{}"


def test_sync_reads_reports_of_watched_tickers_newest_first_once_and_retries_failures(tmp_path):
    store = InsiderStore(tmp_path)
    store.save("KDH", {"symbol": "KDH", "fetched_at": NOW.isoformat(), "deals": [
        _deal("2026-10-01", "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ A", DOC.format(101)),
        _deal("2026-11-01", "Báo cáo về thay đổi sở hữu của nhóm cổ đông lớn", DOC.format(102)),
        _deal("2026-11-02", "Thông báo giao dịch cổ phiếu của người nội bộ A", DOC.format(103)),  # an intention: not read
        _deal("2026-11-03", "Báo cáo kết quả có số VNDirect", DOC.format(104), kind="Mua", shares=5),  # VNDirect has it
        _deal("2026-09-01", "Báo cáo kết quả giao dịch của người nội bộ B", "https://hnx.vn/tin/105"),  # not HOSE
        _deal("2026-08-01", "Báo cáo kết quả cũ", DOC.format(106))]})
    store.save("ACB", {"symbol": "ACB", "fetched_at": NOW.isoformat(), "deals": [_deal("2026-11-20", "Báo cáo kết quả", DOC.format(201))]})
    docs = DocStore(tmp_path)
    docs.save("106", {"news_id": "106", "result": None, "reason": "cộng trừ không khớp", "reader": READER})
    asked = []

    def read(nid, title, **kw):
        asked.append(nid)
        if nid == "101":
            raise OSError("timeout")
        return {"news_id": nid, "title": title, "result": {"kind": "Mua", "shares": 1000, "files": 1, "rong": False,
                                                           "before": 1000, "after": 2000}, "reason": None, "read_at": NOW.isoformat(),
                "reader": READER}
    out = sync_insider_docs(tmp_path, ["KDH"], read=read, limit=30)
    assert asked == ["102", "101"]  # ACB is not watched; 103 is an intention, 104 has VNDirect's figures, 105 is HNX, 106 was read
    assert out == {"read": 1, "accepted": 1, "rejected": 0, "errors": 1, "left": 0}
    assert docs.read("102")["result"]["shares"] == 1000 and docs.read("101") is None  # a failed fetch is tried again next time
    assert sync_insider_docs(tmp_path, ["KDH"], read=read, limit=0) == {"read": 0, "accepted": 0, "rejected": 0, "errors": 0, "left": 1}


def test_a_newer_reader_reads_every_older_reading_again_once(tmp_path):
    InsiderStore(tmp_path).save("KDH", {"symbol": "KDH", "fetched_at": NOW.isoformat(), "deals": [
        _deal("2026-11-05", "Báo cáo kết quả A", DOC.format(301)), _deal("2026-11-04", "Báo cáo kết quả B", DOC.format(302)),
        _deal("2026-11-03", "Báo cáo kết quả C", DOC.format(303))]})
    docs = DocStore(tmp_path)
    docs.save("301", {"news_id": "301", "result": None, "reason": "thiếu số trước, đã giao dịch hoặc sau"})  # an older reader's
    docs.save("302", {"news_id": "302", "result": {"kind": "Mua", "shares": 5, "files": 1, "rong": False, "before": 1, "after": 6},
                      "reason": None})  # taken, but an older reader may have taken a transfer for a purchase
    docs.save("303", {"news_id": "303", "result": None, "reason": "cộng trừ không khớp", "reader": READER})
    asked = []

    def read(nid, title, **kw):
        asked.append(nid)
        return {"news_id": nid, "result": None, "reason": "thiếu số trước, đã giao dịch hoặc sau", "reader": READER}
    assert sync_insider_docs(tmp_path, ["KDH"], read=read)["read"] == 2
    assert asked == ["301", "302"] and sync_insider_docs(tmp_path, ["KDH"], read=read)["read"] == 0
    assert read_notice("9", "t", get_json=lambda u: {"data": {"list": []}}, get_bytes=None, pdf_text=None, sleep=None,
                       now=NOW)["reader"] == READER


def test_readings_fill_only_what_vndirect_lacks_and_esop_is_tallied_apart(tmp_path):
    docs = DocStore(tmp_path)
    docs.save("101", {"news_id": "101", "read_at": NOW.isoformat(), "reason": None,
                      "result": {"kind": "ESOP", "shares": 650000, "files": 4, "rong": False, "before": None, "after": None}})
    docs.save("102", {"news_id": "102", "read_at": NOW.isoformat(), "reason": None,
                      "result": {"kind": "Bán", "shares": 3000, "files": 1, "rong": True, "before": 10000, "after": 7000}})
    docs.save("103", {"news_id": "103", "read_at": NOW.isoformat(), "reason": None,
                      "result": {"kind": "Bán", "shares": 9, "files": 1, "rong": False, "before": 18, "after": 9}})
    docs.save("104", {"news_id": "104", "read_at": NOW.isoformat(), "reason": "cộng trừ không khớp", "result": None})
    deals = [_deal("2026-10-01", "ESOP", DOC.format(101)), _deal("2026-11-01", "Nhóm", DOC.format(102)),
             _deal("2026-11-02", "VNDirect nói mua", DOC.format(103), kind="Mua"), _deal("2026-11-03", "Không khớp", DOC.format(104)),
             _deal("2026-11-04", "Đủ số", DOC.format(102), kind="Mua", shares=7)]
    out = fill_from_docs(deals, docs)
    assert (out[0]["kind"], out[0]["shares"]) == ("ESOP", 650000)
    assert out[0]["tu_van_ban"] == {"truoc": None, "sau": None, "so_tep": 4, "rong": False, "doc_luc": NOW.isoformat()}
    assert (out[1]["kind"], out[1]["shares"], out[1]["tu_van_ban"]["rong"]) == ("Bán", 3000, True)
    assert out[2] == deals[2]  # VNDirect's kind is never overruled
    assert out[3] == deals[3] and out[4] == deals[4]

    store = InsiderStore(tmp_path)
    store.save("KDH", {"symbol": "KDH", "fetched_at": NOW.isoformat(), "deals": deals, "source": "vndirect:finfo"})
    view = insider_deals(store, "KDH", get=None, now=NOW)
    assert view["year"] == {"since": "2025-11-26", "bought": 7, "buy_reports": 1, "sold": 3000, "sell_reports": 1,
                            "esop": 650000, "esop_reports": 1, "rights": 0, "rights_reports": 0, "rights_sold": 0, "rights_sold_reports": 0, "buyback": 0, "buyback_reports": 0, "gift_reports": 0, "transfer_reports": 0, "merged_reports": 0,
                            "untraded_reports": 0, "without_volume": 2}
    assert json.loads((tmp_path / "insider" / "KDH.json").read_text(encoding="utf-8"))["deals"] == deals  # stored as VNDirect gave it


def test_gifts_are_counted_apart_from_buying_and_selling(tmp_path):
    docs = DocStore(tmp_path)
    for nid, kind in (("301", "Cho tặng"), ("302", "Nhận tặng"), ("303", "Nhận chuyển nhượng"), ("304", "Chuyển nhượng")):
        docs.save(nid, {"news_id": nid, "read_at": "r", "reason": None,
                        "result": {"kind": kind, "shares": 17700000, "files": 1, "rong": False, "before": 1, "after": 2}})
    store = InsiderStore(tmp_path)
    store.save("KDH", {"symbol": "KDH", "fetched_at": NOW.isoformat(), "source": "vndirect:finfo",
                       "deals": [_deal("2026-11-20", "Cho", DOC.format(301)), _deal("2026-11-20", "Nhận", DOC.format(302)),
                                 _deal("2026-11-21", "Nhận CN", DOC.format(303)), _deal("2026-11-21", "CN", DOC.format(304))]})
    year = insider_deals(store, "KDH", get=None, now=NOW)["year"]
    assert (year["bought"], year["sold"], year["gift_reports"], year["transfer_reports"], year["without_volume"]) == (0, 0, 2, 2, 0)


# A foreign investor group's report: a table per member, then the group's total row (before, after, traded).
TABLE = """5. Thông tin chỉ tiết về tình hình giao dịch chứng khoán của các thành viên trong nhóm
2| Longwoods
gw cu 22.000.000 | 1,7666 | 23.000.000. | 1,8469 | 1.000.000
Tổng cả nhóm nhà đầu tư nước ngoài có liên quan/Total
. „ ố . S {before} | 7,9739 | {after} | 8,0542 | {traded}
group of affiliated foreign Investors
6. Ngày thay đổi tỷ lệ sở hữu của cả nhóm
"""


def test_a_foreign_groups_table_is_read_from_its_total_row():
    assert parse_report(TABLE.format(before="99.298.874", after="100.298.874", traded="1.000.000"), "Báo cáo về sở hữu của nhóm NĐTNN") == {
        "kind": "Mua", "shares": 1000000, "before": 99298874, "after": 100298874, "rong": True}
    # a decrease is printed in brackets; the total on the same line as its label, percentages with a dot
    one_line = "Tổng cả nhóm đầu tư nước ngoài có liên quan/ 62.902.841 5,0512% | 62.192.841 4.9942% (710.000)\nTotal group\n"
    assert parse_report(one_line, "Báo cáo")["kind"] == "Bán" and parse_report(one_line, "Báo cáo")["shares"] == 710000
    assert parse_report(TABLE.format(before="99.298.874", after="100.298.874", traded="1.000.001"), "Báo cáo") == {"reason": "cộng trừ không khớp"}
    # an empty total row
    assert parse_report("Tổng cả nhóm đâu tư nước ngoài có liên quan/\nTotal group oƒ affliated foreign investors\nGhi chú/Notes:\n", "Báo cáo") == {
        "reason": "thiếu số trước, đã giao dịch hoặc sau"}


def test_a_total_row_printed_without_thousands_separators_is_read():
    # As some foreign groups print it (a text layer, not a scan): plain integers, a decrease with a minus sign
    row = "Tổng cả nhóm nhà đầu tư nước ngoài có liên quan/total\ngroup of affiliated foreign investors 30818296 6.02% 25357796 4.95% -5460500\n"
    assert parse_report(row, "Báo cáo về sở hữu") == {"kind": "Bán", "shares": 5460500, "before": 30818296, "after": 25357796, "rong": True}
    assert parse_report(row.replace("-5460500", "-5460501"), "Báo cáo") == {"reason": "cộng trừ không khớp"}


def test_ocr_misreading_giu_and_gifts_stated_as_tang_are_read():
    # "nắm giữ" read as "nam g1u"
    misread = insider().replace("nắm giữ trước", "nam g1u trước").replace("nắm giữ sau khi thực hiện giao dịch của người thực hiện giao dịch/",
                                                                         "nam g1u sau khi thực hiện giao dịch của người thực hiện giao dịch/")
    assert parse_report(misread, "Báo cáo")["shares"] == 650000
    # "Được tặng" / "Tặng" as the kind, and the traded line without "đã"
    received = (insider(kind="Được tặng", before="30.000", traded="80.000", after="110.000").replace("Được tặng/Purchase", "được tặng/ be donated")
                .replace("- Số lượng cổ phiếu đã giao dịch/Xz?ber", "- Số lượng cổ phiếu giao dịch/Xz?ber"))
    assert parse_report(received, "Báo cáo") == {"kind": "Nhận tặng", "shares": 80000, "before": 30000, "after": 110000, "rong": False}
    given = insider(kind="Tặng", before="153.425.288", traded="50.000", after="153.375.288").replace("Tặng/Purchase", "tặng/donate")
    assert parse_report(given, "Báo cáo")["kind"] == "Cho tặng"


def test_reports_on_rights_are_read_and_the_companys_own_buybacks_are_not(tmp_path):
    InsiderStore(tmp_path).save("KDH", {"symbol": "KDH", "fetched_at": NOW.isoformat(), "deals": [
        _deal("2026-11-05", "Báo cáo kết quả giao dịch quyền mua cổ phiếu của người nội bộ A", DOC.format(401)),
        _deal("2026-11-04", "Báo cáo kết quả giao dịch mua lại cổ phiếu quỹ", DOC.format(402)),
        _deal("2026-11-03", "Báo cáo kết quả giao dịch mua lại cổ phiếu ESOP", DOC.format(403)),
        _deal("2026-11-02", "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ B", DOC.format(404))]})
    asked = []

    def read(nid, title, **kw):
        asked.append(nid)
        return {"news_id": nid, "result": None, "reason": "x", "reader": READER}
    sync_insider_docs(tmp_path, ["KDH"], read=read)
    assert asked == ["401", "404"]  # the company buying back its own shares is not an insider share trade; rights are (owner, 31/12/2026)


# What the 20/12/2026 run left unread though the reports' own figures add up (Đọc lại văn bản nội bộ, 21/12/2026).
SMALL_BEFORE = """5. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm nắm giữ trước khi thực hiện
giao dịch/ a/nber, ovpnership percenlage oƒ shares held before the iransacfion: {before} cổ phiếu, tỷ lệ 0,00%/ {before} shares
7. Số lượng cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm đã giao dịch (mua /bán/ cho/được
cho/tặng)/wvumber oƒ shares being iraded (purchase/sell).
- Loại giao dịch đã thực hiện (mua/ bán/ cho/ được cho)/type gogƒ iransachom execufed: mua/ purcharse
- Số lượng cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm đã giao dịch/ nuyber oƒ
shares traded: 257.000 cổ phiếu/ 257,000 shares
9, Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm nắm giữ sau khi thực hiện
giao dịch của người thực hiện giao dịch/number, owrnership percenlage of shares held by the person executing the iransacfion:
{after} cổ phiếu, tỷ lệ 0,03%/ 257, j07 shares, accounting for 0.037
"""


def test_a_holding_under_a_thousand_shares_is_a_count_only_with_its_unit():
    assert parse_report(SMALL_BEFORE.format(before="107", after="257.107"), "Báo cáo kết quả giao dịch cổ phiếu ESOP") == {
        "kind": "ESOP", "shares": 257000, "before": 107, "after": 257107, "rong": False}
    # An item number or a bare figure without "cổ phiếu" after it is still no count
    assert parse_report(SMALL_BEFORE.format(before="107", after="257.107").replace("107 cổ phiếu, tỷ lệ 0,00%", "107, tỷ lệ 0,00%"),
                        "Báo cáo kết quả") == {"reason": "thiếu số trước, đã giao dịch hoặc sau"}


def test_a_zero_inside_a_misread_word_is_not_a_count():
    text = insider(kind="Bán", before="627.914", traded="438.171", after="189.743").replace(
        "Ownership perceniage oƒ shares afer the transaction:", "o0wnership perceniage oƒ shares afer the transaction:")
    assert parse_report(text, "Báo cáo kết quả")["after"] == 189743


ORGANISATION_SLASH = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch/Number, ownership percentage of shares
held before the transaction: 36.452.857 cp (9,47%)
6. Số lượng cổ phiếu đăng ký bán/Number of shares registered to sell: 3.000.000 cổ phiếu
7. Số lượng cổ phiếu đã bán/Number of shares traded: 3.000.000 cổ phiếu
8. Giá trị đã giao dịch (tính theo mệnh giá)/The value of executed transaction: 30.000.000.000 đồng
9, Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch/Number, ownership percentage of shares
held by the person executing the transaction: 33.452.857 cp ® 69%) ¬
"""

NO_TRADED_WORD = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch/ xwuznber, owonership
percenlage oƒ shares held before the transaction: 0 cổ phiếu (0%)/ 0 shares (0%)
7. Số lượng cổ phiếu đã giao dịch/ vumber oƒ shares being traded:
- Loại giao dịch đã thực hiện/ 7ype oƒ transaction executed: Mua/lpurchase
- Số lượng cổ phiếu/ wvumber oƒ shares traded: 710.000 cổ phiếu (0,0142%)/ 770,000
shares (0.01425%)
8. Giá trị đã giao dịch (tính theo mệnh giá)/ tne valze oƒ executed iransaction: 7.100.000.000 VND
9, Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch của người thực hiện giao dịch/
number, ownership percentage oƒ shares aƒfler the transaction: 710.000 cổ phiếu (0,0142%)/ 710,000 shares (0.0142%)
"""


def test_the_traded_line_in_other_words_of_the_form():
    assert parse_report(ORGANISATION_SLASH, "Báo cáo kết quả") == {
        "kind": "Bán", "shares": 3000000, "before": 36452857, "after": 33452857, "rong": False}
    assert parse_report(NO_TRADED_WORD, "Báo cáo kết quả") == {
        "kind": "Mua", "shares": 710000, "before": 0, "after": 710000, "rong": False}
    # The group label "đã mua/bán" is still a group's, not an organisation's stated kind
    assert parse_report(GROUP.format(traded="3.381.090", after="22.889.361"), "Báo cáo")["rong"] is True


def test_noise_ocr_leaves_at_the_margin_does_not_break_a_label():
    text = insider(kind="Chuyển nhượng", before="451.293.232", traded="65.650.000", after="385.643.232").replace(
        "trước khi thực hiện giao dịch/", "trước khi thực hiện ic(\ngiao dịch/")
    assert parse_report(text, "Báo cáo kết quả") == {
        "kind": "Chuyển nhượng", "shares": 65650000, "before": 451293232, "after": 385643232, "rong": False}


CONTRIBUTION = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch: {before} cổ phiếu, chiếm
tỷ lệ 11.59% vốn điều lệ
6. Số lượng cổ phiếu đăng ký giao dịch:
- Loại giao dịch đăng ký: {kind} quyền sở hữu cổ phiếu do ông A góp thêm vốn bằng cổ phiếu vào công ty B
7. Số lượng cổ phiếu đã giao dịch:
- Loại giao dịch đã thực hiện: {kind} quyền sở hữu cổ phiếu do ông A
góp thêm vốn bằng cổ phiếu vào công ty B
- Số lượng cổ phiếu đã {kind_lower} quyền sở hữu: 60.017.806 cổ phiếu, chiếm tỷ lệ 1,55% vốn điều lệ.
8. Giá trị đã giao dịch (tính theo mệnh giá): 600.178.060.000 VND
9, Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện {after_label} của người thực hiện
giao dịch: {after} cổ phiếu, chiếm tỷ lệ 10,04% vốn điều lệ.
"""


def test_shares_put_into_another_company_as_capital_are_a_transfer():
    given = CONTRIBUTION.format(before="449.939.195", kind="Chuyển", kind_lower="chuyển", after_label="chuyển quyền sở hữu",
                                after="389.921.389")
    assert parse_report(given, "Báo cáo kết quả") == {
        "kind": "Chuyển nhượng", "shares": 60017806, "before": 449939195, "after": 389921389, "rong": False}
    taken = CONTRIBUTION.format(before="105.688.597", kind="Nhận chuyển", kind_lower="nhận chuyển", after_label="giao dịch",
                                after="165.706.403")
    assert parse_report(taken, "Báo cáo kết quả") == {
        "kind": "Nhận chuyển nhượng", "shares": 60017806, "before": 105688597, "after": 165706403, "rong": False}


def test_the_stated_kind_after_a_label_broken_across_lines_and_giu_without_its_i():
    text = insider(kind="X", before="451.293.232", traded="65.650.000", after="385.643.232").replace(
        "- Loại giao dịch đã thực hiện/73/5e oƒ 1ranSaction executed: X/Purchase",
        "- Loại giao dịch đã thực hiện (mua/ bán/ cho/ được cho/ tặng/ được tặng/ thừa kế/ chuyển nhượng/\n"
        "nhận chuyển nhượng/ hoán đổi)/type of transaclion executed (to purchase/seli/present/be\n"
        "presented/donate/be donated/inher it/transfer/be transferred/swap): chuyển nhượng").replace(
        "nắm giữ trước khi", "nắm gữ trước khi")
    assert parse_report(text, "Báo cáo kết quả") == {
        "kind": "Chuyển nhượng", "shares": 65650000, "before": 451293232, "after": 385643232, "rong": False}


# The long form (Phụ lục XV) as OCR gives it, both languages; names and figures are made up.
BILINGUAL = """5. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm nắm giữ trước khi {vn_before}
dịch/number, ownership percentage oƒ shares/fund certificates/covered warrants held before the
{en_before}: {before}
6. Số lượng cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm đăng ký giao dịch/number oƒ shares/fund
certificates/covered warrants registered for trading: 900.000 cổ phiếu/ 900,000 shares
7. Số lượng cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm đã giao dịch
- Loại giao dịch đã thực hiện (mua/ bán/ cho)/type oƒ transaction executed (to purchase/sell/present): {kind}
- Số lượng cổ phiếu/chứng chỉ _ quỹ/chứng quyền có bảo đảm đã giao dịch/number oƒ shares/fund
certificates/covered warrants iraded: {traded}
8. Giá trị đã giao dịch (tính theo mệnh giá): 5.000.000.000 đồng
9. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm nắm giữ sau khi thực hiện.
giao dịch của người thực hiện giao dịch/number, ownership percentage of shares/fund certificates/covered
warranis afier the iransaction held by the person executing the iransaction: {after}
Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm nắm giữ sau khi thực hiện giao dịch của người
thực hiện giao dịch và người có liên quan/number, ownership percentage of shares afler the transaction oƒ the
executor and affiliated person: 94.145.095 cổ phiếu/shares
"""
RESULT = "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ A"


def bilingual(before="2.276.659 cp/shares", traded="500.000 cổ phiếu/shares", after="2.776.659 cổ phiếu/shares", kind="mua/purchase",
              vn_before="thực hiện giao", en_before="transaction"):
    return BILINGUAL.format(before=before, traded=traded, after=after, kind=kind, vn_before=vn_before, en_before=en_before)


BOUGHT = {"kind": "Mua", "shares": 500000, "before": 2276659, "after": 2776659, "rong": False}


def test_a_label_ocr_broke_is_found_by_its_english_half():
    assert parse_report(bilingual(), RESULT) == BOUGHT  # "chỉ _ quỹ", "thực hiện.\ngiao dịch"
    assert parse_report(bilingual(vn_before="thirc hin giao", en_before="ircinsaclion"), RESULT) == BOUGHT


def test_a_count_ocr_split_or_misread_is_taken_only_when_the_figures_add_up():
    for figures in ({"before": "2 276 659 cổ phiếu"}, {"after": "2.776 .659 cổ phiếu"}, {"before": "2.276.859 cổ phiếu/ 2,276,659 shares"},
                    {"traded": "500.00] cp/shares", "after": "2.776.660 cổ phiếu"}):
        got = parse_report(bilingual(**figures), RESULT)
        assert got.get("kind") == "Mua" and got["after"] - got["before"] == got["shares"], figures
    assert parse_report(bilingual(after="2.776.859 cổ phiếu/ 2,776,859 shares"), RESULT) == {"reason": "cộng trừ không khớp"}


def test_two_sets_of_figures_that_both_add_up_are_not_chosen_between():
    text = bilingual(before="1.276.659 cổ phiếu/ 7,276,659 shares", after="1.776.659 cổ phiếu/ 7,776,659 shares", traded="500.00O/ 500,000 shares")
    assert parse_report(text, RESULT) == {"reason": "nhiều bộ số cùng khớp"}


def test_the_registered_count_is_never_taken_for_the_traded_one():
    assert parse_report(bilingual(traded="", after="3.176.659 cổ phiếu/shares"), RESULT) == {"reason": "thiếu số trước, đã giao dịch hoặc sau"}


def test_figures_found_the_second_way_need_a_kind_that_can_be_read_and_agrees():
    assert parse_report(bilingual(kind="…"), RESULT) == {"reason": "không đọc được loại giao dịch"}
    assert parse_report(bilingual(kind="bán/sell"), RESULT) == {"reason": "chiều không khớp"}
    assert parse_report(bilingual(kind="b.n/sell", after="1.776.659 cổ phiếu/shares"), RESULT)["kind"] == "Bán"
    assert parse_report(bilingual(kind="được tặng/be presented"), RESULT)["kind"] == "Nhận tặng"
    dash = bilingual(kind="?").replace("(to purchase/sell/present): ?", "- (to purchase/sell/be transferred/swap)-\nmua/ buy")
    assert parse_report(dash, RESULT)["kind"] == "Mua"  # the colon read as a dash
    assert parse_report(bilingual(), "Báo cáo kết quả giao dịch cổ phiếu ESOP của người nội bộ A")["kind"] == "ESOP"


def test_the_total_with_related_persons_is_never_the_holding():
    # the person's own "before" is unreadable; the group's 10 before and 10,5 million after add up with the same traded count
    text = bilingual(before="?", after="?").replace("94.145.095", "10.500.000").replace("6. Số lượng", """Tổng số lượng cổ phiếu người thực hiện và người
có liên quan nắm giữ trước khi thực hiện giao dịch/total number of shares held by the person and related persons before the transaction: 10.000.000 cổ phiếu
6. Số lượng""")
    assert parse_report(text, RESULT) == {"reason": "thiếu số trước, đã giao dịch hoặc sau"}


def test_a_label_joined_or_cut_short_is_read():
    text = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch: 8.234.495 cổ phiếu, 1,32%.
7. Số lượng cổ phiếu đã giao dịch (mua/bán):
- Loại giao dịch đã thực hiện (mua/bán): Mua
- Sốlượng cổ phiếu đã giao dịch: 10.000 cổ phiếu.
9. Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao: 8.244.495 cổ phiếu, 1,32%.
"""
    assert parse_report(text, RESULT) == {"kind": "Mua", "shares": 10000, "before": 8234495, "after": 8244495, "rong": False}


def test_nothing_traded_with_the_same_holding_says_so_in_the_long_form():
    text = bilingual(traded="0", after="2.276.659 cổ phiếu/shares")
    assert parse_report(text, RESULT) == {"reason": "không giao dịch cổ phiếu nào"}


def test_a_major_shareholders_traded_line_with_every_way_of_trading_is_read():
    text = """5. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ nắm giữ trước khi thực hiện giao dịch/number: 46.089.592 cổ phiếu, chiếm 4,93%
6. Số lượng cổ phiếu/chứng chỉ quỹ đã mua/bán/chuyển nhượng/nhận chuyển nhượng/hoán đổi tại ngày
làm thay đổi tỷ lệ sở hữu/number oƒ shares or fund certificates purchased, sold, transferred or swapped at the
date that changed the ownership percentage, owning 5% or more: 11.666.816 cổ phiếu, chiếm 1,25%
7. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ nắm giữ sau khi thực hiện giao dịch: 57.756.408 cổ phiếu, chiếm 6,18%
"""
    assert parse_report(text, "Báo cáo về ngày trở thành cổ đông lớn B") == {
        "kind": "Mua", "shares": 11666816, "before": 46089592, "after": 57756408, "rong": False}


def test_what_reader_5_took_is_not_read_again_but_every_refusal_is_once(tmp_path):
    from investment_agent.market.insider_docs import _due
    assert READER == 9
    assert not _due({"reader": 5, "result": {"kind": "Mua"}, "reason": None})
    # a notice of several files was refused as "nothing traded" on its first such file until reader 7 (owner, 31/12/2026)
    assert _due({"reader": 6, "result": None, "reason": "a.pdf: không giao dịch cổ phiếu nào"})
    assert _due({"reader": 6, "result": None, "reason": "a.pdf: thiếu số trước, đã giao dịch hoặc sau"}) and _due({"reader": 4, "result": {"kind": "Mua"}})
    assert _due(None) and not _due({"reader": 7, "result": None, "reason": "a.pdf: không giao dịch cổ phiếu nào"})


# Reader 7 (owner, 31/12/2026): wordings and OCR of 49 notices reader 6 refused; the names and figures here are made up.
NOTHING_TRADED = {"reason": "không giao dịch cổ phiếu nào"}


def test_a_holding_line_without_nam_giu_or_without_nam_is_read():
    sold = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch: 1.500.000 cổ phiếu, chiếm
7. Số lượng cổ phiếu đã giao dịch:
- Loại giao dịch đăng ký: Bán
- Số lượng cổ phiếu đã giao dịch: 600.000 cổ phiếu
9, Số lượng, tỷ lệ cổ phiếu giữ sau khi thực hiện giao dịch: 900.000 cổ phiếu, chiếm 0,09% vốn
"""
    assert parse_report(sold, "Báo cáo kết quả") == {"kind": "Bán", "shares": 600000, "before": 1500000, "after": 900000, "rong": False}
    bought = """5. Số lượng, tỷ lệ cổ phiếu trước khi thực hiện giao dịch: 10.000.000 cổ phiếu (5,0%)
6. Số lượng. cổ phiếu đã mua (làm tỷ lệ sở hữu có thay đổi qua ngưỡng một phần trăm (1%)):
2.000.000 cổ phiếu
7. Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch: 12.000.000 cổ phiếu (6,0%)
"""
    assert parse_report(bought, "Báo cáo về thay đổi sở hữu")["shares"] == 2000000
    joined = """5. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ nắm giữ trước khi thực hiện giao dịch: 30.000.000 cổ
6.Sôố lượng cổ phiếuchứng chỉ quỹ đã mua/bán/chuyển nhượng (làm tỷ lệ thay đổi qua ngưỡng một phần trăm (1%))/ Number of
shares: 3.000.000 cổ
7. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ đóng nắm giữ sau khi thực hiện giao dịch/ after the transaction:
33.000.000 cổ phiếu/shares; 9,35%
"""
    assert parse_report(joined, "Báo cáo về thay đổi sở hữu của cổ đông lớn")["shares"] == 3000000


TRANSFER = """4. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch/ before the transaction: 4.000 cổ phiếu
6. Số lượng cổ phiếu {da} giao dịch//Vu/mber of shares being troded:
- Loại giao dịch {da} thực hiện/ 7ype of rgnsøcfion execufed: Nhận chuyển
nhượng/ 7o receive share fransfer.
- Số lượng cổ phiếu {da} giao dịch//Vu/mber of shares: 50.000 cổ phiếu/ shares,
8. Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch của người thực hiện {giao}
dịch của người thực hiện: 54.000 cổ phiếu/shares
"""


def test_a_transfer_whose_kind_breaks_across_lines_is_not_a_purchase():
    for da, giao in (("đo", "giao"), ("đã", "giao"), ("đã", "giaon\\-")):
        got = parse_report(TRANSFER.format(da=da, giao=giao), "Báo cáo kết quả")
        assert (got.get("kind"), got.get("shares")) == ("Nhận chuyển nhượng", 50000), (da, giao, got)


def test_a_text_layer_without_its_vietnamese_letters_gives_the_transfer_in_english():
    text = """5. s lucing, t' 1 c phiu nm giu/number, ownership percentage
of shares held before the transaction: 4.000.000 c phiu, t3 l 0,0531%
7. s6 hrcing c6 phiu/number of shares being traded (be
transferred):
- Loi giao djch da thrc hin/type of transaction executed{end} nhn chuyn nhucrng/{en}
- s6 lizcmg c6 phiu/number of shares traded: 30.000 c6 phi u/s/zares
9. s6 li.rcing, t 1 c6 phiu/number, ownership percentage of shares after the transaction held by the person executing the
0 transaction: 4.030.000 co phieu, ty lc 0,0535/0
"""
    got = parse_report(text.format(end=".", en="to be \ntransferred"), "Báo cáo kết quả")
    assert (got.get("kind"), got.get("shares")) == ("Nhận chuyển nhượng", 30000)
    assert parse_report(text.format(end=".", en="xx"), "Báo cáo kết quả") == {"reason": "không đọc được loại giao dịch"}


WORDS = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch: 1.450.000 cổ phiếu, tỷ lệ 0,069%.
- Số lượng cổ phiếu đăng ký giao dịch: 1.450.000 cổ phiếu
7. Số lượng cổ phiếu đã giao dịch /Number of shares being traded.
- Loại giao dịch đã thực hiện /Type of transaction executed{said}
- Số lượng cổ phiếu đã giao dịch/ Number of shares traded:
8. Giá trị đã giao dịch (tính theo mệnh giá):
9, Số lượng, tỷ lệ cổ phiếu nắm giữ sau khi thực hiện giao dịch của người thực hiện giao dịch: {after} cổ phiếu
"""


def test_nothing_traded_said_in_words_needs_the_same_holding_before_and_after():
    assert parse_report(WORDS.format(said=". Không phát sinh", after="1.450.000"), "Báo cáo kết quả") == NOTHING_TRADED
    assert parse_report(WORDS.format(said=" (to purchase/sell/swap): Không", after="1.450.000"), "Báo cáo kết quả") == NOTHING_TRADED
    assert parse_report(WORDS.format(said=". Không phát sinh", after="1.400.000"), "Báo cáo kết quả") == {"reason": "thiếu số trước, đã giao dịch hoặc sau"}
    assert parse_report(WORDS.format(said=": Bán", after="1.450.000"), "Báo cáo kết quả") == {"reason": "thiếu số trước, đã giao dịch hoặc sau"}


def test_a_zero_with_a_holding_that_changed_is_not_nothing_traded():
    assert parse_report(insider(traded="0", after="20.623.635"), "Báo cáo kết quả") == NOTHING_TRADED
    assert parse_report(insider(traded="0"), "Báo cáo kết quả") == {"reason": "cộng trừ không khớp"}
    # a stock dividend came in meanwhile: the 0 stands when the kind line says it too ("Không thực hiện")
    assert parse_report(insider(traded="0", kind="Không thực hiện\n"), "Báo cáo kết quả") == NOTHING_TRADED


def test_a_traded_line_ocr_misspelt_still_gives_its_zero():
    text = """5. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ nắm giữ trước khi thực hiện giao dịch: 20.000 cổ phiếu, tỷ lệ 0,0015%
- Sá lượng cổ phiếu/chứng chỉ quỹ/chứng quyền có bảo đảm đã giao dịc": 0 cổ phiếu
8. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ nắm siữ sau <hi thực: 20.000 cổ phiếu
"""
    assert parse_report(text, "Báo cáo kết quả") == NOTHING_TRADED


def test_one_person_who_traded_nothing_does_not_hide_what_the_others_did():
    none = insider(traded="0", after="20.623.635")

    def notice(texts):
        get_json, get_bytes, pdf_text = _reader(texts, [])
        return read_notice("1", "Báo cáo kết quả giao dịch", get_json=get_json, get_bytes=get_bytes, pdf_text=pdf_text, sleep=lambda s: None, now=NOW)
    both = notice({"a%20sign.pdf": none, "b%20sign.pdf": insider()})
    assert (both["result"]["shares"], both["result"]["files"], both["untraded"]) == (650000, 1, 1)
    nobody = notice({"a%20sign.pdf": none, "b%20sign.pdf": none})
    assert nobody["result"] is None and nobody["reason"] == "không giao dịch cổ phiếu nào" and nobody["untraded"] == 2
    unread = notice({"a%20sign.pdf": none, "b%20sign.pdf": insider(before="không rõ")})
    assert unread["result"] is None and unread["reason"].endswith("thiếu số trước, đã giao dịch hoặc sau") and unread["untraded"] == 1


def test_a_registration_that_ended_in_no_trade_is_told_apart_from_a_missing_volume(tmp_path):  # owner, 31/12/2026
    docs = DocStore(tmp_path)
    for nid, reader, reason in (("1", 7, "không giao dịch cổ phiếu nào"), ("2", 6, "a.pdf: không giao dịch cổ phiếu nào"),
                                ("3", 7, "a.pdf: cộng trừ không khớp"), ("4", 7, "không giao dịch cổ phiếu nào")):
        docs.save(nid, {"news_id": nid, "result": None, "reason": reason, "reader": reader, "read_at": "r"})

    def deal(nid, kind=None):
        return {"date": "2026-11-20", "kind": kind, "shares": None, "source": "HOSE", "title": "Báo cáo kết quả", "url": None,
                "doc_url": f"https://www.hsx.vn/vi/tin-tuc/x/{nid}"}
    deals = [deal("1"), deal("2"), deal("3"), deal("4", kind="Mua")]
    out = fill_from_docs(deals, docs)
    assert out[0] == {**deals[0], "khong_giao_dich": True}
    # an older reader said so from the first file alone; VNDirect stating a kind contradicts the document: both stay missing
    assert out[1:] == deals[1:]
    store = InsiderStore(tmp_path)
    store.save("AAA", {"symbol": "AAA", "fetched_at": NOW.isoformat(), "deals": deals, "source": "vndirect:finfo"})
    year = insider_deals(store, "AAA", get=None, now=NOW)["year"]
    assert (year["untraded_reports"], year["without_volume"], year["bought"], year["sold"]) == (1, 3, 0, 0)


# Reports on rights to buy shares (owner, 31/12/2026): ESOP rights, whose holding afterwards is only expected, and rights of existing
# shareholders, where the shares bought are named beside the rights used. Invented figures in the forms' layout.
RIGHTS_ESOP = """KÉT QUÁ GIAO DỊCH QUYỀN MUA CỎ PHIẾU CỦA NGƯỜI NỘI BỘ
4. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi giao dịch quyền mua cổ phiếu/
Number, gwnership percentage oƒ shares held before the trading oƒ righfs ío buy shares:
{before} cổ phiếu, chiếm tỷ lệ 0,022% vốn điều lệ
5. Số lượng quyền mua cổ phiếu trước giao dịch/ /Vumber oƒ rights: 635.700 cô phiều/ 635, 700 shares.
7. Số lượng quyền mua đăng ký mua/ äV:zber oƒ rights to buy registered to purchase:
- Loại giao dịch đăng ký thực hiện/ 7ype oƒ transaction registered: Mua/ Purchase.
- Số lượng quyền mua đăng ký thực hiện/ Vu;nber oƒ registered righis ío buy: 635.700
cổ phiều/ 635,700 shares.
8. Số lượng quyền mua đã mua/ ÏVuz;ber oƒ traded rights ío buy:
- Loại giao dịch đã thực hiện / 7ype oƒ transaction executed: {kind}/ Purchase.
- Số lượng quyền mua đã thực hiện/ Wzønber oƒ executed rights to buy: {done} cổ
phiếu/ 635, 700 shares.
9, Giá trị đã giao dịch (tính theo mệnh giá): 6.357.000.000 đồng/ 6,357,000,000 VND.
10. Số lượng cỗ phiếu dự kiến nắm giữ sau khi thực hiện quyền mua/ /Vuber oƒ
shares expected to hold affer exercising the rights ío buy: {after}/ /,639,740
shares.
11. Phương thức giao dịch/ Ä/eflod oƒ transaction: nộp tiền mua cỗ phiếu ESOP/
cash payment for the purchase oƒ ESOP shares.
"""
RIGHTS_OLD = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện quyền mua / Number, ownership
percentage of shares held before exercising the rights: 1.300.000 cô phiêu / J,300,000 shares
6. Số lượng quyền mua hiện có / Vzmber of subscription rights owned: 1.300.000 quyền mua
8. Số lượng quyền mua đăng ký thực hiện quyền / äVu/ber oƒ subscription rights registered:
- Số lượng quyền mua đăng ký thực hiện / Vumber: 1.300.000 quyên mua cô phiêu (được mua 338.000. cô phiêu mới)
9, Số lượng quyền mua đã thực hiện / Vzzber oƒ exercised subscription rights:
- Loại giao dịch đã thực hiện /7 ype oƒ executed transaction: Thực hiện quyền mua cổ phiếu
trong đợt chào bán cô phiêu cho cô đông hiện hữu / Exercise the righis to purchase shares
- Số lượng quyền mua đã thực hiện / Vzzmber oƒ exercised subscription righis: 1.300.000
quyền mua cô phiêu (được mua 338.000. cô phiêu mới) / 7,300,000 rights to purchase shares
- Số lượng quyền mua đã nhận chuyển nhượng / Vumber oƒ subscription righis received
through transfer: 700.000 quyên mua cô phiêu (được mua 182.000 cô phiêu mới) từ người khác
10. Giá trị thực hiện quyền mua (giá bán: 25.000 đồng/cổ phiếu): 13.000.000.000 đông
11. Tổng số lượng cổ phiếu nắm giữ sau khi thực hiện quyền mua / Vzmber oƒ shares to hold
aƒier exercising the righ:s: {after} cô phiêu/ 1,820,000 shares
"""
RIGHTS_TITLE = "Báo cáo kết quả giao dịch ESOP của Người nội bộ"


def esop_rights(before="1.003.440", done="635.700", after="1.639.140 cổ phiếu", kind="Mua"):
    return RIGHTS_ESOP.format(before=before, done=done, after=after, kind=kind)


def test_esop_rights_give_the_shares_bought_and_never_the_expected_holding_as_held():
    got = parse_report(esop_rights(), RIGHTS_TITLE)
    assert got == {"kind": "ESOP", "shares": 635700, "before": 1003440, "after": None, "expected": 1639140, "rong": False}
    assert parse_report(esop_rights(before="0", done="15.000", after="15.000 cô phiếu"), RIGHTS_TITLE)["shares"] == 15000
    misread = esop_rights().replace("gwnership", "0wiership")  # the "0" opens a misread word
    assert parse_report(misread, RIGHTS_TITLE) == got


def test_an_expected_holding_that_names_another_purchase_must_name_all_of_them():
    after = "1.649.174 cổ phiếu (bao gồm thực\nhiện quyền mua 10.034 cổ phiếu trong đợt chào bán và nộp tiền mua 635.700 cổ phiếu ESOP)"
    got = parse_report(esop_rights(after=after), RIGHTS_TITLE)
    assert (got["shares"], got["after"], got["expected"]) == (635700, None, 1649174)
    assert parse_report(esop_rights(after=after.replace("635.700", "635.000")), RIGHTS_TITLE) == {"reason": "cộng trừ không khớp"}
    assert parse_report(esop_rights(after=after.replace("10.034", "10.084")), RIGHTS_TITLE) == {"reason": "cộng trừ không khớp"}


def test_rights_that_do_not_add_up_were_sold_or_not_used_give_no_volume():
    assert parse_report(esop_rights(done="685.700"), RIGHTS_TITLE) == {"reason": "cộng trừ không khớp"}
    assert parse_report(esop_rights(kind="Bán"), RIGHTS_TITLE) == {"reason": "chiều không khớp"}
    assert parse_report(esop_rights(done="0", after="1.003.440 cổ phiếu"), RIGHTS_TITLE) == {"reason": "không giao dịch cổ phiếu nào"}
    assert parse_report(esop_rights(after="...... cổ phiếu"), RIGHTS_TITLE)["reason"] == "thiếu số trước, đã giao dịch hoặc sau"
    unnamed = esop_rights().replace("nộp tiền mua cỗ phiếu ESOP", "khác").replace("ESOP shares", "shares")
    assert parse_report(unnamed, "Báo cáo kết quả giao dịch cổ phiếu") == {"reason": "không đọc được loại giao dịch"}


def test_a_shareholders_rights_give_the_new_shares_not_the_number_of_rights():
    got = parse_report(RIGHTS_OLD.format(after="1.820.000"), "Báo cáo kết quả giao dịch cổ phiếu của người có liên quan")
    assert got == {"kind": "Thực hiện quyền mua", "shares": 520000, "before": 1300000, "after": 1820000, "rong": False}
    assert parse_report(RIGHTS_OLD.format(after="1.638.000"), "Báo cáo kết quả giao dịch cổ phiếu") == {"reason": "cộng trừ không khớp"}


def test_an_expected_holding_is_marked_on_the_line_and_rights_are_counted_apart(tmp_path):
    from investment_agent.market.insider_deals import _year
    docs = DocStore(tmp_path)

    def notice(nid, texts):
        files = [{"fileType": ".pdf", "fileName": str(i), "filePath": f"~/{i}"} for i in range(len(texts))]
        return read_notice(nid, RIGHTS_TITLE if nid != "3" else "Báo cáo kết quả giao dịch cổ phiếu", get_json=lambda u: {"data": {"list": files}},
                           get_bytes=lambda u: u.rsplit("/", 1)[1].encode(), pdf_text=lambda b: [texts[int(b)]], sleep=lambda s: None, now=NOW)
    docs.save("1", notice("1", [esop_rights()]))
    docs.save("2", notice("2", [esop_rights(), esop_rights(before="0", done="15.000", after="15.000 cổ phiếu")]))
    docs.save("3", notice("3", [RIGHTS_OLD.format(after="1.820.000")]))
    deals = fill_from_docs([{"date": f"2026-11-0{n}", "kind": None, "shares": None, "title": "Báo cáo", "url": None, "doc_url": f"https://www.hsx.vn/vi/tin/{n}"} for n in (1, 2, 3)], docs)
    assert [(d["kind"], d["shares"]) for d in deals] == [("ESOP", 635700), ("ESOP", 650700), ("Thực hiện quyền mua", 520000)]
    one, two, three = (d["tu_van_ban"] for d in deals)
    assert (one["truoc"], one["sau"], one["du_kien"], one["sau_du_kien"]) == (1003440, None, True, 1639140)
    assert (two["truoc"], two["sau"], two["du_kien"], two["sau_du_kien"]) == (None, None, True, None)
    assert three["sau"] == 1820000 and "du_kien" not in three
    year = _year(deals, NOW)
    assert (year["bought"], year["esop_reports"], year["rights"], year["rights_reports"], year["gift_reports"]) == (0, 2, 520000, 1, 0)


# Notices titled "quyền mua" (reader 9; owner, 31/12/2026): each company words its form its own way. Invented figures.
RIGHTS_NOTICE = "Báo cáo kết quả giao dịch quyền mua cổ phiếu của người nội bộ A"
RIGHTS_SSI = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện quyền mua cổ phiếu: 16.000.000 cổ phiếu, tương
đương 0,779% (tỷ lệ tính trên tổng số cổ phiếu là 2.077.906.262 cổ phiếu)
6. Số lượng quyền mua cổ phiếu trước giao dịch: 16.000.000 quyền mua (tương đương 3.200.000 cổ
phiếu)
8. Số lượng quyền mua cổ phiếu đăng ký thực hiện:
- . Số lượng quyền mua đăng ký thực hiện: 16.000.000 quyền mua (tương đương 3.200.000 cổ phiếu)
9. Số lượng quyền mua cổ phiếu đã thực hiện:
- . Loại giao dịch đã thực hiện: Thực hiện quyền mua cổ phiếu trong đợt chào bán cho cổ đông hiện hữu
- .. Số lượng quyền mua cổ phiếu đã thực hiện: 16.000.000 quyền mua (tương đương 3.200.000 cổ
phiếu)
10. Giá trị thực hiện quyền mua (giá bán 15.000 đồng/cổ phiếu): 48.000.000.000 đồng
11. Tổng số lượng cổ phiếu dự kiến nắm giữ sau khi thực hiện quyền mua cổ phiếu: {after} cổ phiếu,
"""
RIGHTS_SSI_SOLD = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện bán quyền mua cổ phiếu: 4.400.000 cổ phiếu
6. Số lượng quyền mua cổ phiếu trước giao dịch: 4.400.000 quyền mua (tương đương 880.000 cổ phiếu)
8. Số lượng quyền mua cổ phiếu đăng ký bán:
- . Loại giao dịch đăng ký thực hiện: Bán quyền mua cổ phiếu
9. Số lượng quyền mua cổ phiếu đã bán:
- . Loại giao dịch đã thực hiện: Bán quyền mua cổ phiếu trong đợt chào bán cho cổ đông hiện hữu
- .. Số lượng quyền mua cổ phiếu đã bán: {sold} quyền mua (tương đương 880.000 cổ phiếu)
11. Số lượng quyền mua nắm giữ sau khi thực hiện giao dịch bán quyền mua cổ phiếu: {left} quyền mua
12. Số lượng cổ phiếu nắm giữ sau khi thực hiện bán quyền mua cổ phiếu: {after} cổ phiếu
"""
RIGHTS_HCM = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện quyền mua: 239.000 cổ phiếu chiếm 0,03% tổng số cổ phiếu
(tại ngày chốt danh sách số lượng cổ phiếu nắm giữ là 253.000 cổ phiếu)
6. Số lượng quyền mua hiện có: 253.000 quyền mua (tương đương 126.500 cổ phiếu chào bán)
9. Số lượng quyền đã thực hiện:
number ofrights to purchase:
- Loại giao dịch đã thực hiện: Thực hiện quyền mua
- Số lượng quyền đã thực hiện: 253.000 quyền mua (tương đương 126.500 cổ phiếu)
10. Giá trị đã giao dịch: 1.265.000.000 đồng
11. Tổng số lượng cổ phiếu nắm giữ sau khi thực hiện quyền mua: 365.500 cổ phiếu, tương đương tỷ lệ 0,03%
"""
RIGHTS_MBB = """5. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi giao dịch quyền mua cổ / Vu//nber, ownership percentage oƒ
shares held before the trading oƒ rights to buy shares: 570.000.000 cổ phiếu, tỷ lệ 7,085%
7. Số lượng quyền mua cổ phiếu / Vuumber oƒ rights: 570.000.000 quyền mua (tương đương được mua 57.000.000 cổ phiếu)
9, Số lượng quyền mua đăng ký mua/bán/cho/được cho/tặng:
- Số lượng quyền mua đăng ký thực hiện/Vu: 568.000.000 quyền mua (tương đương được mua: 56.800.000 cổ phiếu)
10. Số lượng quyền mua đã mua/bán/cho/được cho/tặng/được tặng/thừa kế/chuyển nhượng/nhận chuyển nhượng:
- Loại giao dịch đã thực hiện (mua/bán/cho/được cho): thực hiện quyền mua/ exercising the right to purchase
- Số lượng quyền mua (đối với giao dịch quyền mua đã thực hiện)/ Vu/ber oƒ executed rights to buy for the
transaction oƒ rights to buy): 568.000.000 quyền mua (tương đương mua: 56.800.000 cổ phiếu)
_. 11.Giá trị đã giao dịch: 568.000.000.000 đồng
12. Số lượng cổ phiếu dự kiến nắm giữ sau khi thực hiện quyền mua / muznber of shares expected to hold
afler exercising the right to buy: 626.800.000 cổ phiếu
"""
RIGHTS_SHB = """5. Số lượng, tỷ lệ cổ phiếu/chứng chỉ quỹ nắm giữ trước khi giao dịch trái phiếu chuyển đổi; quyền ; An
mua cổ phiếu/chứng chỉ quỹ, quyền mua trái phiếu chuyển đổi /wvu/mber oƒ
shares held before the irading: {before} cổ phiếu/share, tỷ lệ/percentage: 1,46%
7. Số lượng quyền mua cổ phiếu/chứng chỉ quỹ/trái phiếu chuyển đổi trước giao dịch/ vuznber of
rights to buy before the transaction: {rights} quyền
8. Tỷ lệ thực hiện quyền mua hoặc tỷ lệ chuyển đổi: 100:10 (100 quyền được mua 10
cổ phiếu mới/100 rights entitled to purchase 10 new shares).
- Số lượng quyền mua (đối với giao dịch quyền mua) hoặc số lượng trái phiếu chuyển đổi (đối với
giao dịch trái phiếu chuyển đổi) đăng ký thực hiện/number: {rights} quyền/rights
10. Số lượng quyền mua (đối với giao dịch quyền mua) hoặc số lượng trái phiếu chuyển đổi (đối
với giao dịch trái phiếu chuyển đổi thành cổ phiếu) đã mua/bán/cho/được cho/tặng/được tặng/thừa
kế/chuyển nhượng/nhận chuyển nhượng/number:
- Loại giao dịch đã thực hiện (mua/bán/cho/được cho/tặng/chuyển nhượng/nhận
chuyển nhượng)/type oƒ transaction executed (to purchase/sell/transfer/be transferred){kind}
- Số lượng quyền mua (đối với giao dịch quyền mua) hoặc số lượng trái phiếu chuyển đổi (đối với
giao dịch trái phiếu chuyển đổi) đã thực hiện/ number oƒ executed rights to buy (for the transaction
oƒ rights to buy) or number oƒ convertible bonds: {done} quyền/rights
11. Giá trị đã giao dịch (tính theo mệnh giá): 67.000.000.000 đồng/VND
12. Số lượng cổ phiếu/chứng chỉ quỹ/trái phiếu chuyển đổi {expected} nắm giữ sau khi thực hiện
quyền mua hoặc số lượng cổ phiếu dự kiến nắm giữ sau khi chuyển đổi trái phiếu thành cổ phiếu/
number of shares expected to hold after exercising the right: {after}
13. Phương thức giao dịch: thỏa thuận
"""
RIGHTS_SHORT = """4. Số lượng, tỷ lệ cổ phiếu nắm giữ trước khi thực hiện giao dịch/number: 360.000.000 cổ phiếu
5. Số lượng quyền mua cổ phiếu trước giao dịch/number: 360.000.000 quyền mua cổ phiếu
8. Số lượng quyền mua cổ phiếu đăng ký giao dịch: 360.000.000 quyền mua
- Loại giao dịch đăng ký/type oƒ transaction registered: Bán/Sell.
- Số lượng quyền mua cổ phiếu đã giao dịch/number oƒ traded shares purchase rights: 360.000.000 quyền mua cổ phiếu
10. Giá trị đã giao dịch: 360.000.000.000 đồng
11. Tổng số lượng cổ phiếu dự kiến nắm giữ sau khi thực hiện giao dịch/number oƒ shares expected
to hold after the transaction: {after} cổ phiếu/shares.
"""


def rights_shb(before="67.000.000", rights="67.000.000", kind="). bán/sell", done="67.000.000", expected="dự kiến", after="67.000.000 cổ phiếu"):
    return RIGHTS_SHB.format(before=before, rights=rights, kind=kind, done=done, expected=expected, after=after)


def test_each_companys_wording_of_rights_used_gives_the_new_shares():
    def read(text):
        got = parse_report(text, RIGHTS_NOTICE)
        return got.get("reason") or (got["kind"], got["shares"], got["before"], got["after"], got.get("expected"))
    used = "Thực hiện quyền mua"
    assert read(RIGHTS_SSI.format(after="19.200.000")) == (used, 3200000, 16000000, None, 19200000)
    assert read(RIGHTS_SSI.format(after="19.300.000")) == "cộng trừ không khớp"
    assert read(RIGHTS_HCM) == (used, 126500, 239000, 365500, None)
    assert read(RIGHTS_MBB) == (used, 56800000, 570000000, None, 626800000)


def test_rights_used_without_the_new_shares_named_follow_the_forms_own_ratio():
    def shb(**kw):
        got = parse_report(rights_shb(before="100.344", rights="100.344", done="100.344", kind="): mua/to purchase", **kw), RIGHTS_NOTICE)
        return got.get("reason") or (got["kind"], got["shares"], got["after"], got["expected"])
    assert shb(after="110.378 cổ phiếu") == ("Thực hiện quyền mua", 10034, None, 110378)  # 100 rights for 10 new shares, no fractions
    named = "519.878 cổ phiếu/shares (bao gồm thực hiện quyền mua 10.034 cổ phiếu trong đợt chào bán và nộp tiền mua 409.500 cổ phiếu theo chương trình/\nincluding rights to purchase 10,034 shares and 409,500 shares)"
    assert shb(after=named) == ("Thực hiện quyền mua", 10034, None, 519878)
    split = named.replace("519.878", "519. 878")
    assert shb(after=split) == ("Thực hiện quyền mua", 10034, None, 519878)
    assert shb(after="110.379 cổ phiếu") == "cộng trừ không khớp"


def test_rights_sold_are_never_shares_sold():
    def read(text):
        got = parse_report(text, RIGHTS_NOTICE)
        return got.get("reason") or (got["kind"], got["shares"], got["before"], got["after"], got.get("expected"))
    sold = "Bán quyền mua"
    assert read(rights_shb()) == (sold, 67000000, 67000000, None, 67000000)
    assert read(rights_shb(kind="): chuyển nhượng quyền mua")) == (sold, 67000000, 67000000, None, 67000000)
    assert read(rights_shb(expected="du ki ến")) == (sold, 67000000, 67000000, None, 67000000)  # OCR split "dự kiến": still only expected
    assert read(RIGHTS_SSI_SOLD.format(sold="4.400.000", left="0", after="4.400.000")) == (sold, 4400000, 4400000, 4400000, None)
    assert read(RIGHTS_SSI_SOLD.format(sold="1.400.000", left="3.000.000", after="4.400.000")) == (sold, 1400000, 4400000, 4400000, None)
    assert read(RIGHTS_SHORT.format(after="360.000.000")) == (sold, 360000000, 360000000, None, 360000000)
    # the holding of shares may not change, the rights must add up, and the kind must be read
    assert read(RIGHTS_SHORT.format(after="300.000.000")) == "cộng trừ không khớp"
    assert read(RIGHTS_SSI_SOLD.format(sold="1.400.000", left="0", after="4.400.000")) == "cộng trừ không khớp"
    assert read(rights_shb(kind=": ...", )) == "không đọc được loại giao dịch"


def test_vndirects_sale_under_a_rights_title_is_a_sale_of_rights(tmp_path):
    from investment_agent.market.insider_deals import _year

    def deal(kind, title, shares=93000000, **kw):
        return {"date": "2026-11-02", "kind": kind, "shares": shares, "title": title, "url": None, "doc_url": None, **kw}
    deals = [deal("Bán", RIGHTS_NOTICE), deal("Đăng kí bán", "Thông báo giao dịch bán quyền mua cổ phiếu của tổ chức B"),
             deal("Bán", "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ C", 1000), deal("Mua", RIGHTS_NOTICE, 500),
             deal("Bán", "Báo cáo kết quả giao dịch chứng quyền mua VHM của tổ chức D", 700)]
    kinds = ["Bán quyền mua", "Đăng kí bán quyền mua", "Bán", "Thực hiện quyền mua", "Bán"]
    assert [d["kind"] for d in fill_from_docs(deals, DocStore(tmp_path))] == kinds
    store = InsiderStore(tmp_path)
    store.save("AAA", {"symbol": "AAA", "fetched_at": NOW.isoformat(), "deals": deals})
    kept = store.read("AAA")["deals"]  # every reader of the stored notices sees the same
    assert [d["kind"] for d in kept] == kinds and deals[0]["kind"] == "Bán"
    year = _year(kept, NOW)
    assert (year["sold"], year["sell_reports"], year["rights_sold"], year["rights_sold_reports"]) == (1700, 2, 93000000, 1)


def test_vndirects_purchase_under_a_rights_title_is_counted_apart_from_purchases(tmp_path):  # owner, 31/12/2026
    from investment_agent.market.insider_deals import _year

    def deal(kind, title, shares):
        return {"date": "2026-11-02", "kind": kind, "shares": shares, "title": title, "url": None, "doc_url": DOC.format(9)}
    deals = [deal("Mua", RIGHTS_NOTICE, 500), deal("Mua", "Báo cáo kết quả giao dịch quyền mua cổ phiếu ESOP của người nội bộ B", 700),
             deal("Đăng kí mua", "Thông báo giao dịch quyền mua cổ phiếu của người nội bộ C", 900), deal("Mua", "Báo cáo kết quả giao dịch cổ phiếu", 11),
             deal("Mua", "Báo cáo kết quả giao dịch chứng quyền mua VHM", 13)]
    got = fill_from_docs(deals, DocStore(tmp_path))
    assert [d["kind"] for d in got] == ["Thực hiện quyền mua", "ESOP", "Đăng kí mua", "Mua", "Mua"]
    year = _year(got, NOW)
    assert (year["bought"], year["buy_reports"], year["rights"], year["rights_reports"], year["esop"]) == (24, 2, 500, 1, 700)
    docs = DocStore(tmp_path)  # a volume VNDirect lacks still comes from the document, with the document's kind
    docs.save("9", {"news_id": "9", "reader": READER, "result": {"kind": "ESOP", "shares": 5, "before": 1, "after": 6, "files": 1, "rong": False}})
    filled = fill_from_docs([deal("Mua", RIGHTS_NOTICE, None)], docs)[0]
    assert (filled["kind"], filled["shares"]) == ("ESOP", 5)


def test_vndirects_purchase_of_esop_shares_is_esop_whatever_the_title_calls_it(tmp_path):  # owner, 31/12/2026
    from investment_agent.market.insider_deals import _year

    def deal(kind, title, shares=100):
        return {"date": "2026-11-02", "kind": kind, "shares": shares, "title": title, "url": None, "doc_url": DOC.format(9)}
    deals = [deal("Mua", "Báo cáo kết quả giao dịch cổ phiếu ESOP của người nội bộ A"), deal("Mua", "Báo cáo kết quả giao dịch mua ESOP của Người nội bộ B", 200),
             deal("Đăng kí mua", "Thông báo giao dịch cổ phiếu ESOP của người nội bộ C"), deal("Bán", "Báo cáo kết quả giao dịch cổ phiếu ESOP của người nội bộ D"),
             deal("Mua", "Báo cáo kết quả giao dịch mua lại cổ phiếu ESOP", 400), deal("Mua", "Báo cáo kết quả giao dịch cổ phiếu của người nội bộ E", 800)]
    got = fill_from_docs(deals, DocStore(tmp_path))
    assert [d["kind"] for d in got] == ["ESOP", "ESOP", "Đăng kí mua", "Bán", "Công ty mua lại", "Mua"]  # the company buying back is neither an ESOP nor an insider's purchase
    year = _year(got, NOW)
    assert (year["esop"], year["esop_reports"], year["bought"], year["buy_reports"], year["sold"]) == (300, 2, 800, 1, 100)
    assert (year["buyback"], year["buyback_reports"]) == (400, 1)


def test_stored_notices_can_be_read_with_the_documents_figures(tmp_path):  # the ESOP sign, the thesis draft (owner, 31/12/2026)
    store = InsiderStore(tmp_path)
    assert store.filled("AAA") is None
    store.save("AAA", {"symbol": "AAA", "fetched_at": "t", "deals": [{"date": "2026-11-02", "kind": None, "shares": None, "title": "Báo cáo", "url": None, "doc_url": DOC.format(7)}]})
    DocStore(tmp_path).save("7", {"news_id": "7", "reader": READER, "result": {"kind": "Bán", "shares": 5, "before": 9, "after": 4, "files": 1, "rong": False}})
    got = store.filled("AAA")
    assert got["fetched_at"] == "t" and (got["deals"][0]["kind"], got["deals"][0]["shares"]) == ("Bán", 5)
    assert store.read("AAA")["deals"][0]["kind"] is None


def test_a_document_on_rights_sold_never_fills_a_sale_of_shares(tmp_path):
    docs = DocStore(tmp_path)
    docs.save("7", {"news_id": "7", "reader": READER, "result": {"kind": "Bán quyền mua", "shares": 5, "before": 9, "after": 9, "files": 1, "rong": False}})

    def filled(kind, title):
        return fill_from_docs([{"date": "2026-11-02", "kind": kind, "shares": None, "title": title, "url": None, "doc_url": DOC.format(7)}], docs)[0]
    assert (filled(None, RIGHTS_NOTICE)["kind"], filled("Bán", RIGHTS_NOTICE)["shares"]) == ("Bán quyền mua", 5)
    assert filled("Bán", "Báo cáo kết quả giao dịch cổ phiếu")["shares"] is None and filled("Mua", RIGHTS_NOTICE)["shares"] is None


def test_a_text_layer_that_lost_its_letters_is_read_again_from_the_page_image():
    broken = "5. s hrng c phiu nm gir truoc khi giao djch quyn mua: 570.000.000 " + "ngrzi thrc hin " * 30
    asked = []

    def notice(layer, image):
        return read_notice("5", RIGHTS_NOTICE, get_json=lambda u: {"data": {"list": [{"fileType": ".pdf", "fileName": "a", "filePath": "~/a"}]}},
                           get_bytes=lambda u: b"x", pdf_text=lambda b: [layer], image_text=lambda b: asked.append(1) or [image], sleep=lambda s: None, now=NOW)
    assert notice(broken, RIGHTS_MBB)["result"]["shares"] == 56800000 and asked == [1]
    assert "thiếu số" in notice(broken, "không có gì")["reason"]
    asked.clear()
    assert notice(RIGHTS_MBB, "")["result"] and notice(RIGHTS_SSI.format(after="1.000"), "")["reason"] and asked == []  # a sound layer is not
