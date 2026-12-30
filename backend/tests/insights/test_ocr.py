from io import BytesIO

from pypdf import PdfWriter

from investment_agent.insights.ocr import is_garbled, needs_ocr, with_ocr

TEXT = "Ngân hàng Thương mại Cổ phần Quân đội — báo cáo tình hình tài chính hợp nhất tại ngày 30 tháng 09 năm 2026, đơn vị triệu đồng"


def _blank_pdf(pages: int) -> bytes:
    w = PdfWriter()
    for _ in range(pages):
        w.add_blank_page(width=200, height=200)
    out = BytesIO()
    w.write(out)
    return out.getvalue()


def test_a_page_needs_ocr_when_it_has_no_vietnamese_text_layer_or_a_garbled_one():
    assert needs_ocr("") and needs_ocr("   \n")
    assert needs_ocr("Ngan hang ThU'<>'ng m�i C6 ph&n Quan d9i B02a/TCTD-HN 30/09/2026")  # a scan's broken font layer
    assert not needs_ocr(TEXT)


def test_only_image_pages_are_read_by_ocr_drawn_as_greyscale_images_on_this_machine():
    seen = []

    def read(image: bytes) -> str:
        seen.append(image[:2])
        return "Nợ đủ tiêu chuẩn 1.000"
    pages, ocr, notes = with_ocr(_blank_pdf(3), [TEXT, "", ""], read=read)
    assert pages == [TEXT, "Nợ đủ tiêu chuẩn 1.000", "Nợ đủ tiêu chuẩn 1.000"] and ocr == frozenset({1, 2})
    assert seen == [b"P5", b"P5"] and notes == []  # a PGM image each, piped to the reader: no file, nothing sent anywhere


def test_without_tesseract_the_image_pages_stay_empty_and_the_owner_is_told_why():
    pages, ocr, notes = with_ocr(_blank_pdf(2), ["", ""], read=None)
    assert pages == ["", ""] and ocr == frozenset()
    assert len(notes) == 1 and "Tesseract" in notes[0] and "2 trang" in notes[0]


def test_a_text_pdf_is_not_drawn_or_read_at_all():
    def read(image: bytes) -> str:
        raise AssertionError("no OCR for a text page")
    assert with_ocr(b"not even a pdf", [TEXT], read=read) == ([TEXT], frozenset(), [])


def test_ocr_stops_at_its_page_cap_and_says_so():
    pages, ocr, notes = with_ocr(_blank_pdf(3), ["", "", ""], read=lambda image: "chữ đọc được", max_pages=2)
    assert ocr == frozenset({0, 1}) and pages[2] == ""
    assert any("2/3" in n for n in notes)


VIETNAMESE = ("Lợi nhuận sau thuế của công ty mẹ trong kỳ kế toán chín tháng kết thúc ngày ba mươi tháng chín năm nay và các khoản đầu tư "
              "tài chính theo báo cáo tình hình tài chính hợp nhất của Tập đoàn được trình bày lại cho năm trước " * 2)
GARBAGE = "gle s x sN tì gì xỉ ox œ bsSs hy li rS PS LH co có dụ Lie Nghi SH bai tổ sB La Ñ AI lại wm mÌ sa LH Ê SN z Ế Com am ks " * 3
ENGLISH = "The accompanying notes form an integral part of these consolidated financial statements for the year then ended " * 4


def _marked_pdf() -> bytes:
    """A 200 x 300 page with a black square in its bottom left corner, which a quarter turn clockwise brings to the top left."""
    from pypdf.generic import DecodedStreamObject, NameObject
    w = PdfWriter()
    page = w.add_blank_page(width=200, height=300)
    ink = DecodedStreamObject()
    ink.set_data(b"0 g 0 0 60 60 re f")
    page[NameObject("/Contents")] = w._add_object(ink)
    out = BytesIO()
    w.write(out)
    return out.getvalue()


def _corner(image: bytes) -> tuple[str, bool]:
    """The corner the black square is in, and whether the image is wider than tall."""
    head, raw = image.split(b"\n", 1)
    w, h = (int(x) for x in head.split()[1:3])
    assert len(raw) == w * h
    spots = {"top left": raw[20 * w + 20], "top right": raw[20 * w + w - 20], "bottom left": raw[(h - 20) * w + 20], "bottom right": raw[(h - 20) * w + w - 20]}
    return min(spots, key=spots.get), w > h


def test_a_page_scanned_sideways_is_turned_clockwise_and_read_again():
    seen = []

    def read(image):
        seen.append(_corner(image))
        return VIETNAMESE if seen[-1] == ("top left", True) else GARBAGE
    pages, ocr, notes = with_ocr(_marked_pdf(), [""], read=read)
    assert pages == [VIETNAMESE] and ocr == frozenset({0}) and notes == []
    assert seen == [("bottom left", False), ("top left", True)]  # upright first, and no turn is tried after one that reads


def test_a_page_scanned_the_other_way_or_upside_down_is_turned_until_it_reads():
    for right_way in (("bottom right", True), ("top right", False)):
        pages, _, _ = with_ocr(_marked_pdf(), [""], read=lambda image: VIETNAMESE if _corner(image) == right_way else GARBAGE)
        assert pages == [VIETNAMESE]


def test_a_page_no_turn_makes_readable_keeps_its_first_reading():
    pages, ocr, _ = with_ocr(_marked_pdf(), [""], read=lambda image: ENGLISH if _corner(image)[0] == "bottom left" else GARBAGE)
    assert pages == [ENGLISH] and ocr == frozenset({0})


def test_a_readable_page_or_one_with_few_words_is_read_once():
    for text in (VIETNAMESE, "Mẫu số B09 1.000 2.000", ""):
        seen = []
        with_ocr(_marked_pdf(), [""], read=lambda image: seen.append(1) or text)
        assert seen == [1]


def test_a_turn_that_fails_keeps_the_first_reading():
    def read(image):
        if _corner(image)[1]:
            raise TimeoutError("tesseract")
        return GARBAGE
    pages, ocr, _ = with_ocr(_marked_pdf(), [""], read=read)
    assert pages == [GARBAGE] and ocr == frozenset({0})


def test_only_the_pages_asked_for_are_read_whatever_their_text():
    pages, ocr, _ = with_ocr(_blank_pdf(3), ["", GARBAGE, TEXT], read=lambda image: "đọc lại", only=frozenset({1}))
    assert pages == ["", "đọc lại", TEXT] and ocr == frozenset({1})


def test_an_english_page_scanned_sideways_is_turned_too():
    """20/12/2026: GAS's, PNJ's and NT2's English reports read well once turned, but the reading was refused for having no Vietnamese."""
    pages, _, _ = with_ocr(_marked_pdf(), [""], read=lambda image: ENGLISH if _corner(image) == ("top left", True) else GARBAGE)
    assert pages == [ENGLISH]


def test_an_english_page_is_not_garbled_and_is_read_once():
    seen = []
    with_ocr(_marked_pdf(), [""], read=lambda image: seen.append(1) or ENGLISH)
    assert seen == [1] and not is_garbled(ENGLISH)


def test_a_table_heavy_page_with_both_languages_counts_the_words_of_both():
    page = "Khoan muc Balance " + "VND Alpha Beta Gamma Delta Epsilon Zeta " * 8 + "cua cong ty of the company and total"
    assert not is_garbled(page)


def test_one_english_word_again_and_again_does_not_make_noise_readable():
    assert is_garbled(GARBAGE + " of" * 40)


class _Reader:
    """Every orientation reads as a page without common words; only how sure Tesseract is tells the right one."""

    def __init__(self, sure):
        self._sure, self.read = sure, []

    def __call__(self, image):
        self.read.append(_corner(image))
        return f"{GARBAGE} {_corner(image)[0]}"

    def sure(self, image):
        return self._sure.get(_corner(image)[0], 12.0)


def test_a_sideways_table_of_names_is_turned_the_way_tesseract_is_sure_of():
    """20/12/2026: tables of related persons hold names and addresses, hardly a common word, so no turn was ever accepted."""
    sure = {}
    pages, ocr, _ = with_ocr(_marked_pdf(), [""], read=_Reader({"top left": 58.0}), sure=sure)
    assert pages == [f"{GARBAGE} top left"] and ocr == frozenset({0}) and sure == {0: 58.0}


def test_an_upright_list_of_names_is_not_turned_and_is_said_to_be_sure():
    reader, sure = _Reader({"bottom left": 88.0}), {}
    pages, _, _ = with_ocr(_marked_pdf(), [""], read=reader, sure=sure)
    assert pages == [f"{GARBAGE} bottom left"] and reader.read == [("bottom left", False)] and sure == {0: 88.0}


def test_noise_every_way_keeps_the_first_reading_and_is_not_sure():
    sure = {}
    pages, _, _ = with_ocr(_marked_pdf(), [""], read=_Reader({"bottom left": 30.0, "top left": 49.0}), sure=sure)
    assert pages == [f"{GARBAGE} bottom left"] and sure == {0: 30.0}


def test_how_sure_tesseract_is_counts_words_of_three_letters_and_needs_ten_of_them():
    from investment_agent.insights.ocr import confidence
    head = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"

    def row(conf, text):
        return f"5\t1\t1\t1\t1\t1\t0\t0\t9\t9\t{conf}\t{text}\n"
    ten = row(90, "Nguyễn") * 5 + row(70, "Phòng,") * 5
    assert confidence(head + ten + row(1, "12.345") + row(2, "Lê") + row(-1, "") + "4\t1\n") == 80.0
    assert confidence(head + row(95, "Nguyễn") * 9) == 0.0 and confidence("") == 0.0


def test_every_page_drawn_is_closed_on_the_drawing_thread(monkeypatch):
    """20/12/2026: pages left for the garbage collector were closed at any moment, from any thread, and PDFium, which takes one thread
    only, ended the whole process in the middle of the catch-up."""
    import threading

    import pypdfium2 as pdfium
    closed = []
    for kind in (pdfium.PdfPage, pdfium.PdfBitmap):
        def close(self, *args, _close=kind.close, _name=kind.__name__, **kw):
            closed.append((_name, threading.current_thread() is threading.main_thread()))
            return _close(self, *args, **kw)
        monkeypatch.setattr(kind, "close", close)
    with_ocr(_blank_pdf(3), ["", "", ""], read=lambda image: "chữ")
    assert sorted(closed) == [("PdfBitmap", True)] * 3 + [("PdfPage", True)] * 3


def test_the_pages_time_ran_out_on_are_told_apart_from_the_blank_ones_owner_27_12_2026(monkeypatch):
    from threading import Event

    import investment_agent.insights.ocr as ocr

    class Document(list):
        def close(self):
            pass
    import pypdfium2
    monkeypatch.setattr(pypdfium2, "PdfDocument", lambda data: Document([b"text", b"blank", b"slow", b"text"]))
    monkeypatch.setattr(ocr, "_pgm", lambda page: page)
    monkeypatch.setattr(ocr.os, "cpu_count", lambda: 1)  # one page at a time
    started, dropped = Event(), Event()

    def time_runs_out(running, timeout):  # while the slow page is under way, which lasts until the page after it is dropped
        next(f for f, i in running.items() if i == 3).add_done_callback(lambda f: dropped.set())
        assert started.wait(30)
    monkeypatch.setattr(ocr, "wait", time_runs_out)

    def read(image):
        if image == b"slow":
            started.set()
            assert dropped.wait(30)
        return "" if image == b"blank" else "chữ"
    late = set()
    _, done, notes = ocr.with_ocr(b"x", ["", "", "", ""], read=read, late=late)
    assert done == {0, 2} and late == {3} and notes  # the page under way when time ran out is waited for anyway, so it is kept


def test_pages_read_while_the_drawing_used_up_the_time_are_kept_owner_27_12_2026(monkeypatch):
    from threading import Event
    from types import SimpleNamespace

    import pypdfium2

    import investment_agent.insights.ocr as ocr

    class Document(list):
        def close(self):
            pass
    clock, first = [0.0], Event()   # the clock moves by drawing alone, so a busy machine changes nothing

    def draw(page):
        if page == b"b":
            assert first.wait(30)   # page 0 is under way before the time runs out
        clock[0] += 0.2
        return page

    def read(image):
        if image == b"a":
            first.set()
        return "chữ"
    monkeypatch.setattr(ocr, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    monkeypatch.setattr(pypdfium2, "PdfDocument", lambda data: Document([b"a", b"b", b"c", b"d"]))
    monkeypatch.setattr(ocr, "_pgm", draw)
    late = set()
    texts, done, _ = ocr.with_ocr(b"x", ["", "", "", ""], read=read, max_seconds=0.3, late=late)
    assert 0 in done and {2, 3} <= late and done | late == {0, 1, 2, 3} and not done & late  # page 1 may be stopped before it starts
    assert [i for i, t in enumerate(texts) if t] == sorted(done)
