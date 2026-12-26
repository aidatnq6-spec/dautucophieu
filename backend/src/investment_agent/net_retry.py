"""One more try when Windows refuses a new connection with WinError 10055.

Each time Windows' temporary ports run past 65535 and start again at 49152 it refuses exactly one socket (15 of 15 rounds measured on
26/12/2026, 1 to 3 rounds a day here); trying again at once always worked, on the same socket too. The refusal comes before anything is
sent, so nothing is sent twice. Any other error, and a second refusal, is raised as before.

Covers what opens its sockets in Python: httpx, urllib3 (Google sign-in), smtplib, event loops. Firestore's gRPC opens its own in C and
is not reached. The web server has the same retry in apps/web/src/lib/server/net-retry.ts.

`install()` is called where the API and the CLI start (`if __name__ == "__main__"`), never on import. The MCP servers only read files in
data/ and may not import it (test_public_tools)."""

from __future__ import annotations

import socket
from datetime import datetime
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

WSAENOBUFS = 10055
LOG = Path(__file__).resolve().parents[3] / "logs" / "net-retry.log"
Note = Callable[[str, bool], None]


def log_to(path: Path, process: str) -> Note:
    """Adds one line per retry: time, program, outcome. No address: the log only has to show how often it happens."""
    def note(what: str, ok: bool) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).isoformat(timespec="seconds")
            with path.open("a", encoding="utf-8") as out:
                out.write(f"{now} {process} {WSAENOBUFS} {what} retry={'ok' if ok else 'failed'}\n")
        except OSError:
            pass  # the connection matters more than its log line
    return note


def retry_once(call, what: str, note: Note | None = None):
    def retrying(*args, **kwargs):
        try:
            return call(*args, **kwargs)
        except OSError as exc:
            if getattr(exc, "winerror", None) != WSAENOBUFS:
                raise
        ok = True  # any other error (still connecting, nobody listening) means Windows gave the socket this time
        try:
            return call(*args, **kwargs)
        except OSError as exc:
            ok = getattr(exc, "winerror", None) != WSAENOBUFS
            raise
        finally:
            if note:
                note(what, ok)
    retrying.net_retry = True
    return retrying


def install(process: str | None = None) -> None:
    """Wraps every connect and socket pair of this program; with a name, each retry is logged to logs/net-retry.log."""
    if getattr(socket.socket.connect, "net_retry", False):
        return
    note = log_to(LOG, process) if process else None
    socket.socket.connect = retry_once(socket.socket.connect, "connect", note)
    socket.socketpair = retry_once(socket.socketpair, "socketpair", note)
