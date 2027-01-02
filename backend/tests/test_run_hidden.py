"""Lịch chạy không mở cửa sổ (owner, 27/12/2026): Windows Terminal showed a window for every wake-up of the scheduled tasks, every five
minutes, before -WindowStyle Hidden took effect. scripts/windows/run-hidden.py starts them without a console window at all."""

import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts" / "windows"
PYTHONW = Path(sys.base_prefix) / "pythonw.exe"  # the one in .venv ends what update-app.ps1 started
windows = pytest.mark.skipif(not PYTHONW.is_file(), reason="pythonw.exe is on Windows only")


def hidden(*command):
    return [str(PYTHONW), str(SCRIPTS / "run-hidden.py"), *command]


def wait_for(path, seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if path.is_file() and (text := path.read_text(encoding="utf-8")):
            return text
        time.sleep(0.1)
    raise AssertionError(f"{path.name} was never written")


def beats(path, seconds=20):
    """Whether the process that keeps adding to the file is alive: it is as soon as the file grows."""
    size, end = path.stat().st_size, time.monotonic() + seconds
    while time.monotonic() < end:
        if path.stat().st_size > size:
            return True
        time.sleep(0.1)
    return False


def stops(path, seconds=60):
    """Whether the file stops growing: nothing added for 3 seconds, by a process that adds five times a second."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if not beats(path, 3):
            return True
    return False


BEAT = "import sys,time\nfor _ in range(600):\n open(sys.argv[1],'a').write('x'); time.sleep(0.2)"


@windows
def test_the_command_runs_without_a_console_window_and_its_exit_code_is_kept(tmp_path):
    seen = tmp_path / "window.txt"
    child = "import ctypes,sys\nopen(sys.argv[1],'w').write(str(ctypes.windll.kernel32.GetConsoleWindow() or 0))\nsys.exit(7)"
    assert subprocess.run(hidden(sys.executable, "-c", child, str(seen)), timeout=90).returncode == 7
    assert wait_for(seen) == "0"


@windows
def test_stopping_the_task_stops_everything_it_started(tmp_path):
    beat = tmp_path / "beat.txt"
    run = subprocess.Popen(hidden("powershell.exe", "-NoProfile", "-NonInteractive", "-Command", f"& '{sys.executable}' -c \"{BEAT}\" '{beat}'".replace("\n", "`n")))
    try:
        wait_for(beat)
        assert beats(beat)
    finally:
        run.kill()
    assert stops(beat)


@windows
def test_what_a_finished_task_left_running_goes_on(tmp_path):
    # update-app.ps1 starts the application and ends: the application must not end with it
    beat, script = tmp_path / "beat.txt", tmp_path / "beat.py"
    script.write_text(BEAT, encoding="utf-8")
    start = f"Start-Process -FilePath '{sys.executable}' -ArgumentList '\"{script}\"','\"{beat}\"' -WindowStyle Hidden"
    assert subprocess.run(hidden("powershell.exe", "-NoProfile", "-NonInteractive", "-Command", start), timeout=90).returncode == 0
    wait_for(beat)
    assert beats(beat)  # it ends by itself after two minutes


def test_every_task_is_registered_through_the_hidden_launcher():
    text = (SCRIPTS / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    actions = [l for l in text.splitlines() if "New-ScheduledTaskAction" in l]
    assert len(actions) == 5 and all("-Execute $launcher" in l for l in actions)
    assert "sys.base_prefix" in text and "pythonw.exe" in text and "run-hidden.py" in text
