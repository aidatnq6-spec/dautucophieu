"""Warm-up after a restart: the first page view used to pay for opening the Firestore connection and reading the market files. Once the
app answers, it opens its main pages itself with signed loopback requests (responses are discarded and stay on this machine), and every
20 minutes it reads one small record so the connection and its token stay open, and works the slow board out again if prices changed; the evening run's new board makes it do so at once. Never raises: a failure only means a slower first view."""

import hashlib
import hmac
import secrets
import threading
import time
import uuid
from pathlib import Path

from .auth import InternalAuthSettings, OwnerContext

BASE = "http://127.0.0.1:8000"
# The main pages' calls: each is answered once so the app learns which records it reads (one batch next time) and the price files
# it parses are kept in memory before the owner's first view.
# Over ten seconds of work when the prices are new, and the web gives up after fifteen (31/12/2026).
BOARD_PATHS = ("/internal/screener", "/internal/trend/clear-rules")
WARM_PATHS = ("/internal/glance", "/internal/overview", "/internal/equity-budget", "/internal/earnings", "/internal/passive-income",
              "/internal/contributions", "/internal/deposit-book", "/internal/theses", "/internal/performance", "/internal/month-bridge",
              "/internal/asset-map", "/internal/performance-daily", "/internal/held-charts", "/internal/watchlist", "/internal/watchlist/quadrant",
              "/internal/funds", "/internal/fairvalue", "/internal/concentration", "/internal/wealth-check", "/internal/phase-stocks",
              "/internal/monthly-check",  # after fairvalue, whose board it reads
              *BOARD_PATHS)  # last: the others are quick
KEEP_ALIVE_SECONDS = 20 * 60
LOOK_SECONDS = 15
STARTUP_WAIT_SECONDS = 60


def signed_headers(settings: InternalAuthSettings, method: str, target: str, *, now: float, body: bytes = b"") -> dict[str, str]:
    timestamp, nonce, correlation = str(int(now)), secrets.token_hex(16), str(uuid.uuid4())
    canonical = "\n".join(["v1", timestamp, nonce, settings.owner_uid, "owner", correlation, method, target, hashlib.sha256(body).hexdigest()])
    return {"authorization": f"Bearer {settings.token}", "x-owner-uid": settings.owner_uid, "x-owner-role": "owner", "x-correlation-id": correlation,
            "x-request-timestamp": timestamp, "x-request-nonce": nonce,
            "x-request-signature": hmac.new(settings.hmac_secret.encode(), canonical.encode(), hashlib.sha256).hexdigest()}


def warm_once(settings: InternalAuthSettings, *, get, clock=time.time, base: str = BASE, paths: tuple[str, ...] = WARM_PATHS) -> int:
    """Open each page once; the number that answered 200."""
    ok = 0
    for path in paths:
        try:
            response = get(base + path, headers=signed_headers(settings, "GET", path, now=clock()))
            ok += response.status_code == 200
        except Exception:  # noqa: BLE001 - warming is best effort
            pass
    return ok


def keep_alive(repo, owner_uid: str) -> bool:
    """One small read (a head and, the first time, its revision) to keep the Firestore connection open."""
    if repo is None:
        return False
    try:
        repo.read(OwnerContext(owner_uid, "owner", "warmup"), "settings", "portfolio")
        return True
    except Exception:  # noqa: BLE001 - best effort
        return False


def refresh(settings: InternalAuthSettings, repo, *, get, base: str = BASE) -> None:
    keep_alive(repo, settings.owner_uid)
    warm_once(settings, get=get, base=base, paths=BOARD_PATHS)


def wait_for_board(data_dir: Path | None, *, sleep=time.sleep) -> None:
    """Until clear-rules-save has written a board (its folder changes, right after the new prices of the 20:00 run), at most KEEP_ALIVE_SECONDS."""
    from investment_agent.market.clear_rules import FOLDER

    def seen():
        try:
            return None if data_dir is None else (Path(data_dir) / FOLDER).stat().st_mtime_ns
        except OSError:
            return None
    before = seen()
    for _ in range(KEEP_ALIVE_SECONDS // LOOK_SECONDS):
        sleep(LOOK_SECONDS)
        if seen() != before:
            return


def start(settings: InternalAuthSettings, repo, *, data_dir: Path | None = None, base: str = BASE) -> threading.Thread:
    """A daemon thread: wait for the app to answer, warm the pages, then keep the connection open."""
    import httpx

    def run():
        with httpx.Client(timeout=60) as client:
            for _ in range(STARTUP_WAIT_SECONDS):
                try:
                    if client.get(base + "/health").status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(1)
            warm_once(settings, get=client.get, base=base)
            while True:
                wait_for_board(data_dir)
                refresh(settings, repo, get=client.get, base=base)
    thread = threading.Thread(target=run, name="warmup", daemon=True)
    thread.start()
    return thread
