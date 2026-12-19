"""FRED and ALFRED, through the official API when FRED_API_KEY is set (api.stlouisfed.org, a free key).

From 19/12/2026 Akamai answered 403 to about half of the public CSV downloads (fredgraph.csv), whatever the series and however far
apart the calls, so the API is the supported way in. Callers keep asking for the CSV address: the wrapper asks the API instead and
gives back the same two-column CSV ("." for a blank). Without a key the public CSV is read as before. Calls are at least a second
apart (fred.stlouisfed.org/robots.txt: Crawl-delay: 1). The key never leaves for another host and never shows in an error."""

from __future__ import annotations

import json
import os
import threading
import time
from typing import Callable
from urllib.parse import parse_qs, urlencode, urlsplit

API = "https://api.stlouisfed.org/fred/series/observations"
HOSTS = ("fred.stlouisfed.org", "alfred.stlouisfed.org")
MIN_GAP = 1.0


def _api_url(url: str, key: str) -> str:
    asked = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
    query = {"series_id": asked["id"], "api_key": key, "file_type": "json"}
    if "cosd" in asked:
        query["observation_start"] = asked["cosd"]
    if "vintage_date" in asked:
        query["realtime_start"] = query["realtime_end"] = asked["vintage_date"]
    return f"{API}?{urlencode(query)}"


def with_fred(get: Callable[[str], str], *, key: str | None = None, sleep: Callable[[float], None] = time.sleep,
              clock: Callable[[], float] = time.monotonic) -> Callable[[str], str]:
    """get, with FRED's addresses paced and, with a key, answered by the API. key None reads FRED_API_KEY."""
    key = (os.environ.get("FRED_API_KEY", "") if key is None else key).strip()
    lock, last = threading.Lock(), [None]

    def pace() -> None:
        with lock:
            if last[0] is not None and (wait := MIN_GAP - (clock() - last[0])) > 0:
                sleep(wait)
            last[0] = clock()

    def read(url: str) -> str:
        if urlsplit(url).hostname not in HOSTS:
            return get(url)
        pace()
        if not key:
            return get(url)
        import httpx
        try:
            text = get(_api_url(url, key))
        except httpx.HTTPStatusError as exc:
            request, code = httpx.Request("GET", url), exc.response.status_code
            raise httpx.HTTPStatusError(f"FRED API {code}", request=request, response=httpx.Response(code, request=request)) from None
        return "\n".join(["observation_date,value", *(f"{o['date']},{o['value']}" for o in json.loads(text)["observations"])]) + "\n"
    return read
