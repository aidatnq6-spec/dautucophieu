"""After a restart the first page view paid for the Firestore connection and the market files: the app now opens its main pages itself
once it is up, and keeps the connection open with one small read every 20 minutes."""

from investment_agent.api.auth import InternalAuthSettings, OwnerContext
from investment_agent.api.warmup import BOARD_PATHS, WARM_PATHS, keep_alive, refresh, wait_for_board, warm_once
from investment_agent.repositories.personal import MemoryDocumentStore, PersonalRepository

from signed_client import NOW, SECRET, TOKEN
from test_passive_income_route import client as passive_client

SETTINGS = InternalAuthSettings("owner-1", TOKEN, SECRET)


def test_the_main_pages_are_opened_once_with_signed_requests_the_app_accepts(tmp_path):
    c, clock = passive_client(tmp_path)  # an owner with data and a data folder
    assert warm_once(SETTINGS, get=lambda url, headers: c.get(url, headers=headers), clock=clock) == len(WARM_PATHS)
    assert "/internal/glance" in WARM_PATHS and "/internal/overview" in WARM_PATHS


def test_a_page_that_fails_does_not_stop_the_others_or_the_app():
    calls = []

    def get(url, headers):
        calls.append(url)
        raise OSError("not up yet")
    assert warm_once(SETTINGS, get=get, clock=lambda: NOW) == 0
    assert len(calls) == len(WARM_PATHS)


def test_keep_alive_reads_one_small_record_and_never_raises():
    store = MemoryDocumentStore()
    repo = PersonalRepository("owner-1", store)
    reads = []
    store_get = store.get_many
    store.get_many = lambda paths: reads.append(len(paths)) or store_get(paths)
    assert keep_alive(repo, "owner-1") is True and reads == [1]
    store.available = False
    assert keep_alive(repo, "owner-1") is False
    assert keep_alive(None, "owner-1") is False
    assert isinstance(OwnerContext("owner-1", "owner", "warmup"), OwnerContext)


def test_the_slow_board_is_worked_out_after_a_start_and_again_every_twenty_minutes():
    """So the figures of the 20:00 run are ready before the page is opened the next morning (owner, 31/12/2026)."""
    assert BOARD_PATHS == ("/internal/screener", "/internal/trend/clear-rules") and WARM_PATHS[-2:] == BOARD_PATHS  # the slowest last
    calls = []

    def get(url, headers):
        calls.append(url)
        raise OSError("busy")
    refresh(SETTINGS, None, get=get)
    assert [u.removeprefix("http://127.0.0.1:8000") for u in calls] == list(BOARD_PATHS)


def test_a_board_saved_by_the_evening_run_is_seen_within_seconds(tmp_path):
    """clear-rules-save writes data/clear-rules/<session>.json right after the new prices (31/12/2026)."""
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        if len(slept) == 3:
            (tmp_path / "clear-rules").mkdir()
    wait_for_board(tmp_path, sleep=sleep)
    assert len(slept) == 3 and max(slept) <= 15
    slept.clear()
    (tmp_path / "clear-rules" / "a.json").write_text("{}", encoding="utf-8")
    wait_for_board(tmp_path, sleep=slept.append)  # nothing new: on to the twenty-minute round
    assert sum(slept) == 20 * 60
    slept.clear()
    wait_for_board(None, sleep=slept.append)
    assert sum(slept) == 20 * 60
