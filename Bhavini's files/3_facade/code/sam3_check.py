"""NOMAD - is SAM 3 a better finder than Grounding DINO? (E57, 2 Dec 2026)
Same frame and same score as rules_check.py: each read is put in the City in 3D frame and matched to the approved
openings (3_facade/output/approved/<ref>/openings.json).

Reads compared:  DINO  = the read before SAM 3 (approved/<ref>/lidar/facade.json if any, else <dino> given)
                 SAM 3 = the current read (3_facade/output/<ref>/facade.json, made with `facade.py <ref> read sam3`)
each raw and with the detection rules R1-R5.
Run (train-venv):  python 3_facade/code/sam3_check.py <ref> [dino_facade.json]
Out: 3_facade/output/<ref>/sam3_check.json + sam3_check_PRIVATE.png
"""
import copy
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

DINO_ARG = sys.argv[2] if len(sys.argv) > 2 else None
sys.argv = sys.argv[:2]
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "3_facade/code"))
import facade as F                                    # noqa: E402
from sam2_model_check import model_z, iou, err, in_floor   # noqa: E402

REF = F.REF
D = ROOT / "3_facade/output" / REF
KEEP = ROOT / "3_facade/output/approved" / REF


def load(p):
    f = json.load(open(p, encoding="utf-8"))
    raw = copy.deepcopy(f.get("items_raw") or f["items"])
    return f, raw, F.detection_rules(copy.deepcopy(raw), f["floor_lines_m"], f["roof_m"])


def main():
    dino_p = Path(DINO_ARG) if DINO_ARG else KEEP / "lidar/facade.json"
    fd, d_raw, d_rul = load(dino_p)
    fs, s_raw, s_rul = load(D / "facade.json")
    assert "sam3" in fs.get("detector", ""), "the current read is not a SAM 3 read"
    appr = []
    if (KEEP / "openings.json").exists():
        appr = [([o["x0"], o["sill"], o["x1"], o["head"]], o["kind"])
                for o in json.load(open(KEEP / "openings.json", encoding="utf-8"))["openings"]]

    def score(f, items):
        z, L1, H1 = model_z(f["floor_lines_m"], f["floor_rule"]["upper_m"], f["floors"])
        boxes = [([i["m"][0], z(i["m"][1]), i["m"][2], z(i["m"][3])], i["kind"]) for i in items if not i.get("inferred")]
        res = {"openings": len(boxes), "inside_one_model_floor": sum(in_floor(b, L1, H1) for b, _ in boxes)}
        if appr:
            used, errs, kinds = set(), [], 0
            for b, k in boxes:
                j = max(range(len(appr)), key=lambda q: iou(b, appr[q][0]))
                if iou(b, appr[j][0]) > 0.1:
                    used.add(j); errs.append(err(b, appr[j][0])); kinds += (k == appr[j][1])
            res.update(matched=len(errs), edge_err_cm=round(100 * sum(errs) / max(1, len(errs)), 1),
                       same_kind_as_approved=kinds, approved_not_found=len(appr) - len(used),
                       extra=len(boxes) - len(errs), approved=len(appr))
        return res, boxes, (L1, H1, f["facade_m"])

    runs = [("DINO raw", fd, d_raw), ("DINO + rules", fd, d_rul), ("SAM 3 raw", fs, s_raw), ("SAM 3 + rules", fs, s_rul)]
    out = {"ref": REF, "dino_read": str(dino_p.relative_to(ROOT)), "sam3_read": fs.get("detector")}
    fig, axs = plt.subplots(1, 4, figsize=(20, 8), dpi=130)
    for ax, (name, f, items) in zip(axs, runs):
        res, boxes, (L1, H1, W) = score(f, items)
        out[name] = res
        ax.add_patch(Rectangle((0, 0), W, H1, fc="#F2F2EF", ec="#111211", lw=1.2))
        for y in L1[1:]:
            ax.plot([0, W], [y, y], color="#9A9A95", lw=0.6)
        for bx, _ in appr:
            ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc="#111211", alpha=0.18, ec="none"))
        for bx, k in boxes:
            c = {"balcony": "#C4473A", "balcony door": "#6E9BC6", "window": "#2C5D8F"}.get(k, "#3F8F5A")
            ax.add_patch(Rectangle((bx[0], bx[1]), bx[2] - bx[0], bx[3] - bx[1], fc="none", ec=c, lw=1.1))
        ax.set_xlim(-1, W + 1); ax.set_ylim(-1, H1 + 1); ax.set_aspect("equal"); ax.axis("off")
        t = "%s: %d found" % (name, res["openings"])
        if appr:
            t += ", %d/%d approved matched, %.0f cm off, %d extra" % (res["matched"], res["approved"] - 0, res["edge_err_cm"], res["extra"])
        ax.set_title(t, fontsize=8, loc="left")
    fig.suptitle(f"{REF} · grey = approved · red balcony · light blue balcony door · blue window · green shop/door",
                 fontsize=8, x=0.02, ha="left")
    fig.savefig(D / "sam3_check_PRIVATE.png", bbox_inches="tight", facecolor="white")
    json.dump(out, open(D / "sam3_check.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
