"""NOMAD facade library - SAM 3 step (tools/sam3-venv). For every straightened view of a building:
  1. what hides the building (trees, trunks, vehicles, people, poles): % of the building box  -> used to choose the photo
  2. what SAM 3 finds by itself (window, door, balcony, shop window): boxes in metres          -> the "automatic" baseline
Run: tools/sam3-venv/Scripts/python 3_facade/code/facade_library_sam3.py <ref> [<ref> ...]
In : private/google_streetview_PRIVATE/<ref>/lib/ortho_*_PRIVATE.jpg (+ orthos.json), mergeA/wide_merged_PRIVATE.jpg
Out: lib/sam3.json, lib/mask_<tag>_PRIVATE.png
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
GSV = ROOT / "private/google_streetview_PRIVATE"
OBST = {"tree": ["tree", "tree trunk", "tree branch", "palm tree"],
        "vehicle": ["bus", "van", "truck", "car"], "other": ["person", "street lamp", "traffic sign", "scaffolding"]}
OPEN = {"window": "window", "door": "door", "balcony": "balcony", "shopfront": "shop window"}
SCORE = 0.30


def main():
    import torch
    from transformers import Sam3Model, Sam3Processor
    src = str(ROOT / "tools/models/sam3")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    proc = Sam3Processor.from_pretrained(src)
    model = Sam3Model.from_pretrained(src, dtype=torch.bfloat16 if dev == "cuda" else torch.float32).to(dev).eval()   # bf16: half the memory (6 GB card)

    cache = {}

    def find(im, word, thr=SCORE):
        """One image encoding per picture, reused for every word (SAM 3 get_vision_features): ~15x faster."""
        key = id(im)
        if key not in cache:
            cache.clear()
            ii = proc(images=im, return_tensors="pt").to(dev)
            with torch.no_grad():
                cache[key] = (model.get_vision_features(pixel_values=ii.pixel_values.to(model.dtype)), ii.get("original_sizes").tolist())
        ve, sizes = cache[key]
        ti = proc(text=word, return_tensors="pt").to(dev)
        with torch.no_grad():
            out = model(vision_embeds=ve, input_ids=ti.input_ids, attention_mask=ti.get("attention_mask"))
        res = proc.post_process_instance_segmentation(out, threshold=thr, mask_threshold=0.5, target_sizes=sizes)[0]
        m = (res["masks"].float().cpu().numpy() > 0.5) if len(res["masks"]) else np.zeros((0, im.height, im.width), bool)
        sc = res["scores"].float().cpu().numpy().tolist() if len(res["masks"]) else []
        return m, sc

    for ref in sys.argv[1:]:
        lib = GSV / ref / "lib"
        O = json.load(open(lib / "orthos.json"))
        res_out = {"views": {}}
        jobs = [(r["tag"], lib / f"ortho_{r['tag']}_PRIVATE.jpg", r["res_m"], r["margin_m"], r["facade_m"], r["height_m"]) for r in O["rendered"]]
        for nm in ("mergeA", "mergeW"):
            mj = GSV / ref / nm / "merged.json"
            if mj.exists():
                M = json.load(open(mj))
                jobs.append((nm, GSV / ref / nm / "merged_PRIVATE.jpg", M["res_m"], M["margin_m"], M["facade_m"], M["height_m"]))
        model_h = 4.5 + 3.0 * (O["floors"] - 1)
        for tag, f, res, mg, W, H in jobs:
            im = Image.open(f).convert("RGB")
            h, w = im.height, im.width
            x0, x1 = int(mg / res), min(w, int((mg + W) / res))
            y0, y1 = max(0, int((H - model_h) / res)), h                    # the model box (rows: top = H)
            box = np.zeros((h, w), bool); box[y0:y1, x0:x1] = True
            a_ = np.asarray(im); seen = ~((a_ >= 244).all(-1) | (a_ <= 6).all(-1))      # white = not covered, black = failed tiles
            mask = np.zeros((h, w), bool); parts = {}
            for grp, words in OBST.items():
                g = np.zeros((h, w), bool)
                for wd in words:
                    m, _ = find(im, wd)
                    if len(m):
                        g |= m.any(0)
                parts[grp] = round(100 * float((g & box).sum()) / box.sum(), 1)
                mask |= g
            unseen = round(100 * float((~seen & box).sum()) / box.sum(), 1)
            Image.fromarray((mask * 255).astype(np.uint8)).save(lib / f"mask_{tag}_PRIVATE.png")
            ops = []
            for kind, wd in OPEN.items():
                m, sc = find(im, wd, 0.35)
                for mm, s in zip(m, sc):
                    ys, xs = np.nonzero(mm)
                    if len(xs) < 30:
                        continue
                    ops.append({"kind": kind, "score": round(s, 2),
                                "x0": round(xs.min() * res - mg, 2), "x1": round(xs.max() * res - mg, 2),
                                "z0": round(H - ys.max() * res, 2), "z1": round(H - ys.min() * res, 2)})
            res_out["views"][tag] = {"obstructed_pct": round(min(100, 100 * float((mask & box).sum()) / box.sum() + unseen), 1),
                                     "tree_pct": parts["tree"], "vehicle_pct": parts["vehicle"], "other_pct": parts["other"],
                                     "not_covered_pct": unseen, "sam3_openings": ops}
            print(ref, tag, res_out["views"][tag]["obstructed_pct"], "% hidden;", len(ops), "openings found by SAM 3")
        json.dump(res_out, open(lib / "sam3.json", "w"), indent=1)


if __name__ == "__main__":
    main()
