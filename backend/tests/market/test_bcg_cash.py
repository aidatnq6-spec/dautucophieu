"""Dòng tiền khớp ô BCG (owner, 15/12/2026; CGBA buổi 4 phần III và V): the four quarters to the BCG quarter, from the statements."""

from investment_agent.market.sector_compare import bcg_cash

B = 10**9


def _q(cfo=100, capex=-50, dep=30, div=-20):
    return {"cfo": cfo * B, "capex": capex * B, "depreciation": dep * B, "dividends_paid": div * B}


def _four(**kw):
    return {q: _q(**kw) for q in ("2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3")}


def _cell(o):
    return {"quy": "2026-09-30", "o": o}


def test_star_must_invest_beyond_depreciation():
    d = bcg_cash(_cell("Ngôi sao"), _four())
    assert (d["tu_quy"], d["den_quy"], d["khop"], d["canh_bao"], d["ly_do"]) == ("2025-Q4", "2026-Q3", True, False, None)
    assert d["cau"] == "Khớp Ngôi sao: capex 4 quý 200 tỷ, lớn hơn khấu hao 120 tỷ: đang đầu tư mở rộng."
    d = bcg_cash(_cell("Ngôi sao"), _four(capex=-30))
    assert (d["khop"], d["canh_bao"]) == (False, True)
    assert d["cau"] == ("Ngôi sao mà không đầu tư mở rộng: capex 4 quý 120 tỷ, không vượt khấu hao 120 tỷ; dừng đầu tư thì đối thủ dễ "
                        "giành phần tăng thêm (CGBA buổi 4).")


def test_cash_cow_must_harvest():
    d = bcg_cash(_cell("Bò sữa"), _four())
    assert (d["khop"], d["canh_bao"]) == (True, False)
    assert d["cau"] == "Khớp Bò sữa: tiền từ kinh doanh 4 quý 400 tỷ, trả cổ tức tiền mặt 80 tỷ."
    d = bcg_cash(_cell("Bò sữa"), _four(div=0))
    assert (d["khop"], d["canh_bao"]) == (False, True)
    assert d["cau"] == ("Bò sữa mà không thu hoạch: tiền từ kinh doanh 4 quý 400 tỷ, không trả cổ tức tiền mặt; theo bài, Bò sữa vắt "
                        "dòng tiền để chia cổ tức hay đầu tư mảng mới (CGBA buổi 4).")
    assert bcg_cash(_cell("Bò sữa"), _four(cfo=-10))["cau"].startswith("Bò sữa mà không thu hoạch: tiền từ kinh doanh 4 quý −40 tỷ, trả cổ tức")


def test_question_mark_says_which_road_and_dog_warns_on_negative_cfo():
    d = bcg_cash(_cell("Dấu hỏi"), _four())
    assert (d["khop"], d["canh_bao"]) == (None, False)
    assert d["cau"] == "Dấu hỏi đang dồn lực đầu tư: capex 4 quý 200 tỷ, lớn hơn khấu hao 120 tỷ."
    d = bcg_cash(_cell("Dấu hỏi"), _four(capex=-10))
    assert d["cau"] == ("Dấu hỏi chưa đầu tư mạnh: capex 4 quý 40 tỷ, không vượt khấu hao 120 tỷ; xem doanh nghiệp định giành thị phần "
                        "hay rút lui.")
    d = bcg_cash(_cell("Con chó"), _four(cfo=-10))
    assert (d["khop"], d["canh_bao"]) == (False, True)
    assert d["cau"] == "Con chó mà tiền từ kinh doanh 4 quý âm (−40 tỷ): lợi nhuận mỏng mà còn không ra tiền."
    d = bcg_cash(_cell("Con chó"), _four())
    assert (d["khop"], d["canh_bao"], d["cau"]) == (None, False, "Tiền từ kinh doanh 4 quý dương (400 tỷ).")


def test_missing_figures_or_quarters_say_so():
    quarters = _four()
    del quarters["2026-Q1"]["depreciation"]
    d = bcg_cash(_cell("Ngôi sao"), quarters)
    assert (d["cau"], d["khop"], d["canh_bao"]) == (None, None, False)
    assert d["ly_do"] == "Thiếu khấu hao quý 2026-Q1 trong báo cáo tài chính"
    quarters = _four()
    del quarters["2025-Q4"]
    assert bcg_cash(_cell("Bò sữa"), quarters)["ly_do"] == "Thiếu báo cáo tài chính quý 2025-Q4"
    assert bcg_cash({"quy": "2026-09-30", "o": None}, _four()) is None
    assert bcg_cash(None, _four()) is None
    assert bcg_cash(_cell("Ngôi sao"), {}) is None  # no statements kept for the ticker: no line
