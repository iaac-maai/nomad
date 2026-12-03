# Shop category: candidate, risky, not allowed: right?

**Waiting for data.** Checks NOMAD's zone answer (candidate / risky / zoning doesn't allow).

## Structure

```
validation/shop_category/
├── README.md                       # this page
├── code/shop_category_check.py       # the check (prints what it waits for)
├── notebook/01_shop_category.ipynb   # the check, step by step (template)
└── figures/                        # the graphs, once measured
```

## How to run

```
.venv-gpu/Scripts/python "Alvaro's files/validation/shop_category/code/shop_category_check.py"
```

## What it needs and what it will report

- **Needs:** real change-of-use cases with their outcome (to collect; none yet)
- **Metrics:** confusion matrix; **recall of 'not allowed'**; macro F1
- **Improvement shown as:** each rule change vs the same cases

## Results

Not measured yet.

## Limits and next steps

Get the data above, then write the check like `../facade/code/facade_check.py`.
