"""update-app.ps1 keeps the running app on main's code, also after a merge made on this machine (26/11/2026).

That evening the app kept serving a 16:36 build while verify.ps1 had rebuilt apps/web/.next at 18:44 under it, and the merged commit
was already on origin/main, so update-app saw nothing new and never restarted: /research pages hung or failed to load.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts" / "windows"


def code_lines(name):
    text = (SCRIPTS / name).read_text(encoding="utf-8-sig")
    return [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]


def deployed(web: Path, head: str) -> str:
    if shutil.which("powershell.exe") is None:
        pytest.skip("Windows PowerShell only")
    probe = web.parent / "probe.ps1"
    probe.write_text(f". '{SCRIPTS / 'common.ps1'}'\nTest-WebDeployed '{web}' '{head}'\n", encoding="utf-8")
    run = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(probe)],
                         capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return run.stdout.strip()


def test_the_web_build_counts_as_deployed_only_when_update_app_built_this_commit(tmp_path):
    web = tmp_path / "web"
    (web / ".next").mkdir(parents=True)
    assert deployed(web, "abc") == "False"  # built by someone else (verify.ps1, a manual build): the marker is gone
    (web / ".next" / "deployed-commit").write_text("abc\n", encoding="ascii")
    assert deployed(web, "abc") == "True"
    assert deployed(web, "def") == "False"  # merged on this machine: HEAD moved past what is running


def test_nothing_new_on_origin_still_rebuilds_and_restarts_when_the_build_is_not_this_commit():
    ls = code_lines("update-app.ps1")
    same = next(i for i, l in enumerate(ls) if l.startswith("if ($old -eq $new "))
    assert "Test-WebDeployed" in ls[same] and "return" in ls[same]
    build = next(i for i, l in enumerate(ls) if "Invoke-Native 'build'" in l)
    marker = next(i for i, l in enumerate(ls) if "deployed-commit" in l and "Set-Content" in l)
    restart = next(i for i, l in enumerate(ls) if "stop-app.ps1" in l)
    assert build < marker < restart


def test_an_update_also_restarts_the_remote_mcp_after_the_app():
    # 28/11/2026: three merges reached the API and web, but the remote MCP for claude.ai kept serving the code it loaded at logon
    ls = code_lines("update-app.ps1")
    start = next(i for i, l in enumerate(ls) if "start-app.ps1" in l)
    mcp = next(i for i, l in enumerate(ls) if "restart-mcp-remote.ps1" in l)
    assert start < mcp


def test_the_remote_mcp_restart_stops_the_task_and_its_server_then_starts_it_and_skips_without_a_task():
    ls = code_lines("restart-mcp-remote.ps1")
    text = "\n".join(ls)
    find = next(i for i, l in enumerate(ls) if "Get-ScheduledTask" in l and "InvestmentAgent-McpRemote" in text)
    skip = next(i for i, l in enumerate(ls) if "Disabled" in l and "return" in l)
    stop = next(i for i, l in enumerate(ls) if "Stop-ScheduledTask" in l)
    kill = next(i for i, l in enumerate(ls) if "investment_agent\.mcp_remote" in l)
    begin = next(i for i, l in enumerate(ls) if "Start-ScheduledTask" in l)
    assert find < skip < stop < kill < begin
    assert "Stop-Process" in text and "ErrorAction SilentlyContinue" in ls[find]


def retried(tmp_path, fails: int) -> list[str]:
    """Invoke-NativeRetry on a command that fails `fails` times with git's fatal line on stderr, then succeeds."""
    if shutil.which("powershell.exe") is None:
        pytest.skip("Windows PowerShell only")
    count = tmp_path / "count.txt"
    count.write_text("0", encoding="ascii")
    probe = tmp_path / "probe.ps1"
    probe.write_text(f""". '{SCRIPTS / 'common.ps1'}'
$ErrorActionPreference = 'Continue'
$r = Invoke-NativeRetry {{ $n = [int](Get-Content '{count}'); Set-Content '{count}' ($n + 1)
  if ($n -lt {fails}) {{ cmd /c "echo fatal: unable to access 'https://github.com/x/y.git/': Could not resolve host: github.com 1>&2 & exit 128" }} else {{ cmd /c "exit 0" }} }} -Wait 0
"exit=$($r.Exit)"
$r.Failures
""", encoding="utf-8")
    run = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(probe)],
                         capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return [l for l in run.stdout.splitlines() if l.strip()]


def test_a_failed_fetch_is_tried_again_and_git_s_own_line_is_kept_for_the_log(tmp_path):
    # 21/12/2026: "fetch exit=128" five times since November, always fine on the next run, and 2>$null had thrown git's reason away
    assert retried(tmp_path, 0) == ["exit=0"]
    once = retried(tmp_path, 1)
    assert once[0] == "exit=0" and once[1:] == ["exit=128 fatal: unable to access 'https://github.com/x/y.git/': Could not resolve host: github.com"]
    twice = retried(tmp_path, 2)
    assert twice[0] == "exit=128" and len(twice) == 3


def test_update_app_fetches_through_the_retry_and_logs_every_failed_try():
    ls = code_lines("update-app.ps1")
    fetch = next(i for i, l in enumerate(ls) if "git fetch" in l)
    assert "Invoke-NativeRetry" in ls[fetch] and "2>$null" not in ls[fetch]
    assert any("Failures" in l and "Write-Log" in l for l in ls[fetch:fetch + 4])


def lock_probe(tmp_path, name: str, script: str) -> subprocess.Popen:
    if shutil.which("powershell.exe") is None:
        pytest.skip("Windows PowerShell only")
    probe = tmp_path / f"{name}.ps1"
    probe.write_text(f". '{SCRIPTS / 'common.ps1'}'\n{script}\n", encoding="utf-8")
    return subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(probe)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def wait_held(held, holder) -> None:
    import time
    end = time.monotonic() + 60
    while not held.exists() and time.monotonic() < end:
        time.sleep(0.1)
    if not held.exists():
        holder.kill()
        raise AssertionError(holder.communicate())


def test_a_second_run_finds_the_lock_taken_and_a_run_that_died_leaves_it_free(tmp_path):
    # 21/12/2026 14:20: a hand-started update and the 10-minute task built .next at once; one build failed, its fallback too
    import uuid
    name = f"Test-{uuid.uuid4().hex}"
    held = tmp_path / "held.txt"
    holder = lock_probe(tmp_path, "holder", f"$l = Enter-RepoLock '{name}'; if ($l) {{ Set-Content '{held}' 'yes' }}; Start-Sleep -Seconds 120")  # until it is killed
    wait_held(held, holder)
    second = lock_probe(tmp_path, "second", f"if (Enter-RepoLock '{name}') {{ 'got' }} else {{ 'busy' }}")
    assert second.communicate(timeout=60)[0].strip() == "busy"
    holder.kill()  # dies holding the lock, never released
    holder.wait(timeout=30)
    third = lock_probe(tmp_path, "third", f"$l = Enter-RepoLock '{name}'; if ($l) {{ 'got'; Exit-RepoLock $l }} else {{ 'busy' }}")
    assert third.communicate(timeout=60)[0].strip() == "got"


def test_update_app_takes_the_lock_before_anything_else_and_releases_it_at_the_end():
    ls = code_lines("update-app.ps1")
    lock = next(i for i, l in enumerate(ls) if "Enter-RepoLock" in l)
    branch = next(i for i, l in enumerate(ls) if "git rev-parse --abbrev-ref HEAD" in l)
    assert lock < branch and "skip running" in ls[lock + 1]
    assert any(l.startswith("} finally {") for l in ls[branch:]) and "Exit-RepoLock" in "\n".join(ls[-3:])


def test_an_update_waits_for_the_scheduled_run_to_end_and_changes_nothing_before(tmp_path):
    # 28/12/2026: a merge restarted the API and web at 20:03, in the middle of the 20:00 run
    ls = code_lines("update-app.ps1")
    same = next(i for i, l in enumerate(ls) if l.startswith("if ($old -eq $new "))
    wait = next(i for i, l in enumerate(ls) if "Test-RepoLockHeld 'AfterClose'" in l)
    merge = next(i for i, l in enumerate(ls) if "git merge --quiet" in l)
    assert same < wait < merge and "skip after-close" in ls[wait] and "return" in ls[wait]  # the next 10-minute run does it


def test_the_scheduled_run_holds_its_lock_from_the_start_and_never_stops_for_it():
    ls = code_lines("run-after-close.ps1")
    start = next(i for i, l in enumerate(ls) if "start pid=" in l)
    take = next(i for i, l in enumerate(ls) if "Enter-RepoLock 'AfterClose'" in l)
    assert start < take < next(i for i, l in enumerate(ls) if l.startswith("Import-LocalEnv"))
    assert ls[take].startswith("try {") and "catch" in ls[take]


def test_looking_at_a_lock_tells_held_from_free_and_leaves_it_free(tmp_path):
    import uuid
    name, held = f"Test-{uuid.uuid4().hex}", tmp_path / "held.txt"
    holder = lock_probe(tmp_path, "holder", f"$l = Enter-RepoLock '{name}' -Tries 3; if ($l) {{ Set-Content '{held}' 'yes' }}; Start-Sleep -Seconds 120")  # until it is killed
    wait_held(held, holder)
    look = f"Test-RepoLockHeld '{name}'"
    assert lock_probe(tmp_path, "look", look).communicate(timeout=60)[0].strip() == "True"
    holder.kill()  # stopped early, as by a shutdown: updates are not held up for ever
    holder.wait(timeout=30)
    assert lock_probe(tmp_path, "after", f"{look}; {look}").communicate(timeout=60)[0].split() == ["False", "False"]
