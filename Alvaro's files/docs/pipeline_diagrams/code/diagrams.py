"""The pipeline diagrams, in one file. Run from the repo root:
  python "Alvaro's files/docs/pipeline_diagrams/code/diagrams.py" [nomad | miratuzona]   # the diagram pages (no name: both)
      -> output/nomad_pipeline.html   NOMAD: every source, store, script and website file
      -> output/miratuzona_pipeline.html   MiraTuZona, reverse-engineered from its public site (22 Nov 2026)
  python ".../diagrams.py" miro nomad|mtz          # the same flow as a Miro board (canvas-composer SVG) -> output/<which>_miro.svg
  python ".../diagrams.py" poster <pseudo> <generator.py> <diagram.html> <name> <credit> <out.html>
                                                     # a .pseudo text (code/*.pseudo) as a poster page in the diagram's style
  python ".../diagrams.py" trim                    # crop output/*_pseudo_raw.png screenshots -> *_pipeline_pseudocode.png
Edit the NODES / EDGES lists inside a diagram's function and run again.
Nothing is published: the pages stay on this computer until the team decides.
"""
import html
import re
import xml.dom.minidom
from xml.sax.saxutils import escape
import pathlib
import sys
import textwrap

TOPIC = pathlib.Path(__file__).resolve().parents[1]           # Alvaro's files/docs/pipeline_diagrams/
CODE, OUTDIR = TOPIC / "code", TOPIC / "output"


# ======================================================================================================================
# NOMAD (was make_pipeline_diagram.py)
# NOMAD - the pipeline diagram: every source, store, script and website file, and how data flows between them.
#
# Writes outputs/nomad_pipeline.html (one self-contained page: an SVG diagram and a key table).
# Edit the NODES / EDGES lists below and run again:   python outputs/make_pipeline_diagram.py
# Nothing is published: the page stays on this computer until the team decides.
# ======================================================================================================================

def nomad():
    OUT = OUTDIR / "nomad_pipeline.html"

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
             body="One answer per premises: the first reason that applies.",
             path="nomad/02_Code/src/check/avoid.py", does="Not allowed / keep as a shop (no home passes the checks) / candidate, first reason that applies."),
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
    OUT = OUTDIR / "miratuzona_pipeline.html"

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


# ======================================================================================================================
# MIRO: the NOMAD and MiraTuZona flowcharts as Miro canvas-composer SVG (native, editable shapes) (was miro_flow.py)

# lane colours (Miro diagram palette triplets: fill, stroke, ink)
MIRO_C = {
    "A": ("#B3E65F", "#84AC43", "#2F440B"),   # green
    "B": ("#A0C4FB", "#6A8BBF", "#14315E"),   # blue
    "C": ("#BDD1B9", "#879983", "#273920"),   # sage
    "D": ("#FFB575", "#CA7933", "#542700"),   # orange
    "E": ("#FD9AE7", "#D04EB3", "#511341"),   # pink
    "F": ("#B8ACFB", "#7D6DD4", "#231266"),   # purple
    "q": ("#9CE6FF", "#4FB1D3", "#1C4657"),   # question (decision)
    "t": ("#81E7DE", "#25B6A9", "#0E4343"),   # start / stop
    "n": ("#FFE86D", "#CBB333", "#574900"),   # publish / AI (neon)
    "w": ("#FFFFFF", "#757575", "#1a1a1a"),   # plain step
}
MIRO_SIZE = {"step": (250, 96), "io": (270, 96), "q": (280, 150), "term": (250, 76), "can": (250, 100), "go": (96, 96)}
MIRO_SHAPE = {"step": None, "io": "parallelogram", "q": "rhombus", "term": "round_rectangle", "can": "can", "go": None}


def miro_label(title, body=""):
    s = f"<b>{title}</b>" + (f"<br>{body}" if body else "")
    return escape(s, {'"': "&quot;"})


class Flow:
    def __init__(self):
        self.nodes, self.edges = [], []

    def n(self, nid, kind, cx, cy, col, title, body="", w=None, dashed=False):
        W, H = MIRO_SIZE[kind]
        W = w or W
        self.nodes.append(dict(id=nid, kind=kind, cx=cx, cy=cy, w=W, h=H, col=col, title=title, body=body, dashed=dashed))

    def e(self, a, b, s="bottom", t="top", text=""):
        self.edges.append((a, b, s, t, text))

    def svg(self, did, title):
        P = 40
        x0 = min(n["cx"] - n["w"] / 2 for n in self.nodes)
        y0 = min(n["cy"] - n["h"] / 2 for n in self.nodes)
        dx, dy = P - x0, P - y0
        by = {n["id"]: n for n in self.nodes}
        out = []
        for n in self.nodes:
            f, s, ink = MIRO_C[n["col"]]
            x, y = n["cx"] - n["w"] / 2 + dx, n["cy"] - n["h"] / 2 + dy
            dash = ' stroke-dasharray="5,5"' if n["dashed"] else ""
            if n["kind"] == "go":
                out.append(f'<circle id="{n["id"]}" cx="{n["cx"] + dx:.0f}" cy="{n["cy"] + dy:.0f}" r="{n["w"] / 2:.0f}" fill="{f}" '
                           f'stroke="{s}" stroke-width="2" data-text-color="{ink}" data-font-size="14" data-content="{miro_label(n["title"], n["body"])}" />')
                continue
            shp = f' data-shape="{MIRO_SHAPE[n["kind"]]}"' if MIRO_SHAPE[n["kind"]] else ""
            out.append(f'<rect id="{n["id"]}"{shp} x="{x:.0f}" y="{y:.0f}" width="{n["w"]}" height="{n["h"]}" fill="{f}" stroke="{s}" '
                       f'stroke-width="2"{dash} data-text-color="{ink}" data-font-size="14" data-content="{miro_label(n["title"], n["body"])}" />')

        def pt(n, side):
            cx, cy, w, h = n["cx"] + dx, n["cy"] + dy, n["w"], n["h"]
            return {"top": (cx, cy - h / 2), "bottom": (cx, cy + h / 2), "left": (cx - w / 2, cy), "right": (cx + w / 2, cy)}[side]

        for i, (a, b, s, t, text) in enumerate(self.edges):
            (x1, y1), (x2, y2) = pt(by[a], s), pt(by[b], t)
            lab = f' data-content="{escape(text)}"' if text else ""
            out.append(f'<line id="{did}_e{i}" x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="#313131" stroke-width="2" '
                       f'data-arrow="end" data-shape="elbowed" data-start="{a}" data-end="{b}" data-start-side="{s}" data-end-side="{t}"{lab} />')
        W = max(n["cx"] + n["w"] / 2 for n in self.nodes) + dx + P
        H = max(n["cy"] + n["h"] / 2 for n in self.nodes) + dy + P
        return W, H, out


def miro_board(title, sub, sections, legend_lanes, caveats=None):
    parts, X, Y0 = [], 0, 520
    parts.append(f'<text x="0" y="70" font-size="67" font-weight="bold" fill="#1a1a1a">{escape(title)}</text>')
    parts.append(f'<textArea x="0" y="110" width="2400" font-size="24" fill="#595959">{escape(sub)}</textArea>')
    # legend: shapes, then lanes
    lx = 0
    for kind, col, t in [("term", "t", "Start / Stop"), ("io", "w", "Input / output"), ("step", "w", "Step"),
                         ("q", "q", "Question (if)"), ("can", "w", "Stored data"), ("step", "n", "Publish / AI"),
                         ("go", "w", "Go to part")]:
        f, s, ink = MIRO_C[col]
        if kind == "go":
            parts.append(f'<circle cx="{lx + 50}" cy="250" r="44" fill="{f}" stroke="{s}" stroke-width="2" data-text-color="{ink}" data-font-size="14" data-content="{escape(t)}" />')
            lx += 130
            continue
        shp = f' data-shape="{MIRO_SHAPE[kind]}"' if MIRO_SHAPE[kind] else ""
        parts.append(f'<rect{shp} x="{lx}" y="210" width="200" height="80" fill="{f}" stroke="{s}" stroke-width="2" data-text-color="{ink}" data-font-size="14" data-content="{escape(t)}" />')
        lx += 230
    parts.append(f'<rect x="{lx}" y="210" width="200" height="80" fill="#FFFFFF" stroke="#757575" stroke-width="2" stroke-dasharray="5,5" data-text-color="#1a1a1a" data-font-size="14" data-content="Dashed: inferred" />' if caveats else "")
    lx = 0
    for k, t in legend_lanes:
        f, s, ink = MIRO_C[k]
        parts.append(f'<rect x="{lx}" y="330" width="260" height="64" rx="12" fill="{f}" stroke="{s}" stroke-width="2" data-text-color="{ink}" data-font-size="16" data-font-weight="bold" data-content="{escape(t)}" />')
        lx += 290
    # sections
    for i, (ftitle, flow, code) in enumerate(sections):
        W, H, nodes = flow.svg(f"d{i}", ftitle)
        code_lines = code.strip("\n").count("\n") + 1
        cw, ch = max(W, 900), code_lines * 24 + 90
        fw, fh = cw + 128, H + ch + 64 * 3
        parts.append(f'<g id="f{i}" transform="translate({X},{Y0})" data-frame="{escape(ftitle)}">')
        parts.append(f'<rect data-type="frame" x="0" y="0" width="{fw:.0f}" height="{fh:.0f}" fill="#ffffff" data-title="{escape(ftitle)}" />')
        parts.append(f'<g id="d{i}" data-diagram="{escape(ftitle)}" data-width="{W:.0f}" data-height="{H:.0f}" transform="translate(64,64)">')
        parts += nodes
        parts.append("</g>")
        parts.append(f'<rect data-type="custom-widget" data-widget-type="code" data-language="python" data-title="pseudocode" '
                     f'data-line-numbers="false" x="64" y="{H + 128:.0f}" width="{cw:.0f}" height="{ch}" fill="none" stroke="none">'
                     f'{escape(code.strip(chr(10)))}</rect>')
        parts.append("</g>")
        X += fw + 160
    if caveats:
        cw = 560
        parts.append(f'<g id="fc" transform="translate({X},{Y0})" data-frame="What we noticed">')
        parts.append(f'<rect data-type="frame" x="0" y="0" width="{cw + 128}" height="{64 * 2 + len(caveats) * 130 - 20}" fill="#ffffff" data-title="What we noticed" />')
        for j, (cid, t, b) in enumerate(caveats):
            parts.append(f'<rect x="64" y="{64 + j * 130}" width="{cw}" height="110" rx="12" fill="#FFFFFF" stroke="#757575" stroke-width="2" '
                         f'data-text-color="#1a1a1a" data-font-size="16" data-text-align="left" data-content="{miro_label(cid + " " + t, b)}" />')
        parts.append("</g>")
    return '<svg xmlns="http://www.w3.org/2000/svg">\n' + "\n".join(p for p in parts if p) + "\n</svg>"


# ------------------------------------------------------------------ NOMAD
def miro_nomad():
    b = Flow()
    xs = [150, 450, 750, 1050, 1350, 1650]
    b.n("n_start", "term", 900, 60, "t", "Start", "build the data on your computer")
    r = [230, 390, 550, 710, 870]
    b.n("n_S1", "io", xs[0], r[0], "A", "S1 S2", "empty shops, zone map")
    b.n("n_D1", "can", xs[0], r[1], "A", "D1", "data/barcelona/")
    b.n("n_F1", "step", xs[0], r[2], "A", "F1 zoning.py", "the zone of each door")
    b.n("n_F2", "step", xs[0], r[3], "A", "F2 avoid.py", "a category per shop")
    b.n("n_R1", "can", xs[0], r[4], "A", "R1", "06_Results/")
    b.n("n_S3", "io", xs[1], r[0], "B", "S3 S4", "Catastro buildings, CAT file")
    b.n("n_D2", "can", xs[1], r[1], "B", "D2", "catastro/ (not in git)")
    b.n("n_F3", "step", xs[1], r[2], "B", "F3 F4", "buildings, shop shells")
    b.n("n_F5", "step", xs[1], r[3], "B", "F5 F6 F7", "warehouses, buildings, facts")
    b.n("n_F8", "step", xs[1], r[4], "B", "F8 annex4_grup.py", "Grup B, C or D")
    b.n("n_S5", "io", xs[2], r[0], "C", "S5", "trees, districts")
    b.n("n_F9", "step", xs[2], r[2], "C", "F9 districts.py", "the 10 districts")
    b.n("n_F10", "step", xs[2], r[3], "C", "F10 add_trees.py", "trees in the 3D city")
    b.n("n_S6", "io", 1200, r[0], "D", "S6", "22 official law texts", w=520)
    b.n("n_D3", "can", xs[3], r[1], "D", "D3", "laws cut by article")
    b.n("n_F11", "step", xs[3], r[2], "D", "F11 F12", "fetch, OCR, merge")
    b.n("n_F13", "step", xs[3], r[3], "D", "F13 F14", "16 rule cards")
    b.n("n_R2", "can", xs[3], r[4], "D", "R2", "rules.json")
    b.n("n_D4", "can", xs[4], r[1], "E", "D4", "sources.lock.json (pinned)")
    b.n("n_F15", "step", xs[4], r[2], "E", "F15 get_rulebook.py", "the pinned PDFs")
    b.n("n_F16", "step", xs[4], r[3], "E", "F16", "compile the law book")
    b.n("n_S7", "io", xs[5], r[0], "F", "S7 S8", "weather, EN 17037")
    b.n("n_D5", "can", xs[5], r[1], "F", "D5", "TMYx .epw")
    b.n("n_F17", "step", xs[5], r[2], "F", "F17 F18", "80 variants + real shops")
    b.n("n_F19", "step", xs[5], r[3], "F", "F19 F20", "Radiance, 2,04 % target")
    b.n("n_R3", "can", xs[5], r[4], "F", "R3", "exp1_daylight/")
    b.n("n_F21", "step", 900, 1060, "w", "F21 F22 assemble", "build_site.py, daylight_validated.py", w=420)
    b.n("n_W", "io", 900, 1220, "w", "W1 to W6", "the website files in 04_Website/", w=420)
    b.n("n_go2", "go", 900, 1370, "w", "Go to 2")
    for s in ["n_S1", "n_S3", "n_S5", "n_S6", "n_S7"]:
        b.e("n_start", s)
    for col in [["n_S1", "n_D1", "n_F1", "n_F2", "n_R1"], ["n_S3", "n_D2", "n_F3", "n_F5", "n_F8"], ["n_S5", "n_F9", "n_F10"],
                ["n_D3", "n_F11", "n_F13", "n_R2"], ["n_D4", "n_F15", "n_F16"], ["n_S7", "n_D5", "n_F17", "n_F19", "n_R3"]]:
        for a, c in zip(col, col[1:]):
            b.e(a, c)
        b.e(col[-1], "n_F21")
    b.e("n_S6", "n_D3"); b.e("n_S6", "n_D4")
    b.e("n_F21", "n_W"); b.e("n_W", "n_go2")

    c = Flow()
    S, R, L = 480, 880, 130
    c.n("c_in", "go", S, 50, "w", "From 1")
    c.n("c_X1", "step", S, 190, "w", "X1 python serve.py", "open the site on your computer")
    c.n("c_q1", "q", S, 370, "q", "C1 C3", "quotes match the PDFs and the golden set passes?")
    c.n("c_fix", "step", R, 370, "D", "Fix the rule card", "F13, then rebuild")
    c.n("c_q2", "q", S, 570, "q", "C2", "a law changed online?")
    c.n("c_show", "io", R, 570, "E", "Show the changed articles")
    c.n("c_q3", "q", R, 760, "q", "People agree?")
    c.n("c_back", "go", 1240, 570, "w", "Back to 1")
    c.n("c_pr", "step", S, 950, "w", "Open a PR", "ask to add the changes to main")
    c.n("c_q4", "q", S, 1130, "q", "PR merged into main?")
    c.n("c_rev", "step", L, 1130, "w", "Review and fix")
    c.n("c_pub", "step", S, 1310, "n", "X3 Publish", "to the team's artifact, only from main")
    c.n("c_end", "term", S, 1460, "t", "Website is live")
    c.e("c_in", "c_X1"); c.e("c_X1", "c_q1")
    c.e("c_q1", "c_fix", "right", "left", "No"); c.e("c_fix", "c_back", "right", "top")
    c.e("c_q1", "c_q2", text="Yes")
    c.e("c_q2", "c_show", "right", "left", "Yes"); c.e("c_show", "c_q3")
    c.e("c_q3", "c_back", "right", "bottom", "Yes: accept, rebuild")
    c.e("c_q3", "c_pr", "bottom", "right", "No: keep the pinned version")
    c.e("c_q2", "c_pr", text="No")
    c.e("c_pr", "c_q4")
    c.e("c_q4", "c_rev", "left", "right", "No"); c.e("c_rev", "c_pr", "top", "left")
    c.e("c_q4", "c_pub", text="Yes"); c.e("c_pub", "c_end")

    u = Flow()
    S, R, L = 520, 900, 140
    u.n("u_start", "term", S, 50, "t", "Person opens NOMAD", "X2 index.html")
    u.n("u_in", "io", S, 200, "w", "Input", "an address, or a shop on the map")
    u.n("u_find", "step", S, 360, "A", "Find the shop", "W1 premises.json")
    u.n("u_q1", "q", S, 540, "q", "F1 zone allows homes?", "PGM art. 225.7")
    u.n("u_chk", "io", L, 720, "A", "Risky", "the local plan decides")
    u.n("u_no", "io", R, 720, "A", "Homes not allowed", "and the reason")
    u.n("u_yes", "step", S, 720, "A", "F2 candidate", "or keep as a shop: no home fits")
    u.n("u_bld", "step", S, 890, "B", "Show the building", "2D, 3D and Annex 4 group (W2)")
    u.n("u_q2", "q", S, 1070, "q", "W6 simulated in Radiance?", "5 shops")
    u.n("u_lit", "step", R, 1250, "F", "Show the lit depth")
    u.n("u_soon", "step", L, 1250, "w", "Daylight: coming")
    u.n("u_out", "io", S, 1420, "D", "Output", "the answer, rule cards W4, the laws W5")
    u.n("u_q3", "q", S, 1600, "q", "Another shop?")
    u.n("u_end", "term", S, 1770, "t", "Stop")
    u.e("u_start", "u_in"); u.e("u_in", "u_find"); u.e("u_find", "u_q1")
    u.e("u_q1", "u_chk", "left", "top", "CHECK"); u.e("u_q1", "u_no", "right", "top", "NO"); u.e("u_q1", "u_yes", text="YES")
    u.e("u_chk", "u_bld", "bottom", "left"); u.e("u_no", "u_bld", "bottom", "right"); u.e("u_yes", "u_bld")
    u.e("u_bld", "u_q2")
    u.e("u_q2", "u_lit", "right", "top", "Yes"); u.e("u_q2", "u_soon", "left", "top", "No")
    u.e("u_lit", "u_out", "bottom", "right"); u.e("u_soon", "u_out", "bottom", "left")
    u.e("u_out", "u_q3")
    u.e("u_q3", "u_in", "left", "left", "Yes"); u.e("u_q3", "u_end", text="No")

    code1 = """
# 1. Build the data (runs on your computer)
sources = download(S1 ... S8)

# the six lanes run side by side
A:  D1 = store(S1, S2);  F1 zone of each door;  F2 category  ->  R1
B:  D2 = store(S3, S4);  F3 F4 buildings;  F5 F6 F7 facts;  F8 Annex 4 group
C:  F9 districts(S5);  F10 trees in the 3D city
D:  D3 = cut(S6);  F11 F12 fetch, OCR, merge;  F13 F14 rule cards  ->  R2
E:  D4 = pin(S6);  F15 download the pinned PDFs;  F16 law book
F:  D5 = store(S7);  F17 F18 variants;  F19 F20 Radiance + target  ->  R3

W1 ... W6 = F21 F22 assemble(R1, R2, R3, ...)
go to 2
"""
    code2 = """
# 2. Check and publish
X1 serve the site on your computer
if not (C1 quotes match the PDFs and C3 golden set passes):
    fix the rule card (F13)
    go to 1
if C2 a law changed online:
    show the changed articles
    if people agree:
        accept the new version in D4
        go to 1
    # else: keep the pinned version
open a PR
while the PR is not merged into main:
    review and fix
X3 publish to the team's artifact
stop  # the website is live
"""
    code3 = """
# 3. Find your shop (what people see)
repeat:
    place = input(address or shop on the map)
    shop = find(W1, place)
    zone = F1 PGM art. 225.7 (shop)
    if zone == CHECK:   say "Risky: the local plan decides"
    elif zone == NO:    say "Homes not allowed" + reason
    else:               say F2 candidate, or keep as a shop (no home fits)
    show W2 building in 2D / 3D and its Annex 4 group
    if shop in W6 (5 simulated shops):  show lit depth
    else:                               say "Daylight: coming"
    output answer + rule cards W4 + laws W5
until no other shop
stop
"""
    lanes = [("A", "A  Shops & zoning"), ("B", "B  Buildings"), ("C", "C  City context"), ("D", "D  Rule cards"),
             ("E", "E  The law book"), ("F", "F  Daylight")]
    return miro_board("How NOMAD works: flowchart",
                 "Read each part top to bottom. Diamonds are questions (if), arrows going back are loops, circles jump to another part. "
                 "Under each flowchart, the same steps as pseudocode. Ids (S1, F21, W6...) match the pipeline diagram and its key. "
                 "Colours are the lanes; yellow is the one step that publishes.",
                 [("1  Build the data", b, code1), ("2  Check and publish", c, code2), ("3  Find your shop", u, code3)], lanes)


# ------------------------------------------------------------------ MiraTuZona
def miro_mtz():
    b = Flow()
    xs = [150, 470, 790, 1110, 1430]
    r = [230, 390, 550, 710]
    b.n("m_start", "term", 790, 60, "t", "Start", "their offline build (not public)")
    cols = [
        ("A", ("S1 S2 S3", "INE: census, income, boundaries"), [("F1", "join every dataset to its sección"), ("F2", "percentiles: municipio, provincia, España")], ("W1", "provincias/*.topojson, comparativas")),
        ("B", ("S4 S5", "Interior ministry, city police"), [("F3", "crime to a 0-10 score (caveat C1)")], ("W2", "crimen_tendencia.json")),
        ("C", ("S6 S7 S8", "prices, Catastro, tourist homes"), [("F4", "price estimate (caveat C2)"), ("F5", "buildings to 3D tiles")], ("W3", "catastro_edificios.pmtiles")),
        ("D", ("S9 to S13", "flood, noise, climate, air, green"), [("F6", "average per sección")], ("W4", "index.json, MITECO flood tiles")),
        ("E", ("S14 to S17", "health, schools, night life, internet (C4)"), [("F7", "nearest and counts"), ("F8", "night-life risk")], ("W5", "salud, educacion, ocio .geojson")),
    ]
    b.n("m_r2", "can", 790, 880, "w", "Cloudflare R2", "public files W1 to W5", w=420)
    for k, (lane, src, steps, wf) in enumerate(cols):
        x = xs[k]
        ids = [f"m_s{k}"]
        b.n(ids[0], "io", x, r[0], lane, *src)
        b.e("m_start", ids[0])
        for j, (t, body) in enumerate(steps):
            nid = f"m_f{k}{j}"
            b.n(nid, "step", x, r[1 + j], lane, t, body, dashed=True)
            ids.append(nid)
        nid = f"m_w{k}"
        b.n(nid, "io", x, r[3], lane, *wf)
        ids.append(nid)
        for a, c in zip(ids, ids[1:]):
            b.e(a, c)
        b.e(nid, "m_r2")
    b.n("m_go", "go", 790, 1040, "w", "Go to 2, 3")
    b.e("m_r2", "m_go")

    c = Flow()
    S, R, R2, L = 520, 900, 1260, 140
    c.n("r_start", "term", S, 50, "t", "Person types an address", "U1 the report")
    c.n("r_in", "io", S, 200, "w", "Input", "an address in Spain")
    c.n("r_x1", "step", S, 360, "A", "X1 geocoder.js", "Photon, Nominatim as fallback")
    c.n("r_q1", "q", S, 540, "q", "Address found?")
    c.n("r_sec", "step", S, 720, "A", "Find the sección", "its polygon in W1")
    c.n("r_x2", "step", S, 880, "w", "X2 search.js", "~200 fields vs municipio, provincia, España (C1 C2 C3)")
    c.n("r_x3", "step", S, 1040, "D", "X3 map.js", "3D buildings, flood, points")
    c.n("r_y2", "step", S, 1200, "n", "Y2 report-analysis", "data + your profile to Claude S20 (C5 C6)")
    c.n("r_out", "io", S, 1360, "w", "Output: the report", "15 panels, map, AI text")
    c.n("r_q2", "q", S, 1540, "q", "Wants a PDF?")
    c.n("r_q3", "q", R, 1540, "q", "PDFs left?", "1 free, 10 a month with Plus")
    c.n("r_y3", "step", R, 1720, "w", "Y3 make the PDF")
    c.n("r_plus", "io", R2, 1720, "F", "Offer MiraTuZona+", "9 euros a month (U6)")
    c.n("r_q4", "q", S, 1900, "q", "Agent reviews here?", "Y4, by sección")
    c.n("r_ag", "io", R, 2080, "F", "Reviews, chat with the agent", "Y1: a lead for the agent (U7)")
    c.n("r_q5", "q", S, 2260, "q", "Another address?")
    c.n("r_end", "term", S, 2430, "t", "Stop")
    c.e("r_start", "r_in"); c.e("r_in", "r_x1"); c.e("r_x1", "r_q1")
    c.e("r_q1", "r_in", "right", "right", "No: try again"); c.e("r_q1", "r_sec", text="Yes")
    c.e("r_sec", "r_x2"); c.e("r_x2", "r_x3"); c.e("r_x3", "r_y2"); c.e("r_y2", "r_out"); c.e("r_out", "r_q2")
    c.e("r_q2", "r_q3", "right", "left", "Yes"); c.e("r_q2", "r_q4", text="No")
    c.e("r_q3", "r_y3", text="Yes"); c.e("r_q3", "r_plus", "right", "top", "No")
    c.e("r_y3", "r_q4", "bottom", "right"); c.e("r_plus", "r_q4", "bottom", "right")
    c.e("r_q4", "r_ag", "right", "top", "Yes"); c.e("r_q4", "r_q5", text="No")
    c.e("r_ag", "r_q5", "bottom", "right")
    c.e("r_q5", "r_in", "left", "left", "Yes"); c.e("r_q5", "r_end", text="No")

    d = Flow()
    S, R = 420, 800
    d.n("q_start", "term", S, 50, "t", "Person takes the quiz", "U2 Descubrir")
    d.n("q_in", "io", S, 200, "w", "Input", "quiz answers")
    d.n("q_x4", "step", S, 360, "w", "X4 compatibility.js", "weighted match score per zone")
    d.n("q_q1", "q", S, 540, "q", "Free uses left?", "counted in D1")
    d.n("q_plus", "io", R, 540, "F", "Offer MiraTuZona+", "9 euros a month")
    d.n("q_y5", "step", S, 720, "n", "Y5 compatibility-summary", "scores to Claude S20")
    d.n("q_out", "io", S, 880, "w", "Output", "zones that fit you")
    d.n("q_end", "term", S, 1040, "t", "Stop")
    d.e("q_start", "q_in"); d.e("q_in", "q_x4"); d.e("q_x4", "q_q1")
    d.e("q_q1", "q_plus", "right", "left", "No"); d.e("q_q1", "q_y5", text="Yes")
    d.e("q_y5", "q_out"); d.e("q_out", "q_end"); d.e("q_plus", "q_end", "bottom", "right")

    code1 = """
# 1. Their build (inferred: their code is not public)
# the five lanes run side by side
A:  S1 S2 S3 INE  ->  F1 join to sección  ->  F2 percentiles      ->  W1
B:  S4 S5 crime   ->  F3 score 0-10  (C1: city level)               ->  W2
C:  S6 S7 S8      ->  F4 price estimate (C2)  ->  F5 3D tiles      ->  W3
D:  S9 ... S13    ->  F6 average per sección                       ->  W4
E:  S14 ... S17   ->  F7 nearest and counts  ->  F8 night life     ->  W5
upload W1 ... W5 to Cloudflare R2
go to 2, 3
"""
    code2 = """
# 2. The report (U1)
repeat:
    address = input()
    point = X1 geocode(address)        # Photon, Nominatim as fallback
    if not point:
        continue                       # try again
    seccion = polygon in W1 containing point
    X2 compare ~200 fields with municipio, provincia, España
    X3 draw the map: 3D buildings, flood, points
    text = Y2 Claude(S20, data + your profile)
    output report: 15 panels + map + text
    if wants a PDF:
        if PDFs left (1 free, 10 a month with Plus):  Y3 make the PDF
        else:  offer MiraTuZona+ (9 euros a month)
    if Y4 agent reviews for this sección:
        show reviews, chat with the agent (Y1)   # a lead for the agent
until no other address
stop
"""
    code3 = """
# 3. Descubrir, the quiz (U2)
answers = input(quiz)
scores = X4 weighted match per zone(answers)
if free uses left (D1):
    summary = Y5 Claude(S20, scores)
    output zones that fit you
else:
    offer MiraTuZona+ (9 euros a month)
stop
"""
    lanes = [("A", "A  People & income"), ("B", "B  Safety"), ("C", "C  Housing & buildings"), ("D", "D  Environment"),
             ("E", "E  Services & life"), ("F", "F  Users, agents & AI")]
    caveats = [("C1", "Crime scale", "per city or district, shown at your address as if local"),
               ("C2", "Price scale", "per city and estimated, while the FAQ says 'no estimates'"),
               ("C3", "Odd numbers", "BCN robos 0,1 per 1,000; the report shows '17.60159%'"),
               ("C4", "Licences", "Ookla is non-commercial, Google has strict terms; the site sells a plan"),
               ("C5", "AI on top", "Claude writes text from fixed numbers; no model makes the scores"),
               ("C6", "Your data", "your address and profile go to their server and to Claude"),
               ("C7", "Claims", "'150,000 people a month', 23,428 reports: not checkable")]
    return miro_board("How MiraTuZona works: flowchart",
                 "Read from the public site miratuzona.com on 22 Nov 2026. Read each part top to bottom: diamonds are questions (if), "
                 "arrows going back are loops. Under each flowchart, the same steps as pseudocode. Dashed boxes are inferred; "
                 "yellow marks the calls to Claude. Ids match the pipeline diagram and its key.",
                 [("1  Their build", b, code1), ("2  The report", c, code2), ("3  Descubrir quiz", d, code3)], lanes, caveats)



def miro(which):
    """Write the Miro board SVG for one flowchart: output/nomad_miro.svg or output/mtz_miro.svg."""
    out = OUTDIR / f"{which}_miro.svg"
    svg = miro_nomad() if which == "nomad" else miro_mtz()
    open(out, "w", encoding="utf-8").write(svg)
    xml.dom.minidom.parseString(svg)
    print("ok", len(svg), "chars")


# ======================================================================================================================
# POSTER: a .pseudo text as a poster page (was pseudo_poster.py)
def poster(pseudo, gen, diag, name, credit, out):
    """A .pseudo text as a poster page styled like the pipeline diagram (reads the generator and its page only for colours)."""

    gen = pathlib.Path(gen).read_text(encoding="utf-8")
    diag = pathlib.Path(diag).read_text(encoding="utf-8")

    lane = dict(re.findall(r'id="(\w+)", band="\w+", cols="(\w)', gen))
    neon = set(re.findall(r'id="(\w+)",[^\n]*kind="publish"', gen))
    style = re.search(r"<style>(.*?)</style>", diag, re.S).group(1)
    fonts = re.search(r'<link rel="stylesheet"[^>]+>', diag).group(0)
    stage = dict(re.findall(r"\.s(\d) \{ fill: (#[0-9A-Fa-f]+); \}", style))
    legend = "".join(re.findall(r'<li><i style="[^"]+"></i>.*?</li>', diag))

    KW = r"\b(def|for|in|if|else|and|return|assert|test|warn|show|log|publish|POST)\b"
    ID = r"(?<![\w/.])([SDFRWXUCY]\d{1,2})(?![\w])"


    def chip(m):
        i = m.group(1)
        if i in neon:
            return f'<span class="id neon">{i}</span>'
        col = f"var(--l{lane[i]})" if i in lane else "var(--ink)"
        return f'<span class="id" style="background:{col};box-shadow:0 0 0 1px {col}">{i}</span>'


    def paint(line):
        code, _, com = line.partition("#")
        code = html.escape(code, quote=False)
        code = re.sub(r'"[^"]*"', lambda m: f'<span class="str">{m.group(0)}</span>', code)
        code = re.sub(KW, r'<b class="kw">\1</b>', code)
        code = re.sub(r"(←|→|==|\+=)", r'<span class="op">\1</span>', code)
        code = re.sub(ID, chip, code)
        if not _ and not com:
            return code
        com = html.escape("#" + com, quote=False)
        com = re.sub(ID, chip, com)
        return code + f'<span class="com">{com}</span>'


    steps = []
    for block in pathlib.Path(pseudo).read_text(encoding="utf-8").split("## ")[1:]:
        head, *body = block.rstrip("\n").split("\n")
        title, sub = [s.strip() for s in head.split("|")]
        steps.append((title, sub, "\n".join(paint(l) for l in body)))

    cards = []
    for n, (title, sub, code) in enumerate(steps):
        last = n == len(steps) - 1
        col = "var(--muted)" if last else stage.get(str(n), "#111211")
        cards.append(f"""<section class="step{' last' if last else ''}"><div class="tab" style="background:{col}">
<span class="n">{'' if last else n + 1}</span><span class="t">{html.escape(title)}</span></div>
<pre><span class="sub">{html.escape(sub)}</span>
{code}</pre></section>""")

    page = f"""<!doctype html><html data-theme="light"><head><meta charset="utf-8">{fonts}
<style>{style}
html, body {{ margin: 0; background: var(--paper); }}
.poster {{ width: 1500px; padding: 40px 36px 36px; display: grid; gap: 14px; }}
.poster header {{ margin-bottom: 8px; }}
.lede {{ max-width: 100ch; }}
.step {{ display: grid; grid-template-columns: 64px 1fr; background: var(--sheet); border: 1.4px solid var(--line);
  border-radius: 12px; overflow: hidden; }}
.step.last {{ border-style: dashed; background: transparent; }}
.tab {{ color: #fff; display: flex; flex-direction: column; align-items: center; padding: 14px 0; gap: 10px; }}
.tab .n {{ font: 800 20px var(--display); }}
.tab .t {{ writing-mode: vertical-rl; transform: rotate(180deg); font: 800 15px var(--display); letter-spacing: .06em;
  text-transform: uppercase; }}
.tab .s {{ writing-mode: vertical-rl; transform: rotate(180deg); font: 500 10px var(--mono); opacity: .85; }}
pre {{ margin: 0; padding: 16px 22px 16px 24px; font: 400 13.5px/1.62 var(--mono); color: var(--ink); white-space: pre; }}
.kw {{ font-weight: 800; }}
.op {{ font-weight: 800; }}
.str {{ color: #2C5D8F; }}
.com {{ color: var(--muted); }}
.sub {{ font: 700 11px var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .08em; }}
.id {{ color: #fff; font-weight: 700; border-radius: 3px; }}
.id.neon {{ background: var(--neon); color: var(--neon-ink); box-shadow: 0 0 0 1px var(--neon); }}
.credit {{ font: 400 12px var(--mono); color: var(--muted); }}
</style></head><body><div class="poster"><header>
<h1>How <mark>{html.escape(name)}</mark> works · Pseudocode</h1>
<p class="lede">The pipeline diagram written as pseudocode: steps in order, not runnable code. Every coloured id is a box in
the diagram and a row in its key; <code>←</code> means "is made from", <code>#</code> starts a note.</p>
<ul class="legend">{legend}</ul></header>
{''.join(cards)}
<div class="credit">{html.escape(credit)}</div></div></body></html>"""
    pathlib.Path(out).write_text(page, encoding="utf-8")
    print("ok", len(steps), "steps")



# ======================================================================================================================
# TRIM: crop the poster screenshots (was trim.py)
def trim():
    """Crop the poster screenshots (output/*_pseudo_raw.png) to their content."""
    from PIL import Image, ImageChops
    d = str(OUTDIR)
    for a, b in [("nomad_pseudo_raw.png", "nomad_pipeline_pseudocode.png"), ("mtz_pseudo_raw.png", "miratuzona_pipeline_pseudocode.png")]:
        im = Image.open(d + "/" + a).convert("RGB")
        bg = Image.new("RGB", im.size, im.getpixel((im.width - 1, im.height - 1)))
        box = ImageChops.difference(im, bg).getbbox()
        print(b, "raw", im.size, "content bottom", box[3])
        im = im.crop((0, 0, im.width, min(im.height, box[3] + 90)))
        im.save(d + "/" + b, optimize=True)
        w = 1000; im.resize((w, int(im.height * w / im.width))).save(d + "/chk_" + b)



DIAGRAMS = {"nomad": nomad, "miratuzona": miratuzona}

if __name__ == "__main__":
    OUTDIR.mkdir(exist_ok=True)
    a = sys.argv[1:]
    if a[:1] == ["miro"]: miro(a[1])
    elif a[:1] == ["poster"]: poster(*a[1:7])
    elif a[:1] == ["trim"]: trim()
    else:
        for name in a or DIAGRAMS:
            DIAGRAMS[name]()
