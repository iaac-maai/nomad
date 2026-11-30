"""NOMAD - score a facade drawing against a person's reference answer (Alvaro, A04).

A reference answer (Alvaro's files/labels/<ref>.json) is what a person marked on the facade: how many floors, how many
window columns, where the symmetry axis is, which openings on each upper floor (left to right), where the balconies are,
and the ground floor's shopfronts and door. This script compares NOMAD's drawing (3_facade/output/<ref>/openings.json)
with it, item by item, and prints a score. These reference answers are also the first examples for training later.

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/score.py" [<ref> ...]
(no ref: every building that has a reference answer)
"""
import json
import sys
from pathlib import Path

import numpy as np

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
LABELS = MINE / "3_facade" / "input" / "labels"
FACADES = MINE / "3_facade" / "output"


def columns(ops, typical):
    """Window columns of the drawing: centres of the upper floors' openings that line up (within 0,6 m)."""
    xs = sorted((o["x0"] + o["x1"]) / 2 for o in ops if o["floor"] in typical and o["kind"] != "balcony")
    cols = []
    for x in xs:
        if cols and x - cols[-1][-1] < 0.6:
            cols[-1].append(x)
        else:
            cols.append([x])
    return [float(np.median(c)) for c in cols]


def score(ref):
    lab = json.load(open(LABELS / f"{ref}.json", encoding="utf-8"))
    o = json.load(open(FACADES / ref / "openings.json", encoding="utf-8"))
    o = o.get("measured", o) | {"openings": o.get("measured", o)["openings"]}   # A14: the drawing as read on the photo
    f = json.load(open(FACADES / ref / "facade.json", encoding="utf-8"))
    ops = o["openings"]
    n = len(o["floor_lines_m"])
    checks = []

    def check(what, want, got):
        checks.append((what, want, got, want == got))

    check("floors above ground", lab["floors_above_ground"], n)
    if "facade_width_m" in lab:                              # A06: within 0,5 m of the width the person measured
        w = o["facade_m"]
        checks.append(("facade width within 0,5 m", lab["facade_width_m"], round(w, 2), abs(w - lab["facade_width_m"]) <= 0.5))
    check("reading reliable (3 % scale check)", True, f.get("scales_agree", True))
    upper = range(1, n)
    cols = columns(ops, upper)
    check("window columns", lab["columns"], len(cols))
    # the axis: between which columns (1-based) the drawing's mirror line falls
    ax = o.get("axis")
    if ax is not None and cols:
        k = sum(1 for c in cols if c < ax)
        got_axis = "between columns %d and %d" % (k, k + 1) if 0 < k < len(cols) else "on column %d" % max(1, k)
    else:
        got_axis = "none"
    check("symmetry axis", lab["axis"].split(" (")[0], got_axis)
    for fl, want in lab["upper"].items():
        row = sorted([x for x in ops if x["floor"] == int(fl) and x["kind"] != "balcony"], key=lambda x: x["x0"])
        check("floor %s openings, left to right" % fl, want, [x["kind"] for x in row])
        bal = [i + 1 for i, x in enumerate(row) if any(b["floor"] == int(fl) and b["kind"] == "balcony"
                                                      and min(b["x1"], x["x1"]) - max(b["x0"], x["x0"]) > 0.3 for b in ops)]
        check("floor %s balconies at columns" % fl, lab["balconies"][fl], bal)
    ground = sorted([x for x in ops if x["floor"] == 0 and x["kind"] != "balcony"], key=lambda x: x["x0"])
    check("ground floor, left to right", lab["ground"], [x["kind"] for x in ground])
    ok = sum(c[3] for c in checks)
    print("%s (%s): %d of %d right" % (lab["address"], ref, ok, len(checks)))
    for what, want, got, good in checks:
        print("  %s %-36s want %s, got %s" % ("OK " if good else "-- ", what, want, got))
    return {"ref": ref, "right": ok, "of": len(checks), "checks": [[w, str(a), str(b), g] for w, a, b, g in checks]}


if __name__ == "__main__":
    refs = sys.argv[1:] or sorted(p.stem for p in LABELS.glob("*.json"))
    out = [score(r) for r in refs]
    json.dump(out, open(FACADES / "score.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
