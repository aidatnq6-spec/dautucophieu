"""net_retry answers one Windows failure only (WinError 10055, one refused socket each time the temporary ports start over), once."""

import re
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from investment_agent import net_retry

SRC = Path(net_retry.__file__).parent


def failing(code, times):
    left = [times]

    def call(*args, **kwargs):
        if left[0]:
            left[0] -= 1
            error = OSError(code, "socket")
            error.winerror = code
            raise error
        return "done"
    return call


def test_the_failure_at_the_end_of_the_port_range_is_tried_once_more():
    assert net_retry.retry_once(failing(10055, 1), "connect")() == "done"
    with pytest.raises(OSError):
        net_retry.retry_once(failing(10055, 2), "connect")()


def test_any_other_failure_still_fails_at_once():
    seen = []
    with pytest.raises(OSError):
        net_retry.retry_once(failing(10048, 1), "connect", note=lambda *a: seen.append(a))()
    assert seen == []


def test_each_retry_is_noted_with_how_it_ended():
    seen = []
    net_retry.retry_once(failing(10055, 1), "connect", note=lambda *a: seen.append(a))()
    with pytest.raises(OSError):
        net_retry.retry_once(failing(10055, 2), "socketpair", note=lambda *a: seen.append(a))()
    assert seen == [("connect", True), ("socketpair", False)]


def test_the_log_line_holds_the_time_the_process_and_the_outcome_only(tmp_path):
    log = tmp_path / "logs" / "net-retry.log"
    note = net_retry.log_to(log, "cli brief")
    note("connect", True)
    note("connect", False)
    first, second = log.read_text(encoding="utf-8").splitlines()
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+07:00 cli brief 10055 connect retry=ok", first)
    assert second.endswith(" cli brief 10055 connect retry=failed")


def test_a_log_that_cannot_be_written_does_not_break_the_connection(tmp_path):
    (tmp_path / "logs").write_text("a file, not a folder", encoding="utf-8")
    note = net_retry.log_to(tmp_path / "logs" / "net-retry.log", "api")
    assert net_retry.retry_once(failing(10055, 1), "connect", note=note)() == "done"


def test_the_tests_and_their_event_loops_use_it():
    assert socket.socketpair.__name__ == socket.socket.connect.__name__ == "retrying"


def test_installing_twice_wraps_once():
    before = socket.socket.connect
    net_retry.install()
    assert socket.socket.connect is before


def test_an_installed_process_still_connects():
    code = ("from investment_agent import net_retry; net_retry.install(); import socket, httpx\n"
            "s = socket.create_server(('127.0.0.1', 0)); c = socket.create_connection(s.getsockname(), 5); a, b = socket.socketpair()\n"
            "print('ok')")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert out.stdout.strip() == "ok", out.stderr


@pytest.mark.parametrize("entry", ["api/app.py", "cli.py"])
def test_the_api_and_the_scheduled_steps_install_it_when_run(entry):
    text = (SRC / entry).read_text(encoding="utf-8")
    assert "net_retry.install(" in text[text.index('if __name__ == "__main__":'):]
