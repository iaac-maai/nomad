"""NOMAD - does SAM 2 (Meta, Apache-2.0) make the facade openings more exact? Test on Av. Diagonal 413, 26 Nov 2026.

Method: Grounding DINO's 45 raw boxes for Diagonal 413 (the approved read, before the 3D-model fit:
3_facade/output/approved/9331705DF2893A/lidar/facade.json "items") are given to SAM 2.1 (hiera-large) as box prompts on
the facade photo in metres (3_facade/output/9331705DF2893A/facade_photo_m.jpg: x from the facade's left edge, z up
from the street, m_per_px from the read). SAM 2 traces the object inside each box; its tight outline gives new edges.
Both are compared with the openings you approved (same lidar/ copy, before the 3D fit and the column tidy): for each
DINO box, the approved opening that overlaps it most; edge error = |left| + |right| + |sill| + |head| differences / 4.
Caveat: the approved openings were drawn from these DINO boxes and then cleaned by rules, so they are a reference,
not an independent measurement. The picture is the real check: look at it.

Run (GPU env):  tools/train-venv/Scripts/python.exe 3_facade/code/sam2_test.py
Out: 3_facade/output/9331705DF2893A/sam2_test.json and sam2_test_PRIVATE.png (drawn on the Catastro photo: private use)
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw
from transformers import Sam2Model, Sam2Processor

ROOT = Path(__file__).resolve().parents[2]
REF = sys.argv[1] if len(sys.argv) > 1 else "9331705DF2893A"
KEEP = ROOT / "3_facade/output/approved" / REF
D = ROOT / "3_facade/output" / REF
# the read in measured metres: the approved facade's measured copy (before the 3D fit) if there is one, else the read
APP = KEEP / "lidar" if (KEEP / "lidar").exists() else KEEP
SRC = APP / "facade.json" if "items" in json.load(open(APP / "facade.json", encoding="utf-8")) else D / "facade.json"
MODEL = "facebook/sam2.1-hiera-large"


def to_px(m, sx, sz, h):
    """metres box [x0, z0, x1, z1] -> pixel box [x0, y0, x1, y1] on facade_photo_m.jpg (y down from the top)."""
    x0, z0, x1, z1 = m
    return [x0 / sx, h - z1 / sz, x1 / sx, h - z0 / sz]


def to_m(b, sx, sz, h):
    x0, y0, x1, y1 = b
    return [x0 * sx, (h - y1) * sz, x1 * sx, (h - y0) * sz]


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iz = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iz
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0


def edge_err(a, b):
    return sum(abs(p - q) for p, q in zip(a, b)) / 4


def main():
    f = json.load(open(SRC, encoding="utf-8"))
    ops = json.load(open(APP / "openings.json", encoding="utf-8"))["openings"]
    img = Image.open(D / "facade_photo_m.jpg").convert("RGB")
    sx, sz, h = f["px"]["m_per_px_x"], f["px"]["m_per_px_z"], img.height
    items = f.get("items_raw") or f["items"]            # the detector's own boxes, before the detection rules
    boxes = [to_px(i["m"], sx, sz, h) for i in items]

    dev = "cuda" if torch.cuda.is_available() else "cpu"
    proc = Sam2Processor.from_pretrained(MODEL)
    model = Sam2Model.from_pretrained(MODEL).to(dev).eval()
    inp = proc(images=img, input_boxes=[boxes], return_tensors="pt").to(dev)
    with torch.no_grad():
        out = model(**inp, multimask_output=False)
    masks = proc.post_process_masks(out.pred_masks.cpu(), inp["original_sizes"].cpu())[0][:, 0].numpy()  # n x H x W
    scores = out.iou_scores.cpu().numpy().reshape(-1)

    appr = [[o["x0"], o["sill"], o["x1"], o["head"]] for o in ops]
    rows = []
    over = img.copy()
    dr = ImageDraw.Draw(over, "RGBA")
    for i, (it, b, mk) in enumerate(zip(items, boxes, masks)):
        ys, xs = np.nonzero(mk)
        dm = it["m"]
        if len(xs) < 20:
            sm, fill = None, 0.0
        else:
            sb = [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1]
            sm = [round(v, 2) for v in to_m(sb, sx, sz, h)]
            fill = float(mk[int(b[1]):int(b[3]), int(b[0]):int(b[2])].mean()) if b[3] > b[1] and b[2] > b[0] else 0.0
            dr.bitmap((0, 0), Image.fromarray((mk * 255).astype("uint8")), fill=(0, 200, 255, 90))
            dr.rectangle(sb, outline=(0, 200, 255, 255), width=2)
        dr.rectangle(b, outline=(230, 255, 0, 255), width=1)
        j = max(range(len(appr)), key=lambda k: iou(dm, appr[k]))
        a = appr[j] if iou(dm, appr[j]) > 0.1 else None
        rows.append({"kind": it["kind"], "dino_m": dm, "sam_m": sm, "sam_score": round(float(scores[i]), 3),
                     "mask_fills_box": round(fill, 2), "approved": ops[j]["kind"] if a else None, "approved_m": a,
                     "dino_err_m": round(edge_err(dm, a), 3) if a else None,
                     "sam_err_m": round(edge_err(sm, a), 3) if a and sm else None})
    over.save(D / "sam2_test_PRIVATE.png")

    pair = [r for r in rows if r["dino_err_m"] is not None and r["sam_err_m"] is not None]
    by = {}
    for r in pair:
        by.setdefault(r["kind"], []).append(r)
    summ = {"boxes": len(rows), "matched_to_approved": len(pair),
            "mean_edge_err_cm_dino": round(100 * np.mean([r["dino_err_m"] for r in pair]), 1),
            "mean_edge_err_cm_sam2": round(100 * np.mean([r["sam_err_m"] for r in pair]), 1),
            "sam2_closer": sum(r["sam_err_m"] < r["dino_err_m"] for r in pair),
            "by_kind": {k: {"n": len(v), "dino_cm": round(100 * np.mean([r["dino_err_m"] for r in v]), 1),
                            "sam2_cm": round(100 * np.mean([r["sam_err_m"] for r in v]), 1)} for k, v in by.items()},
            "median_sam_score": round(float(np.median(scores)), 3), "model": MODEL + " (Apache-2.0)"}
    json.dump({"summary": summ, "rows": rows}, open(D / "sam2_test.json", "w", encoding="utf-8"), indent=1,
              default=lambda v: v.item())          # numpy numbers -> plain Python numbers
    print(json.dumps(summ, indent=1, default=lambda v: v.item()))


if __name__ == "__main__":
    main()
