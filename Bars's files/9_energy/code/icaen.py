"""NOMAD - ICAEN energy certificates of Barcelona's existing homes, against the HE0 limit for a change of use.

Source: "Certificats d'eficiència energètica d'edificis", Dades Obertes de Catalunya, dataset j6ii-t3w2 (Socrata API
at analisi.transparenciacatalunya.cat). Licence: Llicència oberta d'ús d'informació - Catalunya; attribution
"Generalitat de Catalunya. Departament de Territori, Habitatge i Transició Ecològica. Institut Català d'Energia (ICAEN)"
with the date of the last update (docs/LICENCES.md).

  fetch   only Barcelona (codi_poblacio 08019), only residential certificates (every us_edifici except Terciari /
          Terciario), only the columns below (no floor, staircase or door) -> input/icaen/ (git-ignored)
  report  -> output/icaen_summary.json: how many certificates and dwellings, how many join to our buildings (the 3D
          city tiles, Bars's files/app/data/city) and to the buildings of the 6,149 empty shops
          (5_daylight/output/daylight_vsc_v2.csv), and the non-renewable primary energy (kWh/m2·year) by age band and
          district, with the share at or under the HE0 limit for a change of use to private residential, zone C:
          Cep,nren,lim = 65 (CTE DB-HE, Tabla 3.1.a-HE0; card CTE-HE0-change-of-use-01 in 4_laws_and_rules).
One certificate per dwelling: the latest by entry date (a dwelling is certified again when it is sold or let).
A certificate rates the dwelling as it is; HE0 is checked on a project. The comparison is a reference, not a check.
No model is trained.  Standard library only.  Run from the repo root:
  python "Bars's files/9_energy/code/icaen.py" fetch
  python "Bars's files/9_energy/code/icaen.py" report
"""
import csv
import glob
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

BARS = Path(__file__).resolve().parents[2]
STEP = BARS / "9_energy"
RAW = STEP / "input" / "icaen" / "icaen_bcn_residential.csv"
META = STEP / "input" / "icaen" / "meta.json"
OUT = STEP / "output" / "icaen_summary.json"
CITY = BARS / "app" / "data" / "city"
DISTRICTS = BARS / "app" / "data" / "districts.json"
SHOPS = BARS / "5_daylight" / "output" / "daylight_vsc_v2.csv"
API = "https://analisi.transparenciacatalunya.cat"
DATASET = "j6ii-t3w2"
WHERE = "codi_poblacio='08019' AND us_edifici NOT IN ('Terciari','Terciario')"
COLS = ["num_cas", "adre_a", "numero", "codi_postal", "referencia_cadastral", "zona_climatica", "metres_cadastre",
        "any_construccio", "us_edifici", "normativa_construcci", "qualificaci_de_consum_d", "energia_prim_ria_no_renovable",
        "qualificacio_d_emissions", "emissions_de_co2", "consum_d_energia_final", "motiu_de_la_certificacio",
        "tipus_tramit", "utm_x", "utm_y", "data_entrada"]
HE0_LIMIT = 65.0               # kWh/m2·year, Cep,nren,lim, change of use to private residential, zone C (Tabla 3.1.a-HE0)
BANDS = [(1700, 1899, "before 1900"), (1900, 1939, "1900-1939"), (1940, 1959, "1940-1959"), (1960, 1979, "1960-1979"),
         (1980, 2006, "1980-2006"), (2007, 2013, "2007-2013"), (2014, 2026, "2014 and later")]
# 1979 NBE-CT-79 (first thermal rules), 2006 CTE, 2013 and 2019 CTE DB-HE updates
REF = re.compile(r"^\d{7}[A-Z]{2}\d{4}[A-Z]")


def ref14(ref):
    """The building (parcel) part of a cadastral reference: 7 digits, 2 letters, 4 digits, 1 letter; else None."""
    s = str(ref or "").strip().upper()
    return s[:14] if REF.match(s) else None


def age_band(year):
    try:
        y = int(float(str(year).strip()))
    except ValueError:
        return None
    return next((name for lo, hi, name in BANDS if lo <= y <= hi), None)


def _inside(x, y, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def district_of(x, y, districts):
    """Even-odd rule over all rings of a district (outer rings, islands and holes alike)."""
    for d in districts:
        if sum(_inside(x, y, r) for r in d["rings"]) % 2:
            return d["name"]
    return None


def latest_per_dwelling(rows):
    best, out = {}, []
    for r in rows:
        k = str(r.get("referencia_cadastral") or "").strip().upper()
        if len(k) < 18:
            out.append(r)                                   # no full dwelling reference: kept as it is
        elif k not in best or str(r.get("data_entrada", "")) > str(best[k].get("data_entrada", "")):
            best[k] = r
    return out + list(best.values())


def share_meeting(values, limit):
    return round(sum(v <= limit for v in values) / len(values), 3) if values else None


def quantiles(values, qs=(0.10, 0.25, 0.50, 0.75, 0.90)):
    s = sorted(values)
    if not s:
        return {}
    out = {}
    for q in qs:
        p = (len(s) - 1) * q
        i = int(p)
        out[f"p{round(q * 100)}"] = round(s[i] + (s[min(i + 1, len(s) - 1)] - s[i]) * (p - i), 2)
    return out


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _stats(group, limit):
    ep = [g["ep"] for g in group]
    zc = [g["ep"] for g in group if g["zone_c"]]
    return {"n": len(ep), **quantiles(ep), "n_zone_c": len(zc), "meets_he0": share_meeting(zc, limit)}


def summarise(rows, districts, buildings, shop_buildings, limit=HE0_LIMIT):
    dw = latest_per_dwelling(rows)
    refs = [ref14(r.get("referencia_cadastral")) for r in dw]
    have = [k for k in refs if k]
    valid = []
    for r, k in zip(dw, refs):
        ep = _num(r.get("energia_prim_ria_no_renovable"))
        if ep is None or not 0 < ep < 5000:
            continue
        x, y = _num(r.get("utm_x")), _num(r.get("utm_y"))
        valid.append({"ep": ep, "band": age_band(r.get("any_construccio")) or "unknown",
                      "district": (district_of(x, y, districts) if x and y else None) or "outside",
                      "zone_c": str(r.get("zona_climatica") or "").upper().startswith("C"),
                      "shop_building": k in shop_buildings, "cls": r.get("qualificaci_de_consum_d") or "?"})
    by = lambda key: {k: _stats(g, limit) for k, g in sorted(_group(valid, key).items())}
    cross = defaultdict(dict)
    for (d, b), g in sorted(_group(valid, lambda v: (v["district"], v["band"])).items()):
        cross[d][b] = {"n": len(g), "p50": quantiles([v["ep"] for v in g])["p50"]}
    zc = [v["ep"] for v in valid if v["zone_c"]]
    return {
        "certificates": len(rows), "dwellings": len(dw), "valid_energy": len(valid),
        "join": {"with_ref": len(have), "in_our_buildings": sum(k in buildings for k in have),
                 "in_shop_buildings": sum(k in shop_buildings for k in have),
                 "buildings_matched": len(set(have) & set(buildings)),
                 "shop_buildings_matched": len(set(have) & set(shop_buildings)),
                 "our_buildings": len(buildings), "shop_buildings": len(shop_buildings)},
        "he0": {"limit_kwh_m2_year": limit, "n_zone_c": len(zc), "meets": share_meeting(zc, limit), **quantiles(zc)},
        "energy_class": {k: len(g) for k, g in sorted(_group(valid, lambda v: v["cls"]).items())},
        "by_age_band": by(lambda v: v["band"]),
        "by_district": by(lambda v: v["district"]),
        "in_shop_buildings": _stats([v for v in valid if v["shop_building"]], limit),
        "median_by_district_and_age_band": dict(cross),
    }


def _group(items, key):
    g = defaultdict(list)
    for v in items:
        g[key(v)].append(v)
    return g


def _get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "nomad-research/1.0"}), timeout=300) as r:
                return r.read()
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(10 * (i + 1))


def fetch(page=50000):
    RAW.parent.mkdir(parents=True, exist_ok=True)
    meta = json.loads(_get(f"{API}/api/views/{DATASET}.json"))
    n = 0
    with open(RAW, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        while True:
            q = urllib.parse.urlencode({"$select": ",".join(COLS), "$where": WHERE, "$order": "num_cas",
                                        "$limit": page, "$offset": n})
            rows = list(csv.reader(_get(f"{API}/resource/{DATASET}.csv?{q}").decode("utf-8").splitlines()))[1:]
            w.writerows(rows)
            n += len(rows)
            print(f"{n:,} rows", flush=True)
            if len(rows) < page:
                break
    json.dump({"dataset": DATASET, "name": meta.get("name"), "attribution": meta.get("attribution"),
               "license": meta.get("license"), "rows_updated": time.strftime("%Y-%m-%d", time.gmtime(meta["rowsUpdatedAt"])),
               "downloaded": time.strftime("%Y-%m-%d"), "where": WHERE, "rows": n},
              open(META, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def report():
    rows = list(csv.DictReader(open(RAW, encoding="utf-8")))
    meta = json.load(open(META, encoding="utf-8"))
    districts = json.load(open(DISTRICTS, encoding="utf-8"))["districts"]
    buildings = {b[0] for f in glob.glob(str(CITY / "t_*.json")) for b in json.load(open(f, encoding="utf-8"))["b"]}
    shops = {ref14(r["ref"]) for r in csv.DictReader(open(SHOPS, encoding="utf-8"))} - {None}
    s = summarise(rows, districts, buildings, shops)
    out = {"about": "ICAEN energy certificates of Barcelona's residential dwellings (latest per dwelling) against the "
                    "HE0 limit for a change of use to private residential, zone C. Built by Bars's files/9_energy/code/icaen.py report.",
           "source": "Generalitat de Catalunya. Departament de Territori, Habitatge i Transició Ecològica. Institut Català "
                     "d'Energia (ICAEN): Certificats d'eficiència energètica d'edificis (Dades Obertes de Catalunya, "
                     f"{DATASET}), last update {meta['rows_updated']}, downloaded {meta['downloaded']}. "
                     "Llicència oberta d'ús d'informació - Catalunya.",
           "units": "non-renewable primary energy, kWh/m2·year, as certified (Energia primària no renovable)",
           "caveat": "Certificates exist only for dwellings sold, let or renovated since 2013, so they are not a random "
                     "sample of the housing stock. A certificate rates the dwelling as it is; HE0 is met by a project.",
           **s}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("certificates", "dwellings", "valid_energy", "join", "he0")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    {"fetch": fetch, "report": report}[sys.argv[1] if len(sys.argv) > 1 else "report"]()
