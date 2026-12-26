from decimal import Decimal

from investment_agent.domain.stock_groups import group_shares, stock_groups


def book(profits, revenue=None, *, start=2015, assets=2000, equity=500, cfo=100, paid=0):
    revenue = revenue or [1000] * len(profits)
    return {str(start + i): {"profit": str(p), "revenue": str(r), "total_assets": str(assets), "equity": str(equity), "cfo": str(cfo), "dividends_paid": str(-paid)} for i, (p, r) in enumerate(zip(profits, revenue))}


def ids(out):
    return [g["id"] for g in out["groups"]]


STEADY = [100] * 11


def test_a_steady_company_that_pays_out_is_defensive_and_nothing_else():
    out = stock_groups(book(STEADY, paid=60), sector="Thực phẩm")
    assert out["year"] == 2025 and ids(out) == ["defensive"] and out["missing"] == []
    assert out["groups"][0]["why"] == "5 năm liền dòng tiền kinh doanh dương và trả cổ tức tiền mặt, bằng 60% lợi nhuận."
    assert ids(stock_groups(book(STEADY, paid=30), sector="Thực phẩm")) == []


def test_profit_and_sales_growth_with_their_figures():
    out = stock_groups(book([100] * 8 + [120, 150, 190], [1000] * 8 + [1100, 1300, 1600]), sector=None)
    assert ids(out) == ["profit_growth", "sales_growth", "efficiency"]
    assert "bình quân 24% một năm; ROE 38%" in out["groups"][0]["why"] and "vòng quay tài sản 0,50 lên 0,80" in out["groups"][2]["why"]
    assert "profit_growth" not in ids(stock_groups(book([100] * 8 + [200, 150, 190]), sector=None))  # one year down


def test_profit_that_crashed_once_or_fell_hard_twice_is_cyclical():
    assert ids(stock_groups(book([100] * 7 + [45, 100, 100, 100]), sector=None)) == ["cyclical"]
    twice = stock_groups(book([100, 100, 65, 100, 100, 100, 60, 100, 100, 100, 100]), sector=None)
    assert twice["groups"][0]["why"] == "Trong 10 năm, lợi nhuận từng giảm mạnh: 2017 (−35%), 2021 (−40%)."
    assert ids(stock_groups(book([100] * 5 + [65] + [100] * 5), sector=None)) == []
    assert "2022 (chuyển lỗ)" in stock_groups(book([100] * 7 + [-5, 100, 100, 100]), sector=None)["groups"][0]["why"]


def test_a_company_that_once_grew_and_stopped():
    out = stock_groups(book([50, 60, 70, 80, 90] + [100] * 6, [500, 600, 700, 800, 900] + [1000] * 6), sector=None)
    assert ids(out) == ["mature"] and "từng tăng 15% một năm (2015–2020)" in out["groups"][0]["why"]


def test_banks_and_insurers_go_where_the_lesson_puts_them_and_lack_sales():
    bare = {y: {k: v for k, v in r.items() if k in ("profit", "equity", "cfo")} for y, r in book(STEADY).items()}
    bank = stock_groups(bare, sector="Ngân hàng")
    assert ids(bank) == ["cyclical"] and bank["missing"] == ["sales_growth", "efficiency", "mature"]
    assert ids(stock_groups(bare, sector="Bảo hiểm")) == ["defensive"]


def test_too_little_is_said_not_guessed():
    assert stock_groups({}, sector=None)["year"] is None
    short = stock_groups(book([100, 110]), sector=None)
    assert short["groups"] == [] and short["missing"] == ["profit_growth", "sales_growth", "efficiency", "cyclical", "defensive", "mature", "recovery"]


def test_the_share_of_the_stocks_held():
    placed = {"AAA": {"year": 2025, "groups": [{"id": "cyclical"}, {"id": "mature"}]}, "BBB": {"year": 2025, "groups": []}, "CCC": {"year": None, "groups": []}}
    out = group_shares(placed, {"AAA": Decimal(60), "BBB": Decimal(20), "CCC": Decimal(20), "DDD": None})
    assert out["groups"]["cyclical"] == "0.6000" and out["groups"]["mature"] == "0.6000" and out["none"] == "0.2000" and out["unread"] == ["CCC"] and out["unpriced"] == ["DDD"]
    assert group_shares({}, {})["none"] is None


def quarters(old, new):
    return {f"{2024 + i // 4}-Q{i % 4 + 1}": {"npat": str(v)} for i, v in enumerate([old] * 4 + [new] * 4)}


def test_return_on_assets_alone_can_show_the_third_kind():
    slow = book([100] * 7 + [100, 110, 120, 190], [1000] * 8 + [900, 850, 900])  # margin up, turnover down, ROA 5% to 9,5%
    why = next(g["why"] for g in stock_groups(slow, sector=None)["groups"] if g["id"] == "efficiency")
    assert why == "Lợi nhuận trên tổng tài sản (ROA) 5,0% năm 2022 lên 9,5%."
    assert "efficiency" not in ids(stock_groups(book([100] * 8 + [110, 120, 150], [1000] * 8 + [900, 850, 900]), sector=None))  # up, but only to 7,5%


def test_a_fallen_company_on_its_way_back():
    profits = [100, 100, 100, 100, 100, 200, 180, 60, 40, 70, 110]  # peak 2020, low 2023
    out = stock_groups(book(profits), sector=None, quarters=quarters(20, 30))
    why = next(g["why"] for g in out["groups"] if g["id"] == "recovery")
    assert why == "Lợi nhuận từ đỉnh 2020 còn 20% năm 2023; năm 2025 đã lên 55% đỉnh, bốn quý gần nhất cao hơn bốn quý trước."
    assert "recovery" not in ids(stock_groups(book(profits), sector=None, quarters=quarters(30, 20)))  # already turning down again
    assert "recovery" not in ids(stock_groups(book(profits[:-1] + [210]), sector=None, quarters=quarters(20, 30)))  # past its peak: no longer coming back
    assert "recovery" in stock_groups(book(profits), sector=None)["missing"]  # no quarters, no answer
