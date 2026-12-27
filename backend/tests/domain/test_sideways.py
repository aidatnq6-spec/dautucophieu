"""Mã đang đi ngang (DHE Bài 09, spec 2026-12-27-di-ngang-design.md)."""

from datetime import datetime, timedelta, timezone

from investment_agent.domain.sideways import flat_now, is_flat, kept_share, week_changes


def test_a_straight_rise_keeps_all_it_walked_and_a_saw_keeps_nothing():
    rise, saw = [100.0 + i for i in range(61)], [100.0 + i % 2 for i in range(61)]
    assert kept_share(rise, 60) == 1.0 and is_flat(rise, 60) is False
    assert kept_share(rise[::-1], 60) == -1.0
    assert kept_share(saw, 60) == 0.0 and is_flat(saw, 60) is True
    assert kept_share(rise, 59) is None and is_flat([5.0] * 61, 60) is None  # too short; a price that never moved says nothing


def test_the_state_tells_its_range_and_how_long_it_has_lasted():
    saw = [100.0 + i % 2 for i in range(66)]
    out = flat_now(saw, [])
    assert (out["flat"], out["sessions"], out["low"], out["high"], out["week_changes"]) == (True, 6, 100.0, 101.0, None)
    assert flat_now([100.0 + i for i in range(70)], [])["sessions"] == 0
    assert flat_now([], []) is None


def test_the_weekly_changes_of_side_are_counted_in_the_last_twelve():
    assert week_changes([100.0 + i for i in range(22)]) == 0
    assert week_changes([100.0] * 12 + [110.0, 90.0] * 6) == 12
    assert week_changes([100.0] * 21) is None


def test_the_board_lists_only_the_flat_ones(tmp_path):
    from datetime import date

    from investment_agent.market.flat_board import flat_board
    from investment_agent.market.price_history import PriceHistoryStore
    store, day = PriceHistoryStore(tmp_path), lambda i: (date(2026, 1, 1) + timedelta(days=i)).isoformat()
    store.save("SAW", {"closes": [[day(i), str(100 + i % 2)] for i in range(70)]})
    store.save("UPP", {"closes": [[day(i), str(100 + i)] for i in range(70)]})
    store.save("NEW", {"closes": [[day(i), "10"] for i in range(60, 70)]})
    store.save("OLD", {"closes": [[day(i), "10"] for i in range(20)]})
    out = flat_board(tmp_path, ["SAW", "UPP", "NEW", "OLD", "NONE"], datetime(2026, 3, 12, 20, tzinfo=timezone(timedelta(hours=7))))
    assert [r["symbol"] for r in out["rows"]] == ["SAW"] and (out["checked"], out["short"], out["missing"]) == (2, ["NEW"], ["OLD", "NONE"])
