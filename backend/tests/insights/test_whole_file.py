"""Đọc trọn một tệp quét qua nhiều lượt (owner, 27/12/2026): the pages read before the time ran out are kept for the next run."""

import pytest

import investment_agent.insights.ocr as ocr
import investment_agent.insights.pdf as pdf
from investment_agent.insights.whole_file import StillReading, read_whole

TYPED = "Đây là một trang báo cáo dài đủ chữ có dấu " * 20


def scans(monkeypatch, pages, batches, blank=frozenset()):
    """A file of these pages, whose OCR reads the next batch of pages (0-based) at each call, the rest being
    out of time but for the blank ones; the pages asked for are recorded."""
    asked, left = [], iter(batches)
    monkeypatch.setattr(pdf, "pages_or_blank", lambda data, max_pages: list(pages))

    def with_ocr(data, texts, *, read, max_pages, max_seconds, only, late):
        asked.append(sorted(only))
        got = frozenset(next(left)) & only
        late |= only - got - blank
        notes = [] if got == only else [f"Nhận dạng được chữ {len(got)}/{len(only)} trang"]
        return [f"chữ {i + 1}" if i in got else t for i, t in enumerate(texts)], got, notes
    monkeypatch.setattr(ocr, "with_ocr", with_ocr)
    return asked


def test_a_file_out_of_time_goes_on_from_the_pages_already_read(tmp_path, monkeypatch):
    asked = scans(monkeypatch, [TYPED, "", "", "", ""], [{1, 2}, {3, 4}])
    with pytest.raises(StillReading, match="2/4 trang"):
        read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path)
    assert read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path) == [TYPED, "chữ 2", "chữ 3", "chữ 4", "chữ 5"]
    assert asked == [[1, 2, 3, 4], [3, 4]]
    assert not list(tmp_path.iterdir())  # nothing left once the file is read


def test_a_run_that_reads_no_new_page_is_a_failure_and_another_file_starts_afresh(tmp_path, monkeypatch):
    asked = scans(monkeypatch, ["", "", "", ""], [{0}, set(), {0, 1, 2, 3}])
    with pytest.raises(StillReading):
        read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path)
    with pytest.raises(RuntimeError) as failed:
        read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path)
    assert not isinstance(failed.value, StillReading) and "1/4 trang" in str(failed.value)
    assert read_whole(b"b", read=lambda image: "", seconds=280, folder=tmp_path)[0] == "chữ 1" and asked[-1] == [0, 1, 2, 3]


def test_a_tenth_of_the_scanned_pages_may_have_no_words_as_before(tmp_path, monkeypatch):
    scans(monkeypatch, [""] * 10, [set(range(9))], blank={9})
    assert read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path)[9] == ""


def test_a_damaged_kept_file_is_read_again_from_the_start(tmp_path, monkeypatch):
    asked = scans(monkeypatch, ["", "", ""], [{0}, {0, 1, 2}])
    with pytest.raises(StillReading):
        read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path)
    next(tmp_path.iterdir()).write_bytes(b"broken")
    assert read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path) == ["chữ 1", "chữ 2", "chữ 3"]
    assert asked[-1] == [0, 1, 2]


def test_one_page_out_of_time_is_read_next_run_not_left_out_owner_27_12_2026(tmp_path, monkeypatch):
    asked = scans(monkeypatch, [""] * 10, [set(range(9)), {9}])
    with pytest.raises(StillReading, match="9/10 trang"):
        read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path)
    assert read_whole(b"a", read=lambda image: "", seconds=280, folder=tmp_path)[9] == "chữ 10" and asked[-1] == [9]


def test_the_first_pages_alone_keep_blank_pages_and_do_not_mix_with_the_whole_file_owner_27_12_2026(tmp_path, monkeypatch):
    """Ý kiến kiểm toán reads 20 pages: blank ones are no failure there, a file without a word is."""
    scans(monkeypatch, [""] * 4, [{0}, {1}, set()], blank={2, 3})
    first = lambda data: read_whole(data, read=lambda image: "", seconds=60, folder=tmp_path, max_pages=4, enough=0)  # noqa: E731
    with pytest.raises(StillReading):
        first(b"a")
    kept = [p.name for p in tmp_path.iterdir()]
    assert len(kept) == 1 and kept[0].endswith("-4.json.gz")
    assert first(b"a") == ["chữ 1", "chữ 2", "", ""]
    with pytest.raises(RuntimeError, match="0/4 trang"):
        first(b"b")
