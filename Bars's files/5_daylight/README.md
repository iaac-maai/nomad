# 5 · Daylight

- **Input:** TMYx-derived thresholds in `input/daylight_thresholds.json` and simulation settings.
- **Code:** scripts in `code/` prepare variants and validate the five Radiance examples.
- **Output:** CSVs in `output/`; the validated site data is written to `app/data/daylight_validated.json`.
- **Used by:** Bars's previous site and research record. See `output/README.md` for the model-history note.

## City-wide daylight screening (VSC v1, Dec 2026)

A first screen of daylight at the street facade of every empty ground-floor shop (6,149 premises rows, census 2024).
Geometry only, **no machine learning** (jury decision). It is a screening, not a simulation of the room and not a
legal check: the classes come from UK BRE guidance (*Site layout planning for daylight and sunlight*), not from
Spanish or Catalan law.

**What it gives, per shop** (`output/vsc_city.csv`; same columns with a 5 m ground floor in `output/vsc_city_g5.csv`):
- **VSC**, the Vertical Sky Component (CIE overcast sky, BRE method) at the facade, in %, and its class:
  **good** ≥ 27 %, **borderline** 15–27 %, **poor** < 15 % (classified on the value rounded to 0.1);
  "no facade data" when the shop's building has no street-facade segment.
- **Winter sun hours** (21 Sep–21 Mar) on the same point, from the Barcelona TMYx weather file:
  `sun_h_wmo` = sun in front of the facade, above the obstructions **and** direct normal irradiance > 120 W/m²
  (WMO definition of sunshine); `sun_h_geo` = sun above the obstructions only.
- Join keys: `shop_idx` (row in `app/data/premises.json`, the same order as Alvaro's `green.json`) and
  `key` = `ref|x|y`, which survives a rebuild. `duplicate_of` points to the first row of 77 exact copies.

**Method** (`code/vsc_city.py`, tests in `code/test_vsc_city.py`):
- Buildings: the 3D city tiles (`app/data/city/t_*.json`, Catastro INSPIRE parts with floor counts), extruded to
  **4 m ground floor + 3 m per upper floor**; 5 m + 3 m as a sensitivity run. Both are our assumptions.
- Facades: the street-facade segments in `app/data/city/index.json` → `shops`, matched by cadastral reference.
  Corner shops: the segment nearest the shop's address point, plus every segment of the same building within 15 m
  of it; the best VSC is reported, with each facade direction (`facades` = bearing:VSC:WMO sun hours).
- Observer: middle of the segment, 0.1 m outside, 1.95 m high. Outward side = the side not inside the own building;
  when neither side is (the map line and the Catastro footprint disagree, `normal_guess`), the side farther from it,
  and the observer moves to 0.1 m outside the nearest parallel own-footprint edge within 12 m that can see straight
  back out to the street (`observer_moved`); if that move would make the facade invalid, it stays on the map line.
- Facade rules: segments shorter than **1 m** are skipped (simplification leftovers, 318 segments); a **party wall**
  (another building within 0.3 m) and **no open space** (a building within **1.5 m** straight out) are rejected.
  The 1.5 m ray keeps the narrow lanes of Ciutat Vella as real streets (with 3 m, 43 shops there had no result).
- Obstructions: every building wall within **150 m**, obstruction angle per azimuth −90…+90° (1° steps); the
  shop's own building is ignored only within the first 1.0 m (an L-shaped building can shade itself).
- Flags: `far_from_facade` (address point > 30 m from the facade, 142), `seg_removed` (uses a segment Bhavini's
  cleaning removed, 323), `border_missing_neighbours` (within 150 m of L'Hospitalet, Sant Adrià, Montcada or Santa
  Coloma, whose buildings are not in the tiles, so VSC is too high; 97), `normal_guess` (879), `observer_moved` (603).

**Results** (4 m main run; 5 m in brackets):

| | good | borderline | poor | no facade data |
| --- | --- | --- | --- | --- |
| shops (6,149 rows) | 1,317 (1,187) | 2,495 (2,336) | 1,828 (2,117) | 509 |

Of the 5,640 shops with a VSC, 23.4 % reach 27 % and 67.6 % reach 15 %; median VSC 18.5 %. Ciutat Vella is mostly
poor (428 of 636), the Eixample mostly borderline (750 of 1,224). Winter WMO sun hours: median 241 h (of 1,551
possible on an open south facade), 419 shops get none. 419 shops change class with a 5 m ground floor, all downward.

**Heights: v1 is optimistic in dense areas.** One LiDAR tile in the Eixample (429582, n = 2,348 building parts)
shows that 4 m + 3 m per floor **underestimates building heights by a median of 3.2 m** (p10 +0.1, p90 +6.7 m;
5 m + 3 m: 2.2 m). Taller opposite buildings mean lower VSC, so v1 VSC is too high where streets are narrow and
buildings tall. Both height rules are assumptions to be replaced by **ICGC LiDAR heights in v2**.

**Validation** (`vsc_city.py validate` → `output/vsc_validation.csv`; the plot is local only):
- Engine vs the closed-form BRE integral for an infinite wall, on the 80 Radiance variants: max difference
  0.010 VSC points. The finite opposite block used in Radiance reads 1.4 points higher on average (max 3.5).
- Spearman rank correlation, VSC vs Radiance mean daylight factor: ρ = 0.22 (n = 80, p = 0.05); ρ = 0.52 for
  variants with one lit facade (n = 61, p < 0.001); ρ = 0.10 with two (n = 19), whose second window does not see
  the street. VSC is about the sky at the window, not the depth of the room, so a moderate correlation is expected.
- For the 61 one-facade variants, controlling for window-to-wall ratio and depth: partial Spearman ρ = 0.82
  (p < 0.001); linear model mean_df ~ VSC + wwr + depth, standardized coefficients VSC +0.38, wwr +0.56,
  depth −0.54 (R² = 0.78). VSC screens sky access; interior daylight also depends on window size and depth, which
  Radiance checks on the shortlist.
- The 5 Radiance-simulated real shops joined by address: only 2 are in the 2024 census (Aragó 477, Casanova 167),
  too few for a correlation.

**v2: LiDAR heights** (`code/lidar_grid.py`, in progress). Method by **Bhavini**
(`Bhavini's files/2_building/code/lidar_heights.py`), rewritten here: ICGC Territorial LiDAR v3.1 (2021–2023,
CC BY 4.0, © Institut Cartogràfic i Geològic de Catalunya), the 87 one-km tiles within 150 m of a shop, reduced to
1 m grids of building top (class 6) and ground (class 2) in `input/lidar/` (git-ignored; each LAZ is deleted after
use). For VSC the obstruction height will be the **cornice seen from the street**: the median LiDAR top of the cells
within about 2 m inside each wall edge, with the roof p75 as a sensitivity, checked against Bhavini's 30,47 m cornice
for Av. Diagonal 413.

```
python "Bars's files/5_daylight/code/vsc_city.py" run         # ~7 min on a free PC (both height rules)
python "Bars's files/5_daylight/code/vsc_city.py" validate
python -m pytest "Bars's files/5_daylight/code/test_vsc_city.py" -q
python "Bars's files/5_daylight/code/lidar_grid.py" grids     # resumable; log in input/lidar/log.txt
```
Environment: conda env `cadaster` (numpy, shapely, pandas, pvlib, scipy, matplotlib; laspy + lazrs for LiDAR).
The weather file `data/ESP_CT_Barcelona.081800_TMYx/` is not in git; only derived sun hours are published.
