"""Chờ vượt đỉnh sóng 1 (spec 2026-12-28-song-elliott-design.md, bước 2)."""

from datetime import date, timedelta

from investment_agent.market.price_history import PriceHistoryStore
from investment_agent.market.wave_board import wave_board

WAVES = [150, 120, 135, 100, 125, 105, 118]
END = date(2026, 12, 25)


def save(root, symbol, closes, end=END):
    days = [end - timedelta(days=len(closes) - 1 - i) for i in range(len(closes))]
    PriceHistoryStore(root).save(symbol, {"closes": [[d.isoformat(), str(c)] for d, c in zip(days, closes)]})


def test_the_waiting_come_nearest_first_and_the_passed_latest_first(tmp_path):
    save(tmp_path, "AAA", [*WAVES, 119])
    save(tmp_path, "BBB", [*WAVES, 124])
    save(tmp_path, "CCC", [*WAVES, 126, 127, 128])
    save(tmp_path, "DDD", [*WAVES, 126])
    save(tmp_path, "EEE", [100, 101, 102])
    out = wave_board(tmp_path, ["AAA", "BBB", "CCC", "DDD", "EEE"])
    assert [r["symbol"] for r in out["waiting"]] == ["BBB", "AAA"] and [(r["symbol"], r["sessions"]) for r in out["passed"]] == [("DDD", 0), ("CCC", 2)]
    first = out["waiting"][0]
    assert (first["close"], first["top"]["price"], round(first["gap"], 4), round(first["given"], 2)) == (124.0, 125.0, 0.0081, 0.8)
    assert (first["before"]["price"], round(first["regained"], 2)) == (135.0, 0.71)
    assert first["top"]["t"] == "2026-12-22" and out["passed"][0]["passed"] == "2026-12-25"
    assert (out["date"], out["checked"], out["missing"]) == ("2026-12-25", 5, [])


def test_a_ticker_without_the_newest_session_is_told_missing(tmp_path):
    save(tmp_path, "AAA", [*WAVES, 119])
    save(tmp_path, "OLD", [*WAVES, 119], END - timedelta(days=1))
    out = wave_board(tmp_path, ["AAA", "OLD", "NON"])
    assert out["missing"] == ["OLD", "NON"] and out["checked"] == 1
    assert wave_board(tmp_path, []) == {"date": None, "checked": 0, "waiting": [], "passed": [], "missing": []}
