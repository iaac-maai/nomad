"""NOMAD - put the VSC v2 daylight screening into Bhavini's funnel (her app/data/premises.json and daylight.json).

Agreed with Bhavini: daylight is Bars's part of her funnel, so only the daylight step changes:
  - the XGBoost "dark" rule is no longer used. A shop that was "not liveable" only because of it ("dark: ...") goes
    on through her next steps, in her order (1_find_the_shops/code/avoid.py): "keep it a shop" if few shops are
    left around it (lowest 10 % of retail within 100 m), else "candidate" if at least one home fits, else unchanged;
  - every shop gets a daylight label from VSC v2 (5_daylight/output/daylight_vsc_v2.csv, per shop):
      good (VSC >= 27 %) · borderline (VSC 15-27 %) · daylight risk (VSC < 15 %), check with Radiance ·
      daylight not checked (no facade data).  Poor is a label, never a removal;
  - every other step, answer and text stays as she has it; in a candidate's text only the old "daylight x.x %"
    (XGBoost) is replaced by the VSC label. Her XGBoost columns df and lit are emptied.
Join: her row's ref + x + y = the VSC key "ref|x|y" (all 6,072 distinct keys match; exact duplicate rows share one).
daylight.json keeps her format (about ... counts, cols, shops "ref14|STREET NUM" -> [[lon, lat, ...]]): class is
G / B / P / U; vsc and sun_h are added at the end of cols. lit_m keeps the LEGACY XGBoost lit depth of her file on main
before this change (commit cf65ce4), nearest entry of the same address, so her offline scripts (7_floor_plans
eval_space.py, 8_report_and_city city_runs.py) still run; to be replaced by a Radiance liveable depth. The funnel and the
site do not use it. Addresses that never had one (62) go in "shops_more" (lit_m null), never a made-up number.
Out: Bhavini's files/app/data/premises.json and daylight.json (rewritten), 5_daylight/output/funnel_vsc.json (counts
before and after, by district).  Needs pyproj (conda env cadaster).  Run from the repo root:
  python "Bars's files/5_daylight/code/apply_vsc_to_funnel.py"
"""
import csv
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BARS = ROOT / "Bars's files"
APP = ROOT / "Bhavini's files" / "app" / "data"
VSC_CSV = BARS / "5_daylight" / "output" / "daylight_vsc_v2.csv"
VSC_JSON = BARS / "5_daylight" / "output" / "daylight_vsc_v2.json"
SUMMARY = BARS / "5_daylight" / "output" / "funnel_vsc.json"
LEGACY = "cf65ce4"           # main before VSC v2 entered her funnel: her daylight.json with the XGBoost lit depth
LABEL = {"good": "good (VSC ≥ 27 %)", "borderline": "borderline (VSC 15–27 %)",
         "poor": "daylight risk (VSC < 15 %), check with Radiance", "no facade data": "daylight not checked"}
CODE = {"good": "G", "borderline": "B", "poor": "P", "no facade data": "U"}
OLD_DAY = re.compile(r"; daylight(:.*| [\d.]+ %)$")
STEPS = ["not allowed", "not liveable", "keep it a shop", "not modelled", "candidate"]


def key(ref, x, y):
    return f"{ref or ''}|{x}|{y}"


def join(cols, rows, vsc):
    """The VSC row of every premises row, by ref + x + y; a missing key stops the run."""
    by = {}
    for v in vsc:
        by.setdefault(v["key"], v)
    i = {c: cols.index(c) for c in ("ref", "x", "y")}
    return [by[key(r[i["ref"]], r[i["x"]], r[i["y"]])] for r in rows]


def cut_of(shops, q=0.10):
    """Her cut (avoid.py: numpy quantile, linear): retail within 100 m, lowest 10 % of the city."""
    s = sorted(shops)
    p = (len(s) - 1) * q
    i = int(p)
    return s[i] + (s[min(i + 1, len(s) - 1)] - s[i]) * (p - i)


def relabel(r, status, cut):
    """(answer, why, daylight label) for one premises row (dict with her columns)."""
    day = LABEL[status]
    ans, why, h = r["ans"], r["awhy"] or "", r["homes"]
    if r["housing"] == "NO":
        return ans, why, day
    if ans == "not liveable" and why.startswith("dark:"):               # the XGBoost rule, no longer used
        if r["shops"] is not None and r["shops"] <= cut:
            return "keep it a shop", "only %d shops within 100 m (lowest 10 %% of the city)" % r["shops"], day
        if h is not None and h > 0:
            return "candidate", "%d home%s fit; daylight: %s" % (h, "" if h == 1 else "s", day), day
        return ans, why, day
    if ans == "candidate":
        return ans, OLD_DAY.sub("", why) + "; daylight: " + day, day
    return ans, why, day


def apply(prem, vsc):
    cols, rows = prem["cols"], prem["rows"]
    if "daylight" in cols:
        raise SystemExit("premises.json already has VSC labels: restore her version from git before running again")
    got = join(cols, rows, vsc)
    ix = {c: i for i, c in enumerate(cols)}
    cut = cut_of([r[ix["shops"]] or 0 for r in rows])
    out = []
    for r, v in zip(rows, got):
        d = dict(zip(cols, r))
        ans, why, day = relabel(d, v["status"], cut)
        n = list(r)
        n[ix["ans"]], n[ix["awhy"]], n[ix["df"]], n[ix["lit"]] = ans, why, None, None
        vs = v.get("vsc_best")
        out.append(n + [day, round(float(vs), 1) if vs not in (None, "") else None])
    return {"cols": cols + ["daylight", "vsc"], "rows": out, "cut": cut}


def daylight_json(cols, rows, vsc, meta, legacy=None):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:25831", "EPSG:4326", always_xy=True)
    ix = {c: i for i, c in enumerate(cols)}
    shops, more, n, legacy = defaultdict(list), defaultdict(list), Counter(), legacy or {}
    for r, v in zip(rows, vsc):
        n[v["status"]] += 1
        lon, lat = tr.transform(r[ix["x"]], r[ix["y"]])
        flag = int(v.get("far_from_facade") == "True" or v.get("border_missing_neighbours") == "True")
        vs, sun = v.get("vsc_best"), v.get("sun_h_wmo")
        k = f"{(r[ix['ref']] or '')[:14]}|{r[ix['street']]} {r[ix['num']]}"
        old = legacy.get(k)
        lit = min(old, key=lambda q: (q[0] - lon) ** 2 + (q[1] - lat) ** 2)[2] if old else None
        e = [round(lon, 6), round(lat, 6), lit, None, CODE[v["status"]], flag,
             round(float(vs), 1) if vs else None, round(float(sun)) if sun else None]
        to = shops if old else more
        if e[:2] not in [q[:2] for q in to[k]]:
            to[k].append(e)
    return {"about": "Daylight per empty shop: VSC v2 (sky at the street facade, LiDAR heights). Built by Bars's files/5_daylight/code/"
                     "apply_vsc_to_funnel.py from Bars's files/5_daylight/output/daylight_vsc_v2.csv. Replaces the XGBoost "
                     "model of Exp 4 (02_Code/src/app/daylight_site.py), no longer used.",
            "source": meta["about"],
            "simulations": 80, "simulator": "Radiance (Ladybug/Honeybee), used to validate VSC",
            "model": "none: geometry (VSC), no machine learning",
            "thresholds": {"method": "BRE VSC (Site layout planning for daylight and sunlight), CIE overcast sky",
                           "good_min_pct": 27, "borderline_min_pct": 15, "not_law": True},
            "classes": {"G": LABEL["good"], "B": LABEL["borderline"], "P": LABEL["poor"], "U": LABEL["no facade data"]},
            "validation": {"radiance_variants": 80, "spearman_one_facade": 0.52, "partial_spearman_one_facade": 0.82,
                           "engine_vs_analytic_max_pts": 0.01},
            "census": "Cens de locals en planta baixa 2024, Ajuntament de Barcelona, Open Data BCN (CC BY 4.0)",
            "counts": {"shops": len(rows), "districts": len({r[ix["district"]] for r in rows}), "good": n["good"],
                       "borderline": n["borderline"], "risk": n["poor"], "not_checked": n["no facade data"]},
            "assumed": {"observer_m_above_ground": 1.95, "heights": "ICGC LiDAR cornice (CC BY 4.0)",
                        "flag": "1 = address far from the facade or near the city border (missing neighbours)"},
            "legacy": "lit_m = legacy XGBoost lit depth (m) from her daylight.json at commit %s, to be replaced by a Radiance "
                      "liveable depth; not used by the funnel or the site. share is empty." % LEGACY,
            "cols": ["lon", "lat", "lit_m", "share", "class", "check", "vsc", "sun_h"],
            "shops": dict(shops), "shops_more": dict(more)}


def counts(cols, rows):
    ix = {c: i for i, c in enumerate(cols)}
    tot = Counter(r[ix["ans"]] for r in rows)
    dark = sum(r[ix["ans"]] == "not liveable" and str(r[ix["awhy"]]).startswith("dark:") for r in rows)
    by = defaultdict(Counter)
    for r in rows:
        by[r[ix["district"]]][r[ix["ans"]]] += 1
    return {"answers": {s: tot[s] for s in STEPS}, "of which dark (XGBoost)": dark,
            "by_district": {d: {s: c[s] for s in STEPS} for d, c in sorted(by.items())}}


def main():
    prem = json.load(open(APP / "premises.json", encoding="utf-8"))
    vsc = list(csv.DictReader(open(VSC_CSV, encoding="utf-8")))
    meta = json.load(open(VSC_JSON, encoding="utf-8"))
    before = counts(prem["cols"], prem["rows"])
    new = apply(prem, vsc)
    cols, rows = new["cols"], new["rows"]
    got = join(cols, rows, vsc)
    after = counts(cols, rows)
    ix = {c: i for i, c in enumerate(cols)}
    cand = defaultdict(Counter)
    for r in rows:
        if r[ix["ans"]] == "candidate":
            cand[r[ix["district"]]][r[ix["daylight"]]] += 1
    moved = Counter((a[ix["ans"]], b[ix["ans"]]) for a, b in zip(prem["rows"], rows) if a[ix["ans"]] != b[ix["ans"]])
    json.dump({"cols": cols, "rows": rows}, open(APP / "premises.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    old = json.loads(subprocess.run(["git", "show", f"{LEGACY}:Bhavini's files/app/data/daylight.json"], cwd=ROOT,
                                    capture_output=True, check=True).stdout.decode("utf-8"))["shops"]
    json.dump(daylight_json(cols, rows, got, meta, legacy=old), open(APP / "daylight.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    s = {"about": "Bhavini's funnel before and after VSC v2 replaced the XGBoost daylight step. Built by apply_vsc_to_funnel.py.",
         "keep_shop_cut": new["cut"], "before": before, "after": after,
         "moved": {f"{a} -> {b}": n for (a, b), n in moved.items()},
         "candidates_by_daylight": dict(Counter(r[ix["daylight"]] for r in rows if r[ix["ans"]] == "candidate")),
         "candidates_by_district_and_daylight": {d: dict(c) for d, c in sorted(cand.items())}}
    json.dump(s, open(SUMMARY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: s[k] for k in ("keep_shop_cut", "moved", "candidates_by_daylight")}, ensure_ascii=False, indent=1))
    print("before", before["answers"], "\nafter ", after["answers"])


if __name__ == "__main__":
    main()
