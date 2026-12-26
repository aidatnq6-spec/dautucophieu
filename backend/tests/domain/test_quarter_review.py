from datetime import date

from investment_agent.domain.quarter_review import change_effects, months_change, quarter_of, reviewed

MIX = {"deposit": "40", "bond": "10", "gold": "10", "stocks": "35", "crypto": "5"}


def entry(i, on, before, after, phase="down"):
    return {"id": i, "on": on, "reason": f"r{i}", "phase": phase, "changes": [{"phase": "down", "before": before, "after": after}]}


def test_quarters():
    assert quarter_of(date(2026, 12, 26)) == "2026-Q4" and quarter_of(date(2027, 1, 1)) == "2027-Q1"
    assert reviewed([{"quarter": "2026-Q4", "on": "2026-12-26"}], [], today=date(2026, 12, 30)) is True
    assert reviewed([], [entry("a", "2027-01-05", MIX, MIX)], today=date(2027, 3, 1)) is True
    assert reviewed([{"quarter": "2026-Q4", "on": "2026-12-26"}], [entry("a", "2026-12-05", MIX, MIX)], today=date(2027, 1, 1)) is False


def test_a_rate_against_three_months_before():
    pts = [(date(2026, 10, 2), "4.50"), (date(2026, 12, 25), "4.49")]
    assert months_change(pts, today=date(2026, 12, 26)) == {"date": "2026-12-25", "value": "4.49", "change": None, "from": None}  # not three months stored yet
    assert months_change([*pts, (date(2027, 1, 5), "4.80")], today=date(2027, 1, 6))["change"] == "0.30"
    assert months_change([], today=date(2027, 1, 6)) is None


def test_a_change_is_weighed_against_keeping_the_old_mix_until_the_next_change():
    more_gold = {**MIX, "gold": "20", "stocks": "25"}
    asked = []

    def growth(start, end):
        asked.append((start, end))
        return {"deposit": "0.01", "bond": "0.02", "gold": "0.10", "stocks": "-0.05"}
    first, second = change_effects([entry("a", "2026-10-01", MIX, more_gold), entry("b", "2026-12-01", more_gold, MIX)], growth=growth, today=date(2026, 12, 26))
    assert asked == [(date(2026, 10, 1), date(2026, 12, 1)), (date(2026, 12, 1), date(2026, 12, 26))]
    assert first["moved"] == [{"id": "gold", "by": "10", "growth": "0.10", "points": "0.0100"}, {"id": "stocks", "by": "-10", "growth": "-0.05", "points": "0.0050"}]
    assert first["difference"] == "0.0150" and first["days"] == 61 and second["difference"] == "-0.0150"


def test_what_cannot_be_weighed_says_why():
    growth = lambda a, b: {"deposit": None, "bond": "0", "gold": "0", "stocks": "0"}  # noqa: E731
    run = lambda *e, today=date(2026, 12, 26): [x["reason"] for x in change_effects(list(e), growth=growth, today=today)]  # noqa: E731
    assert run(entry("a", "2026-10-01", None, MIX)) == ["first"]  # nothing to compare with
    assert run(entry("a", "2026-10-01", MIX, {**MIX, "deposit": "45", "crypto": "0"})) == ["no_price"]  # crypto has no figures, the deposit has none this time
    assert run(entry("a", "2026-10-01", MIX, {**MIX, "gold": "15", "stocks": "30"}, phase="up")) == ["other_phase"]  # the mix of a phase not in force
    assert run(entry("a", "2026-12-26", MIX, {**MIX, "gold": "15", "stocks": "30"})) == ["today"]
