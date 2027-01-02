"""The scheduled run logs that it started before anything that can stall, and logs when it finished.

On 2026-10-26 the 15:30 run was stopped by Windows (0xC000013A) before writing a single log line, so it left no trace.
"""

import re
from pathlib import Path

from investment_agent.jobs.evening import LANES

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "windows" / "run-after-close.ps1"


def lines():
    return [l.strip() for l in SCRIPT.read_text(encoding="utf-8-sig").splitlines() if l.strip() and not l.strip().startswith("#")]


def test_start_is_logged_before_env_loading_and_any_step():
    ls = lines()
    start = next(i for i, l in enumerate(ls) if "start pid=" in l)
    assert start < next(i for i, l in enumerate(ls) if l.startswith("Import-LocalEnv"))
    assert start < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step" in l)


def test_finish_is_logged_before_exit():
    ls = lines()
    assert "finish exit=" in ls[-2] and ls[-1] == "exit $runExit"


def test_market_snapshot_runs_before_the_brief_is_built():
    ls = lines()
    snap = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step brief-snapshot" in l)
    assert snap < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step scheduled-run" in l)
    assert snap > next(i for i, l in enumerate(ls) if "investment_agent.jobs.step trend-run" in l)


def test_corporate_events_are_synced_on_every_wake_up():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step events-sync" in l)
    assert step < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step scheduled-run" in l)


def test_journal_reviews_run_on_every_wake_up():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step journal-review" in l)
    assert step < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step scheduled-run" in l)


def test_drawdown_check_runs_on_every_wake_up():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step --timeout 900 portfolio-alerts" in l)
    assert step < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step scheduled-run" in l)


def test_contribution_reminder_runs_on_every_wake_up():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step wealth-alerts" in l)
    assert step < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step scheduled-run" in l)


def test_deposit_reminder_runs_on_every_wake_up():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step wealth-alerts" in l)
    assert step < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step scheduled-run" in l)


def test_the_tower_is_checked_after_prices_and_fund_navs_are_synced():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step wealth-alerts" in l)
    assert step > next(i for i, l in enumerate(ls) if "market-sync --symbols" in l)
    assert step > next(i for i, l in enumerate(ls) if "investment_agent.jobs.step fund-nav-sync" in l)
    assert step > next(i for i, l in enumerate(ls) if "investment_agent.jobs.step gold-price-sync" in l)


def test_fund_navs_are_synced_on_every_wake_up():
    assert any("investment_agent.jobs.step fund-nav-sync" in l for l in lines())


def test_thesis_lights_are_checked_on_every_wake_up():
    assert any("investment_agent.jobs.step thesis-lights" in l for l in lines())


def test_receivable_sign_alerts_follow_the_statement_refresh():
    ls = lines()
    assert next(i for i, l in enumerate(ls) if " statements-sync " in l) < next(i for i, l in enumerate(ls) if "jobs.step receivable-alerts" in l)


def test_source_alerts_follow_the_macro_update():
    ls = lines()
    assert next(i for i, l in enumerate(ls) if "jobs.step macro-sync" in l) < next(i for i, l in enumerate(ls) if "jobs.step source-alerts" in l)


def test_liquidity_alerts_follow_the_macro_update():
    """Nhắc thanh khoản và tỷ giá now goes out with the lights in one step, macro-alerts (owner, 21/11/2026)."""
    ls = lines()
    assert next(i for i, l in enumerate(ls) if "jobs.step macro-sync" in l) < next(i for i, l in enumerate(ls) if "jobs.step macro-alerts" in l)
    assert not any("jobs.step liquidity-alerts" in l or "jobs.step macro-signals" in l for l in ls)  # never two messages for one run


def test_macro_event_reminders_run_on_every_wake_up():
    assert any("investment_agent.jobs.step macro-events-remind" in l for l in lines())


def test_the_buy_plan_is_checked_on_every_wake_up():
    assert any("investment_agent.jobs.step --timeout 900 portfolio-alerts" in l for l in lines())


def test_fund_holdings_are_synced_after_the_navs():
    ls = lines()
    assert next(i for i, l in enumerate(ls) if "jobs.step fund-nav-sync" in l) < next(i for i, l in enumerate(ls) if "jobs.step fund-holdings-sync" in l)


def test_gold_prices_are_synced_on_every_wake_up():
    assert any("investment_agent.jobs.step gold-price-sync" in l for l in lines())


def test_accumulation_reminder_runs_on_every_wake_up():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step wealth-alerts" in l)
    assert step < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step scheduled-run" in l)


# On 2026-11-21 the 06:08 logon run ended with exit 1 after "start" and logged no step: under common.ps1's
# $ErrorActionPreference = 'Stop', Windows PowerShell 5.1 turns any stderr line of a native command into a terminating
# NativeCommandError, even with 2>$null, so one warning from one step stopped every step after it.
def _continue_line(ls):
    return next(i for i, l in enumerate(ls) if l.replace(" ", "").lower() == "$erroractionpreference='continue'")


def test_steps_run_with_continue_after_the_setup_that_must_stop():
    ls = lines()
    at = _continue_line(ls)
    assert next(i for i, l in enumerate(ls) if l.startswith("$python = Get-RepoPython")) < at
    assert at < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step" in l)


def test_a_step_writing_to_stderr_does_not_stop_the_run(tmp_path):
    import shutil
    import subprocess
    import sys

    if shutil.which("powershell.exe") is None:
        import pytest
        pytest.skip("Windows PowerShell only")
    common = SCRIPT.parent / "common.ps1"
    probe = tmp_path / "probe.ps1"
    probe.write_text("\n".join([
        f". '{common}'",
        lines()[_continue_line(lines())],
        f"$out = & '{sys.executable}' -c \"import sys; sys.stderr.write('warn'); print('ok')\" 2>$null",
        "\"after exit=$LASTEXITCODE $out\"",
    ]), encoding="utf-8")
    run = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(probe)],
                         capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    assert "after exit=0 ok" in run.stdout


def test_price_alert_steps_also_run_with_continue():
    alerts = SCRIPT.parent / "run-alerts.ps1"
    ls = [l.strip() for l in alerts.read_text(encoding="utf-8-sig").splitlines() if l.strip() and not l.strip().startswith("#")]
    at = _continue_line(ls)
    assert next(i for i, l in enumerate(ls) if l.startswith("$python = Get-RepoPython")) < at
    assert at < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step" in l)


# Every step goes through jobs.step (owner's choice, 21/11/2026): a time limit per step, and the last stderr line in the log.
def _script_lines(name):
    path = SCRIPT.parent / name
    return [l.strip() for l in path.read_text(encoding="utf-8-sig").splitlines() if l.strip() and not l.strip().startswith("#")]


def test_every_scheduled_step_runs_under_a_time_limit():
    for name in ("run-after-close.ps1", "run-alerts.ps1"):
        # the log's monthly move is a local file move with no source to wait on, so it is the one call outside the time limit
        calls = [l for l in _script_lines(name) if "& $python" in l and "investment_agent.jobs.log_rotate" not in l
                 and "investment_agent.jobs.evening" not in l]  # which runs each of its steps under jobs.step
        assert calls and all("-m investment_agent.jobs.step " in l for l in calls), name
        assert not any("investment_agent.cli" in l for l in _script_lines(name)), name


def test_the_slow_market_sync_gets_fifteen_minutes_and_price_alerts_stop_before_the_next_wake_up():
    ls = lines()
    assert all("jobs.step --timeout 900 market-sync" in l for l in ls if "market-sync" in l and "& $python" in l)
    alerts = [l for l in _script_lines("run-alerts.ps1") if "& $python" in l]
    assert alerts and all("jobs.step --timeout 240 " in l for l in alerts)


def test_macro_signals_run_right_after_the_macro_sync():
    """Đèn tín hiệu rủi ro vĩ mô (spec 21/11/2026): the lights are read on the figures the macro sync just stored."""
    ls = lines()
    sync = next(i for i, l in enumerate(ls) if "jobs.step macro-sync" in l)
    step = next(i for i, l in enumerate(ls) if "jobs.step macro-alerts" in l)
    assert sync < step < next(i for i, l in enumerate(ls) if "jobs.step scheduled-run" in l)


# --- 21/11/2026: nhật ký gọn hơn ---
def test_the_log_is_moved_to_its_month_once_a_run_has_started_and_before_any_step():
    ls = lines()
    rot = next(i for i, l in enumerate(ls) if "investment_agent.jobs.log_rotate" in l)
    assert next(i for i, l in enumerate(ls) if "start pid=" in l) < rot < next(i for i, l in enumerate(ls) if "investment_agent.jobs.step" in l)


ALERTS = SCRIPT.with_name("run-alerts.ps1")


def test_the_five_minute_steps_are_quiet_and_log_only_what_they_print():
    text = ALERTS.read_text(encoding="utf-8-sig")
    for step in ("price-alerts", "thesis-check", "health-check"):
        call = next(l for l in text.splitlines() if f"investment_agent.jobs.step --timeout 240 --quiet {step}" in l)
        assert call.strip().startswith("$")
    assert text.count("if ($") >= 3 and "Add-Content" in text

def test_the_personal_reminders_go_out_as_one_step():
    ls = lines()
    assert sum("investment_agent.jobs.step wealth-alerts" in l for l in ls) == 1
    for old in ("deposit-alerts", "pyramid-alerts", "loan-alerts", "contribution-remind", "accumulation-remind"):
        assert not any(f"investment_agent.jobs.step {old}" in l for l in ls), old

def test_the_stock_reminders_go_out_as_one_step_after_the_data_they_read():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step --timeout 900 portfolio-alerts --data-dir $data --calendar $calendar" in l)
    for before in ("statements-sync", "fundamentals-sync", "events-sync", "gold-price-sync"):
        assert next(i for i, l in enumerate(ls) if re.search(rf"investment_agent\.jobs\.step (--timeout \d+ )?{before}", l)) < step, before
    for old in ("buy-plan-check", "insider-alerts", "drawdown-check", "thesis-check"):
        assert not any(f"investment_agent.jobs.step {old}" in l for l in ls), old

def test_adjusted_long_prices_are_refreshed_in_the_evening_slot():
    ls = lines()
    evening = next(i for i, l in enumerate(ls) if "(Get-Date).Hour -ge 20" in l)
    step = next(i for i, l in enumerate(ls) if "jobs.step price-history-sync --data-dir $data --limit 60" in l)
    assert step > evening


def test_the_task_time_limit_leaves_room_for_filings_sync_after_the_rest_of_the_evening_run():
    # On 28/11/2026 the 20:00 run reached filings-sync at 20:16 and Windows stopped the task at its 30-minute limit,
    # so filings-sync, the backup and the finish line never ran. The evening run takes about 22 minutes without it.
    import re
    tasks = (SCRIPT.parent / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    settings = next(l for l in tasks.splitlines() if l.startswith("$settings = New-ScheduledTaskSettingsSet"))
    limit_minutes = int(re.search(r"-ExecutionTimeLimit \(New-TimeSpan -Minutes (\d+)\)", settings).group(1))
    filings_minutes = next(limit for lane in LANES.values() for limit, name, _ in lane if name == "filings-sync") / 60
    assert limit_minutes >= filings_minutes + 45


def test_the_shutdown_guard_starts_in_the_background_right_after_start():
    # Lượt chạy bị dừng (owner, 29/11/2026): Windows asks before shutting down while the run lives; it never holds the run up.
    ls = lines()
    guard = next(i for i, l in enumerate(ls) if "investment_agent.jobs.shutdown_guard" in l)
    assert next(i for i, l in enumerate(ls) if "start pid=" in l) < guard < next(i for i, l in enumerate(ls) if "log-rotate" in l)
    assert "Start-Process" in ls[guard] and "-WindowStyle Hidden" in ls[guard] and "-Wait" not in ls[guard] and "'--pid',$PID" in ls[guard]


def test_the_clear_rules_are_kept_from_this_sessions_closes_and_then_told():
    ls = lines()
    kept, prices = (next(i for i, l in enumerate(ls) if f"jobs.step {step} --data-dir $data" in l) for step in ("clear-rules-save", "price-history-sync"))
    note = next(i for i, l in enumerate(ls) if "jobs.step own-rule-alerts --data-dir $data" in l)
    assert note > kept and "own-rule-alerts exit=$LASTEXITCODE" in ls[note + 1]
    assert kept > prices and "clear-rules-save exit=$LASTEXITCODE" in ls[kept + 1]


def test_the_long_evening_steps_go_side_by_side_by_source_owner_02_01_2027():
    """In the 20:00 slot, after the fundamentals (share-docs-sync settles their counts) and before the alerts that read what they store."""
    ls = lines()
    at = lambda text: next(i for i, l in enumerate(ls) if text in l)  # noqa: E731
    lanes = at("-m investment_agent.jobs.evening --log $log --data-dir $data")
    assert at("(Get-Date).Hour -ge 20") < at("fundamentals-sync --data-dir $data --limit 8") < at("own-rule-alerts --data-dir") < lanes < at("jobs.step screen-check") < at("portfolio-alerts --data-dir")
    assert "evening-lanes exit=$LASTEXITCODE" in ls[lanes + 1]
    steps = {lane: [name for _, name, _ in steps] for lane, steps in LANES.items()}
    assert steps == {
        "vndirect": ["proprietary-sync", "foreign-sync", "index-history-sync", "general-ratios-sync", "valuation-check-sync", "esop-news-sync", "holders-sync"],
        "vietcap": ["bank-notes-sync", "company-notes-sync"],  # both ask Vietcap; the company notes wait 10 s before their first call (25/11/2026)
        "documents": ["insider-docs-sync", "share-docs-sync", "filings-sync", "audit-opinions-sync", "plans-sync"]}  # OCR: never two at once
    assert not any(f" {name} --data-dir" in l and "--catch-up" not in l for names in steps.values() for name in names for l in ls)  # nowhere twice
    limits = {name: limit for steps in LANES.values() for limit, name, _ in steps}
    assert (limits["insider-docs-sync"], limits["share-docs-sync"], limits["filings-sync"], limits["audit-opinions-sync"]) == (900, 600, 2700, 2400)


def test_statements_are_stored_before_the_fundamentals_built_from_them():
    """fundamentals-sync reads what statements-sync stores: run first, it failed for a newly watched ticker (19/12/2026) and saw a new
    quarter a night late. Báo cáo quý mới comes after both."""
    ls = SCRIPT.read_text(encoding="utf-8").splitlines()
    at = {step: next(i for i, l in enumerate(ls) if re.search(rf"jobs\.step (--timeout \d+ )?{step} ", l)) for step in ("statements-sync", "fundamentals-sync", "quarter-alerts")}
    assert at["statements-sync"] < at["fundamentals-sync"] < at["quarter-alerts"]


def test_the_statement_texts_are_read_at_the_end_of_the_morning_slot():
    """Kho toàn văn BCTC (owner, 21/12/2026): apart from the evening, after the 08:30 slot's steps, at most 30 minutes (the step gets 35)."""
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "jobs.step --timeout 2100 statement-texts-sync --data-dir $data" in l)
    guard = max(i for i in range(step) if "(Get-Date).Hour -lt 12" in ls[i])
    assert step - guard < 4 and any("statement-texts-sync exit=$LASTEXITCODE" in l for l in ls[step:step + 3])
    assert step < next(i for i, l in enumerate(ls) if "jobs.step backup --kind auto" in l)


def test_the_forecast_book_is_told_after_the_figures_are_synced():
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "investment_agent.jobs.step forecast-alerts" in l)
    assert step > next(i for i, l in enumerate(ls) if "jobs.step macro-sync" in l) and "forecast-alerts exit=" in ls[step + 1]


def test_a_season_night_has_room_for_the_figures_and_for_the_whole_run():
    """Mùa báo cáo (27/12/2026): 31 tickers in one night, 5 s each and more when connections drop, and a run that may then pass 90 minutes."""
    from investment_agent.services.system_health import RUN_LIMIT
    assert any("jobs.step --timeout 1200 fundamentals-sync" in l for l in lines())
    # rehearsed 27/12/2026 with all 59 tickers reporting in one night: 527 s for the statements, against the default 600
    assert any("jobs.step --timeout 1200 statements-sync" in l for l in lines())
    register = (SCRIPT.parent / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    after_close = next(l for l in register.splitlines() if l.startswith("$settings = "))
    assert f"-Minutes {int(RUN_LIMIT.total_seconds() // 60)})" in after_close  # Hệ thống calls a run stopped at the same limit


def test_the_morning_catches_up_on_filings_before_the_statement_texts_under_its_own_name():
    """Đọc bù văn bản (owner, 27/12/2026). Its own name in the log: a skipped morning must not hide a filings-sync failing every evening."""
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "jobs.step --timeout 1800 filings-sync --catch-up --data-dir $data" in l)
    guard = max(i for i in range(step) if "(Get-Date).Hour" in ls[i])
    assert "-lt 12" in ls[guard] and step - guard < 3
    assert "filings-catch-up exit=$LASTEXITCODE" in ls[step + 1]
    assert step < next(i for i, l in enumerate(ls) if " statement-texts-sync " in l)


def test_the_rules_of_the_course_are_checked_in_the_morning_slot():
    """Kiểm chứng quy tắc kỹ thuật (owner, 27/12/2026): about two minutes of candles once a month, apart from the crowded evening."""
    ls = lines()
    step = next(i for i, l in enumerate(ls) if "jobs.step rule-checks-sync --data-dir $data" in l)
    guard = max(i for i in range(step) if "(Get-Date).Hour" in ls[i])
    assert "-lt 12" in ls[guard] and step - guard < 3 and "rule-checks-sync exit=$LASTEXITCODE" in ls[step + 1]
