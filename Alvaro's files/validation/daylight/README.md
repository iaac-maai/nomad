# Daylight model: can it replace a Radiance simulation?

Re-measures Bars's XGBoost daylight model (Exp 4, dropped from the site on 9 Nov) with his features and settings: 5-fold cross-validation against a baseline and a linear model, on 50 runs (v1) and 80 runs (v1 + v2), a learning curve, and an outside check on the 5 real shops simulated in Radiance. Target: mean daylight factor (%).

## Structure

```
validation/daylight/
├── README.md                  # this page
├── code/daylight_check.py      # the check: metrics + figures
├── notebook/01_daylight.ipynb  # the check run and read, step by step
├── data/daylight_metrics.json  # the numbers (small, committed)
└── figures/                 # the graphs (numbers only)
    ├── 01_cv_models.png
    ├── 02_learning_curve.png
    └── 03_predicted_vs_radiance.png
```

## How to run

From the repo root (the GPU environment has numpy, matplotlib, pandas, scikit-learn, xgboost):

```
.venv-gpu/Scripts/python "Alvaro's files/validation/daylight/code/daylight_check.py"
```

Then open `notebook/01_daylight.ipynb` (kernel: `.venv-gpu`) to see the numbers and graphs with their reading.
Inputs (read only, not changed): `Bars's files/5_daylight/output/results.csv` (80 Radiance runs) and `results_shops.csv` (5 real shops), in git.

## Results

| Model | R², 50 runs | R², 80 runs | MAE (DF %), 50 → 80 runs |
|---|---|---|---|
| baseline (mean) | −0,10 ± 0,12 | −0,27 ± 0,26 | 0,84 → 0,91 |
| linear regression | 0,80 ± 0,18 | 0,62 ± 0,25 | 0,29 → 0,42 |
| XGBoost (Bars's settings) | **0,73 ± 0,13** | **0,69 ± 0,15** | 0,38 → **0,35** |

Bars reported R² 0,80 on 10 runs; cross-validated it is 0,73 ± 0,13. On the **5 real shops** the error falls from **0,27** (old model, 50 runs) to **0,18** DF points (80 runs).

## Sources and licences

Radiance / Ladybug-Honeybee runs by Bars (team data) · xgboost: Apache-2.0 · scikit-learn: BSD-3-Clause.

## Limits and next steps

- 80 runs and 5 real shops are few; the spread across folds is large (± 0,15).
- The brightest shop (Rocafort 194) is still under-predicted. Next: more runs where the shops are (deep, narrow, high obstruction).
