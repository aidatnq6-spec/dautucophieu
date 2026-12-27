"""Text of scanned PDF pages, read on this machine: each page without a usable text layer is drawn as a greyscale image at
300 dpi (pypdfium2) and piped to Tesseract with its Vietnamese model ("vie"). Nothing is sent anywhere and nothing is written
to disk. OCR misreads digits now and then, so whatever is read this way stays a proposal the owner checks against the file.
A table scanned sideways comes out as noise, so a page that does is turned and read again (20/12/2026); a table of names has hardly a
common word even upright, so there how sure Tesseract is of its words tells the right way up."""

import os
import re
import shutil
import subprocess
import time
import unicodedata
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from functools import lru_cache
from pathlib import Path
from typing import Callable

DPI = 300
MAX_OCR_PAGES = 120
MAX_OCR_SECONDS = 240
_VIETNAMESE = re.compile("[ăâđêôơưàáạảãầấậẩẫằắặẳẵèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]", re.I)
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # no console window flashing per page
_DEFAULT_EXE = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")

Reader = Callable[[bytes], str]


def needs_ocr(text: str) -> bool:
    """A Vietnamese report page has accented letters on every line; a scan has none, or a broken font layer without them."""
    return len(_VIETNAMESE.findall(unicodedata.normalize("NFC", text))) < 20


# Words nearly every Vietnamese page of a filing has. On the 13.260 pages stored by 20/12/2026 they are 14% or more of an upright page's
# words and 5% or less of a sideways one's.
_COMMON = frozenset("cua va cac cho trong ngay nam cong ty theo khoan tai la co duoc den tien so von bao cao chinh thue loi nhuan hop tong "
                    "dau tu".split())
# Reports in English or in both languages (20/12/2026): these words count too, once a page has three different ones, so that a word the noise
# repeats does not. Matched with their accents: "thế" and "thể" are not "the".
_ENGLISH = frozenset("the of and for from with company shares group corporation financial statements report board directors general meeting "
                     "shareholders total year period tax".split())
ENGLISH_KINDS = 3
MIN_WORDS, GARBLED, READS = 40, 0.10, 0.12
# Tesseract's mean confidence in words of three letters or more, on 95 pages of 40 filings read all four ways (20/12/2026): 40 at most the
# wrong way up, 55 to 73 for tables of names scanned sideways once turned, 80 to 95 for a clean upright page.
UPRIGHT, SURE, MIN_LONG_WORDS = 50.0, 70.0, 10


def _readable(text: str) -> tuple[float, int]:
    """The share of a page's words that are common Vietnamese or English ones, and how many words it has."""
    bare = "".join(c for c in unicodedata.normalize("NFD", text.lower().replace("đ", "d")) if not unicodedata.combining(c))
    words = re.findall(r"[a-z]+", bare)
    english = [w for w in re.findall(r"[^\W\d_]+", unicodedata.normalize("NFC", text.lower())) if w in _ENGLISH]
    known = sum(w in _COMMON for w in words) + (len(english) if len(set(english)) >= ENGLISH_KINDS else 0)
    return (known / len(words) if words else 0.0), len(words)


def is_garbled(text: str) -> bool:
    """Whether a page has words but hardly a common Vietnamese or English one: usually a table scanned sideways."""
    share, words = _readable(text)
    return words >= MIN_WORDS and share < GARBLED


def _turned(image: bytes, quarters: int) -> bytes:
    """A P5 image turned clockwise by that many quarters."""
    head, raw = image.split(b"\n", 1)
    w, h = (int(x) for x in head.split()[1:3])
    for _ in range(quarters):
        raw = b"".join(raw[(h - 1) * w + x::-w] for x in range(w))
        w, h = h, w
    return b"P5 %d %d 255\n" % (w, h) + raw


def confidence(tsv: str) -> float:
    """Tesseract's mean confidence (0-100) in the words of three letters or more of its TSV output; 0 with fewer than ten of them."""
    found = []
    for line in tsv.splitlines()[1:]:
        cells = line.split("\t")
        if len(cells) > 11 and len(re.findall(r"[^\W\d_]", unicodedata.normalize("NFC", cells[11]))) >= 3:
            value = float(cells[10])
            if value >= 0:
                found.append(value)
    return sum(found) / len(found) if len(found) >= MIN_LONG_WORDS else 0.0


def _read_upright(read: Reader, image: bytes) -> tuple[str, float | None]:
    """The page as read; when that has hardly a common word and the reader is not sure of it either (read.sure, when it has one), the
    first turn (clockwise, as the scans seen so far need, then the other way, then upside down) that reads at least twice as well, or
    that the reader is sure of. No turn better: the first reading. With it, how sure the reader is when the words alone do not say."""
    first = read(image)
    if not is_garbled(first):
        return first, None
    sure = getattr(read, "sure", None)

    def how_sure(turned: bytes) -> float | None:
        try:
            return sure(turned) if sure else None
        except (OSError, subprocess.SubprocessError):
            return None
    at_first = how_sure(image)
    if at_first is not None and at_first >= UPRIGHT:
        return first, at_first
    enough = max(READS, 2 * _readable(first)[0])
    for quarters in (1, 3, 2):
        try:
            turned = _turned(image, quarters)
            text = read(turned)
        except (OSError, subprocess.SubprocessError):
            continue
        if _readable(text)[0] >= enough:
            return text, None
        if (value := how_sure(turned)) is not None and value >= UPRIGHT:
            return text, value
    return first, at_first


@lru_cache(maxsize=1)
def find_tesseract() -> str | None:
    """Tesseract with the Vietnamese model, from TESSERACT_EXE, the PATH or its usual install folder; None when absent."""
    for candidate in (os.environ.get("TESSERACT_EXE"), shutil.which("tesseract"), str(_DEFAULT_EXE)):
        if not candidate or not Path(candidate).is_file():
            continue
        try:
            langs = subprocess.run([candidate, "--list-langs"], capture_output=True, timeout=20, creationflags=_NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            continue
        if re.search(rb"^vie\s*$", langs.stdout, re.M):
            return candidate
    return None



def tesseract_reader(exe: str) -> Reader:
    def run(image: bytes, *output: str) -> str:
        # --psm 6: one uniform block, which keeps a table row's label and its amounts on one line.
        done = subprocess.run([exe, "stdin", "stdout", "-l", "vie", "--psm", "6", *output], input=image, capture_output=True, timeout=120,
                              creationflags=_NO_WINDOW)
        return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else ""

    def read(image: bytes) -> str:
        return run(image)
    read.sure = lambda image: confidence(run(image, "tsv"))
    return read


def default_reader() -> Reader | None:
    exe = find_tesseract()
    return tesseract_reader(exe) if exe else None


def _pgm(page) -> bytes:
    """The page drawn as a P5 image. Page and bitmap are closed here, on the drawing thread: left to the garbage collector they are closed
    at any moment and from any thread, and PDFium then ends the whole process (catch-up runs of 20/12/2026)."""
    try:
        bitmap = page.render(scale=DPI / 72, grayscale=True)
        try:
            w, h, stride, raw = bitmap.width, bitmap.height, bitmap.stride, bytes(bitmap.buffer)
        finally:
            bitmap.close()
    finally:
        page.close()
    rows = raw if stride == w else b"".join(raw[y * stride:y * stride + w] for y in range(h))
    return b"P5 %d %d 255\n" % (w, h) + rows


def with_ocr(data: bytes, pages: list[str], *, read: Reader | None, max_pages: int = MAX_OCR_PAGES,
             max_seconds: float = MAX_OCR_SECONDS, only: frozenset[int] | None = None,
             sure: dict[int, float] | None = None, late: set[int] | None = None) -> tuple[list[str], frozenset[int], list[str]]:
    """The pages with each image page's text replaced by OCR; the 0-based pages read that way; notes for the owner.
    only: read these 0-based pages, whatever their text is. sure, when given, is filled with how sure the reader is (0-100) of each page
    whose words alone do not say whether it was read well. late, when given, is filled with the pages time ran out on: not read, as opposed
    to read without finding a word."""
    wanted = [i for i, text in enumerate(pages) if needs_ocr(text)] if only is None else sorted(i for i in only if i < len(pages))
    if not wanted:
        return pages, frozenset(), []
    if read is None:
        return pages, frozenset(), [f"Có {len(wanted)} trang dạng ảnh nhưng máy chưa cài Tesseract kèm dữ liệu tiếng Việt (vie), nên không "
                                    "nhận dạng được chữ trên các trang đó; hãy nhập tay hoặc cài Tesseract."]
    notes = []
    if len(wanted) > max_pages:
        notes.append(f"Chỉ nhận dạng chữ {max_pages}/{len(wanted)} trang dạng ảnh đầu tiên.")
        wanted = wanted[:max_pages]
    try:
        import pypdfium2 as pdfium
        document = pdfium.PdfDocument(data)
    except Exception:
        return pages, frozenset(), ["Không vẽ được trang PDF thành ảnh để nhận dạng chữ; hãy nhập tay."]
    out, read_ok, deadline = list(pages), set(), time.monotonic() + max_seconds
    try:
        # Drawing stays on this thread (PDFium is not thread-safe); Tesseract runs as separate processes, several at a time.
        with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as pool:
            running = {}
            for i in wanted:
                if time.monotonic() > deadline:
                    break
                running[pool.submit(_read_upright, read, _pgm(document[i]))] = i
            pending = set(running)
            while pending and (left := deadline - time.monotonic()) > 0:
                done, pending = wait(pending, timeout=left, return_when=FIRST_COMPLETED)
                for future in done:
                    text, value = future.result() if future.exception() is None else ("", None)
                    if text.strip():
                        out[running[future]] = text
                        read_ok.add(running[future])
                        if sure is not None and value is not None:
                            sure[running[future]] = value
            for future in pending:
                future.cancel()
            if late is not None:
                late |= (set(wanted) - set(running.values())) | {running[f] for f in pending}
    finally:
        document.close()
    if len(read_ok) < len(wanted):
        notes.append(f"Nhận dạng được chữ {len(read_ok)}/{len(wanted)} trang dạng ảnh (hết thời gian hoặc trang không có chữ).")
    return out, frozenset(read_ok), notes
