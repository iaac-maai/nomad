"""NOMAD - facade step 2b (2 Dec 2026): SAM 3 marks what stands in front of the wall in each projected view
(trees, buses, vans, cars, people, lamp posts, signs on poles), so the merge (merge_views.py) can leave those pixels out.
Run (tools/sam3-venv): python 3_facade/code/obstruction_masks.py <ref> [merged]   (merged = second pass on the merged image)
In : private/google_streetview_PRIVATE/<ref>/ortho_<view>_PRIVATE.jpg
Out: private/google_streetview_PRIVATE/<ref>/mask_<view>_PRIVATE.png  (255 = something in front of the wall)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
REF = sys.argv[1]
D = ROOT / "private/google_streetview_PRIVATE" / REF
OBSTRUCTIONS = ["tree", "tree branch with leaves", "tree trunk", "bus", "van", "truck", "car", "motorcycle", "person",
                "street lamp", "traffic sign"]
SCORE = 0.30


def main():
    import torch
    from transformers import Sam3Model, Sam3Processor
    src = str(ROOT / "tools/models/sam3")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    proc = Sam3Processor.from_pretrained(src)
    model = Sam3Model.from_pretrained(src, dtype=torch.bfloat16 if dev == "cuda" else torch.float32).to(dev).eval()   # bf16 (3 Dec): fits the 6 GB card, ~8x faster
    files = [D / "merged_PRIVATE.jpg"] if "merged" in sys.argv else sorted(D.glob("ortho_*_PRIVATE.jpg"))
    for f in files:
        im = Image.open(f).convert("RGB")
        mask = np.zeros((im.height, im.width), bool)
        found = {}
        ii = proc(images=im, return_tensors="pt").to(dev)            # encode the picture once, reuse for every word (3 Dec)
        with torch.no_grad():
            ve = model.get_vision_features(pixel_values=ii.pixel_values.to(model.dtype))
        for word in OBSTRUCTIONS:
            ti = proc(text=word, return_tensors="pt").to(dev)
            with torch.no_grad():
                out = model(vision_embeds=ve, input_ids=ti.input_ids, attention_mask=ti.get("attention_mask"))
            res = proc.post_process_instance_segmentation(out, threshold=SCORE, mask_threshold=0.5,
                                                          target_sizes=ii.get("original_sizes").tolist())[0]
            m = (res["masks"].float().cpu().numpy() > 0.5) if len(res["masks"]) else np.zeros((0,) + mask.shape, bool)
            if len(m):
                mask |= m.any(0)
                found[word] = len(m)
        view = f.stem.replace("ortho_", "").replace("_PRIVATE", "")   # "merged" -> mask_merged_PRIVATE.png (second pass)
        Image.fromarray((mask * 255).astype(np.uint8)).save(D / f"mask_{view}_PRIVATE.png")
        print(view, "in front of the wall: %.0f%%" % (100 * mask.mean()), found, flush=True)


if __name__ == "__main__":
    main()
