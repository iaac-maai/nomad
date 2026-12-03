"""NOMAD validation - Shop shapes: is the assumed shop outline the real one?

Waiting for data. Checks Bhavini's `2_building/code/eval_cuts.py` (rules A and B vs the Catastro unit).
Needs: `Bhavini's files/2_building/output/real_shops/cut_accuracy.json` (on Bhavini's PC).
Will report: **IoU**, share covered, area ratio; baseline = the whole ground floor. Improvement: rule A / rule B vs the baseline.

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/validation/shop_shapes/code/shop_shapes_check.py"
"""
import sys

if __name__ == "__main__":
    print("Waiting for data: `Bhavini's files/2_building/output/real_shops/cut_accuracy.json` (on Bhavini's PC)")
    sys.exit(0)
