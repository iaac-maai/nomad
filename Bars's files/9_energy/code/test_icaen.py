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
