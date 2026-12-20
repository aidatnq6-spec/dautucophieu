"""Text of scanned PDF pages, read on this machine: each page without a usable text layer is drawn as a greyscale image at
300 dpi (pypdfium2) and piped to Tesseract with its Vietnamese model ("vie"). Nothing is sent anywhere and nothing is written
to disk. OCR misreads digits now and then, so whatever is read this way stays a proposal the owner checks against the file.
A table scanned sideways comes out as noise, so a page that does is turned and read again (20/12/2026)."""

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


def _read_upright(read: Reader, image: bytes) -> str:
    """The page as read; when that is noise, the first turn (clockwise, as the scans seen so far need, then the other way, then
    upside down) that reads at least twice as well. No turn better: the first reading."""
    first = read(image)
    if not is_garbled(first):
        return first
    enough = max(READS, 2 * _readable(first)[0])
    for quarters in (1, 3, 2):
        try:
            text = read(_turned(image, quarters))
        except (OSError, subprocess.SubprocessError):
            continue
        if _readable(text)[0] >= enough:
            return text
    return first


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
    def read(image: bytes) -> str:
        # --psm 6: one uniform block, which keeps a table row's label and its amounts on one line.
        done = subprocess.run([exe, "stdin", "stdout", "-l", "vie", "--psm", "6"], input=image, capture_output=True, timeout=120,
                              creationflags=_NO_WINDOW)
        return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else ""
    return read


def default_reader() -> Reader | None:
    exe = find_tesseract()
    return tesseract_reader(exe) if exe else None


def _pgm(page) -> bytes:
    bitmap = page.render(scale=DPI / 72, grayscale=True)
    w, h, stride, raw = bitmap.width, bitmap.height, bitmap.stride, bytes(bitmap.buffer)
    rows = raw if stride == w else b"".join(raw[y * stride:y * stride + w] for y in range(h))
    return b"P5 %d %d 255\n" % (w, h) + rows


def with_ocr(data: bytes, pages: list[str], *, read: Reader | None, max_pages: int = MAX_OCR_PAGES,
             max_seconds: float = MAX_OCR_SECONDS, only: frozenset[int] | None = None) -> tuple[list[str], frozenset[int], list[str]]:
    """The pages with each image page's text replaced by OCR; the 0-based pages read that way; notes for the owner.
    only: read these 0-based pages, whatever their text is."""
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
                    text = future.result() if future.exception() is None else ""
                    if text.strip():
                        out[running[future]] = text
                        read_ok.add(running[future])
            for future in pending:
                future.cancel()
    finally:
        document.close()
    if len(read_ok) < len(wanted):
        notes.append(f"Nhận dạng được chữ {len(read_ok)}/{len(wanted)} trang dạng ảnh (hết thời gian hoặc trang không có chữ).")
    return out, frozenset(read_ok), notes
