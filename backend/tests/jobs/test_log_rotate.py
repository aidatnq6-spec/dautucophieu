"""scheduler.log moves to a file of its own each month (owner, 21/11/2026), keeping six months; the new file starts with the last lines
of the old one, so Tình trạng hệ thống still finds the last finished run and how many times in a row a step failed."""

from datetime import date

from investment_agent.jobs.log_rotate import rotate


def write(path, months_lines):
    path.write_text("﻿" + "".join(f"{m}-28T08:30:00+07:00 step{i} exit=0 {{}}\n" for m, n in months_lines for i in range(n)), encoding="utf-8")


def test_a_log_begun_last_month_is_kept_whole_under_its_month_and_the_new_one_carries_its_tail(tmp_path):
    log = tmp_path / "scheduler.log"
    write(log, [("2026-11", 300)])
    out = rotate(log, today=date(2026, 12, 1), carry=200)
    assert out == {"rotated": "scheduler-2026-11.log", "removed": []}
    assert (tmp_path / "scheduler-2026-11.log").read_text(encoding="utf-8-sig").count("\n") == 300
    kept = log.read_text(encoding="utf-8-sig").splitlines()
    assert len(kept) == 200 and kept[-1].startswith("2026-11-28T08:30:00+07:00 step299")


def test_a_log_of_this_month_is_left_alone(tmp_path):
    log = tmp_path / "scheduler.log"
    write(log, [("2026-12", 5)])
    assert rotate(log, today=date(2026, 12, 9)) == {"rotated": None, "removed": []}
    assert not list(tmp_path.glob("scheduler-*.log"))


def test_only_six_months_of_old_logs_are_kept(tmp_path):
    for month in ("2026-04", "2026-05", "2026-06", "2026-11"):
        (tmp_path / f"scheduler-{month}.log").write_text("x\n", encoding="utf-8")
    log = tmp_path / "scheduler.log"
    write(log, [("2026-11", 3)])
    out = rotate(log, today=date(2026, 12, 1))
    assert out["removed"] == ["scheduler-2026-04.log", "scheduler-2026-05.log"]  # December keeps June to November
    assert sorted(p.name for p in tmp_path.glob("scheduler-*.log")) == ["scheduler-2026-06.log", "scheduler-2026-11.log"]


def test_a_missing_or_empty_log_is_nothing_to_do(tmp_path):
    assert rotate(tmp_path / "scheduler.log", today=date(2026, 12, 1)) == {"rotated": None, "removed": []}


def test_the_carried_tail_does_not_make_the_log_move_again_at_every_run(tmp_path):
    log = tmp_path / "scheduler.log"
    write(log, [("2026-12", 300)])
    rotate(log, today=date(2027, 1, 1))
    with log.open("a", encoding="utf-8") as f:
        f.write("2027-01-01T08:30:00+07:00 market-sync exit=0 {}\n")
    before = log.read_text(encoding="utf-8")
    assert rotate(log, today=date(2027, 1, 1)) == {"rotated": None, "removed": []}
    assert log.read_text(encoding="utf-8") == before
    assert (tmp_path / "scheduler-2026-12.log").read_text(encoding="utf-8-sig").count("\n") == 300


def test_each_month_goes_to_its_own_file_and_this_months_lines_stay(tmp_path):
    log = tmp_path / "scheduler.log"
    write(log, [("2026-12", 300)])
    rotate(log, today=date(2027, 1, 1))
    with log.open("a", encoding="utf-8") as f:  # the five-minute task may write in the new month before the after-close run does
        f.write("".join(f"2027-01-15T08:30:00+07:00 jan{i} exit=0 {{}}\n" for i in range(250)))
        f.write("2027-02-01T00:05:00+07:00 war-news exit=0 {}\n")
    assert rotate(log, today=date(2027, 2, 1))["rotated"] == "scheduler-2027-01.log"
    january = (tmp_path / "scheduler-2027-01.log").read_text(encoding="utf-8-sig").splitlines()
    assert len(january) == 250 and all(line.startswith("2027-01") for line in january)
    assert (tmp_path / "scheduler-2026-12.log").read_text(encoding="utf-8-sig").count("\n") == 300
    kept = log.read_text(encoding="utf-8-sig").splitlines()
    assert len(kept) == 201 and kept[0].startswith("2027-01-15") and kept[-1].startswith("2027-02-01")
