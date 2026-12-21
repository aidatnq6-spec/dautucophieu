"""Đồng hồ đầu tư → Chuỗi giá trị (spec 2026-12-21-dong-ho-chuoi-gia-tri-design.md)."""

from investment_agent.market.clock_chains import clock_chains


def _clock(hien_tai=None, nganh=()):
    return {"hien_tai": hien_tai, "nganh": list(nganh)}


def _cell(hon, so_nam):
    return {"bai_neu": True, "hon": hon, "so_nam": so_nam, "nam": []}


def _chain(name, icb, *, status="approved", label="tailwind", factors=()):
    return {"name": name, "icb": icb, "status": status, "label": label if status == "approved" else None,
            "score": {"good": "0.6000", "bad": "0.2000", "neutral": "0.0000", "unknown": "0.2000"}, "factors": list(factors)}


def _factor(label, status):
    return {"label": label, "status": status}


def test_the_default_phase_is_the_quarter_phase_or_the_one_it_leans_to():
    assert clock_chains(_clock({"pha": "tăng nóng", "nghieng": None}), [])["pha_mac_dinh"] == "tăng nóng"
    out = clock_chains(_clock({"pha": None, "nghieng": "phục hồi"}), [])
    assert (out["pha_mac_dinh"], out["ro"]) == ("phục hồi", False)
    out = clock_chains(_clock(None), [])
    assert (out["pha_mac_dinh"], out["ro"]) == (None, None)
    assert list(out["pha"]) == ["phục hồi", "tăng nóng", "đình lạm", "suy thoái"]


def test_each_lesson_sector_carries_its_years_and_every_chain_of_it():
    clock = _clock({"pha": "phục hồi", "nghieng": None},
                   [{"nganh": "Ngân hàng", "so_ma": 18, "pha": {"phục hồi": _cell(2, 3), "tăng nóng": _cell(4, 4), "đình lạm": _cell(0, 0), "suy thoái": _cell(0, 0)}}])
    chains = [_chain("Ngân hàng", "Ngân hàng", factors=[_factor("Tăng trưởng tín dụng", "good"), _factor("Lợi suất TPCP", "bad"),
                                                        _factor("Thông tư mới", "event"), _factor("Lãi suất tiền gửi", "unknown")]),
              _chain("Chứng khoán", "Dịch vụ tài chính", status="draft"),
              _chain("Sữa", "Thực phẩm và đồ uống")]
    rows = clock_chains(clock, chains)["pha"]["phục hồi"]
    assert [r["nganh"] for r in rows] == ["Ngân hàng", "Dịch vụ tài chính", "Công nghệ Thông tin", "Bán lẻ", "Tài nguyên Cơ bản"]
    bank, securities, it = rows[0], rows[1], rows[2]
    assert (bank["hon"], bank["so_nam"]) == (2, 3)
    assert bank["chuoi"] == [{"ten": "Ngân hàng", "da_duyet": True, "nhan": "thuan_loi",
                              "ty_trong": {"tot": "0.6000", "xau": "0.2000", "trung_tinh": "0.0000", "chua_danh_gia": "0.2000"},
                              "dang_tot": ["Tăng trưởng tín dụng"], "dang_xau": ["Lợi suất TPCP"]}]
    assert (securities["hon"], securities["so_nam"]) == (None, None)  # no year counted for this sector
    assert securities["chuoi"][0]["da_duyet"] is False and securities["chuoi"][0]["nhan"] is None
    assert it["chuoi"] == []
    assert [c["ten"] for r in clock_chains(clock, chains)["pha"]["suy thoái"] for c in r["chuoi"]] == ["Sữa"]


def test_claude_gets_the_chains_of_every_phase_with_tickers_and_companies_hidden(tmp_path):
    import json
    from datetime import date
    from investment_agent.market.quarterly import QuarterStore
    from investment_agent.public_tools import PublicData
    (tmp_path / "hose-listing.json").write_text(json.dumps({"listing": {"symbols": ["HAH", "PVT"]}}), encoding="utf-8")
    QuarterStore(tmp_path).upsert({"2026-Q2": {"gdp": "6", "cpi": "5"}, "2026-Q3": {"gdp": "7", "cpi": "4"}})
    from investment_agent.market.leading import MacroStore
    MacroStore(tmp_path).upsert("com_container_scfi", [(date(2026, 11, 13), "1500"), (date(2026, 12, 18), "1800")], entry="auto")
    out = PublicData(tmp_path).dong_ho_dau_tu(today=date(2026, 12, 21))
    part = out["chuoi_theo_pha"]
    assert part["pha_mac_dinh"] == "phục hồi" and part["ro"] is True
    hot = {r["nganh"]: r for r in part["pha"]["tăng nóng"]}
    assert [c["ten"] for c in hot["Hàng & Dịch vụ Công nghiệp"]["chuoi"]] == ["Cảng biển", "Vận tải biển"]
    text = json.dumps(part, ensure_ascii=False)
    assert "Giá cước container ([mã])" in text and "(HAH)" not in text and "(PVT)" not in text and "luu_y" in part


