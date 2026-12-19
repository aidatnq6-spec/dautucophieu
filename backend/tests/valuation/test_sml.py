from datetime import datetime, timedelta

from investment_agent.valuation.sml import sml_board


def _series(returns, start=100.0, day0=datetime(2025, 1, 1)):
    day, price, out = day0, start, [(day0, start)]
    for r in returns:
        day += timedelta(days=1)
        price *= 1 + r
        out.append((day, price))
    return out


def _wave(n):
    return [0.01 if i % 3 == 0 else -0.009 if i % 3 == 1 else 0.0005 for i in range(n)]


def test_each_ticker_against_the_security_market_line():
    m = _wave(260)
    index = _series(m)
    rm = index[-1][1] / index[-251][1] - 1
    hi = _series([2 * x + 0.002 for x in m])  # β 2 with a daily edge: above the line
    lo = _series([0.5 * x - 0.001 for x in m])  # β 0,5 with a daily drag: below it
    out = sml_board({"AAA": hi, "BBB": lo}, index, rf={"value": "4.00", "date": "2025-09-01"})
    assert out["ly_do"] is None and out["phien"] == 250 and abs(float(out["rm"]) - rm) < 1e-4
    assert out["rf"] == {"value": "0.0400", "date": "2025-09-01"} and out["den_ngay"] == index[-1][0].date().isoformat()
    rows = {r["symbol"]: r for r in out["rows"]}
    a, b = rows["AAA"], rows["BBB"]
    assert a["beta"] == "2.0000" and a["loai"] == "tan_cong" and a["tren_duong"] is True
    assert b["beta"] == "0.5000" and b["loai"] == "phong_thu" and b["tren_duong"] is False
    for r in (a, b):
        ky = 0.04 + float(r["beta"]) * (float(out["rm"]) - 0.04)
        assert abs(float(r["ky_vong"]) - ky) < 1e-4 and abs(float(r["alpha"]) - (float(r["loi_suat"]) - ky)) < 1e-4
    assert abs(float(a["loi_suat"]) - (hi[-1][1] / hi[-251][1] - 1)) < 1e-4


def test_missing_inputs_give_reasons():
    m = _wave(260)
    index = _series(m)
    short = sml_board({"NEW": _series(m[:100], day0=datetime(2025, 6, 9))}, index, rf={"value": "4", "date": "2025-09-01"})
    assert short["rows"][0]["beta"] is None and short["rows"][0]["ly_do"] == "Chưa đủ 250 phiên chung với VN-Index (có 100)"
    stale = sml_board({"OLD": _series(m[:255])}, index, rf={"value": "4", "date": "2025-09-01"})
    assert stale["rows"][0]["alpha"] is None and stale["rows"][0]["ly_do"] == "Giá của mã dừng ở 2025-09-13, VN-Index đến 2025-09-18"
    assert sml_board({"AAA": index}, index, rf=None)["ly_do"] == "Chưa có lợi suất trái phiếu Chính phủ 10 năm"
    assert sml_board({"AAA": index}, index[:100], rf={"value": "4", "date": "x"})["ly_do"] == "Chưa đủ 250 phiên VN-Index"
    assert sml_board({"AAA": index}, index, rf={"value": "4", "date": "x"})["rows"][0]["loai"] == "bang_thi_truong"  # β = 1
