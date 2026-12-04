"""NOMAD - E50 again, in the City in 3D frame (user, 26 Nov 2026: "it should also be taking reference from the 3d model").

The SAM 2 test (sam2_test.py) compared boxes in the photo's measured metres. Here every box - Grounding DINO's and SAM 2's -
is moved to the City in 3D model exactly as fit_model() moved the approved facade (width = the Catastro street front,
heights mapped floor by floor from the measured floor lines to 5 m ground + 3 m per upper floor), and checked against:
  1. the approved facade as it is now (fitted to the model + one column grid): mean edge error per opening;
  2. the model itself, with no human reference: does the opening stay inside its own floor of the model
     (sill >= floor line - 0,10 m and head <= next floor line + 0,10 m)? An opening that crosses a floor line is wrong
     whatever drew it;
  3. the model's columns: distance from the opening's centre to the nearest column line of the approved grid.
Run (.venv):  .venv/Scripts/python 3_facade/code/sam2_model_check.py   (after sam2_test.py)
Out: 3_facade/output/9331705DF2893A/sam2_model_check.json + sam2_model_check_PRIVATE.png (traced from a Catastro photo)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[2]
REF = "9331705DF2893A"
KEEP = ROOT / "3_facade/output/approved" / REF
D = ROOT / "3_facade/output" / REF
TOL = 0.10


def model_z(L0, up0, n):
    """fit_model's mapping: measured height -> model height, floor by floor."""
    top0 = L0[-1] + up0
    L1 = [0.0] + [5.0 + 3.0 * k for k in range(n - 1)]
    H1 = 5.0 + 3.0 * (n - 1)
    k0, k1 = L0 + [top0], L1 + [H1]

    def z(v):
        if v >= top0:
            return H1
        if v <= 0:
            return 0.0
        k = max(i for i in range(len(k0) - 1) if k0[i] <= v)
        return k1[k] + (v - k0[k]) * (k1[k + 1] - k1[k]) / (k0[k + 1] - k0[k])
    return z, L1, H1


def to_model(b, z):
    return [b[0], z(b[1]), b[2], z(b[3])]


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iz = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ix * iz
    return ix * iz / u if u > 0 else 0


def err(a, b):
    return sum(abs(p - q) for p, q in zip(a, b)) / 4


def in_floor(b, L1, H1):
    """True when the box sits inside one floor of the model (balconies may stand 0,15 m below their floor line)."""
    lines = L1 + [H1]
    k = max(i for i in range(len(L1)) if L1[i] <= (b[1] + b[3]) / 2)
    return b[1] >= lines[k] - TOL - 0.15 and b[3] <= lines[k + 1] + TOL


def main():
    meas = json.load(open(KEEP / "lidar/openings.json", encoding="utf-8"))
    fmeas = json.load(open(KEEP / "lidar/facade.json", encoding="utf-8"))
    now = json.load(open(KEEP / "openings.json", encoding="utf-8"))
    fnow = json.load(open(KEEP / "facade.json", encoding="utf-8"))
    rows = json.load(open(D / "sam2_test.json", encoding="utf-8"))["rows"]
    z, L1, H1 = model_z(meas["floor_lines_m"], fmeas["floor_rule"]["upper_m"], meas["floors"])
    appr = [[o["x0"], o["sill"], o["x1"], o["head"]] for o in now["openings"]]
    cols = fnow.get("columns_m") or now.get("columns_m") or []

    out = []
    for r in rows:
        if not r["sam_m"]:
            continue
        dm, sm = to_model(r["dino_m"], z), to_model(r["sam_m"], z)
        j = max(range(len(appr)), key=lambda k: iou(dm, appr[k]))
        a = appr[j] if iou(dm, appr[j]) > 0.1 else None
        cdist = (lambda b: min(abs((b[0] + b[2]) / 2 - c) for c in cols) if cols else None)
        out.append({"kind": r["kind"], "dino": [round(v, 2) for v in dm], "sam": [round(v, 2) for v in sm],
                    "approved": a, "dino_err": err(dm, a) if a else None, "sam_err": err(sm, a) if a else None,
                    "dino_in_floor": in_floor(dm, L1, H1), "sam_in_floor": in_floor(sm, L1, H1),
                    "dino_col": cdist(dm), "sam_col": cdist(sm)})
    pair = [o for o in out if o["dino_err"] is not None]
    mean = lambda v: round(100 * sum(v) / len(v), 1)
    summ = {"frame": "City in 3D: %.2f x %.2f m, floor lines %s" % (fnow["facade_m"], H1, L1),
            "boxes": len(out), "matched": len(pair),
            "edge_err_cm_vs_approved_model": {"dino": mean([o["dino_err"] for o in pair]), "sam2": mean([o["sam_err"] for o in pair])},
            "sam2_closer": sum(o["sam_err"] < o["dino_err"] for o in pair),
            "inside_one_model_floor": {"dino": sum(o["dino_in_floor"] for o in out), "sam2": sum(o["sam_in_floor"] for o in out), "of": len(out)},
            "centre_to_column_cm": {"dino": mean([o["dino_col"] for o in out if o["dino_col"] is not None]),
                                    "sam2": mean([o["sam_col"] for o in out if o["sam_col"] is not None])} if cols else None,
            "columns_m": cols}
    json.dump({"summary": summ, "rows": out}, open(D / "sam2_model_check.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps(summ, indent=1))

    # drawing on the model's elevation: approved (ink fill), DINO (yellow-green), SAM 2 (blue)
    fig, ax = plt.subplots(figsize=(7, 8), dpi=150)
    W = fnow["facade_m"]
    ax.add_patch(Rectangle((0, 0), W, H1, fc="#F2F2EF", ec="#111211", lw=1.2))
    for y in L1[1:]:
        ax.plot([0, W], [y, y], color="#9A9A95", lw=0.6)
    for c in cols:
        ax.plot([c, c], [0, H1], color="#C9CBC6", lw=0.6, ls=(0, (3, 3)))
    for a in appr:
        ax.add_patch(Rectangle((a[0], a[1]), a[2] - a[0], a[3] - a[1], fc="#111211", alpha=0.18, ec="none"))
    for o in out:
        d, s = o["dino"], o["sam"]
        ax.add_patch(Rectangle((d[0], d[1]), d[2] - d[0], d[3] - d[1], fc="none", ec="#B5C800", lw=1.0))
        ax.add_patch(Rectangle((s[0], s[1]), s[2] - s[0], s[3] - s[1], fc="none", ec="#2C7FD0", lw=1.0, ls=(0, (2, 1))))
        if not o["sam_in_floor"]:
            ax.plot((s[0] + s[2]) / 2, s[3] + 0.3, marker="v", color="#C4473A", ms=5)
    for y in L1 + [H1]:
        ax.text(W + 0.3, y, f"+{y:g}", fontsize=6, va="center", color="#555")
    ax.set_xlim(-1, W + 2.5); ax.set_ylim(-1.5, H1 + 1.5); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Diagonal 413 in the City in 3D frame\ngrey = approved · green = Grounding DINO · blue dashed = SAM 2 · red = crosses a floor line",
                 fontsize=7.5, loc="left")
    fig.savefig(D / "sam2_model_check_PRIVATE.png", bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
