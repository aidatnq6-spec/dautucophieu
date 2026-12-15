from investment_agent.services import holdings_view as hv


def test_the_banks_entered_figures_are_fetched_together_before_they_are_read(monkeypatch, tmp_path):
    fetched = []
    monkeypatch.setattr(hv, "prefetch", lambda repo, owner, records: fetched.append(list(records)))
    monkeypatch.setattr(hv, "read_version", lambda *a: None)
    sectors = {"AAA": "Ngân hàng", "BBB": "Thép", "CCC": "Ngân hàng"}
    assert hv._bank_figures(object(), "owner", tmp_path, ["AAA", "BBB", "CCC"], sectors) == {}
    assert fetched == [[("settings", "bank_figures_AAA"), ("settings", "bank_figures_CCC")]]


def test_without_a_repository_nothing_is_fetched(monkeypatch, tmp_path):
    monkeypatch.setattr(hv, "prefetch", lambda *a: (_ for _ in ()).throw(AssertionError("no repository to read")))
    assert hv._bank_figures(None, "owner", tmp_path, ["AAA"], {"AAA": "Ngân hàng"}) == {}


def test_every_ticker_gets_its_quarters_a_financial_one_from_the_financial_statements(tmp_path):
    """Đổi lãnh đạo (15/12/2026) reads the parent's quarterly profit of every sector: a securities firm or insurer from
    data/statements-financial, as a bank; the fourth-quarter signs still leave the financial sectors out."""
    import json
    for folder, sym in (("statements", "BBB"), ("statements-financial", "SSS"), ("statements-financial", "AAA")):
        (tmp_path / folder).mkdir(exist_ok=True)
        (tmp_path / folder / f"{sym}.json").write_text(json.dumps({"symbol": sym, "quarters": {"2025-Q1": {"npat_parent": "1"}}}), encoding="utf-8")
    sectors = {"AAA": "Ngân hàng", "BBB": "Thép", "SSS": "Dịch vụ tài chính", "III": "Bảo hiểm"}
    out = hv._quarter_records(tmp_path, ["AAA", "BBB", "SSS", "III"], sectors)
    assert {s: (r or {}).get("symbol") for s, r in out.items()} == {"AAA": "AAA", "BBB": "BBB", "SSS": "SSS", "III": None}
