"""SUSTAINABILITY v1.3: add bill, fuel, energy poverty, noise, metered CO2, avoided energy and cost to
output/sustainability.json (built by build_sustainability_v12.py).

Per shop: every column of energy.json (class shares of comparable homes), energy_bill.json, energy_poverty.json, co2.json, fuel_and_renovation.json
and 11_noise/output/noise.json
that sustainability.json does not have yet (joined on the shop index).
Summary (energy_extra): bill, energy poverty, avoided energy and cost totals. Cost and
avoided energy are totals only: per-shop values need per-shop m2, which is not published.

Run v12 first, then:  python "Bars's files\\10_sustainability\\code\\build_sustainability_v13.py"
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUS = HERE.parent / "output" / "sustainability.json"
E = HERE.parent.parent / "9_energy" / "output"
SOURCES = [E / "energy.json", E / "energy_bill.json", E / "energy_poverty.json", E / "co2.json",
           E / "fuel_and_renovation.json", E.parent.parent / "11_noise" / "output" / "noise.json"]


# names that would clash or be unclear in one table get a prefix
PREFIX = {"energy.json": lambda c: "comparables_n" if c == "n" else c,
          "fuel_and_renovation.json": lambda c: f"fuel_{c}" if c in ("level", "n") else c,
          "noise.json": lambda c: f"noise_{c}"}


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def table(d, name):
    if not (isinstance(d.get("cols"), list) and isinstance(d.get("shops"), dict)):
        sys.exit(f"{name}: expected 'cols' + 'shops', found keys {list(d)}. Nothing written.")
    return d["cols"], d["shops"]


def get(row, cols, c):
    if isinstance(row, dict):
        return row.get(c)
    return row[cols.index(c)] if c in cols and row is not None else None


def main():
    s = load(SUS)
    scols, sshops = table(s, SUS.name)
    rows_are_lists = isinstance(next(iter(sshops.values())), list)
    added = []

    for p in SOURCES:
        d = load(p)
        cols, shops = table(d, p.name)
        match = len(set(sshops) & set(shops))
        print(f"{p.name}: {len(shops)} shops, {match} of {len(sshops)} match")
        if match < 0.9 * len(sshops):
            sys.exit(f"{p.name}: too few matches, check the shop index. Nothing written.")
        pre = PREFIX.get(p.name, lambda c: c)
        new = [c for c in cols if pre(c) not in scols]
        for k, row in sshops.items():
            src = shops.get(k)
            vals = [get(src, cols, c) if src is not None else None for c in new]
            if rows_are_lists:
                row.extend(vals)
            else:
                row.update(dict(zip(new, vals)))
        new = [pre(c) for c in new]
        scols.extend(new)
        added += new

    bill, pov, cost = load(E / "energy_bill.json"), load(E / "energy_poverty.json"), load(E / "cost.json")
    sav = load(E / "savings.json")
    s["version"] = "1.3"
    s["about"] = ("SUSTAINABILITY v1.3: daylight (VSC v2), energy with the ground-floor ratio (ENERGY v1.2), CO2, "
                  "yearly bill, heating fuel, energy poverty risk and facade noise for each empty shop; avoided "
                  "energy, real renovation savings and conversion cost totals in energy_extra. Estimates for screening, not certificates. Glass: pending Radiance.")
    s["energy_extra"] = {
        "bill": {"about": bill.get("about"), "prices": bill.get("prices"),
                 "summary": bill.get("summary"), "metered_use_note": bill.get("metered_use_note")},
        "energy_poverty": {"about": pov.get("about"), "income_source": pov.get("income_source"),
                           "summary": pov.get("summary"),
                           "worst_barris_candidates": pov.get("worst_barris_candidates")},
        "avoided_energy": {"about": sav["about"], "after_scenarios": sav["after_scenarios"],
                           "limits": sav["limits"], "totals": sav["totals"]},
        "renovation": load(E / "fuel_and_renovation.json")["renovation"],
        "cost": {k: cost.get(k) for k in ("accessed", "method", "scenarios", "extras_per_home",
                                          "reference_upper", "not_added", "per_home",
                                          "totals", "source_note")},
    }
    SUS.write_text(json.dumps(s, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Added {len(added)} columns: {added}")
    print(f"Total columns: {len(scols)}. Wrote {SUS}")


if __name__ == "__main__":
    main()