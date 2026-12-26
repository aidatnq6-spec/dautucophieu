import json
from datetime import date

from investment_agent.market.vn_deposit_year import FILE, URL, deposit_years, refresh_vn_deposit_year

TODAY = date(2026, 12, 26)


def page(values, indicator="FMIR_OD_T12_XPA_PS", economy="VIE"):
    rows = [f'ADB:DF_MF(1.0),A,{indicator},{economy},{y},{v},PCT,"1) 2000-2011: a note, with a comma"' for y, v in values.items()]
    return "\n".join(["DATAFLOW,FREQ,INDICATOR,ECONOMY_CODE,TIME_PERIOD,OBS_VALUE,UNIT,FOOTNOTE", *rows])


def test_it_keeps_each_year_as_given_and_reads_once_a_day(tmp_path):
    asked = []

    def get(url):
        asked.append(url)
        return page({2025: "5.22", 2024: "4.89", 2026: ""})
    assert refresh_vn_deposit_year(tmp_path, get=get, today=TODAY) == {"status": "ok", "years": 2}
    assert refresh_vn_deposit_year(tmp_path, get=get, today=TODAY) == "today"
    assert asked == [URL] and "FMIR_OD_T12_XPA_PS.VIE" in URL
    assert deposit_years(tmp_path) == [{"year": 2024, "value": "4.89"}, {"year": 2025, "value": "5.22"}]


def test_a_failing_source_or_another_series_keeps_what_was_saved(tmp_path):
    refresh_vn_deposit_year(tmp_path, get=lambda u: page({2025: "5.22"}), today=date(2026, 12, 25))

    def broken(url):
        raise RuntimeError("down")
    for day, get in ((26, broken), (27, lambda u: page({2025: "16"}, indicator="FMIR_OD_S_XPA_PS")), (28, lambda u: '{"message": "error"}')):
        assert refresh_vn_deposit_year(tmp_path, get=get, today=date(2026, 12, day)) == {"status": "error", "years": 1}
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    assert saved["errors"] == ["adb"] and deposit_years(tmp_path) == [{"year": 2025, "value": "5.22"}]


def test_figures_of_the_earlier_source_are_never_passed_off_as_these(tmp_path):
    path = tmp_path.joinpath(*FILE)
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"updated_on": TODAY.isoformat(), "source": "https://data.worldbank.org/indicator/FR.INR.DPST?locations=VN", "years": [{"year": 2023, "value": "4.781"}]}), encoding="utf-8")
    assert deposit_years(tmp_path) == []
    assert refresh_vn_deposit_year(tmp_path, get=lambda u: page({2023: "6.9"}), today=TODAY)["status"] == "ok"  # read again the same day
    assert deposit_years(tmp_path) == [{"year": 2023, "value": "6.9"}]


def test_nothing_saved_is_an_empty_list(tmp_path):
    assert deposit_years(tmp_path) == []
