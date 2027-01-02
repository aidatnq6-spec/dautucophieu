"""Which Telegram account may ask the bot (Hỏi đáp qua Telegram, 02/01/2027): paired by a one-time code made in Cài đặt and sent to the bot.

Kept in data/telegram-chat/: owner.json (the account), code.json (the waiting code, hashed) and beat.json (when the listener last looked)."""

import hashlib
import hmac
import json
import os
import re
import secrets
from datetime import datetime, timedelta
from pathlib import Path

CODE_LIFE, MAX_TRIES, SILENT_AFTER = timedelta(minutes=10), 5, timedelta(minutes=5)


def _path(data_dir, name: str) -> Path:
    return Path(data_dir) / "telegram-chat" / f"{name}.json"


def _read(data_dir, name: str) -> dict | None:
    try:
        return json.loads(_path(data_dir, name).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def _write(data_dir, name: str, value: dict) -> None:
    path = _path(data_dir, name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value), encoding="utf-8")
    os.replace(tmp, path)


def _drop(data_dir, name: str) -> None:
    _path(data_dir, name).unlink(missing_ok=True)


def _hash(salt: str, code: str) -> str:
    return hashlib.scrypt(code.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def _waiting(data_dir, now: datetime) -> dict | None:
    code = _read(data_dir, "code")
    return code if code and code["tries"] < MAX_TRIES and now <= datetime.fromisoformat(code["until"]) else None


def new_code(data_dir, *, now: datetime) -> str:
    code, salt = f"{secrets.randbelow(1_000_000):06d}", secrets.token_hex(16)
    _write(data_dir, "code", {"salt": salt, "hash": _hash(salt, code), "until": (now + CODE_LIFE).isoformat(), "tries": 0})
    return code


def try_code(data_dir, text: str, user_id: int, *, now: datetime) -> bool | None:
    """True: this account is now the owner. False: a wrong code. None: no code is waiting, or the message is not a code."""
    waiting, typed = _waiting(data_dir, now), text.strip()
    if waiting is None or not re.fullmatch(r"[0-9]{6}", typed):
        return None
    if not hmac.compare_digest(_hash(waiting["salt"], typed), waiting["hash"]):
        _write(data_dir, "code", {**waiting, "tries": waiting["tries"] + 1})
        return False
    _write(data_dir, "owner", {"user_id": user_id, "paired_at": now.isoformat()})
    _drop(data_dir, "code")
    return True


def owner_id(data_dir) -> int | None:
    owner = _read(data_dir, "owner")
    return owner["user_id"] if owner else None


def unpair(data_dir) -> None:
    _drop(data_dir, "code")
    _drop(data_dir, "owner")


def beat(data_dir, *, now: datetime) -> None:
    _write(data_dir, "beat", {"at": now.isoformat()})


def _listening(data_dir, now: datetime) -> bool:
    last = _read(data_dir, "beat")
    return last is not None and now - datetime.fromisoformat(last["at"]) <= SILENT_AFTER


def silent(data_dir, *, now: datetime) -> bool:
    """An account is paired but nothing has been listening for five minutes."""
    return owner_id(data_dir) is not None and not _listening(data_dir, now)


def ask_buttons(data_dir) -> dict | None:
    """The buttons under the brief, answered in the chat they are pressed in; None while nobody is paired."""
    from .assistant_cards import UNDER_BRIEF, keyboard
    return None if owner_id(data_dir) is None else keyboard(UNDER_BRIEF)


def status(data_dir, *, now: datetime) -> dict:
    """For Cài đặt; never the account's ID."""
    owner, code = _read(data_dir, "owner"), _waiting(data_dir, now)
    return {"paired_at": owner["paired_at"] if owner else None, "code_until": code["until"] if code else None, "listening": _listening(data_dir, now)}
