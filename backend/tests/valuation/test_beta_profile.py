from datetime import datetime, timedelta

from investment_agent.valuation.beta_profile import beta_profile


def _series(returns, start=100.0):
    day, price, out = datetime(2024, 1, 1), start, [(datetime(2024, 1, 1), start)]
    for r in returns:
        day += timedelta(days=1)
        price *= 1 + r
        out.append((day, price))
    return out


def _wave(n):
    return [0.01 if i % 3 == 0 else -0.004 if i % 3 == 1 else 0.002 * ((i % 7) - 3) for i in range(n)]


def test_beta_and_r2_over_each_window_against_the_index():
    m = _wave(520)
    noise = [0.003 if i % 2 else -0.003 for i in range(520)]
    stock = _series([1.5 * x + e for x, e in zip(m, noise)])
    out = beta_profile(stock, _series(m), _series(m))
    rows = {k["phien"]: k for k in out["khung"]}
    assert set(rows) == {100, 250, 500}
    for row in rows.values():
        assert row["ly_do"] is None and abs(float(row["beta"]) - 1.5) < 0.1
        assert 0 < float(row["r2"]) < 1 and abs(float(row["r2"]) + float(row["rieng"]) - 1) < 1e-9
    assert out["vn30"]["phien"] == 250 and abs(float(out["vn30"]["beta"]) - 1.5) < 0.1
    assert out["den_ngay"] == stock[-1][0].date().isoformat()


def test_exact_multiple_gives_r2_of_one():
    m = _wave(300)
    out = beta_profile(_series([2 * x for x in m]), _series(m), [])
    row = next(k for k in out["khung"] if k["phien"] == 250)
    assert row["beta"] == "2.0000" and row["r2"] == "1.0000" and row["rieng"] == "0.0000"
    assert out["vn30"]["beta"] is None and out["vn30"]["ly_do"] == "Chưa có chuỗi giá VN30"


def test_a_short_history_gives_a_reason_instead_of_a_number():
    m = _wave(180)
    out = beta_profile(_series(m), _series(m), _series(m))
    rows = {k["phien"]: k for k in out["khung"]}
    assert rows[100]["beta"] == "1.0000"
    assert rows[250]["beta"] is None and rows[250]["r2"] is None
    assert rows[250]["ly_do"] == "Chưa đủ 250 phiên chung với VN-Index (có 180)"
    assert rows[500]["ly_do"] == "Chưa đủ 500 phiên chung với VN-Index (có 180)"


def test_only_sessions_both_series_have_are_paired():
    m = _wave(120)
    index = _series(m)
    stock = [p for i, p in enumerate(index) if i != 50]  # one session missing: the return spans it on both sides, never filled
    out = beta_profile(stock, index, [])
    assert next(k for k in out["khung"] if k["phien"] == 100)["so_phien"] == 100


def test_no_series_gives_reasons():
    out = beta_profile([], [], [])
    assert all(k["beta"] is None and k["ly_do"] == "Chưa có chuỗi giá ngày của mã" for k in out["khung"])
    assert out["den_ngay"] is None
    flat = beta_profile(_series([0.01] * 120), _series([0.0] * 120), [])
    assert next(k for k in flat["khung"] if k["phien"] == 100)["ly_do"] == "VN-Index không biến động trong khung này"


def test_thin_trading_marks_the_beta_unreliable():
    from investment_agent.valuation.beta_profile import liquidity
    thin = liquidity([90_000] * 20)
    assert thin == {"khop_binh_quan": 90000, "so_phien": 20, "nguong": 100000, "kem_tin_cay": True, "ly_do": None}
    assert liquidity([100_000] * 25)["kem_tin_cay"] is False and liquidity([100_000] * 25)["so_phien"] == 20
    assert liquidity([50_000] * 5 + [300_000] * 20)["khop_binh_quan"] == 300000  # the last 20 sessions only
    none = liquidity([])
    assert none["kem_tin_cay"] is None and none["ly_do"] == "Chưa có khối lượng khớp của mã"


def test_a_negative_beta_is_flagged_for_a_data_check_owner_19_12_2026():
    """CGBA buổi 6 phần 2: a negative beta on any window says to check the data (adjusted prices, missing sessions)."""
    m = _wave(300)
    out = beta_profile(_series([-0.5 * x for x in m]), _series(m), _series(m))
    assert out["beta_am"] == ["100 phiên VN-Index", "250 phiên VN-Index", "250 phiên VN30"]
    assert out["canh_bao"] == ("Beta âm ở khung 100 phiên VN-Index, 250 phiên VN-Index, 250 phiên VN30: kiểm tra dữ liệu "
                               "(giá đã điều chỉnh, phiên thiếu) trước khi dùng")
    plain = beta_profile(_series(m), _series(m), _series(m))
    assert plain["beta_am"] == [] and plain["canh_bao"] is None


def test_an_unreliable_beta_shows_ke_plus_one_point_for_illiquidity_owner_19_12_2026():
    """DLOM 1 điểm % (owner 19/12/2026): reference only beside Ke, which stays as it is; only for a beta marked unreliable."""
    from investment_agent.valuation.beta_profile import with_dlom
    thin = with_dlom({"kem_tin_cay": True}, "0.1258")
    assert thin["dlom"] == "0.01" and thin["ke_dlom"] == "0.1358"
    assert with_dlom({"kem_tin_cay": False}, "0.1258")["ke_dlom"] is None
    assert with_dlom({"kem_tin_cay": True}, None)["ke_dlom"] is None
    assert with_dlom({"kem_tin_cay": None}, "0.12")["ke_dlom"] is None


def test_a_negative_beta_within_noise_is_read_as_near_zero_not_a_data_error_owner_19_12_2026():
    """Only a beta below zero by two standard errors or more (t ≤ −2) calls for a data check; a small negative one inside the noise
    says the ticker barely followed the market in that window (owner, 19/12/2026)."""
    m = _wave(300)
    noise = [0.02 if i % 2 else -0.02 for i in range(300)]
    out = beta_profile(_series([-0.05 * x + e for x, e in zip(m, noise)]), _series(m), _series(m))
    rows = {k["phien"]: k for k in out["khung"]}
    assert rows[250]["beta"] == "-0.0219" and -2 < float(rows[250]["t"]) < 0
    assert out["beta_am"] == [] and out["canh_bao"] is None
    assert out["gan_0"] == ["250 phiên VN-Index", "250 phiên VN30"]
    assert out["ghi_chu"] == ("Beta ở khung 250 phiên VN-Index, 250 phiên VN30 âm nhưng không khác 0 có ý nghĩa thống kê (|t| < 2): "
                              "mã gần như không đi theo thị trường trong khung này")
    clean = beta_profile(_series(m), _series(m), _series(m))
    assert clean["gan_0"] == [] and clean["ghi_chu"] is None
