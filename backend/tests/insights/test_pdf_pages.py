"""pages_or_blank (Ý kiến kiểm toán, 13/12/2026): a page pypdf will not read is left blank for OCR, not the whole file lost."""

from investment_agent.insights import pdf


class Page:
    def __init__(self, text):
        self.text = text

    def extract_text(self):
        if self.text is None:
            raise RuntimeError("LimitReachedError: stream too large")  # pypdf's decompression limit (a bank's 2025 statements)
        return self.text


def test_an_unreadable_page_is_blank_and_the_others_kept(monkeypatch):
    monkeypatch.setattr(pdf, "PdfReader", lambda stream: type("R", (), {"pages": [Page("một"), Page(None), Page("ba"), Page("bốn")]})())
    assert pdf.pages_or_blank(b"x", max_pages=3) == ["một", "", "ba"]


def test_a_file_that_does_not_open_has_no_pages(monkeypatch):
    def boom(stream):
        raise ValueError("not a pdf")
    monkeypatch.setattr(pdf, "PdfReader", boom)
    assert pdf.pages_or_blank(b"x", max_pages=3) == []


def test_a_file_pypdf_will_not_open_but_pdfium_will_has_blank_pages_for_ocr(monkeypatch):
    import io

    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument.new()
    for _ in range(5):
        doc.new_page(595, 842)
    buf = io.BytesIO()
    doc.save(buf)

    def boom(stream):
        raise RuntimeError("LimitReachedError")
    monkeypatch.setattr(pdf, "PdfReader", boom)
    assert pdf.pages_or_blank(buf.getvalue(), max_pages=3) == ["", "", ""]
