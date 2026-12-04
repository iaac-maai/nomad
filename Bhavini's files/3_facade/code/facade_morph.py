"""NOMAD facade library - MORPH the photos onto the City in 3D faces (user, 3 Dec 2026, Diagonal 407: "you are not morphing
the building images as per the building boundaries ... use AI to identify that the image is cut properly as per the
boundaries, stretched according to the building faces ... I can't even see the entire building").

For every street face of a corner building (lib/corner.json, renders on the exact wall plane):
  1. TOP   SAM 3 ("building") finds the building on the photo; its top along the face = the photo top (median of columns).
           Where the mask fails, the reading's top_m is used.
  2. EDGES the face's OUTER ends (party walls: the first and last face of the unfolded strip) are looked for within
           +-2,5 m of the model edge as the strongest change of wall colour + texture (how the user tells buildings apart);
           a weak change keeps the model edge. Ends shared by two faces of this building stay where the model puts them.
  3. MORPH the photo between the found edges, ground to top, is stretched onto the model face: face width x model height.
Out: lib/morph.json, lib/morph_F<k>_PRIVATE.jpg (photo at the model size, 0,03 m per pixel), lib/bounds_F<k>_PRIVATE.jpg
     (the photo with the found boundary in neon and the model's in pink).
Run: tools/sam3-venv/Scripts/python 3_facade/code/facade_morph.py <ref> [<ref> ...]   (private photos: never shared)
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[2]
GSV = ROOT / "private/google_streetview_PRIVATE"
READS = ROOT / "3_facade/library/reads"
GROUND_M, UPPER_M = 4.5, 3.0
SEARCH = 2.5          # m either side of a model end where the party wall is looked for
WIN = 1.2             # m of wall compared on each side of a candidate line
RES = 0.03            # m per pixel of the morphed photo
CTX = 3.0             # m of context either side in the wide morph


def model_h(up):
    return GROUND_M + UPPER_M * (up - 1) if up else 0.0


def load_sam():
    import torch
    from transformers import Sam3Model, Sam3Processor
    src = str(ROOT / "tools/models/sam3")
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    proc = Sam3Processor.from_pretrained(src)
    model = Sam3Model.from_pretrained(src, dtype=torch.bfloat16 if dev == "cuda" else torch.float32).to(dev).eval()

    def find(im, word, thr=0.30):
        ii = proc(images=im, text=word, return_tensors="pt").to(dev)
        with torch.no_grad():
            out = model(pixel_values=ii.pixel_values.to(model.dtype), input_ids=ii.input_ids, attention_mask=ii.get("attention_mask"))
        res = proc.post_process_instance_segmentation(out, threshold=thr, mask_threshold=0.5, target_sizes=ii.get("original_sizes").tolist())[0]
        if not len(res["masks"]):
            return np.zeros((im.height, im.width), bool)
        return (res["masks"].float().cpu().numpy() > 0.5).any(0)
    return find


def wall_break(a, res, mg, x_model, z0, z1):
    """Strongest change of wall colour + texture near a model end. a = HxWx3 float Lab-ish array of the render."""
    h, w, _ = a.shape
    r0, r1 = max(0, int(h - z1 / res)), min(h, int(h - z0 / res))
    band = a[r0:r1]
    gx = np.abs(np.diff(band.mean(-1), axis=1)); gx = np.pad(gx, ((0, 0), (0, 1)))
    col_mean = band.mean(0)                                     # colour per column
    col_tex = gx.mean(0)                                        # texture per column
    k = max(2, int(WIN / res))
    xs, sc = [], []
    for x in np.arange(x_model - SEARCH, x_model + SEARCH + 1e-6, 0.05):
        c = int((x + mg) / res)
        if c - k < 0 or c + k >= w:
            continue
        dc = np.linalg.norm(col_mean[c - k:c].mean(0) - col_mean[c:c + k].mean(0))
        dt = abs(col_tex[c - k:c].mean() - col_tex[c:c + k].mean())
        xs.append(float(x)); sc.append(dc + 2.0 * dt)
    if not sc:
        return x_model, 0.0, 0.0, False
    sc = np.array(sc); base = float(np.median(sc))
    # every clear break (a local peak well above the usual wall), then the one NEAREST the model end:
    # the next building's own edge further out (glass -> render) must not win over the party wall itself
    peaks = [i for i in range(1, len(sc) - 1) if sc[i] >= sc[i - 1] and sc[i] >= sc[i + 1] and sc[i] > 2.2 * base and sc[i] > 12]
    if not peaks:
        return x_model, round(float(sc.max()), 1), round(base, 1), False
    i = min(peaks, key=lambda j: abs(xs[j] - x_model))
    return round(xs[i], 2), round(float(sc[i]), 1), round(base, 1), True


def run(ref, find):
    lib = GSV / ref / "lib"
    FC = json.load(open(lib / "corner.json"))
    RC = json.load(open(READS / f"{ref}_corner.json", encoding="utf-8")) if (READS / f"{ref}_corner.json").exists() else {"faces": []}
    rd = {f.get("name"): f for f in RC["faces"]}
    out = {"ref": ref, "res_m": RES, "faces": []}
    nf = len(FC["faces"])
    for k, f in enumerate(FC["faces"]):
        W = f["width_m"]; Hm = max(model_h(p[2]) for p in f["profile"])
        src = (rd.get(f["name"]) or {}).get("source")
        r = next((x for x in f["renders"] if x["tag"] == src), f["renders"][0])
        im = Image.open(lib / f"corner_{r['tag']}_PRIVATE.jpg").convert("RGB")
        res, mg, Hr = r["res_m"], r["margin_m"], r["height_m"]
        a = np.asarray(ImageOps.autocontrast(im, cutoff=1)).astype(float)
        # 1. top: SAM 3 building mask over the face's columns
        m = find(im, "building")
        c0, c1 = int(mg / res), min(im.width, int((mg + W) / res))
        tops = []
        for c in range(c0, c1, 3):
            rows = np.where(m[:, c])[0]
            if len(rows):
                tops.append(Hr - rows.min() * res)
        top_read = (rd.get(f["name"]) or {}).get("top_m")
        top_sam = float(np.median(tops)) if len(tops) > 0.3 * max(1, (c1 - c0) / 3) else None
        top = top_sam if top_sam and top_sam < Hr - 0.5 else (top_read or Hm)
        th = (rd.get(f["name"]) or {}).get("true_height_m")
        if th:
            # TRUE HEIGHT (user, 3 Dec, 9934605 church: "why have you stretched it out so much"): a tall single volume is
            # shown 1:1, photo metres = drawing metres, on the raised box (same rounding as facade_corner)
            import math
            Hm = model_h(1 + math.ceil(max(0.0, th - GROUND_M) / UPPER_M)); top = Hm
            pt = (rd.get(f["name"]) or {}).get("photo_top_m")
            if pt:
                # this render reads the wall short or tall (user, 3 Dec, 9232612: "you've distorted the entire image"): the wall
                # top seen on the photo (pt) is the measured height (th, LiDAR) -> the photo is scaled th / pt, both ways equal
                top = Hm * pt / th
        # 2. edges: outer ends only (party walls)
        L, R = 0.0, W
        info = {}
        if k == 0:
            L, *info["left"] = wall_break(a, res, mg, 0.0, 1.0, max(3.0, top - 1.0))
        if k == nf - 1:
            R, *info["right"] = wall_break(a, res, mg, W, 1.0, max(3.0, top - 1.0))
        # her boundary wins (user, 3 Dec, 9531602: "the boundaries of the buildings are wrong ... see how I have made the
        # boundaries"): photo_edges_m in the face reading = the building's left/right on this face's photo
        ov = (rd.get(f["name"]) or {}).get("photo_edges_m")
        if ov:
            L, R = float(ov[0]), float(ov[1]); info["user_edges"] = ov
        # 3. morph: crop [L, R] x [0, top] -> W x Hm
        box = (int((L + mg) / res), int((Hr - top) / res), int((R + mg) / res), int(Hr / res))
        crop = im.crop(box)
        mor = crop.resize((max(1, int(W / RES)), max(1, int(Hm / RES))), Image.LANCZOS)
        mor.save(lib / f"morph_F{k}_PRIVATE.jpg", quality=90)
        # CONTEXT (user, 3 Dec, 407: "I'm not able to see the entire picture"): the same stretch over a wider cut, CTX m either
        # side and up to the roof, so the whole facade and its neighbours show around the model face
        sx_, sz_ = W / (R - L), Hm / top
        cx0, cx1 = max(-mg, L - CTX), min(im.width * res - mg, R + CTX); ztop = min(Hr, top + 10.0)
        cbox = (int((cx0 + mg) / res), int((Hr - ztop) / res), int((cx1 + mg) / res), int(Hr / res))
        im.crop(cbox).resize((max(1, int((cx1 - cx0) * sx_ / RES)), max(1, int(ztop * sz_ / RES))), Image.LANCZOS).save(lib / f"morphctx_F{k}_PRIVATE.jpg", quality=88)
        ctx = [round((cx0 - L) * sx_, 2), round((cx1 - L) * sx_, 2), 0.0, round(ztop * sz_, 2)]
        # boundary picture: found boundary neon, model face pink
        bi = ImageOps.autocontrast(im, cutoff=1); d = ImageDraw.Draw(bi)
        d.rectangle([int(mg / res), int((Hr - Hm) / res), int((mg + W) / res), int(Hr / res) - 1], outline=(229, 0, 126), width=3)
        d.rectangle([box[0], box[1], box[2], box[3] - 1], outline=(229, 255, 0), width=4)
        bi.save(lib / f"bounds_F{k}_PRIVATE.jpg", quality=88)
        out["faces"].append({"name": f["name"], "tag": r["tag"], "width_m": W, "model_h": Hm, "photo_top_m": round(top, 2),
                             "top_from": "SAM 3 building mask" if top == top_sam else ("reading top_m" if top == top_read else "model"),
                             "left_m": L, "right_m": R, "edge_tests": info,
                             "stretch_x": round(W / (R - L), 3), "stretch_z": round(Hm / top, 3), "ctx_extent": ctx})
        print(ref, f["name"], r["tag"], "top", round(top, 1), out["faces"][-1]["top_from"], "edges", L, R, info)
    json.dump(out, open(lib / "morph.json", "w"), indent=1)


if __name__ == "__main__":
    find = load_sam()
    for ref in sys.argv[1:]:
        run(ref, find)
