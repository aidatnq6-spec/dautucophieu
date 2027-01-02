"""The version of the data folder: any market file added, changed or removed gives another one; what the app itself writes as it runs does not."""

import os

from investment_agent.market.data_stamp import data_stamp


def test_any_market_file_changes_the_stamp(tmp_path):
    (tmp_path / "statements").mkdir()
    file = tmp_path / "statements" / "FPT.json"
    seen = {data_stamp(tmp_path)}
    file.write_text("1")
    seen.add(data_stamp(tmp_path))
    file.write_text("22")
    seen.add(data_stamp(tmp_path))
    os.utime(file, ns=(1, 1))  # same size, written at another time
    seen.add(data_stamp(tmp_path))
    (tmp_path / "statements" / "HPG.json").write_text("1")
    seen.add(data_stamp(tmp_path))
    assert len(seen) == 5
    assert data_stamp(tmp_path) in seen


def test_a_source_nobody_listed_still_counts(tmp_path):
    before = data_stamp(tmp_path)
    (tmp_path / "mot-nguon-moi").mkdir()
    (tmp_path / "mot-nguon-moi" / "a.json").write_text("1")
    assert data_stamp(tmp_path) != before


def test_visits_slow_calls_and_databases_do_not_count(tmp_path):
    before = data_stamp(tmp_path)
    (tmp_path / "usage").mkdir()
    (tmp_path / "usage" / "visits.json").write_text("{}")
    (tmp_path / "jobs.sqlite").write_text("x")
    (tmp_path / "jobs.sqlite-wal").write_text("x")
    assert data_stamp(tmp_path) == before


def test_a_folder_that_is_not_there_has_a_stamp(tmp_path):
    assert data_stamp(tmp_path / "missing") == data_stamp(tmp_path / "missing")
