"""The first view after a restart (owner, 02/01/2027): the ticker notes come in one batch, and one Định giá board serves every block that asks."""

from datetime import date

from investment_agent.api.auth import OwnerContext
from investment_agent.market.view import EmptyMarket
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository, read_scope
from investment_agent.services import fixed_asset_notes, holdings_view

OWNER = OwnerContext("owner-1", "owner", "test")
TODAY = date(2027, 1, 2)
SYMBOLS = ["AAA", "BBB", "CCC", "DDD"]


class CountingStore(MemoryDocumentStore):
    batches = 0

    def get_many(self, paths):
        self.batches += 1
        return super().get_many(paths)


def _repo():
    store = CountingStore()
    return PersonalRepository("owner-1", store), store


def _watch(tmp_path):
    (tmp_path / "market-symbols.txt").write_text("\n".join(SYMBOLS), encoding="utf-8")


def _count_boards(monkeypatch):
    made, real = [], holdings_view.reference_board
    monkeypatch.setattr(holdings_view, "reference_board", lambda *a, **k: made.append(1) or real(*a, **k))
    return made


def _board(tmp_path, repo, held=frozenset(), today=TODAY):
    return holdings_view.fair_value_board(tmp_path, EmptyMarket(), repo, OWNER, held=set(held), today=today)


def test_the_notes_of_every_ticker_come_in_one_round_trip(tmp_path):
    _watch(tmp_path)
    repo, store = _repo()
    with read_scope():
        fixed_asset_notes.due_lines(repo, OWNER, tmp_path, today=TODAY)
        assert store.batches == 1  # no record yet: the heads alone
        fixed_asset_notes.incentive_lines(repo, OWNER, tmp_path, today=TODAY)
        assert store.batches == 1
    with read_scope():
        fixed_asset_notes.incentive_lines(repo, OWNER, tmp_path, today=TODAY)
        assert store.batches == 2


def test_one_board_serves_every_caller_and_marks_each_ones_held_tickers(tmp_path, monkeypatch):
    _watch(tmp_path)
    repo, made = _repo()[0], _count_boards(monkeypatch)
    first = _board(tmp_path, repo, {"AAA"})
    second = _board(tmp_path, repo, {"BBB"})
    assert len(made) == 1
    assert [r["symbol"] for r in first["rows"] if r["held"]] == ["AAA"]
    assert [r["symbol"] for r in second["rows"] if r["held"]] == ["BBB"]


def test_a_caller_that_changes_its_board_changes_nobody_elses(tmp_path):
    _watch(tmp_path)
    repo = _repo()[0]
    _board(tmp_path, repo)["rows"][0]["symbol"] = "ZZZ"
    assert _board(tmp_path, repo)["rows"][0]["symbol"] != "ZZZ"


def test_a_new_day_a_new_file_or_a_new_entry_works_the_board_out_again(tmp_path, monkeypatch):
    _watch(tmp_path)
    repo, made = _repo()[0], _count_boards(monkeypatch)
    _board(tmp_path, repo)
    _board(tmp_path, repo, today=date(2027, 1, 3))
    assert len(made) == 2
    (tmp_path / "statements").mkdir()
    (tmp_path / "statements" / "AAA.json").write_text("{}", encoding="utf-8")
    _board(tmp_path, repo, today=date(2027, 1, 3))
    assert len(made) == 3
    repo.write(OWNER, "settings", "esop_AAA", {"entries": [{"year": 2025, "date": "2025-06-01", "shares": "1000", "price": "10000"}]}, expected_version=0, request_id="e1")
    _board(tmp_path, repo, today=date(2027, 1, 3))
    assert len(made) == 4
