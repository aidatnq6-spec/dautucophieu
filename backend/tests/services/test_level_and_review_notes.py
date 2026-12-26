"""Nhắc khi cấp độ tài chính đổi, and Nhắc rà soát 6 tháng in January and July (spec 2026-12-26, mục 5). Made-up figures."""

from datetime import date, datetime, timezone

import pytest

from investment_agent.api.auth import OwnerContext
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository
from investment_agent.services import financial_level as fl
from investment_agent.services import plan_review as pr

OWNER = OwnerContext("owner-1", "owner", "test")


@pytest.fixture
def book(monkeypatch):
    repo, now = PersonalRepository("owner-1", MemoryDocumentStore()), {"level": 5, "in_debt": False, "status": "ok", "next": 6}
    monkeypatch.setattr(fl, "_compute", lambda *a, **k: dict(now))
    sent = []

    def run(day, level, *, ok=True, **more):
        now.update(level=level, status="ok" if level else "unknown", **more)
        return fl.level_snapshot_run(repo, OWNER, data_dir=None, market=None, now=datetime(2027, 3, day, 2, tzinfo=timezone.utc), request_id=f"r{day}-{len(sent)}",
                                     send=lambda t: ok and (sent.append(t) or True))
    return run, sent


def test_the_first_level_is_only_kept_and_a_change_is_told_on_its_second_day(book):
    run, sent = book
    run(1, 5)
    assert run(2, 6)["told"] is False and sent == []
    assert run(3, 6)["told"] is True
    assert sent == ["Cấp độ tài chính 03/03/2027\nLên cấp 6: Độc lập tài chính (trước là cấp 5).\nXem điều kiện từng cấp ở Hồ sơ → Dòng tiền & mục tiêu. So sánh, không phải khuyến nghị."]
    run(4, 6)
    assert len(sent) == 1


def test_a_level_that_goes_back_the_next_day_is_not_told(book):
    run, sent = book
    for day, level in ((1, 5), (2, 6), (3, 5), (4, 6), (5, 5)):
        run(day, level)
    assert sent == []


def test_a_fall_says_the_debt_and_the_condition_to_look_at_without_amounts(book):
    run, sent = book
    run(1, 5)
    run(2, 3, in_debt=True, next=5)
    run(3, 3)
    assert "Xuống cấp 3: Ổn định tài chính, còn nợ (trước là cấp 5)." in sent[0] and "Điều kiện chưa đạt gần nhất: cấp 5" in sent[0]


def test_a_note_not_sent_is_tried_again_and_a_day_without_a_level_changes_nothing(book):
    run, sent = book
    run(1, 5), run(2, 6)
    assert run(3, 6, ok=False)["told"] is False
    run(4, None)
    assert run(5, 6)["told"] is True and len(sent) == 1


def test_months_kept_before_this_was_added_start_from_the_last_of_them(book):
    run, sent = book
    run(1, 5)
    repo_months = {"2027-02": {"level": 4, "in_debt": False, "taken_on": "2027-02-28"}}
    assert fl.told_level({"months": repo_months}) == 4 and fl.told_level({"months": repo_months, "told": 5}) == 5 and fl.told_level({}) is None


def review(monkeypatch, value):
    monkeypatch.setattr(pr, "half_review_view", lambda *a, **k: value)
    repo, sent = PersonalRepository("owner-1", MemoryDocumentStore()), []

    def run(day, ok=True):
        return pr.review_remind_run(repo, OWNER, data_dir=None, today=day, send=lambda t: ok and (sent.append(t) or True), request_id=f"r{day}{ok}")
    return run, sent


def test_the_review_is_reminded_once_in_january_and_once_in_july(monkeypatch):
    run, sent = review(monkeypatch, {"status": "ok", "verdict": "goal", "months": ["2026-07"] * 6})
    assert run(date(2026, 12, 31)) == {"due": None, "sent": False} and run(date(2027, 1, 1), ok=False)["sent"] is False
    assert run(date(2027, 1, 2))["sent"] is True and run(date(2027, 1, 20))["sent"] is False and run(date(2027, 2, 1))["due"] is None
    assert run(date(2027, 7, 1))["sent"] is True and len(sent) == 2
    assert sent[0].startswith("Rà soát 6 tháng 02/01/2027\nThấp hơn kế hoạch, phần lớn do thị trường: nên xem lại mục tiêu hoặc thời hạn.")


def test_the_review_waits_for_last_months_index_but_not_for_the_owners_own_figures(monkeypatch):
    run, sent = review(monkeypatch, {"status": "missing", "reason": "no_index"})
    assert run(date(2027, 1, 1)) == {"due": "2027-01", "sent": False} and sent == []
    assert run(date(2027, 1, 6))["sent"] is True and "chưa tính được" in sent[0]  # five days on, reminded anyway
    run, sent = review(monkeypatch, {"status": "missing", "reason": "no_ledger"})
    assert run(date(2027, 1, 1)) == {"due": None, "sent": False}  # nothing to review


def test_the_scheduled_run_calls_both(monkeypatch, tmp_path, capsys):
    import json
    from investment_agent import cli
    repo = PersonalRepository("owner-1", MemoryDocumentStore())
    monkeypatch.setattr(cli, "_scheduled_telegram", lambda d: (lambda t: True, repo, OWNER))
    monkeypatch.setattr(cli, "_today", lambda: date(2027, 1, 6))
    assert cli.wealth_alerts_cli(tmp_path) == 0
    runs = json.loads(capsys.readouterr().out)["runs"]
    assert runs["level"]["reason"] == "unknown" and runs["half_review"] == {"due": None, "sent": False}  # nothing entered, no ledger
