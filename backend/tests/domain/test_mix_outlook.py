from decimal import Decimal

from investment_agent.domain.mix_outlook import Outlook, against_limit, outlook, past

LESSON = Outlook.model_validate({"deposit": {"gain": "4", "loss": "0"}, "bond": {"gain": "10", "loss": "5"}, "gold": {"gain": "15", "loss": "7"}, "stocks": {"gain": "20", "loss": "10"}})
MIX = {"deposit": Decimal("0.10"), "bond": Decimal("0.15"), "gold": Decimal("0.15"), "stocks": Decimal("0.60"), "crypto": Decimal(0)}


def year(y, deposit, bond, gold, stocks):
    return {"year": y, "deposit": deposit, "bond": bond, "gold": gold, "stocks": stocks}


def test_the_lessons_own_example():
    out = outlook(MIX, LESSON)
    assert (out["gain"], out["loss"], out["missing"]) == ("0.1615", "0.0780", [])  # the lesson: 16,13% and 7,8%
    assert next(p for p in out["parts"] if p["id"] == "stocks") == {"id": "stocks", "share": "0.6000", "gain": "0.1200", "loss": "0.0600"}


def test_a_layer_held_without_a_figure_is_named_and_nothing_is_summed():
    out = outlook({**MIX, "stocks": Decimal("0.55"), "crypto": Decimal("0.05")}, LESSON)
    assert out["missing"] == ["crypto"] and out["gain"] is None and out["loss"] is None


def test_the_same_mix_in_the_years_that_were():
    years = [year(2021, "0.05", "0.05", "0.10", "0.30"), year(2022, "0.05", "0.05", "0.10", "-0.30")]
    out = past(MIX, years)
    assert out["worst"]["year"] == 2022 and out["worst"]["rate"] == "-0.1525" and out["covered"] == "1.0000" and (out["from"], out["to"]) == (2021, 2022)
    assert out["worst"]["parts"][0] == {"id": "stocks", "points": "-0.1800"}  # the one that lost most comes first
    assert out["average"] == "0.0116"  # 1,2075 × 0,8475 over two years
    assert out["layers"]["stocks"] == {"year": 2022, "rate": "-0.3000"}


def test_crypto_has_no_history_so_the_rest_is_read_as_a_whole():
    out = past({"deposit": Decimal("0.5"), "bond": Decimal(0), "gold": Decimal(0), "stocks": Decimal(0), "crypto": Decimal("0.5")}, [year(2022, "0.05", "0", "0", "0")])
    assert out["covered"] == "0.5000" and out["worst"]["rate"] == "0.0500"
    assert past({**dict.fromkeys(MIX, Decimal(0)), "crypto": Decimal(1)}, [year(2022, "0.05", "0", "0", "0")]) is None and past(MIX, []) is None


def test_the_loss_against_what_the_owner_said_they_can_bear():
    assert against_limit("0.0780", Decimal(15)) == {"limit": "15", "over": None}
    assert against_limit("0.1640", Decimal(15)) == {"limit": "15", "over": "0.0140"}
    assert against_limit("0.1640", None) is None and against_limit(None, Decimal(15)) is None
