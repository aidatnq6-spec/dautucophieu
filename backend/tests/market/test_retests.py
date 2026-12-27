from datetime import date, timedelta

from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.retests import retest_board

LEVELS = [130.0] * 6 + [115.0, 100.0, 112.0, 120.0, 108.0, 98.0, 108.0]


def days(n):
    return [(date(2026, 9, 1) + timedelta(days=i)).isoformat() for i in range(n)]


def board(tmp_path, levels, volume):
    PriceHistoryStore(tmp_path).save("AAA", {"closes": [[d, str(v)] for d, v in zip(days(len(levels)), levels)]})
    asked = []

    def volumes(symbol, first, last):
        asked.append((symbol, first, last))
        return volume(days(len(levels)))
    return retest_board(tmp_path, ["AAA", "NONE"], volumes), asked


def quiet(ds):
    return {d: 1000 if i < 9 else 100 for i, d in enumerate(ds)}


def test_a_quiet_test_is_listed_with_the_two_levels_to_watch(tmp_path):
    out, asked = board(tmp_path, LEVELS, quiet)
    (row,) = out["rows"]
    d = days(len(LEVELS))
    assert (row["state"], row["top"], row["test"], row["out"], row["close"]) == ("waiting", {"price": 120.0, "on": d[9]}, {"price": 98.0, "on": d[11]}, None, 108.0)
    assert row["volume_share"] < 0.7 and row["to_top"] == 0.1111 and out["missing"] == ["NONE"] and out["checked"] == 1
    assert asked == [("AAA", d[0], d[12])]


def test_a_pass_stays_twenty_sessions_and_other_volumes_are_only_counted(tmp_path):
    passed, _ = board(tmp_path, [*LEVELS, 121.0, *[122.0] * 19], quiet)
    assert [r["state"] for r in passed["rows"]] == ["passed"]
    assert board(tmp_path, [*LEVELS, 121.0, *[122.0] * 20], quiet)[0]["rows"] == []
    loud, _ = board(tmp_path, LEVELS, lambda ds: dict.fromkeys(ds, 100))
    assert (loud["rows"], loud["loud"], loud["unread"]) == ([], 1, [])
    assert board(tmp_path, LEVELS, lambda ds: {})[0]["unread"] == ["AAA"]
