"""The lines of scheduler.log from earlier months move to scheduler-YYYY-MM.log, each to its own month (owner, 21/11/2026), and logs
older than six months are removed. The new file begins with the last old lines, so Tình trạng hệ thống still finds the last finished run
and how many times in a row a step failed; they are in their month's file already, so they do not move again. Run at the start of the
after-close wake-up: `python -m investment_agent.jobs.log_rotate <path to scheduler.log>`; prints one JSON line. The logs stay on this
computer."""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date
from pathlib import Path

KEEP_MONTHS = 6
CARRY = 200
MONTH = re.compile(r"\d{4}-\d{2}-")


def _month_index(ym: str) -> int:
    return int(ym[:4]) * 12 + int(ym[5:7]) - 1


def rotate(log: Path, *, today: date, keep_months: int = KEEP_MONTHS, carry: int = CARRY) -> dict:
    log = Path(log)
    out = {"rotated": None, "removed": []}
    text = log.read_text(encoding="utf-8-sig") if log.is_file() else ""
    this_month = f"{today.year}-{today.month:02d}"
    old: list[str] = []
    current: list[str] = []
    months: dict[str, list[str]] = {}
    month = this_month
    for line in text.splitlines():
        if MONTH.match(line):  # a line without a date belongs with the one before it
            month = line[:7]
        if month < this_month:
            old.append(line)
            months.setdefault(month, []).append(line)
        else:
            current.append(line)
    for name, lines in sorted(months.items()):
        archive = log.with_name(f"{log.stem}-{name}{log.suffix}")
        before = archive.read_text(encoding="utf-8-sig") if archive.exists() else ""
        have = set(before.splitlines())
        new = [line for line in lines if line not in have]
        if new:
            archive.write_text(before + "".join(line + "\n" for line in new), encoding="utf-8")
            out["rotated"] = archive.name
    if out["rotated"]:
        tmp = log.with_suffix(".tmp")
        tmp.write_text("\ufeff" + "".join(line + "\n" for line in old[-carry:] + current), encoding="utf-8")
        os.replace(tmp, log)
    oldest = today.year * 12 + today.month - 1 - keep_months
    for past in sorted(log.parent.glob(f"{log.stem}-????-??{log.suffix}")):
        if _month_index(past.stem[len(log.stem) + 1:]) < oldest:
            past.unlink()
            out["removed"].append(past.name)
    return out


def main(argv: list[str]) -> int:
    from zoneinfo import ZoneInfo
    from datetime import datetime
    print(json.dumps(rotate(Path(argv[0]), today=datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
