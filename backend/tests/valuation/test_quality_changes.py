"""Nhãn đổi (spec 27/12/2026, phần 3): labels newly on or off against the year before, from stored figures cut at each year's end."""

from investment_agent.valuation import quality_changes
from investment_agent.valuation.quality_changes import label_changes, up_to


def test_a_record_cut_at_a_year_keeps_nothing_later():
    record = {"symbol": "AAA", "years": {"2024": 1, "2025": 2}, "quarters": {"2024-Q4": 1, "2025-Q1": 2}, "annual": {"2025": {}}, "empty": {},
              "year_end_close": {"2025": 5}, "share_issues": [{"date": "2024-05-01"}, {"date": "2025-01-02"}], "ratios": {"2024-12-31": 1, "2025-03-31": 2}}
    cut = up_to(record, 2024)
    assert cut == {"symbol": "AAA", "years": {"2024": 1}, "quarters": {"2024-Q4": 1}, "annual": {}, "empty": {}, "year_end_close": {},
                   "share_issues": [{"date": "2024-05-01"}], "ratios": {"2024-12-31": 1}}
    assert up_to(None, 2024) is None


def _signs(monkeypatch, now: dict, before: dict):
    """report_quality answers by the latest year it is given."""
    def fake(record, sector, ratios=None, bank=None, statements=None, quarters=None):
        flags = now if "2025" in record["annual"] else before
        return {"signs": [{"id": k, "label": k.upper(), "flag": v, "detail": f"chi tiết {k}"} for k, v in flags.items()]}
    monkeypatch.setattr(quality_changes, "report_quality", fake)


RECORD = {"annual": {"2024": {"profit": "1"}, "2025": {"profit": "2"}}}


def test_only_labels_assessed_in_both_years_count(monkeypatch):
    _signs(monkeypatch, {"a": True, "b": False, "c": True, "d": True, "e": None, "f": True}, {"a": False, "b": True, "c": True, "d": None, "e": True})
    got = label_changes(RECORD, "Bán lẻ", 2025)
    assert [x["id"] for x in got["on"]] == ["a"] and [x["id"] for x in got["off"]] == ["b"] and got["reason"] is None
    assert got["on"][0] == {"id": "a", "label": "A", "detail": "chi tiết a"}


def test_a_missing_year_says_so_and_counts_nothing(monkeypatch):
    _signs(monkeypatch, {"a": True}, {"a": False})
    assert label_changes({"annual": {"2024": {"profit": "1"}}}, "Bán lẻ", 2025) == {"on": [], "off": [], "reason": "Chưa có số cả năm 2025"}
    assert label_changes({"annual": {"2025": {"profit": "1"}}}, "Bán lẻ", 2025)["reason"] == "Chưa có số cả năm 2024"
    assert label_changes(None, "Bán lẻ", 2025)["reason"] == "Chưa có số cả năm 2025"


def test_a_company_whose_own_year_ends_elsewhere_is_not_compared(monkeypatch):
    _signs(monkeypatch, {"a": True}, {"a": False})
    got = label_changes(RECORD, "Thực phẩm", 2025, year_end={"ngay": 30, "thang": 6})
    assert got["on"] == [] and "30/06" in got["reason"]
    assert label_changes(RECORD, "Thực phẩm", 2025, year_end={"ngay": 31, "thang": 12})["on"]


def test_a_later_year_in_the_store_is_left_out():
    """Real labels: revenue jumps in 2025; what 2026 holds changes nothing."""
    year = {"profit": "100", "revenue": "1000", "cfo": "90", "total_assets": "2000"}
    record = {"annual": {"2023": year, "2024": year, "2025": {**year, "profit": "-50"}, "2026": year}}
    got = label_changes(record, "Bán lẻ", 2025)
    assert got["reason"] is None and got == label_changes({"annual": {y: r for y, r in record["annual"].items() if y != "2026"}}, "Bán lẻ", 2025)
