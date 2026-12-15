"""holders-sync (15/12/2026): the watched tickers' holders and HOSE notices, counts only."""
import json

from investment_agent import cli


def test_the_command_reads_the_watchlist_and_prints_counts_only(tmp_path, capsys):
    (tmp_path / "market-symbols.txt").write_text("AAA\n", encoding="utf-8")
    people = {"shareholders": [], "officers": [], "ownership": None, "structure": None}
    code = cli.holders_sync(tmp_path, people_fetch=lambda s: people, get_text=lambda url: json.dumps({"data": []}), sleep=lambda s: None)
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out == {"status": "ok", "symbols": 1, "people": {"refreshed": 1, "kept": 0, "failed": 0}, "insider": {"refreshed": 1, "kept": 0, "failed": 0},
                   "personnel": {"tickers": 1, "with_news": 0, "failed": 0}}
    assert (tmp_path / "personnel-news" / "AAA.json").is_file()  # Đổi lãnh đạo (15/12/2026)
    assert "AAA" not in json.dumps(out)
