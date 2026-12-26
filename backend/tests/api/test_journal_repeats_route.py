from signed_client import call
from test_journal_route import client

HEAD = "STT,Loại tài sản,Ngày giao dịch,Lệnh,Mã,SL tổng,Giá vốn,Giá trị vốn,Lãi/Lỗ,Lý do mua/ bán\n"
FPT = "Cổ phiếu,2026-03-02,Mua,FPT,100,50000,,,Lý do cũ\n"
HPG = "Cổ phiếu,2026-03-05,Mua,HPG,200,20000,,,Rẻ\n"
VCB = "Cổ phiếu,2026-03-06,Mua,VCB,10,60000,,,Một lần\n"


def load(c, clock, *rows, rid="c1"):
    text = HEAD + "".join(f"{i},{r}" for i, r in enumerate(rows, 1))
    assert call(c, clock, "POST", "/internal/journal/import", {"content": text, "commit": True, "request_id": rid}).status_code == 200


def view(c, clock):
    return call(c, clock, "GET", "/internal/journal/repeats").json()


def mark(c, clock, ids, value, version, rid):
    return call(c, clock, "PUT", "/internal/journal/repeats", {"ids": ids, "mark": value, "expected_version": version, "request_id": rid})


def old_count(c, clock):
    return call(c, clock, "GET", "/internal/hindsight").json()["imported"]


def test_identical_imported_lines_are_listed_as_groups_newest_first(tmp_path):
    c, clock = client(tmp_path)
    load(c, clock, FPT, FPT, HPG, VCB, HPG, HPG)
    out = view(c, clock)
    assert out["version"] == 0
    assert [(g["symbol"], g["count"], g["adjacent"], g["mark"]) for g in out["groups"]] == [("HPG", 3, False, None), ("FPT", 2, True, None)]
    fpt = out["groups"][1]
    assert (fpt["on"], fpt["kind"], fpt["asset"], fpt["qty"], fpt["price"], fpt["reason"]) == ("2026-03-02", "buy", "Cổ phiếu", "100", "50000", "Lý do cũ")


def test_a_repeated_group_counts_once_in_hindsight_and_stays_in_the_journal(tmp_path):
    c, clock = client(tmp_path)
    load(c, clock, FPT, FPT, HPG, HPG, HPG, VCB)
    before = len(call(c, clock, "GET", "/internal/journal").json()["entries"])
    assert (old_count(c, clock)["count"], old_count(c, clock)["repeats_left_out"]) == (6, 0)
    ids = {g["symbol"]: g["id"] for g in view(c, clock)["groups"]}
    saved = mark(c, clock, [ids["HPG"]], "repeat", 0, "m1").json()
    assert saved["version"] == 1 and {g["symbol"]: g["mark"] for g in saved["groups"]} == {"HPG": "repeat", "FPT": None}
    out = old_count(c, clock)
    assert (out["count"], out["repeats_left_out"]) == (4, 2) and [t["symbol"] for t in out["trades"]].count("HPG") == 1
    mark(c, clock, [ids["FPT"]], "real", 1, "m2")
    assert old_count(c, clock)["count"] == 4  # real orders all count
    mark(c, clock, [ids["HPG"]], None, 2, "m3")
    assert old_count(c, clock)["count"] == 6
    assert len(call(c, clock, "GET", "/internal/journal").json()["entries"]) == before


def test_several_groups_are_marked_at_once_and_a_lost_answer_can_be_sent_again(tmp_path):
    c, clock = client(tmp_path)
    load(c, clock, FPT, FPT, HPG, HPG)
    ids = [g["id"] for g in view(c, clock)["groups"]]
    for _ in range(2):
        out = mark(c, clock, ids, "real", 0, "m1")
        assert out.status_code == 200 and out.json()["version"] == 1 and {g["mark"] for g in out.json()["groups"]} == {"real"}
    assert mark(c, clock, ids, "repeat", 0, "m2").status_code == 409
    assert mark(c, clock, ["0" * 24], "real", 1, "m3").json()["code"] == "unknown_group"
    assert mark(c, clock, ids, "maybe", 1, "m4").status_code == 422


def test_a_group_that_grew_since_it_was_marked_asks_again(tmp_path):
    c, clock = client(tmp_path)
    load(c, clock, FPT, FPT)
    mark(c, clock, [view(c, clock)["groups"][0]["id"]], "repeat", 0, "m1")
    load(c, clock, FPT, FPT, FPT, rid="c2")
    group = view(c, clock)["groups"][0]
    assert group["count"] == 3 and group["mark"] is None and old_count(c, clock)["count"] == 3
