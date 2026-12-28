"""Nhận số HOSE khi có văn bản xác nhận (docs/superpowers/specs/2026-12-25-so-co-phieu-co-van-ban-design.md). Wordings are as OCR gave them."""

import json
from datetime import datetime, timezone

import pytest

from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.share_docs import candidates, confirm, read_figures, sync_share_docs

NOW = datetime(2026, 12, 25, 13, tzinfo=timezone.utc)
MBB = "III. Kết quả chào bán cổ phiếu\n1. Tổng số cổ phiếu đã phân phối: 199.880.715 cổ phiếu, tương ứng 99.94% tổng số cổ phiếu\nchào bán, trong đó:"
SHB = """(**) Số lượng cổ phiếu đang lưu hành trước thời điểm chào bán: 4.593.703.838 có phiếu;
(***) SỐ lượng cổ phiếu đang lưu hành sau đợt chào bán: 5.322.306.454 cổ phiếu (Sau khi SHB hoàn thành 03 đợt
Tổng số cổ phiếu sau đợt chào bán (ngày 10/12/2026): 5.322.802.640 cổ phiếu, trong đó:
- . Số lượng cổ phiếu đang lưu hành: 5.322.306.454 cổ phiếu, bao gồm:
+ Số lượng cổ phiếu trước thời điểm phát hành: 4.593.703.838 cổ phiếu"""
FPT = """- . Số lượng cổ phiếu đang lưu hành: 1.714.326.422 cổ phiếu
1. Tổng số cổ phiếu đã phân phối: 171.401.226 cổ phiếu:"""
TCB = """STT Nội dung Trước khi thay đổi Thay đổi Sau khi thay đổi | Lý do thay đổi
1 |Vốn điều lệ (đồng) 70.862.404.140.000| 35.431.151.250.000|106.293.555.390.000| Phát hành cổ
4 |Số lượng cổ phiếu có 7.086.240.414 3.543.115.125 10.629.355.539 | Phát hành cổ
quyền biểu quyết"""


def doc(text, nid="1", ngay="2026-12-08"):
    return {"id": nid, "ngay": ngay, "tieu_de": "t", "url": "u", "text": text}


def test_the_held_count_plus_the_shares_distributed_confirms_hoses_count():
    assert confirm("10068749885", "10268630600", [doc(MBB)])["cach"] == "cong_so_phan_phoi"
    assert confirm("10068749885", "10268630601", [doc(MBB)]) is None  # to the share


def test_two_issues_reported_the_same_day_are_added_together():
    docs = [doc("Số cổ phiếu đã phân phối: 8.517.301 cổ phiếu"), doc("Số cổ phiếu đã phân phối: 1.482.699 cổ phiếu", "2")]
    assert confirm("1000000000", "1010000000", docs)["cach"] == "cong_so_phan_phoi"
    assert confirm("1000000000", "1008517301", docs) is None  # HOSE has only one of the two


def test_a_count_stated_as_outstanding_after_the_issue_confirms_it():
    assert confirm("5343703838", "5322306454", [doc(SHB)])["cach"] == "ghi_dung_so"
    alone = "3. Tổng số cổ phiếu sau đợt phát hành (ngày 22/5/2026): 4.884.829.640 cô phiều, trong đó:\n- Số lượng cô phiếu đang lưu hành: 4.884.333.454 cổ phiếu, bao gồm:"
    assert read_figures(alone)["sau"] == [4884333454]


def test_a_count_stated_as_before_the_issue_never_confirms():
    assert confirm("5343703838", "4593703838", [doc(SHB)]) is None
    # FPT's report calls the count before the issue only "đang lưu hành": a lagging HOSE would match it
    assert confirm("1885727648", "1714326422", [doc(FPT)]) is None


def test_the_change_table_confirms_its_after_column_only():
    assert confirm("7086240414", "10629355539", [doc(TCB)])["cach"] == "bang_thay_doi"
    assert confirm("10629355539", "7086240414", [doc(TCB)]) is None  # 11/2026: HOSE lagged
    misread = TCB.replace("3.543.115.125", "3.543.115.126")
    assert confirm("7086240414", "10629355539", [doc(misread)]) is None


def test_documents_giving_different_counts_after_confirm_none():
    other = "Số lượng cổ phiếu đang lưu hành sau đợt chào bán: 5.400.000.000 cổ phiếu"
    assert confirm("5343703838", "5322306454", [doc(SHB), doc(other, "2")]) is None


def news(nid, ngay, title, ma="SHB", host="https://www.hsx.vn/vi/tin/"):
    return {"newsId": nid, "newsDate": ngay, "newsTitle": f"{ma}: {title}", "tagCodes": ma, "newsUrl": f"{host}{nid}"}


ROWS = [news("9", "2026-12-23", "Thông báo về việc giao dịch chứng khoán thay đổi đăng ký niêm yết"),
        news("8", "2026-12-20", "Thông báo công văn của UBCKNN về tài liệu báo cáo điều chỉnh kết quả phát hành cổ phiếu ESOP của SHB"),
        news("7", "2026-12-19", "Báo cáo kết quả đợt chào bán trái phiếu ra công chúng"),
        news("6", "2026-12-18", "Hiệu chỉnh một số nội dung Báo cáo kết quả đợt chào bán thêm cổ phiếu ra công chúng"),
        news("5", "2026-12-18", "Thông báo thay đổi số lượng cổ phiếu có quyền biểu quyết đang lưu hành"),
        news("4", "2026-12-18", "Nghị quyết HĐQT về kết quả đợt chào bán CP ra công chúng"),
        news("3", "2026-06-03", "Báo cáo kết quả đợt chào bán CP ra công chúng")]


def test_only_the_newest_days_reports_and_notices_are_candidates():
    assert [c["id"] for c in candidates("SHB", ROWS)] == ["6", "5"]
    assert candidates("MBB", ROWS) == []


def store_with(tmp_path, sym="SHB", held="5343703838", hose="5322306454", decision="conflict"):
    (tmp_path / "fundamentals").mkdir(exist_ok=True)
    store = FundamentalsStore(tmp_path / "fundamentals")
    store.save({"symbol": sym, "fetched_at": "2026-12-24T13:00:00+00:00", "years": {}, "quarters": {}, "annual": {}, "shares_outstanding": held,
                "shares_vndirect": held, "shares_check": {"held": held, "hose": hose, "vndirect": held, "decision": decision}, "shares_conflict_since": "2026-12-01"})
    return store


def run(tmp_path, texts, rows=ROWS, symbols=("SHB",)):
    asked = []

    def read_text(nid):
        asked.append(nid)
        got = texts[nid]
        if isinstance(got, Exception):
            raise got
        return got
    out = sync_share_docs(tmp_path, list(symbols), get_text=lambda url: json.dumps({"data": rows}), read_text=read_text, now=NOW, sleep=lambda s: None)
    return out, asked


def test_a_confirmed_count_is_taken_with_its_document(tmp_path):
    store = store_with(tmp_path)
    out, asked = run(tmp_path, {"6": [SHB], "5": [""]})
    rec = store.read("SHB")
    assert rec["shares_outstanding"] == "5322306454" and rec["shares_check"]["decision"] == "document"
    d = rec["shares_document"]
    assert "shares_conflict_since" not in rec
    assert (d["shares"], d["id"], d["ngay"], d["cach"]) == ("5322306454", "6", "2026-12-18", "ghi_dung_so")
    assert out == {"checked": 1, "confirmed": 1, "by_issue": 0, "kept": 0, "errors": {}} and asked == ["6", "5"]


def test_an_unconfirmed_count_stays_and_its_documents_are_read_once(tmp_path):
    store = store_with(tmp_path, hose="5000000000")
    out, _ = run(tmp_path, {"6": [SHB], "5": [""]})
    assert store.read("SHB")["shares_outstanding"] == "5343703838" and store.read("SHB")["shares_check"]["decision"] == "conflict"
    assert out["kept"] == 1 and run(tmp_path, {})[1] == []


def test_a_failed_download_is_an_error_and_is_tried_again(tmp_path):
    store = store_with(tmp_path)
    out, _ = run(tmp_path, {"6": [SHB], "5": RuntimeError("x")})
    assert out["errors"] == {"SHB": "error:RuntimeError"} and store.read("SHB")["shares_outstanding"] == "5343703838"
    assert run(tmp_path, {"5": [""]})[0]["confirmed"] == 1


def test_tickers_whose_two_sources_agree_ask_for_nothing(tmp_path):
    store_with(tmp_path, hose="5343703838", decision="unchanged")
    out = sync_share_docs(tmp_path, ["SHB", "AAA"], get_text=lambda url: pytest.fail("asked"), read_text=None, now=NOW, sleep=lambda s: None)
    assert out["checked"] == 0


def test_a_news_item_without_a_hose_page_keeps_the_count(tmp_path):
    store = store_with(tmp_path)
    out, asked = run(tmp_path, {}, rows=[news("a-b", "2026-12-18", "Báo cáo kết quả đợt chào bán cổ phiếu")])
    assert asked == [] and out["kept"] == 1 and store.read("SHB")["shares_outstanding"] == "5343703838"


def test_a_count_taken_by_the_issues_ratio_is_not_told_as_the_old_count_kept(tmp_path):
    store = lagging(tmp_path, [{"date": "2026-12-23", "kind": "bonus", "ratio": "1"}], held="173771864")
    store.save({**store.read("SHB"), "shares_issue": {"shares": "173771864", "ngay": "2026-12-23", "ty_le": "1"}})
    out, _ = run(tmp_path, {})
    assert out == {"checked": 1, "confirmed": 0, "by_issue": 1, "kept": 0, "errors": {}} and store.read("SHB")["shares_outstanding"] == "173771864"


# Số cổ phiếu hai chiều (owner, 25/12/2026)
DPR = "Tổng số cổ phiếu sau đợt phát hành: 173.771.864 cổ phiếu, trong đó:\n- Số lượng cổ phiếu đang lưu hành: 173.771.864 cổ phiếu;"


def lagging(tmp_path, issues=(), held="86885932"):
    (tmp_path / "fundamentals").mkdir(exist_ok=True)
    store = FundamentalsStore(tmp_path / "fundamentals")
    store.save({"symbol": "SHB", "fetched_at": "2026-12-24T13:00:00+00:00", "years": {}, "quarters": {}, "annual": {}, "shares_outstanding": held,
                "share_issues": list(issues), "shares_vndirect": "173771864", "shares_conflict_since": "2026-12-20",
                "shares_check": {"held": held, "hose": "86885932", "vndirect": "173771864", "decision": "unchanged"}})
    return store


def test_vndirects_count_is_taken_when_the_newest_document_gives_it_while_hose_lags(tmp_path):
    store = lagging(tmp_path)
    assert run(tmp_path, {"6": [DPR], "5": [""]})[0]["confirmed"] == 1
    rec = store.read("SHB")
    assert rec["shares_outstanding"] == "173771864" and rec["shares_check"]["decision"] == "document"
    d = rec["shares_document"]
    assert (d["nguon"], d["other"], d["cach"]) == ("VNDirect", "86885932", "ghi_dung_so") and "shares_conflict_since" not in rec
    assert run(tmp_path, {})[0]["checked"] == 0  # settled: not asked again


def test_the_shares_distributed_are_added_to_the_lagging_sources_count(tmp_path):
    store = lagging(tmp_path, held="173771864")  # already moved by the issue's ratio
    given = "1. Tổng số cổ phiếu đã phân phối: 86.885.932 cổ phiếu"
    assert run(tmp_path, {"6": [given], "5": [""]})[0]["confirmed"] == 1
    assert store.read("SHB")["shares_document"]["cach"] == "cong_so_phan_phoi"


def test_a_document_older_than_the_latest_issue_confirms_nothing(tmp_path):
    """CMG 12/2026: HOSE's stale count is the after figure of the August notice; the 10% stock dividend went ex on 23/12."""
    store = lagging(tmp_path, [{"date": "2026-12-23", "kind": "bonus", "ratio": "1"}])
    stale = "Số lượng cổ phiếu đang lưu hành sau khi thay đổi: 86.885.932 cổ phiếu"
    out, asked = run(tmp_path, {"6": [stale], "5": [""]})
    assert out["kept"] == 1 and asked == [] and "shares_document" not in store.read("SHB")
    store = lagging(tmp_path, [{"date": "2027-01-05", "kind": "bonus", "ratio": "1"}])  # not ex yet: the document still speaks
    assert run(tmp_path, {"6": [DPR], "5": [""]})[0]["confirmed"] == 1
