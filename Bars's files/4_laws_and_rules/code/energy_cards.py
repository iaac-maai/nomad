"""NOMAD - energy and funding rule cards for a shop turned into a home, made from the pinned official PDFs.

Three cards, written into Bars's files/4_laws_and_rules/output/rules/rules.json (replaced by rule_id, nothing else
changes):
  CTE-HE0-change-of-use-01   CTE DB-HE, HE 0: scope for a change of use (> 50 m2 useful), zone C limits, Barcelona C2
  CTE-HE1-change-of-use-01   CTE DB-HE, HE 1: applies to every change of use; zone C Klim
  ES-RD326-2026-funding-01   RD 326/2026 (Plan Estatal de Vivienda 2026-2030), art. 113: empty-home aid; and the fact
                             that the decree never says "cambio de uso"
Every quote must be found word for word on its page of the pinned PDF (sources.lock.json, fetched by
get_rulebook.py --add), and the PDF must be the pinned version, or the script stops. Pages are the PDF's own pages.
Comparison ignores spaces, line breaks, line-break hyphens, apostrophe styles and the PDF's bullet glyphs.
The site's nomad.json is NOT changed.

Also:  small  ->  how many shops have a useful area <= 50 m2 (outside HE0), estimated from the Catastro-derived built
area in Bhavini's files/app/data/cut_shells.json (read only).
Needs pymupdf.  Run from the repo root:
  python "Bars's files/4_laws_and_rules/code/energy_cards.py"          # write the cards
  python "Bars's files/4_laws_and_rules/code/energy_cards.py" small    # the small-shop count
"""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BARS = ROOT / "Bars's files"
DATA = ROOT / "nomad" / "02_Code" / "data"
LOCK = BARS / "4_laws_and_rules" / "input" / "rulebook" / "sources.lock.json"
RULES = BARS / "4_laws_and_rules" / "output" / "rules" / "rules.json"
SHELLS = ROOT / "Bhavini's files" / "app" / "data" / "cut_shells.json"
PDF = {"CTE DB-HE": "national/cte_db/DBHE.pdf", "CTE DccHE": "national/cte_db/DccHE.pdf",
       "RD 326/2026": "national/raw/BOE-A-2026-8872-consolidado.pdf"}
QUESTION = "sent on 1 Dec 2026 through the Generalitat contact form, ID Z6TGS7D93"
TODAY = "2 Dec 2026"


def fold(s):
    s = unicodedata.normalize("NFKC", s).replace("’", "'").replace("­", "")
    s = re.sub(r"[-]", " ", s)                              # bullet glyphs of the CTE PDFs
    s = re.sub(r"BOLETÍN OFICIAL DEL ESTADO LEGISLACIÓN CONSOLIDADA Página \d+", " ", s)   # BOE page header
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", s)                        # a word split at the end of a line
    return re.sub(r"\s+", " ", s).strip()


def pdf_path(norm):
    return DATA / PDF[norm]


def pages(path):
    import pymupdf
    return [fold(p.get_text()) for p in pymupdf.open(path)]


def count_change_of_use(text):
    """'cambio(s) de/del uso(s)' anywhere in the text (folded first)."""
    return len(re.findall(r"\bcambios?\s+del?\s+usos?\b", fold(text), re.I))


# ---------------------------------------------------------------------------------------------- the cards
HE0_SCOPE = "cambios de uso, cuando la superficie útil total supere los 50 m2;"
CARDS = [
    {
        "rule_id": "CTE-HE0-change-of-use-01", "level": "national", "applies_to": "unit changing use",
        "parameter": "useful_area_for_HE0_scope", "operator": ">", "value": 50, "unit": "m2", "value_text": "50 m2",
        "norm": "CTE DB-HE", "article": "HE 0 · 1 Ámbito de aplicación, apartado 1 b)", "quote": HE0_SCOPE,
        "plain": ("HE 0 (limit on energy use) applies to a change of use only when the total useful area is over 50 m², "
                  "and then to the unit or units that change use. A shop of 50 m² useful or less turned into a home is "
                  "outside HE 0. In zone C the limits for a change of use to private residential are 65 kWh/m²·year of "
                  "non-renewable primary energy and 90 kWh/m²·year of total primary energy; Barcelona is zone C2 up to "
                  "250 m of altitude."),
        "extra": [
            ("HE 0 · 1 Ámbito de aplicación, apartado 1", "CTE DB-HE",
             "Las exigencias derivadas de ampliaciones y cambios de uso son de aplicación, respectivamente, a la parte "
             "ampliada y a la unidad o unidades de uso que cambian su uso"),
            ("HE 0 · 3.1 Tabla 3.1.a-HE0 (Cep,nren,lim, residencial privado)", "CTE DB-HE",
             "Tabla 3.1.a - HE0 Valor límite Cep,nren,lim [kW·h/m2·año] para uso residencial privado Zona climática de "
             "invierno α A B C D E Edificios nuevos y ampliaciones 20 25 28 32 38 43 Cambios de uso a residencial "
             "privado y reformas 40 50 55 65 70 80"),
            ("HE 0 · 3.2 Tabla 3.2.a-HE0 (Cep,tot,lim, residencial privado)", "CTE DB-HE",
             "Tabla 3.2.a - HE0 Valor límite Cep,tot,lim [kW·h/m2·año] para uso residencial privado Zona climática de "
             "invierno α A B C D E Edificios nuevos y ampliaciones 40 50 56 64 76 86 Cambios de uso a residencial "
             "privado y reformas 55 75 80 90 105 115"),
            ("DccHE comment to HE 0 · 1 (Ministry's commented version)", "CTE DccHE",
             "Puede entenderse por cambio de uso tanto el referido al uso característico del edificio como el referido a "
             "una o varias unidades de uso"),
            ("DccHE comment to HE 0 · 1 (Ministry's commented version)", "CTE DccHE",
             "El acondicionamiento de locales sin uso previamente definido, en los que no se aumenta el volumen o la "
             "superficie construida, se considera un cambio de uso."),
        ],
        "limits": {"zone": "C", "Cep_nren_lim": 65, "Cep_tot_lim": 90, "unit": "kWh/m2·año",
                   "row": "Cambios de uso a residencial privado y reformas"},
        "climate_zone": {"zone": "C2", "max_altitude_m": 250, "quote": "Barcelona C2 D2 D1 E1",
                         "where": "Anejo B · Tabla a-Anejo B (province Barcelona)", "norm": "CTE DB-HE",
                         "note": ("The table gives the zone by province and altitude band. In the PDF's own layout the "
                                  "C2 cell of the Barcelona row spans the bands from ≤ 50 m to 201-250 m; D2 251-450 m, "
                                  "D1 451-800 m, E1 above. The header prints '111 - 200 m' where 151-200 m is meant. "
                                  "Shops above 250 m (if any) would be D2.")},
        "todo": ("Shops above 250 m of altitude are zone D2: for a change of use Cep,nren,lim is 70 and Cep,tot,lim "
                 "105 kWh/m2.año (Tablas 3.1.a and 3.2.a, column D). Counted from the LiDAR ground grid "
                 "(ICGC LiDAR 2021-2023; Bars's files/5_daylight/output/daylight_vsc_v2.csv, climate_zone): 3 of the "
                 "6,149 shops are above 250 m, all in Sarrià-Sant Gervasi (Queralt 2 and 6, Ctra Sarrià a Vallvidrera "
                 "254; 341-347 m). Still to do: show the D2 limits for these 3."),
        "note": ("Scope only: the HE 0 calculation itself (Cep of the unit) needs a project. 'Useful area' is the "
                 "unit's superficie útil, not the Catastro built area."),
        "scope": "conversions (change of use of a unit)",
    },
    {
        "rule_id": "CTE-HE1-change-of-use-01", "level": "national", "applies_to": "unit changing use",
        "parameter": "HE1_applies_to_change_of_use", "operator": "applies", "value": None, "unit": "", "value_text": "",
        "norm": "CTE DB-HE", "article": "HE 1 · 1 Ámbito de aplicación, apartado 1 b)",
        "quote": "b) intervenciones en edificios existentes: ampliaciones; cambios de uso; reformas.",
        "plain": ("HE 1 (control of energy demand) applies to every change of use, with no minimum area. For a change "
                  "of use to private residential in zone C, the overall heat transfer coefficient of the envelope may "
                  "not exceed Klim = 0,73 W/m²K for compactness V/A ≤ 1 and 0,81 W/m²K for V/A ≥ 4 (interpolated "
                  "between)."),
        "extra": [
            ("HE 1 · 3.1.1 Tabla 3.1.1.b-HE1 (Klim, residencial privado)", "CTE DB-HE",
             "Cambios de uso. Reformas en las que se renueve más del 25% de la superficie total de la envolvente "
             "térmica final del edificio V/A ≤ 1 1,00 0,87 0,83 0,73 0,63 0,54 V/A ≥ 4 1,07 0,94 0,90 0,81 0,70 0,62"),
        ],
        "limits": {"zone": "C", "Klim_VA_le_1": 0.73, "Klim_VA_ge_4": 0.81, "unit": "W/m2K"},
        "note": "The table's columns are the winter climate zones α A B C D E.",
        "scope": "conversions (change of use of a unit)",
    },
    {
        "rule_id": "ES-RD326-2026-funding-01", "level": "national", "applies_to": "empty dwelling (vivienda vacía)",
        "parameter": "aid_per_dwelling", "operator": "<=", "value": 30000, "unit": "EUR", "value_text": "30.000 euros",
        "norm": "RD 326/2026", "article": "Artículo 113. Régimen jurídico, apartado 6",
        "quote": "La ayuda podrá alcanzar una cuantía igual o inferior a 30.000 euros por vivienda.",
        "plain": ("The State Housing Plan 2026–2030 (RD 326/2026, art. 113) gives up to 30.000 € per home to rehabilitate "
                  "an empty home (vacant for at least 2 years) that is then let as social or affordable housing for at "
                  "least 5 years; the homes must be in 'edificios de tipología residencial de vivienda'. The decree never "
                  "mentions a change of use, so it does not say whether a shop turned into a home qualifies. Open "
                  "question to the Agència de l'Habitatge de Catalunya (" + QUESTION + ")."),
        "extra": [
            ("Artículo 113.1", "RD 326/2026",
             "Esta ayuda tiene por objeto el fomento de la rehabilitación de viviendas vacías que se vayan a destinar al "
             "alquiler social o asequible."),
            ("Artículo 113.3", "RD 326/2026",
             "Podrán acogerse a esta ayuda las viviendas que hayan permanecido vacías durante un plazo mínimo de dos años "
             "inmediatamente anteriores al momento de concesión de la ayuda y que, una vez rehabilitadas, se destinen al "
             "alquiler social o asequible durante un plazo mínimo de cinco años"),
            ("Artículo 113.5 b)", "RD 326/2026",
             "Las viviendas vacías situadas en edificios de tipología residencial de vivienda que se rehabiliten con los "
             "mismos requisitos técnicos previstos para la ayuda a la rehabilitación en las viviendas."),
            ("Artículo 23.1", "RD 326/2026", "incluido el supuesto de rehabilitación de un edificio previamente existente."),
            ("Artículo 51", "RD 326/2026",
             "procedentes de la reanudación de actuaciones paralizadas o de la rehabilitación de edificios existentes"),
            ("Artículo 55.1", "RD 326/2026",
             "Los promotores de las viviendas, incluso procedentes de la rehabilitación de edificios, podrán obtener una "
             "ayuda, proporcional a la superficie útil de cada vivienda, igual o inferior a 750 euros por metro cuadrado "
             "de dicha superficie útil cuando vayan a destinarse al alquiler"),
            ("Artículo 61.1", "RD 326/2026", "Se incluye, en ambos casos, actuaciones que procedan de la rehabilitación de edificios."),
            ("Anexo I (viviendas de nueva construcción)", "RD 326/2026",
             "Las viviendas de nueva construcción que se acojan a las ayudas de los artículos 24, 34, 51, 61, 90 y 140 deberán:"),
            ("Anexo I · Cep,nren,lim (zona C: ≤ 25,6)", "RD 326/2026",
             "Territorio peninsular. ≤ 16,0 ≤ 20,0 ≤ 22,4 ≤ 25,6 ≤ 30,4 ≤ 34,4"),
            ("Anexo II (habitabilidad y sostenibilidad)", "RD 326/2026",
             "45 % ≤ ΔDcal+ref o ΔCep,nren < 60 % 65 13.000 145 ΔCep,nren o ΔDcal+ref ≥ 60 % 80 20.500 228"),
        ],
        "note": ("Only the consolidated text of RD 326/2026 was searched. Art. 51 is the only place with the exact words "
                 "'rehabilitación de edificios existentes'; arts. 23, 55 and 61 say 'rehabilitación de un edificio "
                 "previamente existente' or 'rehabilitación de edificios'. Anexo I applies to new-build homes; Anexo II "
                 "pays per home, and per m² of 'locales comerciales u otros usos' that stay in another use. See "
                 "Bars's files/4_laws_and_rules/FUNDING.md."),
        "scope": "funding (open question for conversions)",
    },
]


def find_page(pp, quote, page=None):
    q = fold(quote)
    hits = [i + 1 for i, t in enumerate(pp) if q in t]
    return hits[0] if hits else None


def build():
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    texts = {}
    for norm, rel in PDF.items():
        f = DATA / rel
        if not f.exists():
            sys.exit("missing %s: run get_rulebook.py --add \"%s\"" % (rel, norm))
        if hashlib.sha256(f.read_bytes()).hexdigest() != lock["docs"][norm]["sha256"]:
            sys.exit("STOP: %s is not the pinned version (get_rulebook.py --check)" % norm)
        texts[norm] = pages(f)
    out = []
    for c in CARDS:
        pin = lock["docs"][c["norm"]]
        page = find_page(texts[c["norm"]], c["quote"])
        if page is None:
            sys.exit("STOP: %s quote not found word for word in %s" % (c["rule_id"], c["norm"]))
        extra = []
        for where, norm, q in c["extra"]:
            p = find_page(texts[norm], q)
            if p is None:
                sys.exit("STOP: %s extra quote not found in %s: %s" % (c["rule_id"], norm, q[:70]))
            e = {"where": where, "quote": q, "page": p}
            if norm != c["norm"]:
                e["norm"] = norm
                e["version"] = {k: lock["docs"][norm][k] for k in ("version_date", "version_basis", "sha256", "downloaded")}
            extra.append(e)
        card = {k: c[k] for k in ("rule_id", "level", "applies_to", "parameter", "operator", "value", "unit")}
        card["source"] = {"norm": c["norm"], "article": c["article"], "url": pin["url"], "page": page,
                          "version": {k: pin[k] for k in ("version_date", "version_basis", "sha256", "downloaded")}}
        card["quote"], card["plain"], card["extra_quotes"] = c["quote"], c["plain"], extra
        for k in ("limits", "climate_zone", "todo"):
            if k in c:
                card[k] = dict(c[k]) if isinstance(c[k], dict) else c[k]
        if "climate_zone" in card:
            z = card["climate_zone"]
            z["page"] = find_page(texts[z["norm"]], z["quote"])
            if z["page"] is None:
                sys.exit("STOP: Annex B quote not found")
        card["note"], card["scope"] = c["note"], c["scope"]
        card["checks"] = {"source_found": True, "quote_in_source": True,
                          "value_in_quote": (c["value_text"] in c["quote"]) if c["value_text"] else True}
        if c["norm"] == "RD 326/2026":
            card["checks"]["cambio_de_uso_hits"] = count_change_of_use(" ".join(texts["RD 326/2026"]))
        if not card["checks"]["value_in_quote"]:
            sys.exit("STOP: %s value not in its quote" % c["rule_id"])
        card["confidence"] = 1.0
        card["checked"] = "word for word in the pinned official PDF (sha256 %s), %s" % (pin["sha256"][:12], TODAY)
        out.append(card)
        print("OK  %-26s %s p. %d, %d extra quotes" % (card["rule_id"], c["norm"], page, len(extra)))
    rules = json.loads(RULES.read_text(encoding="utf-8"))
    ids = {c["rule_id"] for c in out}
    rules = [r for r in rules if r["rule_id"] not in ids] + out
    RULES.write_text(json.dumps(rules, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("rules.json: %d cards (%d energy/funding)" % (len(rules), len(out)))
    print("RD 326/2026: 'cambio(s) de uso' found %d times" % out[-1]["checks"]["cambio_de_uso_hits"])


# ---------------------------------------------------------------------------------------------- small shops
def small_shop(ground_lo, total_hi, ratios=(0.75, 0.90)):
    """One premises: (surely, up_to_hi_ratio, up_to_lo_ratio) for useful area <= 50 m2.
    surely: no assumption: even the largest candidate's built area, basement included, is <= 50 m2 (useful < built).
    up to: useful = ground-floor built area x ratio (our assumption, not law)."""
    return total_hi <= 50, ground_lo * max(ratios) <= 50, ground_lo * min(ratios) <= 50


def cat_areas(cat, census):
    """Built area of each premises (ref|x|y) from the CAT file, with the unit picked exactly as Bars's Annex 4 tool does
    (Bars's files/6_check_the_shop/code/annex4_grup.py: classify by door, only candidate, or several candidates that give
    the same group). Returns {key: (ground_lo, total_hi, method)} in m2, kept in memory only (Catastro figures: never
    written to the repo). ground_lo = the chosen unit's ground-floor built area; total_hi = the largest candidate's
    built area including its own basement (an upper bound)."""
    import csv
    sys.path.insert(0, str(BARS / "6_check_the_shop" / "code"))
    import annex4_grup as a4
    P = a4.open_cat(cat)
    doors = {}
    with open(census, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["Nom_Sector_Activitat"].startswith("Locals buits") and r["Referencia_Cadastral"]:
                k = "%s|%d|%d" % (r["Referencia_Cadastral"], round(float(r["X_UTM_ETRS89"])), round(float(r["Y_UTM_ETRS89"])))
                doors.setdefault(k, []).append(r["Porta"])
    prem = json.loads(a4.PREMISES.read_text(encoding="utf-8"))
    out = {}
    for row in prem["rows"]:
        r = dict(zip(prem["cols"], row))
        key = "%s|%s|%s" % (r["ref"], r["x"], r["y"])
        if key in out:
            continue
        res = [a4.classify(P, r["ref"], d) for d in doors.get(key, [])] or [a4.classify(P, r["ref"], "")]
        o = res[0] if len({x["grup"] for x in res}) == 1 else {"grup": "unknown", "why": "premises at this point differ"}
        if "shop_m2" not in o or o["grup"] == "unknown":
            out[key] = (None, None, o.get("why", "unknown"))
            continue
        hi = o["ratio_max"] * o["building_m2"] if o.get("ratio_max") else o["shop_m2"]
        out[key] = (o["shop_m2"] - o["shop_below_m2"], max(hi, o["shop_m2"]), o["method"])
    return out


def small(cat, census, ratios=(0.75, 0.90)):
    """Shops whose useful area is <= 50 m2 (outside HE 0): surely (no ratio: even the largest candidate's built area,
    basement included, is <= 50 m2, and useful < built), and up to (useful = ground-floor built x ratio, our assumption).
    Counts only, also by district; Bhavini's cut_shells.json as a cross-check where both exist."""
    import collections
    A = cat_areas(cat, census)
    prem = json.loads((BARS / "app/data/premises.json").read_text(encoding="utf-8"))
    dist = {}
    for r in prem["rows"]:
        dist.setdefault("%s|%s|%s" % (r[6], r[0], r[1]), r[5])
    lo_r, hi_r = min(ratios), max(ratios)
    rows = collections.defaultdict(collections.Counter)
    for k, (g, t, m) in A.items():
        c = rows[dist[k]]
        c["premises"] += 1
        if g is None:
            c["no area"] += 1
            continue
        c["with area"] += 1
        sure, up_hi, up_lo = small_shop(g, t, ratios)
        c["surely"] += sure
        c["up to %.2f" % hi_r] += up_hi
        c["up to %.2f" % lo_r] += up_lo
    tot = sum(rows.values(), collections.Counter())
    cols = ["premises", "with area", "surely", "up to %.2f" % hi_r, "up to %.2f" % lo_r]
    print("Useful area <= 50 m2 (outside HE 0), per unique premises (ref|x|y), from the CAT file via annex4_grup.py")
    print("| district | " + " | ".join(cols) + " |")
    for d in sorted(rows):
        print("| %s | " % d + " | ".join(str(rows[d][c]) for c in cols) + " |")
    print("| **all** | " + " | ".join("**%d**" % tot[c] for c in cols) + " |")
    why = collections.Counter(m for g, t, m in A.values() if g is None)
    print("no area:", dict(why.most_common()))
    print("unit found by:", dict(collections.Counter(m for g, t, m in A.values() if g is not None).most_common()))
    # cross-check with Bhavini's cut shapes (built area with common share, rounded to 10 m2)
    shells = json.loads(SHELLS.read_text(encoding="utf-8"))
    both = [(A[k][0], shells[k]["m2"]) for k in A if A[k][0] is not None and k in shells]
    if both:
        import statistics
        d = [b - a for a, b in both]
        same = sum(1 for a, b in both if (a <= 50) == (b <= 50))
        print("cross-check, %d premises in both: cut_shells - CAT ground floor: median %+.0f m2, within 10 m2: %d (%.0f %%); "
              "same side of 50 m2 built: %d (%.0f %%)" % (len(both), statistics.median(d), sum(abs(x) <= 10 for x in d),
                                                          100 * sum(abs(x) <= 10 for x in d) / len(d), same, 100 * same / len(both)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["small"]:
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd")
        ap.add_argument("--cat", required=True, help="the Barcelona urban CAT file (local, never committed)")
        ap.add_argument("--census", default=str(DATA / "barcelona" / "census" / "2024_CensComercial_BCN.csv"))
        a = ap.parse_args()
        small(a.cat, a.census)
    else:
        build()
