"""NOMAD - yearly energy bill of a converted shop, from real data only.

1. Final energy: ICAEN certificates (consum_d_energia_final), as a ratio final / non-renewable primary energy by age band.
   Each shop's final energy = its ENERGY v1.2 range (energy_ground.json) x that ratio.
2. Prices: Eurostat, Spain, households, all taxes, latest half-year: electricity nrg_pc_204 (2,500-4,999 kWh band),
   gas nrg_pc_202 (20-199 GJ band). The fuel mix of a home is unknown, so the bill is a range:
   all-gas (low) to all-electric (high).
Out: output/energy_bill.json (EUR per m2 per year per shop; city/candidate medians). An estimate, not a bill.
Run from the repo root:  python "Bars's files/9_energy/code/energy_bill.py"
"""
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy"
API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"


def eurostat(code, band):
    q = urllib.parse.urlencode({"geo": "ES", "nrg_cons": band, "tax": "I_TAX", "currency": "EUR",
                                "unit": "KWH", "lastTimePeriod": 1, "format": "JSON"})
    url = f"{API}{code}?{q}"
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            d = json.load(r)
    except Exception as e:
        raise SystemExit(f"Eurostat request failed ({e}): {url}")
    period = list(d["dimension"]["time"]["category"]["label"].values())[0]
    return float(list(d["value"].values())[0]), period, url


def band(y):
    for lo, hi, name in ((0, 1899, "before 1900"), (1900, 1939, "1900-1939"), (1940, 1959, "1940-1959"),
                         (1960, 1979, "1960-1979"), (1980, 2006, "1980-2006"), (2007, 2013, "2007-2013")):
        if lo <= y <= hi:
            return name
    return "2014 and later"


def main():
    elec, p_e, u_e = eurostat("nrg_pc_204", "KWH2500-4999")
    gas, p_g, u_g = eurostat("nrg_pc_202", "GJ20-199")
    print(f"Eurostat Spain households, all taxes: electricity {elec:.4f} EUR/kWh ({p_e}), gas {gas:.4f} EUR/kWh ({p_g})")

    d = pd.read_csv(E / "input" / "icaen" / "icaen_bcn_residential.csv", low_memory=False,
                    usecols=["referencia_cadastral", "any_construccio", "energia_prim_ria_no_renovable",
                             "consum_d_energia_final", "data_entrada"])
    d = d.sort_values("data_entrada").drop_duplicates("referencia_cadastral", keep="last")
    d = d[(d.energia_prim_ria_no_renovable > 0) & (d.consum_d_energia_final > 0)].copy()
    d["ratio"] = d.consum_d_energia_final / d.energia_prim_ria_no_renovable
    d["band"] = d.any_construccio.fillna(0).astype(int).map(band)
    ratio = d.groupby("band").ratio.median().to_dict()
    city = float(d.ratio.median())
    print(f"final / primary energy: city {city:.3f}; by age band", {k: round(v, 3) for k, v in ratio.items()})

    eg = json.load(open(E / "output" / "energy_ground.json", encoding="utf-8"))
    en = json.load(open(E / "output" / "energy.json", encoding="utf-8"))
    ie = {c: i for i, c in enumerate(en["cols"])}
    shops, rows = {}, []
    for k, g in eg["shops"].items():
        if not g or g[2] is None:
            shops[k] = None
            continue
        r = en["shops"][k]
        f = ratio.get(r[ie["age_band"]], city)
        final = g[2] * f                                          # median, kWh/m2.yr
        bill = [round(final * gas, 2), round(final * elec, 2)]    # EUR/m2.yr, all-gas .. all-electric
        shops[k] = [round(final, 1)] + bill
        rows.append((r[ie["key"]], r[ie["funnel"]], final, *bill))
    t = pd.DataFrame(rows, columns=["key", "funnel", "final", "low", "high"]).drop_duplicates("key")

    summary = {}
    for name, s in (("all", t), ("candidates", t[t.funnel == "candidate"])):
        lo, hi = s.low.median(), s.high.median()
        summary[name] = {"shops": int(len(s)), "final_kWh_m2_median": round(s.final.median(), 1),
                         "EUR_m2_year_median": [round(lo, 1), round(hi, 1)],
                         "EUR_year_50m2_home": [round(lo * 50), round(hi * 50)],
                         "EUR_year_70m2_home": [round(lo * 70), round(hi * 70)]}
    out = {"about": "Yearly energy bill estimate: final energy (ICAEN ratio x ENERGY v1.2) x Eurostat Spain household "
                    "prices; range all-gas to all-electric. Not a bill.",
           "prices": {"electricity_EUR_kWh": elec, "electricity_period": p_e, "electricity_url": u_e,
                      "gas_EUR_kWh": gas, "gas_period": p_g, "gas_url": u_g},
           "final_over_primary": {"city": round(city, 3), **{k: round(v, 3) for k, v in ratio.items()}},
           "summary": summary, "cols": ["final_kWh_m2", "EUR_m2_low_gas", "EUR_m2_high_electric"], "shops": shops}
    json.dump(out, open(E / "output" / "energy_bill.json", "w", encoding="utf-8"), ensure_ascii=False,
              separators=(",", ":"))
    print(json.dumps(summary, indent=1))
    print("written: Bars's files/9_energy/output/energy_bill.json")


if __name__ == "__main__":
    main()