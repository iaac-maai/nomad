# Shop shapes: is the assumed shop outline the real one?

**Waiting for data.** Checks Bhavini's `2_building/code/eval_cuts.py` (rules A and B vs the Catastro unit).

## Structure

```
validation/shop_shapes/
├── README.md                       # this page
├── code/shop_shapes_check.py         # the check (prints what it waits for)
├── notebook/01_shop_shapes.ipynb     # the check, step by step (template)
└── figures/                        # the graphs, once measured
```

## How to run

```
.venv-gpu/Scripts/python "Alvaro's files/validation/shop_shapes/code/shop_shapes_check.py"
```

## What it needs and what it will report

- **Needs:** `Bhavini's files/2_building/output/real_shops/cut_accuracy.json` (on Bhavini's PC)
- **Metrics:** **IoU**, share covered, area ratio; baseline = the whole ground floor
- **Improvement shown as:** rule A / rule B vs the baseline

## Results

Not measured yet.

## Limits and next steps

Get the data above, then write the check like `../facade/code/facade_check.py`.
