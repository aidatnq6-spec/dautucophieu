"""The long steps of the 20:00 run go side by side by source, in order within a source (owner, 02/01/2027)."""

import threading
from pathlib import Path

from investment_agent.jobs import evening
from investment_agent.services.system_health import parse_log


def test_lanes_run_at_once_and_each_keeps_its_order(tmp_path):
    log, both, began, ended = tmp_path / "scheduler.log", threading.Barrier(2, timeout=10), [], []

    def run(args):
        name = args[args.index("--data-dir") - 1]
        began.append(name)
        if name in ("a1", "b1"):
            both.wait()  # passes only when the two lanes are running at the same time
        if name == "a2":
            assert "a1" in ended
        ended.append(name)
        return '{"status": "ok"}', 0
    lanes = {"a": ((None, "a1", ()), (60, "a2", ("--limit", "5"))), "b": ((None, "b1", ()),)}
    assert set(evening.run_lanes(log, Path("data"), lanes=lanes, run=run)) == {"a1", "a2", "b1"}
    assert evening.command(lanes["a"][1], Path("data")) == ["--timeout", "60", "a2", "--data-dir", "data", "--limit", "5"]


def test_a_step_that_fails_or_cannot_start_is_logged_and_the_next_runs(tmp_path):
    log = tmp_path / "scheduler.log"

    def run(args):
        if "a1" in args:
            raise OSError("x")
        return '{"status": "timeout", "seconds": 600} stderr: "x"', 124 if "a2" in args else 0
    evening.run_lanes(log, Path("data"), lanes={"a": ((None, "a1", ()), (None, "a2", ()), (None, "a3", ()))}, run=run)
    rows = {r["step"]: r["exit"] for r in parse_log(log.read_text(encoding="utf-8").splitlines())}  # Tình trạng hệ thống reads them like the others
    assert rows == {"a1": 1, "a2": 124, "a3": 0}


def test_a_held_log_is_tried_again(tmp_path, monkeypatch):
    log, tries, real = tmp_path / "x.log", [], Path.open

    def opening(self, *a, **kw):
        tries.append(1)
        if len(tries) < 3:
            raise PermissionError
        return real(self, *a, **kw)
    monkeypatch.setattr(Path, "open", opening)
    evening.append(log, "dòng", sleep=lambda s: None)
    monkeypatch.undo()
    assert log.read_text(encoding="utf-8") == "dòng\n" and len(tries) == 3


def test_every_command_is_one_the_cli_has():
    import investment_agent.cli as cli
    text = Path(cli.__file__).read_text(encoding="utf-8")
    assert all(f'"{name}"' in text for lane in evening.LANES.values() for _, name, _ in lane)
