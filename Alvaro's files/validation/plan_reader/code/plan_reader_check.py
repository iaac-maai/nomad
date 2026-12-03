"""NOMAD validation - the plan reader (Bhavini's 2_building/code/read_plan.py, graded by eval_read_plan.py).

Reads the grading results already in the repo (nomad/06_Results/plan_reading/, read only) and shows how the reader
improved: scale estimated vs scale given, and every wall reader tried (floorplan-to-3d, MitUNet, dark pixels, and the
model fine-tuned on real scans) on the two test sets (60 messy plans, 398 CubiCasa5K scans).
Metric: outline IoU (overlap / union, 1 = perfect): the median and the share of plans above 0,8; area error.

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/validation/plan_reader/code/plan_reader_check.py"
Out: validation/plan_reader/data/plan_reader_metrics.json, validation/plan_reader/figures/*.png
"""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
SRC = ROOT / "nomad" / "06_Results" / "plan_reading"
DATA, FIG = HERE / "data", HERE / "figures"
READERS = {"dark": "dark pixels only (baseline)", "f3d_only": "floorplan-to-3d model only", "f3d": "floorplan-to-3d + dark pixels",
           "mitunet": "MitUNet + dark pixels", "scans_only": "fine-tuned on scans, model only", "scans": "fine-tuned on scans + dark pixels"}
SETS = {"test_plans_messy": "60 messy plans", "test_plans_cubicasa": "398 CubiCasa5K scans"}


def metrics():
    s = json.load(open(SRC / "eval_summary.json", encoding="utf-8"))
    rows = []
    for st in SETS:
        for r in READERS:
            p = SRC / "compare" / f"{st}__{r}.json"
            if p.exists():
                g = json.load(open(p, encoding="utf-8"))["scale given"]
                rows.append({"set": st, "reader": r, "plans": g["plans"], "median_iou": g["median_iou"],
                             "iou_over_0.8": g["iou_over_0.8"], "median_area_error": g["median_area_error"]})
    out = {"scale": {k: {x: v[x] for x in ("plans", "median_iou", "iou_over_0.8", "median_area_error")} for k, v in s.items()},
           "readers": rows, "source": "nomad/06_Results/plan_reading (Bhavini's eval_read_plan.py)"}
    DATA.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(DATA / "plan_reader_metrics.json", "w", encoding="utf-8"), indent=1)
    return out


def figures(m):
    FIG.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ks = ["scale estimated", "scale given"]
    ax.bar([0, 1], [m["scale"][k]["median_iou"] for k in ks], color=["#a0aec0", "#2b6cb0"], width=.5, label="median IoU")
    ax.plot([0, 1], [m["scale"][k]["iou_over_0.8"] for k in ks], "o--", color="#dd6b20", label="share with IoU > 0,8")
    ax.set_xticks([0, 1], ["scale estimated\nfrom the drawing", "scale given\n(façade length typed)"]); ax.set_ylim(0, 1)
    ax.set_title("Plan reader, 180 test plans: giving the scale"); ax.legend(fontsize=8); ax.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "01_scale.png", dpi=130); plt.close(fig)
    fig, axs = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
    for ax, st in zip(axs, SETS):
        rows = [r for r in m["readers"] if r["set"] == st]
        col = ["#38a169" if r["reader"].startswith("scans") else "#a0aec0" if r["reader"] == "dark" else "#2b6cb0" for r in rows]
        ax.barh([READERS[r["reader"]] for r in rows], [r["median_iou"] for r in rows], color=col)
        for i, r in enumerate(rows):
            ax.text(r["median_iou"] + .01, i, f"{r['median_iou']:.2f}  (>0,8: {100 * r['iou_over_0.8']:.0f} %)", va="center", fontsize=8)
        ax.set_xlim(0, 1.15); ax.set_title(SETS[st]); ax.set_xlabel("median outline IoU (scale given)")
    fig.suptitle("Wall readers compared (green = fine-tuned on real scans, grey = baseline)")
    fig.tight_layout(); fig.savefig(FIG / "02_readers.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    m = metrics(); figures(m)
    best = max((r for r in m["readers"] if r["set"] == "test_plans_cubicasa"), key=lambda r: r["median_iou"])
    print(f"scale given: IoU {m['scale']['scale given']['median_iou']} (estimated {m['scale']['scale estimated']['median_iou']}); "
          f"best on scans: {best['reader']} {best['median_iou']}")
