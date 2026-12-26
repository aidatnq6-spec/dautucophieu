from investment_agent.market.index_turnover import refresh_turnover, turnover


def rows(*pairs):
    return {"data": [{"code": "VNINDEX", "date": d, "nmValue": v} for d, v in pairs]}


def test_every_session_read_is_kept_and_the_latest_reading_of_a_day_wins(tmp_path):
    assert turnover(tmp_path) == {}
    assert refresh_turnover(tmp_path, get=lambda u: rows(("2026-12-24", 10.0), ("2026-12-25", 5.0), ("2026-12-23", 0))) == {"status": "ok", "days": 2}
    refresh_turnover(tmp_path, get=lambda u: rows(("2026-12-25", 12.0)))
    assert {d.isoformat(): v for d, v in turnover(tmp_path).items()} == {"2026-12-24": 10.0, "2026-12-25": 12.0}


def test_a_bad_answer_keeps_what_was_there(tmp_path):
    refresh_turnover(tmp_path, get=lambda u: rows(("2026-12-24", 10.0)))
    for bad in ({"data": []}, "x"):
        assert refresh_turnover(tmp_path, get=lambda u: bad)["status"] == "error"
    assert len(turnover(tmp_path)) == 1
