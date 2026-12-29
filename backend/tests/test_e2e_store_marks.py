"""The browser tests' store put back when a test is retried (29/12/2026): a failed test runs again, a serial file from its first test, on the same
servers, and nine files tripped over what their first attempt had saved."""

import asyncio
import re
import sqlite3
import sys
from pathlib import Path

from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

E2E = Path(__file__).parents[2] / "tests" / "e2e"
sys.path.insert(0, str(E2E))

from store_marks import StoreMarks  # noqa: E402


def _marks(tmp_path):
    repository = PersonalRepository("e2e-owner", MemoryDocumentStore())
    repository.store.documents = {"a": {"v": [1]}}
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "kept.json").write_text("one", encoding="utf-8")
    return StoreMarks(repository, tmp_path), repository


def test_a_retry_finds_the_documents_and_files_of_before_the_first_attempt(tmp_path):
    marks, repository = _marks(tmp_path)
    marks.mark("t1")
    repository.store.documents["a"]["v"].append(2)
    repository.store.documents["b"] = {}
    repository._revisions["a"] = {"v": "of the first attempt"}
    (tmp_path / "sub" / "kept.json").write_text("two", encoding="utf-8")
    (tmp_path / "new.json").write_text("x", encoding="utf-8")
    for _ in range(2):                                     # a mark serves more than one retry
        assert marks.restore("t1") is True
        assert repository.store.documents == {"a": {"v": [1]}} and repository._revisions == {}
        assert (tmp_path / "sub" / "kept.json").read_text(encoding="utf-8") == "one" and not (tmp_path / "new.json").exists()
        repository.store.documents["a"]["v"].append(3)


def test_the_first_mark_of_a_test_stands_and_an_unknown_one_is_told(tmp_path):
    marks, repository = _marks(tmp_path)
    marks.mark("t1")
    repository.store.documents["b"] = {}                   # saved by a beforeAll, before the test signs in again
    marks.mark("t1")
    assert marks.restore("t1") and "b" not in repository.store.documents
    assert marks.restore("t2") is False


def test_a_database_held_open_is_put_back_too(tmp_path):
    db = sqlite3.connect(tmp_path / "jobs.sqlite", isolation_level=None)
    db.execute("CREATE TABLE t (v)")
    marks, _ = _marks(tmp_path)
    marks.mark("t1")
    db.execute("INSERT INTO t VALUES (1)")
    assert marks.restore("t1") and db.execute("SELECT count(*) FROM t").fetchone() == (0,)
    db.execute("INSERT INTO t VALUES (2)")                 # and still takes what the app saves next
    assert db.execute("SELECT count(*) FROM t").fetchone() == (1,)
    db.close()


def _post(app, path, query=b""):
    sent = []

    async def send(message):
        sent.append(message)
    asyncio.run(app({"type": "http", "method": "POST", "path": path, "query_string": query}, None, send))
    return sent[0]["status"] if sent else None


def test_the_two_addresses_are_answered_beside_the_app(tmp_path):
    marks, repository = _marks(tmp_path)
    passed = []

    async def app(scope, receive, send):
        passed.append(scope["path"])
    beside = marks.beside(app)
    assert _post(beside, "/e2e/mark", b"test=t%201") == 204
    repository.store.documents.clear()
    assert _post(beside, "/e2e/restore", b"test=t%201") == 204 and repository.store.documents == {"a": {"v": [1]}}
    assert _post(beside, "/e2e/restore", b"test=other") == 404
    assert _post(beside, "/health") is None and passed == ["/health"]


def test_every_browser_test_file_signs_in_through_the_helper_that_marks_the_store():
    for spec in E2E.glob("*.spec.ts"):
        text = spec.read_text(encoding="utf-8")
        assert re.search(r"\bsignIn\(", text) and "INVESTMENT_E2E_SESSION" not in text, spec.name
