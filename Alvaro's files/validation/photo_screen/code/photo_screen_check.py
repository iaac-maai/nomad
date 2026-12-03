"""NOMAD validation - Photo screen: does it keep the usable facade photos?

Waiting for data. Checks `3_facade/code/facade_tools.py screen` (hand thresholds: verticals 25 %, horizontals 15 %, sky 30 %).
Needs: a person's usable / not usable label for ~50 app buildings (to make; local, Catastro photos are private).
Will report: **precision, recall, F1**; confusion matrix; the thresholds swept. Improvement: each threshold setting vs the person's labels.

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/validation/photo_screen/code/photo_screen_check.py"
"""
import sys

if __name__ == "__main__":
    print("Waiting for data: a person's usable / not usable label for ~50 app buildings (to make; local, Catastro photos are private)")
    sys.exit(0)
