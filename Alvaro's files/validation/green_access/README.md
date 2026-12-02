# Green space access: does NOMAD's walking time match the Ajuntament's?

Checks Alvaro's green space access test (`8_report_and_city/green_space_access/`): NOMAD's walk along real streets against the Ajuntament's 2019 walking bands to the same green spaces, and how the grades A–D moved from version 1 to version 2.

## Structure

```
validation/green_access/
├── README.md                  # this page
├── code/green_access_check.py  # the check: metrics + figures
├── notebook/01_green_access.ipynb # the check run and read, step by step
├── data/green_access_metrics.json # the numbers (small, committed)
└── figures/                 # the graphs (numbers only)
    ├── 01_confusion_vs_official.png
    └── 02_grades_v1_v2.png
```

## How to run

From the repo root (the GPU environment has numpy, matplotlib, pandas, scikit-learn, xgboost):

```
.venv-gpu/Scripts/python "Alvaro's files/validation/green_access/code/green_access_check.py"
```

Then open `notebook/01_green_access.ipynb` (kernel: `.venv-gpu`) to see the numbers and graphs with their reading.
Inputs (read only, not changed): `8_report_and_city/green_space_access/output/summary.json` (local; rebuilt by `green_access.py network`).

## Results

| Check | Metric | Result |
|---|---|---|
| NOMAD band vs Ajuntament 2019 band, 6,108 premises | agreement | **79 %** same band, **99,8 %** within one band |
| Where they differ | confusion matrix | NOMAD is mostly one band faster (743 official 5–10 min read as ≤ 5): streets find shorter ways than the official isochrones |
| Version 1 → 2 | grades A–D | A 3,665 → 4,094, D 289 → 130; 943 premises moved; 40 without a grade now have one |

## Sources and licences

Open Data BCN (green spaces, 2019 bands): CC BY 4.0 · OpenStreetMap: ODbL.

## Limits and next steps

- The official bands are from 2019; new parks since then count only in NOMAD.
- Next: the same check for bike times when an official source exists.
