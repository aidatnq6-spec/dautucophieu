import json

from investment_agent.market.statements import StatementStore

from signed_client import call
from test_history_stats_route import client

URL = "/internal/market/associate-split"


def test_the_board_sorts_by_reading_and_marks_a_changed_scope(tmp_path):
    c, clock = client(tmp_path)
    (tmp_path / "market-symbols.txt").write_text("AAA\nBBB\nCCC\nVCB\n", encoding="utf-8")
    (tmp_path / "industries.json").write_text(json.dumps({"sectors": {"VCB": "Ngân hàng"}}), encoding="utf-8")
    q = lambda parent, associates: {"npat": str(parent), "npat_parent": str(parent), "associates": str(associates)}  # noqa: E731
    store = StatementStore(tmp_path / "statements")
    store.save({"symbol": "AAA", "quarters": {"2025-Q3": q(10, 1), "2026-Q3": q(20, 2)}})
    store.save({"symbol": "BBB", "quarters": {"2025-Q3": q(10, 1), "2026-Q3": q(20, 30)}})
    store.save({"symbol": "CCC", "quarters": {"2025-Q3": q(10, 0), "2026-Q3": q(20, 0)}})
    StatementStore(tmp_path / "statements-financial").save({"symbol": "VCB", "quarters": {"2026-Q3": {"npat": "1", "npat_parent": "1"}}})
    folder = tmp_path / "filings" / "BBB"
    folder.mkdir(parents=True)
    (folder / "0000000000000001.json").write_text(json.dumps({"ma": "BBB", "id": "0000000000000001", "loai": "bctc", "ngay": "2026-10-28", "nguon": "u", "ocr": 0,
        "tieu_de": "Báo cáo tài chính hợp nhất quý 3 năm 2026", "trang": ["Từ ngày 1/1/2026, Tập đoàn thay đổi phương pháp hợp nhất đối với VT."]}), encoding="utf-8")
    out = call(c, clock, "GET", f"{URL}/quarter").json()
    assert [(r["symbol"], r["reading"]) for r in out["rows"]] == [("BBB", "only_associates"), ("AAA", "partly")]
    assert out["rows"][0]["scope"][0]["date"] == "2026-01-01" and out["rows"][1]["scope"] == []
    assert out["none"] == ["CCC"] and out["no_line"] == ["VCB"] and out["missing"] == []
    assert call(c, clock, "GET", f"{URL}/year").json()["missing"] == ["AAA", "BBB", "CCC"]
    assert call(c, clock, "GET", f"{URL}/decade").status_code == 422
