"""Lượt chạy bị dừng (owner, 29/11/2026): while an after-close run lives, Windows asks before shutting down and does not sleep when
idle. Only the parts apart from the Windows API are tested here; the shutdown screen was tried by hand (docs/plans/2026-11-29-...)."""

from datetime import datetime, timedelta, timezone

from investment_agent.jobs import shutdown_guard
from investment_agent.jobs.shutdown_guard import MAX_HOLD, main, reason_text, should_leave

STARTED = datetime(2026, 11, 29, 13, 0, tzinfo=timezone.utc)  # 20:00 in Vietnam
START = "2026-11-29T20:00:02.0011390+07:00 start pid=7"


def test_the_reason_names_the_run_start_and_its_current_step():
    lines = ["﻿" + START, "2026-11-29T20:17:00.0000000+07:00 filings-sync exit=0 {}"]
    assert reason_text(lines, STARTED) == ("Investment Agent đang chạy lượt sau phiên (bắt đầu 20:00, bước filings-sync). "
                                           "Tắt máy lúc này sẽ dừng lượt chạy giữa chừng.")


def test_the_reason_before_any_step_leaves_the_step_out():
    assert reason_text([START], STARTED) == ("Investment Agent đang chạy lượt sau phiên (bắt đầu 20:00). "
                                             "Tắt máy lúc này sẽ dừng lượt chạy giữa chừng.")


def test_the_reason_reads_only_the_newest_run_and_skips_alerts_lines():
    lines = ["2026-11-29T15:30:00.0000000+07:00 start pid=5", "2026-11-29T15:31:00.0000000+07:00 portfolio-alerts exit=0 {}", START,
             "2026-11-29T20:01:00.0000000+07:00 market-sync exit=0 {}", "2026-11-29T20:05:00.0000000+07:00 price-alerts exit=0 {}"]
    assert "bước market-sync" in reason_text(lines, STARTED)


def test_the_guard_leaves_at_once_when_its_run_is_gone():
    assert should_leave(run_alive=False, started=STARTED, now=STARTED)


def test_the_guard_stays_while_the_run_lives_and_leaves_after_100_minutes():
    assert MAX_HOLD == timedelta(minutes=100)
    assert not should_leave(run_alive=True, started=STARTED, now=STARTED + timedelta(minutes=99))
    assert should_leave(run_alive=True, started=STARTED, now=STARTED + timedelta(minutes=100))


def test_main_never_fails_the_run(tmp_path, monkeypatch):
    monkeypatch.setattr(shutdown_guard, "run_alive", lambda pid: False)
    assert main(["--pid", "0", "--log", str(tmp_path / "missing.log")]) == 0
