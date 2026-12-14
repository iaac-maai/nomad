"""NOMAD - SUSTAINABILITY v1.2: daylight (VSC v2) + energy with the ground-floor ratio (ENERGY v1.2) + CO2, per shop.

Light fields come from sustainability.json (v1); the funnel answer, HE0 scope and match level
from energy.json (the site's funnel); energy from 9_energy/output/energy_ground.json, CO2 from co2.json. Writes output/sustainability.json (v1 is not changed).
Run from the repo root:  python "Bars's files/10_sustainability/code/build_sustainability_v12.py"
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
S = ROOT / "Bars's files" / "10_sustainability" / "output"
E = ROOT / "Bars's files" / "9_energy" / "output"
LIGHT = {"good": "Good daylight", "borderline": "Borderline daylight",
         "daylight risk": "Daylight risk (check with Radiance)", "not checked": "Daylight not checked"}
BANDS = ["< 30 %", "30-60 %", "> 60 %", "no HE0 limit or no comparables"]


def r5(x):
    return int(5 * round(x / 5))


def sentence(cls, sun, scope, cut, co2):
    s = LIGHT.get(cls, "Daylight not checked")
    if sun is not None and cls != "not checked":
        s += f", about {sun:.1f} h winter sun a day"
    if scope == "outside":
        s += "; no change-of-use energy limit applies (useful area 50 m² or less)"
    elif cut is None or cut[1] is None:
        s += "; no comparable homes for an energy estimate"
    elif cut[1] == 0:
        s += "; likely meets the change-of-use energy limit"
    else:
        lo, hi = r5(cut[0] if cut[0] is not None else cut[1]), r5(cut[2] if cut[2] is not None else cut[1])
        s += f"; needs about a {lo}–{hi} % energy cut to meet the change-of-use limit" if lo != hi \
            else f"; needs about a {lo} % energy cut to meet the change-of-use limit"
    if co2:
        s += f"; today about {co2:.0f} kg CO₂ per m² a year"
    return s + "."


def main():
    v1 = json.load(open(S / "sustainability.json", encoding="utf-8"))
    eg = json.load(open(E / "energy_ground.json", encoding="utf-8"))
    en = json.load(open(E / "energy.json", encoding="utf-8"))
    co = json.load(open(E / "co2.json", encoding="utf-8"))
    print("v1 cols:", v1["cols"])
    ie = {c: i for i, c in enumerate(en["cols"])}

    cols = ["key", "district", "barri", "funnel", "vsc", "vsc_class", "bearing", "winter_sun_h_day", "n_facades",
            "gf_factor", "p25", "p50", "p75", "he0_scope", "cut_p25", "cut_p50", "cut_p75", "cut_band", "level",
            "co2_p25", "co2_p50", "co2_p75", "glass", "summary"]
    shops, seen = {}, set()
    tot = {"all": defaultdict(Counter), "candidates": defaultdict(Counter)}
    for k, r in v1["shops"].items():
        light = list(r[:9])                               # key, district, barri, funnel, vsc, class, bearing, sun, facades
        fu = en["shops"][k][ie["funnel"]]
        light[3] = "not modelled" if fu.startswith("likely candidate") else fu   # the estimate is not a funnel answer
        g = eg["shops"].get(k)                            # gf_factor, p25, p50, p75, cut x3, band
        e = en["shops"][k]
        c = co["shops"].get(k)
        # CO2 with the same ground-floor ratio as the energy
        co2 = [round(x * g[0], 1) if (x is not None and g) else None for x in c] if c else [None] * 3
        energy = g[:4] if g else [None] * 4
        cut = g[4:7] if g else [None] * 3
        band = g[7] if g else "no HE0 limit or no comparables"
        scope = e[ie["he0_scope"]]
        if scope == "outside":
            cut, band = [None] * 3, "no HE0 limit or no comparables"
        text = sentence(light[5], light[7], scope, cut, co2[1])
        shops[k] = light + energy + [scope] + cut + [band, e[ie["level"]]] + co2 + [None, text]
        if light[0] in seen:
            continue
        seen.add(light[0])
        for grp in ("all", "candidates"):
            if grp == "all" or light[3] == "candidate":
                tot[grp][light[5]][band] += 1

    start = sum(n for b, n in tot["candidates"]["good"].items() if b in ("< 30 %", "30-60 %"))
    out = {"about": "SUSTAINABILITY v1.2: daylight (VSC v2), energy with the ground-floor ratio (ENERGY v1.2) and CO2 "
                    "for each empty shop. Estimates for screening, not certificates. Glass: pending Radiance.",
           "cols": cols,
           "totals": {grp: {cls: dict(cnt) for cls, cnt in d.items()} for grp, d in tot.items()},
           "start_here_candidates_good_light_cut_le_60": start, "shops": shops}
    json.dump(out, open(S / "sustainability.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    for grp in ("all", "candidates"):
        print(f"\n{grp}: light class x energy cut band")
        print(f"  {'':22s}" + "".join(f"{b[:12]:>14s}" for b in BANDS))
        for cls in ("good", "borderline", "daylight risk", "not checked"):
            print(f"  {cls:22s}" + "".join(f"{tot[grp][cls][b]:>14,}" for b in BANDS))
    print(f"\nstart here (candidates, good daylight, cut <= 60 %): {start}")
    for k in list(shops)[:3]:
        print(" -", shops[k][-1])
    print("written: Bars's files/10_sustainability/output/sustainability.json")


if __name__ == "__main__":
    main()