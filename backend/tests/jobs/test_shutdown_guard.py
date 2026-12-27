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


def test_the_guard_stays_while_the_run_lives_and_leaves_after_130_minutes():
    assert MAX_HOLD == timedelta(minutes=130)
    assert not should_leave(run_alive=True, started=STARTED, now=STARTED + timedelta(minutes=129))
    assert should_leave(run_alive=True, started=STARTED, now=STARTED + timedelta(minutes=130))


def test_main_never_fails_the_run(tmp_path, monkeypatch):
    monkeypatch.setattr(shutdown_guard, "watch_run", lambda pid: lambda: False)
    assert main(["--pid", "0", "--log", str(tmp_path / "missing.log")]) == 0


def test_a_tick_that_raises_leaves_rather_than_holding_the_machine():
    # an exception inside the window's timer is swallowed by ctypes; the guard must leave, never hold on until it is killed (review)
    def broken():
        raise RuntimeError("boom")
    assert shutdown_guard.tick_leaves(broken, started=STARTED, now=STARTED)
    assert not shutdown_guard.tick_leaves(lambda: True, started=STARTED, now=STARTED)
    assert shutdown_guard.tick_leaves(lambda: True, started=STARTED, now=STARTED + MAX_HOLD)


def test_the_run_is_watched_through_one_handle_kept_from_the_start():
    # a handle pins the process, so a pid Windows hands to another process after the run is not mistaken for it (review)
    import subprocess
    import sys
    import pytest
    if sys.platform != "win32":
        pytest.skip("Windows only")
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        alive = shutdown_guard.watch_run(child.pid)
        assert alive() is True
    finally:
        child.kill()
        child.wait()
    assert alive() is False
    assert shutdown_guard.watch_run(0)() is False


def test_the_machine_is_held_for_as_long_as_the_task_may_run():
    from investment_agent.services.system_health import RUN_LIMIT
    assert MAX_HOLD > RUN_LIMIT  # 90 minutes became 120 on 27/12/2026 while the guard still left after 100
