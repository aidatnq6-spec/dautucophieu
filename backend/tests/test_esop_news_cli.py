"""esop-news-sync (13/12/2026): the watched tickers' ESOP news into data/esop-news."""
import json

from investment_agent import cli


def test_the_command_lists_the_watched_tickers_news_and_prints_counts_only(tmp_path, capsys):
    (tmp_path / "market-symbols.txt").write_text("AAA\n", encoding="utf-8")
    row = {"newsId": "1", "newsType": "os", "tagCodes": "AAA", "newsTitle": "AAA: Báo cáo kết quả phát hành cổ phiếu ESOP", "newsDate": "2026-06-29"}
    code = cli.esop_news_sync(tmp_path, get_text=lambda url: json.dumps({"data": [row]}), sleep=lambda s: None)
    assert code == 0
    out = json.loads(capsys.readouterr().out)
    assert out == {"status": "ok", "tickers": 1, "with_news": 1, "errors": {}}
    assert json.loads((tmp_path / "esop-news" / "AAA.json").read_text(encoding="utf-8"))["tin"][0]["kind"] == "ket_qua"
