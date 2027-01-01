from datetime import date

import pytest

from investment_agent.api.auth import OwnerContext
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository
from investment_agent.services import allocation_plan
from investment_agent.services.allocation_plan import DEPLOY, cell_remind_run

OWNER, TODAY = OwnerContext("owner-1", "owner", "test"), date(2026, 12, 26)
PLAN = {"cheap_strong": 100, "cheap_weak": 70, "dear_strong": 50, "dear_weak": 50}


@pytest.fixture
def book(monkeypatch):
    repo, at = PersonalRepository("owner-1", MemoryDocumentStore()), {}
    monkeypatch.setattr(allocation_plan, "_cells", lambda d: d)
    monkeypatch.setattr(allocation_plan, "_now", lambda data_dir, cells: at.get("now"))
    seen = []

    def run(cell, sessions, ok=True, moved=False):
        at["now"] = {"cell": cell, "sessions": sessions, "since": "2026-12-01", "pe": "9.91", "median": "13.65", "scope_change": moved} if cell else None
        sent = []
        seen.append(1)
        out = cell_remind_run(repo, OWNER, data_dir=None, today=TODAY, send=lambda t: sent.append(t) or ok, request_id=f"r{len(seen)}")
        return out["sent"], sent
    return repo, run


def plan(repo):
    repo.write(OWNER, *DEPLOY, PLAN, expected_version=0, request_id="p")


def test_nothing_without_a_plan_and_the_first_cell_is_kept_quietly(book):
    repo, run = book
    assert run("cheap_weak", 50) == (False, [])
    plan(repo)
    assert run("cheap_weak", 50) == (False, []) and run(None, 0) == (False, [])
    assert run("cheap_strong", 9) == (False, [])  # not settled yet


def test_a_settled_change_is_told_once_with_the_owners_share(book):
    repo, run = book
    plan(repo)
    run("cheap_weak", 50)
    assert run("cheap_strong", 10, ok=False)[0] is False
    sent, (text,) = run("cheap_strong", 11)
    assert sent and "rẻ, tiền yếu → rẻ, tiền mạnh, từ 01/12/2026 (11 phiên)" in text and "P/E VN-Index 9,91" in text and "dùng 100% hạn mức cổ phiếu ở ô này, ô cũ 70%" in text
    assert run("cheap_strong", 12) == (False, [])


def test_a_cell_left_before_it_settled_is_never_told_and_an_equal_share_says_so(book):
    repo, run = book
    plan(repo)
    run("dear_weak", 50)
    run("cheap_weak", 4)
    assert run("dear_weak", 12) == (False, [])
    assert "dùng 50% hạn mức cổ phiếu ở ô này, vẫn như ô cũ" in run("dear_strong", 10)[1][0]


def test_a_change_read_across_the_hnx_move_says_so(book):
    repo, run = book
    plan(repo)
    run("cheap_weak", 50)
    assert "299 mã từ HNX" in run("cheap_strong", 10, moved=True)[1][0]
    assert "HNX" not in run("cheap_weak", 10)[1][0]
