# Plan AI U-Net: does it draw the right rooms?

**Waiting for data.** Checks Bhavini's `7_floor_plans/code/train_plan.py` (9 room classes per pixel, weighted cross-entropy, 5 % of real flats held out).

## Structure

```
validation/plan_unet/
├── README.md                       # this page
├── code/plan_unet_check.py           # the check (prints what it waits for)
├── notebook/01_plan_unet.ipynb       # the check, step by step (template)
└── figures/                        # the graphs, once measured
```

## How to run

```
.venv-gpu/Scripts/python "Alvaro's files/validation/plan_unet/code/plan_unet_check.py"
```

## What it needs and what it will report

- **Needs:** `Bhavini's files/7_floor_plans/output/ai/train_log.csv` (on Bhavini's PC)
- **Metrics:** train vs validation **loss** and **mIoU** per epoch; **IoU per room class**; confusion matrix of rooms
- **Improvement shown as:** the log of each training run: the curves show whether a new run is better

## Results

Not measured yet.

## Limits and next steps

Get the data above, then write the check like `../facade/code/facade_check.py`.
