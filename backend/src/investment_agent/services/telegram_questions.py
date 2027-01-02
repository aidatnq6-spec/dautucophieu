"""Câu bot chưa hiểu (Hỏi đáp qua Telegram, bước 3, 02/01/2027): the questions the bot could not read, and those the owner taught it.

Kept in data/telegram-chat/ on this machine, never in a log and never sent to an AI: unknown.json (the questions, and the chat to remind),
taught.json (a question's words -> the answer it gets) and reminded.json (the month last reminded). Teaching adds to what the bot reads by
keywords; it never changes what it already understands."""

import hashlib
import re
from datetime import datetime, timedelta, timezone

from .assistant_cards import MENU
from .assistant_words import plain
from .telegram_pairing import _read, _write

MAX_KEPT, MAX_TEXT = 200, 200
VN = timezone(timedelta(hours=7))
LABELS = {data[2:]: label for row in MENU for label, data in row} | {"margin": "Margin"}


def _words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", plain(text)))


def _id(words: str) -> str:
    return hashlib.sha256(words.encode()).hexdigest()[:12]


def _unknown(data_dir) -> dict:
    return _read(data_dir, "unknown") or {"chat": None, "items": {}}


def _taught(data_dir) -> dict:
    return _read(data_dir, "taught") or {}


def keep(data_dir, text: str, *, chat_id: int, now: datetime) -> None:
    text = text.strip()[:MAX_TEXT]
    if not (words := _words(text)):
        return
    items = _unknown(data_dir)["items"]
    had = items.pop(_id(words), None)  # asked again: back to the end, the newest
    items[_id(words)] = {"text": had["text"] if had else text, "words": words, "count": had["count"] + 1 if had else 1, "last": now.isoformat()}
    _write(data_dir, "unknown", {"chat": chat_id, "items": dict(list(items.items())[-MAX_KEPT:])})


def taught(data_dir, text: str) -> str | None:
    """The answer the owner chose for these words, alone or inside a longer question; the longest match wins."""
    asked = f" {_words(text)} "
    found = [t for t in _taught(data_dir).values() if f" {t['words']} " in asked and t["kind"] in LABELS]
    return max(found, key=lambda t: len(t["words"]))["kind"] if found else None


def _without(data_dir, item: str) -> dict | None:
    """Take a question off the waiting list."""
    log = _unknown(data_dir)
    gone = log["items"].pop(item, None)
    if gone:
        _write(data_dir, "unknown", log)
    return gone


def teach(data_dir, item: str, kind: str) -> bool:
    found = _unknown(data_dir)["items"].get(item)
    if kind not in LABELS or not found:
        return False
    _write(data_dir, "taught", {**_taught(data_dir), item: {"text": found["text"], "words": found["words"], "kind": kind}})
    _without(data_dir, item)
    return True


def drop(data_dir, item: str) -> bool:
    return _without(data_dir, item) is not None


def forget(data_dir, item: str) -> bool:
    known = _taught(data_dir)
    if known.pop(item, None) is None:
        return False
    _write(data_dir, "taught", known)
    return True


def view(data_dir) -> dict:
    """For Cài đặt: the most asked first."""
    waiting = [{"id": i, "text": u["text"], "count": u["count"], "last": u["last"]} for i, u in _unknown(data_dir)["items"].items()]
    return {"unknown": sorted(waiting, key=lambda u: (-u["count"], u["last"])), "answers": [{"kind": k, "label": v} for k, v in LABELS.items()],
            "taught": [{"id": i, "text": t["text"], "kind": t["kind"], "label": LABELS[t["kind"]]} for i, t in _taught(data_dir).items() if t["kind"] in LABELS]}


def monthly(data_dir, *, now: datetime) -> tuple[int, str] | None:
    """(chat, note) once a month from 08:00 when questions are waiting. It gives their number only. The first month is the one it started in."""
    local = now.astimezone(VN)
    month, before = f"{local:%Y-%m}", (_read(data_dir, "reminded") or {}).get("month")
    if before == month or (before is not None and local.hour < 8):
        return None
    _write(data_dir, "reminded", {"month": month})  # before it is sent: never twice
    log = _unknown(data_dir)
    if before is None or not log["items"] or log["chat"] is None:
        return None
    return log["chat"], (f"Có {len(log['items'])} câu bạn hỏi mà mình chưa hiểu.\nTrên máy, vào Cài đặt → Hỏi đáp qua Telegram để chọn câu nào cần dạy.")
