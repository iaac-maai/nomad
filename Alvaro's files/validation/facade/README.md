# Facade: does the drawing match the building?

Checks Alvaro's facade method (`3_facade/`, now Bhavini's) with numbers only: the drawing against a person's reference answer, version by version from the lab book (how the method improved, which changes were rejected), and the facade height against ICGC LiDAR, compared with the 3D city's 5 m + 3 m estimate.

## Structure

```
validation/facade/
├── README.md                  # this page
├── code/facade_check.py        # the check: metrics + figures
├── notebook/01_facade.ipynb    # the check run and read, step by step
├── data/facade_metrics.json    # the numbers (small, committed)
└── figures/                 # the graphs (numbers only)
    ├── 01_score_history.png
    ├── 02_heights_vs_lidar.png
    └── 03_checks_today.png
```

## How to run

From the repo root (the GPU environment has numpy, matplotlib, pandas, scikit-learn, xgboost):

```
.venv-gpu/Scripts/python "Alvaro's files/validation/facade/code/facade_check.py"
```

Then open `notebook/01_facade.ipynb` (kernel: `.venv-gpu`) to see the numbers and graphs with their reading.
Inputs (read only, not changed): `3_facade/output/<ref>/facade.json`, `openings.json`, `score.json` (local, made from Catastro photos: only numbers leave them).

## Results

| Check | Metric | Now | Improvement |
|---|---|---|---|
| Reference answer, Font de Canyelles 78 | checks right | **11 of 12** (miss: width 12,99 vs 14,04 m) | 2 of 11 (A02) → 3 of 11 (A04) → 11 of 11 (A05) → 11 of 12 since A06 (a 12th check added); 3 changes rejected because the score dropped (A13, A16, A21) |
| Facade height vs LiDAR, 11 buildings | MAE | **NOMAD 1,65 m** | 3D city (5 m + 3 m): 2,32 m; Diagonal 413: NOMAD 1,9 m low, 3D city 7,5 m low |

## Sources and licences

Catastro facade photos: **private use only** (nothing from them here but numbers) · ICGC LiDAR v3.1: CC BY 4.0 · Catastro INSPIRE buildings: open, cite the Dirección General del Catastro.

## Limits and next steps

- One reference answer only. Next: boxes marked by a person on 20–30 buildings, then **precision, recall and AP50 per element** for the detector, and mask IoU for SAM 2.
- LiDAR includes the cornice, so NOMAD's top floor is expected a little below it; Laforja 105 (a dropped building) is the largest miss for both.
