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
  python "Bars's files\\11_noise\\code\\noise.py" fetch_zones  # acoustic capacity map 2022 by street section
  python "Bars's files\\11_noise\\code\\noise.py" report    # -> output/noise.json
"""
import csv
import json
import math
import re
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
ZONES_URL = ("https://opendata-ajuntament.barcelona.cat/data/dataset/ee4c2a18-92a6-4513-8d41-f5ae7d28a4ae/resource/"
             "3e13282a-6d41-446c-953c-08e04db658fd/download/2022_capacitat_trams_mapa_estrategic_soroll_bcn.csv")
ZONES = INP / "2022_capacitat_trams_mapa_estrategic_soroll_bcn.csv"
MAX_DIST = 60.0          # m from the shop's census point to the nearest street section with a zone
OFFICIAL_MAP = "https://ajuntament.barcelona.cat/mapes-dades-ambientals/soroll/ca/"

NIGHT_SOURCES = {"road traffic": "Transit_viari_Ln", "major roads": "GI_viaries_Ln",
                 "rail and tram": "Transit_ferroviari_Ln", "industry": "Industria_Ln", "night leisure": "Oci_Ln"}
TOTALS = ["Total_Ld", "Total_Le", "Total_Ln", "Total_Lden"]
TARGETS = {"A4 residential": (60, 60, 50), "B1 mixed use": (65, 65, 55)}   # Ld, Le, Ln, Decret 176/2009
# Decret 176/2009, annex A, quality targets by acoustic zone (Ld, Le, Ln, dB(A)); A1 has no values
ZONE_TARGETS = {"A2": (55, 55, 45), "A3": (57, 57, 47), "A4": (60, 60, 50), "B1": (65, 65, 55),
                "B2": (65, 65, 55), "B3": (65, 65, 55), "C1": (68, 68, 58),
                # Barcelona's own zone: ZUT, Zona Urbana Tranquil.la (A1.3), OMA annexes as modified in 2022
                # (BOPB 1-8-2022): in an urban setting Ld and Le 55, Ln 45 dB(A)
                "ZUT": (55, 55, 45)}
WHO = {"Lden": 53, "Lnight": 45}


def fetch():
    INP.mkdir(parents=True, exist_ok=True)
    print("downloading ...")
    urllib.request.urlretrieve(URL, GPKG)
    print(f"{GPKG} {GPKG.stat().st_size / 1e6:.1f} MB")


def fetch_zones():
    INP.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(ZONES_URL, ZONES)
    print(f"{ZONES} {ZONES.stat().st_size / 1e6:.1f} MB")


def load_zones():
    """Street sections of the acoustic capacity map 2022: [(segments, code, zare)] and a 50 m grid index."""
    csv.field_size_limit(10 ** 9)
    rows = list(csv.DictReader(open(ZONES, encoding="utf-8-sig")))
    cols = list(rows[0])
    pick = lambda word: next((k for k in cols if word in k.lower()), None)
    key = {"capacitat": pick("capacitat"), "zare": pick("zare"), "geom_wkt": pick("wkt")}
    print("zone columns:", cols)
    print("zone codes:", dict(Counter(r[key["capacitat"]] for r in rows).most_common()))
    feats, grid = [], defaultdict(set)
    for r in rows:
        segs = []
        for part in re.findall(r"\(([^()]+)\)", r[key["geom_wkt"]]):
            pts = [tuple(float(v) for v in p.split()[:2]) for p in part.split(",")]
            segs += list(zip(pts, pts[1:]))
        j = len(feats)
        feats.append((segs, r[key["capacitat"]], r.get(key["zare"], "") if key["zare"] else ""))
        for (x1, y1), (x2, y2) in segs:
            for gx in range(int(min(x1, x2) // 50), int(max(x1, x2) // 50) + 1):
                for gy in range(int(min(y1, y2) // 50), int(max(y1, y2) // 50) + 1):
                    grid[(gx, gy)].add(j)
    return feats, grid


def seg_dist(px, py, a, b):
    (x1, y1), (x2, y2) = a, b
    dx, dy = x2 - x1, y2 - y1
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy)


def nearest_zone(x, y, feats, grid):
    gx, gy = int(x // 50), int(y // 50)
    cand = {j for i in (-1, 0, 1) for k in (-1, 0, 1) for j in grid.get((gx + i, gy + k), ())}
    best = None
    for j in sorted(cand):
        d = min(seg_dist(x, y, a, b) for a, b in feats[j][0])
        if best is None or d < best[0]:
            best = (d, j)
    if best is None or best[0] > MAX_DIST:
        return None, None, None
    return feats[best[1]][1], feats[best[1]][2], round(best[0], 1)


def zone_code(text):
    m = re.search(r"\b([ABC][1-4])\b", str(text or "").upper())
    return m.group(1) if m else None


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
    ix, iy = p["cols"].index("x"), p["cols"].index("y")
    zones = load_zones() if ZONES.exists() else None
    cols = ["ref", "Ld", "Le", "Ln", "Lden", "night_source", "quietest_Ld", "n_facades", "target", "night_band",
            "zone", "zare", "zone_dist_m", "zone_target", "over_Ld", "over_Ln", "zone_verdict"]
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
        zc = zare = dist = tz = over_d = over_n = verdict = None
        if zones:
            zraw, zare, dist = nearest_zone(float(row[ix]), float(row[iy]), *zones)
            zc = zone_code(zraw) or (zraw or None)
            tz = ZONE_TARGETS.get(zone_code(zraw)) or ZONE_TARGETS.get(str(zraw or "").strip().upper())
            if tz:
                over_d, over_n = round(ld - tz[0], 1), round(ln - tz[2], 1)
                verdict = "meets its zone target" if ld <= tz[0] and le <= tz[1] and ln <= tz[2] else (
                    "up to 5 dB over its zone target" if max(over_d, over_n) <= 5 else "more than 5 dB over its zone target")
            elif zraw:
                verdict = "no verified target for this zone yet"
        rec += [zc, zare or None, dist, list(tz) if tz else None, over_d, over_n, verdict]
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
                "zone": dict(Counter(r[10] for r in recs).most_common()),
                "zone_verdict": dict(Counter(r[16] for r in recs).most_common()),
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
                    "by_zone": {k: list(v) for k, v in ZONE_TARGETS.items()},
                    "zone_source": ("Ajuntament de Barcelona, acoustic capacity map 2022 by street section "
                                    "(Open Data BCN, capacitat-mapa-estrategic-soroll), CC BY 4.0; nearest section "
                                    f"within {MAX_DIST:.0f} m of the shop's census point"),
                    "note": ("zone_verdict compares the facade levels with the target of the shop's street zone. Only "
                             "zones with a checked value are compared: A2-A4, B1-B3, C1 (Decret 176/2009 annex A) and ZUT "
                             "(Barcelona OMA, Zona Urbana Tranquil.la, BOPB 1-8-2022: 55/55/45). C2, C3, A1 and N/D "
                             "are not checked yet (no candidate lies in them on 3 Dec 2026)"),
                    "over_5dB": "the 5 dB step is ours (the standard band width of noise maps), not law"},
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
    {"fetch": fetch, "fetch_zones": fetch_zones, "inspect": inspect, "report": report}[sys.argv[1]]()