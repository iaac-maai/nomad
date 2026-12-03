"""NOMAD validation - Plan AI U-Net: does it draw the right rooms?

Waiting for data. Checks Bhavini's `7_floor_plans/code/train_plan.py` (9 room classes per pixel, weighted cross-entropy, 5 % of real flats held out).
Needs: `Bhavini's files/7_floor_plans/output/ai/train_log.csv` (on Bhavini's PC).
Will report: train vs validation **loss** and **mIoU** per epoch; **IoU per room class**; confusion matrix of rooms. Improvement: the log of each training run: the curves show whether a new run is better.

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/validation/plan_unet/code/plan_unet_check.py"
"""
import sys

if __name__ == "__main__":
    print("Waiting for data: `Bhavini's files/7_floor_plans/output/ai/train_log.csv` (on Bhavini's PC)")
    sys.exit(0)
