"""Nghe giọng nói trên máy (owner, 02/01/2027, docs/superpowers/specs/2027-01-02-nghe-giong-noi-design.md): a recording becomes a typed question.

Whisper runs on this machine's graphics card in a process of its own (investment_agent.speech_worker): a failing card does not take the app down, and
the memory is given back after IDLE seconds without a question. The sound is never written to a file, never logged and never sent out.

A ticker spelled aloud is often written down wrongly ("vờ hờ mở" for VHM), so each watched ticker is weighed against the sound. Measured 02/01/2027 with the
Windows voice on VN30 among 70 tickers: a wrong ticker led the next one by 5.6 at most, also when the one said was not in the list; so a lead from LEAD is taken,
a smaller one is asked. Plain questions fitted their own words better than any ticker by 9 to 17; an unread ticker by up to 12.2."""

import json
import logging
import queue
import re
import subprocess
import sys
import threading

from .assistant_words import QUESTIONS, find_symbol, plain

log = logging.getLogger(__name__)
LEAD, MAX_GAP, CHOICES, SHORT = 6.0, 12.5, 6, 6
IDLE, TIMEOUT = 600.0, 50.0
# What may come before a ticker, longest first.
STARTS = ("ket qua kinh doanh", "loi nhuan", "luan diem", "kich ban", "dinh gia", "chi bao", "su kien", "bao cao", "co tuc", "gia")
# Too short to tell a question from a letter's name without accents ("lờ", "pê").
LETTERS = frozenset(("lo", "lai", "loi", "pe", "pb"))
ASKED = tuple(w for _, words in QUESTIONS for w in words if w not in LETTERS)
INVENTED = ("subscribe", "cam on cac ban da theo doi")  # what Whisper makes up from a short sound
REPAIRS = ((re.compile(r"\bm[aăáắặ][ck]\s*[vgzd]in\b", re.I), "margin"), (re.compile(r"\bc[uủ] tức\b", re.I), "cổ tức"),
           (re.compile(r"\bđóng hạ(n|ng)?\b", re.I), "đáo hạn"))


class NotHeard(Exception):
    """The listener gave no answer; the message names the kind of failure only."""


def tidy(heard: str) -> str:
    text = re.sub(r"\b(\w)[.-](?=\w\b)", r"\1", " ".join(heard.split())).strip(" .,?!…")
    for pattern, right in REPAIRS:
        text = pattern.sub(right, text)
    return text


def _has(t: str, words) -> bool:
    return any(re.search(rf"(?<![a-z0-9]){re.escape(w)}(?![a-z0-9])", t) for w in words)


def start_of(heard: str, symbols) -> str | None:
    """The words before a ticker that was not read ("" when it may be all there is); None when what was heard stands as it is."""
    t = plain(tidy(heard))
    if not t or find_symbol(heard, symbols):
        return None
    if _has(t, INVENTED):
        return ""
    start = next((w for w in STARTS if t == w or t.startswith(w + " ")), None)
    if start:
        rest = t[len(start):].strip()
        asks = _has(rest, ASKED) or _has(t, [w for w in ASKED if w.startswith(start + " ")])
        return None if not rest or asks else " ".join(heard.split()[:len(start.split())])
    return None if _has(t, ASKED) or len(t.split()) > SHORT else ""


def decide(heard: str, start: str, ranked: list[tuple[str, float]], own: float) -> dict:
    """ranked: each ticker with how well "start ticker" fits the sound, best first; own: how well the words heard fit it."""
    say = lambda symbol: f"{start} {symbol}".strip()  # noqa: E731
    if not ranked or own - ranked[0][1] > MAX_GAP:
        return {"text": heard, "choices": []}
    if len(ranked) == 1 or ranked[0][1] - ranked[1][1] < LEAD:
        return {"text": heard, "choices": [{"symbol": s, "text": say(s)} for s, _ in ranked[:CHOICES]]}
    return {"text": say(ranked[0][0]), "choices": []}


class Ears:
    """The listener process: started by the first recording (or warm), one question at a time, stopped when idle or when it fails."""

    def __init__(self, command: list[str] | None = None, *, timeout: float = TIMEOUT, idle: float = IDLE):
        self._command, self._timeout, self._idle = command or [sys.executable, "-W", "ignore", "-m", "investment_agent.speech_worker"], timeout, idle
        self._lock, self._process, self._lines, self._timer = threading.Lock(), None, None, None

    @property
    def running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def _start(self) -> None:
        if self.running:
            return
        self._process = process = subprocess.Popen(self._command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
                                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self._lines = lines = queue.Queue()

        def follow():
            for line in process.stdout:
                lines.put(line)
            lines.put(None)
        threading.Thread(target=follow, daemon=True).start()

    def _rest(self) -> None:
        """Count the idle time from now."""
        if self._timer:
            self._timer.cancel()
        self._timer = threading.Timer(self._idle, self.stop)
        self._timer.daemon = True
        self._timer.start()

    def _end(self) -> None:
        process, self._process = self._process, None
        if process is not None:
            process.kill()
            process.wait(10)

    def warm(self) -> None:
        """Load the model while the owner is still speaking."""
        if self._lock.acquire(blocking=False):
            try:
                self._start()
                self._rest()
            except OSError as exc:
                log.warning("speech listener not started: %s", type(exc).__name__)
            finally:
                self._lock.release()

    def listen(self, audio: str, symbols) -> dict:
        """audio: the recording in base64. Raises NotHeard."""
        with self._lock:
            try:
                self._start()
                self._process.stdin.write(json.dumps({"audio": audio, "symbols": list(symbols)}) + "\n")
                self._process.stdin.flush()
                line = self._lines.get(timeout=self._timeout)
                result = json.loads(line) if line else {"error": "stopped"}
                if "text" not in result:
                    raise NotHeard(str(result.get("error")))
            except (OSError, ValueError, TypeError, queue.Empty, NotHeard) as exc:
                self._end()
                log.warning("speech not heard: %s", exc if isinstance(exc, NotHeard) else type(exc).__name__)
                raise NotHeard(type(exc).__name__) from None
            self._rest()
            return result

    def stop(self) -> None:
        with self._lock:
            self._end()
