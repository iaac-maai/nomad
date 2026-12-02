"""Tests for build_sustainability.py: the join on shop_idx + key, and the summary sentence.
Run: python -m pytest "Bars's files/10_sustainability/code/test_build_sustainability.py" -q
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_sustainability as bs  # noqa: E402

ECOLS = ["key", "he0_scope", "level", "p25", "p50", "p75", "cut_p25", "cut_p50", "cut_p75", "cut_band"]


def vsc(i, ref, x, y, status="good", vsc_best="30.1", sun="546", n="2"):
    return {"shop_idx": str(i), "key": f"{ref}|{x}|{y}", "district": "Eixample", "barri": "la Dreta de l'Eixample",
            "status": status, "vsc_best": vsc_best, "bearing_best": "180", "sun_h_wmo": sun, "n_facades": n}


def sources(keys_energy=None, keys_funnel=None):
    shops = [("1111111DF1111A", 430000, 4580000), ("2222222DF2222B", 431000, 4581000)]
    v = [vsc(i, *s) for i, s in enumerate(shops)]
    ek = keys_energy or [f"{r}|{x}|{y}" for r, x, y in shops]
    energy = {"cols": ECOLS, "shops": {str(i): [k, "applies", "building", 150, 200, 250, 56.7, 67.5, 74.0, "> 60 %"]
                                       for i, k in enumerate(ek)}}
    fp = keys_funnel or shops
    premises = {"cols": ["x", "y", "ref", "ans"], "rows": [[x, y, r, "candidate"] for r, x, y in fp]}
    return v, energy, premises


def test_join_lines_up_the_three_sources_on_shop_idx_and_key():
    out = bs.join(*sources())
    assert list(out) == ["0", "1"]
    s = out["1"]
    assert s["key"] == "2222222DF2222B|431000|4581000" and s["funnel"] == "candidate"
    assert s["light"] == "good" and s["vsc"] == 30.1 and s["n_facades"] == 2
    assert s["sun_h_day"] == 3.0                          # 546 h over the 182 winter days
    assert s["p50"] == 200 and s["cut_p50"] == 67.5 and s["cut_band"] == "> 60 %" and s["level"] == "building"
    assert s["glass"] is None
    assert "m2" not in " ".join(s) and "area" not in " ".join(s)   # no per-shop area


def test_join_stops_when_a_key_differs():
    with pytest.raises(ValueError, match="keys differ"):
        bs.join(*sources(keys_energy=["1111111DF1111A|430000|4580000", "9999999DF9999Z|431000|4581000"]))
    with pytest.raises(ValueError, match="keys differ"):
        bs.join(*sources(keys_funnel=[("2222222DF2222B", 431000, 4581000), ("1111111DF1111A", 430000, 4580000)]))


def test_join_stops_when_row_counts_differ():
    v, e, p = sources()
    p["rows"] = p["rows"][:1]
    with pytest.raises(ValueError, match="row counts differ"):
        bs.join(v, e, p)


def rec(**k):
    base = {"light": "good", "sun_h_day": 3.0, "he0_scope": "applies", "cut_p25": 58.0, "cut_p50": 63.0, "cut_p75": 71.0}
    return {**base, **k}


def test_summary_line_example():
    assert bs.summary_line(rec()) == ("Good daylight, about 3 h winter sun a day; "
                                      "needs a 60–70 % energy cut to meet the change-of-use limit.")


def test_summary_line_cases():
    assert bs.summary_line(rec(light="daylight risk", sun_h_day=0.2)).startswith(
        "Daylight risk (check with Radiance), little or no winter sun;")
    assert bs.summary_line(rec(light="not checked", sun_h_day=None)).startswith(
        "Daylight not checked (no street facade found);")
    assert bs.summary_line(rec(sun_h_day=1.4)).startswith("Good daylight, about 1.4 h winter sun a day;")
    assert bs.summary_line(rec(he0_scope="outside", cut_p25=None, cut_p50=None, cut_p75=None)).endswith(
        "no change-of-use energy limit applies (useful area 50 m² or less).")
    assert bs.summary_line(rec(cut_p25=None, cut_p50=None, cut_p75=None)).endswith(
        "no comparable energy certificates nearby.")
    assert bs.summary_line(rec(cut_p25=0, cut_p50=0, cut_p75=0)).endswith(
        "comparable homes already meet the change-of-use energy limit.")
    assert "needs up to a 40 % energy cut" in bs.summary_line(rec(cut_p25=0, cut_p50=10, cut_p75=41))
    assert "needs about a 65 % energy cut" in bs.summary_line(rec(cut_p25=64, cut_p50=65, cut_p75=66))


def test_totals_count_light_by_band_and_skip_duplicates():
    shops = {"0": {"funnel": "candidate", "district": "Gràcia", "light": "good", "cut_band": "> 60 %"},
             "1": {"funnel": "not modelled", "district": "Gràcia", "light": "daylight risk", "cut_band": None},
             "2": {"funnel": "candidate", "district": "Gràcia", "light": "good", "cut_band": "> 60 %"}}   # a duplicate
    t = bs.totals(shops, skip={"2"})
    assert t["all"]["premises"] == 2 and t["candidates"]["premises"] == 1
    assert t["all"]["light_x_band"]["good"]["> 60 %"] == 1
    assert t["all"]["light_x_band"]["daylight risk"][bs.NO_BAND] == 1
    assert t["district:Gràcia"]["premises"] == 2 and t["candidates:Gràcia"]["light_x_band"]["good"]["> 60 %"] == 1
    assert sum(sum(b.values()) for b in t["all"]["light_x_band"].values()) == t["all"]["premises"]
