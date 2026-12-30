"""Bao lâu về lại đỉnh cũ (Elliott, Bài 24; spec 2026-12-28-song-elliott-design.md)."""

from investment_agent.domain.way_back import way_back


def test_the_running_fall_is_told_from_the_highest_close_with_the_past_falls_as_deep():
    c = [100, 85, 92, 101, 75, 70, 90, 102, 95, 103, 95, 78, 80]
    got = way_back(c)
    assert (got["top"], got["sessions"], round(got["off"], 4), got["floor"]) == (9, 3, round(1 - 80 / 103, 4), 0.2)
    assert got["past"] == [{"top": 3, "back": 7}]          # 15% in the first and 7% in the third are not as deep as 20%
    assert way_back([*c, 91])["floor"] == 0.1 and way_back([*c, 91])["past"] == [{"top": 0, "back": 3}, {"top": 3, "back": 7}]


def test_no_fall_is_told_under_ten_percent_or_without_prices():
    assert way_back([]) is None and way_back([100]) is None and way_back([100, 91]) is None
    assert way_back([100, 90])["floor"] == 0.1             # exactly 10% counts
    assert way_back([100, 60])["floor"] == 0.4 and way_back([100, 30])["floor"] == 0.4
    assert way_back([100, 50, 100]) is None                # back at the high: nothing runs
