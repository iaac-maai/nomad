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
  shops   ENERGY v1 -> output/energy.json: for each of the 6,149 empty shops (key shop_idx, as in
          5_daylight/output/daylight_vsc_v2.csv), the non-renewable primary energy of comparable homes. Comparable =
          the first of these with enough certificates (latest per dwelling): a) same building (14-character
          cadastral reference, >= 5), b) same barri + same age band, c) same district + same age band, d) city +
          same age band (>= 20 each). Out: p25 / median / p75, share of class A-B and E-G, the level and n; the HE0
          scope from the shop's CAT area and a label against the limit (65 kWh/m2·year in zone C, 70 in D2); the
          reduction needed to meet it ((q - limit) / q at p25, median, p75) and its band; city and district totals.
          Needs the CAT file (--cat, local only; its areas are used in memory and never written per shop).
No model is trained.  Standard library only.  Run from the repo root:
  python "Bars's files/9_energy/code/icaen.py" fetch
  python "Bars's files/9_energy/code/icaen.py" report
  python "Bars's files/9_energy/code/icaen.py" barris          # Open Data BCN barri boundaries (CC BY 4.0), once
  python "Bars's files/9_energy/code/icaen.py" shops --cat <08900U_....CAT.gz>
"""
import csv
import glob
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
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
        bb = d.get("_bb")
        if bb is None:
            xs = [p[0] for r in d["rings"] for p in r]
            ys = [p[1] for r in d["rings"] for p in r]
            bb = d["_bb"] = (min(xs), max(xs), min(ys), max(ys))
        if not (bb[0] <= x <= bb[1] and bb[2] <= y <= bb[3]):
            continue
        inside = False
        for r in d["rings"]:
            if _inside(x, y, r):
                inside = not inside
        if inside:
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


# ---------- ENERGY v1: comparable homes for each empty shop ----------
ROOT = BARS.parent
BARRIS = STEP / "input" / "barris" / "BarcelonaCiutat_Barris.csv"
BARRIS_URL = ("https://opendata-ajuntament.barcelona.cat/resources/bcn/EstadisticaUnitatsAdministratives/"
              "BarcelonaCiutat_Barris.csv")
ENERGY = STEP / "output" / "energy.json"
FUNNEL = ROOT / "Alvaro's files" / "app" / "data" / "premises.json"   # the live site's funnel (Dec 2026)
FUNNEL_REF = "origin/bars/funnel-vsc"    # her funnel with VSC v2 (PR #29), read from git until that PR is merged
CENSUS = ROOT / "nomad" / "02_Code" / "data" / "barcelona" / "census" / "2024_CensComercial_BCN.csv"
MIN_N = 20                     # certificates needed at the barri, district and city levels
MIN_N_BUILDING = 5             # v1.1: the same building needs only 5 (its own homes are the closest match)
LEVELS = ("building", "barri", "district", "city")
RATIOS = (0.75, 0.90)          # useful / built area, our assumption (as energy_cards.py small), not law
D2_LIMIT = 70.0                # Cep,nren,lim, change of use to private residential, zone D (Tabla 3.1.a-HE0)


def norm_barri(name):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def match(groups, shop, min_n=MIN_N, min_building=MIN_N_BUILDING):
    """(level, certificates): the first level with enough certificates (>= min_building for the same building, >= min_n
    for the others); the age-band levels need the building year."""
    b = shop.get("band")
    tries = [("building", groups["building"].get(shop.get("ref14")))]
    if b:
        tries += [("barri", groups["barri"].get((norm_barri(shop.get("barri")), b))),
                  ("district", groups["district"].get((shop.get("district"), b))),
                  ("city", groups["city"].get(b))]
    for level, certs in tries:
        if certs and len(certs) >= (min_building if level == "building" else min_n):
            return level, certs
    return "none", []


def shop_stats(certs):
    ep = [c["ep"] for c in certs]
    q = quantiles(ep, (0.25, 0.50, 0.75))
    n = len(certs)
    return {**q, "share_ab": round(sum(c["cls"] in ("A", "B") for c in certs) / n, 3),
            "share_efg": round(sum(c["cls"] in ("E", "F", "G") for c in certs) / n, 3)}


def he0_scope(ground_lo, total_hi, ratios=RATIOS):
    """HE 0 applies to a change of use only above 50 m2 of useful area (card CTE-HE0-change-of-use-01). From the CAT
    built areas: outside = even the largest candidate, basement included, is <= 50 m2 built (useful < built);
    applies = ground-floor built x 0.75 > 50; uncertain = in between; unknown = no CAT area."""
    if ground_lo is None:
        return "unknown"
    if total_hi is not None and total_hi <= 50:
        return "outside"
    return "applies" if ground_lo * min(ratios) > 50 else "uncertain"


def he0_label(scope, median, limit):
    if scope == "outside":
        return "no HE0 limit (useful area <= 50 m2)"
    if median is None:
        return "no comparables"
    if median <= limit:
        return "likely meets"
    return "needs deep retrofit" if median > 2 * limit else "needs improvement"


def reduction(scope, q, limit):
    """Reduction needed to meet the HE0 limit, % of today's energy: (q - limit) / q; 0 if already at or below; None
    without an HE0 limit (useful area <= 50 m2) or without comparables."""
    if scope == "outside" or q is None:
        return None
    return round(max(0.0, (q - limit) / q * 100), 1) if q > 0 else 0.0


def reduction_band(r):
    if r is None:
        return None
    return "< 30 %" if r < 30 else "30-60 %" if r <= 60 else "> 60 %"


def building_years(years, cons):
    """Building year per parcel: the record-13 year of the construction unit with the most housing (record-14 use V)
    area, else of the unit with the most area."""
    area = defaultdict(lambda: [0.0, 0.0])                  # (parcel, unit) -> [housing m2, all m2]
    for parcel, uc, use, m2 in cons:
        a = area[(parcel, uc)]
        a[0] += m2 if use.upper().startswith("V") else 0
        a[1] += m2
    best = {}
    for (parcel, uc), (h, a) in area.items():
        if (parcel, uc) in years and (parcel not in best or (h, a) > best[parcel][0]):
            best[parcel] = ((h, a), years[(parcel, uc)])
    return {p: y for p, (_, y) in best.items()}


def cat_years(cat):
    """Record 13 (unidad constructiva): parcel (31,14), unit (45,4), year of construction (296,4).
    Record 14 (construction): parcel (31,14), unit (55,4), use (71,3), area (84,7). Kept in memory only."""
    import gzip
    years, cons = {}, []
    op = gzip.open if str(cat).lower().endswith(".gz") else open
    with op(cat, "rt", encoding="latin-1", newline="") as fh:
        for line in fh:
            t = line[:2]
            if t == "13":
                y = line[295:299]
                if y.isdigit() and 1700 <= int(y) <= 2026:
                    years[(line[30:44], line[44:48])] = int(y)
            elif t == "14" and line[83:90].strip().isdigit():
                cons.append((line[30:44], line[54:58], line[70:73].strip(), float(line[83:90])))
    return building_years(years, cons)


def barris_fetch():
    BARRIS.parent.mkdir(parents=True, exist_ok=True)
    BARRIS.write_bytes(_get(BARRIS_URL))


def load_barris():
    csv.field_size_limit(10 ** 9)
    return [{"name": norm_barri(r["nom_barri"]), "district": r["nom_districte"],
             "rings": [[[float(a) for a in pt.split()] for pt in ring.split(",")]
                       for ring in re.findall(r"\(([^()]+)\)", r["geometria_etrs89"])]}
            for r in csv.DictReader(open(BARRIS, encoding="utf-8-sig"))]


def funnel_answers(vsc=None):
    """The live site's funnel answer per premises row (same order as shop_idx). 'not modelled' rows with
    estimated homes (hest > 0) become 'likely candidate (estimated shape)', as on the site."""
    p = json.load(open(FUNNEL, encoding="utf-8"))
    c = p["cols"]
    i, h, rf = c.index("ans"), c.index("hest"), c.index("ref")
    out = []
    for r in p["rows"]:
        a = r[i]
        if a == "not modelled" and (r[h] or 0) > 0:
            a = "likely candidate (estimated shape)"
        out.append(a)
    if vsc is not None:
        bad = sum(1 for r, v in zip(p["rows"], vsc) if str(r[rf]) != str(v["ref"]))
        print(f"funnel rows: {len(out)}, ref mismatches with VSC v2: {bad}")
    print("funnel:", dict(Counter(out)))
    return out, str(FUNNEL.relative_to(ROOT))


def certificate_groups(rows, districts, barris):
    g = {"building": defaultdict(list), "barri": defaultdict(list), "district": defaultdict(list), "city": defaultdict(list)}
    for r in latest_per_dwelling(rows):
        ep = _num(r.get("energia_prim_ria_no_renovable"))
        if ep is None or not 0 < ep < 5000:
            continue
        c = {"ep": ep, "cls": r.get("qualificaci_de_consum_d") or "?"}
        k = ref14(r.get("referencia_cadastral"))
        if k:
            g["building"][k].append(c)
        band = age_band(r.get("any_construccio"))
        if not band:
            continue
        x, y = _num(r.get("utm_x")), _num(r.get("utm_y"))
        g["city"][band].append(c)
        if x and y:
            d = district_of(x, y, districts)
            b = district_of(x, y, barris)
            if d:
                g["district"][(d, band)].append(c)
            if b:
                g["barri"][(b, band)].append(c)
    return g


def _range(items, ratios=RATIOS):
    """Total MWh/year as a range: sum of p25 x useful_lo and p75 x useful_hi, useful = built x ratios."""
    lo = sum(s["p25"] * a * min(ratios) for s, a in items) / 1000
    hi = sum(s["p75"] * a * max(ratios) for s, a in items) / 1000
    return {"shops": len(items), "built_m2": round(sum(a for _, a in items), -2),
            "MWh_per_year": [round(lo, -1), round(hi, -1)]}


def shops(cat, census=CENSUS):
    sys.path.insert(0, str(BARS / "4_laws_and_rules" / "code"))
    import energy_cards
    vsc = list(csv.DictReader(open(SHOPS, encoding="utf-8")))
    ans, ans_src = funnel_answers(vsc)
    assert len(ans) == len(vsc), "the funnel and VSC v2 must have the same 6,149 rows"
    districts = json.load(open(DISTRICTS, encoding="utf-8"))["districts"]
    barris = load_barris()
    g = certificate_groups(list(csv.DictReader(open(RAW, encoding="utf-8"))), districts,
                           [{"name": b["name"], "rings": b["rings"]} for b in barris])
    years = cat_years(cat)
    areas = energy_cards.cat_areas(cat, census)                 # {ref|x|y: (ground_lo, total_hi, method)}, memory only
    cols = ["key", "district", "barri", "ref", "age_band", "year_source", "bearing", "vsc_class", "funnel", "he0_scope",
            "limit", "level", "n", "p25", "p50", "p75", "share_ab", "share_efg", "label",
            "cut_p25", "cut_p50", "cut_p75", "cut_band"]
    out, tot = {}, defaultdict(list)
    for r, a in zip(vsc, ans):
        k14 = ref14(r["ref"])
        year = years.get(k14) if k14 else None
        shop = {"ref14": k14, "barri": r["barri"], "district": r["district"], "band": age_band(year) if year else None}
        level, certs = match(g, shop)
        st = shop_stats(certs) if certs else {}
        lo, hi, _ = areas.get(r["key"], (None, None, None))
        scope = he0_scope(lo, hi)
        limit = D2_LIMIT if r["climate_zone"] == "D2" else HE0_LIMIT
        label = he0_label(scope, st.get("p50"), limit)
        cuts = [reduction(scope, st.get(q), limit) for q in ("p25", "p50", "p75")]
        band = reduction_band(cuts[1])
        out[r["shop_idx"]] = [r["key"], r["district"], r["barri"], r["ref"], shop["band"],
                              "CAT record 13" if year else None, _num(r["bearing_best"]), r["status"], a, scope, limit,
                              level, len(certs), st.get("p25"), st.get("p50"), st.get("p75"), st.get("share_ab"),
                              st.get("share_efg"), label] + cuts + [band]
        if r.get("duplicate_of"):
            continue                                            # 77 exact copies: counted once in the totals
        likely = ("likely_candidates", f"likely_candidates:{r['district']}") if a == "likely candidate (estimated shape)" else ()
        for grp in ("all", f"district:{r['district']}") + (("candidates", f"candidates:{r['district']}") if a == "candidate" else ()) + likely:
            tot[grp].append((st, lo, label, scope, level, band))
    summary = {}
    for grp, items in sorted(tot.items()):
        with_area = [(s, lo) for s, lo, _, _, _, _ in items if s and lo]
        summary[grp] = {"premises": len(items),
                        "labels": dict(sorted(Counter(lb for _, _, lb, _, _, _ in items).items())),
                        "he0_scope": dict(sorted(Counter(sc for _, _, _, sc, _, _ in items).items())),
                        "levels": dict(sorted(Counter(lv for _, _, _, _, lv, _ in items).items())),
                        "cut_bands": {b: sum(1 for *_, bd in items if bd == b) for b in ("< 30 %", "30-60 %", "> 60 %")}
                                     | {"no HE0 limit or no comparables": sum(1 for *_, bd in items if bd is None)},
                        "energy_today": _range(with_area)}
    meta = json.load(open(META, encoding="utf-8"))
    res = {"about": "ENERGY v1.1: for each empty shop, the non-renewable primary energy of comparable existing homes (ICAEN "
                    "certificates), against the HE0 limit for a change of use. An estimate from neighbouring certificates, "
                    "not a certificate of this shop. Built by Bars's files/9_energy/code/icaen.py shops.",
           "sources": {"icaen": f"Generalitat de Catalunya. Departament de Territori, Habitatge i Transició Ecològica. "
                                f"Institut Català d'Energia (ICAEN), {DATASET}, last update {meta['rows_updated']}",
                       "barris": "Ajuntament de Barcelona, Open Data BCN: Unitats administratives (BarcelonaCiutat_Barris.csv), CC BY 4.0",
                       "building_year_and_area": "Dirección General del Catastro, CAT file of 14 Aug 2026 (record 13 year, "
                                                 "record 14 areas via annex4_grup.py), accessed 11 Nov 2026; only the age band "
                                                 "and counts are published",
                       "funnel": ans_src, "vsc": str(SHOPS.relative_to(ROOT))},
           "rule": {"min_certificates": MIN_N, "min_certificates_same_building": MIN_N_BUILDING, "levels": list(LEVELS), "limit_C": HE0_LIMIT, "limit_D2": D2_LIMIT,
                    "likely meets": "median <= limit", "needs improvement": "limit < median <= 2 x limit",
                    "needs deep retrofit": "median > 2 x limit",
                    "he0_scope": "outside if the CAT built area (largest candidate, basement included) <= 50 m2; applies "
                                 "if ground-floor built x 0.75 > 50 m2; else uncertain; unknown without a CAT area",
                    "reduction": "cut_pXX = (pXX - limit) / pXX in % of today's energy, 0 if already at or below, "
                                 "null without an HE0 limit or without comparables; cut_band from the median: "
                                 "< 30 %, 30-60 %, > 60 %",
                    "useful_over_built": list(RATIOS), "units": "kWh/m2·year, non-renewable primary energy"},
           "summary": summary, "cols": cols, "shops": out}
    json.dump(res, open(ENERGY, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(json.dumps({k: summary[k] for k in ("all", "candidates")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "shops":
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd")
        ap.add_argument("--cat", required=True, help="the Barcelona urban CAT file (local, never committed)")
        ap.add_argument("--census", default=str(CENSUS), help="Open Data BCN census 2024 CSV (local)")
        a = ap.parse_args()
        shops(a.cat, a.census)
    else:
        {"fetch": fetch, "report": report, "barris": barris_fetch}[cmd]()
