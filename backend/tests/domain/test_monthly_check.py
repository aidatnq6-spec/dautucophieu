from datetime import date

import pytest

from investment_agent.domain.monthly_check import Action, acted, check, marked

NOV, DEC = date(2026, 11, 28), date(2026, 12, 26)
CHECKS = [check("ok1", "Ổn", "/", "ok", ""), check("set", "Chưa đặt", "/", "setup", ""), check("a", "Mục A", "/", "todo", "", "k1"), check("b", "Mục B", "/", "todo", "", "k2")]


def test_a_tick_stands_only_for_the_finding_it_was_given():
    rounds = acted([], Action(action="tick", id="a", key="k1"), CHECKS, today=DEC)
    assert [(c["id"], c["ticked"]) for c in marked(CHECKS, rounds[0])] == [("a", True), ("b", False), ("set", False), ("ok1", False)]
    changed = [{**c, "key": "k9"} if c["id"] == "a" else c for c in CHECKS]
    assert not marked(changed, rounds[0])[0]["ticked"]
    assert acted(rounds, Action(action="untick", id="a"), CHECKS, today=DEC)[0].ticks == {}
    for bad in (Action(action="tick", id="a", key="old"), Action(action="tick", id="ok1", key="")):
        with pytest.raises(ValueError):
            acted(rounds, bad, CHECKS, today=DEC)


def test_closing_keeps_what_was_left_and_a_new_month_starts_clean():
    rounds = acted(acted([], Action(action="tick", id="a", key="k1"), CHECKS, today=NOV), Action(action="close", note=" giữ nguyên "), CHECKS, today=NOV)
    assert (rounds[0].closed_on, rounds[0].left, rounds[0].note) == (NOV, ["Mục B"], "giữ nguyên")
    rounds = acted(rounds, Action(action="tick", id="b", key="k2"), CHECKS, today=DEC)
    assert [(r.month, r.ticks) for r in rounds] == [("2026-11", {"a": "k1"}), ("2026-12", {"b": "k2"})]
    again = acted(acted(rounds, Action(action="close"), CHECKS, today=DEC), Action(action="reopen"), CHECKS, today=DEC)[-1]
    assert again.closed_on is None and again.left == [] and again.ticks == {"b": "k2"}
