import json

from signed_client import call
from test_history_stats_route import client

URL = "/internal/history-stats/rules"


def test_the_kept_results_are_served_as_they_are(tmp_path):
    c, clock = client(tmp_path)
    assert call(c, clock, "GET", URL).json() == {"reason": "not_yet"}
    (tmp_path / "rule-checks.json").write_text(json.dumps({"month": "2026-12", "rules": []}), encoding="utf-8")
    assert call(c, clock, "GET", URL).json() == {"month": "2026-12", "rules": [], "reason": None}


def test_only_the_owner_reads_them(tmp_path):
    c, _ = client(tmp_path)
    assert c.get(URL).status_code in (401, 403)
