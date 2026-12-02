"""Tests for icaen.py: cadastral reference, age band, district, one certificate per dwelling, HE0 share, summary.
Run: python -m pytest "Bars's files/9_energy/code/test_icaen.py" -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import icaen  # noqa: E402


def test_ref14_takes_the_building_part_of_a_dwelling_reference():
    assert icaen.ref14("9522801DF2892B0011XE") == "9522801DF2892B"
    assert icaen.ref14(" 9522801df2892b ") == "9522801DF2892B"
    for bad in ("", None, "0", "08019A00100010", "9522801DF289"):
        assert icaen.ref14(bad) is None


def test_age_band_edges():
    assert icaen.age_band("1899") == "before 1900"
    assert icaen.age_band("1900") == "1900-1939"
    assert icaen.age_band("1979") == "1960-1979"
    assert icaen.age_band("1980") == "1980-2006"
    assert icaen.age_band("2007") == "2007-2013"
    assert icaen.age_band("2014") == "2014 and later"
    for bad in ("", "0", "abc", "1500", "2099"):
        assert icaen.age_band(bad) is None


def test_district_point_in_polygon_with_a_hole():
    square = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    hole = [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]
    ds = [{"name": "A", "rings": [square, hole]}, {"name": "B", "rings": [[[20, 0], [30, 0], [30, 10], [20, 10], [20, 0]]]}]
    assert icaen.district_of(1, 1, ds) == "A"
    assert icaen.district_of(5, 5, ds) is None          # inside the hole
    assert icaen.district_of(25, 5, ds) == "B"
    assert icaen.district_of(15, 5, ds) is None


def test_latest_certificate_per_dwelling():
    rows = [{"referencia_cadastral": "9522801DF2892B0011XE", "data_entrada": "2019-01-01", "num_cas": "a"},
            {"referencia_cadastral": "9522801DF2892B0011XE", "data_entrada": "2024-05-01", "num_cas": "b"},
            {"referencia_cadastral": "9522801DF2892B0012MR", "data_entrada": "2020-01-01", "num_cas": "c"},
            {"referencia_cadastral": "", "data_entrada": "2021-01-01", "num_cas": "d"}]
    kept = sorted(r["num_cas"] for r in icaen.latest_per_dwelling(rows))
    assert kept == ["b", "c", "d"]                       # a certificate without a reference is kept as it is


def test_share_meeting_the_limit_counts_equal_as_meeting():
    assert icaen.share_meeting([65.0, 64.9, 65.1, 200.0], 65) == 0.5
    assert icaen.share_meeting([], 65) is None


def test_quantiles():
    q = icaen.quantiles([1, 2, 3, 4, 5])
    assert q["p50"] == 3 and q["p10"] == 1.4 and q["p90"] == 4.6


def test_summary_on_a_small_table():
    ds = [{"name": "A", "rings": [[[0, 0], [100, 0], [100, 100], [0, 100], [0, 0]]]}]
    def row(n, ref, year, ep, x=50, zone="C2"):
        return {"num_cas": n, "referencia_cadastral": ref, "any_construccio": year, "energia_prim_ria_no_renovable": ep,
                "zona_climatica": zone, "utm_x": x, "utm_y": 50, "data_entrada": "2025-01-01"}
    rows = [row("1", "1111111DF1111A0001AA", "1950", "60"), row("2", "1111111DF1111A0002AA", "1950", "300"),
            row("3", "2222222DF2222B0001AA", "2010", "40", x=500), row("4", "", "1950", "70"),
            row("5", "3333333DF3333C0001AA", "1950", "0")]
    s = icaen.summarise(rows, ds, buildings={"1111111DF1111A", "2222222DF2222B"}, shop_buildings={"1111111DF1111A"}, limit=65)
    assert s["certificates"] == 5 and s["dwellings"] == 5
    assert s["valid_energy"] == 4                        # 0 kWh/m2 is not a valid value
    assert s["join"]["with_ref"] == 4 and s["join"]["in_our_buildings"] == 3 and s["join"]["in_shop_buildings"] == 2
    assert s["join"]["buildings_matched"] == 2 and s["join"]["shop_buildings_matched"] == 1
    b = s["by_age_band"]["1940-1959"]
    assert b["n"] == 3 and b["meets_he0"] == round(1 / 3, 3)
    assert s["by_district"]["A"]["n"] == 3 and s["by_district"]["outside"]["n"] == 1
    assert s["he0"]["meets"] == 0.5


# ---------- energy v1: comparable homes for each shop ----------

def cert(ep, cls="E"):
    return {"ep": ep, "cls": cls}


def groups(building=0, barri=0, district=0, city=0):
    return {"building": {"1111111DF1111A": [cert(100)] * building},
            "barri": {("elpoblesec", "1900-1939"): [cert(110)] * barri},
            "district": {("Sants-Montjuïc", "1900-1939"): [cert(120)] * district},
            "city": {"1900-1939": [cert(130)] * city}}


SHOP = {"ref14": "1111111DF1111A", "barri": "el Poble Sec", "district": "Sants-Montjuïc", "band": "1900-1939"}


def test_barri_names_are_normalised():
    assert icaen.norm_barri("el Poble Sec") == icaen.norm_barri("el Poble-sec") == "elpoblesec"
    assert icaen.norm_barri("Sants - Badal") == "santsbadal"


def test_match_takes_the_first_level_with_enough_certificates():
    # v1.1: the same building needs >= 5 certificates; the other levels still need >= 20
    assert icaen.match(groups(5, 20, 20, 20), SHOP)[0] == "building"
    assert icaen.match(groups(4, 20, 20, 20), SHOP)[0] == "barri"
    assert icaen.match(groups(4, 19, 20, 20), SHOP)[0] == "district"
    assert icaen.match(groups(0, 0, 19, 20), SHOP)[0] == "city"
    level, certs = icaen.match(groups(0, 25, 30, 40), SHOP)
    assert level == "barri" and len(certs) == 25 and certs[0]["ep"] == 110


def test_match_without_enough_certificates_or_without_a_building_year():
    assert icaen.match(groups(4, 19, 19, 19), SHOP) == ("none", [])
    no_year = dict(SHOP, band=None)
    assert icaen.match(groups(5, 20, 20, 20), no_year)[0] == "building"    # the building level needs no year
    assert icaen.match(groups(3, 20, 20, 20), no_year) == ("none", [])


def test_shop_stats():
    s = icaen.shop_stats([cert(50, "A"), cert(60, "B"), cert(100, "D"), cert(200, "E"), cert(300, "G")])
    assert s["p50"] == 100 and s["p25"] == 60 and s["p75"] == 200
    assert s["share_ab"] == 0.4 and s["share_efg"] == 0.4


def test_he0_scope_from_the_cat_built_areas():
    assert icaen.he0_scope(40, 48) == "outside"          # even the largest candidate, basement included, is <= 50 m2
    assert icaen.he0_scope(80, 90) == "applies"          # 80 x 0.75 = 60 m2 useful > 50
    assert icaen.he0_scope(60, 70) == "uncertain"        # 60 x 0.75 = 45 <= 50 < 60 x 0.90 = 54
    assert icaen.he0_scope(None, None) == "unknown"


def test_he0_label():
    assert icaen.he0_label("applies", 60, 65) == "likely meets"
    assert icaen.he0_label("applies", 65, 65) == "likely meets"
    assert icaen.he0_label("uncertain", 130, 65) == "needs improvement"
    assert icaen.he0_label("unknown", 131, 65) == "needs deep retrofit"
    assert icaen.he0_label("applies", 140, 70) == "needs improvement"   # D2: limit 70, deep retrofit only above 140
    assert icaen.he0_label("outside", 300, 65) == "no HE0 limit (useful area <= 50 m2)"
    assert icaen.he0_label("applies", None, 65) == "no comparables"


def test_building_year_is_the_year_of_the_unit_with_most_housing():
    years = {("1111111DF1111A", "0001"): 1953, ("1111111DF1111A", "0002"): 1990}
    cons = [("1111111DF1111A", "0001", "V", 100), ("1111111DF1111A", "0002", "V", 400), ("1111111DF1111A", "0001", "C", 900)]
    assert icaen.building_years(years, cons) == {"1111111DF1111A": 1990}
    assert icaen.building_years({("2222222DF2222B", "0001"): 1900}, [("2222222DF2222B", "0001", "C", 50)]) == {"2222222DF2222B": 1900}


def test_reduction_needed_to_meet_he0():
    assert icaen.reduction("applies", 200, 65) == 67.5                  # (200 - 65) / 200
    assert icaen.reduction("uncertain", 65, 65) == 0                    # at the limit: nothing to cut
    assert icaen.reduction("unknown", 50, 65) == 0                      # already below
    assert icaen.reduction("applies", 140, 70) == 50.0                  # D2 limit
    assert icaen.reduction("outside", 200, 65) is None                  # no HE0 limit (useful area <= 50 m2)
    assert icaen.reduction("applies", None, 65) is None                 # no comparables


def test_reduction_bands():
    assert icaen.reduction_band(0) == "< 30 %"
    assert icaen.reduction_band(29.9) == "< 30 %"
    assert icaen.reduction_band(30) == "30-60 %"
    assert icaen.reduction_band(60) == "30-60 %"
    assert icaen.reduction_band(60.1) == "> 60 %"
    assert icaen.reduction_band(None) is None
