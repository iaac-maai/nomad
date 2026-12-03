"""Nomad - "avoid" as an answer: which empty shops should NOT become homes, and why (review of 29 Oct 2026).

A NO is a result a city can use: "do not convert here, look elsewhere". Each of the 6,149 empty premises of the 2024
census gets one answer, the first reason that applies:
  1 not allowed      its zone does not admit ground-floor housing (Step 3: PGM art. 225.7 on the MUC map)
  2 not liveable     NOMAD fits no home that passes the rules, or Bars's daylight model predicts a dark floor
                     (mean daylight factor < 1 %; 5_daylight/code/bars_daylight.py) - only for the 1,650 modelled shops
  3 keep it a shop   few shops left around it: everyday retail ("Comerç al detall") within 100 m in the lowest 10 % of
                     the city. Converting it would push the street towards housing only. This 10 % is a NOMAD design
                     choice (a relative measure), not a law.
  4 candidate        none of the above (for modelled shops: at least one home fits and daylight is not dark)
  5 not modelled     zone allows it and the street keeps shops, but NOMAD has no clean outline yet (shared ground floor ...)
Premises that share a ground floor are modelled from their own Catastro unit where the Catastro has a floor-by-floor
plan (2_building/code/catastro_shops.py, 2_building/output/real_shops/catastro_results.csv).
Estimated shapes (E56, 8_report_and_city/code/city_runs_cut.py -> 8_report_and_city/output/city/homes_cut.csv): a premises
still "not modelled" keeps that answer, and gets homes_est + est_rule (A = its own Catastro unit, B = shared ground floor
split between census doors) and the estimate in its why. Labelled estimates, never counted as real homes.
Out: 1_find_the_shops/output/avoid/avoid.csv (one row per premises), 1_find_the_shops/output/avoid/summary.json
Run: .venv/Scripts/python 1_find_the_shops/code/avoid.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "1_find_the_shops/output/avoid"
RADIUS, LOW = 100.0, 0.10


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    c = pd.read_csv(ROOT / "0_shared_input/census/2024_CensComercial_BCN.csv", low_memory=False, encoding="utf-8")
    active = c[c["Nom_Principal_Activitat"] == "Actiu"]
    retail = active[active["Nom_Sector_Activitat"].astype(str).str.startswith("Comer")]
    z = pd.read_csv(ROOT / "1_find_the_shops/output/zoning/empty_premises_zoning.csv", low_memory=False)
    xy = z[["X_UTM_ETRS89", "Y_UTM_ETRS89"]].to_numpy(float)
    z["active_100m"] = [len(i) for i in cKDTree(active[["X_UTM_ETRS89", "Y_UTM_ETRS89"]].to_numpy(float)).query_ball_point(xy, RADIUS)]
    z["retail_100m"] = [len(i) for i in cKDTree(retail[["X_UTM_ETRS89", "Y_UTM_ETRS89"]].to_numpy(float)).query_ball_point(xy, RADIUS)]
    cut = float(np.quantile(z["retail_100m"], LOW))

    # NOMAD's answer for the modelled real shops (by building), and Bars's daylight
    nr = pd.read_csv(ROOT / "2_building/output/real_shops/nomad_results.csv", dtype={"ref": str})
    homes = dict(zip(nr["ref"], nr["most_homes"]))
    verdict = dict(zip(nr["ref"], nr["after"]))
    dl = pd.read_csv(ROOT / "5_daylight/output/real_shops_daylight.csv", dtype={"ref14": str})
    df = dict(zip(dl["ref14"], dl["pred_mean_df"]))
    lit = dict(zip(dl["ref14"], dl["lit_depth_m"]))
    ref14 = z["Referencia_Cadastral"].astype(str).str[:14]
    # premises sharing a ground floor, modelled from their own Catastro unit (2_building/code/catastro_shops.py)
    cr = ROOT / "2_building/output/real_shops/catastro_results.csv"
    cat = {r.id: r for r in pd.read_csv(cr, dtype={"ref": str, "id": str}).itertuples()} if cr.exists() else {}

    hc = ROOT / "8_report_and_city/output/city/homes_cut.csv"
    est = {r.key: (int(r.homes), r.rule) for r in pd.read_csv(hc, dtype={"ref": str}).itertuples()} if hc.exists() else {}
    ekey = ref14 + "|" + z["X_UTM_ETRS89"].round().astype(int).astype(str) + "|" + z["Y_UTM_ETRS89"].round().astype(int).astype(str)
    RULE = {"A": "rule A, its own Catastro unit", "B": "rule B, shared ground floor split between doors",
            "D": "rule D, no shop unit in the Catastro: assumed from other units or the street front at its door",
            "E": "rule E, assumed: the building's edge nearest its census door"}

    ans, why = [], []
    for k, r in z.iterrows():
        ref = ref14[k]
        h, d = homes.get(ref), df.get(ref)
        cu = cat.get(str(r["ID_Global"]))
        if h is None and cu is not None and r["housing"] != "NO":
            st = str(cu.status)
            if st == "modelled":
                h = int(cu.most_homes)
            elif "under 40" in st or "façade under 3" in st:
                h = 0
        if r["housing"] == "NO":
            ans.append("not allowed"); why.append("zone %s does not admit ground-floor housing" % r.get("pgm_key", ""))
        elif h is not None and (h == 0 or (isinstance(h, float) and np.isnan(h))):
            ans.append("not liveable"); why.append("no home that passes the rules fits" + (" in its Catastro unit (%s, %.0f m²)" % (cu.unit_use, cu.unit_m2) if cu is not None and ref not in homes else ""))
        elif d is not None and d < 1.0:
            ans.append("not liveable"); why.append("dark: predicted daylight factor %.1f %%" % d)
        elif r["retail_100m"] <= cut:
            ans.append("keep it a shop"); why.append("only %d shops within 100 m (lowest 10 %% of the city)" % r["retail_100m"])
        elif h is not None:
            src = " in its Catastro unit (%s, %.0f m²)" % (cu.unit_use, cu.unit_m2) if cu is not None and ref not in homes else ""
            ans.append("candidate"); why.append("%d home%s fit%s; daylight %.1f %%" % (h, "" if h == 1 else "s", src, d) if d is not None else "%d home%s fit%s" % (h, "" if h == 1 else "s", src))
        else:
            ans.append("not modelled"); w = "zone and street allow it; no clean outline yet (shared ground floor or no street façade)"
            e = est.get(ekey[k])
            if e:
                w += "; estimate: %s on its estimated shape (%s)" % (("%d home%s fit" % (e[0], "" if e[0] == 1 else "s")) if e[0] else "no home fits", RULE.get(e[1], "rule " + e[1]))
            why.append(w)
    z["answer"], z["why"] = ans, why
    z["homes"] = [homes.get(r) if r in homes else (int(cat[str(i)].most_homes) if str(i) in cat and cat[str(i)].status == "modelled" else None)
                  for r, i in zip(ref14, z["ID_Global"])]
    nm = pd.Series(ans, index=z.index) == "not modelled"
    # handover (3 Dec 2026): the estimate on its estimated shape for EVERY premises that has one, whatever its answer
    # (answers are unchanged: only "not modelled" premises use it in their why; for the others it is extra information)
    z["homes_est"] = [est[q][0] if q in est else None for q in ekey]
    z["est_rule"] = [est[q][1] if q in est else None for q in ekey]
    # nmwhy: why a "not modelled" premises has no clean outline (2_building/code/shop_data.py step 2 -> shape_why.json)
    sw = ROOT / "2_building/output/real_shops/shape_why.json"
    W = json.load(open(sw, encoding="utf-8")) if sw.exists() else {}
    NMWHY = {"A: cut": "shared ground floor: estimated shape only (rule A, its own Catastro unit)",
             "B: cut": "shared ground floor: estimated shape only (rule B, ground floor split between doors)",
             "A: shape already fits its unit": "footprint fits its one shop unit: estimated shape = footprint (rule A)",
             "D: cut": "no shop unit on the ground floor in the Catastro: estimated shape only (rule D, assumed)",
             "D: shape already fits its unit": "no shop unit on the ground floor in the Catastro: estimated shape = footprint (rule D, assumed)",
             "no unit list": "no unit list in the Catastro",
             "no street facade": "no street facade on the building outline",
             "census door more than 8 m from the building": "census door more than 8 m from the building",
             "street facade too short": "street facade too short (under 1 m)",
             "no shop unit on the ground floor": "no shop unit on the ground floor in the Catastro",
             "no ground-floor footprint for its parcel": "no ground-floor footprint for its parcel",
             "no cadastral reference": "no cadastral reference"}

    def nmwhy(q):
        w = W.get(q)
        if w is None:
            return "no ground-floor footprint for its parcel"
        if w in NMWHY:
            return NMWHY[w]
        if w.startswith("E: cut, after: "):                # rule E (shop_data.py rule_e): the fallback shape
            return "estimated shape only (rule E, assumed: the building's edge nearest its census door; rules A/B/D gave none: %s)" % (
                w[len("E: cut, after: "):].replace("2.5 m", "2,5 m"))
        return w.replace("A: ", "rule A: ").replace("B: ", "rule B: ").replace("D: ", "rule D: ").replace("2.5 m", "2,5 m")
    # filled for "not modelled" and for every other premises with no real reading (e.g. "keep it a shop" with no clean outline)
    noreal = [m or (pd.isna(h) and hs != "NO") for m, h, hs in zip(nm, z["homes"], z["housing"])]
    z["nmwhy"] = [nmwhy(q) if k else None for q, k in zip(ekey, noreal)]
    z["daylight_df"] = [df.get(r) for r in ref14]
    z["lit_depth_m"] = [lit.get(r) for r in ref14]
    cols = ["ID_Global", "Direccio_Unica", "Nom_Barri", "Nom_Districte", "X_UTM_ETRS89", "Y_UTM_ETRS89", "housing", "pgm_key",
            "active_100m", "retail_100m", "homes", "homes_est", "est_rule", "daylight_df", "lit_depth_m", "answer", "why", "nmwhy"]
    z[[c_ for c_ in cols if c_ in z.columns]].to_csv(OUT / "avoid.csv", index=False, encoding="utf-8")
    s = {"premises": int(len(z)), "answers": z["answer"].value_counts().to_dict(),
         "estimates": {"not_modelled_with_estimate": int(z["homes_est"][nm].notna().sum()), "with_homes": int((z["homes_est"][nm] > 0).sum()),
                       "homes_est": int(z["homes_est"][nm].fillna(0).sum()), "by_rule": z["est_rule"][nm].value_counts().to_dict(),
                       "all_premises_with_estimate": int(z["homes_est"].notna().sum()),
                       "all_by_answer": {a_: int(g["homes_est"].notna().sum()) for a_, g in z.groupby("answer")}},
         "not_modelled_why": z["nmwhy"][nm].value_counts().to_dict(), "retail_100m_cut": cut,
         "median_retail_100m": float(z["retail_100m"].median()),
         "by_district": {d: g["answer"].value_counts().to_dict() for d, g in z.groupby("Nom_Districte")}}
    json.dump(s, open(OUT / "summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: s[k] for k in ("premises", "answers", "estimates", "retail_100m_cut", "median_retail_100m")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
