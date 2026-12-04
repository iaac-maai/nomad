# Facades: handover for Bars (daylight) and Alvaro (web page)

4 Dec 2026. Code, docs and the facade data: 50 approved facades (`app/data/facades.json`), 20 drafts (`app/data/facades_auto.json`), every reading (`3_facade/library/reads/`), every drawing's numbers (`3_facade/library/drafts/<ref>/draft.json`, `3_facade/output/approved_library/`). 48 of the approved facades are read from Google Street View, so this data is here for the team for now and will be taken down later; no photos are in the repo. The drawings: `3_facade/output/elevations/<ref>.png`, one clean elevation per facade drawn from the numbers only (rebuild: `.venv/Scripts/python 3_facade/code/facade_library.py elevations`).

## What is here
| File | What it does |
|---|---|
| `3_facade/code/facade_fast.py` | One click → one facade draft in 3-15 s. SAM 3 stays loaded in one open process. |
| `3_facade/code/facade_auto.py` | Reads SAM 3 boxes with the rulebook (`auto_read`): columns, rows, symmetry, repetition, strip windows. Also does the slow "finish" step (sheet, booklet page). |
| `3_facade/code/facade_library.py` | Straightening (`render`), the City in 3D box drawing (`draft_json`, `draw`), addresses, footprints. |
| `3_facade/code/street_elevation.py` | The building's street front from the City in 3D model (`compute`). |
| `3_facade/code/facade_corner.py`, `merge_views.py`, `facade_morph.py`, … | Corner buildings, several views merged, photo morphed onto the model floors. |
| `3_facade/code/library_server.py` | Local server: the app, the booklet, `/api/facade_generate` (click to draft). It adds the header `X-Nomad-Facades`. |
| `app/index.html` | City in 3D. A building click shows its plan + 3D (from the footprint) and its facade. On a plain web host, with no facade server, it only shows approved facades and never tries to draft. |
| `docs/facade_workflow.md` | THE workflow, step by step, with every rule and why (dated). |
| `docs/facade_rulebook.md` | The reading rules (R01-R14 and later). |
| `docs/workflow.md` | The whole NOMAD chain. |

## The flow (for Alvaro's page)
1. Click a building on City in 3D.
2. City in 3D front: the width and floors are always the model's (4,5 m ground floor + 3 m per upper floor).
3. Street View near the front: winter first, as square-on as possible, the whole front in view, and no other building between the camera and the front.
4. Straighten that view onto the wall plane (0,04 m per pixel).
5. SAM 3 finds window / door / balcony / shop window.
6. Rulebook read: inside the boundary, one row system, columns seen on 2 or more floors, symmetry, gaps filled by repetition. A weak read is flagged "needs reading by eye".
7. Draft drawn on the model box and shown pale on the map.
8. A person reviews it in the booklet, then approves or corrects it. Approved = solid on the map, frozen.
9. Every correction becomes a rule (Learnings tab), so the next building is read better.

The diagram is in the booklet, Learnings → Workflow. For the web page: copy the steps and the rules from `docs/facade_workflow.md`, not the photos.

## The facade format (for Bars's daylight)
`app/data/facades.json` (approved) and `app/data/facades_auto.json` (drafts) use the same shape, one entry per cadastral reference:
```
"<ref14>": {
  "lr": [[x, y], [x, y]],   front line, left to right as seen from the street, EPSG:25831 (same as Catastro / ICGC LiDAR)
  "w": front width m, "h": facade height m,
  "lines": [floor lines m, ground = 0],
  "street_z": pavement height m (approved ones),
  "ops": [[floor, kind, x0, x1, sill, head, inferred 0/1], ...]
        x along the front from the left end, z up from the pavement, metres
        kinds: window, balcony door, door, shopfront, balcony, gallery, garage, full-height window, attic window
  "status": "draft" (drafts only), "source": text }
```
For daylight: each opening is a rectangle on the front line, so it sits in 3D at `lr[0] + x · unit(lr[1] − lr[0])`, between `street_z + sill` and `street_z + head`. Use `inferred` = 1 (drawn by repetition, not seen) as a lower-confidence flag.

Code that reads them must also handle `{}` (an empty file).

## Running it (only on a machine with the private Street View cache)
```
.venv/Scripts/python 3_facade/code/library_server.py 8766      # opens the app + booklet; starts facade_fast in tools/sam3-venv
```
Needs: SAM 3 weights in `tools/models/sam3`, the Catastro buildings file `0_shared_input/catastro/buildings.json.gz`, and a GPU with 6 GB.

---

## Earlier note (10 Nov 2026)


Bhavini stops the facade work here. If Bars takes it forward, he gets exactly what this note lists, nothing else
(no access to the app, the lab book, the laws handbook or the rest of the code). Bhavini decides what is sent and when.

## What exists
- One building read end to end: Av. Diagonal 413 (9331705DF2893A). Result format below.
- The method: `docs/facade_workflow.md` (can be shared as is).

## What is left (for whoever takes it)
1. Corner (chamfered) buildings: two facade planes in one photo; straighten each plane separately.
2. Speed: about 2 minutes per building now (RTX 3060); target under 1 minute (one detector question per tile, model kept loaded).
3. On demand: read a facade when a building is clicked, save the result, show it next time instantly (backend needed: a local server first, a cloud GPU later).
4. More test buildings to check the rules (symmetry test, ground floor + equal floors) on other styles.

## Result format (one file per building, what the app reads)
```
{ "<ref14>": { "address", "w": street front m, "h": facade height m (LiDAR, at the front wall),
  "lines": [floor lines m, ground = 0], "rule": {"ground_m", "upper_m", "cornice_band_m", "measured_minus_fit_m"},
  "axis": mirror axis m or null, "street_z": pavement height m,
  "ops": [[floor, kind, x0, x1, sill, head, inferred 0/1], ...]   kinds: window, balcony door, door, shopfront, balcony
  "hidden": [[x0, z0, x1, z1], ...]  areas hidden by trees,
  "source": text } }
```

## Data and licences he would need
- Catastro facade photo service (free, no sign-in); photos must not be published (Catastro licence; only the drawings).
- Catastro INSPIRE buildings (footprints, floors); ICGC LiDAR v3.1 (CC BY 4.0).
- Grounding DINO base (Apache-2.0), OpenCV (Apache-2.0).
