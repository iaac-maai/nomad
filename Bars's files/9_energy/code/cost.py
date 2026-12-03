"""NOMAD conversion cost ranges (shop -> home).

Reads built m2 totals from output/energy.json (summary, energy_today)
and applies cost per m2 from official and market sources.
Writes output/cost.json. Totals only: no per-shop m2 is written.

Run:  python "Bars's files\\9_energy\\code\\cost.py"
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output"
ENERGY = OUT / "energy.json"
COST = OUT / "cost.json"
ACCESSED = "2026-12-03"

# --- Sources -------------------------------------------------------------
ICIO_GROUP_VI = 1125.86  # EUR/m2, BCN ICIO 2026, Group VI (homes < 90 m2)
SCENARIOS = {
    "official": {
        "eur_m2": [round(ICIO_GROUP_VI * 0.4 * 1.19), round(ICIO_GROUP_VI * 0.5 * 1.19)],
        "source": ("Ajuntament de Barcelona, Ordenanca fiscal ICIO 2026, Group VI 1,125.86 EUR/m2 "
                   "x 0.4 (interior reform) to x 0.5 (partial reform), x 1.19 for contractor "
                   "overheads (13 %) and profit (6 %), RGLCAP art. 131. Excl. VAT and fees."),
    },
    
    "market": {
        "eur_m2": [600, 800],
        "source": ("OCU 2026, full reform in Barcelona (installations, "
                   "bathroom, kitchen, partitions, finishes), excl. VAT."),
    },
}
HOME_M2 = 50
EXTRAS = {  # per home, EUR
    "change_of_use_fee": [1200, 1500],
    "architect": [4000, 10000],
    "icio_share_of_works": [0.02, 0.04],
}
REFERENCE = {
    "new_build_eur_m2": 1058,
    "source": "Agencia Tributaria de Catalunya 2026, average new multi-family build",
}


def built_m2_groups(data):
    """Find every energy_today block and return {group: built_m2}."""
    out = {}

    def walk(obj, parent=None):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, dict) and isinstance(v.get("built_m2"), (int, float)):
                    label = parent if k == "energy_today" else k
                    out[label] = float(v["built_m2"])
                else:
                    walk(v, k)
        elif isinstance(obj, list):
            for v in obj:
                walk(v, parent)

    walk(data)
    return out


def meur(x):
    return round(x / 1e6, 1)


def main():
    data = json.loads(ENERGY.read_text(encoding="utf-8"))
    groups = built_m2_groups(data)
    if "all" not in groups:
        sys.exit(f"energy_today/built_m2 not found. Groups seen: {list(groups)[:10]}")

    totals = {}
    for g, m2 in sorted(groups.items()):
        row = {"built_m2": round(m2)}
        for name, s in SCENARIOS.items():
            lo, hi = s["eur_m2"]
            row[f"works_MEUR_{name}"] = [meur(m2 * lo), meur(m2 * hi)]
        totals[g] = row

    lo = HOME_M2 * min(s["eur_m2"][0] for s in SCENARIOS.values())
    hi = HOME_M2 * max(s["eur_m2"][1] for s in SCENARIOS.values())
    f, a, i = EXTRAS["change_of_use_fee"], EXTRAS["architect"], EXTRAS["icio_share_of_works"]
    home = {
        "home_m2": HOME_M2,
        "works_EUR": [lo, hi],
        "icio_EUR": [round(lo * i[0]), round(hi * i[1])],
        "change_of_use_fee_EUR": f,
        "architect_EUR": a,
        "total_EUR": [round(lo + lo * i[0] + f[0] + a[0]),
                      round(hi + hi * i[1] + f[1] + a[1])],
        "note": "Market works exclude VAT. Official works are a lower bound.",
    }

    result = {
        "accessed": ACCESSED,
        "method": "built m2 (Catastro, NOMAD estimate) x EUR/m2 per scenario",
        "scenarios": SCENARIOS,
        "extras_per_home": EXTRAS,
        "reference_upper": REFERENCE,
        "not_added": ("Deep energy retrofit (200-450 EUR/m2, market guides) is "
                      "not added: insulation and windows are inside the "
                      "conversion budget."),
        "per_home": home,
        "totals": totals,
        "source_note": ("NOMAD's estimate from Direccion General del Catastro "
                        f"data, accessed {ACCESSED}"),
    }
    COST.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    a_ = totals["all"]
    print(f"All shops: {a_['built_m2']:,} m2 (check: about 862,100)")
    for g in ("all", "candidates"):
        if g in totals:
            t = totals[g]
            print(f"{g:12s} official {t['works_MEUR_official']} MEUR | "
                  f"market {t['works_MEUR_market']} MEUR")
    print(f"One {HOME_M2} m2 home: {home['total_EUR'][0]:,}-{home['total_EUR'][1]:,} EUR")
    print(f"Wrote {COST}")


if __name__ == "__main__":
    main()