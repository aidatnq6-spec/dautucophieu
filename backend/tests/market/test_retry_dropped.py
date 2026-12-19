"""Thử lại khi rớt mạng (20/12/2026): one timeout or dropped connection no longer fails a ticker in the 20:00 steps that read many."""

import json
from datetime import datetime, timezone

import httpx
import pytest

from investment_agent.market.esop_news import sync_esop_news
from investment_agent.market.filings import sync_filings
from investment_agent.market.holders_sync import sync_holders
from investment_agent.market import leading
from investment_agent.market.leading import RETRY_DELAYS
from investment_agent.market.personnel_news import sync_personnel_news
from investment_agent.market.price_history import sync_price_history

NOW = datetime(2026, 12, 20, 13, tzinfo=timezone.utc)
EMPTY = json.dumps({"data": []})


def drops_once(answer):
    """Every address drops the first time it is asked, as VNDirect did on 18 and 19/12/2026, then answers."""
    seen = set()

    def get(url):
        if url not in seen:
            seen.add(url)
            raise httpx.ConnectTimeout("dropped")
        return answer(url) if callable(answer) else answer
    return get


def test_a_dropped_answer_is_asked_again_after_the_pauses():
    slept, asked = [], []

    def get(url):
        asked.append(url)
        if len(asked) < 3:
            raise httpx.RemoteProtocolError("cut")
        return "ok"
    assert leading.with_retries(get, slept.append)("u") == "ok"
    assert len(asked) == 3 and slept == list(RETRY_DELAYS)


def test_a_final_answer_is_not_asked_again():
    asked = []

    def get(url):
        asked.append(url)
        raise httpx.HTTPStatusError("404", request=httpx.Request("GET", "https://x.vn"), response=httpx.Response(404))
    with pytest.raises(httpx.HTTPStatusError):
        leading.with_retries(get, lambda s: None)("u")
    assert asked == ["u"]


def test_a_source_that_is_down_is_tried_once_an_address_until_one_answers():
    """Two addresses in a row failing every try: the source is down, and waiting on each of 60 tickers would hold the run for hours."""
    asked, down = [], {"on": True}

    def get(url):
        asked.append(url)
        if down["on"] or url == "g":
            raise httpx.ConnectTimeout("down")
        return "ok"
    read = leading.with_retries(get, lambda s: None)
    for url in "abcd":
        with pytest.raises(httpx.ConnectTimeout):
            read(url)
    assert asked == ["a"] * 3 + ["b"] * 3 + ["c", "d"]
    down["on"] = False
    assert read("e") == "ok"
    with pytest.raises(httpx.ConnectTimeout):
        read("g")
    assert asked[-3:] == ["g"] * 3  # answering again: patient again


def test_price_history_reads_a_ticker_dropped_once(tmp_path):
    get = drops_once(json.dumps({"data": [{"code": "DQC", "date": "2026-12-18", "adClose": 10.5}]}))
    out = sync_price_history(tmp_path, get=get, now=NOW, symbols=["DQC"], sleep=lambda s: None)
    assert out["status"] == "ok" and out["updated"] == 1 and out["failed"] == {}


def test_the_news_steps_read_a_ticker_dropped_once(tmp_path):
    for sync in (sync_esop_news, sync_personnel_news):
        out = sync(tmp_path, ["NLG"], get_text=drops_once(EMPTY), now=NOW, sleep=lambda s: None)
        assert out["tickers"] == 1 and out["errors"] == {}


def test_holders_and_notices_read_a_ticker_dropped_once(tmp_path):
    people = drops_once(lambda symbol: {"shareholders": [], "officers": []})
    out = sync_holders(tmp_path, ["AAA"], people_fetch=people, get=drops_once(EMPTY), now=NOW, sleep=lambda s: None)
    assert out["status"] == "ok" and out["people"]["refreshed"] == 1 and out["insider"]["refreshed"] == 1


def test_filings_read_a_source_page_and_a_file_dropped_once(tmp_path):
    news = json.dumps({"data": [{"newsTitle": "KDH: Nghị quyết HĐQT", "newsDate": "2026-12-18", "newsType": "resolutions", "dstockUrl": "https://d.vn/1",
                                 "attachments": [{"name": "x.pdf", "url": "https://v.vn/nq.pdf"}]}]})
    text = drops_once(lambda url: "" if url.endswith("/robots.txt") else news if "api-finfo" in url else EMPTY)
    out = sync_filings(tmp_path, ["KDH"], get_text=text, get_bytes=drops_once(b"pdf"), read_pdf=lambda data: (["trang"], 0), now=NOW, sleep=lambda s: None)
    assert len(out["read"]) == 1 and out["errors"] == {} and "page_errors" not in out


def test_three_tries_of_a_silent_download_fit_the_180_s_a_file_is_given(monkeypatch):
    from investment_agent.cli import _filings_get_bytes
    seen = {}

    class Client:
        def __init__(self, *, timeout, **kw):
            seen["timeout"] = timeout

        def stream(self, *a):
            raise httpx.ReadTimeout("silent")
    monkeypatch.setattr(httpx, "Client", Client)
    with pytest.raises(httpx.ReadTimeout):
        _filings_get_bytes("https://v.vn/a.pdf")
    assert 3 * seen["timeout"] + sum(RETRY_DELAYS) <= 190
