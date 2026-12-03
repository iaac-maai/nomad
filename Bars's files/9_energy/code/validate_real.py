"""NOMAD - check the ICAEN certificates against real metered energy use of Barcelona homes.

compare: real domestic electricity (ICAEN 8idm-becu, 'USOS DOMESTICS') + piped natural gas (ICAEN qvqg-zag8,
         'DOMÈSTIC', PCS -> PCI / 1.11) of Barcelona (cdmun 08019) in the latest common year, against
         Barcelona's residential units and area (Catastro, Open Data BCN est-cadastre-carrecs-us, 'Residencial':
         'Nombre' and 'Superfície_m2'). Real kWh per dwelling and per m2 per year vs the certificates' final energy.
         Metered energy includes every use (appliances, lighting, cooking) and every dwelling, also empty ones;
         certificates cover heating, hot water and cooling only.
Run from the repo root:  python "Bars's files/9_energy/code/validate_real.py" compare
"""
import io
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy"
CAT = "https://analisi.transparenciacatalunya.cat"
BCN = "https://opendata-ajuntament.barcelona.cat/data/api/3/action/"
PCS_TO_PCI = 1.11


def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def socrata(rid):
    q = urllib.parse.urlencode({"$where": "cdmun='08019'", "$limit": 5000})
    return pd.DataFrame(json.loads(get(f"{CAT}/resource/{rid}.json?{q}")))


def bcn_csv(dataset):
    meta = json.loads(get(BCN + f"package_show?id={dataset}"))["result"]
    res = sorted([r for r in meta["resources"] if r.get("format", "").upper() == "CSV"], key=lambda r: r["name"])[-1]
    raw = get(res["url"])
    for enc in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(raw), encoding=enc), res["name"]
        except UnicodeDecodeError:
            continue


def dwellings():
    d, name = bcn_csv("est-cadastre-carrecs-us")
    r = d[d.Desc_us == "Residencial"]
    n = float(r.loc[r.Concepte == "Nombre", "Valor"].sum())
    m2 = float(r.loc[r.Concepte == "Superfície_m2", "Valor"].sum())
    print(f"{name}: residential units {n:,.0f}, residential area {m2:,.0f} m2")
    return n, m2, name


def compare():
    el = socrata("8idm-becu")
    el["consum_kwh"] = pd.to_numeric(el.consum_kwh, errors="coerce")
    el = el[el.descripcio_sector == "USOS DOMESTICS"]
    gas = socrata("qvqg-zag8")
    gas["consum_kwh_pcs"] = pd.to_numeric(gas.consum_kwh_pcs, errors="coerce")
    gas = gas[gas.sector == "DOMÈSTIC"]
    e_y = el.groupby("any").consum_kwh.sum()
    g_y = gas.groupby("any").consum_kwh_pcs.sum() / PCS_TO_PCI
    year = sorted(set(e_y[e_y > 0].index) & set(g_y[g_y > 0].index))[-1]
    elec, gasv = float(e_y[year]), float(g_y[year])

    n, m2, name = dwellings()

    c = pd.read_csv(E / "input" / "icaen" / "icaen_bcn_residential.csv", low_memory=False,
                    usecols=["referencia_cadastral", "consum_d_energia_final", "metres_cadastre", "data_entrada"])
    c = c.sort_values("data_entrada").drop_duplicates("referencia_cadastral", keep="last")
    c = c[(c.consum_d_energia_final > 0) & (c.metres_cadastre > 0) & (c.metres_cadastre < 1000)]
    per = c.consum_d_energia_final * c.metres_cadastre

    real = (elec + gasv) / n
    out = {"year": int(year), "domestic_electricity_GWh": round(elec / 1e6, 1),
           "domestic_gas_GWh_PCI": round(gasv / 1e6, 1), "dwellings": round(n), "dwellings_source": name,
           "real_kWh_per_dwelling_all_uses": round(real), "real_gas_kWh_per_dwelling": round(gasv / n),
           "real_electricity_kWh_per_dwelling": round(elec / n),
           "certificates_kWh_per_dwelling_median": round(float(per.median())),
           "certificates_kWh_per_dwelling_mean": round(float(per.mean())),
           "certificates_m2_median": round(float(c.metres_cadastre.median()), 1),
           "real_over_certificates_mean": round(real / float(per.mean()), 2),
           "residential_area_m2": round(m2), "real_kWh_per_m2_all_uses": round((elec + gasv) / m2, 1),
           "certificates_final_kWh_per_m2_median": round(float(c.consum_d_energia_final.median()), 1)}
    json.dump(out, open(E / "output" / "validation_real.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    print("written: Bars's files/9_energy/output/validation_real.json")


if __name__ == "__main__":
    {"compare": compare}[sys.argv[1]]()