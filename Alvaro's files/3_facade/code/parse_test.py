"""NOMAD - A03 test: a pretrained facade PARSING model on our three buildings (Alvaro, 12 Nov 2026).

What is tested, in plain words
  Today's method asks a detector (Grounding DINO) "where are the windows?" and finds the top of the building by
  looking for white sky. A PARSING model instead names EVERY pixel of the photo: sky, wall, window, door, tree...
  We take one such model as it comes (no training) and ask three questions on each straightened photo:
    1. ROOFLINE: where does the building end and the sky begin?  (Font de Canyelles failed here: its sky is blue)
    2. NATURE:   which part of the facade is hidden behind trees and plants?
    3. RHYTHM:   from the windows it can see, can we rebuild the facade's grid of columns and floors, and say what is
                 most likely behind the trees (a window where the column and the floor say there should be one)?
  Each answer is compared with what today's method found (facade.json), and drawn in one picture per building.

Model: OneFormer, Swin-L, trained on ADE20K (SHI-Labs; code and weights MIT), run with Hugging Face transformers.
It knows 150 kinds of things; we group the ones that matter on a facade (GROUPS below).

Run from the repo root (GPU environment):
  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/parse_test.py"
Out per building, in Alvaro's files/3_facade/output/<ref>/ (git-ignored):
  parse_labels.png   the label map only (our own drawing, no photo pixels)
  parse_PRIVATE.jpg  the label map over the photo (private: Catastro photo)
  parse.json         the numbers
and a summary: Alvaro's files/3_facade/output/parse_test.json
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
FACADES = MINE / "3_facade" / "output"
MODEL = "shi-labs/oneformer_ade20k_swin_large"
BUILDINGS = {"9331705DF2893A": "Av. Diagonal 413", "0006311DF3800E": "Pl. Sortidor 4", "1282436DF3818C": "Font de Canyelles 78"}

# The ADE20K names we use, grouped as an architect reads a facade (anything else = "other")
GROUPS = {
    "sky": ["sky"],
    "facade": ["wall", "building", "house", "skyscraper", "column", "pillar"],
    "window": ["windowpane", "window"],
    "door": ["door", "screen door"],
    "balcony": ["railing", "bannister", "balustrade", "balcony"],
    "shop": ["awning", "signboard", "shop", "poster", "blind"],
    "nature": ["tree", "plant", "palm", "flower", "grass"],
}
COLOUR = {"sky": (235, 206, 135), "facade": (200, 200, 200), "window": (143, 93, 44), "door": (43, 138, 201),
          "balcony": (58, 71, 196), "shop": (90, 160, 60), "nature": (40, 140, 40), "other": (60, 60, 60), "outside": (255, 255, 255)}   # BGR


def load():
    from transformers import OneFormerForUniversalSegmentation, OneFormerProcessor
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    proc = OneFormerProcessor.from_pretrained(MODEL)
    model = OneFormerForUniversalSegmentation.from_pretrained(MODEL).to(dev).eval()
    group_of = {}                                           # ADE20K class id -> our group
    for i, name in model.config.id2label.items():
        words = [w.strip() for w in name.replace(";", ",").split(",")]   # ADE20K writes e.g. "window " (with a space)
        group_of[int(i)] = next((g for g, keys in GROUPS.items() if any(w in keys for w in words)), "other")
    return dev, proc, model, group_of


def parse(img_bgr, dev, proc, model):
    """The label of every pixel (ADE20K class id), at the picture's own size."""
    pil = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    inp = proc(images=pil, task_inputs=["semantic"], return_tensors="pt").to(dev)
    with torch.no_grad():
        out = model(**inp)
    return proc.post_process_semantic_segmentation(out, target_sizes=[pil.size[::-1]])[0].cpu().numpy()


def facade_box(ref, img):
    """The facade as today's method measured it, in the straightened photo's pixels: left, right, top, base."""
    f = json.load(open(FACADES / ref / "facade.json", encoding="utf-8"))
    crop_h = cv2.imread(str(FACADES / ref / "facade_crop.jpg")).shape[0]
    y0c = img.shape[0] - crop_h                             # the reading crop started this many rows down
    px = f["px"]
    return f, px["left"], px["right"], y0c + px["top"], y0c + px["base"]


def roofline(groups, left, right):
    """For each column across the facade: the first row (from the top) where the facade starts after the sky.
    The roofline is their median: the top of the front wall as the model sees it."""
    tops = []
    for x in range(left, right, 2):
        col = groups[:, x]
        is_facade = np.isin(col, ["facade", "window", "door", "balcony", "shop"])
        run = np.convolve(is_facade.astype(int), np.ones(15, int), "valid")      # 15 px of facade in a row, not a speck
        if run.max() >= 15:
            tops.append(int(np.argmax(run >= 15)))
    return int(np.median(tops)) if tops else None


def blobs(mask, min_px):
    """Separate pieces of one label (each window, each door): their boxes [x0, y0, x1, y1]."""
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    return [[int(s[0]), int(s[1]), int(s[0] + s[2]), int(s[1] + s[3])] for s in stats[1:] if s[4] >= min_px]


def rhythm(wins, nature, left, right, top, base):
    """The facade's grid from the windows the model sees: columns = window centres that line up across floors,
    rows = window centres that line up along a floor. A grid cell with no window seen, but covered by nature, and in a
    column AND a row that both have windows elsewhere, is a window PREDICTED from the rhythm (hidden by a tree)."""
    def groups_of(values, gap):
        out = []
        for v in sorted(values):
            if out and v - out[-1][-1] < gap:
                out[-1].append(v)
            else:
                out.append([v])
        return [float(np.median(g)) for g in out if len(g) >= 2]
    if len(wins) < 4:
        return {"columns": [], "rows": [], "seen": len(wins), "predicted": []}
    w_med = float(np.median([b[2] - b[0] for b in wins])); h_med = float(np.median([b[3] - b[1] for b in wins]))
    cols = groups_of([(b[0] + b[2]) / 2 for b in wins], 0.6 * w_med)
    rows = groups_of([(b[1] + b[3]) / 2 for b in wins], 0.6 * h_med)
    predicted = []
    for cx in cols:
        for cy in rows:
            seen = any(b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in wins)
            if seen:
                continue
            x0, x1 = int(cx - w_med / 2), int(cx + w_med / 2); y0, y1 = int(cy - h_med / 2), int(cy + h_med / 2)
            cell = nature[max(0, y0):y1, max(0, x0):x1]
            if cell.size and cell.mean() > 0.4:             # mostly behind leaves: the rhythm says a window is there
                predicted.append([x0, y0, x1, y1])
    return {"columns": [round(c) for c in cols], "rows": [round(r) for r in rows], "seen": len(wins),
            "window_size_px": [round(w_med), round(h_med)], "predicted": predicted}


def draw(img, groups, box, roof, top, wins, rh, out_private, out_labels):
    left, right, base = box
    lab = np.zeros_like(img)
    for g, c in COLOUR.items():
        lab[groups == g] = c
    over = cv2.addWeighted(img, 0.45, lab, 0.55, 0)
    for pic in (over, lab):
        cv2.rectangle(pic, (left, top), (right, base), (255, 0, 255), 2)               # today's facade box
        if roof is not None:
            cv2.line(pic, (left, roof), (right, roof), (0, 255, 255), 3)               # the model's roofline
        for b in wins:
            cv2.rectangle(pic, (b[0], b[1]), (b[2], b[3]), (255, 255, 255), 2)
        for b in rh["predicted"]:
            cv2.rectangle(pic, (b[0], b[1]), (b[2], b[3]), (0, 0, 255), 3)             # predicted behind nature
    cv2.imwrite(str(out_private), over, [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(str(out_labels), lab)


def main():
    dev, proc, model, group_of = load()
    summary = {}
    for ref, name in BUILDINGS.items():
        d = FACADES / ref
        img = cv2.imread(str(d / "straight.jpg"))
        f, left, right, top, base = facade_box(ref, img)
        pad = int(0.15 * (right - left))                     # a margin round the facade: the model sees its edges
        x0, x1 = max(0, left - pad), min(img.shape[1], right + pad)
        sub = img[:, x0:x1]
        ids = parse(sub, dev, proc, model)
        table = np.array([group_of.get(i, "other") for i in range(max(group_of) + 1)], dtype="U10")   # id -> group name
        groups = table[ids.astype(int)]                      # (np.vectorize cut the names to the first one's length)
        seen = cv2.imread(str(d / "straight_mask.png"), cv2.IMREAD_GRAYSCALE)[:, x0:x1] > 0
        groups[~seen] = "outside"                            # not in the photo (the model called the background grass)
        L, R = left - x0, right - x0
        face = groups[top:base, L:R]
        share = {g: round(float((face == g).mean()), 3) for g in COLOUR}
        roof = roofline(groups, L, R)
        nature = groups == "nature"
        model_wins = [b for b in blobs((groups == "window") | (groups == "door"), 150)
                      if L <= (b[0] + b[2]) / 2 <= R and top - 20 <= (b[1] + b[3]) / 2 <= base]
        # The parsing model labels a street facade as one "building" (ADE20K windows are mostly indoor), so the windows
        # come from today's detector (Grounding DINO, in facade.json), moved into this picture's pixels; the parsing
        # model gives what the detector cannot: the roofline and the nature mask.
        y0c = top - f["px"]["top"]
        cl = f["px"]["crop_left"] - x0
        boxes = [[int(i["box"][0] + cl), int(i["box"][1] + y0c), int(i["box"][2] + cl), int(i["box"][3] + y0c)]
                 for i in f["items"] if i["kind"] == "window" and not i.get("inferred")]
        # upper floors by POSITION, not by today's floor numbers (wrong where today's roofline was wrong): between the
        # model's roofline and the top of the ground floor (the highest door or shopfront head, else the lowest quarter)
        heads = [i["box"][1] + y0c for i in f["items"] if i["kind"] in ("door", "shopfront")]
        top_m = roof if roof is not None else top
        g_top = float(np.median(heads)) if heads else base - 0.25 * (base - top_m)   # the typical ground-floor head
        wins = [b for b in boxes if top_m <= (b[1] + b[3]) / 2 < g_top and L <= (b[0] + b[2]) / 2 <= R]
        rh = rhythm(wins, nature, L, R, top, base)           # the rhythm of the upper floors' windows
        sz = f["px"]["m_per_px_z"]
        res = {"ref": ref, "address": name,
               "roofline": {"today_top_px": top, "model_top_px": roof,
                            "difference_m": round((roof - top) * sz, 2) if roof is not None else None},
               "facade_shares": share, "nature_on_facade": share["nature"],
               "windows_and_doors_model": len(model_wins),
               "windows_detector_upper_floors": len(wins),
               "openings_today": sum(1 for i in f["items"] if i["kind"] in ("window", "door", "shopfront")),
               "rhythm": rh}
        json.dump(res, open(d / "parse.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        draw(sub.copy(), groups, (L, R, base), roof, top, wins, rh, d / "parse_PRIVATE.jpg", d / "parse_labels.png")
        summary[ref] = res
        print("%s: roofline today %d px, model %s px (%s m); nature covers %.0f %% of the facade; model windows %d; "
              "detector windows on upper floors %d; rhythm %d columns x %d rows, %d predicted behind nature"
              % (name, top, roof, res["roofline"]["difference_m"], 100 * share["nature"], len(model_wins), len(wins),
                 len(rh["columns"]), len(rh["rows"]), len(rh["predicted"])))
    json.dump(summary, open(FACADES / "parse_test.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    sys.exit(main())
