# Alvaro's files — start here

What I work on: **the facade** (step 3). It turns a Catastro facade photo into a measured elevation: floors, windows,
balcony doors, balconies, ground floor accesses and their sizes. I carry on from Bhavini's facade method (her lab book
E47–E48), and my experiments are A01 onwards in my notebook (the Alvaro Nomad Notebook).

The folders follow the team layout (`Bhavini's files/docs/TEAM_FOLDER_GUIDE.md`): each step has `input/`, `code/`
and `output/`, and each script finds its folders from its own place, so it runs from the repo root.

| Folder | What is in it |
|---|---|
| `3_facade/code/` | `facade.py` (straighten, read, measure, draw, export), `inputs.py` (Catastro photo, building outline, LiDAR heights), `score.py` (compares the drawing with the reference answers), `overlay.py` (the drawing over the photo), `run_batch.py` and `screen.py` (many buildings at once), `parse_test.py` (the facade-parsing model test, A03) |
| `3_facade/input/labels/` | The reference answers I checked by hand, one per building (in git) |
| `3_facade/input/catastro/` | Catastro INSPIRE buildings (`buildings.json.gz`) and the raw zip: not in git |
| `3_facade/input/lidar/` | ICGC LiDAR height grids per building: not in git |
| `3_facade/output/` | One folder per building (`<ref>/`: straightened photo, `facade.json`, `openings.json`, `elevation.png`, check pictures), `facades.json` (approved facades only), `score.json`; `history/` (earlier results kept for comparisons), `runs/` (batch runs), `sheets/` (sheets with photos): not in git |
| `private/catastro_facade_photos/` | The Catastro facade photos: **private use only**, never on GitHub, the site or a commit |
| `lab_book/` | The Alvaro Nomad Notebook: `experiments.json`, `figures/`, the page in `site/`, and its scripts in `code/` |
| `docs/` | `NOMAD_ANALYSIS.md` (the whole repo, step by step), `NOMAD_FUNCTIONS.md` (every function), `facade_training_plan.md` |
| `tools/` | `requirements_gpu.txt` (the GPU environment; transformers must stay 4.x) |

The four test buildings, each tied to the NOMAD app and Catastro by its cadastral reference:

| Reference | Address | Notes |
|---|---|---|
| `9331705DF2893A` | Av. Diagonal 413 | The first one (Bhavini's E47) |
| `0006311DF3800E` | Pl. Sortidor 4 | |
| `1282436DF3818C` | Font de Canyelles 78 | Has reference answers: 11 of 12 right |
| `2733307DF3823D` | Àvila 91 | |

Not on GitHub (too big, private or made from the photos): `3_facade/input/catastro/`, `3_facade/input/lidar/`,
`3_facade/output/` and `private/`. Run `inputs.py <ref>` on your own computer to get them again: Catastro (photo,
private use only; buildings) and ICGC LiDAR (CC BY 4.0). The GPU environment `.venv-gpu` is not in git either.

How to run my work (from the repo root, in this order):

```
.venv-gpu/Scripts/python -m pip install -r "Alvaro's files/tools/requirements_gpu.txt"
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/inputs.py" <ref>
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade.py" <ref>
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade.py" <ref> draw
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/score.py"
.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/overlay.py" <ref>
.venv-gpu/Scripts/python "Alvaro's files/lab_book/code/make_figures.py"
.venv-gpu/Scripts/python "Alvaro's files/lab_book/code/build_notebook.py"
```

`facade.py` writes `3_facade/output/facades.json` only. What the website may show from a facade is still a team
decision, so nothing goes into `app/data/` yet.
