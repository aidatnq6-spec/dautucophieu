from datetime import date, timedelta

import pytest

from investment_agent.domain.screener import ScreenError, average_volume, build_rows, entered, match, validate_screen

TODAY = date(2026, 11, 2)
SESSIONS = [(date(2026, 9, 1) + timedelta(days=i)).isoformat() for i in range(20)]
RECENT = [(TODAY - timedelta(days=20 - i)).isoformat() for i in range(20)]


def _cells(d1="up,>0", w="down,<0", rsi=45, zone="neutral", w_prev=None):
    w_cell = {"macd": w, "rsi": 50, "zone": "neutral", "macd_changed": w_prev is not None, "previous_macd": w_prev}
    return {"D1": {"macd": d1, "rsi": rsi, "zone": zone, "reason": None}, "W": w_cell}


def _rows(**over):
    base = dict(symbols=["FPT", "HPG", "VCB"],
                valuation={"FPT": {"verdict": "cheap", "quality": {"f_score": {"level": "strong"}}},
                           "HPG": {"verdict": "expensive", "quality": {"f_score": {"level": "weak"}}},
                           "VCB": {"verdict": "insufficient", "quality": {"f_score": None, "reason": "Chưa có chỉ số ngành"}}},
                trend={"FPT": _cells(w="up,>0", w_prev="down,<0"), "HPG": _cells(d1="down,<0", rsi=25, zone="oversold")},
                trend_meta={"session_date": TODAY.isoformat(), "previous_date": "2026-10-30"},
                chains={"FPT": ["tailwind"], "HPG": ["headwind", "neutral"]},
                foreign={"sessions": RECENT, "values": {"FPT": {d: "1.5" for d in RECENT}, "HPG": {d: "-2" for d in RECENT[1:]}}},
                events=[{"symbol": "HPG", "kind": "dividend_cash", "key_date": "2026-11-10"}, {"symbol": "FPT", "kind": "meeting", "key_date": "2026-12-20"}],
                events_known={"FPT", "HPG"}, held={"HPG"}, today=TODAY)
    return {r["symbol"]: r for r in build_rows(**{**base, **over})}


def test_each_ticker_gets_its_signal_values_or_none_with_a_reason():
    rows = _rows()
    fpt, hpg, vcb = rows["FPT"], rows["HPG"], rows["VCB"]
    assert fpt["values"] == {"verdict": "cheap", "quality": "strong", "macd_d": "up", "macd_w": "up", "macd_w_cross_up": "yes", "rsi_d": "neutral",
                             "chain": ["tailwind"], "foreign20": "buy", "event14": "no", "held": "no", "forensic": None,
                             "bcg": None, "capital": None, "short_funds": None, "roic_wacc": None,
                             "pe_sector": None, "pb_sector": None, "implied_growth": None, "beat3y": None, "fall3y": None, "cap": None, "volume15": None}
    assert fpt["foreign20_bn"] == "30.00"
    assert hpg["values"]["foreign20"] is None and hpg["missing"]["foreign20"] == f"Thiếu khối ngoại phiên {RECENT[0][8:10]}/{RECENT[0][5:7]}"
    assert hpg["values"]["rsi_d"] == "oversold" and hpg["values"]["event14"] == "yes" and hpg["values"]["held"] == "yes"
    assert hpg["values"]["macd_w_cross_up"] == "no"
    assert vcb["values"]["verdict"] is None and vcb["missing"]["verdict"] == "Chưa đủ số liệu định giá"
    assert vcb["missing"]["quality"] == "Chưa có chỉ số ngành" and vcb["missing"]["macd_d"] == "Chưa có trên bảng Xu hướng"
    assert vcb["missing"]["chain"] == "Mã không thuộc chuỗi giá trị nào"
    assert vcb["values"]["event14"] is None and vcb["missing"]["event14"] == "Chưa đọc Lịch sự kiện của mã"


def test_the_weekly_cross_up_needs_the_line_to_pass_its_signal_not_zero():
    rows = _rows(trend={"FPT": _cells(w="up,>0", w_prev="up,<0")})
    assert rows["FPT"]["values"]["macd_w_cross_up"] == "no"
    first = _rows(trend_meta={"session_date": TODAY.isoformat(), "previous_date": None})
    assert first["FPT"]["values"]["macd_w_cross_up"] is None and first["FPT"]["missing"]["macd_w_cross_up"] == "Chưa có phiên trước để so"


def test_a_stale_trend_board_or_foreign_record_is_missing_not_current():
    rows = _rows(trend_meta={"session_date": "2026-10-01", "previous_date": "2026-09-30"},
                 foreign={"sessions": SESSIONS, "values": {"FPT": {d: "1" for d in SESSIONS}}})
    assert rows["FPT"]["values"]["macd_d"] is None and rows["FPT"]["missing"]["macd_d"] == "Bảng Xu hướng chỉ tới 01/10/2026"
    assert rows["FPT"]["missing"]["foreign20"] == "Khối ngoại đã lưu chỉ tới 20/09/2026"
    few = _rows(foreign={"sessions": RECENT[:5], "values": {}})
    assert few["FPT"]["missing"]["foreign20"] == "Chưa đủ 20 phiên khối ngoại (5)"


def test_a_cells_own_reason_is_kept():
    rows = _rows(trend={"FPT": {"D1": {"macd": None, "rsi": None, "zone": None, "reason": "Lỗi nguồn"}, "W": {"macd": None, "reason": "Lỗi nguồn"}}})
    assert rows["FPT"]["missing"]["macd_d"] == "Lỗi nguồn"


def test_values_inside_a_criterion_are_or_and_criteria_are_and_missing_data_never_matches():
    rows = _rows()
    assert match({"verdict": ["cheap", "fair"], "macd_w_cross_up": ["yes"]}, rows["FPT"]) == (True, [])
    assert match({"verdict": ["cheap"], "quality": ["weak"]}, rows["FPT"]) == (False, [])
    assert match({"chain": ["neutral"]}, rows["HPG"]) == (True, [])  # one of its chains
    assert match({"verdict": ["cheap"]}, rows["VCB"]) == (False, ["verdict"])
    assert match({}, rows["VCB"]) == (True, [])


def test_screens_are_checked_before_saving():
    ok = validate_screen({"name": " Rẻ và mạnh ", "criteria": {"verdict": ["cheap"], "quality": ["strong"]}, "notify": True})
    assert ok["name"] == "Rẻ và mạnh" and ok["criteria"] == {"verdict": ["cheap"], "quality": ["strong"]} and ok["id"]
    for bad, code in (({"name": "", "criteria": {"verdict": ["cheap"]}}, "name_required"),
                      ({"name": "x", "criteria": {}}, "criteria_required"),
                      ({"name": "x", "criteria": {"verdict": ["cheapest"]}}, "invalid_criteria"),
                      ({"name": "x", "criteria": {"moon": ["yes"]}}, "invalid_criteria")):
        with pytest.raises(ScreenError) as err:
            validate_screen(bad)
        assert err.value.code == code


def test_only_tickers_new_to_a_screen_are_reported_and_the_first_run_is_a_baseline():
    assert entered({}, {"s1": ["FPT"]}) == {}
    assert entered({"s1": ["FPT"]}, {"s1": ["FPT", "HPG"], "s2": ["VCB"]}) == {"s1": ["HPG"]}
    assert entered({"s1": ["FPT", "HPG"]}, {"s1": ["FPT"]}) == {}


def test_the_two_misstatement_models_are_a_criterion_owner_12_12_2026():
    """M-Score (Beneish) and F-Score (Dechow) from Chất lượng báo cáo: the models flagged, "none" when the computed ones are quiet."""
    def q(m, d):
        return {"f_score": {"level": "medium"}, "signs": [{"id": "m_score", "flag": m}, {"id": "dechow_f", "flag": d}, {"id": "accruals", "flag": True}]}
    rows = _rows(valuation={"FPT": {"verdict": "cheap", "quality": q(True, True)}, "HPG": {"verdict": "fair", "quality": q(False, None)},
                            "VCB": {"verdict": "fair", "quality": {"f_score": {"level": "strong"}, "signs": []}}})
    assert rows["FPT"]["values"]["forensic"] == ["m_score", "dechow"]
    assert rows["HPG"]["values"]["forensic"] == ["none"]
    assert rows["VCB"]["values"]["forensic"] is None and rows["VCB"]["missing"]["forensic"] == "Chưa tính được M-Score và F-Score Dechow"
    none = _rows(valuation={"FPT": {"verdict": "cheap", "quality": q(None, None)}})["FPT"]
    assert none["values"]["forensic"] is None
    assert match({"forensic": ["dechow"]}, rows["FPT"]) == (True, []) and match({"forensic": ["m_score"]}, rows["HPG"]) == (False, [])


def _sector(o=None, nhom=None, canh_bao=False, bcg_reason=None, capital_reason=None):
    bcg = {"o": o, "ly_do": bcg_reason} if o or bcg_reason else None
    return {"thi_phan": {"bcg": bcg}, "cau_truc_von": {"nhom": nhom, "canh_bao": canh_bao, "ly_do": capital_reason}}


def test_bcg_capital_and_short_funding_from_the_research_page_owner_15_12_2026():
    """Ma trận BCG, Cấu trúc vốn (Định giá) and Vốn ngắn hạn tài trợ tài sản dài hạn (Chất lượng báo cáo) as criteria on Theo dõi (owner,
    15/12/2026), so the warned tickers show at once."""
    sign = lambda flag, detail="d": {"id": "short_funds_long", "flag": flag, "detail": detail}
    valuation = {"FPT": {"verdict": "cheap", "quality": {"f_score": {"level": "strong"}, "signs": [sign(True)]}},
                 "HPG": {"verdict": "fair", "quality": {"f_score": {"level": "weak"}, "signs": [sign(False)]}},
                 "VCB": {"verdict": "fair", "quality": {"f_score": None, "signs": [sign(None, "Không đánh giá: ngân hàng")]}}}
    rows = _rows(valuation=valuation, strategy={
        "FPT": _sector("Ngôi sao", "Vay quá mức, có nguy cơ phá sản", True),
        "HPG": _sector("Bò sữa", "Vay quá mức, không có nguy cơ phá sản", True)})
    fpt, hpg, vcb = rows["FPT"]["values"], rows["HPG"]["values"], rows["VCB"]
    assert (fpt["bcg"], fpt["capital"], fpt["short_funds"]) == ("star", "over_risk", "yes")
    assert (hpg["bcg"], hpg["capital"], hpg["short_funds"]) == ("cow", "over_dividend", "no")
    assert vcb["values"]["bcg"] is None and vcb["missing"]["bcg"] == "Chỉ xếp cho doanh nghiệp thường có So sánh ngành"
    assert vcb["missing"]["capital"] == "Chỉ xếp cho doanh nghiệp thường có So sánh ngành"
    assert vcb["missing"]["short_funds"] == "Không đánh giá: ngân hàng"
    more = _rows(strategy={"FPT": _sector("Dấu hỏi", "Vay quá mức, không có nguy cơ phá sản"), "HPG": _sector("Con chó", "Còn dư địa đòn bẩy"),
                           "VCB": _sector(None, None, bcg_reason="Thiếu doanh thu 4 quý cùng kỳ năm trước", capital_reason="Vốn chủ âm")})
    assert (more["FPT"]["values"]["bcg"], more["FPT"]["values"]["capital"]) == ("question", "over")
    assert (more["HPG"]["values"]["bcg"], more["HPG"]["values"]["capital"]) == ("dog", "room")
    assert more["VCB"]["missing"]["bcg"] == "Thiếu doanh thu 4 quý cùng kỳ năm trước" and more["VCB"]["missing"]["capital"] == "Vốn chủ âm"
    near = _rows(strategy={"FPT": _sector("Ngôi sao", "Gần mức của ngành"), "HPG": _sector(None, "Vay quá mức")})
    assert near["FPT"]["values"]["capital"] == "near" and near["HPG"]["values"]["capital"] == "over"
    assert near["HPG"]["missing"]["bcg"] == "Chưa có thị phần trong ngành để xếp ô"
    assert match({"capital": ["over_risk", "over_dividend"]}, rows["HPG"]) == (True, [])


def test_roic_against_wacc_is_a_criterion_owner_16_12_2026():
    """ROIC dưới WACC (CGBA bài 3.2) on Theo dõi: destroy below, create at or above; the reason when it cannot be told."""
    spread = lambda destroys, reason=None: {"roic_wacc": {"huy_gia_tri": destroys, "ly_do": reason}}
    rows = _rows(costs={"FPT": spread(True), "HPG": spread(False), "VCB": spread(None, "Chưa có WACC: Chưa có báo cáo theo quý (chỉ doanh nghiệp thường)")})
    assert rows["FPT"]["values"]["roic_wacc"] == "destroy" and rows["HPG"]["values"]["roic_wacc"] == "create"
    assert rows["VCB"]["values"]["roic_wacc"] is None
    assert rows["VCB"]["missing"]["roic_wacc"] == "Chưa có WACC: Chưa có báo cáo theo quý (chỉ doanh nghiệp thường)"
    assert _rows()["FPT"]["missing"]["roic_wacc"] == "Chưa tính được chi phí vốn"
    assert match({"roic_wacc": ["destroy"]}, rows["FPT"]) == (True, [])


def test_multiples_against_the_group_are_criteria_owner_16_12_2026():
    """Bội số lệch ngành: P/E and P/B beyond the HOSE group's Tukey fences on Theo dõi; the reason when it cannot be told."""
    gap = lambda pe, pb=None, reason=None: {"group": "Thép", "pe": {"level": pe, "reason": reason}, "pb": {"level": pb, "reason": "Chưa có P/B VNDirect của mã"}}
    valuation = {"FPT": {"verdict": "cheap", "quality": {}, "peer_gap": gap("high", "within")},
                 "HPG": {"verdict": "fair", "quality": {}, "peer_gap": gap(None, reason="P/E của mã không dương")},
                 "VCB": {"verdict": "fair", "quality": {}, "peer_gap": None}}
    rows = _rows(valuation=valuation)
    assert rows["FPT"]["values"]["pe_sector"] == "high" and rows["FPT"]["values"]["pb_sector"] == "within"
    assert rows["HPG"]["values"]["pe_sector"] is None and rows["HPG"]["missing"]["pe_sector"] == "P/E của mã không dương"
    assert rows["HPG"]["missing"]["pb_sector"] == "Chưa có P/B VNDirect của mã"
    assert rows["VCB"]["missing"]["pe_sector"] == "Chưa có nhóm cùng ngành trên HOSE"
    assert match({"pe_sector": ["high", "low"]}, rows["FPT"]) == (True, [])


def test_the_growth_todays_price_implies_is_a_criterion_against_long_term_growth_owner_16_12_2026():
    """DCF ngược on Bộ lọc: negative, from 0 up to the owner's long-term growth, or above it; the reason when it cannot be told."""
    dcf = lambda g, reason=None: {"dcf": {"tang_truong_ngam_dinh": g, "tang_truong_goc": "0.05", "reason": reason}}
    rows = _rows(costs={"FPT": dcf("0.0712"), "HPG": dcf("-0.008"),
                        "VCB": dcf(None, "FCFF bình quân 3 năm không dương: DCF không áp dụng")})
    assert rows["FPT"]["values"]["implied_growth"] == "high" and rows["HPG"]["values"]["implied_growth"] == "negative"
    assert rows["VCB"]["values"]["implied_growth"] is None
    assert rows["VCB"]["missing"]["implied_growth"] == "FCFF bình quân 3 năm không dương: DCF không áp dụng"
    assert _rows(costs={"FPT": dcf("0.05")})["FPT"]["values"]["implied_growth"] == "low"  # up to the long-term growth itself
    assert _rows()["FPT"]["missing"]["implied_growth"] == "Chưa tính được chi phí vốn"


def test_a_pb_high_because_of_its_roe_is_its_own_value_owner_16_12_2026():
    valuation = {"FPT": {"verdict": "cheap", "quality": {}, "peer_gap": {"group": "Thép", "pe": {"level": "within", "reason": None},
                                                                          "pb": {"level": "high_roe", "reason": None}}}}
    rows = _rows(valuation=valuation)
    assert rows["FPT"]["values"]["pb_sector"] == "high_roe"
    from investment_agent.domain.screener import CRITERIA
    assert CRITERIA["pb_sector"][1]["high_roe"] == "Cao vì ROE cao hơn ngành"


def test_a_pe_high_on_a_sunken_profit_is_its_own_value_owner_16_12_2026():
    from investment_agent.domain.screener import CRITERIA
    assert CRITERIA["pe_sector"][1]["high_drop"] == "Cao vì lợi nhuận 4 quý giảm mạnh"


def test_steadiness_over_three_years_is_two_criteria_with_the_figures_beside_them():
    rows = _rows(steady={"FPT": {"beat": 21, "windows": 25, "fall": "0.2500", "from": "2023-11", "to": "2026-11"}, "HPG": {"reason": "Chưa đủ 3 năm giá (có từ 28/04/2024)"}})
    assert rows["FPT"]["values"]["beat3y"] == "most" and rows["FPT"]["values"]["fall3y"] == "mild" and rows["FPT"]["steady"]["beat"] == 21
    assert rows["HPG"]["values"]["beat3y"] is None and rows["HPG"]["missing"]["fall3y"] == "Chưa đủ 3 năm giá (có từ 28/04/2024)" and rows["HPG"]["steady"] is None
    assert rows["VCB"]["missing"]["beat3y"] == "Chưa có giá dài hạn"
    assert match({"beat3y": ["most"], "fall3y": ["mild", "mid"]}, rows["FPT"]) == (True, [])


def test_market_cap_and_the_fifteen_session_volume_are_two_criteria_of_the_lesson():
    fresh = {"date": "2026-10-30"}
    rows = _rows(caps={"FPT": {"value": "1500000000000.0", **fresh}, "HPG": {"value": "1499999999999", **fresh}, "VCB": {"value": "9e14", "date": "2026-10-20"}},
                 volumes={"FPT": {"average": 100000}, "HPG": {"average": 99999}, "VCB": {"reason": "Thiếu khối lượng phiên 28/10"}})
    assert [rows[s]["values"]["cap"] for s in ("FPT", "HPG", "VCB")] == ["from", "under", None]
    assert [rows[s]["values"]["volume15"] for s in ("FPT", "HPG", "VCB")] == ["from", "under", None]
    assert rows["FPT"]["cap"] == "1500000000000" and rows["HPG"]["volume15"] == 99999 and rows["VCB"]["cap"] is None
    assert rows["VCB"]["missing"]["cap"] == "Vốn hóa đã lưu chỉ tới 20/10/2026" and rows["VCB"]["missing"]["volume15"] == "Thiếu khối lượng phiên 28/10"
    bare = _rows()["FPT"]
    assert bare["missing"]["cap"] == "VNDirect chưa có vốn hóa của mã" and bare["missing"]["volume15"] == "Chưa có khối lượng khớp lệnh trong kho"


def test_the_average_needs_every_one_of_the_last_fifteen_sessions():
    days = [TODAY - timedelta(days=i) for i in range(20, 0, -1)]
    bars = {d: 1000 * (i + 1) for i, d in enumerate(days)}
    assert average_volume(bars, days, today=TODAY) == {"average": 13000}  # sessions 6 to 20
    assert average_volume({d: v for d, v in bars.items() if d != days[10]}, days, today=TODAY) == {"reason": f"Thiếu khối lượng phiên {days[10]:%d/%m}"}
    assert average_volume({d: v for d, v in bars.items() if d != days[2]}, days, today=TODAY) == {"average": 13000}
    assert average_volume(bars, [*days, TODAY], today=TODAY) == {"average": 13000}  # today's bar is not in yet
    assert average_volume({d: bars[d] for d in days[:5]}, days, today=TODAY)["reason"].startswith("Khối lượng đã lưu chỉ tới")
    assert average_volume({d: bars[d] for d in days[10:]}, days[10:], today=TODAY) == {"reason": "Chưa đủ 15 phiên (10)"}
    assert average_volume({}, days, today=TODAY) == {"reason": "Chưa có khối lượng khớp lệnh trong kho"}
