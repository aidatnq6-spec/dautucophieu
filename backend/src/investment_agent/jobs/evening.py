"""The long steps of the 20:00 run, side by side by source (owner, 02/01/2027: one after another took 25 to 45 of its 40 to 63 minutes, much of it
waiting): `python -m investment_agent.jobs.evening --log logs/scheduler.log --data-dir data`, called by run-after-close.ps1.

Within a lane the steps run one after another, in the order written, so no source is asked more often than before; the lanes ask different sources
(only filings-sync also reads VNDirect's news, one call a second). No step reads what a step of another lane writes that evening, apart from
insider-docs-sync, which lists the stored notices in its first seconds, minutes before holders-sync renews them. Every step still runs under
investment_agent.jobs.step with its own time limit and logs its own line when it ends, as run-after-close.ps1 does."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

# Each step: its time limit in seconds (None: jobs.step's ten minutes), the command, its options after --data-dir.
Step = tuple[int | None, str, tuple[str, ...]]
LANES: dict[str, tuple[Step, ...]] = {
    "vndirect": (
        # Tu doanh, Khoi ngoai theo phien: HOSE proprietary and foreign trading of each session, about a year kept, one call a session.
        (None, "proprietary-sync", ("--limit", "260")),
        (None, "foreign-sync", ("--limit", "260")),
        # Lich su dinh gia cua ma: statements and unadjusted closes of 60 HOSE tickers a night (all within a week).
        (None, "index-history-sync", ("--limit", "60")),
        # Chi so tai chinh doanh nghiep thuong: quarterly ratios of 60 non-financial HOSE tickers a night (all within a week).
        (None, "general-ratios-sync", ("--limit", "60")),
        # Doi chieu dinh gia: market value, P/E and P/B of watched tickers.
        (None, "valuation-check-sync", ()),
        # Goi y dot ESOP: news of watched tickers whose title names an ESOP issue (three years, titles only).
        (300, "esop-news-sync", ()),
        # Co dong va giao dich noi bo: major holders (after 30 days), HOSE trade notices (after a day) and personnel news of watched tickers.
        (600, "holders-sync", ()),
    ),
    "vietcap": (
        # Thuyet minh ngan hang: loans by group and deposits by kind (one call each, 10 s apart, weekly per bank).
        (None, "bank-notes-sync", ()),
        # Thuyet minh tu dong: watched companies weekly, the rest of HOSE every two weeks; waits 10 s before each call, at most 40 a run.
        (None, "company-notes-sync", ()),
    ),
    "documents": (  # read on this machine (OCR, eight threads a step), so never two at once
        # So luong tu van ban HOSE: volumes VNDirect lacks, kept only when before +/- traded = after; at most 30 a night.
        (900, "insider-docs-sync", ("--limit", "30")),
        # So co phieu co van ban: a share count HOSE and VNDirect disagree on, settled by the newest issue report or voting-share notice.
        (600, "share-docs-sync", ()),
        # Van ban cong bo: statements and resolutions of watched tickers, at most 60 files and 25 minutes a night, 40 in a
        # reporting season (owner, 02/01/2027).
        (2700, "filings-sync", ()),
        # Y kien kiem toan: at most 30 files in 20 minutes, then up to four whole files in 15.
        (2400, "audit-opinions-sync", ()),
        # Ke hoach nam: the year's business plan of each watched ticker from CafeF (weekly per ticker).
        (None, "plans-sync", ()),
    ),
}


def command(step: Step, data_dir: Path) -> list[str]:
    limit, name, options = step
    return [*(["--timeout", str(limit)] if limit else []), name, "--data-dir", str(data_dir), *options]


def run(args: list[str]) -> tuple[str, int]:
    done = subprocess.run([sys.executable, "-W", "ignore", "-m", "investment_agent.jobs.step", *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return " ".join(done.stdout.decode("utf-8", "replace").splitlines()).strip(), done.returncode


def append(log: Path, line: str, *, sleep: Callable[[float], None] = time.sleep) -> None:
    """One line at the end of the log. Another task may hold the file for a moment (the alerts write there too), so a refusal is tried again."""
    for left in range(50, -1, -1):
        try:
            with log.open("a", encoding="utf-8", newline="") as f:
                f.write(line + "\r\n")
            return
        except PermissionError:
            if not left:
                return  # the log's line is lost, not the evening
            sleep(0.1)


def run_lanes(log: Path, data_dir: Path, *, lanes: dict[str, tuple[Step, ...]] = LANES, run: Callable[[list[str]], tuple[str, int]] = run) -> dict[str, int]:
    """Every step of every lane, each lane in its own thread; a step that fails or cannot start never stops the next. Name -> seconds."""
    writing, seconds = threading.Lock(), {}

    def lane(steps: tuple[Step, ...]) -> None:
        for step in steps:
            began = time.monotonic()
            try:
                text, code = run(command(step, data_dir))
            except Exception as exc:  # noqa: BLE001 - told in the log like any failed step
                text, code = json.dumps({"status": "not_started", "error": type(exc).__name__}), 1
            with writing:
                seconds[step[1]] = round(time.monotonic() - began)
                append(log, f"{datetime.now().astimezone().isoformat()} {step[1]} exit={code} {text}")
    with ThreadPoolExecutor(max_workers=len(lanes)) as pool:
        list(pool.map(lane, lanes.values()))
    return seconds


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="investment_agent.jobs.evening")
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    began = time.monotonic()
    seconds = run_lanes(args.log, args.data_dir)
    print(json.dumps({"status": "ok", "seconds": round(time.monotonic() - began), "steps": seconds}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
