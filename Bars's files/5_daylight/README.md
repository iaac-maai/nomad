# 5 · Daylight

- **Input:** TMYx-derived thresholds in `input/daylight_thresholds.json` and simulation settings.
- **Code:** scripts in `code/` prepare variants and validate the five Radiance examples.
- **Output:** CSVs in `output/`; the validated site data is written to `app/data/daylight_validated.json`.
- **Used by:** Bars's previous site and research record. See `output/README.md` for the model-history note.

## City-wide daylight screening (VSC v2, Dec 2026)

A first screen of daylight at the street facade of every empty ground-floor shop (6,149 premises rows, census 2024).
Geometry only, **no machine learning** (jury decision). It is a screening, not a simulation of the room and not a
legal check: the classes come from UK BRE guidance (*Site layout planning for daylight and sunlight*), not from
Spanish or Catalan law.

**Main result: v2, building heights from LiDAR** (`output/daylight_vsc_v2.csv`, summary in
`output/daylight_vsc_v2.json`). Sensitivity runs:
- the **roof p75** run (columns `vsc_p75`, `status_p75` in the same file);
- **v1**, heights from floor counts: 4 m ground floor + 3 m per upper floor in `output/vsc_city.csv`, 5 m + 3 m in
  `output/vsc_city_g5.csv`. These are our assumptions, not measurements. v1 also appears as `vsc_v1`, `status_v1`
  in the v2 file.

**What it gives, per shop:**
- **VSC**, the Vertical Sky Component (CIE overcast sky, BRE method) at the facade, in %, and its class:
  **good** ≥ 27 %, **borderline** 15–27 %, **poor** < 15 % (classified on the value rounded to 0.1);
  "no facade data" when the shop's building has no street-facade segment.
- **Winter sun hours** (21 Sep–21 Mar) on the same point, from the Barcelona TMYx weather file:
  `sun_h_wmo` = sun in front of the facade, above the obstructions **and** direct normal irradiance > 120 W/m²
  (WMO definition of sunshine); `sun_h_geo` = sun above the obstructions only.
- `ground_z_m` (LiDAR ground at the shop) and `climate_zone` (CTE DB-HE Anejo B, province of Barcelona: C2 up to
  250 m, D2 above).
- Join keys: `shop_idx` (row in `app/data/premises.json`, the same order as Alvaro's `green.json`) and
  `key` = `ref|x|y`, which survives a rebuild. `duplicate_of` points to the first row of 77 exact copies.

**Method** (`code/vsc_city.py`, tests in `code/test_vsc_city.py`):
- Buildings: the 3D city tiles (`app/data/city/t_*.json`, Catastro INSPIRE building parts).
- **Heights (v2):** each wall's height is the **cornice seen from the street**: the median ICGC LiDAR building top
  (class 6) of the cells 0.5–2 m inside the wall. If there is none, the part's roof p75 is used; if LiDAR has no
  building points, v1's floor model on the LiDAR ground.
- **Terrain (v2):** the observer stands 1.95 m above the local LiDAR ground (median ground within 3 m, widening to
  100 m in narrow lanes). There is no flat-ground assumption.
- **LiDAR grids** (`code/lidar_grid.py`). The method is **Bhavini's** (`Bhavini's files/2_building/code/lidar_heights.py`),
  rewritten here. Source: ICGC Territorial LiDAR v3.1, 2021–2023, CC BY 4.0, © Institut Cartogràfic i Geològic de
  Catalunya. The 87 one-km tiles within 150 m of a shop are reduced to 1 m grids of building top and ground in
  `input/lidar/` (git-ignored; each LAZ is deleted after use). Downloads time out after 60 s and are retried when
  slower than 1 MB/s over 2 minutes.
- Facades: the street-facade segments in `app/data/city/index.json` → `shops`, matched by cadastral reference.
  Corner shops: the segment nearest the shop's address point, plus every segment of the same building within 15 m
  of it; the best VSC is reported, with each facade direction (`facades` = bearing:VSC:WMO sun hours).
- Observer position: middle of the segment, 0.1 m outside. Outward side = the side not inside the own building.
  When neither side is (the map line and the Catastro footprint disagree, `normal_guess`), the side farther from it
  is used. The observer then moves to 0.1 m outside the nearest parallel own-footprint edge within 12 m that can see
  straight back out to the street (`observer_moved`); if that move would make the facade invalid, it stays on the
  map line.
- Facade rules: segments shorter than **1 m** are skipped (simplification leftovers, 318 segments). A **party wall**
  (another building within 0.3 m) and **no open space** (a building within **1.5 m** straight out) are rejected.
  The 1.5 m ray keeps the narrow lanes of Ciutat Vella as real streets (with 3 m, 43 shops there had no result).
- Obstructions: every building wall within **150 m**, obstruction angle per azimuth −90…+90° (1° steps). The
  shop's own building is ignored only within the first 1.0 m (an L-shaped building can shade itself).
- Flags:
  - `far_from_facade` (142): address point more than 30 m from the facade;
  - `seg_removed` (323): uses a segment that Bhavini's cleaning removed;
  - `border_missing_neighbours` (97): within 150 m of L'Hospitalet, Sant Adrià, Montcada or Santa Coloma, whose
    buildings are not in the tiles, so VSC is too high;
  - `normal_guess` (879) and `observer_moved` (603): see "Observer position" above.

**Wall height sources (v2):**

| source | walls |
| --- | ---: |
| LiDAR cornice | 1,469,203 |
| roof p75 | 4,538 |
| floor model | 66,688 |
| no height (outside the 87 tiles, more than 150 m from any shop) | 27,936 |

**Results:**

| | good | borderline | poor | no facade data |
| --- | ---: | ---: | ---: | ---: |
| **v2, LiDAR cornice (main)** | **1,126** | **2,305** | **2,209** | 509 |
| v2, roof p75 (sensitivity) | 1,033 | 2,139 | 2,468 | 509 |
| v1, 4 m + 3 m per floor | 1,317 | 2,495 | 1,828 | 509 |
| v1, 5 m + 3 m per floor | 1,187 | 2,336 | 2,117 | 509 |

From v1 to v2, **658 shops go down a class and 87 go up**: borderline→poor 423, good→borderline 234, good→poor 1,
borderline→good 44, poor→borderline 43. The median VSC change is −0.9 points (p10 −2.8, p90 +0.5). The Eixample
changes most: 252 down, 4 up; poor goes from 121 to 309. Real buildings there are taller than 4 m + 3 m per floor:
one LiDAR tile showed that model a median 3.2 m too low (tile 429582, n = 2,348 parts). So v1 was optimistic in
dense areas. Ciutat Vella stays mostly poor (441 of 636 in v2). By district and per shop: `daylight_vsc_v2.json`,
`daylight_vsc_v2.csv`. Winter sun hours and flags are given for v2 in the same file.

**Checks of the LiDAR heights:**
- **Av. Diagonal 413** (`9331705DF2893A`): the LiDAR cornice of its main street wall is **30.35 m** above the
  street. Bhavini's facade reading gave **30.47 m**. The roof p75 is 32.5 m, because it includes rooftop structures.
- **The biggest changes from v1 to v2** all face a tall building that the Catastro counts as **1 floor**. The floor
  count is what is wrong there:

| shop | VSC v1 → v2 | building opposite | v1 height | LiDAR cornice |
| --- | --- | --- | ---: | ---: |
| Sombrerers 17 (Ciutat Vella) | 24,8 → 2,1 | the Santa Maria del Mar block, "1 floor" | 4 m | 15,8 m |
| Papin 24 (Sants-Montjuïc) | 31,0 → 15,4 | single-storey hall | 4 m | 7,8 m |
| Washington 2 (Sant Martí) | 28,0 → 14,4 | single-storey hall | 4 m | 12,7 m |
| Mallorca 150 (Eixample) | 34,1 → 21,1 | the Mercat del Ninot block, 5,519 m², "1 floor" | 4 m | 17,6 m |

- **Checked: Mallorca 150 — 5 floors, LiDAR correct.** The street wall opposite reads 17,6 m, while the market's
  roof is only 10,6 m (median). Checked by eye on Street View (Bars, 2 Dec 2026): the building across the street has
  5 floors, consistent with the 17,6 m LiDAR cornice.

**Climate zone:** from the LiDAR ground, **3 shops are above 250 m** and so in zone D2, all in Sarrià-Sant Gervasi:
Queralt 6 (346,6 m), Queralt 2 (343,1 m), Ctra Sarrià a Vallvidrera 254 (341,5 m). All other shops are C2.

**Validation** (`vsc_city.py validate` → `output/vsc_validation.csv`; the plot is local only). It tests the VSC
engine, which v1 and v2 share; the heights do not enter it.
- Engine vs the closed-form BRE integral for an infinite wall, on the 80 Radiance variants: max difference
  0.010 VSC points. The finite opposite block used in Radiance reads 1.4 points higher on average (max 3.5).
  The v2 path (cornice from a LiDAR grid, observer on the LiDAR ground) gives the same analytic value in
  `test_lidar_wall_of_known_height_matches_analytic`.
- Spearman rank correlation, VSC vs Radiance mean daylight factor: ρ = 0.22 (n = 80, p = 0.05); ρ = 0.52 for
  variants with one lit facade (n = 61, p < 0.001); ρ = 0.10 with two (n = 19), whose second window does not see
  the street. VSC is about the sky at the window, not the depth of the room, so a moderate correlation is expected.
- For the 61 one-facade variants, controlling for window-to-wall ratio and depth: partial Spearman ρ = 0.82
  (p < 0.001); linear model mean_df ~ VSC + wwr + depth, standardized coefficients VSC +0.38, wwr +0.56,
  depth −0.54 (R² = 0.78). VSC screens sky access; interior daylight also depends on window size and depth, which
  Radiance checks on the shortlist.
- The 5 Radiance-simulated real shops joined by address: only 2 are in the 2024 census (Aragó 477, Casanova 167),
  too few for a correlation.

```
python "Bars's files/5_daylight/code/lidar_grid.py" grids     # first: the 87 LiDAR tiles (resumable; input/lidar/log.txt)
python "Bars's files/5_daylight/code/vsc_city.py" v2          # main result, ~8 min on a free PC
python "Bars's files/5_daylight/code/vsc_city.py" run         # v1 sensitivity, ~7 min (4 m and 5 m ground floor)
python "Bars's files/5_daylight/code/vsc_city.py" validate
python -m pytest "Bars's files/5_daylight/code/test_vsc_city.py" -q
```
Environment: conda env `cadaster` (numpy, shapely, pandas, pvlib, scipy, matplotlib; laspy + lazrs for LiDAR).
The weather file `data/ESP_CT_Barcelona.081800_TMYx/` is not in git; only derived sun hours are published.

## VSC v2 in Bhavini's funnel (Dec 2026)

**Since 14 Dec 2026 NOMAD no longer uses the retail rule "keep it a shop"** (few shops within 100 m), because it did not
work well. `code/apply_vsc_to_funnel.py` does not apply it any more: all 212 "dark" shops become candidates. Alvaro's
`app/build_site.py sync` gives the other "keep it a shop" premises their next answer, so the site has 1,258 modelled
candidates. The numbers below are the run of 2 Dec 2026, with the rule, kept as a record.

Agreed with Bhavini: daylight is Bars's part of her funnel (`Bhavini's files/1_find_the_shops/code/avoid.py`).
`code/apply_vsc_to_funnel.py` (tests in `code/test_apply_vsc_to_funnel.py`) joins her `app/data/premises.json` to
`output/daylight_vsc_v2.csv` by ref + x,y (all 6,072 distinct keys match) and rewrites her `premises.json` and
`daylight.json` in the same format. Only the daylight step changes:
- the XGBoost "dark" rule (mean daylight factor < 1 %, 212 shops) is no longer used. Those shops went on through
  her next steps in her order: **198 → candidate**, **14 → keep it a shop** (≤ 4 shops within 100 m, her 10 % cut; the
  rule is not used any more, see above);
- every shop gets a VSC label: good (≥ 27 %), borderline (15–27 %), "daylight risk (VSC < 15 %), check with
  Radiance", or "daylight not checked" (no facade data). **Poor is a label, never a removal**;
- every other answer and text is unchanged; in a candidate's text only "daylight x.x %" (XGBoost) becomes the VSC
  label. Her XGBoost columns `df` and `lit` are empty, so the layouts use the assumed lit depth.

**Counts** (`output/funnel_vsc.json`). Her file before → after:

| | not allowed | not liveable | keep it a shop | not modelled | candidate |
| --- | ---: | ---: | ---: | ---: | ---: |
| premises.json before | 306 | 1,007 (795 no home fits + 212 dark) | 545 | 3,332 | 959 |
| **after (file and site)** | **306** | **795** | **559** | **3,332** | **1,157** |
| her site before, in the browser | 306 | 2,691 | 462 | 2,048 | 642 |

Her site did not show the file's answers: its browser rescore re-ran the funnel with the Exp 4 classes of the old
`daylight.json` and made every "not livable" shop "not liveable" (2,691). It now replays only the step above, so the
site and the file agree.

| District | not allowed | not liveable | keep it a shop | not modelled | candidate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ciutat Vella | 67 | 149 → 126 | 3 | 309 | 108 → 131 |
| Eixample | 46 | 126 → 119 | 9 | 797 | 246 → 253 |
| Gràcia | 18 | 124 → 81 | 25 → 26 | 301 | 99 → 141 |
| Horta-Guinardó | 15 | 57 → 44 | 78 → 80 | 244 | 91 → 102 |
| Les Corts | 12 | 38 → 29 | 52 | 179 | 20 → 29 |
| Nou Barris | 15 | 64 → 46 | 41 → 43 | 246 | 82 → 98 |
| Sant Andreu | 34 | 99 → 82 | 56 | 218 | 68 → 85 |
| Sant Martí | 65 | 72 → 58 | 141 → 142 | 390 | 62 → 75 |
| Sants-Montjuïc | 22 | 183 → 150 | 66 → 70 | 281 | 112 → 141 |
| Sarrià-Sant Gervasi | 12 | 95 → 60 | 74 → 78 | 367 | 71 → 102 |

**Daylight among the 1,157 candidates:**

| District | candidates | good | borderline | daylight risk | not checked |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ciutat Vella | 131 | 13 | 20 | 98 | 0 |
| Eixample | 253 | 40 | 116 | 91 | 6 |
| Gràcia | 141 | 8 | 29 | 101 | 3 |
| Horta-Guinardó | 102 | 20 | 40 | 39 | 3 |
| Les Corts | 29 | 4 | 12 | 12 | 1 |
| Nou Barris | 98 | 14 | 43 | 38 | 3 |
| Sant Andreu | 85 | 16 | 47 | 22 | 0 |
| Sant Martí | 75 | 10 | 36 | 26 | 3 |
| Sants-Montjuïc | 141 | 14 | 43 | 83 | 1 |
| Sarrià-Sant Gervasi | 102 | 8 | 22 | 71 | 1 |
| **All** | **1,157** | **147** | **408** | **581** | **21** |

Half the candidates (581) carry a daylight risk: they are the Radiance shortlist.

```
python "Bars's files/5_daylight/code/apply_vsc_to_funnel.py"     # conda env cadaster (pyproj); stops if already applied
python -m pytest "Bars's files/5_daylight/code/test_apply_vsc_to_funnel.py" -q
```
