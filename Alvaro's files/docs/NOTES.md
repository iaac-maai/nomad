# Alvaro's notes: training plan, the team repo, every function

Everything Alvaro wrote down besides the handover (README.md), in one file.

1. [How we test and how we would train](#part-1-how-we-test-and-how-we-would-train) (12 Nov 2026)
2. [The whole team repo, step by step](#part-2-the-whole-team-repo-step-by-step) (18 Nov 2026)
3. [Every Python file and its functions](#part-3-every-python-file-and-its-functions) (18 Nov 2026)

Parts 2 and 3 are snapshots of `origin/main` on 18 Nov 2026, kept as they were: paths in them such as
`3_facade/code/` describe Alvaro's folder at that date. Today the code is in `3_facade/code/facade.py`,
`3_facade/code/facade_tools.py` and `lab_book/lab_book.py` (see README.md, section 4).

---

## Part 1. How we test and how we would train

*(Was `docs/facade_training_plan.md`. Original title: Facade model: how we test and how we will train (Alvaro, 12 Nov 2026))*

Plain-words plan behind Alvaro Nomad Notebook A03. All code in Python, in `Alvaro's files/facade/code/`.

### What we use today (no training of our own)

| Part | What | Trained by | Licence |
|---|---|---|---|
| Detector | Grounding DINO base: finds "window", "door", "balcony railing", "tree" when asked in words | IDEA-Research, on everyday images | Apache-2.0 |
| Parser (A03 test) | OneFormer Swin-L: names every pixel (sky, building, tree, ...) | SHI-Labs, on ADE20K | MIT |
| Rules | straightening, LiDAR heights, floor rule, symmetry, rhythm | written by hand (Bhavini, Alvaro) | ours |

### How we test (every change)

1. **Three fixed buildings, always the same:** Av. Diagonal 413 (Eixample, approved by Bhavini), Pl. Sortidor 4
   (narrow, analysed), Font de Canyelles 78 (post-war, trees, blue sky). Each is a building of the NOMAD app (same
   cadastral reference in the app and the Catastro).
2. **Yardstick:** Bhavini's numbers (A01). A change must leave Diagonal 413 and Sortidor 4 as they are, unless it is
   meant to change them; then the notebook says what moved and why.
3. **Questions per building:** where is the top of the facade (roofline)? what is hidden by nature? which windows,
   doors, balconies? does the grid (columns x floors) repeat? what does the rhythm predict behind the trees?
4. **Checks before trusting a reading:** same building as the app; the photo covers the street front; the scale
   across (Catastro width) and up (LiDAR height) agree within 3 %; LiDAR height vs the app's estimate.

### How we would train (not started; each step needs Alvaro's go-ahead)

1. **Labels.** About 100-300 Barcelona facades, labelled per pixel: wall, window, door, balcony, shop, cornice, sky,
   nature. NOMAD pre-labels each one with today's method + the parser; a person only corrects.
2. **Start from a trained model, never from zero ("fine-tuning").** OneFormer (MIT) already knows sky, buildings
   and trees; we teach it the facade parts it does not know (window, balcony, cornice, shop) on our labels.
3. **Split.** Most facades to learn from, some kept apart to test; the three test buildings are never learned from.
4. **Train on this PC** (RTX 5080, `.venv-gpu`), in Python with Hugging Face transformers; minutes to hours.
5. **Measure.** On the kept-apart facades: how many openings found and missed, the roofline error in metres, and the
   rhythm prediction behind nature (hide a window by hand, see if it is predicted).
6. **Rhythm stays rules, for now.** The repetition (one window size per floor type, columns floor to floor, symmetry
   as a test) is architecture we can write down; a model could learn it later from many facades.

### Licence questions to settle with the team first

- Public facade datasets (CMP, eTRIMS, ECP, ZAHA ...): each has its own licence (often research only): check one by one.
- Our labels would be drawn on Catastro photos (private use only): a model trained on them should stay on this PC
  until the team decides otherwise, and `docs/LICENCES.md` says so.

---

## Part 2. The whole team repo, step by step

*(Was `docs/NOMAD_ANALYSIS.md`. Original title: NOMAD — full analysis of the team repo (for building on it))*

Written 18 Nov 2026 by Claude Code for Alvaro, from a read-only copy of `origin/main` at **`80cbd97`** (14 Nov 2026,
"Refresh Bhavini Annex 4 data cache"; no newer commits and no open PRs on 18 Nov). Method: every tracked file listed,
every Python file parsed (functions and their first doc line), both websites scanned (sections, functions, data
loaded), every JSON/CSV profiled (structure, columns, counts, duplicates), and the team documents read. Where a line
below is an inference rather than read in a file, it says so. When this file and the repo disagree, the repo wins.

---

### 1. The repo at a glance

**1,105 tracked files.** Python: 161 files, 959 functions, about 26,800 lines.

| Folder | Files | Owner | What it holds |
|---|---|---|---|
| `Bhavini's files/` | 646 | Bhavini | The whole pipeline in the team layout (steps 1-8), **the official website** (`app/`), lab book E01-E48, Rhino/Grasshopper scripts, docs, presentation |
| `Bars's files/` | 310 | Bars | Rule cards and law texts with pinned versions (step 4), Annex 4 groups (step 6), daylight in Radiance (step 5), districts (step 8), **his earlier website** (`app/`), legal docs |
| `nomad/` | 136 | shared, older | `02_Code/src/` = an older copy of 17 of Bhavini's scripts; `06_Results/` = copies of results (zoning, avoid, eval, plan reading, shop doors/facts); `07_Rules_and_evaluation/` = golden set + review |
| `docs/` | 3 | shared | `LICENCES.md`, `AI_LOG.md`, `DATA_INVENTORY.md` |
| root | 10 | shared | `README.md`, `AGENTS.md`, `CLAUDE.md` (the 12 Nov handoff), `serve.py`, `check_setup.py`, `requirements.txt`, `.env.example`, `.gitignore`, `.github/pull_request_template.md`, `tools/shop_data.py` (old copy) |

**Not in the repo anymore:** `nomad/04_Website` (the site moved into the team folders), `tools/*` except `shop_data.py`,
`exp1_daylight/` (now `Bars's files/5_daylight/`), `CLEANUP.md`/`PARKED.md` (now `Bars's files/docs/`).

**History since the facade handoff (12 Nov):** PR #16 Bhavini's files · #17 CLAUDE.md handoff · #18 Bhavini's new step
layout · #19 slimmer top level · #20 Bars's work into team folders · #21 Bhavini's site data from her *safe copy* (so the
app runs from GitHub) · #22 neutral README · then ~13 direct commits by Bars on 13-14 Nov (Annex 4 guidance and data cache
in Bhavini's site, quote fixes, Catastro attributions and viewer links, honest labels, tree count, lock date).

**Branches kept on purpose:** `archive/experiments` (past experiments, Bhavini's E01-E32 originals), `parked/before-cleanup`
(layout engine, weights, plan upload, Ask NOMAD), `parked/bhavini-v43`. Many merged feature branches remain on origin.

---

### 2. Team rules that apply to everything we build

From `README.md`, `AGENTS.md`, `Bhavini's files/docs/TEAM_FOLDER_GUIDE.md` and the PR template:

1. **Each person works in their own folder**, in the same numbered layout: `0_START_HERE.md`, `0_shared_input/`,
   `1_find_the_shops` … `8_report_and_city`, `app/`, `lab_book/`, `docs/`, `rhino_grasshopper/`, `presentation/`,
   `private/`; inside each step `input/`, `code/`, `output/`. Only the folders you need, but the **numbers and names
   exactly**. At the end the folders are merged step by step.
2. **Every file in one place, no copies; no `_v2/_old` side by side; lowercase_with_underscores.**
3. **Code finds files from its own folder:** `ROOT = Path(__file__).resolve().parents[2]` (= `<Name>'s files`), never
   `C:\Users\...`.
4. **Big raw data and anything private stay off GitHub** (`**/private/` is git-ignored). Catastro Sede content (facade
   photos, Visor 3D, Consulta_DNPRC) = private use only.
5. **On GitHub you change only your own folder**; shared things only after agreement. Branch → PR (template: What / Why /
   How tested / data source and licence checked) → another teammate approves → merge.
6. **Every new source in `docs/LICENCES.md`; every AI use in `docs/AI_LOG.md`.**
7. **Publish the site only from `main` after a merged PR**, only to the team artifact (`MBLnc4q9R1XusSQQyjkvYX`).
8. Law values only with an exact quote; never hand-edit a `sources.lock.json` (use `get_rulebook.py --check/--accept`).

The README lists "*(Alvaro's folder, coming) Facade analysis from street photos*". The guide says Alvaro's facade work
goes in `Alvaro's files/3_facade/` with `input/ code/ output/`.

---

### 3. The pipeline, step by step

The order, sources and outputs follow Bhavini's `docs/pipeline.md`; the scripts are those in her step folders (the
`nomad/02_Code/src` copies are older). Inputs marked *local* are not in git (raw data, licensed or private).

#### Step 0 — shared input (*local*, Bhavini's PC)
`0_shared_input/catastro/` (INSPIRE buildings zip, `buildings.json.gz`, CAT file `08900U_14082026.CAT.gz`, INSPIRE
addresses), `census/2024_CensComercial_BCN.csv`, `zoning/` (MUC "Qualificació"), `lidar/grid/*.npz`.

#### Step 1 — find the shops (Bhavini)
| Script | What it does | Writes |
|---|---|---|
| `zoning.py` (`gate`, `fetch`, `load_zones`, `empty_premises`, `zone_of`) | joins each census door to its MUC zone (a door in a street polygon takes the building's zone within 8 m) and applies the gate: **YES** 12/13a/13b/14b/15, **CHECK** 18/20/22@/14, **NO** industry and systems | `zoning/lookup.json`, `empty_premises_zoning.csv` |
| `warehouses.py` | Catastro industrial/retail/office buildings with no homes, census hint | `app/data/warehouses.json` |
| `amb.py`, `amb_base.py` | the 36 AMB towns, MUC base map | `app/data/amb.json`, `amb_base.json` |
| `avoid.py` | NOMAD's answer: not allowed / not liveable / keep it a shop (lowest 10 % retail within 100 m; NOMAD no longer uses it since 14 Dec 2026, because it did not work well) / candidate / not modelled | `avoid.csv`, `summary.json` |

#### Step 2 — the building (Bhavini; one script by Bars)
| Script | What it does | Writes |
|---|---|---|
| `catastro_buildings.py` | INSPIRE zip → every building (footprint, parts, floors, use, units, dwellings, area) | `buildings.json.gz` (local) |
| `real_shops.py` | each premises' building: ground outline, street facade (edges facing a street polygon) | `app/data/shells.json` (5,131 shells in the site) |
| `light_wells.py` | holes in the ground floor = light wells (2,856 shops, 4,817 wells) | `patios`, `wells_above` in shells |
| `lidar_heights.py` (`tile`, `grids`, `heights`, `export`) | ICGC LiDAR v3.1 1 km tiles → 1 m `top`/`gnd` grids → roof percentiles, floor height | `heights.csv`, `app/data/heights.json` (7,646 keys `ref|kind`) |
| `shop_data.py` (596 lines; steps units → doors → shapes A/B → cores C → facts → team copy) | CAT units; census doors + INSPIRE entrances; shop shapes cut by rule A (one unit) / B (shared floor); hall + stair by rule C (stair tower 93 %, light well 91 %, box 72 %); facts panel | `doors.json`, `cut_shells.json` (2,931), `cores.json` (2,942), `facts/f_XX.json` |
| `existing_core.py`, `catastro_plans.py`, `catastro_site.py`, `catastro_units.py`, `catastro_shops.py`, `unit_shells.py` | Visor 3D / Consulta_DNPRC (**private**) plans and units | `catastro/b_XX.json`, `unit_shells.json` (**empty in git**: safe copy) |
| `cat_file.py`, `clean_real_shops.py`, `run_real_shops.py`, `eval_cuts.py` | CAT parsing, cleaning, runs, cut accuracy | local |
| `read_plan.py`, `read_plan_image.py`, `finetune_scans.py`, `make_cubicasa_test.py`, `make_messy_plans.py`, `render_test_plans.py`, `eval_read_plan.py` | the plan reader (floorplan-to-3d U-Net + dark lines) and its tests | `06_Results/plan_reading/*` |
| Bars: `transform_catastro.py` (`rdp`, `ring`) | simplifies/snaps Catastro outlines so the site holds *transformed* data | Bars's `app/data/catastro/b_XX.json` |

#### Step 3 — the facade (Bhavini's original; Alvaro's work continues it, see section 8)
`3_facade/code/facade.py` (1,437 lines): `straighten` (lens division model, vanishing points by RANSAC, rotation) →
`front_heights` (LiDAR street and cornice) → `read` (`edges_of`, `detect` with Grounding DINO, `clean`, `refine` bay by
bay, `floor_lines`) → `analyse` (`level`, `bands`, `ncc`, `structure`) → `draw` (`floors_uniform`, `from_inventory` or
`tidy` + `symmetry`, `elevation`, `model3d`) → `approve` (frozen copy) → `export` (`left_right`) → `app/data/facades.json`.
Rhino: `rhino_grasshopper/code/record_facade.py`, `capture_facade.py`.

#### Step 4 — laws and rules (both)
- **Bhavini:** `fetch_national.py` (BOE API) · `fetch_cte_db.py` (CTE DBs) · `fetch_catalonia.py` (Decret 141/2012,
  hand-saved PDFs) · `ocr_pgm.py` → `fetch_pgm.py` (scanned PGM, Tesseract) · `fetch_bcn_guide.py` · `build_rulebook.py`
  (one rulebook, chunks per article) · `build_rules.py` → **16 rule cards** (`output/rules/rules.json`, `review.json`) ·
  `run_golden.py` (BM25 search + answers on 16 golden questions) · `compile_rulebook.py` + `add_anchors.py` → the law book
  (23 PDFs, 1,408 pages; `output/rulebook/index.json`, `anchors.json` with 24 anchors; parts git-ignored).
  `input/plain_words.json` = each card in plain EN/ES/CA.
- **Bars:** `get_rulebook.py` (pinned versions: `--check`, `--accept`, `run_init`, words changed per article) ·
  `check_quotes.py` (quotes word for word in the official PDFs, plus Annex 4 quotes) · `fix_rule_quotes.py` (9 Nov fixes) ·
  `annex4_cards.py` (which card applies to new buildings vs conversions; refreshes his `app/data/nomad.json`).
  `input/rulebook/sources.lock.json` (23 docs, as of 2026-11-09), `output/rules/rules.json` (16 cards), `annex4.json`.

#### Step 5 — daylight (Bars owns it; Bhavini applies it)
- **Bars:** `daylight_threshold.py` (EN 17037 from the Barcelona TMYx: target DF 2,04 %, minimum 0,68 %) ·
  `make_variants.py`, `make_variants_v2.py` (Latin hypercube, 50 + 30 variants) · `gh_read_variant.py`, `gh_record_result.py`
  (Grasshopper/Honeybee/Radiance loop) · `shops_from_catastro.py` (6,051 shops → depth, width, street width, obstruction)
  · `daylight_validated.py` (5 shops simulated). Outputs: `results.csv` (80 runs with sensor grids), `results_shops.csv`,
  `shops_bcn.csv`, `variants*.csv`, site `daylight_validated.json`.
- **Bhavini:** `5_daylight/code/bars_daylight.py` (his XGBoost model on NOMAD's shells) → `app/data/daylight.json`
  (livable 2,788 / needs change 910 / not livable 2,353 of 6,051). The XGBoost model itself was dropped from Bars's site
  in the cleanup; Bhavini's site still shows its classes.
- **Assumed in both:** floor height 4,0 m, window-to-wall ratio 0,6, window head 3,9 m, one lit facade (see section 8).

#### Step 6 — check the shop (both)
- **Bhavini:** `flags.py` (IronPython-compatible; `daylight` bands, `cards`, `inside_card`, `zoning_card`, `verdict`,
  `analyse`) · `run_flags.py` · `eval_matrix.py` (the team's 100-point floor-plan evaluation matrix) · `test_slicing.py`.
- **Bars:** `annex4_grup.py` (CAT file → Grup B/C/D per shop: `parse`, `building_area`, `shop_area`, `classify`) +
  `test_annex4_grup.py` (10 hand-made CAT tests) → `annex4_grup.json`: **C 5,094 · B 60 · D 151 · unknown 767** (6,072
  shops; 181 would change if below-ground were a separate test).

#### Step 7 — floor plans (Bhavini)
- **Library:** `clean_dataset.py`, `learn_room_programs.py` (`room_programs.json`), `habitability.py`(+`_summary`),
  `build_library.py`, `build_resplan.py`, `placed_plans.py`, `own_plans.py` (your DXF/JSON), `street_library.py` →
  `library_street.json` (**480 flats**), `fit_table.py` → `fit_table.json` (470 ids × 19 types).
- **Plan AI:** `plan_data.py`, `train_plan.py` (U-Net), `generate_plans.py` → `library_ai.json` (local).
- **Engine:** `plan3.py` (1,504 lines: real flats stretched around a shared hall; `iterations`, `build`, `build_through`,
  `build_doors`, `build_pairs`, `build_cut`, `_score` = evaluation matrix, `_solar`) with `library_fit.py` (1,052 lines:
  stretch solver, door and turning checks, circulation filter, comfort, ducts) and `furnish.py` (legal furniture,
  clearances). Older parts: `layout.py` (v1), `plan2.py` (v2), `better.py` (patios). `building.py` = whole buildings
  (Annex 4 Grup B: cores, stairs, lifts, mezzanines, patios, exits). `shared.py` = shared-space housing (Llei 18/2007).
  `unit_mix.py` = mix simulation (MPGM 2004 art. 318 density).
- **3D/exports:** `prisms.py` (site 3D), `export_ifc.py` (IFC + glb), `app/models/*.gltf.json` (demo shops).
- **Checks/diagnostics:** `check_overlap.py`, `check_resplan.py`, `check_swiss_dwellings.py`, `compare_v2.py`,
  `eval_space.py`, `diag_*.py`, `draw_*.py` (lab-book figures), `run_*.py`.

#### Step 8 — report and city
- **Bhavini:** `city_runs.py` (every candidate through the engine → `city_homes.json`, 2,895 keys; 12,755 homes on flat
  heights), `value.py` (idealista18 €/m² nearby, ODbL), `refresh_outcomes.py` (results page CSVs).
- **Bars:** `districts.py` (10 official districts → `districts.json`), `dashboard_data/headline.csv`.

#### App, lab book, Rhino (Bhavini)
- `app/code/build_site.py` (gathers every step's output into `app/data/`, builds the city tiles and `engine()` copies
  the Python engine into `app/py/src/*.txt`), `nomad_web.py` (the engine called from the browser: `run`, `_annex4`,
  `add_plans`, `_daylight`, `_plan`), `make_share.py` (the **safe-to-share copy**: Visor data → INSPIRE outlines, unit
  sizes → counts, **facades emptied**, shapes rounded), `add_deck_slides.py` (PowerPoint).
- `lab_book/code/build_book.py`, `make_figures.py`, `draw_cases.py` → `lab_book/site/index.html` (E01-E48).
- `rhino_grasshopper/code/`: 27 IronPython 2.7 scripts for Rhino 7.1 (`nomad_core.py` = the same checks and engine in
  Grasshopper, `nomad_model.py` 3D walls, `nomad_sheet.py` sheets, `record_*.py`, `verify_*.py`, `build_nomad*.py`).

---

### 4. The two websites

| | **Bhavini's (official)** | **Bars's (earlier)** |
|---|---|---|
| Run | `python serve.py` (default `--site bhavini`) → `/app/` | `python serve.py --site bars` |
| File | `Bhavini's files/app/index.html` (317 KB, 3,492 lines, 244 JS functions) | `Bars's files/app/index.html` (194 KB, 148 JS functions) |
| Sections | start · city (3D) · check (Find your shop) · **design (What homes fit)** · rules (law book) · saved · policy (For the city) · steps · real · rulecards · experiments · precedents · sources | start · city · check · saved · policy · rules · steps · rulecards · experiments · precedents · sources (no design section) |
| Data | 21 files + `catastro/b_XX` (94), `facts/f_XX` (94), `city/t_XX` (134 tiles), `models/` (6 glTF), `py/` (Pyodide 0.26.4, Python 3.12, 14 MB) | `premises`, `basemap`, `catastro/b_XX`, `city/`, `annex4_grup`, `daylight_validated`, `districts`, `nomad`, `warehouses`, `rulebook/index`, `anchors` |
| Engine | NOMAD's Python runs in the browser (`py/worker.js` + Pyodide): layouts, furniture, checks, daylight bands, own plans | none (answers from precomputed data) |
| Libraries | three.js r147, jsPDF 2.5.1, PDF.js 3.11 | the same |

**The facade hook in the official site** (`index.html` lines ~1283-1365): it fetches `data/facades.json` and, for an
approved facade of the picked building, `facadeHtml` draws the elevation (openings, floor lines, trees as dashed
boxes, ground/upper heights, source) and `facadeSolids` puts the openings on the building's street face in 3D; floors
in the building's 3D are raised at the measured heights (`zAt`, `hAt`) instead of 3 m each. Schema it expects:

```
{ "<ref14>": { "lr": [[x, y], [x, y]],         facade line ends in UTM, left to right from the street
               "address", "w", "h",             width (Catastro) and height (LiDAR) in m
               "lines": [0, g, g+s, ...],       floor lines in m
               "rule": {"ground_m", "upper_m", ...}, "axis", "street_z",
               "ops": [[floor, kind, x0, x1, sill, head, inferred], ...],
               "hidden": [[x0, z0, x1, z1], ...], "source": "..." } }
```
Colours known to the site: `window`, `balcony door`, `door`, `shopfront`, `balcony` (anything else draws as a window).
On `main` **`facades.json` is empty** (the safe copy empties it: facade photos are private use only).

---

### 5. Datasets — catalogue

Counts as read from the files on `main`. *Site* = `Bhavini's files/app/data/` unless said.

#### The premises and buildings
| File | Structure | Content |
|---|---|---|
| site `premises.json` | `{cols[20], rows[6149]}` | `x, y` (UTM 31N ETRS89), `street, num, barri, district, ref` (14-char cadastral ref), `zone, key` (PGM key), `housing` (YES/CHECK/NO), `why`, `offer`, `eur`, `eurg` (€/m² hints), `ans`, `awhy` (avoid answer), `df`, `lit` (daylight), `shops` (shops within 100 m), `homes`. Bars's copy has the first 13 columns |
| site `warehouses.json` | `{cols[18], rows[4823], shells{3072}}` | `ref, kind` (warehouse/commercial/office), zone, housing, status (census hint), `built_m2, ground_m2, floors, street_m, open_m`, address; shells with outline/facade/street/floors/storey_h |
| site `shells.json` | `{5131 refs: {outline, facade, street, floors, shared, label, patios, wells_above}}` | each premises' building ground floor in local metres |
| site `cut_shells.json` | `{2931 'ref|census': {outline, facade, street, m2, rule A/B, why, units, patios}}` | the assumed true shop shapes |
| site `cores.json` | `{2942 refs: [{pts, why, way}]}` | assumed hall + stair (rule C: tower / well / box) |
| site `doors.json` | `{5322 refs: {o: origin, entr: [[x, y, number]], doors: [[x, y, status]]}}` | land-registry entrances and census doors (local m) |
| site `facts/f_XX.json` (94) | `{ref: {c: [[x, y, address, status, offer, ?, flags]], up, down, n: {use: count}}}` | census rows per building + Catastro floors and unit counts |
| site `catastro/b_XX.json` (94) | `{ref: {ref, use, dwellings, units_n, source, origin, address, parts: [{up, down, pts}]}}` | building bundles for "The building" (INSPIRE parts in the safe copy) |
| site `heights.json` | `{7646 'ref|kind': m}` | LiDAR-estimated clear/floor heights |
| site `unit_shells.json`, `unit_skips.json` | `{}` | empty in git (Visor data, private) |
| `nomad/06_Results/zoning/` | `lookup.json` (6,149), `empty_premises_zoning.csv`, `summary.json` | zoning per premises: **YES 5,026 · CHECK 817 · NO 306**; keys 13a 2,334, 12 1,383, 13b 1,259 |
| `nomad/06_Results/avoid/` | `avoid.csv`, `summary.json` | answers: not modelled 3,332 · not liveable 1,007 · candidate 959 · keep it a shop 545 (retail rule, not used since 14 Dec 2026) · not allowed 306 |

#### The city and the region
| File | Content |
|---|---|
| `city/index.json` | 134 tiles of 1 km, 12,782 shop markers `[x, y, door x, door y, housing, ref]`; Bars's also counts **222,918 trees** (street 145,552, zone 44,067, park 33,299) |
| `city/t_E_N.json` (134) | buildings of one tile, compact: `n` points per part, `up` floors, `bid` building index, `b` refs, `xy` base64 coordinates, `tr`/`tk` trees |
| `city/layers.json` | roads, paths, forest, parks, rail, water, facilities, and zone polygons yes/check/no |
| `basemap.json` | 2D map: residential, other, green polygons |
| `amb.json`, `amb_base.json` | 36 AMB towns (buildings, no-home warehouses/commercial/office, zone answers) and 5,946 points; base map |
| `city_homes.json` | `{2895 'ref|kind': [homes, levels]}` |
| Bars `districts.json` | 10 official districts (EPSG:25831 rings) |

#### Rules, laws, evaluation
| File | Content |
|---|---|
| `rules.json` (Bhavini and Bars, 16 cards each) | `rule_id, level, applies_to, parameter, operator, value, unit, source{norm, article, block_id, url, page}, quote, used_by, checks{source_found, quote_in_source, value_in_quote}, confidence, checked` |
| `annex4.json` | Groups B/C/D with quotes and pages; Grup D apartat 2 items |
| `sources.lock.json` (Bhavini and Bars, identical) | 23 law PDFs: url, version date, sha256, text hash, articles; as of 2026-11-09 |
| `rulebook/index.json`, `anchors.json` | the law book: 23 docs, 1,400-1,408 pages, 26 parts, 16-24 anchors (page + highlighted rectangles) |
| `plain_words.json` | each card in plain English, Spanish, Catalan |
| `golden_set.csv` (16) + `06_Results/eval/` | answer accuracy 1,0, coverage 0,94, citation accuracy 1,0, search hit@1 0,81 |
| `review.json` | 1 card flagged (CTE-SUA corridor, garbled table row) |

#### Daylight
| File | Content |
|---|---|
| Bars `results.csv` (80) | Radiance runs: shop geometry, window (`wwr, sill, head`), obstruction, mean/median DF, share ≥ 2 %, sensor grids |
| Bars `shops_bcn.csv` (6,051) | every census shop with depth, width, street width, obstruction, assumed window |
| Bars `daylight_thresholds.json` | EN 17037: 4,655 daylight hours, target 2,04 %, minimum 0,68 % |
| Bars site `daylight_validated.json` | the 5 simulated shops (lit depth) |
| Bhavini site `daylight.json` | XGBoost classes for 6,051 shops; assumed floor 4,0 m, wwr 0,6, head 3,9 m |

#### Floor plans and models
| File | Content |
|---|---|
| `library_street.json` | 480 real flats (Swiss Dwellings, ResPlan, NOMAD placed): rooms, doors, windows, entrance, lit sides, useful m² |
| `fit_table.json` | which plans pass at each size (browser shortcut) |
| `room_programs.json` | room sizes learned from Swiss Dwellings (studio 387 flats, 1-bed 2,706 …) |
| site `nomad.json` | 5 demo shops (before/iterations), the 16 cards, experiments' numbers |
| site `demo_shops.json`, `models/*.gltf.json` | demo outlines and their 3D |
| `06_Results/plan_reading/` | plan-reader accuracy (180 test plans: IoU 0,93 with scale given; 398 CubiCasa scans: 0,61-0,71) |

#### Copies (same file in more than one place)
63 groups of identical files, about 7,9 MB: 53 = `Bhavini's files/app/data` ↔ `nomad/06_Results/shops_doors_facts`;
`annex4_grup.json` ×3 (Bars step 6, Bars site, Bhavini site; Bars's README documents the copy); `sources.lock.json` ×2;
`city/` and `img/` between both sites; `golden_set.csv` ×2. The team guide says the `nomad/` copies go once everyone's
folder is in place.

---

### 6. Licences and privacy (summary)

| Source | Licence / rule |
|---|---|
| Census of premises 2024, districts, trees (Open Data BCN) | CC BY 4.0, credit Ajuntament de Barcelona |
| MUC zoning (Generalitat) | open data, attribution |
| Catastro INSPIRE (buildings, addresses) | INSPIRE licence: transformed data, cite DGC |
| Catastro CAT file | transformed results may be published (with DGC + access date); the original never |
| **Catastro Sede (facade photos, Visor 3D, Consulta_DNPRC)** | **private use only**: never on GitHub, the site or shared |
| ICGC LiDAR v3.1 | CC BY 4.0 |
| BOE / CTE / DOGC / PGM texts | public legal texts, cite |
| Swiss Dwellings, ResPlan | CC BY 4.0 |
| CubiCasa5K | CC BY-NC-SA (tests only, never in the product) |
| idealista18 | ODbL |
| Grounding DINO (Apache-2.0), OpenCV (Apache-2.0), three.js (MIT), jsPDF (MIT), PDF.js (Apache-2.0), Pyodide (MPL-2.0) | permissive |

The shared `docs/LICENCES.md` has **no facade entry yet**; Bhavini's own (private) `docs/licences.md` and
`facade_workflow.md` say photos stay local and only NOMAD's measurements and drawings may be shown, with "Dirección
General del Catastro, accessed <date>".

---

### 7. Key numbers in use

6,149 empty premises (census 2024) · zoning YES 5,026 / CHECK 817 / NO 306 · Annex 4 C 5,094 / B 60 / D 151 / unknown 767 ·
16 rule cards, 23 law PDFs (1,408 pages), golden set 16/16 · 5,131 building shells, 2,931 cut shapes, 2,942 rule-C cores,
5,322 buildings with doors · 4,823 warehouses/commercial/office · 480 library flats · 12,755 homes (city run, flat
heights) · daylight 2,788 livable / 910 needs change / 2,353 not livable · 222,918 trees · 36 AMB towns.

---

### 8. The facade: where it stands and where it plugs in

#### 8.1 Bhavini's original vs Alvaro's local version
`main` has Bhavini's `3_facade/code/facade.py` (1,437 lines, 10-12 Nov method; approved: Diagonal 413, waiting: Sortidor 4).
Alvaro's local `Alvaro's files/3_facade/code/` (team layout since 18 Nov, A12; **not in git yet**) continues it: `facade.py` 2,522 lines + `inputs.py`,
`score.py`, `overlay.py`, `run_batch.py`, `screen.py`, `parse_test.py` (rejected A03), and the notebook tools
(`build_notebook.py`, `make_figures.py`, `compare.py`, `pipeline_sheet.py`). Notebook A01-A11 records each change. In short:
pinned environment (transformers 4.57); same building as the app; floors from the Catastro part on the street; street-front
cross-check (pavement, app door); whole-width straightening; blue-sky roofline; sloping street; the 3 % check enforced;
the grid and mirror axis behind trees; building limits by roofline or colour, unsure side mirrored; floor lines from sills;
windows by the axis (sill 0,80-0,90 m, one head); ground floor accesses with arches by shape + rhythm; real edges measured and
repeats rebuilt from the surest instance; mirrored pairs measured on both sides. Four buildings read well (Diagonal 413,
Sortidor 4, Font de Canyelles 78, Àvila 91); one reference answer (Font de Canyelles 78, 11 of 12).

#### 8.2 Where a measured facade should feed the rest of NOMAD
| Consumer | Today | With a facade |
|---|---|---|
| Site "The building" (`facadeHtml`, `facadeSolids`, `zAt`/`hAt`) | ready, reads `facades.json` | works as soon as an approved facade is exported (and the licence allows showing it) |
| Floor-plan engine (`layout.py`, `plan2.py`, `plan3.py`, `prisms.py`; Rhino `nomad_model.py`) | **every new window = 60 % of the room width × 1,5 m** | the street wall's real openings (checklist item 8) |
| Ground floor split into real shops (checklist item 7) | footprint / rule A-B cuts | widths from the ground floor accesses and arches; the entrance arch = hall and stair |
| Heights (checklist item 9; `heights.json`, the height box) | LiDAR estimate, or 5 m + 3 m in the 3D city | measured ground and upper heights; mezzanine check (MPGM 1999 art. 225, 2,50 m) |
| Daylight (Bars `shops_bcn.csv`, `results.csv`; Bhavini `daylight.json`) | assumed floor 4,0 m, wwr 0,6, head 3,9 m | measured window sizes, sills and heads per shop: the "accurate daylight analysis" goal |
| 3D city tiles | 5 m + 3 m per floor | measured heights for approved facades (open decision) |

#### 8.3 Gaps to close before integration
1. Site colours/kinds: `ground floor access` (A08) is unknown to the site; arches (`arch_m`), the sloping street
   (`street`), building limits (`limits_m`) and `scales_agree` are not in the site schema.
2. `facades.json` is emptied by `make_share.py` and the shared `docs/LICENCES.md` has no facade entry: what may be
   published from a facade is still a team decision.
3. Bhavini's checklist E: corner buildings (Bars first), facades read on click (backend), 3D facade.

---

### 9. Things to know before building on it

- **`CLAUDE.md` on `main` is out of date** (it still describes `nomad/04_Website`, `tools/*` and PR #16 as open).
- **Two copies of most law files** (Bars and Bhavini) and `nomad/02_Code/src` (older) + `tools/shop_data.py` (old copy):
  edit the owner's version.
- **The site on GitHub runs from Bhavini's safe copy**: private data (Visor plans, unit shells, facades) are empty.
- **Some code still names old paths** (e.g. `record_facade.py`'s docstring `C:\Bhavini\...`; `requirements.txt` mentions
  `nomad/02_Code/src` and `exp1_daylight/`).
- **IronPython 2.7** scripts (Rhino) cannot use Python 3 syntax; `flags.py`, `layout.py`, `better.py` run in both.
- **Bhavini's GPU environment is `tools/train-venv` (RTX 3060)**; on this PC it is `.venv-gpu` (RTX 5080, CUDA 12.8,
  transformers 4.57.6 pinned; a clean python.org 3.12, not Anaconda).
- **Raw data is on Bhavini's PC** (census CSV, CAT file, INSPIRE zips, LiDAR grids, law PDFs, datasets). On this PC:
  only what Alvaro fetched for the facades (52 photos, 11 LiDAR tiles, INSPIRE buildings; 109 MB, git-ignored).
- **Local branch:** this PC is on `facade-port-2026-11-12` (based on 12 Nov `main`), with `.gitignore` and `AI_LOG.md`
  changed and `Alvaro's files/` untracked. It needs updating to today's `main` before any PR.

---

### 10. Run it (official site and Bhavini's steps)

```
python serve.py                    # Bhavini's site at http://localhost:8000/app/
python serve.py --site bars        # Bars's earlier site
python "Bars's files/4_laws_and_rules/code/check_quotes.py"
python "Bars's files/6_check_the_shop/code/test_annex4_grup.py"
# Bhavini's steps, in order: Bhavini's files/docs/pipeline.md section 10 (they need her local data)
```

---

### 11. Function index

Every Python file with its functions (name, arguments, first doc line) is in Part 3 below.

---

## Part 3. Every Python file and its functions

*(Was `docs/NOMAD_FUNCTIONS.md`. Original title: NOMAD — every Python file and its functions)*

From `origin/main` at `80cbd97` (14 Nov 2026), read on 18 Nov 2026: 161 files, 959 functions. Each file: lines, its own first doc line, then each function with its arguments and first doc line. Companion to Part 2.


### Bars's files

#### `Bars's files/2_building/code/transform_catastro.py` (84 lines)
NOMAD - make the Catastro building data on the site clearly transformed data (Catastro INSPIRE licence v1.0, 2016:
- `rdp(pts, tol)`
- `ring(pts)` — simplify a closed ring (split at the point farthest from the first), snap to the grid, dro
- `main()`

#### `Bars's files/4_laws_and_rules/code/annex4_cards.py` (171 lines)
NOMAD - Decret 141/2012 Annex 4 (conversions) on the rule cards. No rule value changes: only which card applies when.
- `fold(s)`
- `main()`
- `page_of(quote)`

#### `Bars's files/4_laws_and_rules/code/check_quotes.py` (75 lines)
NOMAD - check the 16 rule cards' source sentences against the official PDFs.
- `fold(s)`
- `check_annex4(cards, bad)` — The Annex 4 quotes (extra quotes on the cards, rules/annex4.json): word for word, and on t
- `main()`

#### `Bars's files/4_laws_and_rules/code/fix_rule_quotes.py` (74 lines)
NOMAD - 9 Nov 2026: replace the rule cards' source sentences that PDF/OCR reading had garbled with the official text.
- `apply(card)`

#### `Bars's files/4_laws_and_rules/code/get_rulebook.py` (352 lines)
Fetch pinned official law texts and build Bars's previous site's rulebook.
- `fetch(url, timeout, head)` — GET (or HEAD) with the standard library -> (body, headers). Some Generalitat servers (port
- `resolve(url)` — portaljuridic:<eli> -> the PDF of the latest consolidated version, read from the law's ELI
- `get(url, dest, short)`
- `fold(s)`
- `units(path)` — the document as {article (or 'page N'): normalised text}, and whether it is a scan
- `h(b)`
- `fingerprint(path)`
- `version(short, url, path, headers)` — the document's own version date and what it is based on
- `entry(short, url, path, headers, downloaded)`
- `words_changed(old_path, new_path, keys, limit)` — the words that changed in each changed article (needs the pinned file on this computer)
- `compare(lock, short, new)` — -> None if the text is the pinned one, else a short report
- `report(short, old, new, diff, old_path, new_path)`
- `build(lock, changed_docs)`
- `stamp(lock, index)` — write the lock's dates into index.json, for the website: 'Law texts as of …' and a version
- `save(lock)`
- `run_build(lock)` — build from the pinned versions; never takes a version that is not in the lock
- `run_check(lock, accept)` — compare today's official versions with the lock; with accept, take them and rebuild
- `run_init()` — write the lock from the PDFs on this computer (once, from the versions the book was built 
- `main()`

#### `Bars's files/5_daylight/code/daylight_threshold.py` (59 lines)
Nomad - daylight-factor thresholds for Barcelona, following the EN 17037 method.
- `main()`

#### `Bars's files/5_daylight/code/daylight_validated.py` (55 lines)
NOMAD - the 5 shops whose daylight was simulated in Radiance (Ladybug/Honeybee), for the website's
- `lit_depth(df, ys, target)`
- `main()`

#### `Bars's files/5_daylight/code/gh_read_variant.py` (56 lines)
- `read_row(path, idx)`

#### `Bars's files/5_daylight/code/gh_record_result.py` (55 lines)

#### `Bars's files/5_daylight/code/make_variants.py` (74 lines)
Experiment 1, step 1: make the list of factory-floor variants to simulate.
- `latin_hypercube(n, d, rng)`
- `main()`

#### `Bars's files/5_daylight/code/make_variants_v2.py` (78 lines)
Nomad - Experiment 1, extra shop variants for what the first 50 did not cover:
- `latin_hypercube(n, d, rng)`
- `main()`

#### `Bars's files/5_daylight/code/shops_from_catastro.py` (256 lines)
Nomad - empty Barcelona shops (Open Data BCN census) + Catastro buildings -> shop variants CSV.
- `outer(geom)` — largest polygon of a (multi)polygon
- `rect_sides(geom)`
- `height_from_floors(n)`
- `facade_ray(poly, door, length, is_built)` — Ray from the shop door straight out of its STREET facade.
- `main()`
- `is_built(pt)`

#### `Bars's files/6_check_the_shop/code/annex4_grup.py` (257 lines)
NOMAD - Decret 141/2012 Annex 4: is each empty shop's conversion Grup B, C (≤ 50 %) or D (> 50 %)?
- `f(rec, start, length)`
- `num(s)`
- `below(planta)`
- `ground(planta)`
- `door(s)`
- `parse(lines)` — CAT records -> {parcel: {"total", "above", "below", "cons": [...], "units": {cargo: {...}}
- `open_cat(path)`
- `nonres(c)` — A construction that is not housing and not a common element (the shop's own space).
- `building_area(p, cons)` — The building of these constructions: the parcel (record 11, or the sum of its construction
- `shop_area(p, cons)` — The shop = these ground-floor constructions, plus the below-ground non-housing constructio
- `result(p, cons, method, extra)`
- `classify(P, ref, porta)` — One census premises -> {grup, ratio, method, ...}.
- `main()`

#### `Bars's files/6_check_the_shop/code/test_annex4_grup.py` (102 lines)
Tests for tools/annex4_grup.py on CAT records written by hand to the format's positions (no real Catastro data).
- `rec(kind, fields)`
- `finca(ref, total, above, below)`
- `cons(ref, unit, floor, m2, uc, use, door)`
- `unit(ref, cargo, use, floor, door, m2)`
- `main()`
- `ok(name, cond)`

#### `Bars's files/8_report_and_city/code/districts.py` (134 lines)
NOMAD - Barcelona's 10 official district boundaries for the site, and how many places change district with them.
- `rings_of(wkt)` — POLYGON / MULTIPOLYGON WKT -> list of rings [[x, y], ...] (outer rings and holes; even-odd
- `simplify(pts, tol)`
- `inside(x, y, rings)`
- `dist(x, y, rings)`
- `district(x, y, D)` — -> (name, how): inside a district, or (outside every boundary) the nearest one within 300 
- `rows(path)`
- `main()`
- `rdp(a, b)`
- `near(x, y)`

#### `Bars's files/app/code/add_trees.py` (84 lines)
NOMAD - put Barcelona's trees into the 3D city tiles (the "trees" layer).
- `dump(d)`
- `main()`

#### `Bars's files/tools/import_site_data.py` (125 lines)
NOMAD - bring the website's data into the repo from a copy of the published site, and list every file.
- `rule(path)`
- `kind(p)`
- `clean(rel, src, dst)`
- `main(folder)`


### Bhavini's files

#### `Bhavini's files/1_find_the_shops/code/amb.py` (164 lines)
Nomad - the metropolitan area (AMB, 36 towns): warehouses, commercial and office buildings with no homes, and what
- `town_buildings(code, name)` — (all buildings count, homes count, {ref: candidate}) for one town, from its Catastro zip (
- `zones(bbox, code)` — MUC zones in a bounding box (EPSG:25831), cached per town.
- `main()`

#### `Bhavini's files/1_find_the_shops/code/amb_base.py` (54 lines)
Base map of the metropolitan area for the website: the MUC zones of the 36 AMB towns (cached by amb.py), merged into
- `kind(c)`
- `rings(g)`

#### `Bhavini's files/1_find_the_shops/code/avoid.py` (93 lines)
Nomad - "avoid" as an answer: which empty shops should NOT become homes, and why (review of 29 Oct 2026).
- `main()`

#### `Bhavini's files/1_find_the_shops/code/warehouses.py` (116 lines)
Nomad - whole buildings that could become homes: warehouses (naus), commercial and office buildings with no homes.
- `main()`

#### `Bhavini's files/1_find_the_shops/code/zoning.py` (169 lines)
Nomad - Step 3 (Exp 5): the urban zoning of every empty ground-floor premises in Barcelona.
- `gate(name, code)`
- `fetch()`
- `load_zones()`
- `empty_premises()`
- `zone_of(points, geoms, attrs)`

#### `Bhavini's files/2_building/code/cat_file.py` (83 lines)
Nomad - the Catastro CAT file: each premises' own area and use on the ground floor, to split shared ground floors.
- `lines()` — Every line of the CAT file(s) in CAT_DIR, read in place (plain, .gz or .zip). Catastro fil
- `field(line, k)`
- `main()`

#### `Bhavini's files/2_building/code/catastro_buildings.py` (86 lines)
Nomad - real Barcelona buildings from the Catastro (Dirección General del Catastro, INSPIRE Buildings, open data).
- `features(name)` — Yield the text of each feature in one GML file of the zip, reading it in pieces.
- `rings(txt)` — Polygon rings as [[exterior], [hole], ...] per patch (a new patch starts at each exterior)
- `num(m)`
- `main()`

#### `Bhavini's files/2_building/code/catastro_plans.py` (85 lines)
Nomad - Step 3 extra: the Catastro ground-floor plan of every empty premises' parcel.
- `fetch(ref)`
- `ground_floor(g)`
- `main(limit)`

#### `Bhavini's files/2_building/code/catastro_shops.py` (143 lines)
Nomad - shop outlines from the Catastro ground-floor plans, for the empty premises NOMAD could not model.
- `ground_units(ref)`
- `main()`

#### `Bhavini's files/2_building/code/catastro_site.py` (94 lines)
Nomad - the building of every empty premises, for the website (step 3 card: plans by floor, units, 3D).
- `rings_of(geo)`
- `from_units(g)`
- `local(pts_lists, x0, y0)`
- `main()`

#### `Bhavini's files/2_building/code/catastro_units.py` (74 lines)
Nomad - every unit of every parcel from the Catastro's public, non-protected service (Consulta_DNPRC): floor, door, use,
- `_row(rc, dt, de)`
- `parse(d)`
- `one(ref)`
- `main(limit)`

#### `Bhavini's files/2_building/code/clean_real_shops.py` (76 lines)
Nomad - clean the real Barcelona shops before NOMAD uses them (as clean_dataset.py does for the Swiss shops).
- `main()`

#### `Bhavini's files/2_building/code/eval_cuts.py` (70 lines)
Nomad - how accurate are the assumed shop shapes (rules A and B, cut_shells.py)?
- `m(g, t)`
- `summ(v)`
- `main()`

#### `Bhavini's files/2_building/code/eval_read_plan.py` (79 lines)
Nomad - grade the plan reader on the test plans with known answers (7_floor_plans/input/datasets/test_plans).
- `norm(poly)`
- `main(limit, plans, walls, given_only)`

#### `Bhavini's files/2_building/code/existing_core.py` (51 lines)
Nomad - the building's existing common parts on the ground floor (portal, stair, lift), for the real shops.
- `main()`

#### `Bhavini's files/2_building/code/finetune_scans.py` (187 lines)
Nomad - Exp 1 next step: fine-tune the wall model (floorplan-to-3d, MIT; ResNet34-UNet, segmentation-models-pytorch)
- `ids(split)`
- `fetch(n_train, n_val)`
- `letterbox(img, mask)`
- `load(d)`
- `augment(img)`
- `to_tensor(img)`
- `train(epochs)`
- `sample(d)`
- `evaluate()`

#### `Bhavini's files/2_building/code/lidar_heights.py` (147 lines)
Nomad - estimated floor and clear heights from ICGC Territorial LiDAR v3.1 (2021-2023, CC BY 4.0) and the Catastro floor count.
- `shells()`
- `tile(job)`
- `grids(workers)`
- `heights()`
- `export()` — app/data/heights.json {ref|kind: metres}: what the site's height box starts at. Shops and 
- `load(e, n)`
- `window(p, m)`

#### `Bhavini's files/2_building/code/light_wells.py` (60 lines)
Nomad - light wells (patis de llums) in the shop shapes, from the Catastro building parts.
- `wells(b)`
- `main()`

#### `Bhavini's files/2_building/code/make_cubicasa_test.py` (128 lines)
Nomad - Exp 1 on real scans: turn the CubiCasa5K test split into a test set like 7_floor_plans/input/datasets/test_plans.
- `_hidden(el)`
- `_pts(el)`
- `collect(el, tokens, out)` — Visible polygons of each kind: the first polygon under a "Space" group is the room outline
- `answer(svg)`
- `main(limit)`

#### `Bhavini's files/2_building/code/make_messy_plans.py` (89 lines)
Nomad - make "messy" copies of the test plans, closer to a real scanned drawing.
- `font(size)`
- `mess(img, rng)`
- `main(limit)`

#### `Bhavini's files/2_building/code/read_plan.py` (294 lines)
Nomad - Stage 4: read a floor-plan drawing (PNG / JPG / PDF) into a shell the generator can use.
- `load_image(path, dpi)`
- `model_mask(img, weights)` — Run the segmentation model on the whole image (letterboxed to 512) and scale the mask back
- `mitunet_mask(img)` — Walls only, from MitUNet (MIT code, weights CC BY-NC, trained on CubiCasa5K). Image stretc
- `wall_angle(wall)` — Main wall direction (degrees, 0-90) from the edges of the wall shapes, weighted by length.
- `rotate(arr, angle, fill)` — Rotate an image array by angle degrees around its centre, expanding the canvas.
- `_inside(barrier, k)`
- `interior_region(barrier)` — Rooms = every pixel not reachable from the paper edge. Gaps in the outer wall (doors, wind
- `estimate_scale(wall, doors_px)` — px per metre from outer-wall thickness (0,30 m); door widths (0,85 m) as a second opinion.
- `read(path, px_per_m, facade_m, width_m, height_m, preview, walls)` — walls: "f3d" = floorplan-to-3d model + dark pixels (default); "f3d_only" = model alone;
- `main()`

#### `Bhavini's files/2_building/code/read_plan_image.py` (61 lines)
Nomad - Stage 4 (first test): read a floor-plan IMAGE (png/jpg) into walls, doors and windows.
- `image_tensor(path, size)`
- `main(paths)`

#### `Bhavini's files/2_building/code/real_shops.py` (111 lines)
Nomad - NOMAD shells for Barcelona's real empty shops, from the Catastro buildings (catastro_buildings.py), the MUC
- `poly(rings_)`
- `main()`

#### `Bhavini's files/2_building/code/render_test_plans.py` (88 lines)
Nomad - make test plans with known answers for the plan reader.
- `main(limit)`
- `poly(g)`

#### `Bhavini's files/2_building/code/run_real_shops.py` (85 lines)
Nomad - NOMAD (zoning + Stage 5 check + Stage 6 layouts) on Barcelona's real empty shops.
- `shop_of(r, S)`
- `main(limit)`

#### `Bhavini's files/2_building/code/shop_data.py` (596 lines)
NOMAD - shop data: one file for the shop shapes, the doors and the facts that the app shows (E44, 11 Nov 2026).
- `read_census(cols)` — The 2024 census, with "ref" = the 14-character cadastral reference of the building.
- `read_units()` — {ref14: {"ref", "n", "units": [{"car" unit number, "pt" floor code, "pu" door, "use", "m2"
- `cut(line, start, n)`
- `step_units()`
- `read_premises()` — The premises rows and a column finder: c("ref") gives that column's position.
- `read_addresses()` — {ref14: [[x_utm, y_utm, street number, "Entrance" | "Parcel"], ...]} from the land registr
- `step_doors()`
- `shop_units(rec)`
- `depth_cut(shape, band, target)` — Grow band(d) ∩ shape until its area reaches the target (binary search on the depth d).
- `biggest(g)` — The largest polygon of a geometry (a cut can fall into pieces).
- `ring(g)`
- `edges_on(g, segs, tol)` — Outline edges of g lying on the given street segments (they stay the street facade).
- `keep_inside(polys, g)` — Light wells / portal polygons that still touch the cut.
- `step_shapes()`
- `step_cores()`
- `text(v)`
- `flags(r)`
- `step_facts()`
- `step_team(folder)`
- `band(d, u0, u1, m)`
- `around(w)`

#### `Bhavini's files/2_building/code/unit_shells.py` (75 lines)
Nomad - the premises' own Catastro unit as its design shape, for every empty premises in a parcel with a Catastro floor plan.
- `main()`

#### `Bhavini's files/3_facade/code/facade.py` (1437 lines)
NOMAD - facade: one file that reads a building's facade from a photo and draws it (10 Nov 2026 method,
- `segments(gray)`
- `norm_pts(p, c, S)`
- `undistort(p, k)` — division model: undistorted = distorted / (1 + k r^2), r in normalised units.
- `distort(u, k)` — inverse of undistort (solve r_d from r_u).
- `lines_of(seg)`
- `vp(seg, w, iters, tol)` — vanishing point by RANSAC over pairs, refined by least squares on the inliers.
- `angle_sel(seg, vertical)`
- `straighten()`
- `_cell(x, y, key)`
- `strip(a, c, foot, s0, s1, key, step, end)` — values of grid `key` in a strip parallel to the facade line a-c, s0..s1 m from it (+ = str
- `front_heights(a, c, foot)`
- `_model()`
- `ask(im, words, threshold)` — One question about one picture: boxes and scores (picture pixels).
- `detect(im, words)` — Every element asked for in `words` (default ASK), on the whole picture and in enlarged ove
- `inside(poly, x, y)`
- `iou(a, b)`
- `_share(a, b)` — share of box a inside box b.
- `clean(found, corners)` — Duplicates out: keep the best of overlapping boxes, drop boxes outside the facade (corners
- `building(ref)` — The building from the Catastro footprint and NOMAD's heights: candidate street fronts (run
- `edges_of(img)` — Candidate building edges (long vertical lines left and right of the centre, with their str
- `floor_lines(gray, base, top, sz, n)` — Floor lines from the facade's own horizontal edges (slabs, balcony edges), in metres via t
- `refine(pil, found, lines, base, sz, sx, roof)` — Three fixes after the first look.
- `read()`
- `level(img)` — Measure the leftover tilt of the horizontals against height and take it out. Returns the l
- `bands(img, lines, top_m, sz, base)` — The upper floors' bands (floor 1 up), each from its floor line up one typical floor height
- `ncc(a, b)`
- `structure(tpl, ops, sx, sz, hb)` — The typical floor read as an architect would, after the vote:
- `analyse()`
- `tidy(f)` — Detections -> a regular facade drawing (exemplar method). Ground floor, first floor and to
- `symmetry(f, out)` — Template + repetition grid + symmetry (after the user's note).
- `elevation(f, ops)`
- `quad(x0, x1, z0, z1, y)`
- `model3d(f, ops)` — Facade wall with the openings cut out (wall = strips between openings), glass set back, ba
- `uniform(meas, n, top)` — User's rule (12 Nov): the ground floor has its own height g, every floor above one same he
- `floors_uniform(f)` — The floor lines from the uniform rule; measured on the analysed photo when there is an inv
- `from_inventory(f, inv)` — Every floor drawn from its type in the inventory (step 3b): the same openings on every flo
- `draw()`
- `left_right(ref, front)` — The facade line's two ends in UTM, ordered left to right as seen from the street (the draw
- `approved()`
- `approve()` — CHECKPOINT (user, 12 Nov): a facade reaches the app only after the user has looked at its 
- `export()` — Every APPROVED facade, for the app. Runs by itself after every drawing and every approval,
- `fwd(pts)`
- `win(k, d)` — floor k's window: one typical floor high, bottom on its floor line moved up by d px (padde
- `bridge(m)` — a box over two narrower openings seen in the same place on other floors (one box caught a 
- `in_hidden(x, z)`

#### `Bhavini's files/4_laws_and_rules/code/add_anchors.py` (37 lines)
Adds the rulebook pages of the checks that had none (Decret 141/2012 Annex 1, CTE DB-SI) to the anchors the website
- `page(n)`

#### `Bhavini's files/4_laws_and_rules/code/build_rulebook.py` (104 lines)
Nomad - Step 1 final: merge every source file into ONE rulebook.
- `split_long(c)` — Cut a long piece into parts at line breaks. Tables cut in two get a '[Tabla cont.]' marker
- `formula_fragments(text)` — Count tiny lines (1-3 characters) outside tables. A formula drawn in 2D on the page
- `main()`

#### `Bhavini's files/4_laws_and_rules/code/build_rules.py` (131 lines)
Nomad - Stage 3: the rule cards NOMAD checks, as machine-readable JSON (4_laws_and_rules/output/rules/rules.json), each tied to its
- `sentence(text, m)` — The sentence of text around match m (split at '. ' or line ends; tables kept as a row).
- `main()`

#### `Bhavini's files/4_laws_and_rules/code/compile_rulebook.py` (421 lines)
Nomad - the rulebook as ONE book: the original official PDFs, compiled, with an index, page numbers and bookmarks.
- `fold(s)` — Lower case, no accents, one kind of apostrophe, single spaces: for finding text across PDF
- `rule_rects(page, phrase, limit)` — Boxes to highlight on a text page: the line where the phrase is, and the paragraphs under 
- `ocr_pages(pdf)`
- `shrink_scans(doc, width, quality)` — Scanned pages of text: a new document where each page is ONE greyscale JPEG of the page, a
- `wrap(text, size, width, font)` — Split text into lines that fit width (points) in the given font: measured, so nothing is s
- `put(pg, x, y, text, size, width, font, color, lead)` — Write wrapped text from baseline y; return the baseline after the last line.
- `text_page(book, title, lines, w, h)` — A plain A4 page NOMAD adds (cover, how to read, dividers). lines: [(text, size, colour, ga
- `main()`

#### `Bhavini's files/4_laws_and_rules/code/fetch_bcn_guide.py` (60 lines)
Nomad - Step 1e (part): Ajuntament de Barcelona guide for changing a local into housing
- `main()`

#### `Bhavini's files/4_laws_and_rules/code/fetch_catalonia.py` (152 lines)
Nomad - Step 1c: Catalan rules, from the consolidated PDFs of the Portal Jurídic de Catalunya
- `is_annex_heading(t)` — '3.8 Habitacions.' or 'Apartat 3' - not the first line of a numbered paragraph ('3.11.1 To
- `slug(s)`
- `law_chunks(law)`
- `circular_chunks(c)`
- `main()`
- `start(block_id, title, page_no, first_lines)`

#### `Bhavini's files/4_laws_and_rules/code/fetch_cte_db.py` (242 lines)
Nomad - Step 1b: download the CTE technical documents (DB-HS, SUA, SI, HR, HE)
- `download(code)`
- `section_of(header_lines, code)` — 'HS 3 Calidad del aire' -> ('HS3', 'HS 3 Calidad del aire'); 'Anejo A. Terminología' -> ('
- `merge_lines(page)` — Pymupdf splits '3.1.1' and 'Viviendas' into separate lines; join pieces with the same y.
- `table_rows(page_words, bbox)` — Rebuild a table as 'cell | cell' rows from the position of each word.
- `inside(line, bbox)`
- `clean(text)`
- `pdf_to_chunks(path, code, in_force)`
- `main()`
- `close()`
- `start(prefix, sec_label, num, heading, page_no, first_line)`

#### `Bhavini's files/4_laws_and_rules/code/fetch_national.py` (83 lines)
Nomad - Step 1a: download Spain's national laws from the BOE open-data API
- `get_json(url)`
- `get_xml(url)`
- `xml_to_chunks(xml_text, norm)`
- `main()`

#### `Bhavini's files/4_laws_and_rules/code/fetch_pgm.py` (201 lines)
Nomad - Step 1d: PGM (Pla General Metropolità) documents for Barcelona, from the
- `clean(lines)` — Drop OCR noise (stray 1-2 character lines from stamps and margins), fix m², join split 'Ar
- `paragraphs(lines)` — OCR of justified text gives one word per line; rebuild paragraphs, breaking only at number
- `columns_text(page)` — OCR'd page -> text in reading order. Tesseract often joins a row across two columns, so we
- `read_part(d, kind, first, last)`
- `chunk_doc(d)`
- `main()`

#### `Bhavini's files/4_laws_and_rules/code/ocr_pgm.py` (74 lines)
Nomad - Step 1d (OCR): make searchable copies <name>.ocr.pdf of the scanned RPUC documents.
- `has_text(path)`
- `ocr(stem)`
- `ocr_columns(stem)`
- `main()`

#### `Bhavini's files/4_laws_and_rules/code/run_golden.py` (125 lines)
Nomad - Stage 9: score NOMAD on the golden set (4_laws_and_rules/input/golden_set/golden_set.csv, 16 questions, every answer checked word for
- `art_no(s)` — The article / section number in a citation, e.g. '3.7.2', 'DA1 2.a' -> '2.a', 'art. 323' -
- `norm_text(s)`
- `tokens(s)`
- `main()`
- `__init__(self, docs, k1, b)`
- `search(self, q, k)`

#### `Bhavini's files/5_daylight/code/bars_daylight.py` (164 lines)
Nomad - Bars's daylight model (Experiment 1, github.com/iaac-maai/nomad) applied to NOMAD's real Barcelona shops.
- `add_features(df)`
- `make_model()`
- `height_from_floors(n)`
- `window()`
- `shop_geometry(s)` — depth (m) perpendicular to the longest street façade edge, width = street façade length, f
- `main()`

#### `Bhavini's files/6_check_the_shop/code/eval_matrix.py` (222 lines)
Nomad - scores layouts on the 100-point NOMAD AI Floor Plan Evaluation Matrix (the team's PDF of 6 Nov 2026), independently of the engine.
- `poly(q)`
- `graph(f)`
- `thoroughfare(f, adj)` — A common room that can only be reached through a bedroom or bathroom.
- `threshold(f, a, b)` — Where you step from room a to room b: their door, else the nearest points of the two rooms
- `walk(f, adj, goal)` — Shortest door-to-door walk from the flat's door to the threshold of the nearest goal room,
- `far_door(f)` — Flat door to its furthest inner door, m, in a straight line.
- `flat_items(f, u)`
- `score(p, s, fl)` — The layout on the PDF's matrix.
- `run(a)`
- `spy(fr, u0, f, t, height, kind, back, alts)`

#### `Bhavini's files/6_check_the_shop/code/flags.py` (251 lines)
Nomad Stage 5: flags on the plan. Plain Python (runs in Grasshopper's IronPython 2.7 and in Python 3).
- `_inside(x, y, poly)`
- `_seg_dist(px, py, a, b)`
- `area(poly)`
- `daylight(outline, facade, cell, lit_depth, service_depth)` — Grid cells inside the outline with their distance to the nearest façade and their band.
- `band_colour(d, lit_depth, service_depth)` — Light-penetration colour (r, g, b), kept very light so the plan stays readable:
- `_centre(poly)`
- `cards(outline, facade, height, plan)` — Rule cards: the shell checks, then the flat checks (first failing flat, else the first fla
- `_near_edge(x, y, poly, tol)`
- `inside_card(outline, units, tol)` — NOMAD geometry check: every room corner must lie inside the shop outline (within 15 cm).
- `zoning_card(z, at)` — Step 3: the zone of the shop's address (1_find_the_shops/code/zoning.py; MUC zoning, Gener
- `verdict(plan, shell_cards)`
- `analyse(outline, facade, height, plan, lit_depth, cell, zoning)` — Everything Stage 5 shows, in one dict (also written as JSON next to each sheet).
- `summary_text(res)`
- `mix(a, b, t)`

#### `Bhavini's files/6_check_the_shop/code/run_flags.py` (51 lines)
Nomad Stage 5: run the flags (6_check_the_shop/code/flags.py, the same code NOMAD.gh uses) on all 180 cleaned shops.
- `main()`

#### `Bhavini's files/6_check_the_shop/code/test_slicing.py` (33 lines)
Nomad - the team's L-shaped parcel test, run through the real engine (plan3). 450 m2, street along y = 0.
- `run()`

#### `Bhavini's files/7_floor_plans/code/analyse_swiss_dwellings.py` (64 lines)
Nomad - analyse the rule test on Swiss Dwellings (output of check_swiss_dwellings.py).

#### `Bhavini's files/7_floor_plans/code/better.py` (254 lines)
Nomad Stage 6: better plans by the smallest intervention (plain Python: Grasshopper + Python 3).
- `_inside(x, y, poly)`
- `_main_frame(outline, facade)`
- `_depth_profile(local, u)`
- `_poly_inside(pts, outline, margin)`
- `candidates(outline, facade)` — Patio + corridor candidates in the main street frame: patio centred on a line into the sho
- `band_candidates(outline, facade)` — Cross patios: a light patio across the width of the shop, a 1,20 m corridor along one side
- `_touches(poly_a, poly_b, tol)` — True when two polygons come within tol of each other (vertex-to-edge).
- `_plan_with(outline, facade, height, mix, programs, size, patios)` — Run the generator with these patios (+ their corridors) cut in.
- `_score(plan)`
- `improve(outline, facade, height, mix, programs, size, max_patios)` — Best plan: as it is, or with 1..max_patios patios + corridors. Returns (best, before, trie
- `_overlaps(c1, c2)` — Two patios too close: they need a band of flats (>= 5,5 m) between them.
- `most_homes(outline, facade, height, programs, size, patios)` — Iteration "most homes": as many flats as fit and pass every rule. Tries k x 1-bed and k x 
- `d(p, a, b)`

#### `Bhavini's files/7_floor_plans/code/build_library.py` (192 lines)
Nomad - the plan library: the real flats that pass every NOMAD rule, as plan graphs ready to stretch into a shop.
- `snap_axis(vals)` — Cluster coordinates closer than SNAP and return value -> cluster mean.
- `rectilinear(poly, tol_deg)`
- `side_of(p, box, tol)`
- `square_flat(rooms, wins, ents, doors)` — rooms: [(kind, poly)]; wins / doors / ents: shapely geometries. Returns the squared flat o
- `main(limit)`

#### `Bhavini's files/7_floor_plans/code/build_resplan.py` (75 lines)
Nomad - ResPlan's 17,000 residential plans (CC BY 4.0, github.com/m-agour/ResPlan) added to the plan library.
- `parts(g)`
- `main(limit)`

#### `Bhavini's files/7_floor_plans/code/building.py` (275 lines)
Nomad - whole buildings: an empty warehouse (nau), commercial or office building turned into homes.
- `levels_of(kind, floors, clear_h)` — (levels of homes, storey height). A warehouse: one level, or two (a mezzanine) when two 2,
- `core_depth(storey_h)` — Depth of a core: landing in front of the lift + two flights for one storey + the half land
- `split(outline, facade, street, D, cw, min_back)` — Cut patios across a building deeper than one row of flats and its hall. Returns (parts, pa
- `_street_in(fr, street, a, b, min_len)` — The pieces of the building's street façades between depths a and b of the main frame (a si
- `_best(outline, facade, street, height, mix, sizes, weights, evac_max, lit)` — plan3 on one part; the iteration with most legal homes.
- `layouts(shell, mix, clear_h, sizes, weights)` — The building's layouts: [(name, plan)]; each plan carries levels, storey_h, cores and the 
- `fire_walls(plan)` — Rated walls round every core, and a riser stacked in the same corner of the core on every 
- `checks(plan, clear_h)` — Annex 1 section 2 for a whole building (Group B) -> [{rule, ok, text, cite}].

#### `Bhavini's files/7_floor_plans/code/check_overlap.py` (44 lines)
Do rooms or flats overlap in NOMAD's layouts? Every option of the 40 test shops: rooms inside a flat, and flats against flats.
- `run(a)`

#### `Bhavini's files/7_floor_plans/code/check_resplan.py` (81 lines)
Nomad - second rule test: ResPlan (17,000 residential plans, CC BY 4.0, github.com/m-agour/ResPlan).
- `parts(g)`
- `fits(poly, size, s, square)`
- `main()`
- `find_class(self, module, name)`

#### `Bhavini's files/7_floor_plans/code/check_swiss_dwellings.py` (184 lines)
Nomad - test the rulebook on real floor plans: Swiss Dwellings v3.0.0 (Zenodo 7788422, CC BY 4.0).
- `fits(poly, size, square)` — Can a square of side `size` (or circle of diameter `size`) fit inside the room?
- `window_area(win, elev, h)` — Window glazing counted between 0 and 2,5 m above the floor (Decret 141 3.9.1).
- `load()`
- `main()`
- `unit(g)`

#### `Bhavini's files/7_floor_plans/code/clean_dataset.py` (100 lines)
Nomad - clean Swiss Dwellings into the inputs the floor-plan generator needs.
- `load()`
- `main()`

#### `Bhavini's files/7_floor_plans/code/compare_v2.py` (88 lines)
Nomad - old generator (layout.py + better.py) vs plan generator v2 (plan2.py), on every test shop and a sample of real
- `passing(plan)`
- `in_homes(plan)`
- `old(shop, progs)`
- `main(n_real)`

#### `Bhavini's files/7_floor_plans/code/diag_doors.py` (19 lines)
Why a shop gets no flats with their own street door.

#### `Bhavini's files/7_floor_plans/code/diag_shops.py` (19 lines)
For the shops with the biggest unused reachable floor: how long their street fronts are and how deep.

#### `Bhavini's files/7_floor_plans/code/diag_space.py` (20 lines)
Why flats do not fit: for each lit depth, how many sizes (width x depth) have a plan that passes.

#### `Bhavini's files/7_floor_plans/code/draw_ai.py` (55 lines)
Nomad - lab book figures for E33 (NOMAD's plan AI): training curve, AI plans furnished and checked, a shop with AI flats.
- `curve()`
- `samples()`

#### `Bhavini's files/7_floor_plans/code/draw_buildings.py` (93 lines)
Nomad - lab book figures and numbers for whole buildings (7_floor_plans/code/building.py, E30).
- `draw(ax, shell, it)`
- `main(n)`

#### `Bhavini's files/7_floor_plans/code/draw_crits.py` (66 lines)
Nomad - lab book figures for E32 (the 29 Oct crits): AMB, daylight zones and real lit depth, shared-space homes.
- `amb()`
- `daylight_and_shared()`

#### `Bhavini's files/7_floor_plans/code/draw_furniture.py` (78 lines)
Nomad - lab book figures for E28: real flats furnished and checked (furnish.py), your own plan read from a DXF
- `draw(ax, g, items, title)`
- `main()`

#### `Bhavini's files/7_floor_plans/code/draw_layouts.py` (82 lines)
Nomad - draw the layouts NOMAD makes for a few shops, side by side, to judge them by eye.
- `shops()` — Two test shops (Swiss Dwellings) and two real Barcelona shops: a narrow-deep one and a wid
- `draw(ax, shop, plan, title)`
- `main(tag)`

#### `Bhavini's files/7_floor_plans/code/draw_plan3.py` (74 lines)
Nomad - draw the v3 layouts (real flats, stretched) for a few shops: rooms in the E05 colours, the lobby / hall /
- `draw(ax, sh, plan, title)`
- `shop(sid)` — A Swiss test shop by its id, or a real Barcelona shop by its cadastral reference (2_buildi
- `main(tag, ids)`

#### `Bhavini's files/7_floor_plans/code/draw_samples.py` (41 lines)
Draw generated plans (7_floor_plans/output/generation/sample_plans.json) as one PNG contact sheet, top view.
- `main(n, cols, cell)`

#### `Bhavini's files/7_floor_plans/code/eval_space.py` (61 lines)
How well NOMAD uses the floor it can legally use, on the same 40 real shops as the plan-AI test (7_floor_plans/output/ai).
- `shops()`
- `reach(s)`
- `run(a)`

#### `Bhavini's files/7_floor_plans/code/export_ifc.py` (131 lines)
Nomad - Stage 7 export: each layout's walls model as IFC (for BIM software) and glTF (.glb, for a web viewer).
- `export(case_name, k, shop, it)`
- `main(names)`
- `__init__(self, name)`
- `prism(self, ifc_class, name, pts, z0, h, spatial)`
- `area_qto(self, el, area)`

#### `Bhavini's files/7_floor_plans/code/fit_table.py` (61 lines)
Nomad - which real plans can pass at each flat size, worked out once so the browser does not have to.
- `_cell(job)`
- `main(workers)`

#### `Bhavini's files/7_floor_plans/code/furnish.py` (482 lines)
Nomad - furnish a fitted flat and check it (after Finch: furniture with clearance zones, clashes flagged).
- `_inside(x, y, pts)`
- `_rect_in_one(r, pts)` — r lies inside the rectilinear polygon pts: its corners are inside and no wall crosses it.
- `_rect_in(r, polys)` — r lies inside the union of polys (one polygon: exact; several: sampled on a grid, 2 cm in 
- `_hit(a, b, gap)`
- `_edges(pts)`
- `_place_on(a, b, pts, t, w, d)` — Rectangle w along the wall a-b (from offset t) and d deep into the room, its use side away
- `_use(r, face, depth, sides)` — The zone needed to use an item: `depth` in front of it; `sides` along its two long sides (
- `_span(r, face)`
- `_clear_width(pts, holes)`
- `_door_zones(f, sw)` — Each door's swing and the 0,80 m in front of it on the other side: nothing may stand there
- `_flip(s)` — A door's sweep mirrored to the other side of its wall (the door opens outward).
- `_window_spans(f)`
- `_under_window(r, face, wins)`
- `_best_clear(room, polys, blocked, taken, w, d, use_d, holes, tall, wins)` — Of the spots where the item fits, the one that leaves the widest clear square in the room 
- `_all_wall(room, polys, blocked, taken, w, d, use_d, sides, tall, wins, step)` — Every spot along the walls (corners and every `step`) where the item and its use zone fit.
- `_try_wall(room, polys, blocked, taken, w, d, use_d, sides, tall, wins, prefer)` — First spot along the room's walls where the item and the zone to use it fit (inside the ro
- `_try_free(room, polys, blocked, taken, w, d, ring)` — A free-standing item (the dining table) with `ring` all round for chairs, as near the faça
- `furnish(f)` — Furniture for a fitted flat -> (items, checks). items: [{kind, rect, room, law}]; checks: 
- `passes(cs, strict_living)` — Every legal furniture check and the bed in every bedroom (habitability) pass; the sofa and
- `add(kind, i, res, law)`
- `polys_for(i)`
- `bath_layout(i, order, bl, sweeps)`

#### `Bhavini's files/7_floor_plans/code/generate_plans.py` (336 lines)
Nomad - plans from NOMAD's plan AI (7_floor_plans/code/train_plan.py), turned into real plans and checked like every library plan.
- `load(dev)`
- `predict(net, C, dev)`
- `_majority(lab, w, d)`
- `_neighbour_label(comp, mask, labels)` — The label of the component sharing most border with `mask` (excluding its own).
- `_lines(change, gap, support)` — Wall lines along one axis: positions where the room type changes over >= `support` pixels 
- `_straighten(cls)` — Straight, orthogonal walls: the flat is cut by its main wall lines into cells, each cell t
- `clean(prob, w, d)` — Class probabilities (K, N, N) -> per-pixel room-component labels and their kinds, inside t
- `_poly(mask)`
- `_shared(a, b)`
- `vectorize(prob, c, ident)` — One picture + its condition row -> a library entry (7_floor_plans/code/build_library.py fo
- `_build(labels, kinds, c, w, d, ident)`
- `check(f)` — (passes, failing texts, the checked plan) with NOMAD's library and furniture checks.
- `test()`
- `library(seeds)` — Street-flat slots: one-sided (lit front, door at the back) and through flats (lit front + 

#### `Bhavini's files/7_floor_plans/code/habitability.py` (201 lines)
Nomad - what makes a real flat habitable: measured on the 13,444 Swiss Dwellings flats that pass every NOMAD rule.
- `load(limit)`
- `width_of(g)` — Short side of the minimum rotated rectangle (a room's clear width), long side, and how muc
- `clear(g)` — Clear width: the widest circle that fits (a corridor's or a room's real usable width).
- `analyse_floor(fl, ok)`
- `main(limit)`

#### `Bhavini's files/7_floor_plans/code/habitability_summary.py` (117 lines)
Nomad - the habitability rules learned from the 13,444 real flats (7_floor_plans/code/habitability.py), as numbers and charts.
- `q(s, p)`
- `rng(s)`
- `main()`

#### `Bhavini's files/7_floor_plans/code/layout.py` (439 lines)
Nomad floor-plan generator: a shell (shop outline + façade) and a unit mix -> a housing layout.
- `area(poly)`
- `centroid(poly)`
- `clip(subject, rect)` — Sutherland-Hodgman: part of polygon `subject` inside axis-aligned rect (u0, v0, u1, v1).
- `_ix(a, b, axis, value)`
- `facade_intervals(frame, facade, tol_angle, tol_dist)` — u-ranges of façade segments parallel to (and on) the main façade line.
- `depth_at(local_outline, u0, u1, step)` — Usable depth of the shell between u0 and u1, measured from the façade line v=0.
- `_depth_at(local_outline, u0, u1, step)`
- `facade_groups(facade)` — Group façade segments by direction and line, so each street front gets its own frame.
- `_seg_frame(seg)`
- `_overlap(frame, rect, placed)` — Area of the candidate rect (in this frame) already taken by placed flats.
- `program_for(t, programs, size)`
- `with_targets(programs, targets, size)` — The user's flat sizes: a copy of programs in which every room of a flat type is scaled so 
- `generate(outline, facade, height, mix, programs, size, built_ratio, blocked, extra_fronts, small_first)` — mix: dict type -> how many. Returns a plan dict (world coordinates) with checks.
- `_find_slot(fr, front, back, taken, step)` — First place along this street front where the flat fits (depth, façade, no overlap).
- `_rect(frame, u0, v0, u1, v1, local)`
- `_build_unit(t, u0, W, F, B, widths, front, back, local, frame)`
- `_check_unit(u, height)`
- `report(plan)`
- `__init__(self, outline, facade)`
- `to_local(self, p)`
- `to_world(self, p)`

#### `Bhavini's files/7_floor_plans/code/learn_room_programs.py` (65 lines)
Nomad - learn room programs from real flats that pass every Nomad rule (Swiss Dwellings).
- `main()`

#### `Bhavini's files/7_floor_plans/code/library_fit.py` (1052 lines)
Nomad - fill a flat with a real plan: match, stretch, check, score (after Finch's adaptive plan library).
- `poly_area(pts)`
- `inside(x, y, pts)`
- `clear_width(pts, holes)` — Clear width of a rectilinear room: the largest square that fits, from the biggest full rec
- `stretch_axis(lines, spans, total)` — lines: sorted wall-line coordinates; spans: [(i0, i1, stiffness, min_len)] = a room coveri
- `_axis(flat, k)`
- `_mapper(old, new)`
- `mirror(flat)`
- `stretch(flat, W, D, lim)` — The flat stretched to W x D, or None. Rooms keep their kind; doors and the entrance move w
- `widen_doors(f)` — Doors narrower than the law are widened (a door is a small change; Finch's agent does the 
- `graph_checks(f)`
- `_seg_dist(p, a, b)`
- `_nearest_edge(p, pts)`
- `swings(f)` — Every door with the two rooms it joins and the square its leaf sweeps (w x w on the side i
- `clear_zones(f, sw, practicable)` — 3.4.1.e: a 1,20 m circle in each practicable space, free of the doors' sweep; 3.4.1.d: a 1
- `jamb_doors(f)` — A real plan keeps its rooms and connections; a door too near a corner slides along its wal
- `checks(f, zones)` — Legal and habitability checks of a fitted flat -> [{rule, ok, text, cite}]. zones=False sk
- `room_scores(f)` — Each room against real flats (lab book E24): 100 at the real median clear width or more, 6
- `coverage(f)` — Share of the flat's rectangle W x D covered by rooms (walls take ~8-10 %; more missing = a
- `score(f, target_m2)` — 0-100: the fit (how little it stretched) and how close it stays to real flats (lab book E2
- `_listed(bedrooms, lit, entry_sides, W, D, generate)` — The plans the table lists for this size, or None when there is no table.
- `candidates(lib, bedrooms, lit, entry_sides, W, D, lim)` — Library flats with this many bedrooms, lit only on the sides in `lit`, entered from one of
- `iter_fits(lib, bedrooms, W, D, lit, entry_sides, target_m2, generate)` — The best real plans for a W x D flat space, best first, each one checked only when it is a
- `best_fits(lib, bedrooms, W, D, lit, entry_sides, target_m2, top, generate)` — The first `top` of iter_fits.
- `natural_widths(lib, bedrooms, D, lit, entry_sides)` — The widths real plans of this type want at depth D (their own width, after the depth stret
- `joined(a, b)` — How real plans join these two kinds of room: "open" or "door", whichever is more common. B
- `drop_zone(f)` — A strip for coats and shoes beside the entrance that leaves the entry hall wide enough: 1,
- `circulation(f, rooms, adj, start)` — The human circulation filter. From the door a person walks: into a hall (never straight in
- `_shared_wall(a, b, gap, step)` — Length of a's walls that run within gap of room b, m (sampled every 25 cm).
- `_step(f, a, b, at)` — Where you step from room a to room b: their door, else the point of their shared wall near
- `_adj(f)`
- `route(f, adj, goal)` — The shortest walk from the flat's door to the threshold of the kitchen: [points], door to 
- `path_length(path)`
- `path_turns(path)` — Bends sharper than 60 degrees along a route.
- `walk(f, adj, goal)`
- `_doors_of(f, r)`
- `ducts(f)` — Each wet room gets a duct chase in its corner on a party wall, or else on a hall. A neighb
- `comfort_checks(f, rooms, adj)` — Rooms next to each other as people live in them, and what you see from the door.
- `matrix_items(f)` — What the evaluation matrix asks of one flat. Everything a flat needs is also a check, so a
- `comfort(f)` — The Human Comfort Scale, 0-100: 25 each for a clear entry, an efficient way to the kitchen
- `graph_score(f)` — How common this flat's connections are in real plans, 0-1.
- `_box(x0, y0, x1, y1)`
- `_planned_flat(beds, W, D, Yb, ident, back, fit)` — A flat planned from its door. Across the facade: living room | hall | bedrooms, so the hal
- `share_gap(f)` — How far a flat's rooms are from the brief's shares, 0 = on target. A target only: the law'
- `_wet_flat(beds, W, D, Yb, ident, notch)` — A flat of two or three bedrooms for a mirrored pair, with its wet core pinned to the party
- `_pair_flat(beds, W, D, Yb, ident, notch)` — Half of a mirrored pair. The party wall is on the right. The shared lobby comes in from th
- `place_flat(beds, W, D, Yb, ident, street, fit, pair)` — W x D, the facade at y = 0: entered from the street, or (street=False) from a shared hall 
- `f(v)`
- `add(kind, pts)`
- `door(i, j, x, y, w)`
- `add(kind, pts)`
- `door(i, j, x, y, w)`
- `add(kind, pts)`
- `door(i, j, x, y, w)`

#### `Bhavini's files/7_floor_plans/code/own_plans.py` (344 lines)
Nomad - your own plans in the library: read a flat plan you drew, check it like every real plan, and let NOMAD use it.
- `kind_of(word)`
- `_pairs(text)`
- `parse_dxf(text)` — -> {"units": INSUNITS or None, "polys": [(layer, pts)], "lines": [(layer, a, b)], "texts":
- `from_dxf(text)`
- `_seg(o)` — A door / window as (centre, width) from [a, b] or {"at", "w"}.
- `_dist(p, pts)`
- `_snap(vals)`
- `_side(p, W, D, tol)`
- `square(plan)` — Turn the plan so its walls run along x and y and the side with most window is the front (y
- `build(plan, name)` — The plan as a library entry (the same fields as 7_floor_plans/code/build_library.py), or V
- `read(text, name)` — DXF or JSON text -> (entry or None, checks, message). The entry passes every check NOMAD's
- `main()`
- `turn(a)`

#### `Bhavini's files/7_floor_plans/code/placed_plans.py` (85 lines)
NOMAD's room placer: narrow street flats drawn from rules, for the street fronts where no real plan fits.
- `connections()` — How rooms connect in the real plans: share of plans where a pair is joined, by a door or o
- `build()`

#### `Bhavini's files/7_floor_plans/code/plan2.py` (595 lines)
Nomad plan generator v2: circulation and light first, then flats, then rooms, then many scored iterations.
- `_street_rooms(t, programs, size, W, D)`
- `_row_rooms(t, programs, size, W, D)` — A shallow shop (4,5-7,4 m): living and bedrooms side by side on the street, all as deep as
- `_service(kw0, W, y0, y1, x0)` — Kitchen behind the living room, bathroom beside it, storage in what is left.
- `_through_rooms(t, programs, size, W, D, bed_front)` — Living (+ bedroom 1 if bed_front and it fits) on the street; hall; kitchen + bath; patio w
- `_size(rooms)`
- `_need_width(t, programs, size, D, through)` — Narrowest flat of type t, D deep, that fits and meets S/9 (3.6.2) and 3 m (MPGM 2004).
- `_key(seg)`
- `_fronts(outline, facade, street)`
- `_is_back(main, f)` — A façade roughly parallel to the street and across the shop from it.
- `_cut(front, a, b, types, programs, size, through, fill)` — Flats along a front between u=a and u=b: the types asked first (in order), then (fill) as 
- `_build_unit(s, height)` — Rooms -> world polygons (clipped to the shop) and the checks.
- `_inside(x, y, poly)`
- `_hit(pa, pb)` — Two polygons overlap (the centre of one inside the other)?
- `_overlap(frame, rect, poly, tol)` — Does world polygon `poly` cover more than tol m² of the flat rect (u0, v0, u1, v1) of this
- `build(outline, facade, street, height, mix, programs, size, cw, pos, through, small_first, fill, spine, halve)` — One plan. spine=False: no shared corridor, so the block-interior façade gets no flats (not
- `far_door(u)` — Flat door to its furthest room door, m: the fire route starts at the furthest room (evalua
- `_plan(outline, size, units, patios, corridors, left, want, params)`
- `metrics(plan, mix)`
- `scaled(programs, k)` — Room sizes k times the learned ones (rooms never go under the minimums program_for keeps).
- `_needs(name, plan)`
- `_sig(plan)`
- `search(outline, facade, street, height, mix, programs)` — Best plan of each strategy. Returns ({name: (score, plan, metrics)}, tried).
- `_passing_only(plan)` — A proposal shows only flats that pass: a failing one goes to 'unplaced' with the room that
- `iterations(outline, facade, height, mix, programs, street)` — 'as it is' (street flats only, rooms as learned) and one iteration per circulation strateg
- `__init__(self, frame, local, spans, public)`
- `route(us)`

#### `Bhavini's files/7_floor_plans/code/plan3.py` (1504 lines)
Nomad plan generator v3: real flats, stretched to fit, around a shared hall (Finch's method, the real flats' rules).
- `_lit_share(pts, D, through)` — Share of a room's floor (flat coordinates, window at y = 0, and y = D for a through flat) 
- `_set_outline(outline)`
- `_shared(a, b)` — The floor two convex shapes have in common, m2 (the part of a inside b, clipped edge by ed
- `_overlap_of(a, b)` — The part of a inside the convex shape b.
- `_taken(poly)` — The rule of the floor: each flat is cut from the floor still free, so no two flats can cla
- `_free(front, u0, u1, d)` — No existing portal or stair inside this rectangle of a front, and no flat already cut from
- `library(path)` — The street-flat library: real flats lit from one side that pass every check (built by 7_fl
- `use_table(path)` — The browser's shortcut: 7_floor_plans/code/fit_table.py lists the plans that can pass at e
- `set_own(entries)` — Your own plans (7_floor_plans/code/own_plans.py) join the library for the next layouts.
- `fits(t, W, D, target, mode, gen)` — The best real plans for this space, furnished and checked (up to 3). None real fits and ge
- `_flat_ok(g, through)` — The flat checks of _check that depend on the plan alone, before it is ranked: useful area,
- `_furnished(t, W, D, target, mode, generate)`
- `widths_for(t, D, mode)`
- `inside_shop(front, u0, W, D, tol)` — The flat's rectangle lies inside the shop (at least 97 % of it).
- `_swing_line(x)` — A door as architects draw it, in flat coordinates: hinge -> open leaf -> quarter arc -> ot
- `_unit(fr, u0, f, t, height, kind, back, alts)` — A fitted library flat placed at u0 along a front -> a NOMAD unit with rooms in world coord
- `_options(plan)` — The gallery of each flat: this plan and the next best real plans for the same space.
- `_option(u)`
- `_check(u, height, f)` — NOMAD's legal checks (layout.CITE), measured on the real rooms' shapes, + the library chec
- `_in_shop(q, tol)`
- `_row(front, a, b, D, types, fill, need_depth, sizes, mode)` — Real flats side by side between u=a and u=b, D deep. The types asked first (in order), the
- `_street_block(front, a, b, ul, LW, label, D, cw, left, fill, sizes, height, want, taken)` — Flats on both sides of one street door: a lobby LW wide at ul and a hall behind the flats 
- `build(outline, facade, street, height, mix, D, lobby_at, cw, fill, small_first, back_flats, sizes)`
- `build_through(outline, facade, street, height, mix, la, fill, small_first, sizes, kind)` — Through flats (street + block interior, the Eixample "pis passant") in pairs, each pair en
- `_passage(f, a, b, corridors)` — Deep floor behind the flats gets a way in: a lobby taken from the end of the longest stree
- `build_doors(outline, facade, street, height, mix, D, fill, small_first, sizes)` — Flats side by side along the street, each with its own street door: no lobby and no shared
- `_shift(poly, u0)`
- `_near_room(p, r, d)`
- `_split(q)` — True when clipping left a room in two pieces: two of its edges run back over each other al
- `_cut_flat(t, cell, W, D, ident, flip, pair, ys)` — The best legal flat for this piece of floor (cell: its real shape, flat coordinates): the 
- `_cell(front, u0, u1)` — The floor of a street front between u0 and u1, up to 9 m deep, as the walls really run.
- `_bisect(q, a, b, shares)` — Binary space partition of a stretch of the 9 m band: each cut in proportion to the flats o
- `_shares(seq)` — Step 2: each flat's share of the street front. A type's share is split among its flats, an
- `_fit_shares(seq, span)`
- `_fit_widths(seq, span, least)` — Step 2 with each flat's own minimum width.
- `_cut_span(front, a, b, want, fill, height, sizes, kept)` — Cut a span of a street front into flats, end to end. Tries each number of flats and keeps 
- `_hull(q)`
- `_bsp(q, solids, depth)` — Binary space partition of the floor no home uses: cut along the edges of what stands in it
- `_middle(p, outline, facade, street)` — All of the property accounted for: the floor no home uses is partitioned and named, and a 
- `_close(a, b, d)`
- `_rooms_for(p, pieces, street)` — Every piece of floor gets a use it can really have, starting from how you reach it: from a
- `_aspect(a, b, outline)` — Which way a stretch of facade looks: N, E, S or W. Coordinates are UTM, y to the north.
- `_solar(p, outline, facade, street)` — Solar and Daylight Autonomy, 0-100, our own score, not law. Zone I: facades looking south,
- `_pt_seg(p, a, b)`
- `_score(p, outline, facade, street)` — The evaluation matrix, run before a layout leaves the engine (the team's 100-point PDF). K
- `build_pairs(outline, facade, street, height, mix, fill, sizes, budget)` — Mirrored flats round one shared lobby: along each street front flat A, the lobby, then fla
- `build_cut(outline, facade, street, height, mix, fill, sizes)` — Homes cut from the real shop outline: each street front is sliced end to end into flats th
- `_trim(u)` — Every room stands inside the real walls: what pokes past the outline is cut off, and the f
- `_plan(outline, units, corridors, left, want, params, notes)`
- `_polys_overlap(a, b, tol)` — True if two simple polygons share area (more than touching): a vertex of one strictly insi
- `_sig(plan)`
- `_keep(best, most, name, sc, p, m)`
- `iterations(outline, facade, height, mix, programs, street, sizes, existing, weights, lit_depth, lit_source, patios)` — 'As it is' (the flats asked, lobby at the end of the façade, 7 m deep) and one iteration p
- `inside(p, poly)`
- `shrink(poly)`
- `cross(p, q, r, s)`
- `finish(name, way, p, m)`
- `good(p)`
- `mean(v)`
- `real_plans(x)`
- `circulation(x)`
- `daylight(x)`

#### `Bhavini's files/7_floor_plans/code/plan_data.py` (66 lines)
Nomad - training set for NOMAD's plan AI: real flats as pictures, for a model that fills a flat's space with rooms.
- `raster(f)` — The answer picture of one flat (window side at row 0).
- `mirror(f)`
- `main()`

#### `Bhavini's files/7_floor_plans/code/prisms.py` (68 lines)
Nomad - Stage 7 outside Rhino: the walls model of a layout as plain prisms (outline, base height, height, colour).
- `_door_box(edges, c, w)` — A thin leaf for a door centred at c, lined up with the nearest wall edge.
- `all_edges(shop, plan)`
- `prisms(shop, plan)`
- `AddBrep(self, g, rgb)`

#### `Bhavini's files/7_floor_plans/code/run_better.py` (53 lines)
Nomad Stage 6: v1 (the first generator), before (v2 with no building work: flats along the existing façades,
- `main()`

#### `Bhavini's files/7_floor_plans/code/run_generation.py` (95 lines)
Nomad - run the floor-plan generator on every clean shop shell and score the proposals.
- `best_fit(shell, programs, size)` — Most compliant flats up to the density cap, trying mixes of 1-bed and 2-bed.
- `main()`
- `attempt(n)`

#### `Bhavini's files/7_floor_plans/code/run_iterations.py` (50 lines)
Nomad Stage 6 demo numbers: the three 2D iterations on all 180 cleaned shops (same code as NOMAD.gh).
- `main()`

#### `Bhavini's files/7_floor_plans/code/shared.py` (103 lines)
Nomad - shared-space housing ("allotjaments amb espais comuns complementaris", ACEC): many small homes around shared
- `convert(plan)` — Turn the fewest, best-lit studios of a plan into shared rooms until every remaining home h
- `iterations(outline, facade, height, mix, street, existing, weights, lit_depth, lit_source, patios)` — plan3's layouts with studios only, as many as fit, then each turned into shared-space hous
- `enough(homes, have)`

#### `Bhavini's files/7_floor_plans/code/street_library.py` (58 lines)
Nomad - the street-flat library: the real flats NOMAD can put along a shop's façade.
- `main()`

#### `Bhavini's files/7_floor_plans/code/train_plan.py` (133 lines)
Nomad - train NOMAD's plan AI: a U-Net that fills a flat's space with rooms (our own code, PyTorch).
- `conditions(C)` — C rows: W, D, lit front, lit back, entrance x, y, bedrooms, source -> (n, 10, N, N) float 
- `block(a, b)`
- `miou(pred, y, inside)`
- `main(epochs)`
- `__init__(self, cin, k, w)`
- `forward(self, x)`

#### `Bhavini's files/7_floor_plans/code/unit_mix.py` (127 lines)
Nomad unit-mix simulation: how many dwellings of each type fit in a space, and which rules pass.
- `max_occupants(bedrooms)`
- `rule(key)`
- `min_area_for(t)` — Legal minimum useful area for a unit type in Barcelona (the stricter of Catalonia and Barc
- `facade_needed(area)` — Façade length one unit needs: the longer of S/9 (Decret 141) and 3 m (Barcelona).
- `max_dwellings(built_area)` — MPGM 2004 art. 318: built area divided by 80 m², rounded up ('per excés').
- `solve(built_area, floors, facade_length, efficiency, mix, unit_area, floor_height)` — Find the largest number of dwellings that keeps the chosen mix and passes every rule.
- `report(res)`

#### `Bhavini's files/8_report_and_city/code/city_runs.py` (153 lines)
Nomad - homes for the whole city, for the policy-maker view: every candidate shop and whole building run through NOMAD.
- `_shop(job)`
- `_building(job)`
- `_one(job, conn)`
- `_limited(blds, workers, limit)` — Each building in its own process, so one that passes the limit can be stopped. Yields one 
- `main(workers)`
- `export()` — app/data/city_homes.json: {ref|kind: [homes, levels]} for the policy-maker view.

#### `Bhavini's files/8_report_and_city/code/refresh_outcomes.py` (129 lines)
Nomad - rebuild the results page's data files from our outcomes (results/, docs/, lab_book/).
- `write(name, rows, cols)`
- `headline()`
- `plan_reading()`
- `repos()`
- `experiments()`
- `flags_summary()`
- `stage6()`
- `iterations()` — Old generator (patio iterations) vs plan2 circulation strategies, from 7_floor_plans/code/
- `generation()`

#### `Bhavini's files/8_report_and_city/code/value.py` (76 lines)
Nomad - a rough value for the homes NOMAD fits in each empty shop, from open data.
- `to_utm31(lat, lon)` — WGS84 latitude/longitude -> ETRS89 / UTM zone 31N metres (same as the census and the Catas
- `near_median(px, py, lx, ly, val, r)` — Median of val for the listings within r metres of each point (a grid of r-sized cells for 
- `main()`

#### `Bhavini's files/app/code/add_deck_slides.py` (561 lines)
Add Bhavini's NOMAD slides to the team deck, in its design language, one slide per stage (4 slides).
- `rgb(h)`
- `_copy_look(dst, src)` — Give shape dst the fill and outline of shape src (keeps dst's position).
- `_copy_run(dst, src, text)` — Give the first run of dst the formatting of the first run of src (and new text).
- `_set_text(shape, lines)` — Replace a text box's text, keeping its first run's formatting; lines = [[(text, bold?, acc
- `_clone(slide, shape, x, y, w, h)`
- `_ctr(k)`
- `update_pipeline_slide(prs)` — Slide 2, the team's pipeline, in workflow order: 8 steps (a 'check the shop' step before t
- `rows(path)`
- `main(team, out, img)`
- `__init__(self, prs, layout, title, notes)`
- `_font(run, size, color, bold, italic)`
- `text(self, x, y, w, h, parts, size, color, bold, align, anchor, italic)` — parts: a string, or a list of lines; a line is a string or a list of (text, {size,color,bo
- `fig(self, x, y, num, caption, w)`
- `box(self, x, y, w, h, fill, line, weight, shape)`
- `badge(self, x, y, n, d)`
- `image(self, path, x, y, w, h, frame, alt)`
- `stat(self, x, y, w, big, label, color, size)`
- `chart(self, x, y, w, h, cats, series, colors, kind, number_format, max_v, gap, legend, point_colors, font, label_font)`
- `strip(self, did, result, learned, decision, y, h)` — The lab-book row: four short cards across the bottom of the sheet (ends at 6.55, above the
- `retitle(slide, old, new_)`

#### `Bhavini's files/app/code/build_site.py` (349 lines)
Nomad - Stage 8: the data behind the NOMAD website (app/), gathered from NOMAD's own result files, nothing typed in.
- `j(p)`
- `small(src, dst, w)` — Copy a picture at most w px wide, as an optimised PNG.
- `card(c)`
- `demos()`
- `premises()`
- `basemap()`
- `city(tile)` — The 3D city: every Catastro building part with floors (INSPIRE Buildings, 2_building/code/
- `engine()` — The browser engine: NOMAD's own Python files, read straight from the step folders by app/p
- `real()` — The real-shop analysis (2_building/code/run_real_shops.py) for the page: totals, by distri
- `experiments()`
- `main()`
- `kind(c)`
- `typology(code, name)`

#### `Bhavini's files/app/code/make_share.py` (160 lines)
NOMAD - a SAFE TO SHARE copy of the app, in its own folder. The app itself (app/) is only read, never changed.
- `load(p)`
- `save(p, d)`
- `buildings_from_parts(D)` — 1. every building bundle from the INSPIRE building parts (as 2_building/code/catastro_site
- `main()`
- `page(p)`

#### `Bhavini's files/app/code/nomad_web.py` (157 lines)
Nomad - the website's engine: NOMAD's own pipeline for one shop and the user's requirements, run in the browser
- `_cards(res)`
- `_rooms(rooms)`
- `_option(o)`
- `_daylight(res)` — The floor in bands from the windows (flags.daylight): lit (rooms can go), service, dark: [
- `_plan(plan)` — What the page draws: flats, their rooms, door swings, furniture, the other real plans that
- `add_plans(q)` — Read your own plans (DXF or JSON text) -> for each: the entry to keep (or None), its check
- `_annex4(grup, homes, plan)` — The conversion group of this shop (Bars's tools/annex4_grup.py from the Catastro CAT data)
- `run(request_json)`

#### `Bhavini's files/lab_book/code/build_book.py` (180 lines)
Nomad - build the lab book page (lab_book/site/index.html) from lab_book/experiments.json and lab_book/figures/.
- `pct(v)`
- `metrics()`
- `fill(text, m)`
- `figure_html(eid, n, name, cap)`
- `entry(e, m)`
- `main()`

#### `Bhavini's files/lab_book/code/draw_cases.py` (154 lines)
Nomad - draw saved NOMAD results (7_floor_plans/output/sheets/recipes/*.json) as clean plans and 3D views, in the colour
- `c(rgb, a)`
- `_poly(pts)`
- `gradient(ax, shop, plan, res)` — The daylight zoning as one smooth image clipped to the shop outline (very light).
- `plan_png(shop, plan, res, path, labels, size)`
- `model_png(shop, plan, path, size)` — E05.3 style: each room a solid coloured block, shop outline, blue façade line, patios and 
- `draw(name)`

#### `Bhavini's files/lab_book/code/make_figures.py` (441 lines)
Nomad - draw the lab book's figures from our result files (nothing typed by hand).
- `rows(path)`
- `save(fig, name)`
- `rulebook()`
- `rule_pass()`
- `bedrooms()`
- `cleaning()`
- `programs()`
- `generation()`
- `reader_eval()`
- `reader_compare()`
- `strip(paths, name, labels, h)`
- `plan_pictures()`
- `plans_3d()` — 3D views of generated proposals (extruded rooms on the shop outline), like Rhino's preview
- `rhino_sheets()` — Stage 5 sheets drawn by NOMAD.gh / make_sheets.py in Rhino, copied in (not redrawn here).
- `stage6()` — Rhino before / after sheets (copied in) and the before / after chart from 7_floor_plans/ou
- `demo_boards()` — E10: the demo boards drawn in Rhino (copied in) and a chart of homes per iteration.
- `_trim(im, pad)`
- `_font(size, bold)`
- `_row(items, out, h, gap, cap_h)` — Pictures in a row, each with a caption under it: (path, title, verdict, detail). Verdict i
- `_case(name)`
- `cases_v2()` — E08-E10 figures redrawn from the saved Rhino results (7_floor_plans/output/figures, lab_bo
- `walls_3d()` — E11: Stage 7.1 zoning next to Stage 7.2 walls, doors and windows, both captured in Rhino (
- `main()`

#### `Bhavini's files/rhino_grasshopper/code/archive/build_gh.py` (185 lines)
Build the Nomad unit-mix Grasshopper definition (runs INSIDE Rhino 7, IronPython 2.7).
- `log(msg)`
- `build()`
- `out(nick)`

#### `Bhavini's files/rhino_grasshopper/code/archive/build_gh_generator.py` (219 lines)
Build the Nomad floor-plan generator Grasshopper definition (runs INSIDE Rhino 7, IronPython 2.7).
- `log(msg)`
- `build()`
- `out(nick)`

#### `Bhavini's files/rhino_grasshopper/code/archive/build_gh_viewer.py` (128 lines)
Build the Nomad dataset viewer Grasshopper definition (runs INSIDE Rhino 7, IronPython 2.7).
- `log(msg)`
- `build()`
- `out(nick)`

#### `Bhavini's files/rhino_grasshopper/code/build_nomad.py` (361 lines)
Build THE master NOMAD files (runs INSIDE Rhino 7, IronPython 2.7, then closes Rhino):
- `log(msg)`
- `make_3dm()` — Create rhino_grasshopper/NOMAD.3dm once with named layers; never overwrite the user's file
- `build()`
- `out(nick)`

#### `Bhavini's files/rhino_grasshopper/code/build_nomad_nodes.py` (350 lines)
Build rhino_grasshopper/NOMAD.gh as SMALL components (review of 29 Oct 2026: "a node with 15 inputs is not usable").
- `log(msg)`
- `build()`
- `add(o, x, y)`
- `output(ref)`

#### `Bhavini's files/rhino_grasshopper/code/capture_book_views.py` (123 lines)
Take pictures of NOMAD.gh's results for the lab book (lab_book/figures/rhino_*.png).
- `log(msg)`
- `longest_facade(sid)`
- `set_inputs(doc, GH, st)`
- `output(doc, nick, name)`
- `capture(view, path, top)`
- `run()`

#### `Bhavini's files/rhino_grasshopper/code/capture_facade.py` (64 lines)
Pictures of the facade layers in rhino_grasshopper/NOMAD.3dm (opened, nothing saved): top view of photo + drawing, and a
- `log(m)`
- `box(doc, part)`
- `capture(view, path, w)`

#### `Bhavini's files/rhino_grasshopper/code/capture_file.py` (63 lines)
Pictures of rhino_grasshopper/NOMAD.3dm as it is (opened read-only, nothing saved): the whole lab book, and the E09 / E10 rows.
- `log(m)`
- `shot(doc, bb, path, w)`
- `layer_box(doc, prefix)`

#### `Bhavini's files/rhino_grasshopper/code/capture_gh.py` (69 lines)
Screenshot of the working NOMAD.gh definition (for the presentation), in a separate Rhino that closes itself.
- `log(m)`
- `run()`

#### `Bhavini's files/rhino_grasshopper/code/check_licence.py` (18 lines)
Write Rhino's licence type and expiry (no serial numbers) to rhino_grasshopper/logs/licence_log.txt, then close Rhino.

#### `Bhavini's files/rhino_grasshopper/code/check_pictures.py` (36 lines)
Open rhino_grasshopper/NOMAD.3dm read-only (nothing saved) and list where its pictures point. Log: logs/check_pictures_log.txt
- `log(m)`

#### `Bhavini's files/rhino_grasshopper/code/install_plugins.py` (33 lines)
Install Grasshopper packages for Rhino 7 from .yak files in nomad/tools/rhino_plugins/

#### `Bhavini's files/rhino_grasshopper/code/make_demo.py` (87 lines)
NOMAD demo (Stages 4-7) in a separate Rhino, then closes it. Same code as NOMAD.gh.
- `log(msg)`
- `one(core, model, name, shop, mix)`
- `one_building(core, model, name, ref, mix, clear_h)`
- `main()`

#### `Bhavini's files/rhino_grasshopper/code/make_sheets.py` (71 lines)
Make NOMAD before / after sheets in a separate Rhino (never the user's open window), then close it.
- `log(msg)`
- `one(core, sheet, name, shop, mix, size)`
- `main()`

#### `Bhavini's files/rhino_grasshopper/code/nomad_core.py` (341 lines)
NOMAD core for Rhino/Grasshopper (IronPython 2.7): where a shop comes from, and the full check.
- `data()`
- `reload_all()` — Pick up edits to the Python files without restarting Rhino.
- `read_plan(path, facade_m)` — Run the plan reader once per file + known size (separate Python with the AI model); cached
- `shop_from_plan(path, facade_m, height)`
- `shop_from_curve(pts, facade_pts, height)` — pts: closed outline [(x, y)...]; facade_pts: function(point) -> True if on the street line
- `zoning_lookup(text)` — Step 3 for a Barcelona address or cadastral reference: the matching empty ground-floor pre
- `add_zoning(shop, address)` — Step 3: attach the zoning of a Barcelona address to the shop (NOMAD then shows a Zoning ca
- `shop_by_id(shell_id)` — A dataset shop by its Swiss Dwellings unit id (stable when the cleaned list changes).
- `shop_from_dataset(i)`
- `generator()` — plan3 (real flats from the library) when its library is there, else plan2.
- `iterate(shop, mix, programs)` — The layouts of one shop. plan3 also gets the building's existing portal / stair (shop["exi
- `run(shop, mix, size, lit_depth, programs)` — Stage 6 + 5: before (as it is) and after (smallest intervention), each checked.
- `run_story(shop, mix, lit_depth, programs)` — The demo, stage by stage, for one shop:
- `run_building(shell, mix, clear_h, programs, sizes, weights)` — A whole building (an empty warehouse, commercial or office building; 7_floor_plans/code/bu
- `mix_text(mix)`
- `inbox_jobs(force)` — Plans dropped in nomad/inbox/. Optional <name>.json next to a plan sets known_facade_m, he
- `save_case(case, name)` — Numbers (<name>.json) and a recipe (recipes/<name>.json) that NOMAD.gh redraws into NOMAD.
- `recipes()` — Every saved experiment, oldest first: [(name, recipe dict)].
- `check(plan, label, m)`
- `own_mix(plan)`
- `check(plan, label)`
- `slim(r)`

#### `Bhavini's files/rhino_grasshopper/code/nomad_model.py` (479 lines)
NOMAD Stage 7: a 3D model of each Stage 6 iteration, built in Rhino (IronPython 2.7).
- `_attr(doc, layer, rgb, clean)`
- `_crv(pts, z, mv)`
- `_floor(pts, z, mv)`
- `_walls(pts, z0, h, mv)`
- `layer(doc, path)`
- `_block(pts, z0, h, mv)` — A solid room block (closed extrusion of the room outline).
- `build(doc, shop, plan, mv, lay)` — Add the model of one plan, moved by mv = (dx, dy): each room a solid coloured block (red =
- `_box(a, b, t, z0, z1, mv, off)` — A wall piece from a to b (2D), thickness t, between heights z0 and z1, its centre line mov
- `_on(p, a, b, tol)`
- `_edges(pts)`
- `_shared(e, f, tol)` — Where two edges lie on one line and overlap: (centre of the overlap, its length), else Non
- `_openings(shop, plan)` — Every door and window as (centre point, width, z0, z1, kind). Each flat is entered from th
- `_wall_run(a, b, t, ops, mv, H, off)` — One wall segment with its openings cut out: returns [(brep, kind)] (kind wall / glass / do
- `build_walls(doc, shop, plan, mv, lay)` — Stage 7b: the same layout as walls (shell 30 cm, partitions 10 cm, 2,70 m high, no roof), 
- `_seg_len(a, b)`
- `_d(p, s)`
- `_content_box(bmp, step)` — Bounding box (x0, y0, x1, y1) of the non-transparent pixels of a captured bitmap (fast: re
- `capture(doc, ids, path, width, height, steep)` — A 3D view (from the south-west, above) of these objects only, white background, saved as P
- `board(sheet_png, rows, path)` — Presentation board: the 2D sheet on top, then one row of 3D pictures per stage.
- `draw_demo(doc, story, name, sheets_dir, capture_pngs, origin)` — Stage 5 + 6 sheet; under each iteration its Stage 7.1 zoning model (room blocks) and, unde

#### `Bhavini's files/rhino_grasshopper/code/nomad_sheet.py` (571 lines)
NOMAD before / after sheet, drawn in Rhino (IronPython 2.7) and saved as a PNG.
- `C(rgb, a)`
- `_layer(doc, path, rgb)`
- `layers_for(doc, name)`
- `clear(doc, name)` — Remove an earlier drawing of the same experiment (same name) before redrawing it.
- `drawn_names(doc)` — Experiments already drawn in this file (one sub-layer of "06 NOMAD experiments" each, with
- `next_origin(doc, gap)` — Lower-left corner for a new sheet: to the right of everything already in the file.
- `_attr(layer, rgb, weight)`
- `_outward(poly, a, b)`
- `_walls(pen, pts, wt)`
- `_picture(pen, shop, res, plan, verdict, name, dx)` — Daylight gradient (one pixel per cell, smoothed, clipped to the outline), the plan drawing
- `_verdict_below(pen, x, y, verdict, detail)` — The verdict under a plan: the word large in its colour, one plain line of detail under it.
- `_plan(pen, shop, side, dx, name)` — One plan (before or after), shifted dx metres to the right.
- `_rule_lines(pen, res, x, y, width)`
- `_after_head(case)`
- `draw(doc, case, name, origin, title)` — Before / after sheet for one case; placed at origin (lower-left), or beside earlier sheets
- `capture(doc, box, path, width)` — Top view zoomed to one sheet, saved as PNG and cropped to it.
- `draw_story(doc, case, name, origin, title)` — One row of plans: STAGE 5 flags (the shop as it is) and STAGE 6 iterations 1-3, each with 
- `__init__(self, doc, L, u)`
- `_dimstyle(self)`
- `_keep(self, gid)`
- `line(self, pts, layer, rgb, w, z, closed)`
- `fill(self, loops, layer, rgb, z)`
- `text(self, s, x, y, h, rgb, width, bold, z, centre)`
- `dim(self, a, b, off)`
- `mark(self, x, y, s, ok)`

#### `Bhavini's files/rhino_grasshopper/code/open_nomad.py` (7 lines)
Open rhino_grasshopper/NOMAD.gh in Grasshopper (run by OPEN_NOMAD.cmd after Rhino opens rhino_grasshopper/NOMAD.3dm).

#### `Bhavini's files/rhino_grasshopper/code/record_experiments.py` (210 lines)
Record every NOMAD experiment (lab book E01-E10) in THE Rhino file, rhino_grasshopper/NOMAD.3dm, so nothing has to be redone.
- `log(msg)`
- `metrics()` — The same numbers the lab book fills in (lab_book/code/build_book.py), read from the result
- `fill(t, m)`
- `clear_layer_tree(doc, path)`
- `picture(doc, layer, path, x, y, h)` — A figure as an embedded picture frame, h metres high, lower-left at (x, y). Returns its wi
- `text_block(pen, e, m, x, ytop)` — The lab-book entry as text: title, question, and the four parts, left of the figures.
- `main()`

#### `Bhavini's files/rhino_grasshopper/code/record_facade.py` (196 lines)
Draw a facade read by NOMAD (3_facade/output/<ref>/openings.json) into THE Rhino file, rhino_grasshopper/NOMAD.3dm.
- `log(msg)`
- `attrs(doc, layer, rgb)`
- `rect(doc, layer, x0, y0, x1, y1, rgb, fill, solid)`
- `box(doc, layer, x0, y0, z0, x1, y1, z1, rgb)`
- `clear(doc, path)`
- `draw(doc, sheet, ref, X0)`
- `main()`

#### `Bhavini's files/rhino_grasshopper/code/redraw_demos.py` (73 lines)
NOMAD: redraw the demos already in rhino_grasshopper/NOMAD.3dm with the current engine, in a separate Rhino that then closes.
- `log(msg)`
- `under(doc, base)` — Every object on the layer `base` or any layer below it.
- `main()`

#### `Bhavini's files/rhino_grasshopper/code/repoint_pictures.py` (63 lines)
Point every picture in rhino_grasshopper/NOMAD.3dm at its file in the new folders (12 Nov 2026 reorganisation).
- `log(m)`
- `new_path(p)`

#### `Bhavini's files/rhino_grasshopper/code/verify_experiments.py` (65 lines)
Check that NOMAD.gh puts every saved experiment into the Rhino file, on a COPY of rhino_grasshopper/NOMAD.3dm
- `log(msg)`
- `run()`

#### `Bhavini's files/rhino_grasshopper/code/verify_gh.py` (104 lines)
Open nomad_unit_mix.gh in Grasshopper, run it, and write what the Nomad component produced
- `log(msg)`
- `verify()`
- `set_plan(doc, GH)`
- `set_own_outline(doc, GH)`
- `check(GH_DocumentIO, GH_RuntimeMessageLevel, path, nick, own_outline, plan)`

#### `Bhavini's files/rhino_grasshopper/code/verify_nodes.py` (62 lines)
Open rhino_grasshopper/NOMAD.gh (the small-components version), set a Barcelona address, run it, and log every
- `log(msg)`
- `verify()`

#### `Bhavini's files/rhino_grasshopper/code/verify_plugins.py` (24 lines)
List the Grasshopper plug-in libraries Rhino 7 loaded (and how many components each has).

#### `Bhavini's files/rhino_grasshopper/code/verify_zoning.py` (31 lines)
Check, inside Rhino (IronPython 2.7), that Step 3 zoning works the way NOMAD.gh uses it. Closes Rhino.
- `log(m)`


### (root)

#### `check_setup.py` (29 lines)
Run this first: python check_setup.py
- `line(good, text, fix, needed)`


### nomad

#### `nomad/02_Code/src/app/build_site.py` (234 lines)
Nomad - the data behind the NOMAD website, gathered from NOMAD's own result files, nothing typed in.
- `j(p)`
- `premises()`
- `basemap()`
- `city(tile)` — The 3D city: every Catastro building part with floors (INSPIRE Buildings, src/building/cat
- `experiments()`
- `main()`
- `kind(c)`
- `typology(code, name)`

#### `nomad/02_Code/src/building/catastro_buildings.py` (86 lines)
Nomad - real Barcelona buildings from the Catastro (Dirección General del Catastro, INSPIRE Buildings, open data).
- `features(name)` — Yield the text of each feature in one GML file of the zip, reading it in pieces.
- `rings(txt)` — Polygon rings as [[exterior], [hole], ...] per patch (a new patch starts at each exterior)
- `num(m)`
- `main()`

#### `nomad/02_Code/src/building/real_shops.py` (111 lines)
Nomad - NOMAD shells for Barcelona's real empty shops, from the Catastro buildings (catastro_buildings.py), the MUC
- `poly(rings_)`
- `main()`

#### `nomad/02_Code/src/check/avoid.py` (93 lines)
Nomad - "avoid" as an answer: which empty shops should NOT become homes, and why (review of 29 Oct 2026).
- `main()`

#### `nomad/02_Code/src/collect/build_rulebook.py` (104 lines)
Nomad - Step 1 final: merge every source file into ONE rulebook.
- `split_long(c)` — Cut a long piece into parts at line breaks. Tables cut in two get a '[Tabla cont.]' marker
- `formula_fragments(text)` — Count tiny lines (1-3 characters) outside tables. A formula drawn in 2D on the page
- `main()`

#### `nomad/02_Code/src/collect/fetch_bcn_guide.py` (60 lines)
Nomad - Step 1e (part): Ajuntament de Barcelona guide for changing a local into housing
- `main()`

#### `nomad/02_Code/src/collect/fetch_catalonia.py` (152 lines)
Nomad - Step 1c: Catalan rules, from the consolidated PDFs of the Portal Jurídic de Catalunya
- `is_annex_heading(t)` — '3.8 Habitacions.' or 'Apartat 3' - not the first line of a numbered paragraph ('3.11.1 To
- `slug(s)`
- `law_chunks(law)`
- `circular_chunks(c)`
- `main()`
- `start(block_id, title, page_no, first_lines)`

#### `nomad/02_Code/src/collect/fetch_cte_db.py` (242 lines)
Nomad - Step 1b: download the CTE technical documents (DB-HS, SUA, SI, HR, HE)
- `download(code)`
- `section_of(header_lines, code)` — 'HS 3 Calidad del aire' -> ('HS3', 'HS 3 Calidad del aire'); 'Anejo A. Terminología' -> ('
- `merge_lines(page)` — Pymupdf splits '3.1.1' and 'Viviendas' into separate lines; join pieces with the same y.
- `table_rows(page_words, bbox)` — Rebuild a table as 'cell | cell' rows from the position of each word.
- `inside(line, bbox)`
- `clean(text)`
- `pdf_to_chunks(path, code, in_force)`
- `main()`
- `close()`
- `start(prefix, sec_label, num, heading, page_no, first_line)`

#### `nomad/02_Code/src/collect/fetch_national.py` (83 lines)
Nomad - Step 1a: download Spain's national laws from the BOE open-data API
- `get_json(url)`
- `get_xml(url)`
- `xml_to_chunks(xml_text, norm)`
- `main()`

#### `nomad/02_Code/src/collect/fetch_pgm.py` (201 lines)
Nomad - Step 1d: PGM (Pla General Metropolità) documents for Barcelona, from the
- `clean(lines)` — Drop OCR noise (stray 1-2 character lines from stamps and margins), fix m², join split 'Ar
- `paragraphs(lines)` — OCR of justified text gives one word per line; rebuild paragraphs, breaking only at number
- `columns_text(page)` — OCR'd page -> text in reading order. Tesseract often joins a row across two columns, so we
- `read_part(d, kind, first, last)`
- `chunk_doc(d)`
- `main()`

#### `nomad/02_Code/src/collect/ocr_pgm.py` (74 lines)
Nomad - Step 1d (OCR): make searchable copies <name>.ocr.pdf of the scanned RPUC documents.
- `has_text(path)`
- `ocr(stem)`
- `ocr_columns(stem)`
- `main()`

#### `nomad/02_Code/src/eval/run_golden.py` (125 lines)
Nomad - Stage 9: score NOMAD on the golden set (eval/golden_set.csv, 16 questions, every answer checked word for
- `art_no(s)` — The article / section number in a citation, e.g. '3.7.2', 'DA1 2.a' -> '2.a', 'art. 323' -
- `norm_text(s)`
- `tokens(s)`
- `main()`
- `__init__(self, docs, k1, b)`
- `search(self, q, k)`

#### `nomad/02_Code/src/rulebook/compile_rulebook.py` (449 lines)
Nomad - the rulebook as ONE book: the original official PDFs, compiled, with an index, page numbers and bookmarks.
- `fold(s)` — Lower case, no accents, one kind of apostrophe, single spaces: for finding text across PDF
- `rule_rects(page, phrase, limit)` — Boxes to highlight on a text page: the line where the phrase is, and the paragraphs under 
- `ocr_pages(pdf)`
- `shrink_scans(doc, width, quality)` — Scanned pages of text: a new document where each page is ONE greyscale JPEG of the page, a
- `wrap(text, size, width, font)` — Split text into lines that fit width (points) in the given font: measured, so nothing is s
- `put(pg, x, y, text, size, width, font, color, lead)` — Write wrapped text from baseline y; return the baseline after the last line.
- `text_page(book, title, lines, w, h)` — A plain A4 page NOMAD adds (cover, how to read, dividers). lines: [(text, size, colour, ga
- `main()`

#### `nomad/02_Code/src/rules/build_rules.py` (131 lines)
Nomad - Stage 3: the rule cards NOMAD checks, as machine-readable JSON (rules/rules.json), each tied to its
- `sentence(text, m)` — The sentence of text around match m (split at '. ' or line ends; tables kept as a row).
- `main()`

#### `nomad/02_Code/src/zoning/catastro_site.py` (55 lines)
Nomad - the building of every empty premises, for the website (Find your shop: plans by floor and 3D).
- `local(pts_lists, x0, y0)`
- `main()`

#### `nomad/02_Code/src/zoning/warehouses.py` (116 lines)
Nomad - whole buildings that could become homes: warehouses (naus), commercial and office buildings with no homes.
- `main()`

#### `nomad/02_Code/src/zoning/zoning.py` (169 lines)
Nomad - Step 3 (Exp 5): the urban zoning of every empty ground-floor premises in Barcelona.
- `gate(name, code)`
- `fetch()`
- `load_zones()`
- `empty_premises()`
- `zone_of(points, geoms, attrs)`


### (root)

#### `serve.py` (56 lines)
Open a NOMAD site on this computer: python serve.py [--site bhavini|bars]
- `main()`


### tools

#### `tools/shop_data.py` (500 lines)
NOMAD - shop data: one file for the shop shapes, the doors and the facts that the app shows (E44, 11 Nov 2026).
- `read_census(cols)` — The 2024 census, with "ref" = the 14-character cadastral reference of the building.
- `read_units()` — {ref14: {"ref", "n", "units": [{"car" unit number, "pt" floor code, "pu" door, "use", "m2"
- `cut(line, start, n)`
- `step_units()`
- `read_premises()` — The premises rows and a column finder: c("ref") gives that column's position.
- `read_addresses()` — {ref14: [[x_utm, y_utm, street number, "Entrance" | "Parcel"], ...]} from the land registr
- `step_doors()`
- `shop_units(rec)`
- `depth_cut(shape, band, target)` — Grow band(d) ∩ shape until its area reaches the target (binary search on the depth d).
- `biggest(g)` — The largest polygon of a geometry (a cut can fall into pieces).
- `ring(g)`
- `edges_on(g, segs, tol)` — Outline edges of g lying on the given street segments (they stay the street facade).
- `keep_inside(polys, g)` — Light wells / portal polygons that still touch the cut.
- `step_shapes()`
- `text(v)`
- `flags(r)`
- `step_facts()`
- `step_team(folder)`
- `band(d, u0, u1, m)`
- `around(w)`
