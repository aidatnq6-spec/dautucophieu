"""Mức lời khi chỉ chia tài sản rồi để yên: the stored public figures behind domain/floor_returns, and the owner's own years beside them."""

from datetime import date
from pathlib import Path

from investment_agent.domain.floor_returns import floor_years, own_spans, span_returns
from investment_agent.domain.mix_fall import months_in_years
from investment_agent.market.bond_fund_years import bond_fund_days, bond_fund_months, bond_fund_years
from investment_agent.market.leading import MacroStore
from investment_agent.market.series import SeriesStore
from investment_agent.market.sjc_year_end import gold_days, gold_months, gold_year_ends
from investment_agent.market.vn_cpi_year import cpi_years
from investment_agent.market.vn_deposit_year import deposit_years
from investment_agent.market.vnindex_dividend import dividend_years


def _by_year(rows: list[dict]) -> dict[int, str]:
    return {r["year"]: r["value"] for r in rows}


def floor_view(data_dir: Path, *, today: date) -> dict:
    return floor_years(deposit=_by_year(deposit_years(data_dir)), gold=gold_year_ends(data_dir), funds=bond_fund_years(data_dir),
                       index=[(t.date(), v) for t, v in SeriesStore(data_dir / "trend-sources").read("VNINDEX-1d")], dividends=dividend_years(data_dir),
                       cpi=_by_year(cpi_years(data_dir)), today=today)


def _deposits(data_dir: Path) -> dict[int, str]:
    """The year-end 12-month rate; until the State Bank's figure for a year is out, the app's own series as it stood at that year's end."""
    late = {int(o["date"][:4]): o["value"] for o in sorted(MacroStore(data_dir).read("deposit_12m"), key=lambda o: o["date"]) if o["date"][5:] >= "12-22"}
    return {**late, **_by_year(deposit_years(data_dir))}


def span_inputs(data_dir: Path, index: dict[date, float]) -> dict:
    return {"deposit": _deposits(data_dir), "gold": gold_days(data_dir), "funds": bond_fund_days(data_dir), "index": index}


def month_growths(data_dir: Path, years: list[dict], index: dict[date, float]) -> dict[str, dict]:
    return months_in_years(years, deposit=_by_year(deposit_years(data_dir)), gold=gold_months(data_dir), funds=bond_fund_months(data_dir), index=index)


def own_against_floor(data_dir: Path, series: list[dict], index: dict[date, float], *, today: date) -> list[dict]:
    """Each year of the ledger with what every layer earned over the same days; the mix is made on the page. Personal data: only for the owner's own page."""
    spans = own_spans(series, today=today)
    if not spans:
        return []
    whole = {y["year"]: y for y in floor_view(data_dir, today=today)["years"]} if any(s["whole"] for s in spans) else {}
    days = span_inputs(data_dir, index)
    return [{**s, "layers": {k: whole[s["year"]][k] for k in ("deposit", "bond", "gold", "stocks", "funds", "dividend")} if s["whole"] and s["year"] in whole
             else span_returns(s["year"], date.fromisoformat(s["from"]), date.fromisoformat(s["to"]), **days)} for s in spans]
