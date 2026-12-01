# The facade (step 3; Alvaro's handover, 30 Nov 2026)

Alvaro moves to the UX and UI of the NOMAD app (Alvaro's files/app/). **The facade and window detection work is handed over
to Bhavini**, who takes it forward. This README is the handover: what the work is, what it already does, how to run it,
which sources and licences it depends on, what we learned, its limits, and what to do next.

Read in this order: this README (sections 4 and 5 are the short run guide), then the Alvaro Nomad Notebook
(`../lab_book/site/index.html`, entries A01 to A29, built on your own computer: see section 5), then `../docs/NOTES.md`.
This is step 3 (facade) of Alvaro's files; the map of all his tests is `../0_START_HERE.md`.

**This folder has Bhavini's three boxes:** `code/` (the method and its tools), `input/` (the inputs, local only, except
`corrections.json`) and `output/` (every result, local only). Shared with Alvaro's other tests: `../lab_book/` (the
notebook's entries and the script that builds it), `../docs/NOTES.md` (analysis, function index, training plan) and
`../private/` (Catastro photos, never on GitHub).

> **Figures are off GitHub (30 Nov 2026).** The notebook's figures and page (`lab_book/figures/`, `lab_book/site/`) are
> drawings made from Catastro facade photos. They were removed from the branch and are git-ignored: build them on
> your own computer with `lab_book.py figures` and `lab_book.py notebook`. They are still in the history of commit
> `50ddc15` on the branch `alvaro-facade-handover-2026-11-30`; ask the team whether that history needs cleaning.

---

## 1. What this is, in one paragraph

NOMAD checks whether an empty ground-floor shop in Barcelona can become homes. Daylight and ventilation depend on the
building's **facade**: how many floors it has, where its windows, balcony doors, balconies and ground-floor accesses
are, and how big they are. This folder turns a building's **Catastro facade photo** into a **measured, labelled
elevation**: the photo is straightened, measured with the Catastro footprint (width) and ICGC LiDAR (height), the
openings are found by a detector (Grounding DINO) and refined by a segmentation model (SAM 2) where a person has marked
boxes, and architectural rules (horizontal floors, a mirror axis, one size per element, the facade's rhythm) turn the
detections into a clean drawing on NOMAD's 3D model. It is step 3 ("facade") of the NOMAD pipeline and carries on
from Bhavini's facade method (her lab book E43 to E48).

## 2. What we achieved (state on 30 Nov 2026)

### The method

- **One script, `3_facade/code/facade.py` (about 3,960 lines, 78 functions)**, in five steps plus an approval
  checkpoint: straighten, heights (LiDAR), read (detector), analyse (floor types), draw (rules), export (approved
  facades only).
- **Reproducible:** Bhavini's two facades (Av. Diagonal 413 and Pl. Sortidor 4) give her exact numbers on this
  computer (A01), and every later change was checked against them.
- **Measured against a person:** `facade_tools.py score` compares a drawing with a reference answer a person marked. Font de
  Canyelles 78 scores **11 of 12** (the only miss: the facade width, 12,99 m drawn against 14,04 m marked).
- **A person can correct it:** `facade_tools.py marks` reads coloured boxes and lines drawn on any step picture (blue openings,
  red balconies, yellow floor lines, green edges) and writes them as checked facts in `3_facade/input/corrections.json`.
  The method then draws from them (A24, A29).
- **SAM 2 is in the method (A26):** each marked box is refined to the element's own outline before the rules draw the
  elevation. It does not help on the detector's own boxes (A25), because the detector misses elements, which is the
  real weak link.
- **Drawn on NOMAD's 3D model:** the elevation takes its width and height from NOMAD's 3D model and its floors and
  openings, in their proportions, from the photo (A14, A15).
- **Checks before trusting a reading:** same building as the app, photo covers the street front, the two scales
  (Catastro width across, LiDAR height up) agree within 3 %, LiDAR height against the app's estimate, roofline in the
  photo (`screen.py`).

### The buildings

| Cadastral ref | Address | In the app | State |
|---|---|---|---|
| `9331705DF2893A` | Av. Diagonal 413 | empty premises | Reference building. Bhavini approved her drawing (10 Nov); Alvaro's redrawn version (A14 to A26) is **not approved yet**: the app keeps Bhavini's frozen copy. |
| `0006311DF3800E` | Pl. Sortidor 4 | empty premises | Reference building. **On hold** since A28 (levelled photo: floor lines to fix). |
| `1282436DF3818C` | Font de Canyelles 78 | empty premises | Reference answer by Alvaro: **11 of 12**. Width short (left limit not in the photo). |
| `2733307DF3823D` | Àvila 91 | empty premises | Reads well; Alvaro kept it as approved; its street side to confirm. |
| `9331704DF2893A` | Av. Diagonal 415 | 3D city only | Test building (glass office front). The 3 % scale check fails (roof slab read as sky). |
| `9331703DF2893A` | Av. Diagonal 417 | 3D city only | Test building, drawn on its real 12,66 m front after three rounds of corrections. **On hold** since A28. |
| `9331706DF2893A` | Av. Diagonal 411 | 3D city only | Drawn from Alvaro's boxes + SAM 2 (A24, A26). **On hold** since A28 (arches on the levelled photo). |
| `2936521DF3823F` | C/ Pujades 123 | 3D city only | Drawn from Alvaro's marks with the mirror rule (A29); waiting for his check. |
| `2936520DF3823F` | C/ Pujades 125 | 3D city only | **Started, not recorded**: a drawing exists (`lab_book/figures/a30_pujades125_*`) but no notebook entry A30. |
| `9331702DF2893A` | Av. Diagonal 419 | 3D city only | Not started (Alvaro: "not yet"); its front includes a narrow strip. |

Also tried and dropped: Platja d'Aro 6 (photo and Catastro do not agree, A10), Almansa 5, Cinca 51, Laforja 105 (A07,
A08). `screen.py` passed only **3 of 24** app buildings' Catastro photos as usable (A08).

**Nothing has been approved in Alvaro's copy:** `3_facade/output/facades.json` is empty, so the app still shows only
Bhavini's approved Diagonal 413. What the website may show from a facade is still a team decision.

## 3. How the method works

```
Catastro ref (14 characters)
   │
   ▼  facade_tools.py fetch <ref>         (on your computer only, never committed)
   ├─ Catastro INSPIRE Buildings  → footprint, building parts, floors per part
   ├─ ICGC LiDAR v3.1             → 1 m grids of roof and ground heights around the building
   ├─ Catastro facade photo       → private/catastro_facade_photos/<ref>.jpg (+ access date)
   └─ Catastro address (DNPRC)    → which address the ref is (private use only)
   │
   ▼  3_facade/code/facade.py <ref>          (default: straighten, read, analyse)
   1 STRAIGHTEN  lens bend, vertical and horizontal vanishing points, face the facade, level it   → straight.jpg
   2 HEIGHTS     street level and cornice from LiDAR, measured where the facade is
   3 READ        building edges (roofline steps, colour changes, Catastro width), Grounding DINO
                 (window, door, shopfront, balcony, tree), floor lines, SAM 2 on marked boxes     → facade.json
   3b ANALYSE    floor bands compared, floor types, typical floor, vote across floors             → inventory.json
   │
   ▼  person looks at the check pictures, marks errors if needed (facade_tools.py marks → corrections.json)
   │
   ▼  facade.py <ref> draw
   4 DRAW        rules: one size per floor type, mirror axis as a test, rhythm behind trees,
                 balconies under their doors, ground-floor accesses, sills 0,80-0,90 m          → openings.json, elevation.png
   5 EXPORT      approved facades only                                                           → output/facades.json
   │
   ▼  facade.py <ref> approve   (the user's checkpoint: nothing reaches the app before it)
```

The rules are architecture written down, and each one is scoped and tested on every building already read. They
include: floors are horizontal; the ground floor has its own height and all upper floors share one; a facade has a
mirror axis, which is used as a test and not assumed; one size per element type, rebuilt from its surest instance;
pairs are measured as pairs; a door, not its balcony, says where a bay is; behind trees, the facade's grid of columns
and floors fills what is hidden, and those openings are drawn hatched (inferred); a squeezed photo keeps its elements'
proportions while their spacing comes from the Catastro width.

Useful switches when testing a rule: `--no-sam`, `--no-grid`, `--no-a08`, `--no-a09` (see the end of `facade.py`).

## 4. Folder map: what is on GitHub and what is not

Paths are from `Alvaro's files/`.

| Path | What | On GitHub |
|---|---|---|
| `3_facade/README.md` | This handover: run guide, sources, licences, legal notes (appendix) | yes |
| `docs/NOTES.md` | Training plan, the whole team repo step by step, every function (18 Nov) | yes |
| `3_facade/code/facade.py` | The method (steps 1 to 5 + approve) | yes |
| `3_facade/code/facade_tools.py` | Everything around it: `fetch`, `marks`, `overlay`, `score`, `batch`, `screen`, `parse-test` | yes |
| `3_facade/input/corrections.json` | What a person checked by hand: `corrections` (per building) and `reference_answers` (Font de Canyelles 78) | yes |
| `3_facade/code/sam2_test.ipynb` | The SAM 2 test (A25), saved without outputs | yes |
| `3_facade/code/requirements_gpu.txt` | The GPU environment | yes |
| `3_facade/input/` | Catastro buildings, raw zip, addresses (DNPRC), LiDAR grids | **no** (size, licence) |
| `3_facade/output/` | Per-building results, check pictures, history, batch runs, sheets, SAM 2 pictures | **no** (made from the photos) |
| `private/` | Catastro facade photos, raw marks | **no, never** (private use only) |
| `lab_book/experiments.json` | The notebook's entries A01 to A29 | yes |
| `lab_book/lab_book.py` | Builds the figures, the page, comparison sheets and the pipeline diagram | yes |
| `lab_book/figures/`, `lab_book/site/` | Figures and the notebook page | **no** (made from the photos) |

The A03 parsing test (OneFormer, rejected) is kept for the record as `facade_tools.py parse-test`.
The `.gitignore` at the repo root keeps the private and large folders out; check `git status` before every commit.

The first four test buildings, each tied to the NOMAD app and Catastro by its cadastral reference: `9331705DF2893A`
Av. Diagonal 413 (Bhavini's E47), `0006311DF3800E` Pl. Sortidor 4, `1282436DF3818C` Font de Canyelles 78 (has reference
answers: 11 of 12 right), `2733307DF3823D` Àvila 91.

## 5. Set up and run

**Hardware used:** Windows 11, NVIDIA RTX 5080 (Blackwell, needs a CUDA 12.8+ build of PyTorch). About 2 minutes per
building. A CPU works for straightening and drawing but is slow for the detector and SAM 2.

```
py install 3.12
C:\...\pythoncore-3.12-64\python.exe -m venv .venv-gpu            # python.org Python 3.12, NOT Anaconda (c10.dll error)
.venv-gpu\Scripts\python -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.venv-gpu\Scripts\python -m pip install -r "Alvaro's files/3_facade/code/requirements_gpu.txt"
.venv-gpu\Scripts\python -m pip install torchvision ipykernel      # needed by SAM 2 and the notebook (not in the file yet)
```

**Keep `transformers` at 4.x** (4.57.6). With 5.x Grounding DINO returns one wide box per bay instead of the door, and
Diagonal 413 draws 2 balcony doors per floor instead of 5 (A01). The models download from Hugging Face on first use:
`IDEA-Research/grounding-dino-base` and `facebook/sam2.1-hiera-large`.

Run everything **from the repo root**:

```
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" fetch <ref>         # inputs, on this PC only
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade.py" <ref>                     # straighten, read, analyse
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" marks <ref> <picture> "who, date, what"   # optional
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade.py" <ref> draw                # the elevation
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" score               # every building with a reference answer
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" overlay <ref>       # drawing over the photo (private)
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade.py" <ref> approve             # only after the team agrees
.venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" figures
.venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" notebook
```

Each script prints its own list of commands when run with none.

Before any change, save a copy of `3_facade/output/` (e.g. into `output/history/<name>/`) and compare after it with
`lab_book.py compare`: the reference buildings must not move unless the change is meant to move them.

## 6. Sources and licences

These are our reading of the terms, not legal advice. Details and quotes: the appendix at the end of this file, the team's
`docs/LICENCES.md` and `Bhavini's files/docs/licences.md`.

| Source | What we use it for | Licence / terms | What it allows us |
|---|---|---|---|
| Catastro **facade photo** (OVCFotoFachada, Sede Electrónica del Catastro) | The photo the facade is read from | Sede legal notice + download licence: **private use only**; the original may not be published untransformed (clauses 5, 8); transformed information may be used publicly (clause 6) citing "Dirección General del Catastro" and the access date (clause 12) | Keep photos and check pictures on your computer only. A measured drawing may be shown with the credit. Before NOMAD is public, ask the Catastro in writing (the licence is from 2011 and does not name the photo service). |
| Catastro **Consulta_DNPRC** (address of a ref) | Which address a cadastral ref is | Sede legal notice: **private use only** | Never publish its results (`input/catastro/address/` stays local). |
| Catastro **INSPIRE Buildings** (08900 Barcelona) | Footprint, building parts, floors per part, the facade width | Open INSPIRE data, cite the Dirección General del Catastro | Free use with credit. |
| **ICGC Territorial LiDAR** v3.1 (2021 to 2023) | Street level, cornice, facade height, sloping streets | CC BY 4.0 | Free use with credit to the Institut Cartogràfic i Geològic de Catalunya. |
| **Grounding DINO** base (IDEA-Research) | Finds windows, doors, shopfronts, balconies, trees from words | Apache-2.0 | Free use, keep the licence notice. |
| **SAM 2.1** hiera-large (Meta) | Exact outline inside a marked box | Apache-2.0 | Free use, keep the licence notice. |
| **OneFormer** Swin-L ADE20K (SHI-Labs) | A03 test only (roofline, nature mask); rejected | MIT | Not used in the method. |
| Hugging Face `transformers`, PyTorch, OpenCV, NumPy, SciPy, Matplotlib, laspy | Libraries | Apache-2.0 / BSD-style | Free use. |
| **Mapillary** street photos | Allowed as a second photo, not used yet | CC BY-SA 4.0 (credit the photographer and Mapillary; share-alike) | A drawing built from one is published under CC BY-SA 4.0 too. Needs a free API token. |
| Our own **site photos** | Allowed as a second photo, not used yet | Ours, but people and number plates (GDPR) | Keep private like the Catastro photos; show only the drawing. |
| **Google Street View / Google Earth** | **Not used at all** (decided 22 and 28 Nov) | Google terms forbid screenshots, stitching and creating data from the imagery, private use included | Do not download, screenshot, trace or look at them to settle a facade. Only the app's outbound "open in Street View" link is fine. |
| Public facade datasets (CMP, eTRIMS, ECP, ZAHA, ...) | Candidates for training | Each has its own licence, often research only | Check one by one before using any. |

Credit line for any facade shown: *"Facade measured by NOMAD from a photo of the Dirección General del Catastro
(accessed <date>); heights from ICGC LiDAR (CC BY 4.0); openings found with Grounding DINO (Apache-2.0)."*

## 7. What we learned

**About the photo (the weakest link)**
- Catastro photos are taken close to the building: wide fronts on narrow streets are often not fully in the frame,
  and only 3 of 24 app buildings passed the usability screen (A02, A08).
- A photo-scale agreement can be a coincidence: Diagonal 417 was first read on its party wall, which fitted the photo
  within 9 cm (A19). The Catastro's own parts and the building's proportions against Catastro and LiDAR (A10) are checks
  the photo cannot fake.
- Any change to the picture, even a few pixels, changes what the detector reads; levelling the photos (A28) meant
  rechecking three buildings.

**About the detector and models**
- The result depends on library versions (`transformers` 4.x vs 5.x, A01): pin them.
- Finding the elements is the weak link, not drawing them. SAM 2 refines a good prompt but cannot find what the
  detector missed (it finds about half the elements on ornate fronts, A25).
- A person's rough box + SAM 2 gives exact shapes (confidence 0,88, outline filling 91 % of the box, A25); with marked
  boxes SAM 2 measures what the rules had to guess (A26).
- A pretrained parsing model (OneFormer) sees sky, building and trees well but its windows were worse than the method's
  own; Alvaro rejected it (A03).

**About rules**
- The method works when its rules follow how an architect reads a facade: horizontal floors, a mirror axis,
  repetition, one size per element, the surest instance deciding for the others (A09, A11).
- Every rule must be scoped and tried on every building already read: several first versions improved one building
  and spoiled another (A05, A13, A16).
- A door's box takes in its stone surround and open shutters; a balcony shows shifted sideways because it is not on the
  facade plane, so the door says where the bay is (A16, A17).
- A width a person checks, written down with its source, is better than a precise-looking guess at 37 px per metre (A17).
- When the photo does not show the whole building, a mirror line and one marked side are enough (A29).

**About process**
- A person's reference answer turns "looks right" into a score item by item (A04).
- Moving files or changing code is safe only with a before/after comparison of every building (A12).
- Listing which rule acted on which building is the quickest way to see a rule stays where it belongs (A18).

## 8. Pros and cons of the current approach

| Pros | Cons |
|---|---|
| No training needed: pretrained models + written rules give clean, explainable drawings | Many hand-written rules (78 functions in one 3,960-line file): hard to maintain, and each new facade style tends to need new rules |
| Every number is traceable to a photo, a LiDAR grid or a person's check | Depends on one photo per building, often too close, tilted or cut |
| Reference buildings + `facade_tools.py score` give a regression test | Only one building has a full reference answer (Font de Canyelles 78); "approved" drawings are few |
| A person can correct it quickly with coloured marks | Corrections are per building and do not yet teach the detector anything |
| Scales checked against two independent sources (Catastro width, LiDAR height) | The 3 % check fails on some fronts (Diagonal 415) and the width is short where a limit is out of the photo |
| Licence-safe by design: photos never leave the computer | The photo licence (private use only) blocks training a shareable model on Catastro photos without written permission |
| Pinned, reproducible GPU environment | Windows-specific paths in places, a large GPU recommended, `transformers` pinned to 4.x |

## 9. Limitations and open issues

- **Figures in the git history:** they are off the branch now, but commit `50ddc15` still holds them (see the top).
- **On hold since A28:** Sortidor 4 (floor lines), Diagonal 417 (big floor-1 window) and Diagonal 411 (arches) must be
  fixed on their levelled photos; their entries in `3_facade/input/corrections.json` carry a `level: hold` entry.
- **Approvals:** Diagonal 413's new drawing needs re-approval (the app keeps Bhavini's 10 Nov copy); nothing approved in
  this copy; what the site may show is a team decision.
- **Unrecorded work:** Pujades 125 (`2936520DF3823F`) has a drawing but no notebook entry A30; Pujades 123 waits for a
  check.
- **Roofline:** thin white bands under a roof slab are read as sky (Diagonal 415); a fix would touch every building.
- **Font de Canyelles 78:** the left limit is not in the photo, so the width is 12,99 m against 14,04 m.
- **Floor heights from LiDAR peaks** (balconies, canopies seen by airborne LiDAR, A15) are measured but not used yet.
- **Requirements:** `torchvision` and `ipykernel` are needed (SAM 2, the notebook) but not yet in `requirements_gpu.txt`.
- **No second photo source yet:** Mapillary needs an API token; site photos need a visit.
- **Not integrated in the app:** `facades.json` is local; the website reads only Bhavini's approved export.

## 10. Where to take it next

In the order we would do it:

1. **Ask the team about the git history** (the figures), then fix the three buildings on hold and record Pujades 125 as A30.
2. **More reference answers:** mark 10 to 20 more app buildings with `facade_tools.py marks` (each gives
   corrections and a reference answer) and score every change with `facade_tools.py score`. These are also the first labelled examples for training.
3. **SAM 2 on the detector's boxes** for buildings nobody marked, once the detector finds the elements (A26 next step).
4. **A second photo** where the Catastro photo is not enough: Mapillary (CC BY-SA 4.0, needs a token) or a site photo.
5. **Check floor lines against LiDAR floor peaks** (A15).
6. **Training (see `NOTES.md`, part 1):** about 100 to 300 Barcelona facades labelled per pixel (wall,
   window, door, balcony, shop, cornice, sky, nature), pre-labelled by today's method and corrected by a person;
   fine-tune a pretrained model (e.g. OneFormer, MIT) rather than train from zero; keep the reference buildings out of
   training; measure openings found and missed, the roofline error in metres and the rhythm behind nature. **Before
   that, settle the licences:** a model trained on Catastro photos must stay on the computer until the team (and ideally
   the Catastro, in writing) agrees; public facade datasets each need their licence checked.
7. **Hand the result to the app** once the team decides what may be shown: approved facades only, with the credit line.

## 11. Rules for working in this folder

- Catastro photos, check pictures (`*_PRIVATE.jpg`), DNPRC addresses, the notebook's figures and anything made from
  the photos stay on your computer. Never in a commit, the site or a chat.
- No Google imagery, ever (section 6).
- Every change: compare all buildings before and after; Diagonal 413 and Sortidor 4 only move when the change is meant
  to move them; Font de Canyelles 78 keeps its score.
- After every experiment: an entry in `lab_book/experiments.json`, then `lab_book.py figures` and `lab_book.py notebook`.
- Every AI-assisted change: a row in the team's `docs/AI_LOG.md`.
- Push through a branch and a pull request with the team template (What / Why / How tested / licence checked); nothing
  goes to `main` directly.
- Nothing from a facade reaches the app before its drawing is approved (`facade.py <ref> approve`).
- **Keep the folder small:** one file per topic. A new tool is a new command in `facade_tools.py` or `lab_book.py`,
  a new note is a section in `docs/NOTES.md`, a new checked fact goes in `input/corrections.json`. No new files for those.

## 12. Where to read more

- `../lab_book/site/index.html` (build it first): the Alvaro Nomad Notebook (A01 to A29), every question, result, lesson
  and decision.
- `../lab_book/figures/facade_pipeline.png` (`lab_book.py diagram`): the pipeline in one diagram (sources, functions, files).
- `../docs/NOTES.md`: how we test and would train; the whole team repository and every function, as of 18 Nov.
- The appendix below: photo sources and the decisions on each.
- `Bhavini's files/docs/facade_workflow.md`, `handoff_bars_facade.md` and her lab book E43 to E48: where the method
  came from.

---

## Appendix: Facade photos: what NOMAD may use, and how (Alvaro's decisions, 22 Nov 2026)

What the app shows is always NOMAD's own reconstruction (sizes, positions, kinds of openings), never a photo from the
Catastro or any map service. These notes are our reading of the terms, not legal advice.

### Decisions

| Source | Decision | Why |
|---|---|---|
| Catastro facade photos | Used, on this computer only (`private/catastro_facade_photos/`, git-ignored). Only the transformed result goes to the app, citing "Dirección General del Catastro" and the access date. | Catastro download licence (licdescargaES.pdf): clauses 5 and 8, the original may not be published untransformed; clause 6, transformed information may be used publicly; clause 12, cite the DGC and the date. Recorded in `Bhavini's files/docs/licences.md`. |
| Google Street View | **Not used at all** (Alvaro, 22 Nov 2026): not downloaded, not screenshotted, not processed, not looked at to settle a facade. | See the Google terms below. |
| Mapillary street photos | Allowed as a second photo when the Catastro one is not enough. | CC BY-SA 4.0: credit the photographer and Mapillary; share-alike: a facade reconstruction built from a Mapillary photo is published under CC BY-SA 4.0 too. Needs a free API token that Alvaro creates. |
| Our own site photos | Allowed as a second photo. | Ours. They show people and number plates, so under the GDPR they stay private like the Catastro photos; only the reconstruction is shown. |
| A person's check | Allowed, written in `3_facade/input/corrections.json` with its source. | A fact a person knows or checks (e.g. "the narrow strip belongs to Diagonal 419") is not a copy of anyone's image. |

### Open point

Before NOMAD becomes a public product, ask the Catastro for written confirmation that publishing measurements derived
from its facade photos is allowed (the download licence is dated 2011 and does not name the photo service). Alvaro: later.

### Google terms read on 22 Nov 2026

- Google Maps Platform Terms of Service (https://cloud.google.com/maps-platform/terms), section 3.2.3:
  - (a) No Scraping: "Customer will not export, extract, or otherwise scrape Google Maps Content for use outside the
    Services", including "(ii) bulk download ... Street View images".
  - (c) No Creating Content From Google Maps Content: "Customer will not create content based on Google Maps Content",
    for example "(v) construct an index of tree locations within a city from Street View imagery" and "(vii) use Google
    Maps Content to improve machine learning and artificial intelligence models, including to train, test, validate or
    fine-tune the models".
- Google Maps Additional Terms of Service (https://www.google.com/help/terms_maps/, last modified 27 Jan 2026),
  section 2: no "copy the content" (2.2), no "mass download or create bulk feeds" (2.3), no "create a new product or
  service based on Google Maps" (2.1).
- Google's geo-guidelines (permissions page) cover showing screenshots and embeds with attribution, not deriving data.

### Checked again on 28 Nov 2026 (Pujades 123: could Google Earth / Street View images, kept private, be stitched?)

No. Read on 28 Nov 2026: Google Maps End User Additional Terms (last modified 27 Jan 2026), Google Earth End User
Additional Terms (https://maps.google.com/help/terms_maps-earth/, last modified 4 Jun 2025), and the geo-guidelines
(https://about.google/brand-resource-center/products-and-services/geo-guidelines/):
- Street View: "You may not screenshot Street View imagery ... for any purpose"; "Merging or stitching together multiple
  Street View images" is not allowed; "Creating data from Street View images, such as digitizing or tracing information
  from the imagery" is not allowed, for academic, nonprofit and commercial projects alike.
- Google Earth: research use is allowed, and exporting "a handful of static images" with attribution, non-commercially;
  but its output may not be used "to reconstruct 3D models or create similar content".
- Private use is no exception in these terms; Google "can't tell you if your use ... would be fair use".
Decision kept: no Google imagery. Use Mapillary (CC BY-SA 4.0) or our own site photos instead.

The NOMAD app's outbound "Open this location in Google Street View" link (it shows no Google image) is unaffected.
