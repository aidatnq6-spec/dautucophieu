"""Tương quan ngành với VN-Index (MAI buổi 5, owner 20/12/2026)."""
import random
from datetime import date, timedelta

from investment_agent.valuation.sector_correlation import ATTACK, DEFEND, MIDDLE, label_of, sector_board

DAYS = [(date(2024, 1, 1) + timedelta(days=i)).isoformat() for i in range(601)]
R = random.Random(5)
MOVES = [R.choice((-0.02, -0.005, 0.004, 0.01, 0.015)) for _ in DAYS[1:]]


def walk(moves, start=100.0, days=DAYS):
    out, v = {days[0]: start}, start
    for d, m in zip(days[1:], moves):
        v *= 1 + m
        out[d] = v
    return out


INDEX = walk(MOVES)


def five(prefix, moves):
    return {f"{prefix}{i}": walk(moves) for i in range(5)}


def board(closes, name="Ngành"):
    return sector_board(closes, {s: name for s in closes}, INDEX)["nganh"][0]


def test_a_sector_moving_twice_the_index_has_correlation_one_and_beta_two():
    row = board(five("A", [2 * m for m in MOVES]))
    assert [(k["phien"], k["tuong_quan"], k["beta"]) for k in row["khung"]] == [(250, "1.00", "2.00"), (500, "1.00", "2.00")]
    assert (row["nhan"], row["so_ma"]) == (ATTACK, 5)
    falls = [m for m in MOVES[-250:] if m <= -0.01]
    assert row["phien_giam"] == {"so_phien": len(falls), "nganh": "-4.00", "vn_index": "-2.00"}


def test_the_labels_follow_the_owner_s_thresholds_on_250_sessions():
    assert [label_of(v) for v in (0.8, 0.797, 0.794, 0.606, 0.604, -0.5)] == [ATTACK, ATTACK, MIDDLE, MIDDLE, DEFEND, DEFEND]  # as the table shows it, two decimals


def test_a_sector_of_fewer_than_five_tickers_has_figures_but_no_label():
    closes = {k: v for k, v in five("A", MOVES).items() if k != "A0"}
    row = board(closes)
    assert row["khung"][0]["tuong_quan"] == "1.00" and row["nhan"] is None and row["ly_do_nhan"] == "Ngành chỉ có 4 mã có giá, cần ít nhất 5"


def test_a_session_counts_only_with_half_the_tickers_and_a_gap_is_never_bridged():
    closes = five("A", MOVES)
    for s in ("A0", "A1", "A2"):  # refreshed in turns: three of five stop ten sessions early
        closes[s] = {d: v for d, v in closes[s].items() if d <= DAYS[-11]}
    del closes["A3"][DAYS[300]]  # no price that day: neither the move into it nor the one out of it is made up
    got = sector_board(closes, {s: "Ngành" for s in closes}, INDEX)
    assert got["nganh"][0]["den_ngay"] == DAYS[-11] and got["den_ngay"] == DAYS[-1] and got["nganh"][0]["khung"][1]["tuong_quan"] == "1.00"


def test_too_short_a_history_gives_a_reason_not_a_figure():
    short = {s: {d: v for d, v in c.items() if d >= DAYS[-101]} for s, c in five("A", MOVES).items()}
    row = board(short)
    assert row["khung"][0] == {"phien": 250, "tuong_quan": None, "beta": None, "ly_do": "Chưa đủ 250 phiên (có 100)"}
    assert row["nhan"] is None and row["phien_giam"] is None and row["ly_do_nhan"] == "Chưa đủ 250 phiên (có 100)"


def test_sectors_come_highest_correlation_first_and_an_empty_store_says_so():
    noise = [R.choice((-0.01, 0.01)) for _ in MOVES]
    closes = {**five("N", noise), **five("A", MOVES)}
    rows = sector_board(closes, {s: "Nhiễu" if s[0] == "N" else "Theo" for s in closes}, INDEX)["nganh"]
    assert [r["nganh"] for r in rows] == ["Theo", "Nhiễu"] and rows[1]["nhan"] == DEFEND
    assert sector_board({}, {}, INDEX) == {"ly_do": "Chưa có giá của các mã HOSE trong kho"}
    assert sector_board(five("A", MOVES), {"A0": "x"}, {}) == {"ly_do": "Chưa có chuỗi giá VN-Index trong kho"}
