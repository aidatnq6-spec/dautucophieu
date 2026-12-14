"""Chấm điểm 5 áp lực cạnh tranh (CGBA buổi 1, 14/12/2026): the owner's scores of an ICB level-4 industry."""
import pytest

from investment_agent.domain.five_forces import FORCES, FiveForcesError, summary, validate

ALL = {k: {"score": 1, "reason": "lý do"} for k, _, _ in FORCES}


def test_a_full_sheet_adds_up_and_reads_its_band():
    assert summary(validate(ALL)) == {"total": 5, "band": "thap", "missing": []}
    mixed = validate({**ALL, "rivalry": {"score": -1, "reason": "x"}, "buyers": {"score": 0, "reason": "y"}, "suppliers": {"score": -1, "reason": "z"}})
    assert summary(mixed)["total"] == 0 and summary(mixed)["band"] == "trung_binh"
    harsh = validate({k: {"score": -1, "reason": "x"} for k, _, _ in FORCES})
    assert summary(harsh) == {"total": -5, "band": "khoc_liet", "missing": []}
    edge = validate({**ALL, "rivalry": {"score": 0, "reason": "x"}, "buyers": {"score": 0, "reason": "y"}, "suppliers": {"score": 0, "reason": "z"}})
    assert summary(edge)["total"] == 2 and summary(edge)["band"] == "trung_binh"  # +2 is still the middle band


def test_a_sheet_with_a_force_left_blank_has_no_total():
    out = validate({"rivalry": {"score": 1, "reason": "tập trung cao"}})
    assert out["rivalry"] == {"score": 1, "reason": "tập trung cao"} and out["buyers"] == {"score": None, "reason": ""}
    assert summary(out) == {"total": None, "band": None, "missing": ["new_entrants", "substitutes", "buyers", "suppliers"]}


@pytest.mark.parametrize("bad,code", [({"rivalry": {"score": 2, "reason": "x"}}, "invalid_score"),
                                      ({"rivalry": {"score": "1", "reason": "x"}}, "invalid_score"),
                                      ({"rivalry": {"score": True, "reason": "x"}}, "invalid_score"),
                                      ({"rivalry": {"score": 1, "reason": "  "}}, "missing_reason"),
                                      ({"rivalry": {"score": 1, "reason": "x" * 401}}, "missing_reason"),
                                      ({"other": {"score": 1, "reason": "x"}}, "unknown_force")])
def test_bad_scores_are_refused(bad, code):
    with pytest.raises(FiveForcesError) as e:
        validate(bad)
    assert e.value.code == code
