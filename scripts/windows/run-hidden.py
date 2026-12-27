"""Run a command with no console window: pythonw.exe run-hidden.py <command> [arguments]. The scheduled tasks start through this
(owner, 27/12/2026): Windows opened a terminal window for every wake-up before PowerShell's -WindowStyle Hidden took effect.

- pythonw.exe has no console, and the command gets one that is never shown (CREATE_NO_WINDOW).
- The command's exit code is this program's, so Task Scheduler still sees a failure.
- Stopped by Task Scheduler (its time limit, or by hand), everything started here stops too: all of it is in one job that ends with
  this process. When the command ends by itself the job is let go first, so the application update-app.ps1 has started goes on.
pythonw.exe must be the machine's own: the one in .venv keeps a job of its own that ends such an application with it.
Standard library only: it must start even when the application's own packages are broken."""

import ctypes
import subprocess
import sys
from ctypes import wintypes

KILL_ON_CLOSE, EXTENDED_LIMITS = 0x2000, 9


class _Basic(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64), ("LimitFlags", wintypes.DWORD),
                ("MinimumWorkingSetSize", ctypes.c_size_t), ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]


class _Extended(ctypes.Structure):
    _fields_ = [("Basic", _Basic), ("IoInfo", ctypes.c_uint64 * 6), ("Memory", ctypes.c_size_t * 4)]


def _kernel():
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = wintypes.HANDLE
    k.CreateJobObjectW.argtypes = [wintypes.LPVOID, wintypes.LPCWSTR]
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    return k


def _limit(kernel, job, flags: int) -> bool:
    info = _Extended()
    info.Basic.LimitFlags = flags
    return bool(kernel.SetInformationJobObject(job, EXTENDED_LIMITS, ctypes.byref(info), ctypes.sizeof(info)))


def main(command: list[str]) -> int:
    if not command:
        return 2
    kernel = _kernel()
    job = kernel.CreateJobObjectW(None, None)
    # without a job the command still runs; only stopping it early would leave its children
    held = bool(job) and _limit(kernel, job, KILL_ON_CLOSE) and bool(kernel.AssignProcessToJobObject(job, kernel.GetCurrentProcess()))
    code = subprocess.run(command, creationflags=subprocess.CREATE_NO_WINDOW).returncode
    if held:
        _limit(kernel, job, 0)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
