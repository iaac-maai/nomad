# Photo screen: does it keep the usable facade photos?

**Waiting for data.** Checks `3_facade/code/facade_tools.py screen` (hand thresholds: verticals 25 %, horizontals 15 %, sky 30 %).

## Structure

```
validation/photo_screen/
├── README.md                       # this page
├── code/photo_screen_check.py        # the check (prints what it waits for)
├── notebook/01_photo_screen.ipynb    # the check, step by step (template)
└── figures/                        # the graphs, once measured
```

## How to run

```
.venv-gpu/Scripts/python "Alvaro's files/validation/photo_screen/code/photo_screen_check.py"
```

## What it needs and what it will report

- **Needs:** a person's usable / not usable label for ~50 app buildings (to make; local, Catastro photos are private)
- **Metrics:** **precision, recall, F1**; confusion matrix; the thresholds swept
- **Improvement shown as:** each threshold setting vs the person's labels

## Results

Not measured yet.

## Limits and next steps

Get the data above, then write the check like `../facade/code/facade_check.py`.
