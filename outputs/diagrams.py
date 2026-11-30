"""The pipeline diagrams, in one file. Each writes one self-contained page (an SVG diagram and a key table) next to it:
  nomad       -> outputs/nomad_pipeline.html        NOMAD: every source, store, script and website file
  miratuzona  -> outputs/miratuzona_pipeline.html   MiraTuZona, reverse-engineered from its public site (22 Nov 2026)
Edit the NODES / EDGES lists inside a diagram's function and run again (no name: both):
  python outputs/diagrams.py [nomad | miratuzona]
Nothing is published: the pages stay on this computer until the team decides.
"""
import html
import pathlib
import sys
import textwrap

HERE = pathlib.Path(__file__).resolve().parent


# ======================================================================================================================
# NOMAD (was make_pipeline_diagram.py)
# NOMAD - the pipeline diagram: every source, store, script and website file, and how data flows between them.
#
# Writes outputs/nomad_pipeline.html (one self-contained page: an SVG diagram and a key table).
# Edit the NODES / EDGES lists below and run again:   python outputs/make_pipeline_diagram.py
# Nothing is published: the page stays on this computer until the team decides.
# ======================================================================================================================

def nomad():
    OUT = HERE / "nomad_pipeline.html"

    # ---------------------------------------------------------------- geometry
    VW = 1590                      # diagram width (SVG units)
    X0, CW, G = 100, 200, 16       # first column x, column width, gap
    COLS = "ABCDEF"
    RAILX, RAILW = 1396, 180       # checks rail on the right

    LANES = {  # column -> (name, css colour token)
        "A": ("Shops & zoning", "--lA"),
        "B": ("Buildings", "--lB"),
        "C": ("City context", "--lC"),
        "D": ("Rule cards", "--lD"),
        "E": ("The law book", "--lE"),
        "F": ("Daylight", "--lF"),
    }

    BANDS = [  # key, label, sub-label
        ("collect", "Collect", "official sources"),
        ("store", "Store", "raw data"),
        ("build", "Build", "scripts"),
        ("results", "Results", "kept in git"),
        ("assemble", "Assemble", "site data"),
        ("website", "Website", "04_Website"),
        ("serve", "Serve", "open & publish"),
        ("use", "Use", "what people see"),
    ]


    def colx(c):
        return X0 + COLS.index(c) * (CW + G)


    # ---------------------------------------------------------------- the nodes
    # kind: source | local (store, not in git) | git (store, in git) | func | files (website) | serve | use | check
    # cols: "A" or "DE" (span). path: full path or address for the key table. does: one line for the key table.
    NODES = [
        # COLLECT
        dict(id="S1", band="collect", cols="A", kind="source", title="Cens de locals en planta baixa 2024",
             body="Ajuntament de Barcelona, Open Data BCN. Every ground-floor premises; 6,149 empty.", chip="CC BY 4.0",
             path="opendata-ajuntament.barcelona.cat", does="Where every empty shop is: door point, address, status, cadastral reference."),
        dict(id="S2", band="collect", cols="A", kind="source", title="MUC · Qualificació",
             body="Generalitat de Catalunya, ArcGIS service via DIBA. Zone polygons, Jan 2023.", chip="open data · attribution",
             path="gissrv.diba.cat/arcgis/rest/services/CARTOBASE/MUC/MapServer/1", does="The urban zone (PGM key) each premises stands in."),
        dict(id="S3", band="collect", cols="B", kind="source", title="Catastro INSPIRE Buildings",
             body="Dirección General del Catastro, Barcelona 08900. Footprints, parts, floors, use.", chip="INSPIRE · transformed only",
             path="catastro.hacienda.gob.es/INSPIRE/Buildings/08/08900-BARCELONA", does="Every building's outline, parts and floor counts."),
        dict(id="S4", band="collect", cols="B", kind="source", title="Catastro CAT file",
             body="Sede Electrónica, registered download. Units: floor, door, use, m².", chip="never online as original",
             path="Sede Electrónica del Catastro (login)", does="Built area of each unit, for the shop's shape and its Annex 4 group."),
        dict(id="S5", band="collect", cols="C", kind="source", title="Open Data BCN context",
             body="Street, zone and park trees (Arbrat). The 10 district boundaries.", chip="CC BY 4.0",
             path="opendata-ajuntament.barcelona.cat", does="Trees for the 3D city; district borders for For the city."),
        dict(id="S6", band="collect", cols="DE", kind="source", title="Official law texts",
             body="BOE open-data API (CTE Part I, LOE, TRLSRU, Ley 12/2023, LPH) · codigotecnico.org (DB-HS, SUA, SI, HR, HE) · "
                  "Portal Jurídic de Catalunya (Decret 141/2012) · Agència de l'Habitatge · RPUC (PGM / MPGM scans) · AMB · "
                  "Ajuntament guide (linked only)", chip="public legal texts · cited by article",
             path="boe.es · codigotecnico.org · portaljuridic.gencat.cat · RPUC · AMB · Ajuntament",
             does="The 22 official documents NOMAD checks against."),
        dict(id="S7", band="collect", cols="F", kind="source", title="TMYx weather file",
             body="climate.onebuilding.org, Barcelona 081800. Median outdoor diffuse daylight.", chip="no licence stated · not shared",
             path="climate.onebuilding.org", does="Barcelona's sky, to turn lux into a daylight factor."),
        dict(id="S8", band="collect", cols="F", kind="source", title="EN 17037",
             body="Daylight standard: 300 lx over 50 % and 100 lx over 95 % of the room.", chip="European standard",
             path="EN 17037 (daylight in buildings)", does="The daylight targets the shops are measured against."),

        # STORE
        dict(id="D1", band="store", cols="A", kind="local", title="data/barcelona/", folder="nomad/02_Code/",
             body="census CSV · MUC zoning cache (geojson)",
             path="nomad/02_Code/data/barcelona/{census,zoning}/", does="Raw census and the cached zone polygons."),
        dict(id="D2", band="store", cols="B", kind="local", title="data/…/catastro/", folder="nomad/02_Code/",
             body="INSPIRE zip (read in place) · buildings.json.gz · CAT file 08900U_….CAT.gz",
             path="nomad/02_Code/data/barcelona/catastro/", does="Catastro buildings and the CAT file (licence: never committed)."),
        dict(id="D3", band="store", cols="D", kind="local", title="data/<level>/", folder="nomad/02_Code/",
             body="national · catalonia · pgm · barcelona chunks → rulebook.jsonl (2,470 pieces)",
             path="nomad/02_Code/data/{national,catalonia,pgm,barcelona}/, data/rulebook.jsonl", does="The law texts cut into articles."),
        dict(id="D4", band="store", cols="E", kind="git", title="sources.lock.json", folder="04_Website/rulebook/",
             body="Pinned URL, version date and 2 fingerprints for each law.",
             path="nomad/04_Website/rulebook/sources.lock.json", does="Which version of each law NOMAD uses. Never edited by hand."),
        dict(id="D5", band="store", cols="F", kind="local", title="TMYx .epw", folder="data/ (gitignored)",
             body="ESP_CT_Barcelona.081800_TMYx",
             path="data/ESP_CT_Barcelona.081800_TMYx/", does="The weather file, kept off git."),

        # BUILD - lane A
        dict(id="F1", band="build", cols="A", kind="func", title="zoning.py", folder="02_Code/src/zoning/",
             body="Each door → the zone it stands in. PGM art. 225.7 gate: YES · CHECK · NO.",
             path="nomad/02_Code/src/zoning/zoning.py", does="Gives each empty premises its zone and the zoning answer."),
        dict(id="F2", band="build", cols="A", kind="func", title="avoid.py", folder="02_Code/src/check/",
             body="One answer per premises. Street life = everyday retail within 100 m.",
             path="nomad/02_Code/src/check/avoid.py", does="Not allowed / keep it a shop / candidate, first reason that applies."),
        # lane B
        dict(id="F3", band="build", cols="B", kind="func", title="catastro_buildings.py", folder="02_Code/src/building/",
             body="Reads the INSPIRE zip → buildings.json.gz.",
             path="nomad/02_Code/src/building/catastro_buildings.py", does="Turns the Catastro GML into one buildings file."),
        dict(id="F4", band="build", cols="B", kind="func", title="real_shops.py", folder="02_Code/src/building/",
             body="Ground-floor outline and street façade → shells.json.",
             path="nomad/02_Code/src/building/real_shops.py", does="The shape and façades of each empty shop's building."),
        dict(id="F5", band="build", cols="B", kind="func", title="warehouses.py", folder="02_Code/src/zoning/",
             body="Whole buildings with no homes: naus, retail, offices.",
             path="nomad/02_Code/src/zoning/warehouses.py", does="Empty whole buildings that could become homes."),
        dict(id="F6", band="build", cols="B", kind="func", title="catastro_site.py", folder="02_Code/src/zoning/",
             body="The building of each shop, for 2D and 3D.",
             path="nomad/02_Code/src/zoning/catastro_site.py", does="Writes data/catastro/b_*.json for Find your shop."),
        dict(id="F7", band="build", cols="B", kind="func", title="shop_data.py", folder="tools/",
             body="Units, doors, shop shapes and facts, from the CAT file.",
             path="tools/shop_data.py", does="Shop shapes (rule A/B), doors and building facts; team copy in 06_Results."),
        dict(id="F8", band="build", cols="B", kind="func", title="annex4_grup.py", folder="tools/",
             body="Decret 141 Annex 4: Grup B, C or D for each shop.",
             path="tools/annex4_grup.py", does="Shop area ÷ building area → conversion group."),
        # lane C
        dict(id="F9", band="build", cols="C", kind="func", title="districts.py", folder="tools/",
             body="The 10 district rings, simplified to 1 m.",
             path="tools/districts.py", does="Writes data/districts.json."),
        dict(id="F10", band="build", cols="C", kind="func", title="add_trees.py", folder="tools/",
             body="Puts Barcelona's trees into the 3D city tiles.",
             path="tools/add_trees.py", does="Adds the trees layer to data/city/ tiles."),
        # lane D
        dict(id="F11", band="build", cols="D", kind="func", title="fetch_*.py", folder="02_Code/src/collect/",
             body="BOE, CTE, Catalonia, PGM (OCR: ocr_pgm.py), BCN guide → chunks by article.",
             path="nomad/02_Code/src/collect/fetch_{national,cte_db,catalonia,pgm,bcn_guide}.py, ocr_pgm.py",
             does="Downloads and reads each law, cut at its articles."),
        dict(id="F12", band="build", cols="D", kind="func", title="build_rulebook.py", folder="02_Code/src/collect/",
             body="Merges every chunk into one rulebook.",
             path="nomad/02_Code/src/collect/build_rulebook.py", does="Writes data/rulebook.jsonl."),
        dict(id="F13", band="build", cols="D", kind="func", title="build_rules.py", folder="02_Code/src/rules/",
             body="16 rule cards: value, article, the exact sentence.",
             path="nomad/02_Code/src/rules/build_rules.py", does="Writes rules.json with self-checks (schema, quote, value)."),
        dict(id="F14", band="build", cols="D", kind="func", title="annex4_cards.py", folder="tools/",
             body="Who each Decret 141 card applies to (conversions, Annex 4).",
             path="tools/annex4_cards.py", does="Adds scope, pages and annex4.json. No value changes."),
        # lane E
        dict(id="F15", band="build", cols="E", kind="func", title="get_rulebook.py", folder="tools/",
             body="Downloads the pinned PDFs (not in git). --check lists changed articles.",
             path="tools/get_rulebook.py", does="Gets the law PDFs at their pinned version; --accept only with consent."),
        dict(id="F16", band="build", cols="E", kind="func", title="compile_rulebook.py", folder="02_Code/src/rulebook/",
             body="22 official PDFs → one book: index, bookmarks, page numbers, OCR layer.",
             path="nomad/02_Code/src/rulebook/compile_rulebook.py", does="Builds The laws' pages."),
        # lane F
        dict(id="F17", band="build", cols="F", kind="func", title="shops_from_catastro.py", folder="exp1_daylight/",
             body="Census + Catastro → real shop variants.",
             path="exp1_daylight/shops_from_catastro.py", does="Real empty shops as daylight variants."),
        dict(id="F18", band="build", cols="F", kind="func", title="make_variants.py", folder="exp1_daylight/",
             body="Latin hypercube sampling: 80 shop variants.",
             path="exp1_daylight/make_variants.py, make_variants_v2.py", does="Writes variants.csv for Grasshopper."),
        dict(id="F19", band="build", cols="F", kind="func", title="daylight_shops.gh", folder="exp1_daylight/ · Rhino",
             body="Grasshopper + Ladybug / Honeybee: Radiance sensor grid. By Bars.",
             path="exp1_daylight/daylight_shops.gh, daylight_v0.gh, daylight_v0.3dm", does="Simulates the daylight of each variant and real shop."),
        dict(id="F20", band="build", cols="F", kind="func", title="daylight_threshold.py", folder="exp1_daylight/",
             body="EN 17037 lux targets → daylight factor for Barcelona.",
             path="exp1_daylight/daylight_threshold.py", does="Writes daylight_thresholds.json."),

        # RESULTS (in git)
        dict(id="R1", band="results", cols="A", kind="git", title="06_Results/", folder="nomad/",
             body="zoning/ · avoid/ · eval/ · plan_reading/ · dashboard/ · shops_doors_facts/ (team copy)",
             path="nomad/06_Results/", does="The result files build_site.py reads."),
        dict(id="R2", band="results", cols="D", kind="git", title="rules/ · eval/", folder="07_Rules_and_evaluation/",
             body="rules/rules.json (16 cards) · rules/annex4.json · eval/golden_set.csv",
             path="nomad/07_Rules_and_evaluation/", does="The rule cards, the Annex 4 note and the golden set."),
        dict(id="R3", band="results", cols="F", kind="git", title="exp1_daylight/", folder="results",
             body="results.csv · results_shops.csv (5 real shops) · daylight_thresholds.json",
             path="exp1_daylight/*.csv, daylight_thresholds.json", does="The Radiance results."),

        # ASSEMBLE
        dict(id="F21", band="assemble", cols="A", kind="func", title="build_site.py", folder="02_Code/src/app/",
             body="Gathers result files, nothing typed in. Also reads buildings + MUC for the 3D city.",
             path="nomad/02_Code/src/app/build_site.py", does="Writes nomad.json, premises.json, basemap.json and data/city/."),
        dict(id="F22", band="assemble", cols="F", kind="func", title="daylight_validated.py", folder="tools/",
             body="Lit depth of the 5 simulated shops. No prediction model.",
             path="tools/daylight_validated.py", does="Writes data/daylight_validated.json."),

        # WEBSITE files
        dict(id="W1", band="website", cols="A", kind="files", files=[
            ("data/premises.json", "6,149 empty premises: zone, street life"),
            ("data/basemap.json", "Barcelona's zones, merged, 3 m")],
             path="nomad/04_Website/data/premises.json, basemap.json", does="The empty shops and the zone map."),
        dict(id="W2", band="website", cols="B", kind="files", files=[
            ("data/catastro/b_*.json", "each shop's building (100 files)"),
            ("data/warehouses.json", "empty whole buildings"),
            ("data/annex4_grup.json", "Grup B / C / D per shop")],
             path="nomad/04_Website/data/catastro/, warehouses.json, annex4_grup.json", does="Building data, transformed for the Catastro licence."),
        dict(id="W3", band="website", cols="C", kind="files", files=[
            ("data/city/", "index, layers, 1 km tiles, trees"),
            ("data/districts.json", "the 10 districts")],
             path="nomad/04_Website/data/city/, districts.json", does="The 3D city and the district borders."),
        dict(id="W4", band="website", cols="D", kind="files", files=[
            ("data/nomad.json", "rule cards, experiments, golden set")],
             path="nomad/04_Website/data/nomad.json", does="Everything the Research pages show."),
        dict(id="W5", band="website", cols="E", kind="files", files=[
            ("rulebook/index.json", "index, versions, anchors"),
            ("rulebook/parts/", "the book's pages, built on your computer (gitignored)")],
             path="nomad/04_Website/rulebook/", does="The book of laws."),
        dict(id="W6", band="website", cols="F", kind="files", files=[
            ("data/daylight_", ""),
            ("validated.json", "5 shops simulated in Radiance")],
             path="nomad/04_Website/data/daylight_validated.json", does="Daylight shown for 2 shops in Find your shop."),

        # SERVE
        dict(id="X1", band="serve", cols="AB", kind="serve", title="python serve.py",
             body="Serves the site at http://localhost:8000. The first run calls get_rulebook.py to build the law pages (~190 MB).",
             path="serve.py", does="Opens the website on your computer."),
        dict(id="X2", band="serve", cols="CD", kind="serve", title="index.html",
             body="The whole website in one page. It loads files from data/ and rulebook/ as you use it.",
             path="nomad/04_Website/index.html", does="The product."),
        dict(id="X3", band="serve", cols="EF", kind="publish", title="Publish (standing rule)",
             body="Only from main, only after a PR is merged, only to the team's artifact MBLnc4q9R1XusSQQyjkvYX.",
             path="https://claude.ai/artifact/MBLnc4q9R1XusSQQyjkvYX", does="The shared website. Never from a branch."),

        # USE
        dict(id="U1", band="use", kind="use", title="Find your shop", body="Zone, why, category, street life, building in 2D and 3D",
             path="index.html · Find your shop", does="Reads W1, W2, W6."),
        dict(id="U2", band="use", kind="use", title="The map", body="Every empty shop by zone or category; warehouses",
             path="index.html · The map", does="Reads W1, W2."),
        dict(id="U3", band="use", kind="use", title="Saved · PDF report", body="Shops side by side; one-page report with sources",
             path="index.html · Saved", does="Made in the page."),
        dict(id="U4", band="use", kind="use", title="For the city", body="Candidate · risky · zoning doesn't allow, by district",
             path="index.html · For the city", does="Reads W1, W2, W3."),
        dict(id="U5", band="use", kind="use", title="City in 3D", body="Buildings from floor counts, trees, sun and shadow",
             path="index.html · City in 3D", does="Reads W3."),
        dict(id="U6", band="use", kind="use", title="The laws", body="22 official documents in one book, rules bookmarked",
             path="index.html · The laws", does="Reads W5."),
        dict(id="U7", band="use", kind="use", title="Research", body="Rule cards, experiments, daylight, sources",
             path="index.html · Research", does="Reads W4, W6."),
    ]

    CHECKS = [
        ("C1", "check_quotes.py", "tools/", "Rule-card sentences vs the official PDFs. Guards R2.", "tools/check_quotes.py"),
        ("C2", "get_rulebook --check", "tools/", "Which articles changed. --accept only after people agree. Guards D4.", "tools/get_rulebook.py"),
        ("C3", "run_golden.py", "02_Code/src/eval/", "16 golden questions: value and citation. Guards R2.", "nomad/02_Code/src/eval/run_golden.py"),
        ("C4", "test_annex4_grup.py", "tools/", "Tests the CAT reader on hand-written records. Guards F8.", "tools/test_annex4_grup.py"),
        ("C5", "transform_catastro.py", "tools/", "Catastro data only goes online transformed. Guards W2.", "tools/transform_catastro.py"),
        ("C6", "check_setup.py", "repo root", "What is ready on your computer. Guards X1.", "check_setup.py"),
        ("C7", "AI_LOG · LICENCES", "docs/", "Every AI use; every source's licence and credit.", "docs/AI_LOG.md, docs/LICENCES.md"),
    ]

    # edges: (from, to, how). how: v = curve bottom→top; lane = short arrow inside a lane;
    # into = down then sideways into the target's side; out = out of the source's side then down into the target's top
    EDGES = [
        ("gA_collect", "D1", "v"), ("gB_collect", "D2", "v"), ("S6", "D3", "v@D"), ("S6", "D4", "v@E"), ("gF_collect", "D5", "v"),
        ("D1", "F1", "v"), ("D2", "F3", "v"), ("S5", "F9", "v"), ("D3", "F11", "v"), ("D4", "F15", "v"), ("D5", "F17", "v"),
        ("F2", "R1", "v"), ("F14", "R2", "v"), ("F20", "R3", "v"),
        ("R1", "F21", "v"), ("R2", "F21", "into"), ("R3", "F22", "v"),
        ("F8", "W2", "v"), ("F10", "W3", "v"), ("F16", "W5", "v"),
        ("F21", "W1", "v"), ("F21", "W3", "out"), ("F21", "W4", "out"), ("F22", "W6", "v"),
    ]

    # ---------------------------------------------------------------- text sizing
    CH = {"display": 7.0, "mono": 7.0, "body": 5.75, "small": 5.4}  # average character width per style (px)


    def wrap(text, width, style):
        n = max(8, int((width - 20) / CH[style]))
        return textwrap.wrap(text, n, break_long_words=(style != "mono")) or [""]


    def esc(s):
        return html.escape(s, quote=True)


    def node_box(n):
        """width and the lines of a node"""
        cols = n.get("cols", "A")
        x = colx(cols[0])
        w = colx(cols[-1]) + CW - x
        n["x"], n["w"] = x, w
        k = n["kind"]
        if k == "files":
            rows = []
            for f, d in n["files"]:
                rows.append(("file", [f]))
                rows.append(("fdesc", wrap(d, w, "small")))
            n["rows"] = rows
            n["h"] = 26 + sum(len(r[1]) * (15 if r[0] == "file" else 13) for r in rows) + 4 * len(n["files"]) + 6
            return
        title_style = "mono" if k in ("func", "local", "git") else "display"
        n["tlines"] = wrap(n["title"], w - 34, title_style)
        n["blines"] = wrap(n.get("body", ""), w, "body") if n.get("body") else []
        h = 12 + 17 * len(n["tlines"])
        if n.get("folder"):
            h += 13
        h += 4 + 14.5 * len(n["blines"])
        if n.get("chip"):
            h += 26
        if k in ("local", "git"):
            h += 12
        n["h"] = h + 8


    for n in NODES:
        node_box(n)

    # ---------------------------------------------------------------- layout: bands, stacks
    HEADER_H = 46               # lane names row
    BAND_PAD = 22
    GAP = 12
    y = HEADER_H
    BAND_Y = {}
    GROUPS = {}                 # "gA_collect" -> rect of the stack
    for key, label, sub in BANDS:
        top = y
        in_band = [n for n in NODES if n["band"] == key]
        if key == "use":
            k = len(in_band)
            uw = (colx("F") + CW - X0 - (k - 1) * 12) / k
            for i, n in enumerate(in_band):
                n["x"], n["w"] = X0 + i * (uw + 12), uw
                n["tlines"] = wrap(n["title"], uw - 20, "display")
                n["blines"] = wrap(n["body"], uw, "body")
                n["h"] = 12 + 17 * len(n["tlines"]) + 4 + 14.5 * len(n["blines"]) + 8
            hmax = max(n["h"] for n in in_band)
            for n in in_band:
                n["y"], n["h"] = top + BAND_PAD + 10, hmax
            y = top + BAND_PAD + 10 + hmax + BAND_PAD
            BAND_Y[key] = (top, y)
            continue
        extra_top = 26 if key == "website" else 0
        bottom = top
        stacks = {}
        for n in in_band:
            stacks.setdefault(n["cols"], []).append(n)
        for cols, stack in stacks.items():
            cy = top + BAND_PAD + extra_top
            for n in stack:
                n["y"] = cy
                cy += n["h"] + (GAP + 6 if key == "build" else GAP)
            bottom = max(bottom, cy - GAP)
            if len(stack) > 1:
                gx = stack[0]["x"] - 6
                GROUPS["g%s_%s" % (cols, key)] = dict(x=gx, y=stack[0]["y"] - 6, w=stack[0]["w"] + 12,
                                                      h=cy - GAP - stack[0]["y"] + 12 - (6 if key == "build" else 0))
        y = bottom + BAND_PAD + (6 if key == "website" else 0)
        BAND_Y[key] = (top, y)

    # website: one container around the files; same height for every file card
    wt, wb = BAND_Y["website"]
    wnodes = [n for n in NODES if n["band"] == "website"]
    hmax = max(n["h"] for n in wnodes)
    for n in wnodes:
        n["h"] = hmax
    WEB_BOX = dict(x=X0 - 8, y=wt + 10, w=colx("F") + CW - X0 + 16, h=wb - wt - 18)
    # serve: same height
    snodes = [n for n in NODES if n["band"] == "serve"]
    hs = max(n["h"] for n in snodes)
    for n in snodes:
        n["h"] = hs

    TOTAL_H = y + 10
    BYID = {n["id"]: n for n in NODES}
    BYID.update(GROUPS)

    # checks rail: from the build band to the serve band
    rail_top, rail_bot = BAND_Y["build"][0] + 8, BAND_Y["serve"][1] - 10
    CHK = []
    cy = rail_top + 40
    for cid, name, folder, does, path in CHECKS:
        bl = wrap(does, RAILW, "small")
        h = 12 + 16 + 12 + 13 * len(bl) + 20
        CHK.append(dict(id=cid, title=name, folder=folder, blines=bl, x=RAILX + 8, y=cy, w=RAILW - 16, h=h, path=path, does=does))
        cy += h + 10
    rail_bot = max(rail_bot, cy + 4)


    # ---------------------------------------------------------------- svg drawing
    def lane_of(n):
        c = n.get("cols", "A")[0] if isinstance(n, dict) and "cols" in n else "A"
        return c


    def T(x, y, s, cls, anchor="start"):
        return '<text x="%.1f" y="%.1f" class="%s" text-anchor="%s">%s</text>' % (x, y, cls, anchor, esc(s))


    svg = []
    A = svg.append

    # lane colour defs: arrow markers
    A("<defs>")
    for c, (_, tok) in list(LANES.items()) + [("ink", ("", "--ink"))]:
        A('<marker id="ar%s" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
          '<path d="M0,1 L9,5 L0,9 z" style="fill:var(%s)"/></marker>' % (c, tok))
    A("</defs>")

    # band backgrounds and the stage rail
    for i, (key, label, sub) in enumerate(BANDS):
        t, b = BAND_Y[key]
        if i % 2 == 0:
            A('<rect x="92" y="%.1f" width="%d" height="%.1f" class="band"/>' % (t, VW - 92, b - t))
        # chevron on the left rail
        x0, x1 = 14, 78
        tip = 14
        pts = "%d,%.1f %d,%.1f %d,%.1f %d,%.1f %d,%.1f %d,%.1f" % (
            x0, t + 4, x1, t + 4, x1, b - tip - 2, (x0 + x1) // 2, b - 2, x0, b - tip - 2, x0, t + 4)
        A('<polygon points="%s" class="stage s%d"/>' % (pts, i))
        cx, cy2 = (x0 + x1) / 2, (t + b - tip) / 2
        A('<text x="%.1f" y="%.1f" class="stage-t" text-anchor="middle" transform="rotate(-90 %.1f %.1f)">%s</text>'
          % (cx + 1, cy2 - 4 + 5, cx + 1, cy2 - 4, esc(label)))
        A('<text x="%.1f" y="%.1f" class="stage-s" text-anchor="middle" transform="rotate(-90 %.1f %.1f)">%s</text>'
          % (cx + 16, cy2 + 5, cx + 16, cy2, esc(sub)))

    # lane headers
    for c, (name, tok) in LANES.items():
        x = colx(c)
        A('<rect x="%d" y="10" width="%d" height="26" rx="13" class="lanehead" style="stroke:var(%s)"/>' % (x, CW, tok))
        A('<circle cx="%d" cy="23" r="5" style="fill:var(%s)"/>' % (x + 16, tok))
        A(T(x + 28, 27.5, "%s · %s" % (c, name), "lane-t"))
    A('<rect x="%d" y="10" width="%d" height="26" rx="13" class="lanehead" style="stroke:var(--ink)"/>' % (RAILX, RAILW))
    A(T(RAILX + RAILW / 2, 27.5, "Checks & guards", "lane-t", "middle"))

    # build-lane containers (faint) and grouped sources
    for c in COLS:
        stack = [n for n in NODES if n["band"] == "build" and n["cols"] == c]
        if not stack:
            continue
        t = stack[0]["y"] - 10
        b = stack[-1]["y"] + stack[-1]["h"] + 10
        A('<rect x="%d" y="%.1f" width="%d" height="%.1f" rx="10" class="lanebox" style="stroke:var(%s)"/>'
          % (colx(c) - 6, t, CW + 12, b - t, LANES[c][1]))
    for gid, g in GROUPS.items():
        if gid.endswith("_build"):
            continue
        A('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="10" class="group"/>' % (g["x"], g["y"], g["w"], g["h"]))

    # website container
    A('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="12" class="webbox"/>' % (WEB_BOX["x"], WEB_BOX["y"], WEB_BOX["w"], WEB_BOX["h"]))

    # checks rail container
    A('<rect x="%d" y="%.1f" width="%d" height="%.1f" rx="12" class="rail"/>' % (RAILX, rail_top, RAILW, rail_bot - rail_top))
    A(T(RAILX + 12, rail_top + 20, "run before a PR", "rail-t"))
    A(T(RAILX + 12, rail_top + 33, "and when a law changes", "rail-s"))


    # ---------------------------------------------------------------- edges
    def rect(i):
        r = BYID[i]
        return r["x"], r["y"], r["w"], r["h"]


    def edge_colour(src_id):
        n = BYID.get(src_id)
        if src_id.startswith("g"):
            c = src_id[1]
        else:
            c = n.get("cols", "A")[0]
        if src_id in ("S6",):
            return None
        return c


    EDGE_SVG = []
    for a, b, how in EDGES:
        ax, ay, aw, ah = rect(a)
        bx, by, bw, bh = rect(b)
        if a == "S6":
            c = how.split("@")[1]
        elif a == "F21" or a == "R1":
            c = "A"
        elif a == "R2":
            c = "D"
        else:
            c = edge_colour(a)
        tok = LANES[c][1]
        style = 'style="stroke:var(%s)" marker-end="url(#ar%s)"' % (tok, c)
        if how.startswith("v"):
            if "@" in how:
                x1 = colx(how.split("@")[1]) + CW / 2
                x2 = bx + bw / 2
            else:
                x1, x2 = ax + aw / 2, bx + bw / 2
            y1, y2 = ay + ah, by - 2
            m = (y1 + y2) / 2
            d = "M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (x1, y1, x1, m, x2, m, x2, y2)
        elif how == "into":      # down, then left into the target's right side
            x1, y1 = ax + aw / 2 - 40, ay + ah
            x2, y2 = bx + bw + 2, by + 18
            r = 12
            d = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f" % (x1, y1, x1, y2 - r, x1, y2, x1 - r, y2, x2, y2)
        elif how == "out":       # out of the source's right side, then down into the target's top
            tx = bx + bw / 2 + (30 if b == "W4" else -30)
            y1 = ay + ah - (14 if b == "W4" else 26)
            x1 = ax + aw
            y2 = by - 2
            r = 12
            d = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f" % (x1, y1, tx - r, y1, tx, y1, tx, y1 + r, tx, y2)
        EDGE_SVG.append('<path d="%s" class="edge" %s/>' % (d, style))

    # lane arrows inside the build lanes
    for c in COLS:
        stack = [n for n in NODES if n["band"] == "build" and n["cols"] == c]
        for p, q in zip(stack, stack[1:]):
            x = p["x"] + p["w"] / 2
            EDGE_SVG.append('<path d="M%.1f,%.1f L%.1f,%.1f" class="edge lane" style="stroke:var(%s)" marker-end="url(#ar%s)"/>'
                            % (x, p["y"] + p["h"], x, q["y"] - 2, LANES[c][1], c))

    # website → serve, serve → use
    web_bottom = WEB_BOX["y"] + WEB_BOX["h"]
    for sid in ("X1", "X2", "X3"):
        s = BYID[sid]
        x = s["x"] + s["w"] / 2
        EDGE_SVG.append('<path d="M%.1f,%.1f L%.1f,%.1f" class="edge" style="stroke:var(--ink)" marker-end="url(#arink)"/>'
                        % (x, web_bottom, x, s["y"] - 2))
    x2n = BYID["X2"]
    for n in NODES:
        if n["band"] != "use":
            continue
        x1, y1 = x2n["x"] + x2n["w"] / 2, x2n["y"] + x2n["h"]
        x2, y2 = n["x"] + n["w"] / 2, n["y"] - 2
        m = (y1 + y2) / 2
        EDGE_SVG.append('<path d="M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" class="edge" style="stroke:var(--ink)" marker-end="url(#arink)"/>'
                        % (x1, y1, x1, m, x2, m, x2, y2))
    svg.extend(EDGE_SVG)
    A(T(WEB_BOX["x"] + 14, WEB_BOX["y"] + 19, "nomad/04_Website/", "web-t halo"))
    A(T(WEB_BOX["x"] + 152, WEB_BOX["y"] + 19, "the website's data · in git, 27 MB", "web-s halo"))


    # ---------------------------------------------------------------- nodes
    def cylinder(x, y, cls):
        return ('<g class="%s"><ellipse cx="%.1f" cy="%.1f" rx="7" ry="2.6"/>'
                '<path d="M%.1f,%.1f v9 a7,2.6 0 0 0 14,0 v-9"/></g>' % (cls, x + 7, y + 2.6, x, y + 2.6))


    def tag(x, y, s, tok):
        w = 8 + 6.6 * len(s)
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="15" rx="7.5" class="tag" style="fill:var(%s)"/>'
                '<text x="%.1f" y="%.1f" class="tag-t" text-anchor="middle">%s</text>' % (x - w, y, w, tok, x - w / 2, y + 11, esc(s)))


    for n in NODES:
        x, y0, w, h, k = n["x"], n["y"], n["w"], n["h"], n["kind"]
        c = n.get("cols", "A")[0] if k != "use" else None
        tok = LANES[c][1] if c else "--ink"
        if k == "S6":
            pass
        cls = {"source": "n-source", "local": "n-local", "git": "n-git", "func": "n-func", "files": "n-files",
               "serve": "n-serve", "publish": "n-publish", "use": "n-use"}[k]
        style = ' style="--lc:var(%s)"' % tok
        A('<g class="node %s"%s>' % (cls, style))
        A('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d" class="box"/>' % (x, y0, w, h, 6 if k == "func" else 9))
        if k == "files":
            yy = y0 + 32
            A(tag(x + w - 8, y0 + 7, n["id"], "--lc"))
            for kind, lines in n["rows"]:
                for ln in lines:
                    if kind == "file":
                        A(T(x + 10, yy, ln, "f-file"))
                        yy += 15
                    else:
                        A(T(x + 10, yy - 2, ln, "f-desc"))
                        yy += 13
                if kind == "fdesc":
                    yy += 4
            A("</g>")
            continue
        A(tag(x + w - 8, y0 + 7, n["id"], "--lc" if k not in ("use", "serve", "publish") else "--ink"))
        yy = y0 + 22
        tx = x + 12
        if k in ("local", "git"):
            A(cylinder(x + 10, y0 + 10, "cyl"))
            tx = x + 30
        tcls = {"func": "t-func", "local": "t-store", "git": "t-store"}.get(k, "t-display")
        for ln in n["tlines"]:
            A(T(tx, yy, ln, tcls))
            yy += 17
        if n.get("folder"):
            A(T(tx, yy - 4, n["folder"], "t-folder"))
            yy += 13
        yy += 2
        for ln in n["blines"]:
            A(T(x + 12, yy, ln, "t-body"))
            yy += 14.5
        if n.get("chip"):
            cw = 10 + 5.7 * len(n["chip"])
            A('<rect x="%.1f" y="%.1f" width="%.1f" height="17" rx="8.5" class="chip"/>' % (x + 11, yy - 6, cw))
            A(T(x + 16, yy + 6, n["chip"], "chip-t"))
        if k in ("local", "git"):
            lab = "local · not in git" if k == "local" else "in git"
            A(T(x + w - 10, y0 + h - 8, lab, "t-where", "end"))
        A("</g>")

    for ck in CHK:
        x, y0, w, h = ck["x"], ck["y"], ck["w"], ck["h"]
        A('<g class="node n-check"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="6" class="box"/>' % (x, y0, w, h))
        A(tag(x + w - 6, y0 + 6, ck["id"], "--ink"))
        A(T(x + 9, y0 + 34, ck["title"], "t-check"))
        A(T(x + 9, y0 + 47, ck["folder"], "t-folder"))
        yy = y0 + 62
        for ln in ck["blines"]:
            A(T(x + 9, yy, ln, "t-small"))
            yy += 13
        A("</g>")

    SVG = ('<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="dgt">'
           '<title id="dgt">NOMAD pipeline: sources, stores, scripts, website files and what people see</title>%s</svg>'
           % (VW, TOTAL_H, "\n".join(svg)))

    # ---------------------------------------------------------------- key table
    KIND_NAME = {"source": "source", "local": "store · local", "git": "store · in git", "func": "script",
                 "files": "website files", "serve": "serve", "publish": "publish", "use": "site section"}
    rows = []
    for key, label, sub in BANDS:
        rows.append('<tr class="kh"><th colspan="4">%s <span>%s</span></th></tr>' % (esc(label), esc(sub)))
        for n in NODES:
            if n["band"] != key:
                continue
            name = n.get("title") or ", ".join(f for f, _ in n["files"])
            lane = LANES[n["cols"][0]][0] if n.get("cols") and len(n["cols"]) == 1 else "—"
            rows.append('<tr><td class="kid">%s</td><td><b>%s</b><br><code>%s</code></td><td>%s</td><td>%s</td></tr>'
                        % (esc(n["id"]), esc(name), esc(n["path"]), esc(n["does"]), esc(KIND_NAME[n["kind"]] + " · " + lane)))
    rows.append('<tr class="kh"><th colspan="4">Checks &amp; guards <span>run before a PR</span></th></tr>')
    for ck in CHK:
        rows.append('<tr><td class="kid">%s</td><td><b>%s</b><br><code>%s</code></td><td>%s</td><td>check</td></tr>'
                    % (esc(ck["id"]), esc(ck["title"]), esc(ck["path"]), esc(ck["does"])))
    KEY = "\n".join(rows)

    legend_lanes = "".join('<li><i style="background:var(%s)"></i>%s · %s</li>' % (tok, c, esc(name)) for c, (name, tok) in LANES.items())

    PAGE = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>NOMAD Pipeline</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700;800&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;700&display=swap">
<style>
/* Layout: one wide stage-by-stage diagram (collect → use) in six coloured lanes, then a key of every labelled item.
   Tokens follow the NOMAD website: grey paper, ink, neon for the one thing that goes public. */
:root {
  --paper: #D3D5D0; --sheet: #ECEDE8; --band: #C9CBC6; --ink: #111211; --muted: #5F615D; --line: #9EA09B;
  --neon: #E5FF00; --neon-ink: #111211;
  --lA: #3F8F5A; --lB: #2C5D8F; --lC: #6B7A2E; --lD: #B57A1E; --lE: #C4473A; --lF: #7D5BA6;
  --display: "Inter Tight", "Inter", system-ui, sans-serif;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;
  --mono: "JetBrains Mono", ui-monospace, "Cascadia Mono", Consolas, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --paper: #121312; --sheet: #1C1D1B; --band: #171816; --ink: #ECEDE8; --muted: #A9ABA5; --line: #3A3C38;
  --lA: #6CBB85; --lB: #79A6D6; --lC: #B5C46A; --lD: #DDA548; --lE: #E2766B; --lF: #B89BE0; color-scheme: dark } }
:root[data-theme="dark"] {
  --paper: #121312; --sheet: #1C1D1B; --band: #171816; --ink: #ECEDE8; --muted: #A9ABA5; --line: #3A3C38;
  --lA: #6CBB85; --lB: #79A6D6; --lC: #B5C46A; --lD: #DDA548; --lE: #E2766B; --lF: #B89BE0; color-scheme: dark }
body { background: var(--paper); color: var(--ink); font-family: var(--body); }
.wrap { padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 28px 48px; max-width: 1640px; margin: 0 auto; display: grid; gap: 22px; }
.wrap > * { min-width: 0; }
header { display: grid; gap: 10px; }
h1 { font-family: var(--display); font-weight: 800; font-size: clamp(28px, 4vw, 44px); letter-spacing: -0.02em; margin: 0;
  text-wrap: balance; }
h1 mark { background: var(--neon); color: var(--neon-ink); padding: 0 .18em; }
.lede { max-width: 72ch; margin: 0; line-height: 1.55; color: var(--ink); }
.lede code, td code { font-family: var(--mono); font-size: .9em; }
.legend { display: flex; flex-wrap: wrap; gap: 8px 22px; padding: 0; margin: 4px 0 0; list-style: none; font-size: 12.5px; color: var(--muted); }
.legend li { display: flex; align-items: center; gap: 7px; }
.legend i { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }
.legend .k { width: 22px; height: 13px; border-radius: 3px; border: 1.4px solid var(--ink); background: var(--sheet); }
.legend .k.local { border-style: dashed; background: transparent; }
.legend .k.func { border-color: var(--muted); border-radius: 2px; }
.legend .k.neon { background: var(--neon); }
.diagram { overflow-x: auto; border-radius: 14px; background: var(--paper); }
.diagram svg { display: block; width: 100%; min-width: 1180px; height: auto; }
/* svg classes */
.band { fill: var(--band); opacity: .55; }
.stage { stroke: none; }
.s0 { fill: #2C5D8F; } .s1 { fill: #5F615D; } .s2 { fill: #3F8F5A; } .s3 { fill: #4A4F55; }
.s4 { fill: #B57A1E; } .s5 { fill: #111211; } .s6 { fill: #C4473A; } .s7 { fill: #7D5BA6; }
.stage-t { font: 800 15px var(--display); fill: #fff; letter-spacing: .06em; text-transform: uppercase; }
.stage-s { font: 500 10px var(--mono); fill: #fff; opacity: .8; }
.lanehead { fill: var(--sheet); stroke-width: 1.4; }
.lane-t { font: 700 12.5px var(--display); fill: var(--ink); }
.lanebox { fill: none; stroke-width: 1; stroke-dasharray: 2 4; opacity: .7; }
.group { fill: none; stroke: var(--line); stroke-width: 1; stroke-dasharray: 3 3; }
.webbox { fill: none; stroke: var(--ink); stroke-width: 1.6; }
.web-t { font: 700 13px var(--mono); fill: var(--ink); }
.halo { paint-order: stroke; stroke: var(--paper); stroke-width: 5px; stroke-linejoin: round; }
.web-s { font: 400 11px var(--body); fill: var(--muted); }
.rail { fill: var(--sheet); fill-opacity: .55; stroke: var(--ink); stroke-width: 1; stroke-dasharray: 5 3; }
.rail-t { font: 700 12px var(--display); fill: var(--ink); }
.rail-s { font: 400 10.5px var(--body); fill: var(--muted); }
.edge { fill: none; stroke-width: 1.6; }
.edge.lane { stroke-width: 1.3; }
.node .box { fill: var(--sheet); stroke: var(--ink); stroke-width: 1.2; }
.n-source .box { stroke: var(--lc); stroke-width: 1.6; }
.n-local .box { fill: none; stroke: var(--lc); stroke-dasharray: 5 3; stroke-width: 1.4; }
.n-git .box { stroke: var(--lc); stroke-width: 1.6; }
.n-func .box { fill: color-mix(in srgb, var(--lc) 13%, var(--sheet)); stroke: var(--lc); stroke-width: 1.1; }
.n-files .box { fill: var(--sheet); stroke: var(--lc); stroke-width: 1.4; }
.n-serve .box { stroke: var(--ink); stroke-width: 1.6; }
.n-publish .box { fill: var(--neon); stroke: #111211; stroke-width: 1.6; }
.n-publish text { fill: #111211 !important; }
.n-use .box { fill: var(--sheet); stroke: var(--ink); stroke-width: 1.2; }
.n-check .box { fill: var(--sheet); stroke: var(--line); stroke-width: 1; }
.cyl ellipse, .cyl path { fill: none; stroke: var(--lc); stroke-width: 1.4; }
.tag { opacity: 1; }
.tag-t { font: 700 9.5px var(--mono); fill: var(--paper); }
.n-publish .tag-t { fill: var(--neon) !important; }
.n-publish .tag { fill: #111211 !important; }
.t-display { font: 700 13.5px var(--display); fill: var(--ink); }
.t-func { font: 700 11.5px var(--mono); fill: var(--ink); }
.t-store { font: 700 11.5px var(--mono); fill: var(--ink); }
.t-folder { font: 400 10px var(--mono); fill: var(--muted); }
.t-body { font: 400 11px var(--body); fill: var(--ink); }
.t-small { font: 400 10.3px var(--body); fill: var(--ink); }
.t-check { font: 700 11px var(--mono); fill: var(--ink); }
.t-where { font: 500 9px var(--mono); fill: var(--muted); letter-spacing: .03em; }
.chip { fill: none; stroke: var(--muted); stroke-width: 1; }
.chip-t { font: 500 9.5px var(--mono); fill: var(--muted); }
.f-file { font: 700 11.5px var(--mono); fill: var(--ink); }
.f-desc { font: 400 10.3px var(--body); fill: var(--muted); }
/* key table */
h2 { font-family: var(--display); font-size: 22px; margin: 8px 0 0; }
.keywrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; min-width: 640px; font-size: 13px; background: var(--sheet); border-radius: 10px; overflow: hidden; }
th, td { text-align: left; padding: 8px 12px; vertical-align: top; border-bottom: 1px solid var(--line); }
td code { color: var(--muted); font-size: 11.5px; word-break: break-all; }
.kh th { background: var(--band); font-family: var(--display); font-size: 14px; letter-spacing: .02em; }
.kh th span { font: 400 12px var(--mono); color: var(--muted); margin-left: 8px; }
.kid { font: 700 12px var(--mono); white-space: nowrap; }
td:last-child { color: var(--muted); font-size: 12px; white-space: nowrap; }
footer { font-size: 12.5px; color: var(--muted); line-height: 1.6; max-width: 90ch; }
footer code { font-family: var(--mono); }
</style>
<div class="wrap">
<header>
  <h1>How <mark>NOMAD</mark> works</h1>
  <p class="lede">From official open data and law texts to one website: can an empty ground-floor shop in Barcelona take homes,
  how risky is it, and which laws decide it. Every box is labelled with its id (S = source, D = store, F = script,
  R = result, W = website file, X = serve, U = what people see, C = check); the key below gives each one's full path.
  This is the <code>main</code> branch; parked features live on other branches.</p>
  <ul class="legend">
    @@LEGEND@@
    <li><span class="k"></span>source / file in git</li>
    <li><span class="k local"></span>local only, not in git</li>
    <li><span class="k func"></span>script</li>
    <li><span class="k neon"></span>goes public</li>
  </ul>
</header>
<div class="diagram">@@SVG@@</div>
<section>
  <h2>Key</h2>
  <div class="keywrap"><table>
  <thead><tr><th>Id</th><th>Name and path</th><th>What it does</th><th>Kind · lane</th></tr></thead>
  <tbody>@@KEY@@</tbody></table></div>
</section>
<footer>
  Not on <code>main</code>: the layout engine, weights, plan upload and Ask NOMAD (<code>parked/before-cleanup</code>, see PARKED.md);
  every experiment the site does not use (<code>archive/experiments</code>); Bhavini's site versions v41–v43 (<code>parked/bhavini-v43</code>).
  Raw data in <code>nomad/02_Code/data/</code>, the law PDFs, the built book and the weather file are never committed.
  Made from the repo's README, the scripts' own headers and docs/PIPELINE.md (branch docs-pipeline-2026-11-12), 22 Nov 2026.
</footer>
</div>
"""
    PAGE = PAGE.replace("@@LEGEND@@", legend_lanes).replace("@@SVG@@", SVG).replace("@@KEY@@", KEY)

    OUT.write_text(PAGE, encoding="utf-8")
    print("wrote", OUT, "%.0f KB" % (OUT.stat().st_size / 1024), "diagram %d x %d" % (VW, TOTAL_H))


# ======================================================================================================================
# MIRATUZONA (was make_miratuzona_diagram.py)
# MiraTuZona (miratuzona.com) - its pipeline, reverse-engineered from the public site on 22 Nov 2026, in the same style as the
# NOMAD pipeline. Sources, public data files, browser code and server routes as observed; the offline build is inferred.
# Edit the lists in this file and run again:   python outputs/make_miratuzona_diagram.py   (writes outputs/miratuzona_pipeline.html)
# Nothing is published.
# ======================================================================================================================

def miratuzona():
    OUT = HERE / "miratuzona_pipeline.html"

    # ---------------------------------------------------------------- geometry
    VW = 1590                      # diagram width (SVG units)
    X0, CW, G = 100, 200, 16       # first column x, column width, gap
    COLS = "ABCDEF"
    RAILX, RAILW = 1396, 180       # checks rail on the right

    LANES = {  # column -> (name, css colour token)
        "A": ("People & income", "--lA"),
        "B": ("Safety", "--lB"),
        "C": ("Housing & buildings", "--lC"),
        "D": ("Environment", "--lD"),
        "E": ("Services & life", "--lE"),
        "F": ("Users, agents & AI", "--lF"),
    }

    BANDS = [  # key, label, sub-label
        ("collect", "Collect", "sources they cite"),
        ("build", "Build", "offline · inferred"),
        ("website", "Publish", "public data files"),
        ("browser", "Browser", "js/ in your browser"),
        ("api", "Server", "miratuzona.com/api"),
        ("use", "Use", "what people see"),
    ]


    def colx(c):
        return X0 + COLS.index(c) * (CW + G)


    # kind: source | local (not visible: server or inferred) | git (public file seen) | func | files | serve | publish (AI) | use
    NODES = [
        # COLLECT ---------------------------------------------------------------------------------------------------
        dict(id="S1", band="collect", cols="A", kind="source", title="INE · Censo anual 2024",
             body="Population per sección censal: age bands, nationality, country of birth, households.", chip="INE · open data",
             path="ine.es (Censo anual de población 2024, por sección censal)", does="Demographic profile of each sección (500–2,000 people)."),
        dict(id="S2", band="collect", cols="A", kind="source", title="INE · Atlas de renta (ADRH)",
             body="Net income per household, 2023, per sección.", chip="INE · open data",
             path="ine.es (Atlas de Distribución de Renta de los Hogares)", does="The 'renta media' figure and the income rankings."),
        dict(id="S3", band="collect", cols="A", kind="source", title="INE · sección boundaries",
             body="The polygons of every sección censal: the unit of every report.", chip="INE cartography (inferred)",
             path="ine.es (cartografía de secciones censales)", does="Geometry for the per-province TopoJSON files."),
        dict(id="S4", band="collect", cols="B", kind="source", title="Ministerio del Interior",
             body="Balance de Criminalidad: offences per municipality, by type, quarterly.", chip="official · open",
             path="interior.gob.es (Balance de Criminalidad)", does="Crime rate and type for most municipalities."),
        dict(id="S5", band="collect", cols="B", kind="source", title="City police data",
             body="Barcelona: Guardia Urbana by district. Madrid: Policía Municipal by barrio.", chip="Ajuntament / Ayuntamiento",
             path="Ajuntament de Barcelona; Ayuntamiento de Madrid", does="Finer crime data where a city publishes it."),
        dict(id="S6", band="collect", cols="C", kind="source", title="Ministerio de Transportes",
             body="Appraised value €/m² and number of sales, quarterly, per city (not per barrio).", chip="official · open",
             path="transportes.gob.es (valor tasado, transacciones)", does="House prices, price trends and sales volume."),
        dict(id="S7", band="collect", cols="C", kind="source", title="Catastro",
             body="Buildings: year built, floors, dwellings, use, ruinous share.", chip="DGC · cite source",
             path="catastro.hacienda.gob.es", does="Building age, height and character of the sección; 3D buildings."),
        dict(id="S8", band="collect", cols="C", kind="source", title="Tourist dwellings",
             body="Share of homes let to tourists (Airbnb, Booking…), with bed places.", chip="likely INE experimental",
             path="probably ine.es (medición de viviendas turísticas)", does="The 'presión turística' figure."),
        dict(id="S9", band="collect", cols="D", kind="source", title="MITECO · SNCZI",
             body="Flood zones for return periods of 10, 50, 100 and 500 years.", chip="official · WMTS tiles",
             path="wmts.mapama.gob.es/sig/tiles/ZI_LaminasQ10…Q500", does="Flood risk per sección and the flood map layer."),
        dict(id="S10", band="collect", cols="D", kind="source", title="Noise maps (Lden)",
             body="Day-evening-night noise level in dB.", chip="official · not named",
             path="strategic noise maps (source not named on the site)", does="The 'ruido' figure."),
        dict(id="S11", band="collect", cols="D", kind="source", title="ERA5 · Copernicus",
             body="Climate 2019–2023: temperature, sun, rain, wind, tropical nights.", chip="Copernicus licence",
             path="ECMWF ERA5 reanalysis", does="'Días agradables' and the climate panel."),
        dict(id="S12", band="collect", cols="D", kind="source", title="ACAG · PM2.5",
             body="Satellite-based annual PM2.5, 2023.", chip="research data",
             path="Atmospheric Composition Analysis Group (Washington Univ.)", does="Air-quality score against WHO and Spanish limits."),
        dict(id="S13", band="collect", cols="D", kind="source", title="Land cover",
             body="Green, wetland, scrub and farm area per sección.", chip="source not named",
             path="not named (fields look like a land-cover map)", does="'% superficie verde' and green within walking distance."),
        dict(id="S14", band="collect", cols="E", kind="source", title="OSM + hospital catalogue",
             body="Hospitals (Catálogo Nacional de Hospitales), health centres, pharmacies.", chip="ODbL · official",
             path="openstreetmap.org; sanidad.gob.es (CNH)", does="Distance to and number of health services."),
        dict(id="S15", band="collect", cols="E", kind="source", title="Ministerio de Educación",
             body="Schools by stage and type: public, concertado, private.", chip="official · open",
             path="educacion.gob.es (registry of schools)", does="The 'recorrido educativo' score."),
        dict(id="S16", band="collect", cols="E", kind="source", title="Google Maps",
             body="Bars and clubs: closing hours, ratings, reviews.", chip="Google terms · strict",
             path="Google Maps / Places", does="Night-life noise risk."),
        dict(id="S17", band="collect", cols="E", kind="source", title="Ookla Speedtest",
             body="Real speed tests: download, upload, latency, Q3 2025.", chip="CC BY-NC-SA (non-commercial)",
             path="Ookla Open Data (Speedtest by Ookla)", does="Internet connectivity score."),
        dict(id="S18", band="collect", cols="F", kind="source", title="You",
             body="Address, quiz answers, saved places, messages, Google account.", chip="personal data",
             path="the user", does="What the report and the AI are personalised with."),
        dict(id="S19", band="collect", cols="F", kind="source", title="Estate agents",
             body="'Claim your barrio' (up to 3): short reviews, answers to users.", chip="user content",
             path="miratuzona.com/inmobiliarias", does="Expert reviews and the agent chat."),
        dict(id="S20", band="collect", cols="F", kind="source", title="Claude API (Anthropic)",
             body="Language model behind the AI zone analysis.", chip="paid API · server side",
             path="api.anthropic.com (named in search.js)", does="Writes text from the numbers; does not make them."),

        # BUILD (inferred from the data fields; the code is not public) ----------------------------------------------
        dict(id="F1", band="build", cols="A", kind="func", title="join to sección", folder="inferred",
             body="Every dataset attached to its 10-digit sección code (cusec).",
             path="not visible", does="One row of ~200 fields per sección."),
        dict(id="F2", band="build", cols="A", kind="func", title="quantiles", folder="inferred",
             body="Percentiles per España, provincia, municipio → comparativas.json.",
             path="not visible", does="'Your sección vs the municipio' and 'worst 10–25 % of Spain'."),
        dict(id="F3", band="build", cols="B", kind="func", title="crime → score", folder="inferred",
             body="Offences per 1,000 people, 0–10 safety score, 5-year trend. City or district level.",
             path="not visible", does="seguridad_score, tasa_crimen, crimen_tendencia.json."),
        dict(id="F4", band="build", cols="C", kind="func", title="price estimate", folder="inferred",
             body="Appraised value calibrated to market prices (they state ~4 % median error).",
             path="not visible", does="precio_oferta_est_low / high."),
        dict(id="F5", band="build", cols="C", kind="func", title="buildings → tiles", folder="inferred",
             body="Catastro footprints and floors → PMTiles for the 3D map.",
             path="not visible", does="catastro_edificios.pmtiles; building score 0–10."),
        dict(id="F6", band="build", cols="D", kind="func", title="overlay per sección", folder="inferred",
             body="Flood, noise, PM2.5, climate and green share averaged per sección.",
             path="not visible", does="inund_*, ruido_*, pm25, dias_agradables, green_*."),
        dict(id="F7", band="build", cols="E", kind="func", title="nearest & counts", folder="inferred",
             body="Distance to the nearest school, hospital, pharmacy; counts nearby; 0–10 scores.",
             path="not visible", does="salud_score, educacion_score, conectividad_score."),
        dict(id="F8", band="build", cols="E", kind="func", title="night-life risk", folder="inferred",
             body="Venues, closing hours and ratings → noise-risk score.",
             path="not visible", does="ocio_nocturno_* fields and geojson points."),

        # PUBLISH: public files on Cloudflare R2 ---------------------------------------------------------------------
        dict(id="W1", band="website", cols="A", kind="files", files=[
            ("provincias/<prov>.topojson", "one per province, ~200 fields a sección"),
            ("comparativas.json", "quantiles: España, provincia, municipio"),
            ("cusec_labels.json", "names of the secciones")],
             path="pub-38471d3751274e02a6c2d30fc37da1de.r2.dev/provincias/, comparativas.json", does="All the numbers of every report."),
        dict(id="W2", band="website", cols="B", kind="files", files=[
            ("crimen_tendencia.json", "offences per year per municipality")],
             path="…r2.dev/crimen_tendencia.json", does="The crime trend line."),
        dict(id="W3", band="website", cols="C", kind="files", files=[
            ("catastro_edificios.pmtiles", "buildings for the 3D map")],
             path="…r2.dev/catastro_edificios.pmtiles", does="3D buildings around the address."),
        dict(id="W4", band="website", cols="D", kind="files", files=[
            ("MITECO flood tiles", "loaded live from wmts.mapama.gob.es"),
            ("provincias/index.json", "52 provinces: code, sections, bbox")],
             path="wmts.mapama.gob.es; …r2.dev/provincias/index.json", does="Flood layer and the province index."),
        dict(id="W5", band="website", cols="E", kind="files", files=[
            ("salud/*.geojson", "health points, one file per province"),
            ("educacion/*.geojson", "school points"),
            ("ocio_nocturno/*.geojson", "night-life points (all in provincias/)")],
             path="…r2.dev/provincias/{salud,educacion,ocio_nocturno}/", does="The points on the map layers."),

        # BROWSER -----------------------------------------------------------------------------------------------------
        dict(id="X1", band="browser", cols="A", kind="serve", title="geocoder.js",
             body="Photon (komoot) autocomplete, Nominatim fallback, Spain only; expands 'avda', 'pza'…",
             path="miratuzona.com/js/geocoder.js", does="Address → coordinates (OpenStreetMap)."),
        dict(id="X2", band="browser", cols="BC", kind="serve", title="search.js · the report",
             body="Finds your sección, reads its fields, compares with municipio / provincia / España. Green within 3, 5 and 10 min "
                  "walk by area overlap (turf.js); blends environmental values. Sends the AI request.",
             path="miratuzona.com/js/search.js (448 KB)", does="Builds the whole report in the browser."),
        dict(id="X3", band="browser", cols="D", kind="serve", title="map.js · layers.js",
             body="MapLibre on a CARTO basemap; PMTiles 3D buildings; flood and data layers.",
             path="miratuzona.com/js/map.js, layers.js", does="The map next to the report."),
        dict(id="X4", band="browser", cols="E", kind="serve", title="compatibility.js",
             body="Lifestyle quiz → weighted match score per zone; affordability from income vs price.",
             path="miratuzona.com/js/compatibility.js, para-ti.js, affordability.js", does="'¿Es esta zona para ti?'."),

        # SERVER API ---------------------------------------------------------------------------------------------------
        dict(id="Y1", band="api", cols="A", kind="serve", title="/api/messages",
             body="Chat between a user and the agent who claimed the barrio.",
             path="/api/messages/{send,check,conversation,conversations,revoke}", does="Lead channel for agents."),
        dict(id="Y2", band="api", cols="B", kind="publish", title="/api/report-analysis",
             body="Sends the sección's data and your profile to Claude; returns the AI analysis (90 s limit).",
             path="/api/report-analysis (POST)", does="AI text on top of the report."),
        dict(id="Y3", band="api", cols="C", kind="serve", title="/api/generate-pdf",
             body="PDF report, share link, saved addresses.",
             path="/api/generate-pdf, /api/share, /api/saved-addresses", does="Reports you keep or send."),
        dict(id="Y4", band="api", cols="D", kind="serve", title="/api/expert-reviews",
             body="Agent reviews of your sección; local-area info.",
             path="/api/expert-reviews?cusec=…, /api/local-area", does="Human layer from agents."),
        dict(id="Y5", band="api", cols="E", kind="publish", title="/api/compatibility-summary",
             body="Quiz answers and scores → AI summary; free uses counted.",
             path="/api/compatibility-summary, /api/descubrir-run, /api/preferences", does="AI explanation of the match."),
        dict(id="Y6", band="api", cols="F", kind="serve", title="/api/auth · stripe · events",
             body="Google sign-in, MiraTuZona+ checkout, usage events. Google Analytics after consent.",
             path="/api/auth/*, /api/stripe/checkout, /api/events", does="Accounts, payments, tracking."),
        dict(id="D1", band="api", cols="F", kind="local", title="server database",
             body="Users, plans, saved places, reviews, messages, usage limits.",
             path="not visible", does="Everything personal and commercial."),

        # USE ----------------------------------------------------------------------------------------------------------
        dict(id="U1", band="use", kind="use", title="Report", body="Address → 15 panels, map, AI analysis",
             path="miratuzona.com/buscar", does="The core product."),
        dict(id="U2", band="use", kind="use", title="Descubrir", body="Quiz → zones that fit you",
             path="miratuzona.com/descubrir.html", does="For people who don't know where to live."),
        dict(id="U3", band="use", kind="use", title="Rankings", body="Safest, richest, most / least immigration",
             path="miratuzona.com/ranking/", does="Static pages; traffic from search engines."),
        dict(id="U4", band="use", kind="use", title="Municipio pages", body="One page per municipio and comunidad",
             path="miratuzona.com/municipio/…, /comunidad/…", does="Static pages; traffic from search engines."),
        dict(id="U5", band="use", kind="use", title="PDF report", body="1 free; 10 a month with Plus",
             path="/api/generate-pdf", does="Shareable report."),
        dict(id="U6", band="use", kind="use", title="MiraTuZona+", body="9 €/month: unlimited assistant",
             path="miratuzona.com/precios", does="The paid plan."),
        dict(id="U7", band="use", kind="use", title="Partners", body="Agents claim barrios, get leads",
             path="miratuzona.com/inmobiliarias", does="The B2B side: users become leads."),
    ]

    CHECKS = [
        ("C1", "Crime scale", "observed", "Crime is per city or district, shown at your address as if local.", "report tooltips"),
        ("C2", "Price scale", "observed", "Prices are per city and estimated, while the FAQ says 'no estimates'.", "report tooltip, FAQ"),
        ("C3", "Odd numbers", "observed", "BCN page: robos 0,1 per 1,000, trend +562 %; report shows '17.60159%'.", "municipio/barcelona, report"),
        ("C4", "Licences", "check", "Ookla data is non-commercial; Google Maps data has strict reuse terms. The site sells a plan.", "Ookla, Google terms"),
        ("C5", "AI on top", "observed", "Claude writes text from fixed numbers; no model makes the scores.", "search.js, para-ti.js"),
        ("C6", "Your data", "observed", "Address and profile go to their server and to Claude.", "/api/report-analysis"),
        ("C7", "Claims", "unverified", "'150,000 people a month', testimonials, 23,428 reports: not checkable.", "landing, precios"),
    ]

    # edges: (from, to, how)
    EDGES = [
        ("gA_collect", "F1", "v"), ("gB_collect", "F3", "v"), ("gC_collect", "F4", "v"), ("gD_collect", "F6", "v"),
        ("gE_collect", "F7", "v"), ("gF_collect", "Y6", "v"),
        ("F2", "W1", "v"), ("F3", "W2", "v"), ("F5", "W3", "v"), ("F6", "W4", "v"), ("F8", "W5", "v"),
        ("X2", "Y2", "v"), ("X2", "Y3", "v"), ("X2", "Y4", "v"), ("X2", "Y1", "v"), ("X4", "Y5", "v"),
        ("Y2", "U1", "v"), ("Y5", "U2", "v"), ("Y3", "U5", "v"), ("D1", "U6", "v"), ("Y1", "U7", "v"), ("Y6", "D1", "v"),
    ]

    # ---------------------------------------------------------------- text sizing
    CH = {"display": 7.0, "mono": 7.0, "body": 5.75, "small": 5.4}  # average character width per style (px)


    def wrap(text, width, style):
        n = max(8, int((width - 20) / CH[style]))
        return textwrap.wrap(text, n, break_long_words=(style != "mono")) or [""]


    def esc(s):
        return html.escape(s, quote=True)


    def node_box(n):
        """width and the lines of a node"""
        cols = n.get("cols", "A")
        x = colx(cols[0])
        w = colx(cols[-1]) + CW - x
        n["x"], n["w"] = x, w
        k = n["kind"]
        if k == "files":
            rows = []
            for f, d in n["files"]:
                rows.append(("file", [f]))
                rows.append(("fdesc", wrap(d, w, "small")))
            n["rows"] = rows
            n["h"] = 26 + sum(len(r[1]) * (15 if r[0] == "file" else 13) for r in rows) + 4 * len(n["files"]) + 6
            return
        title_style = "mono" if k in ("func", "local", "git") else "display"
        n["tlines"] = wrap(n["title"], w - 34, title_style)
        n["blines"] = wrap(n.get("body", ""), w, "body") if n.get("body") else []
        h = 12 + 17 * len(n["tlines"])
        if n.get("folder"):
            h += 13
        h += 4 + 14.5 * len(n["blines"])
        if n.get("chip"):
            h += 26
        if k in ("local", "git"):
            h += 12
        n["h"] = h + 8


    for n in NODES:
        node_box(n)

    # ---------------------------------------------------------------- layout: bands, stacks
    HEADER_H = 46               # lane names row
    BAND_PAD = 22
    GAP = 12
    y = HEADER_H
    BAND_Y = {}
    GROUPS = {}                 # "gA_collect" -> rect of the stack
    for key, label, sub in BANDS:
        top = y
        in_band = [n for n in NODES if n["band"] == key]
        if key == "use":
            k = len(in_band)
            uw = (colx("F") + CW - X0 - (k - 1) * 12) / k
            for i, n in enumerate(in_band):
                n["x"], n["w"] = X0 + i * (uw + 12), uw
                n["tlines"] = wrap(n["title"], uw - 20, "display")
                n["blines"] = wrap(n["body"], uw, "body")
                n["h"] = 12 + 17 * len(n["tlines"]) + 4 + 14.5 * len(n["blines"]) + 8
            hmax = max(n["h"] for n in in_band)
            for n in in_band:
                n["y"], n["h"] = top + BAND_PAD + 10, hmax
            y = top + BAND_PAD + 10 + hmax + BAND_PAD
            BAND_Y[key] = (top, y)
            continue
        extra_top = 26 if key == "website" else 0
        bottom = top
        stacks = {}
        for n in in_band:
            stacks.setdefault(n["cols"], []).append(n)
        for cols, stack in stacks.items():
            cy = top + BAND_PAD + extra_top
            for n in stack:
                n["y"] = cy
                cy += n["h"] + (GAP + 6 if key == "build" else GAP)
            bottom = max(bottom, cy - GAP)
            if len(stack) > 1:
                gx = stack[0]["x"] - 6
                GROUPS["g%s_%s" % (cols, key)] = dict(x=gx, y=stack[0]["y"] - 6, w=stack[0]["w"] + 12,
                                                      h=cy - GAP - stack[0]["y"] + 12 - (6 if key == "build" else 0))
        y = bottom + BAND_PAD + (6 if key == "website" else 0)
        BAND_Y[key] = (top, y)

    # website: one container around the files; same height for every file card
    wt, wb = BAND_Y["website"]
    wnodes = [n for n in NODES if n["band"] == "website"]
    hmax = max(n["h"] for n in wnodes)
    for n in wnodes:
        n["h"] = hmax
    WEB_BOX = dict(x=X0 - 8, y=wt + 10, w=colx("F") + CW - X0 + 16, h=wb - wt - 18)
    # serve: same height
    for bk in ("browser", "api"):
        row = [n for n in NODES if n["band"] == bk and n["id"] != "D1"]
        hs = max(n["h"] for n in row)
        for n in row:
            n["h"] = hs

    TOTAL_H = y + 10
    BYID = {n["id"]: n for n in NODES}
    BYID.update(GROUPS)

    # checks rail: from the build band to the serve band
    rail_top, rail_bot = BAND_Y["build"][0] + 8, BAND_Y["api"][1] - 10
    CHK = []
    cy = rail_top + 40
    for cid, name, folder, does, path in CHECKS:
        bl = wrap(does, RAILW, "small")
        h = 12 + 16 + 12 + 13 * len(bl) + 20
        CHK.append(dict(id=cid, title=name, folder=folder, blines=bl, x=RAILX + 8, y=cy, w=RAILW - 16, h=h, path=path, does=does))
        cy += h + 10
    rail_bot = max(rail_bot, cy + 4)


    # ---------------------------------------------------------------- svg drawing
    def lane_of(n):
        c = n.get("cols", "A")[0] if isinstance(n, dict) and "cols" in n else "A"
        return c


    def T(x, y, s, cls, anchor="start"):
        return '<text x="%.1f" y="%.1f" class="%s" text-anchor="%s">%s</text>' % (x, y, cls, anchor, esc(s))


    svg = []
    A = svg.append

    # lane colour defs: arrow markers
    A("<defs>")
    for c, (_, tok) in list(LANES.items()) + [("ink", ("", "--ink"))]:
        A('<marker id="ar%s" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
          '<path d="M0,1 L9,5 L0,9 z" style="fill:var(%s)"/></marker>' % (c, tok))
    A("</defs>")

    # band backgrounds and the stage rail
    for i, (key, label, sub) in enumerate(BANDS):
        t, b = BAND_Y[key]
        if i % 2 == 0:
            A('<rect x="92" y="%.1f" width="%d" height="%.1f" class="band"/>' % (t, VW - 92, b - t))
        # chevron on the left rail
        x0, x1 = 14, 78
        tip = 14
        pts = "%d,%.1f %d,%.1f %d,%.1f %d,%.1f %d,%.1f %d,%.1f" % (
            x0, t + 4, x1, t + 4, x1, b - tip - 2, (x0 + x1) // 2, b - 2, x0, b - tip - 2, x0, t + 4)
        A('<polygon points="%s" class="stage s%d"/>' % (pts, i))
        cx, cy2 = (x0 + x1) / 2, (t + b - tip) / 2
        A('<text x="%.1f" y="%.1f" class="stage-t" text-anchor="middle" transform="rotate(-90 %.1f %.1f)">%s</text>'
          % (cx + 1, cy2 - 4 + 5, cx + 1, cy2 - 4, esc(label)))
        A('<text x="%.1f" y="%.1f" class="stage-s" text-anchor="middle" transform="rotate(-90 %.1f %.1f)">%s</text>'
          % (cx + 16, cy2 + 5, cx + 16, cy2, esc(sub)))

    # lane headers
    for c, (name, tok) in LANES.items():
        x = colx(c)
        A('<rect x="%d" y="10" width="%d" height="26" rx="13" class="lanehead" style="stroke:var(%s)"/>' % (x, CW, tok))
        A('<circle cx="%d" cy="23" r="5" style="fill:var(%s)"/>' % (x + 16, tok))
        A(T(x + 28, 27.5, "%s · %s" % (c, name), "lane-t"))
    A('<rect x="%d" y="10" width="%d" height="26" rx="13" class="lanehead" style="stroke:var(--ink)"/>' % (RAILX, RAILW))
    A(T(RAILX + RAILW / 2, 27.5, "What we noticed", "lane-t", "middle"))

    # build-lane containers (faint) and grouped sources
    for c in COLS:
        stack = [n for n in NODES if n["band"] == "build" and n["cols"] == c]
        if not stack:
            continue
        t = stack[0]["y"] - 10
        b = stack[-1]["y"] + stack[-1]["h"] + 10
        A('<rect x="%d" y="%.1f" width="%d" height="%.1f" rx="10" class="lanebox" style="stroke:var(%s)"/>'
          % (colx(c) - 6, t, CW + 12, b - t, LANES[c][1]))
    for gid, g in GROUPS.items():
        if gid.endswith("_build"):
            continue
        A('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="10" class="group"/>' % (g["x"], g["y"], g["w"], g["h"]))

    # website container
    A('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="12" class="webbox"/>' % (WEB_BOX["x"], WEB_BOX["y"], WEB_BOX["w"], WEB_BOX["h"]))

    # checks rail container
    A('<rect x="%d" y="%.1f" width="%d" height="%.1f" rx="12" class="rail"/>' % (RAILX, rail_top, RAILW, rail_bot - rail_top))
    A(T(RAILX + 12, rail_top + 20, "caveats", "rail-t"))
    A(T(RAILX + 12, rail_top + 33, "from the live site, 22 Nov 2026", "rail-s"))


    # ---------------------------------------------------------------- edges
    def rect(i):
        r = BYID[i]
        return r["x"], r["y"], r["w"], r["h"]


    def edge_colour(src_id):
        n = BYID.get(src_id)
        if src_id.startswith("g"):
            c = src_id[1]
        else:
            c = n.get("cols", "A")[0]
        if src_id in ("S6",):
            return None
        return c


    EDGE_SVG = []
    for a, b, how in EDGES:
        ax, ay, aw, ah = rect(a)
        bx, by, bw, bh = rect(b)
        if not a.startswith("g") and BYID[a]["band"] in ("browser", "api"):
            c = "ink"
        else:
            c = edge_colour(a)
        tok = LANES[c][1] if c in LANES else "--ink"
        style = 'style="stroke:var(%s)" marker-end="url(#ar%s)"' % (tok, c)
        if how.startswith("v"):
            if "@" in how:
                x1 = colx(how.split("@")[1]) + CW / 2
                x2 = bx + bw / 2
            else:
                x1, x2 = ax + aw / 2, bx + bw / 2
            y1, y2 = ay + ah, by - 2
            m = (y1 + y2) / 2
            d = "M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" % (x1, y1, x1, m, x2, m, x2, y2)
        elif how == "into":      # down, then left into the target's right side
            x1, y1 = ax + aw / 2 - 40, ay + ah
            x2, y2 = bx + bw + 2, by + 18
            r = 12
            d = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f" % (x1, y1, x1, y2 - r, x1, y2, x1 - r, y2, x2, y2)
        elif how == "out":       # out of the source's right side, then down into the target's top
            tx = bx + bw / 2 + (30 if b == "W4" else -30)
            y1 = ay + ah - (14 if b == "W4" else 26)
            x1 = ax + aw
            y2 = by - 2
            r = 12
            d = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f" % (x1, y1, tx - r, y1, tx, y1, tx, y1 + r, tx, y2)
        EDGE_SVG.append('<path d="%s" class="edge" %s/>' % (d, style))

    # lane arrows inside the build lanes
    for c in COLS:
        stack = [n for n in NODES if n["band"] == "build" and n["cols"] == c]
        for p, q in zip(stack, stack[1:]):
            x = p["x"] + p["w"] / 2
            EDGE_SVG.append('<path d="M%.1f,%.1f L%.1f,%.1f" class="edge lane" style="stroke:var(%s)" marker-end="url(#ar%s)"/>'
                            % (x, p["y"] + p["h"], x, q["y"] - 2, LANES[c][1], c))

    # public files → browser code
    web_bottom = WEB_BOX["y"] + WEB_BOX["h"]
    for n in NODES:
        if n["band"] != "browser":
            continue
        x = n["x"] + n["w"] / 2
        EDGE_SVG.append('<path d="M%.1f,%.1f L%.1f,%.1f" class="edge" style="stroke:var(--ink)" marker-end="url(#arink)"/>'
                        % (x, web_bottom, x, n["y"] - 2))
    svg.extend(EDGE_SVG)
    A(T(WEB_BOX["x"] + 14, WEB_BOX["y"] + 19, "Cloudflare R2 · pub-38471d37….r2.dev", "web-t halo"))
    A(T(WEB_BOX["x"] + 300, WEB_BOX["y"] + 19, "public files your browser downloads (seen in the network log)", "web-s halo"))


    # ---------------------------------------------------------------- nodes
    def cylinder(x, y, cls):
        return ('<g class="%s"><ellipse cx="%.1f" cy="%.1f" rx="7" ry="2.6"/>'
                '<path d="M%.1f,%.1f v9 a7,2.6 0 0 0 14,0 v-9"/></g>' % (cls, x + 7, y + 2.6, x, y + 2.6))


    def tag(x, y, s, tok):
        w = 8 + 6.6 * len(s)
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="15" rx="7.5" class="tag" style="fill:var(%s)"/>'
                '<text x="%.1f" y="%.1f" class="tag-t" text-anchor="middle">%s</text>' % (x - w, y, w, tok, x - w / 2, y + 11, esc(s)))


    for n in NODES:
        x, y0, w, h, k = n["x"], n["y"], n["w"], n["h"], n["kind"]
        c = n.get("cols", "A")[0] if k != "use" else None
        tok = LANES[c][1] if c else "--ink"
        if k == "S6":
            pass
        cls = {"source": "n-source", "local": "n-local", "git": "n-git", "func": "n-func", "files": "n-files",
               "serve": "n-serve", "publish": "n-publish", "use": "n-use"}[k]
        style = ' style="--lc:var(%s)"' % tok
        A('<g class="node %s"%s>' % (cls, style))
        A('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%d" class="box"/>' % (x, y0, w, h, 6 if k == "func" else 9))
        if k == "files":
            yy = y0 + 32
            A(tag(x + w - 8, y0 + 7, n["id"], "--lc"))
            for kind, lines in n["rows"]:
                for ln in lines:
                    if kind == "file":
                        A(T(x + 10, yy, ln, "f-file"))
                        yy += 15
                    else:
                        A(T(x + 10, yy - 2, ln, "f-desc"))
                        yy += 13
                if kind == "fdesc":
                    yy += 4
            A("</g>")
            continue
        A(tag(x + w - 8, y0 + 7, n["id"], "--lc" if k not in ("use", "serve", "publish") else "--ink"))
        yy = y0 + 22
        tx = x + 12
        if k in ("local", "git"):
            A(cylinder(x + 10, y0 + 10, "cyl"))
            tx = x + 30
        tcls = {"func": "t-func", "local": "t-store", "git": "t-store"}.get(k, "t-display")
        for ln in n["tlines"]:
            A(T(tx, yy, ln, tcls))
            yy += 17
        if n.get("folder"):
            A(T(tx, yy - 4, n["folder"], "t-folder"))
            yy += 13
        yy += 2
        for ln in n["blines"]:
            A(T(x + 12, yy, ln, "t-body"))
            yy += 14.5
        if n.get("chip"):
            cw = 10 + 5.7 * len(n["chip"])
            A('<rect x="%.1f" y="%.1f" width="%.1f" height="17" rx="8.5" class="chip"/>' % (x + 11, yy - 6, cw))
            A(T(x + 16, yy + 6, n["chip"], "chip-t"))
        if k in ("local", "git"):
            lab = "not visible" if k == "local" else "public file"
            A(T(x + w - 10, y0 + h - 8, lab, "t-where", "end"))
        A("</g>")

    for ck in CHK:
        x, y0, w, h = ck["x"], ck["y"], ck["w"], ck["h"]
        A('<g class="node n-check"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="6" class="box"/>' % (x, y0, w, h))
        A(tag(x + w - 6, y0 + 6, ck["id"], "--ink"))
        A(T(x + 9, y0 + 34, ck["title"], "t-check"))
        A(T(x + 9, y0 + 47, ck["folder"], "t-folder"))
        yy = y0 + 62
        for ln in ck["blines"]:
            A(T(x + 9, yy, ln, "t-small"))
            yy += 13
        A("</g>")

    SVG = ('<svg viewBox="0 0 %d %d" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="dgt">'
           '<title id="dgt">MiraTuZona pipeline: sources, offline build, public files, browser code, server routes and what people see</title>%s</svg>'
           % (VW, TOTAL_H, "\n".join(svg)))

    # ---------------------------------------------------------------- key table
    KIND_NAME = {"source": "source", "local": "not visible", "git": "public file", "func": "step (inferred)",
                 "files": "website files", "serve": "code / route", "publish": "AI (Claude)", "use": "site section"}
    rows = []
    for key, label, sub in BANDS:
        rows.append('<tr class="kh"><th colspan="4">%s <span>%s</span></th></tr>' % (esc(label), esc(sub)))
        for n in NODES:
            if n["band"] != key:
                continue
            name = n.get("title") or ", ".join(f for f, _ in n["files"])
            lane = LANES[n["cols"][0]][0] if n.get("cols") and len(n["cols"]) == 1 else "—"
            rows.append('<tr><td class="kid">%s</td><td><b>%s</b><br><code>%s</code></td><td>%s</td><td>%s</td></tr>'
                        % (esc(n["id"]), esc(name), esc(n["path"]), esc(n["does"]), esc(KIND_NAME[n["kind"]] + " · " + lane)))
    rows.append('<tr class="kh"><th colspan="4">What we noticed <span>caveats from the live site</span></th></tr>')
    for ck in CHK:
        rows.append('<tr><td class="kid">%s</td><td><b>%s</b><br><code>%s</code></td><td>%s</td><td>caveat</td></tr>'
                    % (esc(ck["id"]), esc(ck["title"]), esc(ck["path"]), esc(ck["does"])))
    KEY = "\n".join(rows)

    legend_lanes = "".join('<li><i style="background:var(%s)"></i>%s · %s</li>' % (tok, c, esc(name)) for c, (name, tok) in LANES.items())

    PAGE = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>MiraTuZona Pipeline</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700;800&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;700&display=swap">
<style>
/* Layout: one wide stage-by-stage diagram (collect → use) in six coloured lanes, then a key of every labelled item.
   Tokens follow the NOMAD website: grey paper, ink, neon for the one thing that goes public. */
:root {
  --paper: #D3D5D0; --sheet: #ECEDE8; --band: #C9CBC6; --ink: #111211; --muted: #5F615D; --line: #9EA09B;
  --neon: #E5FF00; --neon-ink: #111211;
  --lA: #3F8F5A; --lB: #2C5D8F; --lC: #6B7A2E; --lD: #B57A1E; --lE: #C4473A; --lF: #7D5BA6;
  --display: "Inter Tight", "Inter", system-ui, sans-serif;
  --body: "Inter", system-ui, -apple-system, "Segoe UI", sans-serif;
  --mono: "JetBrains Mono", ui-monospace, "Cascadia Mono", Consolas, monospace;
}
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --paper: #121312; --sheet: #1C1D1B; --band: #171816; --ink: #ECEDE8; --muted: #A9ABA5; --line: #3A3C38;
  --lA: #6CBB85; --lB: #79A6D6; --lC: #B5C46A; --lD: #DDA548; --lE: #E2766B; --lF: #B89BE0; color-scheme: dark } }
:root[data-theme="dark"] {
  --paper: #121312; --sheet: #1C1D1B; --band: #171816; --ink: #ECEDE8; --muted: #A9ABA5; --line: #3A3C38;
  --lA: #6CBB85; --lB: #79A6D6; --lC: #B5C46A; --lD: #DDA548; --lE: #E2766B; --lF: #B89BE0; color-scheme: dark }
body { background: var(--paper); color: var(--ink); font-family: var(--body); }
.wrap { padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 28px 48px; max-width: 1640px; margin: 0 auto; display: grid; gap: 22px; }
.wrap > * { min-width: 0; }
header { display: grid; gap: 10px; }
h1 { font-family: var(--display); font-weight: 800; font-size: clamp(28px, 4vw, 44px); letter-spacing: -0.02em; margin: 0;
  text-wrap: balance; }
h1 mark { background: var(--neon); color: var(--neon-ink); padding: 0 .18em; }
.lede { max-width: 72ch; margin: 0; line-height: 1.55; color: var(--ink); }
.lede code, td code { font-family: var(--mono); font-size: .9em; }
.legend { display: flex; flex-wrap: wrap; gap: 8px 22px; padding: 0; margin: 4px 0 0; list-style: none; font-size: 12.5px; color: var(--muted); }
.legend li { display: flex; align-items: center; gap: 7px; }
.legend i { width: 11px; height: 11px; border-radius: 50%; display: inline-block; }
.legend .k { width: 22px; height: 13px; border-radius: 3px; border: 1.4px solid var(--ink); background: var(--sheet); }
.legend .k.local { border-style: dashed; background: transparent; }
.legend .k.func { border-color: var(--muted); border-radius: 2px; }
.legend .k.neon { background: var(--neon); }
.diagram { overflow-x: auto; border-radius: 14px; background: var(--paper); }
.diagram svg { display: block; width: 100%; min-width: 1180px; height: auto; }
/* svg classes */
.band { fill: var(--band); opacity: .55; }
.stage { stroke: none; }
.s0 { fill: #2C5D8F; } .s1 { fill: #5F615D; } .s2 { fill: #3F8F5A; } .s3 { fill: #4A4F55; }
.s4 { fill: #B57A1E; } .s5 { fill: #111211; } .s6 { fill: #C4473A; } .s7 { fill: #7D5BA6; }
.stage-t { font: 800 15px var(--display); fill: #fff; letter-spacing: .06em; text-transform: uppercase; }
.stage-s { font: 500 10px var(--mono); fill: #fff; opacity: .8; }
.lanehead { fill: var(--sheet); stroke-width: 1.4; }
.lane-t { font: 700 12.5px var(--display); fill: var(--ink); }
.lanebox { fill: none; stroke-width: 1; stroke-dasharray: 2 4; opacity: .7; }
.group { fill: none; stroke: var(--line); stroke-width: 1; stroke-dasharray: 3 3; }
.webbox { fill: none; stroke: var(--ink); stroke-width: 1.6; }
.web-t { font: 700 13px var(--mono); fill: var(--ink); }
.halo { paint-order: stroke; stroke: var(--paper); stroke-width: 5px; stroke-linejoin: round; }
.web-s { font: 400 11px var(--body); fill: var(--muted); }
.rail { fill: var(--sheet); fill-opacity: .55; stroke: var(--ink); stroke-width: 1; stroke-dasharray: 5 3; }
.rail-t { font: 700 12px var(--display); fill: var(--ink); }
.rail-s { font: 400 10.5px var(--body); fill: var(--muted); }
.edge { fill: none; stroke-width: 1.6; }
.edge.lane { stroke-width: 1.3; }
.node .box { fill: var(--sheet); stroke: var(--ink); stroke-width: 1.2; }
.n-source .box { stroke: var(--lc); stroke-width: 1.6; }
.n-local .box { fill: none; stroke: var(--lc); stroke-dasharray: 5 3; stroke-width: 1.4; }
.n-git .box { stroke: var(--lc); stroke-width: 1.6; }
.n-func .box { fill: color-mix(in srgb, var(--lc) 13%, var(--sheet)); stroke: var(--lc); stroke-width: 1.1; }
.n-files .box { fill: var(--sheet); stroke: var(--lc); stroke-width: 1.4; }
.n-serve .box { stroke: var(--ink); stroke-width: 1.6; }
.n-publish .box { fill: var(--neon); stroke: #111211; stroke-width: 1.6; }
.n-publish text { fill: #111211 !important; }
.n-use .box { fill: var(--sheet); stroke: var(--ink); stroke-width: 1.2; }
.n-check .box { fill: var(--sheet); stroke: var(--line); stroke-width: 1; }
.cyl ellipse, .cyl path { fill: none; stroke: var(--lc); stroke-width: 1.4; }
.tag { opacity: 1; }
.tag-t { font: 700 9.5px var(--mono); fill: var(--paper); }
.n-publish .tag-t { fill: var(--neon) !important; }
.n-publish .tag { fill: #111211 !important; }
.t-display { font: 700 13.5px var(--display); fill: var(--ink); }
.t-func { font: 700 11.5px var(--mono); fill: var(--ink); }
.t-store { font: 700 11.5px var(--mono); fill: var(--ink); }
.t-folder { font: 400 10px var(--mono); fill: var(--muted); }
.t-body { font: 400 11px var(--body); fill: var(--ink); }
.t-small { font: 400 10.3px var(--body); fill: var(--ink); }
.t-check { font: 700 11px var(--mono); fill: var(--ink); }
.t-where { font: 500 9px var(--mono); fill: var(--muted); letter-spacing: .03em; }
.chip { fill: none; stroke: var(--muted); stroke-width: 1; }
.chip-t { font: 500 9.5px var(--mono); fill: var(--muted); }
.f-file { font: 700 11.5px var(--mono); fill: var(--ink); }
.f-desc { font: 400 10.3px var(--body); fill: var(--muted); }
/* key table */
h2 { font-family: var(--display); font-size: 22px; margin: 8px 0 0; }
.keywrap { overflow-x: auto; }
table { border-collapse: collapse; width: 100%; min-width: 640px; font-size: 13px; background: var(--sheet); border-radius: 10px; overflow: hidden; }
th, td { text-align: left; padding: 8px 12px; vertical-align: top; border-bottom: 1px solid var(--line); }
td code { color: var(--muted); font-size: 11.5px; word-break: break-all; }
.kh th { background: var(--band); font-family: var(--display); font-size: 14px; letter-spacing: .02em; }
.kh th span { font: 400 12px var(--mono); color: var(--muted); margin-left: 8px; }
.kid { font: 700 12px var(--mono); white-space: nowrap; }
td:last-child { color: var(--muted); font-size: 12px; white-space: nowrap; }
footer { font-size: 12.5px; color: var(--muted); line-height: 1.6; max-width: 90ch; }
footer code { font-family: var(--mono); }
</style>
<div class="wrap">
<header>
  <h1>How <mark>MiraTuZona</mark> works</h1>
  <p class="lede">miratuzona.com turns an address in Spain into a report on its sección censal: income, safety, prices, tourism,
  flood, noise, air, climate, health, schools, night life and internet, compared with the municipio, the provincia and Spain, plus
  an AI-written analysis. Read from the public site on 22 Nov 2026: what it says, the files its pages download and its JavaScript.
  Their offline build is not public, so the Build boxes are inferred from the data fields. Every box has an id
  (S = source, F = build step, W = public file, X = browser code, Y = server route, D = database, U = what people see, C = caveat).</p>
  <ul class="legend">
    @@LEGEND@@
    <li><span class="k"></span>source / public file</li>
    <li><span class="k local"></span>not visible</li>
    <li><span class="k func"></span>build step (inferred)</li>
    <li><span class="k neon"></span>AI (Claude API)</li>
  </ul>
</header>
<div class="diagram">@@SVG@@</div>
<section>
  <h2>Key</h2>
  <div class="keywrap"><table>
  <thead><tr><th>Id</th><th>Name and path</th><th>What it does</th><th>Kind · lane</th></tr></thead>
  <tbody>@@KEY@@</tbody></table></div>
</section>
<footer>
  Observed: page text and tooltips (buscar, precios, inmobiliarias, ranking, municipio/barcelona), the network requests of one report
  (Carrer de Verdi 50, Barcelona) and the site's JavaScript files (geocoder, search, layers, para-ti, zone-messaging, auth).
  Not visible: their server code, the database and how the offline build runs. Cookies were not accepted.
</footer>
</div>
"""
    PAGE = PAGE.replace("@@LEGEND@@", legend_lanes).replace("@@SVG@@", SVG).replace("@@KEY@@", KEY)

    OUT.write_text(PAGE, encoding="utf-8")
    print("wrote", OUT, "%.0f KB" % (OUT.stat().st_size / 1024), "diagram %d x %d" % (VW, TOTAL_H))


DIAGRAMS = {"nomad": nomad, "miratuzona": miratuzona}

if __name__ == "__main__":
    for name in sys.argv[1:] or DIAGRAMS:
        DIAGRAMS[name]()
