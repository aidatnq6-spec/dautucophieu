"""Lượt chạy bị dừng (owner, 29/11/2026, docs/superpowers/specs/2026-11-29-luot-chay-bi-dung-design.md): started beside every after-close
run (`python -m investment_agent.jobs.shutdown_guard --pid N --log logs/scheduler.log`). While that run lives, Windows shows "This app is
preventing shutdown" with its reason (Shut down anyway / Cancel) and does not sleep when idle. It leaves when the run ends, or after
MAX_HOLD in any case, and never fails the run: every error is printed and the exit code is 0.

Windows cannot be held back when the owner chooses Sleep, closes the lid, holds the power button, or a shutdown is forced; the after-close
health check announces those runs afterwards (services/system_health.stopped_run_problems).
"""

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from investment_agent.services.system_health import ALERTS_STEPS, _BARE, _NAMED, _STAMP, _when

MAX_HOLD = timedelta(minutes=130)  # past the task's 120-minute limit, so a lost run never holds the machine for long
TICK_MS = 5000
TAIL_LINES = 400
VN = timezone(timedelta(hours=7))


def reason_text(lines: list[str], started: datetime) -> str:
    """The shutdown screen's reason: when the newest run started and the last step it logged, leaving out the Alerts task's lines."""
    steps: list[str] = []
    for line in lines:
        line = line.lstrip("﻿")
        if not _STAMP.match(line):
            continue
        if " start pid=" in line:
            steps = []
            continue
        bare, named = _BARE.match(line), _NAMED.match(line)
        name = "scheduled-run" if bare else named[2] if named else None
        if name and name != "finish" and name not in ALERTS_STEPS:
            steps.append(name)
    step = f", bước {steps[-1]}" if steps else ""
    return (f"Investment Agent đang chạy lượt sau phiên (bắt đầu {started.astimezone(VN).strftime('%H:%M')}{step}). "
            "Tắt máy lúc này sẽ dừng lượt chạy giữa chừng.")


def should_leave(*, run_alive: bool, started: datetime, now: datetime) -> bool:
    return not run_alive or now - started >= MAX_HOLD


def _tail(log: Path) -> list[str]:
    try:
        return log.read_text(encoding="utf-8", errors="replace").splitlines()[-TAIL_LINES:]
    except OSError:
        return []


def _started(lines: list[str], pid: int, fallback: datetime) -> datetime:
    for line in reversed(lines):
        line = line.lstrip("﻿")
        if line.endswith(f" start pid={pid}") and _STAMP.match(line):
            return _when(line.split(" ", 1)[0])
    return fallback


def tick_leaves(alive: Callable[[], bool], *, started: datetime, now: datetime) -> bool:
    """One timer tick: leave when the run is over or past MAX_HOLD, and leave too when the check itself fails, since ctypes swallows an
    exception inside the window's callback and the guard would otherwise hold the machine until it is killed."""
    try:
        return should_leave(run_alive=alive(), started=started, now=now)
    except Exception:
        return True


def watch_run(pid: int) -> Callable[[], bool]:
    """Whether the after-close run (its powershell.exe) is still going, through one handle opened now and kept: the handle pins the
    process, so a pid Windows hands to another process after the run ends is never taken for it."""
    if sys.platform != "win32" or pid <= 0:
        return lambda: False
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    handle = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE; closed by Windows when the guard leaves
    if not handle:
        return lambda: False
    return lambda: kernel32.WaitForSingleObject(handle, 0) == 0x00000102  # WAIT_TIMEOUT: not signalled, still running


def _hold(alive: Callable[[], bool], log: Path, started: datetime) -> None:
    """A hidden top-level window (a message-only one is never asked about shutdown) that refuses WM_QUERYENDSESSION with a reason."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    LRESULT = ctypes.c_ssize_t
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                    ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON), ("hCursor", wintypes.HANDLE),
                    ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]

    user32.DefWindowProcW.restype = LRESULT
    user32.DefWindowProcW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.CreateWindowExW.argtypes = (wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int,
                                       ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID)
    user32.ShutdownBlockReasonCreate.argtypes = (wintypes.HWND, wintypes.LPCWSTR)
    user32.ShutdownBlockReasonDestroy.argtypes = (wintypes.HWND,)
    user32.SetTimer.argtypes = (wintypes.HWND, ctypes.c_size_t, wintypes.UINT, wintypes.LPVOID)
    user32.GetMessageW.argtypes = (ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT)
    user32.TranslateMessage.argtypes = (ctypes.POINTER(wintypes.MSG),)
    user32.DispatchMessageW.argtypes = (ctypes.POINTER(wintypes.MSG),)
    user32.DestroyWindow.argtypes = (wintypes.HWND,)
    kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    kernel32.SetThreadExecutionState.restype = wintypes.DWORD
    kernel32.SetThreadExecutionState.argtypes = (wintypes.DWORD,)
    WM_QUERYENDSESSION, WM_TIMER, WM_DESTROY = 0x0011, 0x0113, 0x0002
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    shown = {"text": None}

    def refresh(hwnd) -> None:
        text = reason_text(_tail(log), started)
        if text != shown["text"]:
            user32.ShutdownBlockReasonCreate(hwnd, text)
            shown["text"] = text

    def proc(hwnd, msg, wparam, lparam):
        if msg == WM_QUERYENDSESSION:
            return 0  # the owner chooses on Windows' screen: Shut down anyway or Cancel
        if msg == WM_TIMER:
            if tick_leaves(alive, started=started, now=datetime.now(timezone.utc)):
                user32.DestroyWindow(hwnd)
            else:
                try:
                    refresh(hwnd)
                except Exception:  # a reason not refreshed keeps the previous one; never a reason to stop watching the run
                    pass
            return 0
        if msg == WM_DESTROY:
            user32.ShutdownBlockReasonDestroy(hwnd)
            user32.PostQuitMessage(0)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    wndproc = WNDPROC(proc)  # kept referenced for the window's lifetime
    instance = kernel32.GetModuleHandleW(None)
    cls = WNDCLASSW(lpfnWndProc=wndproc, hInstance=instance, lpszClassName="InvestmentAgentShutdownGuard")
    user32.RegisterClassW(ctypes.byref(cls))
    hwnd = user32.CreateWindowExW(0, cls.lpszClassName, "Investment Agent", 0, 0, 0, 0, 0, None, None, instance, None)
    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())
    kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    try:
        refresh(hwnd)
        user32.SetTimer(hwnd, 1, TICK_MS, None)
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    finally:
        kernel32.SetThreadExecutionState(ES_CONTINUOUS)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shutdown_guard")
    parser.add_argument("--pid", type=int, required=True)
    parser.add_argument("--log", type=Path, required=True)
    try:
        args = parser.parse_args(argv)
        now = datetime.now(timezone.utc)
        started = _started(_tail(args.log), args.pid, now)
        alive = watch_run(args.pid)
        if tick_leaves(alive, started=started, now=now):
            return 0
        _hold(alive, args.log, started)
    except SystemExit:
        return 0
    except Exception as exc:  # never fail the run it guards
        print(json.dumps({"status": "error", "error": type(exc).__name__}), file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
