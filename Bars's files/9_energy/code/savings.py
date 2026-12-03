"""Avoided energy and CO2 if the shops are converted to homes that meet the rules.

Compared with a typical existing home like its neighbours (ENERGY v1.2, energy_ground.json),
standard and metered use. NOT a saving on today's use: an empty shop uses no energy.
After conversion, two real references, in kWh/m2.yr non-renewable primary energy:
  - legal_limit: 65 (CTE DB-HE HE0, change of use, zone C)
  - real_conversions: median of ground-floor homes rebuilt to CTE 2019 in old buildings (converted.json)
Avoided = existing-stock energy - after x useful area (built x 0.75 for the low end, x 0.90 for
the high end, the same factors as "energy today"). Totals only; no per-shop m2.
Writes output/savings.json.
"""
import json
from pathlib import Path

from cost import built_m2_groups

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output"


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def main():
    ground = load("energy_ground.json")
    conv = load("converted.json")
    co2 = load("co2.json")
    areas = built_m2_groups(load("energy.json"))

    ratio = float(co2["city_ratio_kg_per_kWh"])  # kg CO2 per kWh primary non-renewable
    after = {
        "legal_limit": {"kWh_m2": 65.0,
                        "source": "CTE DB-HE HE0, change of use, zone C (card CTE-HE0-change-of-use-01)"},
        "real_conversions": {"kWh_m2": float(conv["by_cte_rule"]["CTE 2019"]["pe_median"]),
                             "n": conv["by_cte_rule"]["CTE 2019"]["n"],
                             "source": "ICAEN, ground-floor homes in pre-1980 buildings certified under CTE 2019 (converted.json)"},
    }

    totals = {}
    for g, today in ground["MWh_per_year"].items():
        if g not in areas:
            continue
        a = areas[g]
        met = ground["MWh_per_year_metered_use"].get(g)
        row = {"built_m2": round(a), "today_MWh": today, "today_MWh_metered": met}
        for name, s in after.items():
            lo_after = s["kWh_m2"] * a * 0.75 / 1000
            hi_after = s["kWh_m2"] * a * 0.90 / 1000
            save = [round(today[0] - lo_after), round(today[1] - hi_after)]
            row[f"{name}_after_MWh"] = [round(lo_after), round(hi_after)]
            row[f"{name}_saving_MWh"] = save
            row[f"{name}_saving_tCO2"] = [round(x * ratio) for x in save]
            if met:
                save_m = [round(met[0] - lo_after), round(met[1] - hi_after)]
                row[f"{name}_saving_MWh_vs_metered"] = save_m
                row[f"{name}_saving_tCO2_vs_metered"] = [round(x * ratio) for x in save_m]
        totals[g] = row

    result = {
        "about": ("Avoided energy and CO2: a shop converted to a home that meets the rules, compared with a typical "
                  "existing home like its neighbours. Not a saving on today's use: an empty shop uses no energy. "
                  "Primary non-renewable energy, MWh/yr; standard use (certificates) and metered use (x 0.46). Ranges."),
        "after_scenarios": after,
        "co2_ratio_kg_per_kWh": ratio,
        "limits": ("CO2 uses today's fuel mix; an all-electric conversion would avoid more CO2. "
                   "The metered comparison shows that much of today's certificate energy is not really used "
                   "(prebound effect), so real savings are smaller and part of the gain is comfort."),
        "totals": totals,
    }
    (OUT / "savings.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    for g in ("all", "candidates"):
        r = totals[g]
        print(f"{g}: existing stock {r['today_MWh']} MWh | metered {r['today_MWh_metered']}")
        for name in after:
            print(f"  {name:17s} avoided {r[f'{name}_saving_MWh']} MWh, {r[f'{name}_saving_tCO2']} t CO2"
                  f" | vs metered {r.get(f'{name}_saving_MWh_vs_metered')} MWh")
    print(f"Wrote {OUT / 'savings.json'} ({len(totals)} groups)")


if __name__ == "__main__":
    main()
