from datetime import date

from investment_agent.api.auth import OwnerContext
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository
from investment_agent.services.portfolio_process import STEPS, process_remind_run

OWNER = OwnerContext("owner-1", "owner", "test")


def setup(marks, months=None, version=0, repo=None):
    repo = repo or PersonalRepository("owner-1", MemoryDocumentStore())
    repo.write(OWNER, *STEPS, {"months": months or {}, "marks": marks}, expected_version=version, request_id=f"s{version}")
    return repo


def run(repo, today, ok=True):
    sent = []
    out = process_remind_run(repo, OWNER, today=today, send=lambda t: sent.append(t) or ok, request_id=f"r-{today}-{ok}")
    return out, sent


def test_an_overdue_step_is_told_once_and_steps_never_done_are_not():
    repo = setup({"evaluate": "2026-01-10", "macro": "2026-06-01"})
    assert run(repo, date(2026, 7, 10)) == ({"due": 0, "sent": False}, [])  # the due day itself is still in time
    out, (text,) = run(repo, date(2026, 7, 11))
    assert out == {"due": 1, "sent": True}
    assert "7. Đánh giá hiệu quả: lần gần nhất 10/01/2026, hạn 10/07/2026" in text and "vĩ mô" not in text and "Xác định mục tiêu" not in text
    assert run(repo, date(2026, 7, 12))[1] == []
    assert "2. Dựng kịch bản vĩ mô" in run(repo, date(2026, 12, 2))[1][0]  # only the newly overdue one


def test_a_step_done_again_is_told_again_when_it_lapses():
    repo = setup({"evaluate": "2026-01-10"})
    assert run(repo, date(2026, 7, 11))[1]
    setup({"evaluate": "2026-07-12"}, version=1, repo=repo)
    assert run(repo, date(2026, 12, 1))[1] == []
    assert "hạn 12/01/2027" in run(repo, date(2027, 1, 13))[1][0]


def test_a_note_not_sent_is_tried_again():
    repo = setup({"evaluate": "2026-01-10"})
    assert run(repo, date(2026, 7, 11), ok=False)[0] == {"due": 1, "sent": False}
    assert run(repo, date(2026, 7, 11))[0] == {"due": 1, "sent": True}
