"""NOMAD - energy poverty risk of a converted shop: yearly energy bill against the household income of its barri.

Income: Open Data BCN, disposable household income per person ('renda disponible de les llars per persona'), latest
year, by census section. v2 (Dec 2026): each shop takes the income of ITS OWN census section (shop point in the
section polygon, Open Data BCN BarcelonaCiutat_SeccionsCensals.csv, CC BY 4.0); the barri mean only when no section
is found. The barri mean hid poorer streets. Bill: energy_bill.json (a 50 m2 home,
standard and metered use, all-gas to all-electric). Scenario: a one-person household (income = income per person).
Indicator: bill > 10 % of income (the '10 % rule', Boardman).
Out: output/energy_poverty.json (per barri and per shop key). Run from the repo root:
  python "Bars's files/9_energy/code/energy_poverty.py"
"""
import csv
import io
import json
import re
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy"
BCN = "https://opendata-ajuntament.barcelona.cat/data/api/3/action/"
HOME_M2, THRESHOLD = 50, 0.10
SECTIONS_URL = ("https://opendata-ajuntament.barcelona.cat/data/dataset/808daafa-d9ce-48c0-925a-fa5afdb1ed41/"
                "resource/e16856a7-b3c0-4c32-a468-cc190cbbf7a9/download")
SECTIONS = E / "input" / "barris" / "BarcelonaCiutat_SeccionsCensals.csv"      # git-ignored with the barris
PREMISES = ROOT / "Alvaro's files" / "app" / "data" / "premises.json"         # x, y per shop_idx (site order)


def get(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def income():
    res = json.loads(get(BCN + "package_search?" + urllib.parse.urlencode(
        {"q": "renda disponible llars per persona", "rows": 5})))["result"]["results"]
    pkg = next(p for p in res if "renda" in p["name"] and "disponible" in p["name"])
    csvs = sorted([r for r in pkg["resources"] if r.get("format", "").upper() == "CSV"], key=lambda r: r["name"])
    r = csvs[-1]
    d = pd.read_csv(io.BytesIO(get(r["url"])), encoding="utf-8-sig")
    print(f"income: {pkg['name']} / {r['name']} ({pkg.get('license_title')}); columns {list(d.columns)}")
    val = next(c for c in d.columns if "import" in c.lower() or "euros" in c.lower())
    d[val] = pd.to_numeric(d[val], errors="coerce")
    b = d.groupby("Nom_Barri")[val].mean()
    sec = {(int(r2["Codi_Districte"]), int(r2["Seccio_Censal"])): float(r2[val])
           for _, r2 in d.dropna(subset=[val]).iterrows()}
    return ({norm(k): (k, float(v)) for k, v in b.items()}, sec, int(d["Any"].iloc[0]), r["name"],
            pkg.get("license_title"))


def inside(x, y, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def sections():
    """[(district, section, rings, bbox)] from the census section polygons (downloaded once)."""
    if not SECTIONS.exists():
        SECTIONS.parent.mkdir(parents=True, exist_ok=True)
        SECTIONS.write_bytes(get(SECTIONS_URL))
    csv.field_size_limit(10 ** 9)
    out = []
    for r in csv.DictReader(open(SECTIONS, encoding="utf-8-sig")):
        rings = [[tuple(float(a) for a in pt.split()[:2]) for pt in ring.split(",")]
                 for ring in re.findall(r"\(([^()]+)\)", r["geometria_etrs89"])]
        xs = [p[0] for ring in rings for p in ring]
        ys = [p[1] for ring in rings for p in ring]
        out.append((int(r["codi_districte"]), int(r["codi_seccio_censal"]), rings, (min(xs), max(xs), min(ys), max(ys))))
    return out


def section_of(x, y, secs):
    for dist, sec, rings, (x0, x1, y0, y1) in secs:
        if x0 <= x <= x1 and y0 <= y <= y1:
            hit = False
            for ring in rings:
                if inside(x, y, ring):
                    hit = not hit
            if hit:
                return dist, sec
    return None


def main():
    inc, sec_inc, year, fname, lic = income()
    secs = sections()
    prem = json.load(open(PREMISES, encoding="utf-8"))
    ix, iy = prem["cols"].index("x"), prem["cols"].index("y")
    levels = {"section": 0, "barri": 0}
    bill = json.load(open(E / "output" / "energy_bill.json", encoding="utf-8"))
    f = json.load(open(E / "output" / "validation_real.json", encoding="utf-8"))["real_over_certificates_mean"]
    en = json.load(open(E / "output" / "energy.json", encoding="utf-8"))
    ie = {c: i for i, c in enumerate(en["cols"])}

    shops, rows, missing = {}, [], set()
    for k, b in bill["shops"].items():
        if not b:
            shops[k] = None
            continue
        r = en["shops"][k]
        p = prem["rows"][int(k)]
        s_id = section_of(float(p[ix]), float(p[iy]), secs)
        money = sec_inc.get(s_id) if s_id else None
        level = "section"
        if money is None:
            nb = norm(r[ie["barri"]])
            hit = inc.get(nb) or next((v for kk, v in inc.items() if kk.startswith(nb) or nb.startswith(kk)), None)
            if not hit:
                missing.add(r[ie["barri"]]); shops[k] = None; continue
            _, money = hit
            level = "barri"
        levels[level] += 1
        std = [b[1] * HOME_M2, b[2] * HOME_M2]               # EUR/yr, all-gas .. all-electric, standard use
        met = [x * f for x in std]
        share = [round(x / money, 3) for x in met + std]     # metered low, metered high, standard low, standard high
        shops[k] = [round(money)] + [round(x) for x in met + std] + share + [level]
        rows.append((r[ie["key"]], r[ie["funnel"]], r[ie["barri"]], money, *share))
    t = pd.DataFrame(rows, columns=["key", "funnel", "barri", "income", "m_lo", "m_hi", "s_lo", "s_hi"]).drop_duplicates("key")

    def risk(s):
        return {"shops": int(len(s)),
                "metered_gas_over_10pct": int((s.m_lo > THRESHOLD).sum()),
                "metered_electric_over_10pct": int((s.m_hi > THRESHOLD).sum()),
                "standard_gas_over_10pct": int((s.s_lo > THRESHOLD).sum()),
                "standard_electric_over_10pct": int((s.s_hi > THRESHOLD).sum()),
                "median_share_metered": [round(float(s.m_lo.median()), 3), round(float(s.m_hi.median()), 3)]}

    summary = {"all": risk(t), "candidates": risk(t[t.funnel == "candidate"])}
    worst = (t[t.funnel == "candidate"].groupby("barri").agg(candidates=("key", "count"), income=("income", "median"),
             share_metered_electric=("m_hi", "median")).sort_values("share_metered_electric", ascending=False).head(10))
    out = {"about": f"Bill of a {HOME_M2} m2 home (energy_bill.json; metered = standard x {f}) over the barri's mean "
                    f"disposable income per person of the shop's census section ({year}; barri mean if no section), "
                    f"one-person household. Risk: bill > 10 % of income.",
           "income_source": f"Open Data BCN, {fname}, {lic}", "summary": summary,
           "worst_barris_candidates": worst.round(3).reset_index().to_dict("records"),
           "cols": ["income_per_person", "bill_metered_gas", "bill_metered_electric", "bill_standard_gas",
                    "bill_standard_electric", "share_metered_gas", "share_metered_electric", "share_standard_gas",
                    "share_standard_electric", "income_level"],
           "income_levels": levels,
           "shops": shops}
    json.dump(out, open(E / "output" / "energy_poverty.json", "w", encoding="utf-8"), ensure_ascii=False,
              separators=(",", ":"))
    print("income from:", levels, "| barris without income match:", sorted(missing))
    print(json.dumps(summary, indent=1))
    print(worst.round(3).to_string())
    print("written: Bars's files/9_energy/output/energy_poverty.json")


if __name__ == "__main__":
    main()