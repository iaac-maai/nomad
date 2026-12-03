"""NOMAD - homes that were probably shops before: ground-floor dwellings in buildings older than 1980 whose certificate
uses a CTE construction rule (2006, 2013, 2019), i.e. the home was rebuilt to the current code. How good are these
real conversions, against the HE0 change-of-use limit (65 kWh/m2.yr, zone C; HE0 limits for a change of use exist
since CTE 2019)? ICAEN certificates, latest per dwelling.

fetch:  Barcelona individual dwellings with floor, reason, procedure and rule -> input/icaen/icaen_bcn_conv.csv
        (git-ignored)
report: reasons/procedures of ground-floor homes in old buildings, energy of the likely conversions vs the other
        ground-floor homes, by CTE rule -> output/converted.json
Run from the repo root:
  python "Bars's files/9_energy/code/converted.py" fetch
  python "Bars's files/9_energy/code/converted.py" report
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

from ground_floor import floor          # same folder: 'BJ' -> 0, '2n' -> 2 ...

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy"
RAW = E / "input" / "icaen" / "icaen_bcn_conv.csv"
URL = "https://analisi.transparenciacatalunya.cat/resource/j6ii-t3w2.json"
FIELDS = ["referencia_cadastral", "pis", "any_construccio", "energia_prim_ria_no_renovable", "consum_d_energia_final",
          "qualificaci_de_consum_d", "motiu_de_la_certificacio", "tipus_tramit", "normativa_construcci",
          "metres_cadastre", "valor_aillaments", "valor_finestres", "data_entrada"]
LIMIT = 65


def fetch():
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


def stats(g):
    pe = g.energia_prim_ria_no_renovable.dropna()
    return {"n": int(len(pe)), "pe_median": round(float(pe.median()), 1),
            "pe_p25": round(float(pe.quantile(.25)), 1), "pe_p75": round(float(pe.quantile(.75)), 1),
            "share_le_65": round(float((pe <= LIMIT).mean()), 3),
            "classes": g.qualificaci_de_consum_d.value_counts(normalize=True).round(3).to_dict()}


def report():
    d = pd.read_csv(RAW, low_memory=False)
    d = d.sort_values("data_entrada").drop_duplicates("referencia_cadastral", keep="last")
    for c in ("any_construccio", "energia_prim_ria_no_renovable"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["fl"] = d.pis.map(floor)
    old_ground = d[(d.fl == 0) & (d.any_construccio < 1980)]
    print(f"dwellings {len(d):,}; ground floor in buildings before 1980: {len(old_ground):,}\n")
    print("reason x procedure (ground floor, building before 1980):")
    print(pd.crosstab(old_ground.motiu_de_la_certificacio.fillna("-"), old_ground.tipus_tramit.fillna("-")).to_string())
    print("\nconstruction rule:", old_ground.normativa_construcci.value_counts().head(8).to_dict())

    cte = old_ground[old_ground.normativa_construcci.astype(str).str.contains("CTE", na=False)]
    rest = old_ground[~old_ground.index.isin(cte.index)]
    out = {"about": "Ground-floor dwellings in buildings older than 1980 (ICAEN, latest certificate per dwelling). "
                    "'Rebuilt to CTE' = certificate under a CTE rule: likely conversions or full rebuilds, not certain. "
                    f"Limit: HE0 change of use, {LIMIT} kWh/m2.yr non-renewable primary energy (zone C), since CTE 2019.",
           "rebuilt to CTE (likely conversions)": stats(cte), "other ground-floor homes": stats(rest),
           "by_cte_rule": {rule: stats(g) for rule, g in cte.groupby("normativa_construcci")}}
    json.dump(out, open(E / "output" / "converted.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    for name in ("rebuilt to CTE (likely conversions)", "other ground-floor homes"):
        s = out[name]
        print(f"\n{name}: n={s['n']:,}, median {s['pe_median']:.0f} (p25 {s['pe_p25']:.0f}, p75 {s['pe_p75']:.0f}), "
              f"share <= {LIMIT}: {s['share_le_65']:.1%}")
    print("\nby CTE rule:")
    for rule, s in out["by_cte_rule"].items():
        print(f"  {rule}: n={s['n']}, median {s['pe_median']:.0f}, share <= {LIMIT}: {s['share_le_65']:.1%}")
    print("\nwritten: Bars's files/9_energy/output/converted.json")


if __name__ == "__main__":
    {"fetch": fetch, "report": report}[sys.argv[1]]()