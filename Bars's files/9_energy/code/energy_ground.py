"""NOMAD - ENERGY v1.2: energy v1.1 corrected for the ground floor.

Each shop's p25/median/p75 (kWh/m2.yr) x the ground-floor ratio of its age band (ground-floor homes vs the upper
floors of the same building, ICAEN; output/ground_floor.json). The cut needed to reach the HE0 limit and its band are
recomputed. energy.json is not changed; output: energy_ground.json.
Run from the repo root:  python "Bars's files/9_energy/code/energy_ground.py"
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy" / "output"


def band(c):
    if c is None:
        return "no HE0 limit or no comparables"
    return "< 30 %" if c < 30 else ("30-60 %" if c <= 60 else "> 60 %")


def main():
    en = json.load(open(E / "energy.json", encoding="utf-8"))
    gf = json.load(open(E / "ground_floor.json", encoding="utf-8"))
    cols = en["cols"]
    ix = {c: i for i, c in enumerate(cols)}
    city = gf["ratio_primary_energy"]["median"]
    factor = {b: v["ratio_pe_median"] for b, v in gf["by_age_band"].items()}

    shops, seen = {}, set()
    count = {"all": Counter(), "candidates": Counter()}
    old = {"all": Counter(), "candidates": Counter()}
    for k, r in en["shops"].items():
        f = factor.get(r[ix["age_band"]], city)
        q = [r[ix[c]] for c in ("p25", "p50", "p75")]
        if q[1] is None:
            shops[k] = None
            continue
        qg = [round(v * f, 2) if v is not None else None for v in q]
        lim, had_cut = r[ix["limit"]], r[ix["cut_p50"]] is not None
        cut = [round(max(0.0, (v - lim) / v * 100), 1) if (had_cut and v) else None for v in qg]
        shops[k] = [round(f, 3)] + qg + cut + [band(cut[1])]
        if r[ix["key"]] in seen:                       # exact duplicates of the census count once
            continue
        seen.add(r[ix["key"]])
        for g in ("all", "candidates"):
            if g == "all" or r[ix["funnel"]] == "candidate":
                count[g][band(cut[1])] += 1
                old[g][r[ix["cut_band"]] or "no HE0 limit or no comparables"] += 1

    totals = {}
    for name, s in en["summary"].items():
        if isinstance(s, dict) and "energy_today" in s:
            lo, hi = s["energy_today"]["MWh_per_year"]
            totals[name] = [round(lo * city), round(hi * city)]

    out = {"about": "ENERGY v1.2: energy v1.1 x the ground-floor ratio of the shop's age band (ICAEN, same-building pairs). "
                    "An estimate from neighbouring homes, not a certificate.",
           "ground_floor_ratio_city": city, "ground_floor_ratio_by_age_band": factor,
           "cols": ["gf_factor", "p25", "p50", "p75", "cut_p25", "cut_p50", "cut_p75", "cut_band"],
           "bands": {g: dict(count[g]) for g in count}, "bands_v11": {g: dict(old[g]) for g in old},
           "MWh_per_year": totals, "shops": shops}
    json.dump(out, open(E / "energy_ground.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    order = ["< 30 %", "30-60 %", "> 60 %", "no HE0 limit or no comparables"]
    for g in ("all", "candidates"):
        print(f"\n{g}: cut band   v1.1 -> v1.2 (ground floor)")
        for b in order:
            print(f"  {b:32s} {old[g][b]:6,} -> {count[g][b]:6,}")
    print("\nMWh/yr (v1.1 x city ratio):")
    for n in ("all", "candidates"):
        if n in totals:
            print(f"  {n}: {totals[n][0]:,}-{totals[n][1]:,}")
    print("written: Bars's files/9_energy/output/energy_ground.json")


if __name__ == "__main__":
    main()