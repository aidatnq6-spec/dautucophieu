import json
from datetime import date

from investment_agent.market.fed_path import ALFRED_CSV, FILE, fed_path_view, refresh_fed_path, remind_fed_path
from investment_agent.market.leading import FRED_CSV

SEPS = ["2026-03-18", "2026-06-17", "2026-09-16", "2026-12-09"]
ANNUAL = {"FEDTARMD": ["4.1", "4.6", "4.1", "3.6"], "FEDTARRL": ["4.1", "3.6", "3.6", "3.1"], "FEDTARRH": ["4.1", "4.9", "4.9", "4.1"],
          "GDPC1MD": ["2.9", "2.5", "2.2", "2.3"], "PCECTPIMD": ["3.7", "2.4", "2.2", "2.0"], "JCXFEMD": ["3.3", "2.7", "2.3", "2.0"],
          "UNRATEMD": ["4.1", "4.2", "4.2", "4.2"]}


def csv(series: str, rows: list[tuple[str, str]]) -> str:
    return "\n".join([f"observation_date,{series}", *(f"{d},{v}" for d, v in rows)]) + "\n"


def annual(series: str, values: list[str], first: int = 2026) -> str:
    return csv(series, [(f"{first + i}-01-01", v) for i, v in enumerate(values)])


def pages(*, latest: dict | None = None, first_year: int = 2026, longer: list[str] | None = None) -> dict[str, str]:
    """FRED's current pages and ALFRED's copy before 09/12 (the September projections: 2027 at 4.1)."""
    latest = latest or ANNUAL
    out = {FRED_CSV.format(series=s): annual(s, v, first_year) for s, v in latest.items()}
    out[FRED_CSV.format(series="FEDTARMDLR")] = csv("FEDTARMDLR", list(zip(SEPS, longer or ["3.1", "3.1", "3.2", "3.4"])))
    older = {**ANNUAL, "FEDTARMD": ["4.1", "4.1", "3.9", "3.6"]}
    for before in ("2026-06-16", "2026-09-15", "2026-12-08"):
        for s, v in older.items():
            out[ALFRED_CSV.format(series=s, vintage=before)] = annual(s, v)
    return out


def fake_get(table: dict[str, str], asked: list[str] | None = None):
    def get(url: str) -> str:
        if asked is not None:
            asked.append(url)
        if url.startswith(FRED_CSV.format(series="DFEDTARL")):
            return csv("DFEDTARL", [("2026-12-09", "3.75"), ("2026-12-10", "4.00")])
        if url.startswith(FRED_CSV.format(series="DFEDTARU")):
            return csv("DFEDTARU", [("2026-12-09", "4.00"), ("2026-12-10", "4.25")])
        if url not in table:
            raise RuntimeError(url)
        return table[url]
    return get


def test_it_keeps_the_last_four_projections_with_the_target_range(tmp_path):
    out = refresh_fed_path(tmp_path, get=fake_get(pages()), today=date(2026, 12, 11), sleep=lambda s: None)
    assert out == {"status": "ok", "projections": 4, "errors": []}
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    assert [p["date"] for p in saved["projections"]] == SEPS
    latest = saved["projections"][-1]
    assert latest["longer_run"] == "3.4"
    assert latest["years"][1] == {"year": 2027, "median": "4.6", "low": "3.6", "high": "4.9", "gdp": "2.5", "pce": "2.4",
                                  "core_pce": "2.7", "unemployment": "4.2"}
    assert saved["projections"][-2]["years"][1]["median"] == "4.1" and saved["projections"][-2]["longer_run"] == "3.2"
    assert saved["target"] == {"date": "2026-12-10", "lower": "4.00", "upper": "4.25"}
    assert saved["told"] == "2026-12-09"  # the first read sends nothing


def test_older_projections_are_read_once_and_the_latest_every_day(tmp_path):
    refresh_fed_path(tmp_path, get=fake_get(pages()), today=date(2026, 12, 11), sleep=lambda s: None)
    asked: list[str] = []
    refresh_fed_path(tmp_path, get=fake_get(pages(), asked), today=date(2026, 12, 12), sleep=lambda s: None)
    assert not [u for u in asked if "alfred" in u]
    assert FRED_CSV.format(series="FEDTARMD") in asked


def test_a_latest_page_not_yet_moved_to_the_new_projections_is_not_taken(tmp_path):
    refresh_fed_path(tmp_path, get=fake_get(pages()), today=date(2026, 12, 11), sleep=lambda s: None)
    table = pages(first_year=2026, longer=["3.1", "3.2", "3.4", "3.5"])
    table[FRED_CSV.format(series="FEDTARMDLR")] = csv("FEDTARMDLR", list(zip([*SEPS[1:], "2027-03-17"], ["3.1", "3.2", "3.4", "3.5"])))
    for s, v in ANNUAL.items():
        table[ALFRED_CSV.format(series=s, vintage="2027-03-16")] = annual(s, v)
    out = refresh_fed_path(tmp_path, get=fake_get(table), today=date(2027, 3, 18), sleep=lambda s: None)
    assert out["status"] == "error" and "vintage_mismatch" in out["errors"]
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    assert saved["projections"][-1]["date"] == "2026-12-09"


def test_a_failing_series_keeps_what_was_saved(tmp_path):
    refresh_fed_path(tmp_path, get=fake_get(pages()), today=date(2026, 12, 11), sleep=lambda s: None)
    table = pages()
    del table[FRED_CSV.format(series="GDPC1MD")]
    out = refresh_fed_path(tmp_path, get=fake_get(table), today=date(2026, 12, 12), sleep=lambda s: None)
    assert out["status"] == "error" and out["errors"] == ["GDPC1MD"]
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    assert saved["projections"][-1]["years"][0]["gdp"] == "2.9"


def test_the_view_sets_each_year_against_the_previous_projections_and_the_current_range(tmp_path):
    refresh_fed_path(tmp_path, get=fake_get(pages()), today=date(2026, 12, 11), sleep=lambda s: None)
    saved = json.loads(tmp_path.joinpath(*FILE).read_text(encoding="utf-8"))
    view = fed_path_view(saved, effr=[(date(2026, 12, 8), "3.88"), (date(2026, 12, 9), "3.89")])
    assert view["date"] == "2026-12-09" and view["previous_date"] == "2026-09-16"
    assert view["target"] == {"date": "2026-12-10", "lower": "4.00", "upper": "4.25", "mid": "4.125"}
    assert view["effr"] == {"date": "2026-12-09", "value": "3.89"}
    y2027 = view["years"][1]
    assert (y2027["median"], y2027["previous"], y2027["steps"]) == ("4.6", "4.1", 2)
    assert [y["steps"] for y in view["years"]] == [0, 2, 0, -2]
    assert view["longer_run"] == {"median": "3.4", "previous": "3.2"}


def test_the_view_says_nothing_is_read_yet():
    assert fed_path_view({}, effr=[]) == {"status": "missing"}


def test_a_new_projection_is_told_once(tmp_path):
    refresh_fed_path(tmp_path, get=fake_get(pages()), today=date(2026, 12, 11), sleep=lambda s: None)
    sent: list[str] = []
    assert remind_fed_path(tmp_path, send=lambda t: sent.append(t) or True) == {"sent": 0}
    path = tmp_path.joinpath(*FILE)
    saved = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**saved, "told": "2026-09-16"}), encoding="utf-8")
    assert remind_fed_path(tmp_path, send=lambda t: sent.append(t) or True) == {"sent": 1}
    assert sent == ["Fed công bố dự báo mới (kỳ 09/12/2026). Trung vị lãi suất cuối năm: 2026 4,1% (kỳ trước 4,1%), "
                    "2027 4,6% (kỳ trước 4,1%), 2028 4,1% (kỳ trước 3,9%), 2029 3,6% (kỳ trước 3,6%), dài hạn 3,4% (kỳ trước 3,2%). "
                    "Biên độ hiện hành 4,00–4,25%. Nguồn: FRED (Summary of Economic Projections)."]
    assert remind_fed_path(tmp_path, send=lambda t: sent.append(t) or True) == {"sent": 0}


def test_a_note_not_sent_is_tried_again(tmp_path):
    refresh_fed_path(tmp_path, get=fake_get(pages()), today=date(2026, 12, 11), sleep=lambda s: None)
    path = tmp_path.joinpath(*FILE)
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "told": None}), encoding="utf-8")
    assert remind_fed_path(tmp_path, send=lambda t: False) == {"sent": 0}
    assert json.loads(path.read_text(encoding="utf-8"))["told"] is None
