import json
from datetime import date

import pytest

from investment_agent.market.vn_gdp import (
    FILE, FORECASTS, ForecastError, URL, gdp_view, read_forecasts, refresh_vn_gdp, save_forecasts,
)

ACTUAL = {1995: 9.54, 1996: 9.34, 1997: 7.9, 2018: 7.47, 2019: 7.36, 2020: 2.87, 2021: 2.55, 2022: 8.53750041218142, 2023: 4.98,
          2024: 7.04, 2025: 8.01882998978245}


def page(values: dict[int, float | None], updated: str = "2026-11-11") -> str:
    rows = [{"date": str(y), "value": v, "indicator": {"id": "NY.GDP.MKTP.KD.ZG"}} for y, v in sorted(values.items(), reverse=True)]
    return json.dumps([{"page": 1, "pages": 1, "total": len(rows), "lastupdated": updated}, rows])


def test_it_keeps_each_year_as_the_source_gives_it(tmp_path):
    out = refresh_vn_gdp(tmp_path, get=lambda url: page({**ACTUAL, 2026: None}) if url == URL else "", today=date(2026, 12, 11))
    assert out == {"status": "ok", "years": 11}
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    assert saved["lastupdated"] == "2026-11-11" and saved["updated_on"] == "2026-12-11"
    assert saved["years"][-1] == {"year": 2025, "value": "8.01882998978245"}  # a blank year is left out, never filled


def test_a_failing_source_keeps_what_was_saved(tmp_path):
    refresh_vn_gdp(tmp_path, get=lambda url: page(ACTUAL), today=date(2026, 12, 11))
    def broken(url):
        raise RuntimeError("down")
    assert refresh_vn_gdp(tmp_path, get=broken, today=date(2026, 12, 12))["status"] == "error"
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    assert len(saved["years"]) == 11 and saved["errors"] == ["world_bank"]


def test_the_view_ranks_the_latest_year_and_each_forecast_against_the_years_since_1996(tmp_path):
    refresh_vn_gdp(tmp_path, get=lambda url: page(ACTUAL), today=date(2026, 12, 11))
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    forecasts = [{"id": "wb26", "indicator": "gdp", "year": 2026, "value": "9.2", "source_name": "World Bank, Taking Stock 12/2026",
                  "source_url": "https://www.worldbank.org/vn", "published": "2026-12-10"},
                 {"id": "wb27", "indicator": "gdp", "year": 2027, "value": "8.6", "source_name": "World Bank", "source_url": None,
                  "published": "2026-12-10"},
                 {"id": "cpi27", "indicator": "cpi", "year": 2027, "value": "5.5", "source_name": "World Bank", "source_url": None,
                  "published": "2026-12-10"}]
    view = gdp_view(saved, forecasts, cpi_latest=("2026-11-30", "4.1"))
    latest = view["latest"]
    assert (latest["year"], latest["rank"], latest["of"], latest["since"]) == (2025, 3, 10, 1996)  # after 1996 and 2022
    assert view["highest"] == {"year": 1996, "value": "9.34"}
    assert [y["year"] for y in view["recent"]] == [1996, 1997, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]  # the last ten stored (1995 is older)
    gdp26 = view["forecasts"][0]
    assert gdp26["id"] == "wb26" and gdp26["highest_since"] == {"year": 1996, "value": "9.34"} and (gdp26["rank"], gdp26["of"]) == (2, 11)
    assert view["forecasts"][2]["indicator"] == "cpi" and view["cpi_latest"] == {"date": "2026-11-30", "value": "4.1"}


def test_a_forecast_above_every_year_says_so(tmp_path):
    refresh_vn_gdp(tmp_path, get=lambda url: page(ACTUAL), today=date(2026, 12, 11))
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    one = gdp_view(saved, [{"id": "x", "indicator": "gdp", "year": 2026, "value": "10", "source_name": "A", "source_url": None,
                            "published": "2026-12-10"}], cpi_latest=None)["forecasts"][0]
    assert one["highest_since"] is None and one["rank"] == 1 and one["first"] == 1995


def test_the_view_without_a_read_says_so():
    assert gdp_view({}, [], cpi_latest=None)["latest"] is None


def test_forecasts_are_saved_with_their_source_and_version(tmp_path):
    entry = {"id": "wb26", "indicator": "gdp", "year": 2026, "value": "9,2", "source_name": "World Bank", "source_url": "https://www.worldbank.org/vn",
             "published": "2026-12-10"}
    saved = save_forecasts(tmp_path, [entry], expected_version=0)
    assert saved["version"] == 1 and saved["forecasts"][0]["value"] == "9.2"
    assert read_forecasts(tmp_path)["forecasts"][0]["source_name"] == "World Bank"
    with pytest.raises(ForecastError) as stale:
        save_forecasts(tmp_path, [], expected_version=0)
    assert stale.value.code == "version_conflict"
    for bad in ({**entry, "source_name": " "}, {**entry, "indicator": "pmi"}, {**entry, "value": "abc"}, {**entry, "year": 1800},
                {**entry, "source_url": "javascript:alert(1)"}):
        with pytest.raises(ForecastError):
            save_forecasts(tmp_path, [bad], expected_version=1)
    assert json.loads(tmp_path.joinpath(*FORECASTS).read_text(encoding="utf-8"))["version"] == 1


def test_a_gdp_target_is_its_own_kind_and_ranked_like_a_forecast():
    # Chỉ tiêu GDP (owner 19/12/2026): a target, e.g. the National Assembly's, is not a forecast but stands among the years the same way
    from investment_agent.market.vn_gdp import INDICATORS
    assert INDICATORS["gdp_target"] == "Chỉ tiêu GDP"
    saved = {"years": [{"year": 1996, "value": "9.34"}, {"year": 2025, "value": "8.02"}]}
    target = {"id": "qh", "indicator": "gdp_target", "year": 2026, "value": "10", "source_name": "Nghị quyết", "source_url": None,
              "published": "2025-11-13"}
    forecast = {**target, "id": "wb", "indicator": "gdp", "value": "9.2"}
    rows = gdp_view(saved, [target, forecast], cpi_latest=None)["forecasts"]
    assert [r["indicator"] for r in rows] == ["gdp", "gdp_target"]  # GDP rows first, the forecast before the target
    assert rows[1]["rank"] == 1 and rows[1]["highest_since"] is None
