"""NOMAD - SAM 2 with the detection rules (user, 26 Nov 2026: "use the same rules and make sam work accordingly").

Four ways of reading the same facade, all scored the same way as rules_check.py (City in 3D frame, vs the approved
facade): edge error, right kind, inside one model floor, approved openings not found.
  A  raw          Grounding DINO's boxes
  B  rules        A + detection rules R1-R5                                   (E51)
  C  sam + rules  SAM 2's traced outlines instead of DINO's boxes, then R1-R5
  D  rules + sam  R1-R5 first (they decide kind, sill and head from the floors), then SAM 2 only sets the sides
                  (left and right edges), where it sees the real jambs; a SAM side is used only when SAM is sure
                  (score >= 0,85) and it moves the side less than 0,40 m (else it followed a tree or a neighbour)
Needs sam2_test.py run first for the building (sam2_test.json, rows in the same order as the read's boxes).
Run (.venv):  .venv/Scripts/python 3_facade/code/sam_rules_check.py <ref>
Out: 3_facade/output/<ref>/sam_rules_check.json + sam_rules_check_PRIVATE.png (drawn from a Catastro photo: private)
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
import facade as F                                           # noqa: E402
from sam2_model_check import model_z, iou, err, in_floor     # noqa: E402

REF = F.REF
D = ROOT / "3_facade/output" / REF
KEEP = ROOT / "3_facade/output/approved" / REF
SURE, MOVE = 0.85, 0.40


def sam_sides(items, sam):
    """Way D: keep each opening's kind, sill and head from the rules; take SAM 2's left/right edges when sure."""
    used = 0
    for it in items:
        s = sam.get(id_key(it))
        if not s or it["kind"] == "balcony" or s["score"] < SURE:
            continue
        x0, x1 = s["m"][0], s["m"][2]
        if abs(x0 - it["m"][0]) <= MOVE and abs(x1 - it["m"][2]) <= MOVE:
            it["m"][0], it["m"][2] = round(x0, 2), round(x1, 2)
            it.setdefault("rules", []).append("SAM sides"); used += 1
    return used


def id_key(it):
    return it["_i"]


def main():
    src = KEEP / "lidar/facade.json" if (KEEP / "lidar/facade.json").exists() else D / "facade.json"
    f = json.load(open(src, encoding="utf-8"))
    raw = copy.deepcopy(f.get("items_raw") or f["items"])
    rows = json.load(open(D / "sam2_test.json", encoding="utf-8"))["rows"]
    assert len(rows) == len(raw), "sam2_test.json does not match this read: run sam2_test.py again"
    for i, it in enumerate(raw):
        it["_i"] = i
    sam = {i: {"m": r["sam_m"], "score": r["sam_score"]} for i, r in enumerate(rows) if r["sam_m"]}
    lines, roof = f["floor_lines_m"], f["roof_m"]

    A = copy.deepcopy(raw)
    B = F.detection_rules(copy.deepcopy(raw), lines, roof)
    c_in = copy.deepcopy(raw)
    for it in c_in:
        if it["_i"] in sam:
            it["m"] = list(sam[it["_i"]]["m"])
    C = F.detection_rules(c_in, lines, roof)
    Dw = F.detection_rules(copy.deepcopy(raw), lines, roof)
    n_sides = sam_sides(Dw, sam)

    z, L1, H1 = model_z(lines, f["floor_rule"]["upper_m"], f["floors"])
    now = json.load(open(KEEP / "openings.json", encoding="utf-8"))
    appr = [([o["x0"], o["sill"], o["x1"], o["head"]], o["kind"]) for o in now["openings"]]

    def score(items):
        boxes = [([i["m"][0], z(i["m"][1]), i["m"][2], z(i["m"][3])], i["kind"]) for i in items if not i.get("inferred")]
        used, errs, kinds = set(), [], 0
        for b, k in boxes:
            j = max(range(len(appr)), key=lambda q: iou(b, appr[q][0]))
            if iou(b, appr[j][0]) > 0.1:
                used.add(j); errs.append(err(b, appr[j][0])); kinds += (k == appr[j][1])
        return {"openings": len(boxes), "edge_err_cm": round(100 * sum(errs) / max(1, len(errs)), 1),
                "same_kind": kinds, "inside_one_floor": sum(in_floor(b, L1, H1) for b, _ in boxes),
                "approved_not_found": len(appr) - len(used)}, boxes

    ways = {"A raw": A, "B rules": B, "C sam + rules": C, "D rules + sam sides": Dw}
    res, drawn = {}, {}
    for k, v in ways.items():
        res[k], drawn[k] = score(v)
    out = {"ref": REF, "approved_openings": len(appr), "sam_sides_used": n_sides, "ways": res}
    json.dump(out, open(D / "sam_rules_check.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps(out, indent=1))

    fig, axs = plt.subplots(1, 4, figsize=(20, 7), dpi=120)
    for ax, (k, boxes) in zip(axs, drawn.items()):
        W = f["facade_m"]
        ax.add_patch(Rectangle((0, 0), W, H1, fc="#F2F2EF", ec="#111211", lw=1.2))
        for y in L1[1:]:
            ax.plot([0, W], [y, y], color="#9A9A95", lw=0.6)
        for bx, _ in appr:
            ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc="#111211", alpha=0.18, ec="none"))
        for bx, kd in boxes:
            c = {"balcony": "#C4473A", "balcony door": "#6E9BC6", "window": "#2C5D8F"}.get(kd, "#3F8F5A")
            ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc="none", ec=c, lw=1.0))
            if not in_floor(bx, L1, H1):
                ax.plot((bx[0] + bx[2]) / 2, bx[3] + 0.3, marker="v", color="#C4473A", ms=4)
        r = res[k]
        ax.set_title(f"{k}\nedge {r['edge_err_cm']} cm · right kind {r['same_kind']} · in floor {r['inside_one_floor']}/{r['openings']}",
                     fontsize=8, loc="left")
        ax.set_xlim(-1, W + 1); ax.set_ylim(-1, H1 + 1); ax.set_aspect("equal"); ax.axis("off")
    fig.suptitle(f"{REF} · City in 3D frame · grey = approved · red balcony · light blue balcony door · blue window · green shop/door",
                 fontsize=9, x=0.01, ha="left")
    fig.savefig(D / "sam_rules_check_PRIVATE.png", bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
