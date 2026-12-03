"""NOISE: noise at the building facade of each empty shop, against the Catalan quality targets.

Source: Ajuntament de Barcelona, Mapa Estrategic de Soroll 2017, noise by facade (Open Data BCN,
dataset facanes-mapa-estrategic-soroll, CC BY 4.0). One feature per facade, with the cadastral
reference of its building and Ld / Le / Ln / Lden (dB(A)) in total and by source.

Per shop (same row order as shop_idx and the live site's premises.json):
  - the building's loudest facade (highest Lden): a ground-floor shop opens to the street, so its
    front is taken as the loudest facade of its building (an assumption, stated on the site)
  - its Ld, Le, Ln, Lden, and the main night source (road traffic, major roads, rail and tram,
    industry, night leisure)
  - the quietest facade's Ld (often the courtyard side): can a bedroom face a quieter side?
  - the Catalan quality targets (Decret 176/2009, annex A): residential A4 60/60/50 dB (Ld/Le/Ln),
    mixed use B1 65/65/55 dB. Until the acoustic capacity map is joined, both are shown.
  - the night band, 5 dB steps, for the map colours
WHO 2018 (road traffic): Lden 53, Lnight 45 dB, shown as a health reference, not law.

  python "Bars's files\\11_noise\\code\\noise.py" fetch     # download the GPKG (git-ignored, 174 MB)
  python "Bars's files\\11_noise\\code\\noise.py" inspect   # tables, columns, sample, join rate
  python "Bars's files\\11_noise\\code\\noise.py" report    # -> output/noise.json
"""
import json
import sqlite3
import statistics
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPO = ROOT.parent.parent
INP = ROOT / "input"
OUT = ROOT / "output"
URL = ("https://opendata-ajuntament.barcelona.cat/data/dataset/8aeb17f9-651a-42e0-9e6d-9f4a55a5b2ea/"
       "resource/96d801d9-f2a5-495f-87cb-e02bce890102/download/2017_facanes_mapa_estrategic_soroll_bcn.gpkg")
GPKG = INP / "2017_facanes_mapa_estrategic_soroll_bcn.gpkg"
PREMISES = REPO / "Alvaro's files" / "app" / "data" / "premises.json"   # the live site's funnel
OFFICIAL_MAP = "https://ajuntament.barcelona.cat/mapes-dades-ambientals/soroll/ca/"

NIGHT_SOURCES = {"road traffic": "Transit_viari_Ln", "major roads": "GI_viaries_Ln",
                 "rail and tram": "Transit_ferroviari_Ln", "industry": "Industria_Ln", "night leisure": "Oci_Ln"}
TOTALS = ["Total_Ld", "Total_Le", "Total_Ln", "Total_Lden"]
TARGETS = {"A4 residential": (60, 60, 50), "B1 mixed use": (65, 65, 55)}   # Ld, Le, Ln, Decret 176/2009
WHO = {"Lden": 53, "Lnight": 45}


def fetch():
    INP.mkdir(parents=True, exist_ok=True)
    print("downloading ...")
    urllib.request.urlretrieve(URL, GPKG)
    print(f"{GPKG} {GPKG.stat().st_size / 1e6:.1f} MB")


def table(con):
    return next(r[0] for r in con.execute("select table_name from gpkg_contents") if "Facanes" in r[0])


def inspect():
    con = sqlite3.connect(GPKG)
    t = table(con)
    cols = [r[1] for r in con.execute(f'pragma table_info("{t}")')]
    print("columns:", cols)
    for r in con.execute(f'select ref_cadastral, Total_Ld, Total_Ln, Total_Lden from "{t}" limit 5'):
        print("  ", r)


def target(ld, le, ln):
    a, b = TARGETS["A4 residential"], TARGETS["B1 mixed use"]
    if ld <= a[0] and le <= a[1] and ln <= a[2]:
        return "meets the residential target"
    if ld <= b[0] and le <= b[1] and ln <= b[2]:
        return "meets the mixed-use target only"
    return "above both targets"


def band(ln):
    for hi in (45, 50, 55, 60, 65):
        if ln < hi:
            return f"< {hi}" if hi == 45 else f"{hi - 5}-{hi}"
    return ">= 65"


def funnel(p):
    c = p["cols"]
    i, h = c.index("ans"), c.index("hest")
    out = []
    for r in p["rows"]:
        a = r[i]
        out.append("likely candidate (estimated shape)" if a == "not modelled" and (r[h] or 0) > 0 else a)
    return out


def report():
    con = sqlite3.connect(GPKG)
    t = table(con)
    need = ["ref_cadastral"] + TOTALS + list(NIGHT_SOURCES.values())
    q = f'select {", ".join(chr(34) + c + chr(34) for c in need)} from "{t}"'
    bld = defaultdict(list)
    for r in con.execute(q):
        d = dict(zip(need, r))
        if d["ref_cadastral"] and (d["Total_Lden"] or 0) > 0:
            bld[str(d["ref_cadastral"]).strip().upper()[:14]].append(d)

    p = json.loads(PREMISES.read_text(encoding="utf-8"))
    iref = p["cols"].index("ref")
    ans = funnel(p)
    cols = ["ref", "Ld", "Le", "Ln", "Lden", "night_source", "quietest_Ld", "n_facades", "target", "night_band"]
    shops, groups = {}, defaultdict(list)
    for i, (row, a) in enumerate(zip(p["rows"], ans)):
        ref = str(row[iref] or "").strip().upper()[:14]
        f = bld.get(ref)
        if not f:
            shops[str(i)] = [ref] + [None] * (len(cols) - 1)
            continue
        loud = max(f, key=lambda d: d["Total_Lden"])
        src = max(NIGHT_SOURCES, key=lambda s: loud[NIGHT_SOURCES[s]] or 0)
        src = src if (loud[NIGHT_SOURCES[src]] or 0) > 0 else None
        quiet = min((d["Total_Ld"] for d in f if (d["Total_Ld"] or 0) > 0), default=None)
        ld, le, ln, lden = (round(loud[k], 1) for k in TOTALS)
        rec = [ref, ld, le, ln, lden, src, quiet, len(f), target(ld, le, ln), band(ln)]
        shops[str(i)] = rec
        for g in ("all", {"candidate": "candidates",
                          "likely candidate (estimated shape)": "likely_candidates"}.get(a)):
            if g:
                groups[g].append(rec)

    def summ(recs, n_all):
        ln = [r[3] for r in recs]
        return {"premises": n_all, "with_noise": len(recs),
                "median_Ld": round(statistics.median(r[1] for r in recs), 1),
                "median_Ln": round(statistics.median(ln), 1),
                "target": dict(Counter(r[8] for r in recs).most_common()),
                "night_band": {b: sum(1 for r in recs if r[9] == b)
                               for b in ("< 45", "45-50", "50-55", "55-60", "60-65", ">= 65")},
                "night_source": dict(Counter(r[5] for r in recs).most_common()),
                "over_WHO_Lnight_45": sum(1 for v in ln if v > WHO["Lnight"]),
                "quiet_side_10dB_lower": sum(1 for r in recs if r[6] is not None and r[1] - r[6] >= 10)}

    n = Counter({"all": len(ans), "candidates": ans.count("candidate"),
                 "likely_candidates": ans.count("likely candidate (estimated shape)")})
    summary = {g: summ(groups[g], n[g]) for g in ("all", "candidates", "likely_candidates")}
    res = {
        "about": ("Noise at the building facade of each empty shop (loudest facade of its building), "
                  "dB(A), Barcelona Strategic Noise Map 2017. Against the Catalan quality targets."),
        "source": ("Ajuntament de Barcelona, Mapa Estrategic de Soroll 2017, noise by facade "
                   "(Open Data BCN, facanes-mapa-estrategic-soroll), CC BY 4.0"),
        "official_map": OFFICIAL_MAP,
        "targets": {"rule": "Decret 176/2009 (Catalonia), annex A: quality targets Ld / Le / Ln, dB(A)",
                    **{k: list(v) for k, v in TARGETS.items()},
                    "note": "the zone of each street (acoustic capacity map) is not joined yet, so both are shown"},
        "who_2018_road_traffic": WHO,
        "assumptions": ("A shop's front is the loudest facade of its building; quietest_Ld is the quietest "
                        "facade of the same building (often the courtyard). 2017 is the latest facade map."),
        "cols": cols, "summary": summary, "shops": shops,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "noise.json").write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    print(f"Wrote {OUT / 'noise.json'}")


if __name__ == "__main__":
    {"fetch": fetch, "inspect": inspect, "report": report}[sys.argv[1]]()