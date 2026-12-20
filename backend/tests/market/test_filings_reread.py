"""Đọc lại trang nằm ngang (20/12/2026): stored filings whose pages were read sideways are read again, those pages only."""

from datetime import datetime, timezone

from investment_agent.market.filings import FilingStore, reread_garbled

NOW = datetime(2026, 12, 20, 3, 0, tzinfo=timezone.utc)
GOOD = "Lợi nhuận sau thuế của công ty trong kỳ và các khoản đầu tư tài chính theo báo cáo " * 4
BAD = "gle s x sN tì gì xỉ ox œ bsSs hy li rS PS LH dụ Lie Nghi SH bai tổ sB Ñ AI lại wm mÌ sa LH Ê SN z Ế Com am ks " * 3


def saved(tmp_path, pages, ma="VIC", doc="a" * 16, **extra):
    store = FilingStore(tmp_path / "filings")
    store.save({"ma": ma, "id": doc, "loai": "bctc", "tieu_de": "BCTC", "ngay": "2026-10-30", "nguon": f"https://x.vn/{doc}.pdf", "lay_luc": "cũ",
                "so_trang": len(pages), "ocr": len(pages), "trang_chua_doc": [], "trang": pages, **extra})
    return store


def run(tmp_path, read_pages, get_bytes=lambda url: b"pdf", **kw):
    return reread_garbled(tmp_path, get_bytes=get_bytes, read_pages=read_pages, now=NOW, sleep=lambda s: None, **kw)


def test_only_the_garbled_pages_are_read_again_and_the_rest_of_the_record_stays(tmp_path):
    store, asked = saved(tmp_path, [GOOD, BAD, "ngắn"]), []

    def read_pages(data, pages, wanted):
        asked.append((data, sorted(wanted)))
        return [GOOD if i in wanted else p for i, p in enumerate(pages)]
    out = run(tmp_path, read_pages)
    assert asked == [(b"pdf", [1])] and out == {"files": 1, "pages": 1, "fixed": 1, "errors": {}, "pending": 0}
    record = store.read("VIC", "a" * 16)
    assert record["trang"] == [GOOD, GOOD, "ngắn"] and record["lay_luc"] == "cũ" and record["nguon"] == "https://x.vn/" + "a" * 16 + ".pdf"
    assert record["doc_lai"] == {"luc": NOW.isoformat(), "trang": [2], "cach": 3}


def test_a_reading_no_better_leaves_the_page_and_the_file_is_done(tmp_path):
    store = saved(tmp_path, [BAD])
    out = run(tmp_path, lambda data, pages, wanted: list(pages))
    assert out == {"files": 1, "pages": 1, "fixed": 0, "errors": {}, "pending": 0}
    assert store.read("VIC", "a" * 16)["trang"] == [BAD]
    assert run(tmp_path, None)["files"] == 0


def test_a_readable_file_is_not_downloaded(tmp_path):
    saved(tmp_path, [GOOD, "ngắn"])
    assert run(tmp_path, None, get_bytes=None) == {"files": 0, "pages": 0, "fixed": 0, "errors": {}, "pending": 0}


def test_a_file_that_fails_or_changed_length_keeps_its_text_and_is_tried_next_time(tmp_path):
    store = saved(tmp_path, [BAD])
    saved(tmp_path, [BAD], ma="BSR", doc="b" * 16)

    def get_bytes(url):
        if "b" * 16 in url:
            raise TimeoutError("slow")
        return b"pdf"
    out = run(tmp_path, lambda data, pages, wanted: [GOOD, GOOD], get_bytes=get_bytes)
    assert out["errors"] == {"a" * 16: "error:ValueError", "b" * 16: "error:TimeoutError"} and out["fixed"] == 0
    assert store.read("VIC", "a" * 16)["trang"] == [BAD] and "doc_lai" not in store.read("VIC", "a" * 16)


def test_at_most_max_files_are_read_and_the_rest_is_counted(tmp_path):
    for ma, doc in (("VIC", "a" * 16), ("BSR", "b" * 16)):
        saved(tmp_path, [BAD], ma=ma, doc=doc)
    out = run(tmp_path, lambda data, pages, wanted: [GOOD], max_files=1)
    assert out["files"] == 1 and out["pending"] == 1


def test_a_file_read_again_before_english_was_known_is_read_once_more(tmp_path):
    store = saved(tmp_path, [GOOD, BAD], doc_lai={"luc": "2026-12-20T00:00:00+00:00", "trang": [1]})
    assert run(tmp_path, lambda data, pages, wanted: [GOOD, GOOD])["fixed"] == 1
    assert store.read("VIC", "a" * 16)["doc_lai"] == {"luc": NOW.isoformat(), "trang": [1, 2], "cach": 3}  # the pages turned before stay listed
    saved(tmp_path, [GOOD, BAD], doc_lai={"luc": "x", "trang": [], "cach": 3})
    assert run(tmp_path, None)["files"] == 0


def test_a_page_turned_by_confidence_is_replaced_and_a_sure_one_is_no_longer_hard_to_read(tmp_path):
    """20/12/2026: tables of names. 50 and over: the right way up, so the text is kept; 70 and over: read well, no warning."""
    from investment_agent.market.filings import reading
    names, rough = BAD + " Nguyễn", BAD + " Nguyen"
    store = saved(tmp_path, [BAD, BAD, BAD, GOOD])
    out = run(tmp_path, lambda data, pages, wanted: ([names, rough, "khác " + BAD, GOOD], {0: 88.0, 1: 58.0, 2: 30.0}))
    record = store.read("VIC", "a" * 16)
    assert out["fixed"] == 2 and record["trang"] == [names, rough, BAD, GOOD]
    assert record["trang_ro"] == [1] and record["doc_lai"]["trang"] == [1, 2]
    assert reading(record)["trang_kho_doc"] == [2, 3]
    assert run(tmp_path, None)["files"] == 0


def test_a_file_whose_hard_pages_are_all_sure_is_not_downloaded(tmp_path):
    store = saved(tmp_path, [BAD])
    store.save({**store.read("VIC", "a" * 16), "trang_ro": [1]})
    assert run(tmp_path, None, get_bytes=None)["files"] == 0
