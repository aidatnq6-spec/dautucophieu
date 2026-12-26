from datetime import date

from investment_agent.domain.risk_book import RiskInput, book_rows, cell, reasons, saved

T1, T2 = date(2026, 12, 1), date(2026, 12, 26)
risk = lambda **k: RiskInput(**{"id": "a", "name": "Tỷ giá", "likely": False, "heavy": True, **k})  # noqa: E731
lamp = lambda level: {"fx_gap": {"level": level}}  # noqa: E731


def test_the_two_marks_place_a_risk_in_one_of_four_cells():
    assert [cell(risk(likely=a, heavy=b)) for a, b in ((True, True), (False, True), (True, False), (False, False))] == ["avoid", "transfer", "reduce", "accept"]


def test_a_changed_cell_is_kept_with_its_day_and_looking_again_adds_none():
    first = saved(risk(), None, lights={}, today=T1)
    same = saved(risk(action="đổi sang beta thấp"), first, lights={}, today=T2)
    moved = saved(risk(likely=True), same, lights={}, today=T2)
    assert (same.marked_on, len(same.marks)) == (T2, 1) and [(m.on, m.cell) for m in moved.marks] == [(T1, "transfer"), (T2, "avoid")]


def test_a_light_that_changed_or_a_day_reached_asks_for_a_look():
    r = saved(risk(light="fx_gap", review_on=T2), None, lights=lamp("green"), today=T1)
    assert reasons(r, lights=lamp("green"), today=T1) == [] and reasons(r, lights=lamp("stale"), today=T1) == []
    assert [x["kind"] for x in reasons(r, lights=lamp("yellow"), today=T2)] == ["light", "day"]
    blank = saved(risk(light="fx_gap"), None, lights=lamp("missing"), today=T1)
    assert reasons(blank, lights=lamp("green"), today=T2) == [] and reasons(blank, lights=lamp("red"), today=T2)[0]["before"] is None


def test_the_heaviest_cell_comes_first():
    rows = book_rows([saved(risk(id=i, likely=a, heavy=b), None, lights={}, today=T1) for i, a, b in (("x", False, False), ("y", True, True), ("z", False, True))], lights={}, today=T1)
    assert [r["cell"] for r in rows] == ["avoid", "transfer", "accept"]
