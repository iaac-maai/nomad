# Plan reader: does NOMAD read a floor plan's outline right?

Reads Bhavini's grading of the plan reader (`2_building/code/eval_read_plan.py`; results in `nomad/06_Results/plan_reading/`) and shows how it improved: with the scale given, and across every wall reader tried, including a model fine-tuned on real scans.

## Structure

```
validation/plan_reader/
├── README.md                  # this page
├── code/plan_reader_check.py   # the check: metrics + figures
├── notebook/01_plan_reader.ipynb # the check run and read, step by step
├── data/plan_reader_metrics.json # the numbers (small, committed)
└── figures/                 # the graphs (numbers only)
    ├── 01_scale.png
    └── 02_readers.png
```

## How to run

From the repo root (the GPU environment has numpy, matplotlib, pandas, scikit-learn, xgboost):

```
.venv-gpu/Scripts/python "Alvaro's files/validation/plan_reader/code/plan_reader_check.py"
```

Then open `notebook/01_plan_reader.ipynb` (kernel: `.venv-gpu`) to see the numbers and graphs with their reading.
Inputs (read only, not changed): `nomad/06_Results/plan_reading/eval_summary.json` and `compare/*.json` (in git).

## Results

| Check | Metric | Result |
|---|---|---|
| 180 test plans | median outline IoU | scale estimated **0,23** → scale given **0,93** (78 % of plans above 0,8) |
| 60 messy plans | median IoU | 0,88–0,93 for every reader |
| 398 CubiCasa5K scans | median IoU | 0,61–0,71; best: dark pixels 0,71; **fine-tuned model 0,62 vs 0,69 before**: fine-tuning did not help |

## Sources and licences

CubiCasa5K: CC BY-NC-SA 4.0 · floorplan-to-3d: MIT · MitUNet: MIT code, weights CC BY-NC.

## Limits and next steps

- Scans are the hard case; the fine-tuned model needs more or better scans before it is kept.
- Next: IoU per room class and an IoU histogram per plan set (needs the per-plan `eval.csv`, on Bhavini's PC).
