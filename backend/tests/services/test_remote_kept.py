"""Kết nối từ xa: a good answer is kept a few minutes, a fault is looked at again every time (owner, 02/01/2027)."""

from investment_agent.services import system_health as h


def test_a_good_answer_is_kept_and_a_fault_is_not(monkeypatch):
    answers, asked, clock = [["hỏng"], [], ["hỏng"]], [], [1000.0]
    monkeypatch.setattr(h, "_remote_issues", lambda env, probe, tailscale: asked.append(1) or answers[len(asked) - 1])
    monkeypatch.setattr(h.time, "monotonic", lambda: clock[0])
    h._REMOTE_GOOD.clear()
    env = {"MCP_REMOTE_SECRET": "s" * 40, "MCP_REMOTE_HOST": "may"}
    look = lambda: h.remote_issues(env, h._probe, h._tailscale)  # noqa: E731
    assert look() == ["hỏng"]
    assert look() == []          # the fault was looked at again and is gone
    assert look() == [] and len(asked) == 2  # kept
    clock[0] += h.REMOTE_KEPT_SECONDS + 1
    assert look() == ["hỏng"]
    h._REMOTE_GOOD.clear()
