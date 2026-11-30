# NOMAD — full analysis of the team repo (for building on it)

Written 18 Nov 2026 by Claude Code for Alvaro, from a read-only copy of `origin/main` at **`80cbd97`** (14 Nov 2026,
"Refresh Bhavini Annex 4 data cache"; no newer commits and no open PRs on 18 Nov). Method: every tracked file listed,
every Python file parsed (functions and their first doc line), both websites scanned (sections, functions, data
loaded), every JSON/CSV profiled (structure, columns, counts, duplicates), and the team documents read. Where a line
below is an inference rather than read in a file, it says so. When this file and the repo disagree, the repo wins.

---

## 1. The repo at a glance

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

## 2. Team rules that apply to everything we build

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

## 3. The pipeline, step by step

The order, sources and outputs follow Bhavini's `docs/pipeline.md`; the scripts are those in her step folders (the
`nomad/02_Code/src` copies are older). Inputs marked *local* are not in git (raw data, licensed or private).

### Step 0 — shared input (*local*, Bhavini's PC)
`0_shared_input/catastro/` (INSPIRE buildings zip, `buildings.json.gz`, CAT file `08900U_14082026.CAT.gz`, INSPIRE
addresses), `census/2024_CensComercial_BCN.csv`, `zoning/` (MUC "Qualificació"), `lidar/grid/*.npz`.

### Step 1 — find the shops (Bhavini)
| Script | What it does | Writes |
|---|---|---|
| `zoning.py` (`gate`, `fetch`, `load_zones`, `empty_premises`, `zone_of`) | joins each census door to its MUC zone (a door in a street polygon takes the building's zone within 8 m) and applies the gate: **YES** 12/13a/13b/14b/15, **CHECK** 18/20/22@/14, **NO** industry and systems | `zoning/lookup.json`, `empty_premises_zoning.csv` |
| `warehouses.py` | Catastro industrial/retail/office buildings with no homes, census hint | `app/data/warehouses.json` |
| `amb.py`, `amb_base.py` | the 36 AMB towns, MUC base map | `app/data/amb.json`, `amb_base.json` |
| `avoid.py` | NOMAD's answer: not allowed / not liveable / keep it a shop (lowest 10 % retail within 100 m) / candidate / not modelled | `avoid.csv`, `summary.json` |

### Step 2 — the building (Bhavini; one script by Bars)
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

### Step 3 — the facade (Bhavini's original; Alvaro's work continues it, see section 8)
`3_facade/code/facade.py` (1,437 lines): `straighten` (lens division model, vanishing points by RANSAC, rotation) →
`front_heights` (LiDAR street and cornice) → `read` (`edges_of`, `detect` with Grounding DINO, `clean`, `refine` bay by
bay, `floor_lines`) → `analyse` (`level`, `bands`, `ncc`, `structure`) → `draw` (`floors_uniform`, `from_inventory` or
`tidy` + `symmetry`, `elevation`, `model3d`) → `approve` (frozen copy) → `export` (`left_right`) → `app/data/facades.json`.
Rhino: `rhino_grasshopper/code/record_facade.py`, `capture_facade.py`.

### Step 4 — laws and rules (both)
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

### Step 5 — daylight (Bars owns it; Bhavini applies it)
- **Bars:** `daylight_threshold.py` (EN 17037 from the Barcelona TMYx: target DF 2,04 %, minimum 0,68 %) ·
  `make_variants.py`, `make_variants_v2.py` (Latin hypercube, 50 + 30 variants) · `gh_read_variant.py`, `gh_record_result.py`
  (Grasshopper/Honeybee/Radiance loop) · `shops_from_catastro.py` (6,051 shops → depth, width, street width, obstruction)
  · `daylight_validated.py` (5 shops simulated). Outputs: `results.csv` (80 runs with sensor grids), `results_shops.csv`,
  `shops_bcn.csv`, `variants*.csv`, site `daylight_validated.json`.
- **Bhavini:** `5_daylight/code/bars_daylight.py` (his XGBoost model on NOMAD's shells) → `app/data/daylight.json`
  (livable 2,788 / needs change 910 / not livable 2,353 of 6,051). The XGBoost model itself was dropped from Bars's site
  in the cleanup; Bhavini's site still shows its classes.
- **Assumed in both:** floor height 4,0 m, window-to-wall ratio 0,6, window head 3,9 m, one lit facade (see section 8).

### Step 6 — check the shop (both)
- **Bhavini:** `flags.py` (IronPython-compatible; `daylight` bands, `cards`, `inside_card`, `zoning_card`, `verdict`,
  `analyse`) · `run_flags.py` · `eval_matrix.py` (the team's 100-point floor-plan evaluation matrix) · `test_slicing.py`.
- **Bars:** `annex4_grup.py` (CAT file → Grup B/C/D per shop: `parse`, `building_area`, `shop_area`, `classify`) +
  `test_annex4_grup.py` (10 hand-made CAT tests) → `annex4_grup.json`: **C 5,094 · B 60 · D 151 · unknown 767** (6,072
  shops; 181 would change if below-ground were a separate test).

### Step 7 — floor plans (Bhavini)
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

### Step 8 — report and city
- **Bhavini:** `city_runs.py` (every candidate through the engine → `city_homes.json`, 2,895 keys; 12,755 homes on flat
  heights), `value.py` (idealista18 €/m² nearby, ODbL), `refresh_outcomes.py` (results page CSVs).
- **Bars:** `districts.py` (10 official districts → `districts.json`), `dashboard_data/headline.csv`.

### App, lab book, Rhino (Bhavini)
- `app/code/build_site.py` (gathers every step's output into `app/data/`, builds the city tiles and `engine()` copies
  the Python engine into `app/py/src/*.txt`), `nomad_web.py` (the engine called from the browser: `run`, `_annex4`,
  `add_plans`, `_daylight`, `_plan`), `make_share.py` (the **safe-to-share copy**: Visor data → INSPIRE outlines, unit
  sizes → counts, **facades emptied**, shapes rounded), `add_deck_slides.py` (PowerPoint).
- `lab_book/code/build_book.py`, `make_figures.py`, `draw_cases.py` → `lab_book/site/index.html` (E01-E48).
- `rhino_grasshopper/code/`: 27 IronPython 2.7 scripts for Rhino 7.1 (`nomad_core.py` = the same checks and engine in
  Grasshopper, `nomad_model.py` 3D walls, `nomad_sheet.py` sheets, `record_*.py`, `verify_*.py`, `build_nomad*.py`).

---

## 4. The two websites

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

## 5. Datasets — catalogue

Counts as read from the files on `main`. *Site* = `Bhavini's files/app/data/` unless said.

### The premises and buildings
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
| `nomad/06_Results/avoid/` | `avoid.csv`, `summary.json` | answers: not modelled 3,332 · not liveable 1,007 · candidate 959 · keep it a shop 545 · not allowed 306 |

### The city and the region
| File | Content |
|---|---|
| `city/index.json` | 134 tiles of 1 km, 12,782 shop markers `[x, y, door x, door y, housing, ref]`; Bars's also counts **222,918 trees** (street 145,552, zone 44,067, park 33,299) |
| `city/t_E_N.json` (134) | buildings of one tile, compact: `n` points per part, `up` floors, `bid` building index, `b` refs, `xy` base64 coordinates, `tr`/`tk` trees |
| `city/layers.json` | roads, paths, forest, parks, rail, water, facilities, and zone polygons yes/check/no |
| `basemap.json` | 2D map: residential, other, green polygons |
| `amb.json`, `amb_base.json` | 36 AMB towns (buildings, no-home warehouses/commercial/office, zone answers) and 5,946 points; base map |
| `city_homes.json` | `{2895 'ref|kind': [homes, levels]}` |
| Bars `districts.json` | 10 official districts (EPSG:25831 rings) |

### Rules, laws, evaluation
| File | Content |
|---|---|
| `rules.json` (Bhavini and Bars, 16 cards each) | `rule_id, level, applies_to, parameter, operator, value, unit, source{norm, article, block_id, url, page}, quote, used_by, checks{source_found, quote_in_source, value_in_quote}, confidence, checked` |
| `annex4.json` | Groups B/C/D with quotes and pages; Grup D apartat 2 items |
| `sources.lock.json` (Bhavini and Bars, identical) | 23 law PDFs: url, version date, sha256, text hash, articles; as of 2026-11-09 |
| `rulebook/index.json`, `anchors.json` | the law book: 23 docs, 1,400-1,408 pages, 26 parts, 16-24 anchors (page + highlighted rectangles) |
| `plain_words.json` | each card in plain English, Spanish, Catalan |
| `golden_set.csv` (16) + `06_Results/eval/` | answer accuracy 1,0, coverage 0,94, citation accuracy 1,0, search hit@1 0,81 |
| `review.json` | 1 card flagged (CTE-SUA corridor, garbled table row) |

### Daylight
| File | Content |
|---|---|
| Bars `results.csv` (80) | Radiance runs: shop geometry, window (`wwr, sill, head`), obstruction, mean/median DF, share ≥ 2 %, sensor grids |
| Bars `shops_bcn.csv` (6,051) | every census shop with depth, width, street width, obstruction, assumed window |
| Bars `daylight_thresholds.json` | EN 17037: 4,655 daylight hours, target 2,04 %, minimum 0,68 % |
| Bars site `daylight_validated.json` | the 5 simulated shops (lit depth) |
| Bhavini site `daylight.json` | XGBoost classes for 6,051 shops; assumed floor 4,0 m, wwr 0,6, head 3,9 m |

### Floor plans and models
| File | Content |
|---|---|
| `library_street.json` | 480 real flats (Swiss Dwellings, ResPlan, NOMAD placed): rooms, doors, windows, entrance, lit sides, useful m² |
| `fit_table.json` | which plans pass at each size (browser shortcut) |
| `room_programs.json` | room sizes learned from Swiss Dwellings (studio 387 flats, 1-bed 2,706 …) |
| site `nomad.json` | 5 demo shops (before/iterations), the 16 cards, experiments' numbers |
| site `demo_shops.json`, `models/*.gltf.json` | demo outlines and their 3D |
| `06_Results/plan_reading/` | plan-reader accuracy (180 test plans: IoU 0,93 with scale given; 398 CubiCasa scans: 0,61-0,71) |

### Copies (same file in more than one place)
63 groups of identical files, about 7,9 MB: 53 = `Bhavini's files/app/data` ↔ `nomad/06_Results/shops_doors_facts`;
`annex4_grup.json` ×3 (Bars step 6, Bars site, Bhavini site; Bars's README documents the copy); `sources.lock.json` ×2;
`city/` and `img/` between both sites; `golden_set.csv` ×2. The team guide says the `nomad/` copies go once everyone's
folder is in place.

---

## 6. Licences and privacy (summary)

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

## 7. Key numbers in use

6,149 empty premises (census 2024) · zoning YES 5,026 / CHECK 817 / NO 306 · Annex 4 C 5,094 / B 60 / D 151 / unknown 767 ·
16 rule cards, 23 law PDFs (1,408 pages), golden set 16/16 · 5,131 building shells, 2,931 cut shapes, 2,942 rule-C cores,
5,322 buildings with doors · 4,823 warehouses/commercial/office · 480 library flats · 12,755 homes (city run, flat
heights) · daylight 2,788 livable / 910 needs change / 2,353 not livable · 222,918 trees · 36 AMB towns.

---

## 8. The facade: where it stands and where it plugs in

### 8.1 Bhavini's original vs Alvaro's local version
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

### 8.2 Where a measured facade should feed the rest of NOMAD
| Consumer | Today | With a facade |
|---|---|---|
| Site "The building" (`facadeHtml`, `facadeSolids`, `zAt`/`hAt`) | ready, reads `facades.json` | works as soon as an approved facade is exported (and the licence allows showing it) |
| Floor-plan engine (`layout.py`, `plan2.py`, `plan3.py`, `prisms.py`; Rhino `nomad_model.py`) | **every new window = 60 % of the room width × 1,5 m** | the street wall's real openings (checklist item 8) |
| Ground floor split into real shops (checklist item 7) | footprint / rule A-B cuts | widths from the ground floor accesses and arches; the entrance arch = hall and stair |
| Heights (checklist item 9; `heights.json`, the height box) | LiDAR estimate, or 5 m + 3 m in the 3D city | measured ground and upper heights; mezzanine check (MPGM 1999 art. 225, 2,50 m) |
| Daylight (Bars `shops_bcn.csv`, `results.csv`; Bhavini `daylight.json`) | assumed floor 4,0 m, wwr 0,6, head 3,9 m | measured window sizes, sills and heads per shop: the "accurate daylight analysis" goal |
| 3D city tiles | 5 m + 3 m per floor | measured heights for approved facades (open decision) |

### 8.3 Gaps to close before integration
1. Site colours/kinds: `ground floor access` (A08) is unknown to the site; arches (`arch_m`), the sloping street
   (`street`), building limits (`limits_m`) and `scales_agree` are not in the site schema.
2. `facades.json` is emptied by `make_share.py` and the shared `docs/LICENCES.md` has no facade entry: what may be
   published from a facade is still a team decision.
3. Bhavini's checklist E: corner buildings (Bars first), facades read on click (backend), 3D facade.

---

## 9. Things to know before building on it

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

## 10. Run it (official site and Bhavini's steps)

```
python serve.py                    # Bhavini's site at http://localhost:8000/app/
python serve.py --site bars        # Bars's earlier site
python "Bars's files/4_laws_and_rules/code/check_quotes.py"
python "Bars's files/6_check_the_shop/code/test_annex4_grup.py"
# Bhavini's steps, in order: Bhavini's files/docs/pipeline.md section 10 (they need her local data)
```

---

## 11. Function index

Every Python file with its functions (name, arguments, first doc line) is in `NOMAD_FUNCTIONS.md` next to this file.
