"""NOMAD - do the detection rules (facade.py detection_rules, R1-R5) bring the raw read closer to the approved facade?
Measured in the City in 3D frame (as sam2_model_check.py), 26 Nov 2026.

Input: a building's read (3_facade/output/<ref>/facade.json: items_raw if the read already ran with the rules, else
items = the raw read) and its approved facade if there is one (3_facade/output/approved/<ref>/).
For each version (raw, with rules): openings found, matched to an approved opening, mean edge error (cm), openings that
stay inside one floor of the model, and openings left unmatched on either side.
Run (.venv):  .venv/Scripts/python 3_facade/code/rules_check.py [ref]
Out: 3_facade/output/<ref>/rules_check.json (+ rules_check_PRIVATE.png when an approved facade exists)
"""
import copy
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

sys.argv = sys.argv[:2]
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "3_facade/code"))
import facade as F                                    # noqa: E402
from sam2_model_check import model_z, iou, err, in_floor   # noqa: E402

REF = F.REF
D = ROOT / "3_facade/output" / REF
KEEP = ROOT / "3_facade/output/approved" / REF


def main():
    src = KEEP / "lidar/facade.json" if (KEEP / "lidar/facade.json").exists() else D / "facade.json"
    f = json.load(open(src, encoding="utf-8"))
    raw = copy.deepcopy(f.get("items_raw") or f["items"])
    lines = f["floor_lines_m"]
    ruled = F.detection_rules(copy.deepcopy(raw), lines, f["roof_m"])
    up0 = f["floor_rule"]["upper_m"]
    z, L1, H1 = model_z(lines, up0, f["floors"])
    has_appr = (KEEP / "openings.json").exists()
    appr = []
    if has_appr:
        now = json.load(open(KEEP / "openings.json", encoding="utf-8"))
        appr = [([o["x0"], o["sill"], o["x1"], o["head"]], o["kind"]) for o in now["openings"]]

    def score(items):
        boxes = [([i["m"][0], z(i["m"][1]), i["m"][2], z(i["m"][3])], i["kind"]) for i in items if not i.get("inferred")]
        res = {"openings": len(boxes), "inside_one_model_floor": sum(in_floor(b, L1, H1) for b, _ in boxes)}
        if appr:
            used, errs, kinds = set(), [], 0
            for b, k in boxes:
                j = max(range(len(appr)), key=lambda q: iou(b, appr[q][0]))
                if iou(b, appr[j][0]) > 0.1:
                    used.add(j); errs.append(err(b, appr[j][0])); kinds += (k == appr[j][1])
            res.update(matched=len(errs), edge_err_cm=round(100 * sum(errs) / max(1, len(errs)), 1),
                       same_kind_as_approved=kinds, approved_not_found=len(appr) - len(used), approved=len(appr))
        return res, boxes

    a, ba = score(raw)
    b, bb = score(ruled)
    rules = {}
    for i in ruled:
        for r in i.get("rules", []):
            rules[r] = rules.get(r, 0) + 1
    out = {"ref": REF, "frame": "City in 3D %.2f x %.2f m, floor lines %s" % (f["facade_m"], H1, L1),
           "raw": a, "with_rules": b, "rule_uses": rules}
    json.dump(out, open(D / "rules_check.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps(out, indent=1))

    fig, axs = plt.subplots(1, 2, figsize=(12, 8), dpi=140)
    for ax, boxes, title in ((axs[0], ba, "raw read (Grounding DINO)"), (axs[1], bb, "with detection rules R1-R5")):
        W = f["facade_m"]
        ax.add_patch(Rectangle((0, 0), W, H1, fc="#F2F2EF", ec="#111211", lw=1.2))
        for y in L1[1:]:
            ax.plot([0, W], [y, y], color="#9A9A95", lw=0.6)
        for bx, _ in appr:
            ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc="#111211", alpha=0.18, ec="none"))
        for bx, k in boxes:
            c = {"balcony": "#C4473A", "balcony door": "#6E9BC6", "window": "#2C5D8F"}.get(k, "#3F8F5A")
            ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc="none", ec=c, lw=1.1))
            if not in_floor(bx, L1, H1):
                ax.plot((bx[0] + bx[2]) / 2, bx[3] + 0.3, marker="v", color="#C4473A", ms=5)
        ax.set_xlim(-1, W + 1); ax.set_ylim(-1, H1 + 1); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(title, fontsize=9, loc="left")
    fig.suptitle(f"{REF} in the City in 3D frame · grey = approved · red = balcony · light blue = balcony door · blue = window · "
                 "green = shop/door · ▼ crosses a floor line", fontsize=8, x=0.02, ha="left")
    fig.savefig(D / "rules_check_PRIVATE.png", bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
