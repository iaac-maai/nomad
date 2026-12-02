"""Tests for apply_vsc_to_funnel.py: the join by ref + x,y, and the daylight relabel of Bhavini's funnel.
Run: python -m pytest "Bars's files/5_daylight/code/test_apply_vsc_to_funnel.py" -q
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apply_vsc_to_funnel as f  # noqa: E402

COLS = ["x", "y", "ref", "housing", "ans", "awhy", "df", "lit", "shops", "homes"]


def row(**k):
    r = {"x": 1, "y": 2, "ref": "1111111DF1111A", "housing": "YES", "ans": "candidate", "awhy": "2 homes fit; daylight 3.3 %",
         "df": 3.3, "lit": 5.8, "shops": 20, "homes": 2}
    r.update(k)
    return r


def test_key_matches_the_vsc_key_format():
    assert f.key("8206307DF2880E", 428177, 4580437) == "8206307DF2880E|428177|4580437"
    assert f.key(None, 1, 2) == "|1|2"


def test_join_by_ref_and_xy_and_duplicates_share_one_result():
    prem = [[1, 2, "A"], [1, 2, "A"], [3, 4, "B"]]
    vsc = [{"key": "A|1|2", "status": "good", "vsc_best": "30.1"}, {"key": "B|3|4", "status": "poor", "vsc_best": "9.0"},
           {"key": "A|1|2", "status": "good", "vsc_best": "30.1"}]
    got = f.join(["x", "y", "ref"], prem, vsc)
    assert [g["status"] for g in got] == ["good", "good", "poor"]


def test_join_stops_when_a_shop_has_no_vsc_row():
    with pytest.raises(KeyError):
        f.join(["x", "y", "ref"], [[9, 9, "Z"]], [{"key": "A|1|2", "status": "good", "vsc_best": "30"}])


def test_labels():
    assert f.LABEL["good"] == "good (VSC ≥ 27 %)"
    assert f.LABEL["borderline"] == "borderline (VSC 15–27 %)"
    assert f.LABEL["poor"] == "daylight risk (VSC < 15 %), check with Radiance"
    assert f.LABEL["no facade data"] == "daylight not checked"


def test_cut_is_the_10_percent_quantile():
    assert f.cut_of(list(range(11))) == 1.0


def test_poor_is_a_label_never_a_removal():
    ans, why, day = f.relabel(row(), "poor", cut=4)
    assert ans == "candidate" and why == "2 homes fit; daylight: daylight risk (VSC < 15 %), check with Radiance"
    assert day == f.LABEL["poor"]


def test_xgboost_dark_goes_back_to_candidate_when_homes_fit():
    r = row(ans="not liveable", awhy="dark: predicted daylight factor 0.8 %", homes=1)
    assert f.relabel(r, "borderline", cut=4)[:2] == ("candidate", "1 home fit; daylight: borderline (VSC 15–27 %)")


def test_xgboost_dark_with_few_shops_around_takes_her_next_step_keep_it_a_shop():
    r = row(ans="not liveable", awhy="dark: predicted daylight factor 0.8 %", shops=3)
    assert f.relabel(r, "good", cut=4)[:2] == ("keep it a shop", "only 3 shops within 100 m (lowest 10 % of the city)")


def test_xgboost_dark_without_homes_stays_as_before():
    r = row(ans="not liveable", awhy="dark: predicted daylight factor 0.8 %", homes=None)
    assert f.relabel(r, "good", cut=4)[:2] == ("not liveable", "dark: predicted daylight factor 0.8 %")


@pytest.mark.parametrize("ans,why", [("not allowed", "zone 7b does not admit ground-floor housing"),
                                     ("not liveable", "no home that passes the rules fits"),
                                     ("keep it a shop", "only 2 shops within 100 m (lowest 10 % of the city)"),
                                     ("not modelled", "zone and street allow it; no clean outline yet")])
def test_other_steps_and_labels_unchanged(ans, why):
    r = row(ans=ans, awhy=why, housing="NO" if ans == "not allowed" else "YES")
    assert f.relabel(r, "poor", cut=4)[:2] == (ans, why)


def test_candidate_text_keeps_her_part_and_replaces_only_the_xgboost_number():
    r = row(awhy="1 home fit in its Catastro unit (Comercial, 52 m²); daylight 1.1 %", homes=1)
    assert f.relabel(r, "good", cut=4)[1] == "1 home fit in its Catastro unit (Comercial, 52 m²); daylight: good (VSC ≥ 27 %)"
    r = row(awhy="3 homes fit", homes=3)
    assert f.relabel(r, "no facade data", cut=4)[1] == "3 homes fit; daylight: daylight not checked"


def test_apply_writes_new_columns_and_clears_the_xgboost_numbers():
    prem = {"cols": COLS, "rows": [[1, 2, "A", "YES", "candidate", "2 homes fit; daylight 3.3 %", 3.3, 5.8, 20, 2]]}
    vsc = [{"key": "A|1|2", "status": "poor", "vsc_best": "12.34", "sun_h_wmo": "100", "far_from_facade": "False",
            "border_missing_neighbours": "False"}]
    out = f.apply(prem, vsc)
    r = dict(zip(out["cols"], out["rows"][0]))
    assert out["cols"][:len(COLS)] == COLS and out["cols"][len(COLS):] == ["daylight", "vsc"]
    assert r["ans"] == "candidate" and r["daylight"] == f.LABEL["poor"] and r["vsc"] == 12.3
    assert r["df"] is None and r["lit"] is None


def test_daylight_json_keeps_the_legacy_lit_depth_where_it_exists():
    cols = ["x", "y", "street", "num", "district", "ref"]
    rows = [[430000, 4581000, "A", "1", "D", "1111111DF1111A"], [430010, 4581000, "A", "1", "D", "1111111DF1111A"],
            [431000, 4582000, "B", "2", "D", "2222222DF2222B"]]
    vsc = [{"status": "good", "vsc_best": "30", "sun_h_wmo": "100"}, {"status": "poor", "vsc_best": "10", "sun_h_wmo": "50"},
           {"status": "borderline", "vsc_best": "20", "sun_h_wmo": "80"}]
    old = {"1111111DF1111A|A 1": [[2.177, 41.37, 4.2, 0.3, "L", 0]]}
    d = f.daylight_json(cols, rows, vsc, {"about": "x"}, legacy=old)
    a = d["shops"]["1111111DF1111A|A 1"]
    assert [q[2] for q in a] == [4.2, 4.2]                 # both entries take the nearest old entry of the same address
    assert "2222222DF2222B|B 2" not in d["shops"]          # no legacy value: kept apart, never a made-up number
    assert d["shops_more"]["2222222DF2222B|B 2"][0][4] == "B" and d["shops_more"]["2222222DF2222B|B 2"][0][2] is None
    assert all(q[2] is not None for v in d["shops"].values() for q in v)
