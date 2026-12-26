import pytest
from pydantic import ValidationError

from investment_agent.domain.portfolio_strategy import Strategy, strategy_checks, style_checks


def chosen(**over):
    return Strategy.model_validate({"choice": "margin", "time": "weekly", "max_loss": "20", "note": "", **over})


def year(**over):
    return {"year": 2026, "turnover": "0.5000", "partial": False, "fast": False, "debt": "none", "trade_days": 10, "weeks": 52, "months": 12, **over}


FALL = {"deepest": "0.1500", "peak": "2026-03-02", "trough": "2026-06-01", "now": "0.0200"}


def status(strategy, rows, fall=FALL):
    return {c["id"]: c["status"] for c in strategy_checks(strategy, rows, fall)}


def test_a_long_term_holder_who_turns_the_portfolio_over_three_times_is_told():
    checks = strategy_checks(chosen(), [year(turnover="3.0000", fast=True)], FALL)
    line = next(c for c in checks if c["id"] == "turnover-2026")
    assert line["status"] == "mismatch" and "300%" in line["text"] and "2026" in line["text"]


def test_what_matches_is_said_to_match():
    assert status(chosen(), [year()]) == {"turnover-2026": "ok", "debt-2026": "ok", "time-2026": "ok", "loss": "ok"}


def test_an_active_choice_with_a_slow_year_and_a_running_year_not_judged():
    assert status(chosen(choice="turnover"), [year()])["turnover-2026"] == "mismatch"
    assert status(chosen(choice="turnover"), [year(partial=True)])["turnover-2026"] == "unknown"
    assert status(chosen(), [year(partial=True)])["turnover-2026"] == "ok"


def test_debt_against_the_choice():
    assert status(chosen(), [year(debt="some")])["debt-2026"] == "mismatch"
    assert status(chosen(), [year(debt="undeclared")])["debt-2026"] == "unknown"
    assert status(chosen(choice="leverage"), [year()])["debt-2026"] == "mismatch"
    assert status(chosen(choice="both"), [year(debt="some", fast=True, turnover="2.5000")])["debt-2026"] == "ok"


def test_more_trading_days_than_the_time_set_aside():
    assert status(chosen(time="weekly"), [year(trade_days=53)])["time-2026"] == "mismatch"
    assert status(chosen(time="monthly"), [year(trade_days=13)])["time-2026"] == "mismatch"
    assert "time-2026" not in status(chosen(time="daily"), [year(trade_days=200)])
    assert status(chosen(choice="both", time="weekly"), [])["lesson"] == "mismatch"


def test_a_fall_past_the_tolerable_loss():
    assert status(chosen(max_loss="10"), [year()])["loss"] == "mismatch"
    assert status(chosen(), [], None) == {"loss": "unknown"}


def test_a_loss_outside_one_to_a_hundred_is_refused():
    for bad in ("0", "101"):
        with pytest.raises(ValidationError):
            chosen(max_loss=bad)


def styled(own=3, profiles=("C",), strategies=(3, 5), target=(10, 15), **over):
    record = {"falls": {"VIBF": {}, "index": {}}, "years": [{"year": 2025, "funds": {"VIBF": "0.1500"}}, {"year": 2024, "funds": {"VIBF": "0.0500"}}, {"year": 2023, "funds": {"VIBF": None}}]}
    checks = style_checks(chosen(**over), {"strategy": own}, {"profiles": list(profiles), "strategies": list(strategies), "target": list(target) if target else None}, record)
    return {c["id"]: c for c in checks}


def test_the_four_parts_and_the_chosen_strategy_against_what_is_done():
    out = styled(style=3, goal="12", method="a", skills="b", plan="c")
    assert [out[k]["status"] for k in ("parts", "done", "fit", "goal")] == ["ok"] * 4
    assert out["goal-funds"]["text"] == "Các quỹ thật đạt từ 12% trở lên: VIBF 1/2 năm."
    out = styled(own=2, style=1, goal="30", method=" ")
    assert [out[k]["status"] for k in ("parts", "done", "fit", "goal")] == ["unknown", "mismatch", "mismatch", "mismatch"]
    assert "thiếu cách làm, năng lực, kế hoạch hành động" in out["parts"]["text"] and "giống chiến lược 2 (năng động theo kịch bản thị trường) hơn." in out["done"]["text"]


def test_a_strategy_is_not_judged_on_what_is_not_known():
    out = styled(own=None, profiles=("A", "C"), target=None, style=3, goal="12")
    assert out["done"]["status"] == out["fit"]["status"] == "unknown" and "goal" not in out
    assert styled(profiles=(), strategies=(), target=None, style=3)["fit"]["status"] == "unknown"
    assert set(styled()) == {"parts"}
