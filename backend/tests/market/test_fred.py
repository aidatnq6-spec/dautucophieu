"""FRED through its official API when FRED_API_KEY is set (19/12/2026: Akamai answered 403 to about half of the public CSV downloads)."""
import json
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest

from investment_agent.market.fred import with_fred
from investment_agent.market.leading import FRED_CSV, parse_fred_csv

OBS = json.dumps({"observations": [{"date": "2026-12-10", "value": "120.5"}, {"date": "2026-12-11", "value": "."},
                                   {"date": "2026-12-14", "value": "121.0"}]})


def wrapped(answer, key="k-secret", **kw):
    asked = []

    def get(url):
        asked.append(url)
        if isinstance(answer, Exception):
            raise answer
        return answer
    return with_fred(get, key=key, sleep=kw.pop("sleep", lambda s: None), clock=kw.pop("clock", lambda: 0.0)), asked


def test_reads_the_api_and_gives_the_csv_the_parsers_know():
    get, asked = wrapped(OBS)
    text = get(FRED_CSV.format(series="DTWEXBGS") + "&cosd=2021-12-19")
    q = {k: v[0] for k, v in parse_qs(urlsplit(asked[0]).query).items()}
    assert urlsplit(asked[0]).hostname == "api.stlouisfed.org"
    assert q == {"series_id": "DTWEXBGS", "api_key": "k-secret", "file_type": "json", "observation_start": "2021-12-19"}
    assert [(d.isoformat(), v) for d, v in parse_fred_csv(text)] == [("2026-12-10", "120.5"), ("2026-12-14", "121")]


def test_an_alfred_vintage_is_the_figure_known_on_that_day():
    get, asked = wrapped(OBS)
    get("https://alfred.stlouisfed.org/graph/alfredgraph.csv?id=FEDTARMD&vintage_date=2026-09-15")
    q = parse_qs(urlsplit(asked[0]).query)
    assert q["realtime_start"] == q["realtime_end"] == ["2026-09-15"]


def test_without_a_key_the_public_csv_is_read_as_before():
    url = FRED_CSV.format(series="SOFR")
    get, asked = wrapped("csv", key="")
    assert get(url) == "csv" and asked == [url]


def test_other_hosts_are_untouched_and_never_see_the_key():
    get, asked = wrapped("page")
    assert get("https://sbv.gov.vn/vi/x?id=1") == "page" and asked == ["https://sbv.gov.vn/vi/x?id=1"]


def test_a_refusal_never_carries_the_key():
    request = httpx.Request("GET", "https://api.stlouisfed.org/fred/series/observations?api_key=k-secret")
    refusal = httpx.HTTPStatusError("400 for url ...api_key=k-secret", request=request, response=httpx.Response(400, request=request))
    get, _ = wrapped(refusal)
    with pytest.raises(httpx.HTTPStatusError) as caught:
        get(FRED_CSV.format(series="SOFR"))
    assert caught.value.response.status_code == 400
    assert "k-secret" not in str(caught.value) + str(caught.value.request.url) + str(caught.value.response.request.url)
    assert caught.value.__cause__ is None and caught.value.__suppress_context__


def test_calls_keep_the_one_second_the_robots_file_asks():
    now, slept = [100.0], []

    def sleep(s):
        slept.append(round(s, 3))
        now[0] += s
    get, _ = wrapped(OBS, sleep=sleep, clock=lambda: now[0])
    get(FRED_CSV.format(series="SOFR"))
    now[0] += 0.25
    get(FRED_CSV.format(series="EFFR"))
    get("https://sbv.gov.vn/")
    assert slept == [0.75]
