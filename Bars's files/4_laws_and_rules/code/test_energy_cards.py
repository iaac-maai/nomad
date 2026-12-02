"""Tests for the energy and funding rule cards (energy_cards.py) and the new pinned sources.

Run from the repo root:  python -m pytest "Bars's files/4_laws_and_rules/code/test_energy_cards.py" -q
The PDF checks need the pinned PDFs on this computer
(python "Bars's files/4_laws_and_rules/code/get_rulebook.py" --add "CTE DB-HE" "CTE DccHE" "RD 326/2026" ...).
"""
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import energy_cards as ec  # noqa: E402

LOCK = json.loads((HERE.parent / "input/rulebook/sources.lock.json").read_text(encoding="utf-8"))
RULES = json.loads((HERE.parent / "output/rules/rules.json").read_text(encoding="utf-8"))
CARDS = {c["rule_id"]: c for c in RULES}
IDS = ("CTE-HE0-change-of-use-01", "CTE-HE1-change-of-use-01", "ES-RD326-2026-funding-01")
NEW_SOURCES = ("CTE DccHE", "RD 326/2026", "Consorci NextGen 2026", "Consorci interiors 2026")


def pdf_or_skip(norm):
    p = ec.pdf_path(norm)
    if not p.exists():
        pytest.skip("%s not on this computer: run get_rulebook.py --add" % norm)
    return p


# 1 -- the official texts are pinned (URL, date, hash) ----------------------------------------------------------------
@pytest.mark.parametrize("name", NEW_SOURCES + ("CTE DB-HE",))
def test_source_is_pinned(name):
    e = LOCK["docs"][name]
    assert e["url"].startswith("https://") and re.fullmatch(r"[0-9a-f]{64}", e["sha256"])
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["downloaded"]) and e["pages"] > 0


# 2 -- each card: plain sentence, verbatim quote, article, page, source version -----------------------------------------
@pytest.mark.parametrize("rid", IDS)
def test_card_has_every_field(rid):
    c = CARDS[rid]
    assert c["plain"] and c["quote"] and c["source"]["article"] and c["source"]["page"] >= 1
    pin = LOCK["docs"][c["source"]["norm"]]
    assert c["source"]["version"]["sha256"] == pin["sha256"]          # the card was made from the pinned file
    assert c["checks"]["quote_in_source"] and c["checks"]["value_in_quote"]


@pytest.mark.parametrize("rid", IDS)
def test_every_quote_is_word_for_word_on_its_page(rid):
    c = CARDS[rid]
    norm = c["source"]["norm"]
    quotes = [(c["quote"], c["source"]["page"], norm)]
    quotes += [(x["quote"], x["page"], x.get("norm", norm)) for x in c.get("extra_quotes", [])]   # an extra quote may
    for q, page, n in quotes:                                                                    # come from another PDF
        assert ec.fold(q) in ec.pages(pdf_or_skip(n))[page - 1], "not on p. %d of %s: %s" % (page, n, q[:80])


# 3 -- the values are the ones printed in the official tables -------------------------------------------------------------
def test_he0_scope_threshold_is_in_the_quote():
    c = CARDS["CTE-HE0-change-of-use-01"]
    assert c["value"] == 50 and c["operator"] == ">" and "supere los 50 m2" in c["quote"]


def test_he0_zone_c_limits_match_the_table_rows():
    c = CARDS["CTE-HE0-change-of-use-01"]
    for key, table in (("Cep_nren_lim", "3.1.a"), ("Cep_tot_lim", "3.2.a")):
        row = next(x["quote"] for x in c["extra_quotes"] if table in x["where"])
        nums = [int(n) for n in re.findall(r"\b\d+\b", row.split("reformas", 1)[1])][:6]   # columns: α A B C D E
        assert c["limits"]["zone"] == "C" and c["limits"][key] == nums[3]


def test_barcelona_climate_zone_is_c2_below_250_m():
    c = CARDS["CTE-HE0-change-of-use-01"]
    z = c["climate_zone"]
    assert z["zone"] == "C2" and z["max_altitude_m"] == 250 and "Barcelona C2" in z["quote"]
    pages = ec.pages(pdf_or_skip("CTE DB-HE"))
    assert ec.fold(z["quote"]) in pages[z["page"] - 1]
    row = next(x["quote"] for x in c["extra_quotes"] if "3.1.a" in x["where"])
    d_nren = [int(n) for n in re.findall(r"\b\d+\b", row.split("reformas", 1)[1])][4]          # column D
    assert "D2" in c["todo"] and "Cep,nren,lim is %d" % d_nren in c["todo"] and d_nren == 70


def test_he1_applies_to_every_change_of_use():
    c = CARDS["CTE-HE1-change-of-use-01"]
    assert "cambios de uso" in c["quote"] and c["value"] is None


# 4 -- RD 326/2026 never says "cambio de uso" --------------------------------------------------------------------------
def test_rd326_has_no_change_of_use():
    c = CARDS["ES-RD326-2026-funding-01"]
    assert c["checks"]["cambio_de_uso_hits"] == 0
    text = " ".join(ec.pages(pdf_or_skip("RD 326/2026")))
    assert ec.count_change_of_use(text) == 0
    assert ec.count_change_of_use("... un cambio de uso de local a vivienda ... cambios  de\nuso") == 2   # the search works


def test_rd326_art113_values():
    c = CARDS["ES-RD326-2026-funding-01"]
    assert c["value"] == 30000 and c["operator"] == "<=" and "30.000 euros por vivienda" in c["quote"]
    assert c["source"]["article"].startswith("Artículo 113")


# 5 -- small shops: useful area estimated from the CAT built area --------------------------------------------------------
def test_small_shop_sure_needs_no_ratio_and_up_to_uses_it():
    assert ec.small_shop(40, 48) == (True, True, True)             # even the largest candidate is <= 50 m2 built
    assert ec.small_shop(40, 60) == (False, True, True)            # another candidate unit could be bigger
    assert ec.small_shop(60, 60) == (False, False, True)           # 60 x 0.90 = 54 > 50; 60 x 0.75 = 45 <= 50
    assert ec.small_shop(70, 70) == (False, False, False)          # 70 x 0.75 = 52.5 > 50
