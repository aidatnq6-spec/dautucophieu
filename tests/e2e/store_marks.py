"""What the browser tests' backend holds, remembered before each test and put back when Playwright retries it. Test backend only."""

from __future__ import annotations

import sqlite3
from copy import deepcopy
from pathlib import Path
from urllib.parse import parse_qs


class StoreMarks:
    """repository: the in-memory personal one; data: the run's own temporary folder."""

    def __init__(self, repository, data: Path):
        self.repository, self.data, self.kept = repository, Path(data), {}

    def _files(self) -> dict[Path, bytes]:
        return {p: _database(p) if p.suffix == ".sqlite" else p.read_bytes() for p in self.data.rglob("*") if p.is_file() and not p.name.endswith(("-journal", "-wal", "-shm"))}

    def mark(self, test: str) -> None:
        """The first mark of a test stands: a beforeAll may save something before the test itself signs in."""
        if test not in self.kept:
            self.kept[test] = (deepcopy(self.repository.store.documents), self._files())

    def restore(self, test: str) -> bool:
        if test not in self.kept:
            return False
        documents, files = self.kept[test]
        with self.repository.store._lock:
            self.repository.store.documents = deepcopy(documents)
        self.repository._revisions.clear()  # read once and kept by version: the retry saves the same versions anew
        now = self._files()
        for path in now.keys() - files.keys():
            path.unlink()
        for path, content in files.items():
            if now.get(path) != content:
                path.parent.mkdir(parents=True, exist_ok=True)
                _put_database(path, content) if path.suffix == ".sqlite" else path.write_bytes(content)
        return True

    def beside(self, app):
        """The app, with POST /e2e/mark?test= and /e2e/restore?test= answered here."""
        async def served(scope, receive, send):
            if scope["type"] != "http" or scope["path"] not in ("/e2e/mark", "/e2e/restore"):
                return await app(scope, receive, send)
            test = parse_qs(scope["query_string"].decode())["test"][0]
            done = self.restore(test) if scope["path"] == "/e2e/restore" else self.mark(test) is None
            await send({"type": "http.response.start", "status": 204 if done else 404, "headers": []})
            await send({"type": "http.response.body", "body": b""})
        return served


def _database(path: Path) -> bytes:
    """The whole database as committed, read through SQLite: the app holds the file open."""
    db = sqlite3.connect(path, timeout=10)
    try:
        return db.serialize()
    finally:
        db.close()


def _put_database(path: Path, content: bytes) -> None:
    kept, db = sqlite3.connect(":memory:"), sqlite3.connect(path, timeout=10)
    try:
        kept.deserialize(content)
        kept.backup(db)
    finally:
        db.close()
        kept.close()
