"""Barcelona housing prices: rent and sale prices by city, district and barri, from official sources only, for the
'Barcelona Housing Price Sources' page. Every number keeps its source; nothing is estimated or filled in.
Run from the repo root:
  python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" sales   # Generalitat registrars' PDFs -> output/sale_bcn.json (needs pdftotext)
  python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" data    # -> output/v3.json (the page's data) and output/lookup.json
  python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" site    # output/site/: the page + its data, to publish
  python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" app [dir] # the NOMAD app's data: app/data/prices.json
  python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" barris [dir] # + the 73 barri outlines in prices.json (the map's Housing prices)
  python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" v1      # version 1's data (output/prices_v1.json), kept for the record
Inputs (input/, local only): gencat_xlsx/, sale_pdf/, data_raw/ (Generalitat, Ajuntament, INE, AEAT downloads), ohb_raw/
(saved pages). Addresses: Alvaro's files/0_shared_input/addresses/. Premises: Bhavini's files/app/data/premises.json."""
import csv, glob, html, json, re, shutil, subprocess, sys, unicodedata, zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np

TOPIC = Path(__file__).resolve().parents[1]                    # Alvaro's files/8_report_and_city/housing_prices/
MINE = TOPIC.parents[1]                                        # Alvaro's files/
REPO = MINE.parent
IN, OUTD = TOPIC / "input", TOPIC / "output"
ADDRESSES = MINE / "0_shared_input" / "addresses" / "adreces_postals_elementals.csv"
DISTRICTS = MINE / "0_shared_input" / "districts" / "BarcelonaCiutat_Districtes.csv"   # Open Data BCN, unitats administratives (CC BY 4.0)
APPDATA = REPO / "Bhavini's files" / "app" / "data"            # Bhavini's app data: read only (premises, warehouses)
MYAPP = MINE / "app" / "data"                                  # Alvaro's copy of the app: the app command writes here
PREMISES = APPDATA / "premises.json"
WAREHOUSES = APPDATA / "warehouses.json"


# ======================================================================================================================
# XLSX: a tiny .xlsx reader (no openpyxl): {sheet name: [rows of cell values]}

def col_index(ref):
    letters = re.match(r"[A-Z]+", ref).group(0); n = 0
    for ch in letters: n = n * 26 + ord(ch) - 64
    return n - 1

def read(path):
    z = zipfile.ZipFile(path)
    wb = z.read("xl/workbook.xml").decode("utf-8")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    rid = dict(re.findall(r'Id="([^"]+)"[^>]*Target="([^"]+)"', rels)); rid.update({a: b for b, a in re.findall(r'Target="([^"]+)"[^>]*Id="([^"]+)"', rels)})
    sheets = re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wb)
    strs = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf-8"), re.S):
            strs.append("".join(re.findall(r"<t[^>]*>(.*?)</t>", si, re.S)))
    out = {}
    for name, r in sheets:
        target = rid[r].lstrip("/"); target = target if target.startswith("xl/") else "xl/" + target
        x = z.read(target).decode("utf-8"); rows = []
        for row in re.findall(r"<row[^>]*>(.*?)</row>", x, re.S):
            cells = {}
            for attrs, body in re.findall(r"<c ([^>]*?)(?:/>|>(.*?)</c>)", row, re.S):
                ref = re.search(r'r="([A-Z]+\d+)"', attrs); t = re.search(r't="(\w+)"', attrs); t = t.group(1) if t else "n"
                v = re.search(r"<v>(.*?)</v>", body or ""); v = v.group(1) if v else None
                if t == "s" and v is not None: v = strs[int(v)]
                elif t == "inlineStr": v = "".join(re.findall(r"<t[^>]*>(.*?)</t>", body or "", re.S))
                if ref and v is not None: cells[col_index(ref.group(1))] = v
            if cells:
                m = max(cells); rows.append([cells.get(i) for i in range(m + 1)])
            else: rows.append([])
        out[name] = rows
    return out

def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None

X = sys.modules[__name__]                                      # the steps below call the reader as X.read


# ======================================================================================================================
# SALES: 'Compravendes registrades de l'habitatge usat a Barcelona per barris i districtes', from the Generalitat's yearly
# PDFs (registrars' data). Every row keeps the PDF and page it came from. Out: output/sale_bcn.json
def sales():

    D = IN / "sale_pdf"; OUT = OUTD / "sale_bcn.json"
    FILES = {2019: "Compravendes_2019.pdf", 2020: "Compravendes_2020.pdf", 2021: "Compravendes_2021.pdf", 2022: "Compravendes_2022.pdf",
             2023: "Compravendes_4t23_acum.pdf", 2024: "Compravendes_4t24_acum.pdf", 2025: "Compravendes_2025.pdf"}

    def page_text(pdf, p, mode="-raw"):
        r = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), mode, "-enc", "UTF-8", str(pdf), "-"], capture_output=True)
        return r.stdout.decode("utf-8", "replace")

    def n(s):
        if s in ("n.d.", "-", "..", "nd"): return None
        return float(s.replace(".", "").replace(",", "."))

    NUM = r"(?:\d{1,3}(?:\.\d{3})*(?:,\d+)?|n\.d\.|-)"
    ROW = re.compile(rf"^(?P<name>.+?)\s+(?P<n>{NUM})\s+(?P<m2>{NUM})\s+(?P<price>{NUM})\s+(?P<pm2>{NUM})\s+(?P<max>{NUM})\s+(?P<min>{NUM})\s*$")

    out = {}
    for year, f in FILES.items():
        pdf = D / f; pages = []
        p = 1
        while True:
            t = page_text(pdf, p)
            if not t.strip() and p > 3:
                t2 = page_text(pdf, p + 1)
                if not t2.strip(): break
            if re.search(r"habitatge usat a Barcelona", t, re.I) and ("Districtes" in t or "Barris" in t) and re.search(r"Per.ode", t):
                pages.append(p)
            p += 1
            if p > 400: break
        rows, section = [], None
        for pg in pages:
            for line in page_text(pdf, pg).splitlines():
                s = line.strip()
                if s.startswith("Districtes"): section = "district"; continue
                if s.startswith("Barris"): section = "barri"; continue
                m = ROW.match(s)
                if not m: continue
                name = re.sub(r"\*$", "", m.group("name")).strip()
                if name.startswith("Barcelona"): section_now = "city"
                else: section_now = section
                if section_now is None: continue
                rows.append({"level": section_now, "name": name, "sales": n(m.group("n")), "m2": n(m.group("m2")), "price_k": n(m.group("price")),
                             "eur_m2": n(m.group("pm2")), "eur_m2_max": n(m.group("max")), "eur_m2_min": n(m.group("min")), "page": pg})
        # de-duplicate (a table can span two pages with a repeated header row)
        seen, clean = set(), []
        for r in rows:
            k = (r["level"], r["name"])
            if k in seen: continue
            seen.add(k); clean.append(r)
        out[year] = {"file": f, "pages": pages, "rows": clean}
        c = {lv: sum(1 for r in clean if r["level"] == lv) for lv in ("city", "district", "barri")}
        city = next((r for r in clean if r["level"] == "city"), None)
        print(year, f, "pages", pages, c, "city €/m2", city and city["eur_m2"])
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")



# ======================================================================================================================
# DATA (version 3 of the page): rent and rent per m2 by city, district and barri (Generalitat, 2000-2026), sales
# (registrars), household income (Ajuntament), the Observatori's series; and each NOMAD premises' district, barri and
# postcode from the nearest postal address. Out: output/v3.json (the page's data), output/lookup.json
def data():

    G = IN / "gencat_xlsx"
    def norm(s): return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower())
    def f(v):
        try: return float(v)
        except (TypeError, ValueError): return None

    # ---- Generalitat rent by district and barri (annual 2000-2025; quarterly for 2026 so far)
    def annual(path):
        rows = next(iter(X.read(path).values())); hdr = None; sec = None; out = {"city": {}, "district": {}, "barri": {}}; names = {}
        for r in rows:
            if r and r[0] == "Codi": hdr = r; continue
            if not r or hdr is None: continue
            lab = (r[1] or "").strip() if len(r) > 1 else ""
            if lab.startswith("Districtes"): sec = "district"; continue
            if lab.startswith("Barris"): sec = "barri"; continue
            if lab == "Barcelona": key, lvl = "0", "city"
            elif sec and r[0] and str(r[0]).strip().isdigit(): key, lvl = str(int(r[0])), sec; names[(lvl, key)] = lab
            else: continue
            series = {int(hdr[i]): f(r[i]) for i in range(2, min(len(r), len(hdr))) if hdr[i] and str(hdr[i]).isdigit() and f(r[i]) is not None}
            out[lvl][key] = series
        return out, names
    rent, names = annual(G / "anual_bcn_lloguer.xlsx"); rent_m2, _ = annual(G / "anual_bcn_lloguer_m2.xlsx"); contracts, _ = annual(G / "anual_bcn_contractes.xlsx")

    def q2026(path):  # cumulative Jan-Jun 2026 from the quarterly file, sheet 2026, column '2026 (acumulat)' last filled
        rows = X.read(path)["2026"]; sec = None; out = {"city": {}, "district": {}, "barri": {}}; col = None
        for r in rows:
            if r and any(isinstance(c, str) and "acumulat" in c for c in r): col = [i for i, c in enumerate(r) if isinstance(c, str) and "acumulat" in c][0]; continue
            lab = (r[1] or "").strip() if len(r) > 1 else ""
            if lab.startswith("Districtes"): sec = "district"; continue
            if lab.startswith("Barris"): sec = "barri"; continue
            if col is None or not r: continue
            vals = [f(r[i]) for i in range(col, min(len(r), col + 4)) if f(r[i]) is not None]
            if not vals: continue
            if lab == "Barcelona": out["city"]["0"] = vals[-1]
            elif sec and r[0] and str(r[0]).strip().isdigit(): out[sec][str(int(r[0]))] = vals[-1]
        return out
    rent26 = q2026(G / "trimestral_bcn_lloguer.xlsx"); m2_26 = q2026(G / "trimestral_bcn_lloguer_m2.xlsx")

    # ---- areas: codes and names from the rent file; parent district of each barri from Open Data BCN income file
    areas = {"0": {"lvl": "city", "name": "Barcelona"}}
    for (lvl, k), nm in names.items(): areas[("d" if lvl == "district" else "b") + k] = {"lvl": lvl, "name": nm}
    parent = {}
    for r in csv.DictReader(open(IN / "data_raw/obcn/2023_renda_disponible_llars_per_persona.csv", encoding="utf-8-sig")):
        parent[str(int(r["Codi_Barri"]))] = str(int(r["Codi_Districte"]))
    for k, v in areas.items():
        if v["lvl"] == "barri": v["parent"] = "d" + parent[k[1:]]

    # ---- registrars' second-hand sale price, 2019-2025, matched to codes by order and checked by name
    sale = json.loads((OUTD / "sale_bcn.json").read_text(encoding="utf-8")); sale_out = defaultdict(dict); sale_n = defaultdict(dict); sale_rng = defaultdict(dict); sale_src = {}
    bnames = {k[1:]: v["name"] for k, v in areas.items() if v["lvl"] == "barri"}; dnames = {k[1:]: v["name"] for k, v in areas.items() if v["lvl"] == "district"}
    mism = []
    for y, blk in sale.items():
        y = int(y); sale_src[y] = {"file": blk["file"], "pages": blk["pages"]}
        ds = [r for r in blk["rows"] if r["level"] == "district"]; bs = [r for r in blk["rows"] if r["level"] == "barri"]; c = [r for r in blk["rows"] if r["level"] == "city"][0]
        sale_out["0"][y] = c["eur_m2"]; sale_n["0"][y] = c["sales"]
        for i, r in enumerate(ds, 1):
            k = str(i)
            if norm(r["name"])[:8] != norm(dnames[k])[:8]: mism.append((y, "d", r["name"], dnames[k]))
            sale_out["d" + k][y] = r["eur_m2"]; sale_n["d" + k][y] = r["sales"]
        for i, r in enumerate(bs, 1):
            k = str(i)
            if norm(r["name"])[:6] != norm(bnames[k])[:6]: mism.append((y, "b", r["name"], bnames[k]))
            sale_out["b" + k][y] = r["eur_m2"]; sale_n["b" + k][y] = r["sales"]; sale_rng["b" + k][y] = [r["eur_m2_min"], r["eur_m2_max"]]
    print("sale name mismatches:", mism[:10], len(mism))

    # ---- income per person by barri and district (mean of census sections), 2015-2023
    inc = defaultdict(dict)
    for fpath in sorted((IN / "data_raw/obcn").glob("*renda_disponible*.csv")):
        y = int(fpath.name[:4]); per = defaultdict(list)
        for r in csv.DictReader(open(fpath, encoding="utf-8-sig")):
            v = float(r["Import_Euros"]); per["b" + str(int(r["Codi_Barri"]))].append(v); per["d" + str(int(r["Codi_Districte"]))].append(v); per["0"].append(v)
        for k, vs in per.items(): inc[k][y] = round(sum(vs) / len(vs))

    # ---- OHB: income vs prices, Barcelona, index 2000 = 100
    ohb = []
    for r in X.read(G / "ohb_5010.xlsx")["Total"][1:]:
        if r and r[1] and r[1].strip() == "Barcelona":
            y = int(str(r[2])[:4]); ohb.append({"y": y, "income": f(r[3]), "rent": f(r[4]), "sale2": f(r[5]), "new": f(r[6])})

    # ---- pack per area
    def pick(d, k): return {int(y): round(v, 2) for y, v in d.get(k, {}).items()}
    A = {}
    for k, v in areas.items():
        lvl = v["lvl"]; kk = "0" if k == "0" else k[1:]
        A[k] = dict(v, rent=pick(rent[lvl], kk), rent_m2=pick(rent_m2[lvl], kk), contracts={int(y): int(c) for y, c in contracts[lvl].get(kk, {}).items()},
                    rent26=rent26[lvl].get(kk), m2_26=m2_26[lvl].get(kk), sale={int(y): s for y, s in sale_out.get(k, {}).items()},
                    sale_n={int(y): s for y, s in sale_n.get(k, {}).items()}, sale_rng={int(y): s for y, s in sale_rng.get(k, {}).items()}, income=inc.get(k, {}))
    out = {"areas": A, "ohb": ohb, "sale_src": sale_src}
    (OUTD / "v3.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    # ---- lookup: NOMAD premises -> nearest postal address point (postcode, district, barri codes)
    pts = []
    for r in csv.DictReader(open(ADDRESSES, encoding="utf-8-sig")):
        try: pts.append((float(r["x_etrs89"]), float(r["y_etrs89"]), "080" + r["dist_post"].zfill(2), str(int(r["districte"])), str(int(r["barri"]))))
        except (ValueError, KeyError, TypeError): pass
    P = np.array([(a, b) for a, b, *_ in pts]); meta = [p[2:] for p in pts]
    prem = json.load(open(PREMISES, encoding="utf-8")); ix = {c: i for i, c in enumerate(prem["cols"])}
    cell = 50.0; grid = defaultdict(list)
    for i, (x, y) in enumerate(P): grid[(int(x // cell), int(y // cell))].append(i)
    look, dists, agree = [], [], 0
    for r in prem["rows"]:
        x, y = r[ix["x"]], r[ix["y"]]; cx, cy = int(x // cell), int(y // cell); rad = 1
        while True:
            c = [i for a in range(-rad, rad + 1) for b in range(-rad, rad + 1) for i in grid.get((cx + a, cy + b), [])]
            if c: break
            rad += 1
        c = np.array(c); d = np.hypot(P[c, 0] - x, P[c, 1] - y); j = c[d.argmin()]; cp, dd, bb = meta[j]
        dists.append(float(d.min())); agree += norm(areas["b" + bb]["name"]) == norm(r[ix["barri"]])
        look.append([f"{r[ix['street']]} {r[ix['num']]}".strip(), "d" + dd, "b" + bb, cp])
    (OUTD / "lookup.json").write_text(json.dumps(look, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("areas", len(A), "| ohb years", ohb[0]["y"], "-", ohb[-1]["y"], "| lookup", len(look), "median snap m", round(float(np.median(dists)), 1),
          "| barri agrees with NOMAD", agree, "of", len(look))
    print("city rent 2025", A["0"]["rent"].get(2025), "2026 H1", A["0"]["rent26"], "| m2 2025", A["0"]["rent_m2"].get(2025), "H1", A["0"]["m2_26"])
    print("city sale", A["0"]["sale"]); print("b1", A["b1"]["name"], A["b1"]["parent"], A["b1"]["sale"].get(2025), A["b1"]["rent"].get(2025))
    print("rent years", min(A["0"]["rent"]), max(A["0"]["rent"]), "| barris with rent 2025", sum(1 for k, v in A.items() if v["lvl"] == "barri" and 2025 in v["rent"]))



# ======================================================================================================================
# SITE: the published page (code/page.html) with its data, in output/site/, ready to publish as the artifact
def site():
    dst = OUTD / "site"
    if dst.exists(): shutil.rmtree(dst)
    dst.mkdir(parents=True)
    shutil.copy(TOPIC / "code" / "page.html", dst / "index.html")
    for f in ("v3.json", "lookup.json"): shutil.copy(OUTD / f, dst / f)
    print("site ->", dst)


# ======================================================================================================================
# V1 (the first version of the page, 28 Nov 2026): one small JSON from the downloads in input/data_raw/
def v1():

    RAW = IN / "data_raw"
    OUT = OUTD / "prices_v1.json"

    DNAME = {}  # district code -> name, from the Catastro file (Ajuntament's own names)
    for r in csv.DictReader(open(RAW / "obcn/2026_Loc_hab_valors.csv", encoding="utf-8-sig")):
        DNAME[int(r["Codi_districte"])] = r["Nom_districte"]

    # 1. Generalitat / Incasòl: Barcelona city, quarterly and yearly
    Q = {"gener-març": 1, "abril-juny": 2, "juliol-setembre": 3, "octubre-desembre": 4}
    gq, gy = [], []
    for r in csv.DictReader(open(RAW / "gencat_bcn.csv", encoding="utf-8")):
        y, p = int(r["any"]), r["periode"]
        if p in Q:
            gq.append({"y": y, "q": Q[p], "rent": float(r["renda"]), "n": int(r["habitatges"])})
        elif p == "gener-desembre":
            gy.append({"y": y, "rent": float(r["renda"]), "n": int(r["habitatges"])})
        elif p == "gener-juny" and y == max(int(x["any"]) for x in csv.DictReader(open(RAW / "gencat_bcn.csv", encoding="utf-8"))):
            gy.append({"y": y, "rent": float(r["renda"]), "n": int(r["habitatges"]), "partial": "Jan-Jun"})
    gq.sort(key=lambda x: (x["y"], x["q"])); gy.sort(key=lambda x: x["y"])

    # 2. INE IPVA: district index (2015 = 100) and the city index
    def ine(path, prefix):
        out = {}
        for s in json.load(open(path, encoding="utf-8")):
            m = re.match(prefix, s["Nombre"])
            if m and "ndice. Total" in s["Nombre"]:
                out[m.group(1) if m.groups() else "city"] = {p["Anyo"]: p["Valor"] for p in s["Data"] if p["Valor"] is not None}
        return out
    ine_d = {int(k): v for k, v in ine(RAW / "ine_59061.json", r"Barcelona distrito (\d+)\.").items()}
    ine_c = ine(RAW / "ine_59060.json", r"Barcelona\. ")["city"]

    # 3. AEAT IRPF 2024: by postal code
    def rows(path):
        t = open(path, encoding="utf-8", errors="replace").read()
        for tr in re.findall(r"<tr.*?</tr>", t, re.S):
            yield [html.unescape(re.sub("<[^>]+>", "", c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)]
    def num(s):
        s = s.replace(".", "").replace(",", ".")
        try: return float(s)
        except ValueError: return None
    def bcn_block(path):
        out, on = {}, False
        for c in rows(path):
            if not c: continue
            if c[0] == "Barcelona-08019": on = True; out["city"] = c; continue
            if on:
                if re.match(r"080\d\d-", c[0]): out[c[0][:5]] = c
                else: break
        return out
    a = bcn_block(RAW / "aeat_cp.html"); b = bcn_block(RAW / "aeat_cp_new.html")
    aeat = []
    for k, c in a.items():
        n = b.get(k)
        aeat.append({"cp": k, "name": c[0][6:] if k != "city" else "Barcelona (all)", "homes": num(c[1]), "rent": num(c[2]), "rent_m2": num(c[3]),
                     "m2": num(c[4]), "ref_value": num(c[6]), "yield": num(c[7]),
                     "rent_new": num(n[2]) if n else None, "m2_new": num(n[4]) if n else None, "ref_value_new": num(n[6]) if n else None})

    # 4. Open Data BCN: asking price €/m2 by barri (Idealista), 2009-2015, averaged per district (unweighted)
    ask = defaultdict(dict); ask_city = {}; ask_barri = defaultdict(dict); ask_city_mean = {}; ask_city_n = {}
    for f in sorted(glob.glob(str(RAW / "obcn/*HABITATGES_2NA_MA.csv"))):
        y = int(Path(f).name[:4]); per = defaultdict(list)
        for i, r in enumerate(csv.reader(open(f, encoding="utf-8-sig", errors="replace"))):
            if i == 0 or len(r) < 3: continue
            v = r[2].strip()
            if not v or v.lower().startswith("n"): continue
            v = float(v.replace(".", "")) if y >= 2013 else float(v)
            if r[0].strip().upper() == "BARCELONA": ask_city[y] = v; continue
            d = int(r[0]); per[d].append(v); ask_barri[re.sub(r"\s*\(\d+\)$", "", r[1]).strip()][y] = v
        for d, vs in per.items(): ask[d][y] = round(sum(vs) / len(vs))
        allv = [v for vs in per.values() for v in vs]; ask_city_mean[y] = round(sum(allv) / len(allv)); ask_city_n[y] = len(allv)

    # 5. Open Data BCN / Catastro: cadastral value €/m2 per district (sum value / sum area), 2018-2026
    cad = defaultdict(dict); cad_city = {}
    for f in sorted(glob.glob(str(RAW / "obcn/*Loc_hab_valors.csv"))):
        y = int(Path(f).name[:4]); tot = {}; unit = {}
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            key = (int(r["Codi_districte"]), r["Codi_barri"], r["Seccio_censal"])
            if r["Desc_valors"].startswith("Valor_cadastral_total"): tot[key] = float(r["Valors"])
            elif r["Desc_valors"].startswith("Valor_cadastral_unitari"): unit[key] = float(r["Valors"])
        sv = defaultdict(float); sa = defaultdict(float)
        for k, v in tot.items():
            if unit.get(k):
                sv[k[0]] += v; sa[k[0]] += v / unit[k]
        for d in sv: cad[d][y] = round(sv[d] / sa[d])
        cad_city[y] = round(sum(sv.values()) / sum(sa.values()))

    # 6. Open Data BCN: disposable income per person, mean of census sections per district (unweighted)
    inc = defaultdict(dict); inc_city = {}
    for f in sorted(glob.glob(str(RAW / "obcn/*renda_disponible*.csv"))):
        y = int(Path(f).name[:4]); per = defaultdict(list)
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            per[int(r["Codi_Districte"])].append(float(r["Import_Euros"]))
        for d, vs in per.items(): inc[d][y] = round(sum(vs) / len(vs))
        allv = [v for vs in per.values() for v in vs]; inc_city[y] = round(sum(allv) / len(allv))

    out = {"districts": {d: DNAME[d] for d in sorted(DNAME)},
           "gencat_q": gq, "gencat_y": gy,
           "ine_district": {d: ine_d[d] for d in sorted(ine_d)}, "ine_city": ine_c,
           "aeat": aeat,
           "ask_district": {d: ask[d] for d in sorted(ask)}, "ask_city": ask_city, "ask_city_mean": ask_city_mean, "ask_city_n": ask_city_n,
           "cad_district": {d: cad[d] for d in sorted(cad)}, "cad_city": cad_city,
           "inc_district": {d: inc[d] for d in sorted(inc)}, "inc_city": inc_city}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("ok", OUT.stat().st_size, "bytes | CPs", len(aeat) - 1, "| gencat q", len(gq), "y", len(gy),
          "| ine d", len(ine_d), "| ask years", sorted(ask_city), sorted(ask[1]), "| cad", sorted(cad_city), "| inc", sorted(inc_city))
    for k in ["city", "08001", "08017", "08033"]:
        print([x for x in aeat if x["cp"] == k])
    print("cad 2026", {d: cad[d][2026] for d in cad}, cad_city)
    print("ask 2015", {d: ask[d].get(2015) for d in ask}, ask_city)
    print("inc 2023", {d: inc[d][2023] for d in inc})
    print("gencat last", gq[-3:], gy[:2], gy[-2:])



# ======================================================================================================================
# APP: the data the NOMAD app's "Housing prices" step reads, written straight into the app's data folder. Every area
# (city, 10 districts, 73 barris), the Tax Agency's rent by postcode, and each place the app can find (premises in
# premises.json order, warehouses by ref) -> its district, barri and postcode from the nearest postal address; and the
# ten districts' outlines. Optional argument: another app/data folder. Out: <app/data>/prices.json, districts.json
def app(target=None):
    dst = Path(target) if target else MYAPP
    v = json.loads((OUTD / "v3.json").read_text(encoding="utf-8"))
    page = (TOPIC / "code" / "page.html").read_text(encoding="utf-8")
    D = json.loads(re.search(r"const D = (\{.*?\});\n", page).group(1))          # the postcode rents live in the page
    pts = []
    for r in csv.DictReader(open(ADDRESSES, encoding="utf-8-sig")):
        try: pts.append((float(r["x_etrs89"]), float(r["y_etrs89"]), "080" + r["dist_post"].zfill(2), str(int(r["districte"])), str(int(r["barri"]))))
        except (ValueError, KeyError, TypeError): pass
    A = np.array([(a, b) for a, b, *_ in pts]); meta = [p[2:] for p in pts]
    cell = 50.0; grid = defaultdict(list)
    for i, (x, y) in enumerate(A): grid[(int(x // cell), int(y // cell))].append(i)
    def near(x, y):
        cx, cy = int(x // cell), int(y // cell); rad = 1
        while True:
            c = [i for a in range(-rad, rad + 1) for b in range(-rad, rad + 1) for i in grid.get((cx + a, cy + b), [])]
            if c: break
            rad += 1
        c = np.array(c); j = c[np.hypot(A[c, 0] - x, A[c, 1] - y).argmin()]; cp, dd, bb = meta[j]
        return ["d" + dd, "b" + bb, cp]
    prem = json.load(open(PREMISES, encoding="utf-8")); ix = {c: i for i, c in enumerate(prem["cols"])}
    wh = json.load(open(WAREHOUSES, encoding="utf-8")); wx = {c: i for i, c in enumerate(wh["cols"])}
    out = {"source": "Alvaro's files/8_report_and_city/housing_prices (prices.py app)", "areas": v["areas"], "sale_src": v["sale_src"],
           "aeat": D["aeat"], "lookup_cols": ["district", "barri", "postcode"],
           "premises": [near(r[ix["x"]], r[ix["y"]]) for r in prem["rows"]],
           "warehouses": {r[wx["ref"]]: near(r[wx["x"]], r[wx["y"]]) for r in wh["rows"]}}
    (dst / "prices.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("app ->", dst / "prices.json", (dst / "prices.json").stat().st_size // 1024, "KB")
    # the ten districts' outlines, for the yellow outline on the map (vertices kept where they move the line by 4 m or more)
    def simplify(pts, tol=4.0):
        if len(pts) < 3: return pts
        a, b = np.array(pts[0]), np.array(pts[-1]); ab = b - a; L = np.hypot(*ab) or 1.0
        d = [abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / L for p in pts[1:-1]]
        k = int(np.argmax(d)) + 1
        return simplify(pts[:k + 1], tol)[:-1] + simplify(pts[k:], tol) if d[k - 1] > tol else [pts[0], pts[-1]]
    csv.field_size_limit(10 ** 9); dist = {}
    for r in csv.DictReader(open(DISTRICTS, encoding="utf-8-sig")):
        rings = []
        for ring in re.findall(r"\(([\d. ,]+)\)", r["geometria_etrs89"]):
            pts = [[float(v) for v in p.split()] for p in ring.split(",")]
            half = len(pts) // 2                                   # closed ring: simplify both halves so the end points stay
            q = simplify(pts[:half + 1]) + simplify(pts[half:])[1:]
            rings.append([[round(x), round(y)] for x, y in q])
        dist[str(int(r["Codi_Districte"]))] = {"name": r["nom_districte"], "rings": rings}
    (dst / "districts.json").write_text(json.dumps({"source": "Ajuntament de Barcelona, Open Data BCN: unitats administratives (districts), CC BY 4.0",
                                                    "districts": dist}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("app ->", dst / "districts.json", (dst / "districts.json").stat().st_size // 1024, "KB")
    barris(dst)


BARRIS_URL = ("https://opendata-ajuntament.barcelona.cat/data/dataset/808daafa-d9ce-48c0-925a-fa5afdb1ed41/"
              "resource/b21fa550-56ea-4f4c-9adc-b8009381896e/download")   # Open Data BCN, unitats administratives: barris, CC BY 4.0
def barris(target=None):
    """The 73 barris' outlines into prices.json ("barris": {"b<code>": rings}), for the map's Housing prices colours
    (each barri by its rent). Vertices kept where they move the line by 4 m or more. Run after app, or alone."""
    import urllib.request
    from shapely import wkt
    dst = Path(target) if target else MYAPP
    raw = MINE / "0_shared_input" / "barris" / "BarcelonaCiutat_Barris.csv"
    if not raw.exists():
        raw.parent.mkdir(parents=True, exist_ok=True); urllib.request.urlretrieve(BARRIS_URL, raw)
    csv.field_size_limit(10 ** 9); out = {}
    for r in csv.DictReader(open(raw, encoding="utf-8-sig")):
        g = wkt.loads(r["geometria_etrs89"]).simplify(4)
        out["b" + str(int(r["codi_barri"]))] = [[[round(x), round(y)] for x, y in q.exterior.coords] for q in getattr(g, "geoms", [g])]
    f = dst / "prices.json"; j = json.loads(f.read_text(encoding="utf-8"))
    j["barris"] = out; j["barris_src"] = "Ajuntament de Barcelona, Open Data BCN: unitats administratives (barris), CC BY 4.0"
    f.write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("app ->", f, len(out), "barri outlines,", f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    OUTD.mkdir(exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in ("sales", "data", "site", "v1", "app", "barris"): sys.exit(__doc__)
    if cmd in ("app", "barris"): {"app": app, "barris": barris}[cmd](sys.argv[2] if len(sys.argv) > 2 else None)
    else: {"sales": sales, "data": data, "site": site, "v1": v1}[cmd]()
