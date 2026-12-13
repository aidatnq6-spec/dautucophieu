"""Text per page from a PDF (pypdf). Image-only or unreadable files give no pages; no OCR."""

from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PdfReadError


def extract_pages(data: bytes, *, max_pages: int = 60) -> list[str]:
    try:
        reader = PdfReader(BytesIO(data))
        return [(page.extract_text() or "") for page in reader.pages[:max_pages]]
    except (PdfReadError, ValueError, KeyError, TypeError):
        return []


def pages_or_blank(data: bytes, *, max_pages: int) -> list[str]:
    """Like extract_pages, but a page pypdf fails on (a stream over its decompression limit) is "" so OCR can read it, instead of the
    whole file failing (Ý kiến kiểm toán, 13/12/2026). A file pypdf cannot open but PDFium can (the one OCR draws with) has blank
    pages for OCR; a file neither opens has no pages."""
    try:
        reader = PdfReader(BytesIO(data))
        pages = reader.pages[:max_pages]
    except Exception:  # noqa: BLE001 - pypdf cannot open it
        try:
            import pypdfium2 as pdfium
            document = pdfium.PdfDocument(data)
            try:
                return [""] * min(len(document), max_pages)
            finally:
                document.close()
        except Exception:  # noqa: BLE001 - not a readable PDF
            return []
    out = []
    for page in pages:
        try:
            out.append(page.extract_text() or "")
        except Exception:  # noqa: BLE001 - this page only
            out.append("")
    return out
