"""Lợi thế thương mại từ BCTC đã lưu (owner, 29/12/2026): taken from the company's own balance sheet only when it adds up to VNDirect's line."""

import json

from investment_agent.market.filings import FilingStore
from investment_agent.market.fundamentals import FundamentalsStore
from investment_agent.market.goodwill_notes import find_goodwill, sync_goodwill
from investment_agent.market.statements import StatementStore

KDC = "VI. Tài sản dài hạn khác 270 1.281.645.219.099 | 1.037.422.402.888\n3. Lợi thế thương mại 279 5 639.201.143.227|  724.239.589.576"
VSC = ("VII. Tài sản dài hạn khác 270 1.499.193.453.749 1.513.158.851.710\n4. Tài sản dài hạn khác 274 7.000.000.000 7.000.000.000\n"
       "5. Lợi thế thương mại 275 367.491.066.224 402.795.368.898")
MSN = "Tài sản dài hạn khác 270 10.901.403 10.968.806\nLợi thể thương mại 279 16 2.508.211 2.967.798"


def test_the_goodwill_line_alone_is_taken_when_it_is_vndirects_whole_line():
    assert find_goodwill(["bìa", KDC], 639_201_143_227) == {"so": "639201143227", "khac": "0", "trang": 2}


def test_the_form_before_thong_tu_99_numbers_the_block_260():
    old = "260 | VI. Tài sản dài hạn khác 4.291.581.669.749 | 1.037.422.402.888\n269 3. Lợi thế thương mại 4 695.893.440.792 724.239.589.576"
    assert find_goodwill([old], 695_893_440_792)["so"] == "695893440792"


def test_with_the_companys_own_other_long_term_assets_it_must_add_up():
    assert find_goodwill([VSC], 374_491_066_224) == {"so": "367491066224", "khac": "7000000000", "trang": 1}


def test_a_statement_in_million_dong_is_read_in_its_unit():
    assert find_goodwill([MSN], 2_508_211_000_000)["so"] == "2508211000000"


def test_a_figure_that_does_not_add_up_is_not_taken():
    assert find_goodwill([KDC], 639_201_143_228) is None  # one đồng off: a slip of the OCR, or another statement
    assert find_goodwill([KDC.replace("270", "xxx")], 639_201_143_227) is None  # a note, not the balance sheet
    assert find_goodwill([KDC], 0) is None and find_goodwill([], 5) is None


def test_two_readings_that_differ_are_not_chosen_between():
    page = "270\nTài sản dài hạn khác 274 1.000 2.000\nLợi thế thương mại 279 4.000 3.000"
    assert find_goodwill([page], 5_000) is None


def stored(tmp_path, total="639201143227", pages=(KDC,)):
    row = {"goodwill": "0", "other_long_item": total}
    StatementStore(tmp_path / "statements").save({"symbol": "KDC", "quarters": {"2025-Q4": {"goodwill": "0", "other_long_item": "5"}, "2026-Q3": row},
                                                  "years": {"2026": row}})
    FilingStore(tmp_path / "filings").save({"ma": "KDC", "id": "a" * 16, "loai": "bctc", "tieu_de": "BCTC hợp nhất quý 3 năm 2026", "ngay": "2026-10-30",
                                            "trang": list(pages)})


def test_the_job_keeps_the_figure_with_its_document_and_the_store_puts_it_beside_vndirects_lines(tmp_path):
    stored(tmp_path)
    assert sync_goodwill(tmp_path, ["KDC", "XXX"]) == {"found": 2, "kept": 2, "missing": {}, "errors": {}}
    record = StatementStore(tmp_path / "statements").read("KDC")
    assert record["quarters"]["2026-Q3"]["goodwill"] == record["years"]["2026"]["goodwill"] == "639201143227"
    assert record["quarters"]["2025-Q4"]["goodwill"] == "0"
    assert record["goodwill_bctc"]["2026-Q3"] == {"tai_lieu": "BCTC hợp nhất quý 3 năm 2026", "trang": 1}
    assert StatementStore(tmp_path / "statements").read_raw("KDC")["quarters"]["2026-Q3"]["goodwill"] == "0"  # the file stays the source's
    assert sync_goodwill(tmp_path, ["KDC"])["found"] == 0  # settled: not looked for again


def test_a_kept_figure_is_dropped_when_vndirects_line_changes(tmp_path):
    stored(tmp_path)
    sync_goodwill(tmp_path, ["KDC"])
    stored(tmp_path, total="700000000000")
    assert "goodwill" not in StatementStore(tmp_path / "statements").read("KDC")["quarters"]["2026-Q3"]
    assert sync_goodwill(tmp_path, ["KDC"]) == {"found": 0, "kept": 0, "missing": {"KDC": ["2026", "2026-Q3"]}, "errors": {}}
    assert json.loads((tmp_path / "goodwill-bctc" / "KDC.json").read_text(encoding="utf-8"))["quarters"] == {}


def test_the_fundamentals_year_gets_it_too(tmp_path):
    stored(tmp_path)
    sync_goodwill(tmp_path, ["KDC"])
    store = FundamentalsStore(tmp_path / "fundamentals")
    store.save({"symbol": "KDC", "annual": {"2026": {"other_long_item": "639201143227", "profit": "1"}}})
    record = store.read("KDC")
    assert record["annual"]["2026"]["goodwill"] == "639201143227" and record["goodwill_bctc"]["2026"]["trang"] == 1
