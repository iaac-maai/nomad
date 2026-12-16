"""The official NOMAD website from Alvaro's folder. Two commands, run from the repo root:

  python "Alvaro's files/app/build_site.py" sync    copy the teammates' pushed files the app reads into Alvaro's folder,
                                                   then apply Alvaro's compile rules to data/premises.json
  python "Alvaro's files/app/build_site.py" site    the folder to publish: Alvaro's files/app/site/ (git-ignored)
  .venv/Scripts/python "Alvaro's files/app/build_site.py" provinces   the 2D map's context: data/provinces.json (Catalonia's 4
                                                   provinces and the land edge, so the sea shows) from the ICGC administrative
                                                   divisions (CC BY 4.0), downloaded once into Alvaro's files/0_shared_input/
                                                   icgc_divisions/ (local, never committed); needs numpy
  .venv/Scripts/python "Alvaro's files/app/build_site.py" footprints  the 2D map's buildings: data/footprints/f_<x>_<y>.json,
                                                   one outline per building (its parts merged, light wells filled), from
                                                   the 3D city's tiles; needs shapely
  .venv/Scripts/python "Alvaro's files/app/build_site.py" cities      Research, 'Working on': data/cities.json, the plans of four
                                                   cities inside a circle as a 400 x 400 grid of built / not built: Barcelona from
                                                   the 3D city's tiles, the others from OpenStreetMap (ODbL), downloaded once into
                                                   Alvaro's files/0_shared_input/osm_cities/ (local, never committed); needs shapely
  .venv/Scripts/python "Alvaro's files/app/build_site.py" noise       the 2D map's noise layer (Explore, 'Noise against the street's
                                                   target'): data/noise_map.png, every facade of the Strategic Noise Map 2017
                                                   (Ajuntament de Barcelona, Open Data BCN, CC BY 4.0) by night level Ln in 5 dB
                                                   steps: data/noise_map.png (4 m a pixel) and its corners in noise_map.json; the
                                                   GeoPackage is downloaded once into Alvaro's files/0_shared_input/noise_bcn/
                                                   (local, never committed); needs shapely and Pillow

Alvaro's folder is the app's only source (Alvaro, 3 Dec 2026): Bhavini and Bars push their data to their own folders,
Alvaro runs `sync`, checks the app, and commits the copies. Only files tracked in git are copied (nothing local or private).
Copied from Bhavini's files/ (same paths inside Alvaro's files/, never edited by hand: `sync` overwrites them):
  app/data/**  app/py/**  app/img/**  app/models/**  app/code/nomad_web.py
  the Python engine's modules (the list in app/py/worker.js), 7_floor_plans/output/library/*.json,
  7_floor_plans/output/generation/room_programs.json, 4_laws_and_rules/input/plain_words.json
The law book, from Bars's files/app/rulebook/ (built by Bars's 4_laws_and_rules/code/get_rulebook.py; the three belong together):
  index.json + anchors.json -> 4_laws_and_rules/output/rulebook/ (in git)
  parts/00.pdf ... -> 4_laws_and_rules/output/rulebook/parts/ (never in git: `site` adds them in their own step, and stops if any is missing;
  the host takes no .pdf files, so the site holds each as parts/NN.json, base64 text, and its index.json names those; the page decodes them)
Alvaro's own files in app/data/ (green.json, green_parks.json, prices.json, districts.json, green_city/) are never overwritten.
Made from Bars's files/ (Alvaro, 9 Dec 2026): app/data/sustainability.json, the columns the Sustainability, Noise and Cost
circles read, cut from Bars's 10_sustainability/output/sustainability.json and 12_housing/output/housing.json (one row per
empty shop, the same order as premises.json; the script stops if a key differs), plus his city totals (energy_extra).

Compile rules applied by `sync` to app/data/premises.json (NOMAD design choices, not law):
  no retail rule               Bhavini's 'keep it a shop' (few shops within 100 m, the lowest 10 % of the city) is not used any
                               more (14 Dec 2026): it did not work well. Every shop with that answer gets the next answer of
                               her avoid.py, as if the rule did not exist: a real outline with homes -> candidate; no home
                               fits -> not liveable; no real outline -> not modelled, with her estimate (premises.json, else
                               app/data/city_homes_cut.json) when there is one. Until then the app kept one per 50 m group.
"""
import base64, csv, json, math, re, shutil, subprocess, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AL = ROOT / "Alvaro's files"
APP = AL / "app"
BH = ROOT / "Bhavini's files"
OUT = APP / "site"
MINE = {"data/green.json", "data/green_parks.json", "data/prices.json", "data/districts.json", "data/sustainability.json"}
BA = ROOT / "Bars's files"
BOOK_SRC = BA / "app" / "rulebook"                      # Bars's law book: index.json + anchors.json (git) and parts/*.pdf (local)
BOOK = "4_laws_and_rules/output/rulebook"               # where the app reads it (BOOKDIR in index.html), inside Alvaro's folder
MAX_FILES = 512                                         # the published site holds at most 512 files


def tracked(folder):
    """Files in git under a folder (so nothing private or local is ever copied or published)."""
    out = subprocess.run(["git", "ls-files", "-z", "--", str(folder.relative_to(ROOT))], cwd=ROOT, capture_output=True, check=True).stdout
    return [ROOT / p for p in out.decode("utf-8").split("\0") if p]


def bhavini_files():
    """What the app reads from Bhavini's folder, as paths relative to her folder."""
    rels = []
    for f in tracked(BH / "app"):
        rel = f.relative_to(BH).as_posix()
        if re.match(r"app/(img|models)/D\d_", rel):          # the old demo shops' pictures and 3D models: the page never shows them
            continue
        if re.match(r"app/(data|py|img|models)/", rel) and "/rulebook/parts/" not in rel:
            rels.append(rel)
    worker = (BH / "app" / "py" / "worker.js").read_text(encoding="utf-8")
    mods = dict(re.findall(r"(\w+):\s*\"([\w/]+)\"", worker.split("const MODULES", 1)[1].split("};", 1)[0]))
    rels += [f"{d}/{m}.py" for m, d in mods.items()] + re.findall(r'get\("([\w/.]+\.json)"\)', worker)
    rels += ["4_laws_and_rules/input/plain_words.json", "7_floor_plans/output/generation/room_programs.json"]
    for rel in rels:
        if not tracked(BH / rel):
            sys.exit(f"not in git: Bhavini's files/{rel}")
    return sorted(set(rels))


def release_keep_shop(prem):
    """No retail rule: every 'keep it a shop' premises gets the next answer of Bhavini's avoid.py."""
    c = prem["cols"]; ix = {k: c.index(k) for k in ("x", "y", "ref", "ans", "awhy", "homes", "hest", "erule", "daylight")}
    cut = json.load(open(APP / "data" / "city_homes_cut.json", encoding="utf-8"))
    RULE = {"A": "rule A, its own Catastro unit", "B": "rule B, shared ground floor split between doors",
            "D": "rule D, no shop unit in the Catastro: assumed from other units or the street front at its door",
            "E": "rule E, assumed: the building's edge nearest its census door"}
    n = defaultdict(int)
    for r in prem["rows"]:
        if r[ix["ans"]] != "keep it a shop":
            continue
        h = r[ix["homes"]]
        if h:                                                        # a real outline where homes fit
            r[ix["ans"]] = "candidate"
            r[ix["awhy"]] = f"{h} home{'s' if h != 1 else ''} fit; daylight: {r[ix['daylight']]}"
            n["candidate"] += 1
        elif h == 0:
            r[ix["ans"]] = "not liveable"
            r[ix["awhy"]] = "no home that passes the rules fits"
            n["not liveable"] += 1
        else:                                                        # no real outline: not modelled, with the estimate if any
            r[ix["ans"]] = "not modelled"
            why = "zone and street allow it; no clean outline yet (shared ground floor or no street façade)"
            e = [r[ix["hest"]], r[ix["erule"]]] if r[ix["hest"]] is not None else \
                cut.get(f"{(r[ix['ref']] or '')[:14]}|{round(r[ix['x']])}|{round(r[ix['y']])}")
            if e is not None:
                r[ix["hest"]], r[ix["erule"]] = e[0], e[1]
                fit = f"{e[0]} home{'s' if e[0] != 1 else ''} fit" if e[0] else "no home fits"
                why += f"; estimate: {fit} on its estimated shape ({RULE.get(e[1], 'rule ' + str(e[1]))})"
            n["not modelled, " + ("no estimate" if e is None else "estimate with homes" if e[0] else "estimate: no home")] += 1
            r[ix["awhy"]] = why
    return dict(n)


# Bars's column -> the app's short name (Sustainability, Noise and Cost circles). Certificate ('standard') use throughout
# (Alvaro, 9 Dec): bills and income shares from the certificates, not the metered x 0.46 version.
SUST_COLS = [("cut_p25", "c25"), ("cut_p50", "c50"), ("cut_p75", "c75"), ("he0_scope", "he0"), ("limit", "lim"),
             ("p25", "e25"), ("p50", "e50"), ("p75", "e75"), ("share_efg", "efg"), ("co2_p50", "co2"), ("comparables_n", "cn"),
             ("level", "lvl"), ("age_band", "age"), ("winter_sun_h_day", "sun"), ("share_gas", "gas"), ("share_electric", "ele"),
             ("bill_50m2_expected_standard", "bill"), ("bill_standard_gas", "billg"), ("bill_standard_electric", "bille"),
             ("share_standard_gas", "shg"), ("share_standard_electric", "she"), ("income_per_person", "inc"),
             ("noise_Ld", "ld"), ("noise_Ln", "ln"), ("noise_night_source", "nsrc"), ("noise_quietest_Ld", "quiet"),
             ("noise_zone", "nz"), ("noise_zone_target", "nzt"), ("noise_over_Ln", "oln"), ("noise_over_Ld", "old"), ("noise_zone_verdict", "nv")]
HOUSE_COLS = [("rent_month", "rent"), ("rent_share", "rsh")]


def bars_sustainability():
    """app/data/sustainability.json from Bars's sustainability and housing files (only what the app shows)."""
    src = BA / "10_sustainability" / "output" / "sustainability.json"
    hsrc = BA / "12_housing" / "output" / "housing.json"
    s = json.load(open(src, encoding="utf-8"))
    h = json.load(open(hsrc, encoding="utf-8"))
    noise = json.load(open(BA / "11_noise" / "output" / "noise.json", encoding="utf-8"))
    prem = json.load(open(APP / "data" / "premises.json", encoding="utf-8"))
    pc, sc, hc = prem["cols"], {c: i for i, c in enumerate(s["cols"])}, {c: i for i, c in enumerate(h["cols"])}
    if len(s["shops"]) != len(prem["rows"]) or len(h["shops"]) != len(prem["rows"]):
        sys.exit("Bars's sustainability/housing: not one row per empty shop of premises.json")
    rows = []
    for i, p in enumerate(prem["rows"]):
        a, b = s["shops"][str(i)], h["shops"][str(i)]
        if a[sc["ref"]] != (p[pc.index("ref")] or "")[:14]:              # housing.json has no ref; same row order (Bars)
            sys.exit(f"Bars's sustainability/housing: row {i} is not the same shop as premises.json")
        r = [a[sc[c]] for c, _ in SUST_COLS] + [b[hc[c]] for c, _ in HOUSE_COLS]
        rows.append([round(v, 3) if isinstance(v, float) else v for v in r])
    ex = s["energy_extra"]
    out = {"about": "Cut from Bars's files/10_sustainability (v" + str(s.get("version")) + ") and 12_housing by build_site.py sync. "
                    "Estimates for screening, not certificates.",
           "cols": [n for _, n in SUST_COLS] + [n for _, n in HOUSE_COLS], "rows": rows,
           "noise": {k: noise[k] for k in ("source", "official_map", "assumptions")} | {"rule": noise["targets"]["rule"],
                     "zone_source": noise["targets"]["zone_source"], "who": noise["who_2018_road_traffic"]},
           "bill": {"about": ex["bill"]["about"], "prices": ex["bill"]["prices"]},
           "poverty": {"about": ex["energy_poverty"]["about"], "income_source": ex["energy_poverty"]["income_source"]},
           "cost": {k: ex["cost"][k] for k in ("accessed", "method", "scenarios", "per_home", "not_added")}
                   | {"totals": {k: v for k, v in ex["cost"]["totals"].items() if k.startswith("candidates")}},
           "avoided": {"about": ex["avoided_energy"]["about"], "after": ex["avoided_energy"]["after_scenarios"],
                       "limits": ex["avoided_energy"]["limits"], "candidates": ex["avoided_energy"]["totals"]["candidates"]},
           "renovation": ex["renovation"],
           "housing": {"about": h["about"], "affordability_line": h["affordability_line"]}}
    (APP / "data" / "sustainability.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(rows)


def book_parts(index):
    """The law book's PDFs named in an index.json, as paths relative to the book folder (parts/00.pdf ...)."""
    return [p["file"] for p in index["parts"]]


def sync_book():
    """Bars's law book into Alvaro's folder: index.json + anchors.json (commit them) and the PDFs (git-ignored)."""
    for name in ("index.json", "anchors.json"):
        if not tracked(BOOK_SRC / name):
            sys.exit(f"not in git: Bars's files/app/rulebook/{name}")
    index = json.loads((BOOK_SRC / "index.json").read_text(encoding="utf-8"))
    missing = [f for f in book_parts(index) if not (BOOK_SRC / f).exists()]
    if missing:
        sys.exit(f"law book: {len(missing)} PDFs missing in Bars's files/app/rulebook/ ({', '.join(missing[:3])} ...); "
                 "build them first: python \"Bars's files/4_laws_and_rules/code/get_rulebook.py\"")
    changed = 0
    for f in ["index.json", "anchors.json"] + book_parts(index):
        src, dst = BOOK_SRC / f, AL / BOOK / f
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst); changed += 1
    return len(book_parts(index)), changed


def sync():
    """Copy the teammates' files into Alvaro's folder, then Alvaro's compile rules."""
    rels = bhavini_files()
    changed = 0
    for rel in rels:
        src, dst = BH / rel, AL / rel
        if rel.startswith("app/data/") and "data/" + rel.split("app/data/", 1)[1] in MINE:
            sys.exit(f"name clash with Alvaro's own file: {rel}")
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst); changed += 1
    prem_path = APP / "data" / "premises.json"
    prem = json.load(open(prem_path, encoding="utf-8"))
    counts = release_keep_shop(prem)
    prem_path.write_text(json.dumps(prem, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ans = defaultdict(int)
    for r in prem["rows"]:
        ans[r[prem["cols"].index("ans")]] += 1
    print(f"{len(rels)} files from Bhavini's folder, {changed} new or changed")
    parts, book_changed = sync_book()
    print(f"law book from Bars's folder: index.json, anchors.json and {parts} PDFs, {book_changed} new or changed")
    print(f"sustainability.json: {bars_sustainability()} empty shops from Bars's sustainability and housing files")
    print("'keep it a shop' (Bhavini's retail rule, not used) released to:", json.dumps(counts, ensure_ascii=False))
    print("answers now:", json.dumps(dict(ans), ensure_ascii=False))


def site():
    """The folder to publish: index.html at the top (reading app/), every tracked file the app reads under its own path."""
    if OUT.exists():
        shutil.rmtree(OUT)
    files = {}
    page = (APP / "index.html").read_text(encoding="utf-8")
    old = 'const BASE = "";'
    if page.count(old) != 1:
        sys.exit("index.html: the BASE line changed; update build_site.py")
    OUT.mkdir(parents=True)
    page = page.replace(old, 'const BASE = "app/";').replace('src="img/', 'src="app/img/')   # pictures written in the page
    (OUT / "index.html").write_text(page, encoding="utf-8", newline="")
    files["index.html"] = OUT / "index.html"
    rels = bhavini_files() + [f"{BOOK}/index.json", f"{BOOK}/anchors.json"]
    own = sorted(f.relative_to(AL).as_posix() for f in tracked(APP / "data"))   # Alvaro's own data (green, prices, green_city/...)
    rels = rels + [r for r in own if r not in set(rels)]
    for rel in rels:
        src = AL / rel
        if not tracked(src):
            sys.exit(f"not in git yet: Alvaro's files/{rel} (run sync, then commit)")
        files[rel] = src
    index = json.loads((AL / BOOK / "index.json").read_text(encoding="utf-8"))   # the law book's PDFs: local copies, never in git
    missing = [f for f in book_parts(index) if not (AL / BOOK / f).exists()]
    if missing:
        sys.exit(f"law book: {len(missing)} PDFs missing in Alvaro's files/{BOOK}/ ({', '.join(missing[:3])} ...): run sync")
    packed = dict(index, parts=[dict(p, file=p["file"][:-4] + ".json") for p in index["parts"]])   # the host takes no .pdf files:
    (OUT / BOOK / "parts").mkdir(parents=True, exist_ok=True)                                     # each PDF goes as base64 text, decoded by the page
    for p, q in zip(index["parts"], packed["parts"]):
        (OUT / BOOK / q["file"]).write_text(json.dumps(base64.b64encode((AL / BOOK / p["file"]).read_bytes()).decode("ascii")), encoding="ascii")
        files[f"{BOOK}/{q['file']}"] = OUT / BOOK / q["file"]
    (OUT / BOOK / "index.json").write_text(json.dumps(packed, ensure_ascii=False, indent=1), encoding="utf-8")
    files[f"{BOOK}/index.json"] = OUT / BOOK / "index.json"                                       # the site's copy names the .json parts
    # the host takes no .py files and holds at most 512: the plan engine goes inside the worker (self.ENGINE, read by
    # app/py/worker.js) and the accepted / approved facades' openings inside the page (FACOP), so neither adds a file
    worker = (APP / "py" / "worker.js").read_text(encoding="utf-8")
    mods = dict(re.findall(r"(\w+):\s*\"([\w/]+)\"", worker.split("const MODULES", 1)[1].split("};", 1)[0]))
    eng = {m: (AL / d / f"{m}.py").read_text(encoding="utf-8").replace("\r\n", "\n") for m, d in mods.items()}
    (OUT / "app" / "py").mkdir(parents=True, exist_ok=True)
    (OUT / "app" / "py" / "worker.js").write_text("self.ENGINE = " + json.dumps(eng, ensure_ascii=False) + ";\n" + worker, encoding="utf-8")
    files["app/py/worker.js"] = OUT / "app" / "py" / "worker.js"
    for m, d in mods.items():
        files.pop(f"{d}/{m}.py", None)
    fop = APP / "data" / "facade_openings.json"
    if fop.exists():
        line = 'let FACOP = fetch("data/facade_openings.json?v=2").then(r => r.ok ? r.json() : {}).catch(() => ({}));'
        page = (OUT / "index.html").read_text(encoding="utf-8")
        if line not in page:
            sys.exit("index.html: the FACOP line changed; update build_site.py")
        page = page.replace(line, "let FACOP = Promise.resolve(" + json.dumps(json.load(open(fop, encoding="utf-8")), separators=(",", ":")) + ");")
        (OUT / "index.html").write_text(page, encoding="utf-8", newline="")
        files.pop("app/data/facade_openings.json", None)
    photos = sorted((AL / "app" / "facade_photos").glob("img*.json"))   # the facade pop-up's Street View + Catastro pictures:
    if len(photos) == 16:                                                 # local packs, never in git, published with the site
        for f in photos:
            files[f"app/facade_photos/{f.name}"] = f
    else:
        print(f"facade pictures: {len(photos)} of 16 packs in Alvaro's files/app/facade_photos/: the pop-up shows drawings only")
    if len(files) > MAX_FILES:
        sys.exit(f"{len(files)} files: the published site holds at most {MAX_FILES}")
    for served, src in files.items():
        dst = OUT / served
        if dst != src:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    parts, cur, size = [], [], 0                          # the publish list, in parts the publisher accepts
    for served in sorted(files, key=lambda s: (s != "index.html", s)):
        b = (OUT / served).stat().st_size
        if cur and (len(cur) >= 250 or size + b > 60e6):
            parts.append(cur); cur, size = [], 0
        cur.append({"as": served, "path": str(OUT / served)}); size += b
    parts.append(cur)
    (OUT / "files.json").write_text(json.dumps(parts, indent=1), encoding="utf-8")
    total = sum((OUT / s).stat().st_size for s in files)
    print(f"{len(files)} files, {total / 1e6:.1f} MB in {OUT.relative_to(ROOT)}; {len(parts)} publish part(s) in files.json")


ICGC = AL / "0_shared_input" / "icgc_divisions" / "divisions-administratives-v2r2-20260120.zip"   # GeoJSON zip, 30 MB, CC BY 4.0
BCN = (430600.0, 4582400.0)                             # Barcelona's centre (UTM 31N): the detailed coast is kept within 30 km


def _dp(pts, tol):
    """Douglas-Peucker: the fewest points within tol metres of the line."""
    if len(pts) < 4:
        return pts
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < tol:   # a closed ring: split it at its farthest point
        m = max(range(len(pts)), key=lambda k: math.hypot(pts[k][0] - pts[0][0], pts[k][1] - pts[0][1]))
        if 0 < m < len(pts) - 1:
            return _dp(pts[:m + 1], tol)[:-1] + _dp(pts[m:], tol)
    keep = [0, len(pts) - 1]; stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop(); (ax, ay), (bx, by) = pts[i], pts[j]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) or 1.0
        far, fd = None, tol
        for k in range(i + 1, j):
            d = abs((pts[k][0] - ax) * dy - (pts[k][1] - ay) * dx) / L
            if d > fd: far, fd = k, d
        if far is not None:
            keep.append(far); stack += [(i, far), (far, j)]
    return [pts[k] for k in sorted(keep)]


def provinces():
    """data/provinces.json: Catalonia's 4 provinces (outline + name, 1:250,000) and the land (detailed 1:5,000 municipalities
    within 30 km of Barcelona, Catalonia 1:250,000 beyond), so the 2D map can paint the sea as everything outside the land."""
    import zipfile
    sys.path.insert(0, str(AL / "8_report_and_city" / "green_space_access" / "code"))
    from green_access import to_utm31                   # the same projection as the green-space data (UTM 31N, GRS80)
    if not ICGC.exists():
        sys.exit(f"download first: {ICGC.relative_to(ROOT)} (https://datacloud.icgc.cat/datacloud/divisions-administratives/json/)")
    z = zipfile.ZipFile(ICGC)
    def layer(name):
        return json.loads(z.read(f"divisions-administratives-v2r2-{name}-20260120.json"))["features"]
    def rings(geom, tol, r):
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        out = []
        for poly in polys:
            for ring in poly[:1]:                       # outer rings: the land and the provinces have no holes to draw
                lon = [q[0] for q in ring]; lat = [q[1] for q in ring]
                x, y = to_utm31(lat, lon)
                pts = _dp(list(zip(x.tolist(), y.tolist())), tol)
                if len(pts) >= 4:
                    out.append([[round(a / r) * r, round(b / r) * r] for a, b in pts])
        return out
    prov = [{"n": f["properties"]["NOMPROV"], "r": rings(f["geometry"], 50, 10)} for f in layer("provincies-250000")]
    near = []
    for f in layer("municipis-5000"):
        rs = rings(f["geometry"], 2, 1)
        if any(math.hypot(q[0] - BCN[0], q[1] - BCN[1]) < 30000 for r in rs for q in r[::20]):
            near.append({"n": f["properties"]["NOMMUNI"], "r": rs})
    bcn = [r for m in near if m["n"] == "Barcelona" for r in m["r"]]   # Barcelona itself: the app draws its coast from the MUC zones
    far = [r for f in layer("catalunya-250000") for r in rings(f["geometry"], 50, 10)]
    out = {"source": "Institut Cartogràfic i Geològic de Catalunya, Divisions administratives v2.2 (20 Jan 2026), CC BY 4.0",
           "provinces": prov, "land": far, "land_near": [r for m in near if m["n"] != "Barcelona" for r in m["r"]], "bcn": bcn}
    path = APP / "data" / "provinces.json"
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(prov)} provinces, {len(near)} municipalities near Barcelona, {path.stat().st_size / 1e6:.1f} MB in {path.relative_to(ROOT)}")


def footprints():
    """data/footprints/f_<x>_<y>.json (2 x 2 km, holding its 1 km tiles): for the 2D map, every building of the 3D city's tiles as one outline: its Catastro parts
    merged, the light wells inside it filled (exterior rings only), simplified to 0,3 m; with the tallest part's floors and the
    building's facts (the tile's b entry). Same tiles as data/city/; coordinates in decimetres from the tile corner, base64 int16."""
    import base64, glob
    from array import array
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    out_dir = APP / "data" / "footprints"
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("f_*.json"):
        f.unlink()
    nb = npts = 0; blocks = {}
    for path in sorted(glob.glob(str(APP / "data" / "city" / "t_*.json"))):
        t = json.load(open(path, encoding="utf-8"))
        xy = array("h"); xy.frombytes(base64.b64decode(t["xy"]))
        parts, k = {}, 0
        for part, n in enumerate(t["n"]):
            ring = [(xy[k + 2 * i] / 10, xy[k + 2 * i + 1] / 10) for i in range(n)]; k += 2 * n
            parts.setdefault(t["bid"][part], []).append((ring, t["up"][part]))
        B, N, BI, XY = [], [], [], array("h")
        for bi, ps in parts.items():
            polys = [Polygon(r).buffer(0) for r, _ in ps if len(r) >= 3]
            u = unary_union([p for p in polys if not p.is_empty]).buffer(0.05).buffer(-0.05)   # parts that only touch become one
            if u.is_empty:
                continue
            geoms = list(u.geoms) if u.geom_type == "MultiPolygon" else [u]
            B.append(list(t["b"][bi]) + [max(up for _, up in ps)])
            for g in geoms:
                ext = Polygon(g.exterior).simplify(0.3)           # the exterior only: light wells inside the building are filled
                pts = list(ext.exterior.coords)[:-1]
                if len(pts) < 3:
                    continue
                N.append(len(pts)); BI.append(len(B) - 1)
                for x, y in pts:
                    XY.append(int(round(x * 10))); XY.append(int(round(y * 10)))
                npts += len(pts)
            nb += 1
        key = Path(path).stem[2:]; tx, ty = map(int, key.split("_"))
        blocks.setdefault(f"{tx - tx % 2}_{ty - ty % 2}", {})[key] = {"x0": t["x0"], "y0": t["y0"], "b": B, "n": N, "bi": BI,
                                                                    "xy": base64.b64encode(XY.tobytes()).decode()}
    for bk, tiles in blocks.items():                       # one file per 2 x 2 km: the published site holds at most 512 files
        json.dump({"tiles": tiles}, open(out_dir / f"f_{bk}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    size = sum(f.stat().st_size for f in out_dir.glob("f_*.json"))
    print(f"{nb} buildings, {npts} points, {size / 1e6:.1f} MB in {out_dir.relative_to(ROOT)}")


def cities():
    import base64, time, urllib.parse, urllib.request
    import numpy as np, shapely
    raw = AL / "0_shared_input" / "osm_cities"; raw.mkdir(parents=True, exist_ok=True)
    G, out = 400, []
    def grid(polys, r):                                    # polys in metres from the centre; cell centres inside any of them
        m = np.zeros((G, G), bool); c = 2 * r / G; at = (np.arange(G) + 0.5) * c - r
        for p in polys:
            if len(p) < 3: continue
            g = shapely.Polygon(p)
            if not g.is_valid: g = g.buffer(0)
            x0, y0, x1, y1 = g.bounds if not g.is_empty else (0, 0, 0, 0)
            i0, i1 = np.searchsorted(at, [x0, x1]); j0, j1 = np.searchsorted(at, [y0, y1])
            if i1 <= i0 or j1 <= j0: continue
            X, Y = np.meshgrid(at[i0:i1], at[j0:j1]); m[j0:j1, i0:i1] |= shapely.contains_xy(g, X, Y)
        X, Y = np.meshgrid(at, at); m &= X * X + Y * Y < r * r
        return m
    cx, cy, r = 429560.0, 4582780.0, 800                   # Barcelona: the Eixample and the Diagonal (ETRS89 UTM 31N)
    polys = []
    for path in sorted((APP / "data" / "city").glob("t_*.json")):
        t = json.load(open(path, encoding="utf-8"))
        if abs(t["x0"] + 500 - cx) > r + 600 or abs(t["y0"] + 500 - cy) > r + 600: continue
        xy = np.frombuffer(base64.b64decode(t["xy"]), "<i2").reshape(-1, 2) / 10.0; k = 0
        for n, up in zip(t["n"], t["up"]):
            if up >= 3: polys.append([(t["x0"] + x - cx, t["y0"] + y - cy) for x, y in xy[k:k + n]])   # low patio buildings left out: the courtyards show
            k += n
    out.append({"id": "barcelona", "r": r, "x": cx, "y": cy, "m": grid(polys, r)})
    for cid, lat, lon, r in [("paris", 48.8738, 2.2950, 800), ("newyork_cpc", 40.7812, -73.9665, 1500), ("mumbai", 18.9330, 72.8290, 1200)]:
        f = raw / f"{cid}.json"
        for _ in range(5):
            if f.exists() and f.stat().st_size > 20000: break
            q = f'[out:json][timeout:110];way["building"](around:{r + 120},{lat},{lon});out geom;'
            try:
                rq = urllib.request.Request("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode(), {"User-Agent": "research-script/1.0"})
                f.write_bytes(urllib.request.urlopen(rq, timeout=150).read())
            except Exception as e:
                print(cid, e); time.sleep(20)
        kx, ky = 111320 * math.cos(math.radians(lat)), 110574
        polys = []
        for e in json.load(open(f, encoding="utf-8"))["elements"]:
            tg = e.get("tags", {})
            if "building" not in tg: continue
            if tg.get("location") == "underground" or str(tg.get("layer", "0")).lstrip("-").isdigit() and int(tg.get("layer", "0")) < 0: continue   # e.g. metro stations under the Étoile
            for g in [e["geometry"]] if "geometry" in e else [m["geometry"] for m in e.get("members", []) if m.get("role") == "outer" and "geometry" in m]:
                polys.append([((p["lon"] - lon) * kx, (p["lat"] - lat) * ky) for p in g if p])
        c = {"id": cid, "r": r, "m": grid(polys, r)}
        out.append(c)
    for c in out:
        print(c["id"], c["r"], int(c["m"].sum()), "cells built"); c["bits"] = base64.b64encode(np.packbits(c.pop("m"), axis=None).tobytes()).decode()
    json.dump({"source": "Barcelona: Catastro buildings (the app's 3D city); the others: (c) OpenStreetMap contributors, ODbL 1.0", "grid": G,
               "cols": "rows south to north, west to east, 1 = built", "cities": out}, open(APP / "data" / "cities.json", "w", encoding="utf-8"), separators=(",", ":"))


NOISE_URL = ("https://opendata-ajuntament.barcelona.cat/data/dataset/8aeb17f9-651a-42e0-9e6d-9f4a55a5b2ea/"
             "resource/96d801d9-f2a5-495f-87cb-e02bce890102/download/2017_facanes_mapa_estrategic_soroll_bcn.gpkg")
NOISE_BANDS = [45, 50, 55, 60, 65, 70]                  # dB(A) Ln: < 45, 45-50 ... 65-70, >= 70 (the official map's 5 dB steps)
STREET_PX, STREET_ALPHA = 7, 120                        # 7 px = 28 m each side (the Diagonal is about 50 m); streets at 47 % opacity
NOISE_COLS = ["#b8e186", "#7fbc41", "#fee08b", "#fdae61", "#f46d43", "#d73027", "#8e0152"]   # quiet green to loud purple
ZONES_URL = ("https://opendata-ajuntament.barcelona.cat/data/dataset/ee4c2a18-92a6-4513-8d41-f5ae7d28a4ae/resource/"
             "3e13282a-6d41-446c-953c-08e04db658fd/download/2022_capacitat_trams_mapa_estrategic_soroll_bcn.csv")
# Decret 176/2009 annex A quality targets (Ld, Le, Ln, dB(A)) by acoustic zone; ZUT from the OMA 2022: copied from Bars's 11_noise/code/noise.py
NOISE_ZONES = {"A2": (55, 55, 45), "A3": (57, 57, 47), "A4": (60, 60, 50), "B1": (65, 65, 55), "B2": (65, 65, 55), "B3": (65, 65, 55),
               "C1": (68, 68, 58), "ZUT": (55, 55, 45)}


def noise():
    """data/noise_map.png + its corners in data/noise_map.json: every facade of the Strategic Noise Map 2017 drawn by its
    night level (5 dB steps, quiet first so the loud facades stay on top), 4 m a pixel, the streets between them in a paler
    shade of their facades, transparent elsewhere. A picture,
    not lines: the 991,000 facade lines would weigh 24 MB."""
    import sqlite3, urllib.request
    from shapely import wkb
    from PIL import Image, ImageDraw
    raw = AL / "0_shared_input" / "noise_bcn"; raw.mkdir(parents=True, exist_ok=True)
    gp = raw / "2017_facanes_mapa_estrategic_soroll_bcn.gpkg"
    if not gp.exists():
        urllib.request.urlretrieve(NOISE_URL, gp)
    con = sqlite3.connect(gp)
    t = con.execute("select table_name from gpkg_contents where data_type='features'").fetchone()[0]
    bands = [[] for _ in range(len(NOISE_BANDS) + 1)]
    x0 = y0 = 1e9; x1 = y1 = -1e9
    for blob, ln in con.execute(f'select geom, Total_Ln from "{t}"'):
        if not blob or ln is None or ln <= 0:
            continue
        env = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(blob[3] >> 1) & 7]
        g = wkb.loads(bytes(blob[8 + env:]))
        for part in getattr(g, "geoms", [g]):
            c = list(part.coords)
            bands[sum(ln >= v for v in NOISE_BANDS)].append(c)
            for x, y, *_ in c:
                x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
    M = 4.0                                              # metres a pixel
    x0, y0, x1, y1 = math.floor(x0 / 100) * 100, math.floor(y0 / 100) * 100, math.ceil(x1 / 100) * 100, math.ceil(y1 / 100) * 100
    W, H = int((x1 - x0) / M), int((y1 - y0) / M)
    im = Image.new("P", (W, H), 0)
    im.putpalette([0, 0, 0] + sum((list(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in NOISE_COLS), []))
    d = ImageDraw.Draw(im)
    for b, lines in enumerate(bands):
        for c in lines:
            d.line([((x - x0) / M, (y1 - y) / M) for x, y, *_ in c], fill=b + 1, width=2)
    # the streets (Alvaro, 9 Dec): open ground (not a building of the 2D map's footprints) within STREET_PX pixels of a facade
    # takes the colour of the nearest facade, the louder winning, paler than the facades; parks and squares farther off stay clear
    import base64, numpy as np
    from array import array
    a = np.array(im, dtype=np.uint8)
    blds = Image.new("1", (W, H), 0); db = ImageDraw.Draw(blds)
    for f in sorted((APP / "data" / "footprints").glob("f_*.json")):
        for t in json.load(open(f, encoding="utf-8"))["tiles"].values():
            xy = array("h"); xy.frombytes(base64.b64decode(t["xy"])); k = 0
            for n in t["n"]:
                ring = [((t["x0"] + xy[k + 2 * i] / 10 - x0) / M, (y1 - t["y0"] - xy[k + 2 * i + 1] / 10) / M) for i in range(n)]; k += 2 * n
                if n >= 3: db.polygon(ring, fill=1)
    free = ~np.array(blds, dtype=bool) & (a == 0)
    cur = a.copy()
    for _ in range(STREET_PX):
        p = np.pad(cur, 1)
        nb = np.max([p[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)
        grow = free & (cur == 0) & (nb > 0)
        cur[grow] = np.where(nb[grow] > 7, nb[grow] - 7, nb[grow])
    street = free & (cur > 0)
    a[street] = cur[street] + 7                           # palette 8-14: the street shades of bands 1-7
    im = Image.fromarray(a, "P")
    pal = [0, 0, 0] + sum((list(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in NOISE_COLS), [])
    im.putpalette(pal + pal[3:])
    im.save(APP / "data" / "noise_map.png", optimize=True, transparency=bytes([0] + [255] * 7 + [STREET_ALPHA] * 7))
    json.dump({"source": "Ajuntament de Barcelona, Mapa Estratègic de Soroll 2017, noise by facade (Open Data BCN), CC BY 4.0",
               "metric": "Total_Ln, night (23-7 h), dB(A)", "bands": NOISE_BANDS, "colours": NOISE_COLS,
               "box": [x0, y0, x1, y1], "m_per_px": M, "lines": sum(map(len, bands))},
              open(APP / "data" / "noise_map.json", "w", encoding="utf-8"), separators=(",", ":"))
    print(f"{sum(map(len, bands))} facade lines, {W} x {H} px, {(APP / 'data' / 'noise_map.png').stat().st_size / 1e6:.1f} MB")
    noise_tiles()                                            # the same lines for the map zoomed in, back into noise_map.json

def noise_tiles():
    """data/noise_map.json "tiles" (run after noise, which rewrites that file): the same facade lines as noise_map.png, as lines, for the 2D map zoomed in (the picture
    is 4 m a pixel and turns into squares up close). One entry per 1 km tile:
    x0, y0 (tile corner), b = night band of each line (one digit, 0 = quiet .. 6 = loud), n = points per line (bytes,
    base64), xy = points in decimetres from the corner (int16, base64). Quiet lines first, so loud ones are drawn on top."""
    import sqlite3, base64, shutil
    from array import array
    from shapely import wkb, force_2d
    from shapely.ops import linemerge
    gp = AL / "0_shared_input" / "noise_bcn" / "2017_facanes_mapa_estrategic_soroll_bcn.gpkg"
    if not gp.exists():
        import urllib.request
        gp.parent.mkdir(parents=True, exist_ok=True); urllib.request.urlretrieve(NOISE_URL, gp)
    con = sqlite3.connect(gp)
    t = con.execute("select table_name from gpkg_contents where data_type='features'").fetchone()[0]
    tiles = {}
    for blob, ln in con.execute(f'select geom, Total_Ln from "{t}"'):
        if not blob or ln is None or ln <= 0:
            continue
        env = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(blob[3] >> 1) & 7]
        g = force_2d(wkb.loads(bytes(blob[8 + env:])))
        band = sum(ln >= v for v in NOISE_BANDS)
        if g.geom_type == "MultiLineString":                     # each facade comes as many tiny pieces: one line again
            g = linemerge(g)
        g = g.simplify(0.3)                                      # points closer than 30 cm to the line add nothing on screen
        for part in getattr(g, "geoms", [g]):
            c = [(x, y) for x, y, *_ in part.coords]
            if len(c) < 2:
                continue
            for i in range(0, len(c) - 1, 254):                  # n is one byte: long lines split
                seg = c[i:i + 255]
                mx = sum(p[0] for p in seg) / len(seg); my = sum(p[1] for p in seg) / len(seg)
                tiles.setdefault((int(mx // 1000), int(my // 1000)), []).append((band, seg))
    out = APP / "data" / "noise"                               # old layout (one file per 4 km): removed, the site holds at most 512 files
    if out.exists():
        shutil.rmtree(out)
    blocks = {}
    for (tx, ty), lines in tiles.items():
        lines.sort(key=lambda l: l[0])
        x0, y0 = tx * 1000 - 500, ty * 1000 - 500                # corner 500 m outside: lines that stick out still fit in int16
        n, xy = array("B"), array("h")
        for band, seg in lines:
            n.append(len(seg))
            for x, y in seg:
                xy.append(max(-32768, min(32767, round((x - x0) * 10)))); xy.append(max(-32768, min(32767, round((y - y0) * 10))))
        blocks.setdefault((tx // 4 * 4, ty // 4 * 4), {})[f"{tx}_{ty}"] = {
            "x0": x0, "y0": y0, "b": "".join(str(b) for b, _ in lines),
            "n": base64.b64encode(n.tobytes()).decode(), "xy": base64.b64encode(xy.tobytes()).decode()}
    (APP / "data" / "noise_lines.json").unlink(missing_ok=True)
    f = APP / "data" / "noise_map.json"                        # inside the picture's own file: the published site is at its 512-file limit
    j = json.load(open(f, encoding="utf-8"))
    j["tiles"] = {k: v for ts in blocks.values() for k, v in ts.items()}
    json.dump(j, open(f, "w", encoding="utf-8"), separators=(",", ":"))
    print(f"{sum(map(len, tiles.values()))} lines, {len(tiles)} tiles, {f.stat().st_size / 1e6:.1f} MB")

def noise_streets():
    """data/noise_streets.json for the Noise card's street map (Alvaro, 11 Dec): every street section of the Ajuntament's
    acoustic capacity map 2022 with its noise class against its own target (Decret 176/2009 annex A, the same zone table as
    Bars's 11_noise/code/noise.py), and street-name anchors from OpenStreetMap. A section's level: the 75th percentile of the
    2017 facade levels (Ld, Ln) whose midpoint is within 30 m of it, our assumption, not law; the class is the louder of day
    and night over the target, in the same steps as the map's 'Noise' colours (meets / 0-5 / 5-10 / 10-20 / > 20 dB over)."""
    import sqlite3, statistics, urllib.request
    from shapely import wkb
    raw = AL / "0_shared_input" / "noise_bcn"
    zp = raw / "2022_capacitat_trams_mapa_estrategic_soroll_bcn.csv"
    if not zp.exists():
        urllib.request.urlretrieve(ZONES_URL, zp)
    csv.field_size_limit(10 ** 9)
    secs, grid = [], defaultdict(list)
    for r in csv.DictReader(open(zp, encoding="utf-8-sig")):
        for part in re.findall(r"\(([^()]+)\)", r["WKT"]):
            pts = [tuple(float(v) for v in p.split()[:2]) for p in part.split(",")]
            if len(pts) < 2: continue
            j = len(secs); secs.append([pts, r["CAPACITAT"].strip(), [], []])
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                for gx in range(int(min(x1, x2) // 50), int(max(x1, x2) // 50) + 1):
                    for gy in range(int(min(y1, y2) // 50), int(max(y1, y2) // 50) + 1):
                        grid[(gx, gy)].append(j)
    def dist(px, py, a, b):
        (x1, y1), (x2, y2) = a, b; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
        return math.hypot(px - x1 - t * dx, py - y1 - t * dy)
    con = sqlite3.connect(raw / "2017_facanes_mapa_estrategic_soroll_bcn.gpkg")
    t = con.execute("select table_name from gpkg_contents where data_type='features'").fetchone()[0]
    for blob, ld, ln in con.execute(f'select geom, Total_Ld, Total_Ln from "{t}"'):
        if not blob or ln is None or ln <= 0 or ld is None:
            continue
        env = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(blob[3] >> 1) & 7]
        c = wkb.loads(bytes(blob[8 + env:])).centroid
        if c.is_empty: continue
        px, py = c.x, c.y
        best, bd = None, 30.0
        for j in {j for dx in (-1, 0, 1) for dy in (-1, 0, 1) for j in grid.get((int(px // 50) + dx, int(py // 50) + dy), ())}:
            pts = secs[j][0]
            d = min(dist(px, py, a, b) for a, b in zip(pts, pts[1:]))
            if d < bd: best, bd = j, d
        if best is not None:
            secs[best][2].append(ld); secs[best][3].append(ln)
    q75 = lambda v: statistics.quantiles(v, n=4)[2] if len(v) > 1 else v[0]
    KEYS = ["g", "w", "o", "b", "x", "n"]; out = []; nk = defaultdict(int)
    for pts, z, lds, lns in secs:
        tg = NOISE_ZONES.get(z)
        if not tg or not lds: k = 5
        else:
            o = max(q75(lds) - tg[0], q75(lns) - tg[2])
            k = 0 if o <= 0 else 1 if o <= 5 else 2 if o <= 10 else 3 if o <= 20 else 4
        nk[KEYS[k]] += 1
        xy = [(round(x), round(y)) for x, y in pts]
        flat = [k, xy[0][0], xy[0][1]] + [v for (a, b), (c, d) in zip(xy, xy[1:]) for v in (c - a, d - b)]
        out.append(flat)
    # street names: OpenStreetMap ways with a name, cut every 70 m into label anchors [name, x, y, angle in degrees]
    osm = AL / "8_report_and_city" / "green_space_access" / "input" / "osm_raw" / "streets.json"
    import numpy as np
    sys.path.insert(0, str(AL / "8_report_and_city" / "green_space_access" / "code"))
    from green_access import to_utm31
    names, idx, lab = [], {}, []
    for w in json.load(open(osm, encoding="utf-8"))["elements"]:
        n = (w.get("tags") or {}).get("name"); g = w.get("geometry")
        if not n or not g or w["tags"].get("highway") in ("footway", "path", "steps", "cycleway", "service", "track"): continue
        X, Y = to_utm31([p["lat"] for p in g], [p["lon"] for p in g])
        acc = 35.0
        for x1, y1, x2, y2 in zip(X, Y, X[1:], Y[1:]):
            L = math.hypot(x2 - x1, y2 - y1); s = 0.0
            while acc <= s + L and L > 0:
                f = (acc - s) / L
                a = math.degrees(math.atan2(-(y2 - y1), x2 - x1))
                a = a + 180 if a > 90 else a - 180 if a < -90 else a
                if n not in idx: idx[n] = len(names); names.append(n)
                lab.append([idx[n], round(x1 + f * (x2 - x1)), round(y1 + f * (y2 - y1)), round(a)])
                acc += 70.0
            acc -= L
    json.dump({"source": "Ajuntament de Barcelona: acoustic capacity map 2022 by street section and Strategic Noise Map 2017 by "
                         "facade (Open Data BCN), CC BY 4.0. Street names: OpenStreetMap contributors, ODbL.",
               "method": "class = the louder of day and night over the section's Decret 176/2009 target; level = 75th percentile "
                         "of the facades within 30 m (our assumption, not law)",
               "keys": KEYS, "zones": NOISE_ZONES, "s": out, "names": names, "lab": lab},
              open(APP / "data" / "noise_streets.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"{len(out)} sections {dict(nk)}, {len(lab)} name anchors, {(APP / 'data' / 'noise_streets.json').stat().st_size / 1e6:.1f} MB")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "site"
    {"sync": sync, "site": site, "provinces": provinces, "footprints": footprints, "cities": cities, "noise": noise, "noise_tiles": noise_tiles, "noise_streets": noise_streets}.get(cmd, lambda: sys.exit("commands: sync, site, provinces, footprints, cities, noise, noise_tiles, noise_streets"))()
