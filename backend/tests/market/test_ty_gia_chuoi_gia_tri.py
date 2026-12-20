"""Tỷ giá cho các chuỗi có chiều tiền tệ rõ (owner, 21/12/2026): nhập đầu vào bằng USD thì tỷ giá tăng là xấu, thu bằng USD thì là tốt."""

from investment_agent.market.value_chains import load_value_chains

IMPORTERS = ("dairy", "gas-power", "fuel")
EARNERS = ("garment", "rubber", "it-services", "drilling")


def fx(chain_id):
    chain = next(c for c in load_value_chains().chains if c.id == chain_id)
    return next(f for f in chain.factors if f.id == "usd_vnd")


def test_importers_read_the_dollar_at_their_input_as_bad():
    for chain_id in IMPORTERS:
        f = fx(chain_id)
        assert (f.indicator, f.stage, f.when_up, f.weight) == ("usd_vnd_vcb", "input", "bad", "minor"), chain_id


def test_dollar_earners_read_the_dollar_at_their_output_as_good():
    for chain_id in EARNERS:
        f = fx(chain_id)
        assert (f.indicator, f.stage, f.when_up, f.weight) == ("usd_vnd_vcb", "output", "good", "minor"), chain_id


def test_each_cites_the_lesson_and_the_chains_own_report():
    for chain_id in IMPORTERS + EARNERS:
        sources = [r.source for r in fx(chain_id).refs]
        assert sources[0] == "mai-b05" and len(sources) == 2, chain_id


def test_chains_with_mixed_currency_get_no_dollar_factor():
    chains = {c.id: c for c in load_value_chains().chains}
    for chain_id in ("fertiliser", "coated-steel", "sugar", "shipping", "plastic-pipe"):
        assert all(f.indicator != "usd_vnd_vcb" for f in chains[chain_id].factors), chain_id
