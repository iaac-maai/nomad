"""NOMAD - CO2 for each empty shop, from the energy v1.1 range and the CO2/energy ratio of real ICAEN certificates.

For every age band, ratio = median of (emissions_de_co2 / energia_prim_ria_no_renovable) over Barcelona homes
(latest certificate per dwelling). A shop's CO2 range = its energy range (p25/median/p75, kWh/m2.yr) x the ratio of
its age band (kg CO2 per kWh). City totals: MWh/yr from energy.json x the city ratio -> tonnes CO2/yr.
An estimate from neighbouring homes, not a certificate of the shop.
Run from the repo root:  python "Bars's files/9_energy/code/co2.py"
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy"
ICAEN = E / "input" / "icaen" / "icaen_bcn_residential.csv"
ENERGY = E / "output" / "energy.json"
OUT = E / "output" / "co2.json"


def load_icaen():
    d = pd.read_csv(ICAEN, low_memory=False,
                    usecols=["referencia_cadastral", "any_construccio", "energia_prim_ria_no_renovable",
                             "emissions_de_co2", "data_entrada"])
    d = d.sort_values("data_entrada").drop_duplicates("referencia_cadastral", keep="last")   # one per dwelling
    d = d[(d.energia_prim_ria_no_renovable > 0) & (d.emissions_de_co2 > 0)].copy()
    d["ratio"] = d.emissions_de_co2 / d.energia_prim_ria_no_renovable                    # kg CO2 per kWh
    return d


def year_range(band):
    """'1960-1979' -> (1960, 1979); 'before 1960' -> (0, 1959); '2014 and later' -> (2014, 9999)"""
    ys = [int(y) for y in re.findall(r"\d{4}", str(band))]
    s = str(band).lower()
    if len(ys) >= 2:
        return ys[0], ys[1]
    if len(ys) == 1 and any(w in s for w in ("before", "<", "pre")):
        return 0, ys[0] - 1
    if len(ys) == 1:
        return ys[0], 9999
    return None


def col(cols, *words):
    for i, c in enumerate(cols):
        if any(w in c.lower() for w in words):
            return i
    raise SystemExit(f"no column with {words} in energy.json cols: {cols}")


def main():
    d = load_icaen()
    city_ratio = float(d.ratio.median())
    en = json.load(open(ENERGY, encoding="utf-8"))
    cols = en["cols"]
    print("energy.json cols:", cols)
    i_age = col(cols, "age")
    i25, i50, i75 = col(cols, "p25"), col(cols, "p50", "median"), col(cols, "p75")
    print(f"using: age={cols[i_age]}, p25={cols[i25]}, median={cols[i50]}, p75={cols[i75]}")

    ratios, shops, missing = {}, {}, 0
    for k, row in en["shops"].items():
        band, q = row[i_age], [row[i25], row[i50], row[i75]]
        if q[1] is None:
            shops[k] = None; missing += 1; continue
        if band not in ratios:
            yr = year_range(band)
            sub = d[d.any_construccio.between(*yr)] if yr else d
            ratios[band] = (float(sub.ratio.median()) if len(sub) >= 20 else city_ratio, int(len(sub)))
        r = ratios[band][0]
        shops[k] = [round(v * r, 1) if v is not None else None for v in q]

    totals = {}
    for name, s in en["summary"].items():
        if isinstance(s, dict) and "energy_today" in s:
            lo, hi = s["energy_today"]["MWh_per_year"]
            totals[name] = {"MWh_per_year": [lo, hi], "t_CO2_per_year": [round(lo * city_ratio), round(hi * city_ratio)]}

    out = {"about": "CO2 per shop = energy v1.1 range x the median CO2/energy ratio of ICAEN homes of the same age band. "
                    "kg CO2/m2.yr. An estimate from neighbouring homes, not a certificate.",
           "city_ratio_kg_per_kWh": round(city_ratio, 4),
           "ratio_by_age_band": {b: {"kg_per_kWh": round(r, 4), "n": n} for b, (r, n) in ratios.items()},
           "totals": totals, "cols": ["co2_p25", "co2_median", "co2_p75"], "shops": shops}
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    print(f"\nICAEN dwellings used: {len(d):,}   city ratio: {city_ratio:.4f} kg CO2/kWh")
    for b, (r, n) in sorted(ratios.items(), key=lambda x: str(x[0])):
        print(f"  {str(b):20s} {r:.4f} kg/kWh  (n={n:,})")
    meds = [v[1] for v in shops.values() if v]
    print(f"shops with CO2: {len(meds):,}, without: {missing}; median shop {pd.Series(meds).median():.1f} kg CO2/m2.yr")
    for name, t in totals.items():
        print(f"  {name}: {t['MWh_per_year'][0]:,.0f}-{t['MWh_per_year'][1]:,.0f} MWh/yr -> "
              f"{t['t_CO2_per_year'][0]:,}-{t['t_CO2_per_year'][1]:,} t CO2/yr")
    print("written:", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()