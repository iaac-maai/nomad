"""NOMAD - heating fuel and the effect of real renovations, from ICAEN certificates (Barcelona, residential).

Two questions, both from real certificates (no model):
  1. Which fuel heats the homes around each shop? A certificate gives heating energy (kWh/m2.yr, non-renewable
     primary) and heating CO2 (kg/m2.yr) separately. Their ratio (kg CO2 per kWh) differs by fuel, so it shows
     the fuel. The factors changed over the years, so we first LOOK at the ratios by entry year (explore),
     then fix the classes on what the data shows.
  2. What does a real renovation save? The same dwelling (20-character cadastral reference) certified twice,
     the later certificate marked as an energy renovation (rehabilitacio_energetica), with the works listed
     (actuacions_rehabilitacio): the change in energy between the two certificates, by type of work.

Source: ICAEN, Certificats d'eficiencia energetica d'edificis (Dades Obertes de Catalunya, j6ii-t3w2),
Llicencia oberta d'us d'informacio - Catalunya.

  python "Bars's files\\9_energy\\code\\icaen_systems.py" fetch     # -> input/icaen/icaen_bcn_systems.csv (git-ignored)
  python "Bars's files\\9_energy\\code\\icaen_systems.py" explore   # prints what the data shows; writes nothing
  python "Bars's files\\9_energy\\code\\icaen_systems.py" report    # -> output/fuel_and_renovation.json

What explore showed (3 Dec 2026): every certificate since 2016 uses the same factors; heating CO2 per kWh of
non-renewable primary energy clusters at 0.212 (natural gas: 0.252 kg/kWh final over 1.190 primary; LPG gives
almost the same, 0.211) and 0.169 (electricity: 0.331 over 1.954), with a few at 0.264 (heating oil: 0.311 over
1.179). Factors: IDAE/RITE "Factores de emision de CO2 y coeficientes de paso a energia primaria" (2016).
Values in between are mixed systems.
"""
import json
import statistics
import sys
from collections import Counter, defaultdict
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
E = ROOT / "Bars's files" / "9_energy"
RAW = E / "input" / "icaen" / "icaen_bcn_systems.csv"
URL = "https://analisi.transparenciacatalunya.cat/resource/j6ii-t3w2.json"
WHERE = "codi_poblacio='08019' AND us_edifici NOT IN ('Terciari','Terciario')"
FIELDS = ["num_cas", "referencia_cadastral", "data_entrada", "any_construccio", "us_edifici",
          "motiu_de_la_certificacio", "energia_prim_ria_no_renovable", "emissions_de_co2",
          "energia_calefacci", "emissions_calefacci", "energia_acs", "emissions_acs",
          "solar_termica", "solar_fotovoltaica", "sistema_biomassa", "xarxa_districte", "energia_geotermica",
          "rehabilitacio_energetica", "actuacions_rehabilitacio"]


def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "nomad-research/1.0"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except Exception as e:                       # noqa: BLE001
            print("retry", attempt + 1, e)
            time.sleep(10 * (attempt + 1))
    sys.exit("download failed")


def fetch(page=50000):
    RAW.parent.mkdir(parents=True, exist_ok=True)
    rows, off = [], 0
    while True:
        q = urllib.parse.urlencode({"$select": ",".join(FIELDS), "$where": WHERE,
                                    "$limit": page, "$offset": off, "$order": "num_cas"})
        part = get(f"{URL}?{q}")
        rows += part
        print(f"  {len(rows):,} rows", flush=True)
        if len(part) < page:
            break
        off += page
    pd.DataFrame(rows, columns=FIELDS).to_csv(RAW, index=False)
    print("written", RAW.relative_to(ROOT))


def explore():
    d = pd.read_csv(RAW, low_memory=False)
    for c in ("energia_calefacci", "emissions_calefacci", "energia_acs", "emissions_acs",
              "energia_prim_ria_no_renovable", "emissions_de_co2"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d["year"] = pd.to_datetime(d.data_entrada, errors="coerce").dt.year
    print(f"certificates: {len(d):,}; dwellings: {d.referencia_cadastral.nunique():,}")

    # 1. heating CO2 per kWh, by entry year: the peaks show the fuels (and when the factors changed)
    h = d[(d.energia_calefacci > 0) & (d.emissions_calefacci > 0)].copy()
    h["ratio"] = (h.emissions_calefacci / h.energia_calefacci).round(3)
    print(f"\n1. heating kg CO2 per kWh primary non-renewable: {len(h):,} certificates")
    for y, s in h.groupby("year"):
        top = s.ratio.value_counts().head(6)
        print(f"  {int(y)} (n={len(s):,}): " + ", ".join(f"{r:.3f} x{n:,}" for r, n in top.items()))
    a = d[(d.energia_acs > 0) & (d.emissions_acs > 0)].copy()
    a["ratio"] = (a.emissions_acs / a.energia_acs).round(3)
    print("  hot water, all years, most common ratios:",
          ", ".join(f"{r:.3f} x{n:,}" for r, n in a.ratio.value_counts().head(8).items()))
    for c in ("solar_termica", "solar_fotovoltaica", "sistema_biomassa", "xarxa_districte", "energia_geotermica"):
        print(f"  {c}: {d[c].value_counts(dropna=False).head(4).to_dict()}")

    # 2. renovations: the same dwelling certified twice, the later one marked as an energy renovation
    print("\n2. rehabilitacio_energetica:", d.rehabilitacio_energetica.value_counts(dropna=False).head(5).to_dict())
    print("   motiu_de_la_certificacio:", d.motiu_de_la_certificacio.value_counts().head(8).to_dict())
    print("   most common actuacions_rehabilitacio:")
    for t, n in d.actuacions_rehabilitacio.dropna().value_counts().head(15).items():
        print(f"     {n:>6,}  {str(t)[:110]}")
    d = d[d.energia_prim_ria_no_renovable > 0].sort_values("data_entrada")
    ref = d.referencia_cadastral.astype(str)
    twice = d[ref.str.len() >= 18].groupby("referencia_cadastral").filter(lambda g: len(g) >= 2)
    last = twice.groupby("referencia_cadastral").tail(1)
    first = twice.groupby("referencia_cadastral").head(1).set_index("referencia_cadastral")
    reno = last[last.rehabilitacio_energetica.astype(str).str.upper().str.startswith("S")]
    j = reno.join(first[["energia_prim_ria_no_renovable"]], on="referencia_cadastral", rsuffix="_before")
    j["change"] = (j.energia_prim_ria_no_renovable / j.energia_prim_ria_no_renovable_before - 1).round(3)
    print(f"\n   dwellings certified twice: {twice.referencia_cadastral.nunique():,}; "
          f"later one marked as renovation: {len(j):,}")
    if len(j):
        print(f"   change in primary energy, median {j.change.median():+.0%} "
              f"(p25 {j.change.quantile(.25):+.0%}, p75 {j.change.quantile(.75):+.0%})")


FUELS = (("gas", 0.212), ("electric", 0.169), ("oil", 0.264))   # kg CO2 per kWh primary non-renewable
TOL = 0.002
OUT = E / "output" / "fuel_and_renovation.json"
SHOPS = ROOT / "Bars's files" / "5_daylight" / "output" / "daylight_vsc_v2.csv"
BILL = E / "output" / "energy_bill.json"
METERED = 0.46                                                   # validate_real.py
MIN_BUILDING, MIN_AREA = 5, 20


def fuel(ratio):
    if pd.isna(ratio):
        return None
    for name, f in FUELS:
        if abs(ratio - f) <= TOL:
            return name
    return "mixed or other"


def works(text):
    t = str(text).lower()
    if t.replace(",", "").replace(" ", "").isdigit():
        return "coded entry (meaning not documented)"
    parts = [name for name, keys in (("insulation", ("aïllament", "aislamiento")),
                                     ("windows", ("finestres", "ventanas")),
                                     ("installations", ("instal·lacions", "instalaciones")))
             if any(k in t for k in keys)]
    return " + ".join(parts) if parts else "other"


def report():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import icaen                                                  # same folder: barri polygons and helpers
    d = pd.read_csv(RAW, low_memory=False)
    for c in ("energia_calefacci", "emissions_calefacci", "energia_prim_ria_no_renovable"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d.sort_values("data_entrada")
    d["year"] = pd.to_datetime(d.data_entrada, errors="coerce").dt.year

    # ---- 2. renovations: before / after pairs of the same dwelling
    e = d[d.energia_prim_ria_no_renovable > 0]
    e = e[e.referencia_cadastral.astype(str).str.len() >= 18]
    twice = e.groupby("referencia_cadastral").filter(lambda g: len(g) >= 2)
    last = twice.groupby("referencia_cadastral").tail(1)
    first = twice.groupby("referencia_cadastral").head(1).set_index("referencia_cadastral")
    reno = last[last.rehabilitacio_energetica.astype(str).str.upper().str.startswith("S")]
    j = reno.join(first[["energia_prim_ria_no_renovable"]], on="referencia_cadastral", rsuffix="_before")
    j["change"] = j.energia_prim_ria_no_renovable / j.energia_prim_ria_no_renovable_before - 1
    j["works"] = j.actuacions_rehabilitacio.map(works)
    q = lambda s, p: round(float(s.quantile(p)) * 100, 1)
    renovation = {"pairs": int(len(j)),
                  "all": {"n": int(len(j)), "median_change_pct": q(j.change, .5),
                          "p25": q(j.change, .25), "p75": q(j.change, .75)},
                  "by_works": {w: {"n": int(len(g)), "median_change_pct": q(g.change, .5),
                                   "p25": q(g.change, .25), "p75": q(g.change, .75)}
                               for w, g in sorted(j.groupby("works"), key=lambda x: -len(x[1])) if len(g) >= 20}}

    # ---- 1. heating fuel of the homes around each shop (latest certificate per dwelling)
    d = d.drop_duplicates("referencia_cadastral", keep="last")
    d["fuel"] = (d.emissions_calefacci / d.energia_calefacci).where(d.energia_calefacci > 0).map(fuel)
    d = d[d.fuel.notna()]
    geo = pd.read_csv(icaen.RAW, usecols=["num_cas", "utm_x", "utm_y"], low_memory=False)
    d["num_cas"], geo["num_cas"] = d.num_cas.astype(str), geo.num_cas.astype(str)
    d = d.merge(geo.drop_duplicates("num_cas"), on="num_cas", how="left")
    print(f"dwellings with a fuel: {len(d):,}; with coordinates: {d.utm_x.notna().sum():,}")
    barris = [{"name": b["name"], "rings": b["rings"]} for b in icaen.load_barris()]
    districts = json.load(open(icaen.DISTRICTS, encoding="utf-8"))["districts"]
    g = {"building": defaultdict(Counter), "barri": defaultdict(Counter),
         "district": defaultdict(Counter), "city": Counter()}
    for r in d.itertuples(index=False):
        k = icaen.ref14(r.referencia_cadastral)
        if k:
            g["building"][k][r.fuel] += 1
        g["city"][r.fuel] += 1
        x, y = icaen._num(r.utm_x), icaen._num(r.utm_y)
        if x and y:
            b, ds = icaen.district_of(x, y, barris), icaen.district_of(x, y, districts)
            if b:
                g["barri"][b][r.fuel] += 1
            if ds:
                g["district"][ds][r.fuel] += 1
    by_year = {int(y): round((s.fuel == "electric").sum() / len(s), 3) for y, s in d.groupby("year") if y == y}

    bill = json.loads(BILL.read_text(encoding="utf-8"))
    bc = bill["cols"]
    ig, ie = bc.index("EUR_m2_low_gas"), bc.index("EUR_m2_high_electric")
    cols = ["level", "n", "share_gas", "share_electric", "share_other", "EUR_m2_expected",
            "bill_50m2_expected_standard", "bill_50m2_expected_metered"]
    shops, levels = {}, Counter()
    for s in pd.read_csv(SHOPS).itertuples(index=False):
        k = icaen.ref14(s.ref)
        tries = [("building", g["building"].get(k), MIN_BUILDING),
                 ("barri", g["barri"].get(icaen.norm_barri(s.barri)), MIN_AREA),
                 ("district", g["district"].get(s.district), MIN_AREA), ("city", g["city"], 0)]
        level, c = next((lv, c) for lv, c, m in tries if c and sum(c.values()) >= m)
        n = sum(c.values())
        sg, se = c["gas"] / n, c["electric"] / n
        so = 1 - sg - se
        row = bill["shops"].get(str(s.shop_idx))
        exp = None
        if row and row[ig] is not None and row[ie] is not None and sg + se > 0:
            w = se / (sg + se)                                    # gas or electric share among single-fuel homes
            exp = round((1 - w) * row[ig] + w * row[ie], 2)
        shops[str(s.shop_idx)] = [level, n, round(sg, 3), round(se, 3), round(so, 3), exp,
                                  round(exp * 50) if exp else None, round(exp * 50 * METERED) if exp else None]
        levels[level] += 1

    exp_all = [v[5] for v in shops.values() if v[5] is not None]
    city_n = sum(g["city"].values())
    res = {"about": ("Heating fuel of the homes around each shop and the effect of real renovations, from ICAEN "
                     "certificates. The fuel is read from heating CO2 / heating energy (kg per kWh of non-renewable "
                     "primary energy): 0.212 gas (or LPG), 0.169 electricity, 0.264 heating oil (IDAE/RITE factors "
                     "2016), anything else mixed or other. An estimate from neighbouring homes, not a survey."),
           "source": "ICAEN, Certificats d'eficiencia energetica d'edificis (j6ii-t3w2), Llicencia oberta - Catalunya",
           "city_heating_fuel": {k: round(v / city_n, 3) for k, v in g["city"].most_common()},
           "electric_share_by_entry_year": by_year,
           "levels": dict(levels),
           "expected_bill_note": ("EUR_m2_expected = the energy_bill.json range weighted by the gas / electric "
                                  "share of comparable homes (mixed or other homes left out of the weight). "
                                  "Standard use; metered = x 0.46."),
           "median_EUR_m2_expected": round(statistics.median(exp_all), 2) if exp_all else None,
           "renovation": renovation,
           "renovation_note": ("Same dwelling certified twice, the later certificate marked as an energy renovation: "
                               "change in non-renewable primary energy between the two certificates, in %. Works "
                               "grouped by keywords of actuacions_rehabilitacio; groups with fewer than 20 left out."),
           "cols": cols, "shops": shops}
    OUT.write_text(json.dumps(res, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("city_heating_fuel", "electric_share_by_entry_year", "levels",
                                          "median_EUR_m2_expected", "renovation")}, ensure_ascii=False, indent=1))
    print("written", OUT.relative_to(ROOT))


if __name__ == "__main__":
    {"fetch": fetch, "explore": explore, "report": report}[sys.argv[1]]()