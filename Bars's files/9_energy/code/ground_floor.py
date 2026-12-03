"""NOMAD - do ground-floor homes use more energy than the other floors of the same building? (ICAEN certificates)

fetch: Barcelona individual dwellings with their floor ('pis') -> input/icaen/icaen_bcn_floors.csv (git-ignored)
report: per building (14-character cadastral ref) with a ground-floor home AND an upper-floor home, the ratio
        ground / median of the upper floors, for non-renewable primary energy and heating demand. Median ratio by age band.
Run from the repo root:
  python "Bars's files/9_energy/code/ground_floor.py" fetch
  python "Bars's files/9_energy/code/ground_floor.py" report
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy"
RAW = E / "input" / "icaen" / "icaen_bcn_floors.csv"
OUT = E / "output" / "ground_floor.json"
URL = "https://analisi.transparenciacatalunya.cat/resource/j6ii-t3w2.json"
FIELDS = ["referencia_cadastral", "pis", "any_construccio", "energia_prim_ria_no_renovable",
          "energia_calefacci_demanda", "cost_anual_aproximat_d_energia", "metres_cadastre", "data_entrada"]

GROUND = {"BJ", "BX", "B", "BA", "PB", "BAIX", "BAIXOS", "BAJO", "BAJOS", "BJS", "BXS", "0", "00", "P0", "PBJ", "BJO"}
MEZZ = {"EN", "ENT", "ENTL", "ENTLO", "ENTRESOL", "E", "PR", "PRAL", "PRINCIPAL", "P"}


def fetch():
    RAW.parent.mkdir(parents=True, exist_ok=True)
    rows, off, page = [], 0, 50000
    where = "codi_poblacio='08019' AND us_edifici like 'Habitatge individual%'"
    while True:
        q = urllib.parse.urlencode({"$select": ",".join(FIELDS), "$where": where,
                                    "$limit": page, "$offset": off, "$order": "num_cas"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(f"{URL}?{q}", timeout=120) as r:
                    part = json.load(r)
                break
            except Exception as e:
                print("retry", attempt + 1, e); time.sleep(5)
        else:
            sys.exit("download failed")
        rows += part
        print(f"  {len(rows):,} rows", flush=True)
        if len(part) < page:
            break
        off += page
    pd.DataFrame(rows, columns=FIELDS).to_csv(RAW, index=False)
    print("written", RAW.relative_to(ROOT))


def floor(s):
    """'BJ' -> 0, '2º' -> 2, 'EN'/'PR' -> 0.5 (mezzanine / principal), anything else -> None"""
    t = re.sub(r"[º°ª\.\s-]", "", str(s).upper())
    if t in GROUND:
        return 0
    if t in MEZZ:
        return 0.5
    m = re.fullmatch(r"0?(\d{1,2})(R|N|T|È|E|ER|O|A|ON|ER)?", t)
    return int(m.group(1)) if m else None


def band(y):
    for lo, hi, name in ((0, 1899, "before 1900"), (1900, 1939, "1900-1939"), (1940, 1959, "1940-1959"),
                         (1960, 1979, "1960-1979"), (1980, 2006, "1980-2006"), (2007, 2013, "2007-2013")):
        if lo <= y <= hi:
            return name
    return "2014 and later"


def report():
    d = pd.read_csv(RAW, low_memory=False)
    d = d.sort_values("data_entrada").drop_duplicates("referencia_cadastral", keep="last")   # latest per dwelling
    for c in ("energia_prim_ria_no_renovable", "energia_calefacci_demanda", "any_construccio"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d[d.energia_prim_ria_no_renovable > 0]
    d["fl"] = d.pis.map(floor)
    print(f"dwellings: {len(d):,}; floor read: {d.fl.notna().sum():,}; ground: {(d.fl == 0).sum():,}; "
          f"mezzanine/principal: {(d.fl == 0.5).sum():,}")
    print("most common unread 'pis' values:", d[d.fl.isna()].pis.value_counts().head(15).to_dict())

    d["bld"] = d.referencia_cadastral.astype(str).str[:14]
    d["band"] = d.any_construccio.fillna(0).astype(int).map(band)
    up = d[d.fl >= 1].groupby("bld")[["energia_prim_ria_no_renovable", "energia_calefacci_demanda"]].median()
    g = d[d.fl == 0].join(up, on="bld", rsuffix="_up").dropna(subset=["energia_prim_ria_no_renovable_up"])
    g["r_pe"] = g.energia_prim_ria_no_renovable / g.energia_prim_ria_no_renovable_up
    g["r_heat"] = g.energia_calefacci_demanda / g.energia_calefacci_demanda_up
    g = g.replace([float("inf")], float("nan"))

    res = {"pairs": int(len(g)), "buildings": int(g.bld.nunique()),
           "ratio_primary_energy": {"median": round(g.r_pe.median(), 3), "p25": round(g.r_pe.quantile(.25), 3),
                                    "p75": round(g.r_pe.quantile(.75), 3)},
           "ratio_heating_demand": {"median": round(g.r_heat.median(), 3)}, "by_age_band": {}}
    for b, s in g.groupby("band"):
        res["by_age_band"][b] = {"n": int(len(s)), "ratio_pe_median": round(s.r_pe.median(), 3),
                                 "ratio_heat_median": round(s.r_heat.median(), 3)}
    json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    print("written", OUT.relative_to(ROOT))


if __name__ == "__main__":
    {"fetch": fetch, "report": report}[sys.argv[1]]()