"""NOMAD - facade step 2 (user, 2 Dec 2026): several street views of one building -> ONE clean, straight facade image.

How: the facade is a flat wall, and we know where it is (Catastro footprint side on the street) and where each camera
stood (Google Street View panorama position). So every view can be projected exactly onto the wall plane: for each
facade pixel (metres along the wall, metres up) we compute the ray from the camera and read the colour there. The
result per view is already straight (no guessing of vanishing lines). Then the views are merged pixel by pixel:
  - a view only counts where it sees the wall at a reasonable angle (< 72 deg off square-on)
  - leaves are masked (green test) and the view nearest square-on is preferred
  - the merged colour is the weighted median of the views that see the pixel clean: a bus, a van or a branch that
    hides the wall in one view but not in the others drops out.
Sources: Google Street View still views (streetviewpixels thumbnail service), private use only, never uploaded.
Run (.venv): python 3_facade/code/merge_views.py <ref>
In : private/google_streetview_PRIVATE/<ref>/views.json   (facade line + panoramas)
Out: private/google_streetview_PRIVATE/<ref>/ortho_<view>_PRIVATE.jpg, merged_PRIVATE.jpg, coverage_PRIVATE.png
"""
import io
import json
import math
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
REF = sys.argv[1]
D = ROOT / "private/google_streetview_PRIVATE" / REF
CFG = json.load(open(D / "views.json", encoding="utf-8"))
RES = CFG.get("res_m", 0.04)          # metres per facade pixel
CAM_H = CFG.get("camera_h_m", 2.5)    # Street View camera above the street (assumption)
FOV, TW, TH = 30.0, 1024, 640         # each tile: 30 deg wide, 1024 x 640 px
MAX_OFF = 60.0                        # a view only counts where it sees the wall within 60 deg of square-on (steeper: balconies stretch)
to = Transformer.from_crs(4326, 25831, always_xy=True)
WIDE = "wide" in sys.argv               # context render: 6 m into each neighbour, to see and box the building's own edges
PRE = "wide_" if WIDE else ""
MARGIN = 6.0 if WIDE else 0.0


def tile(pid, yaw, pitch_up):
    f = D / "tiles" / f"{pid}_{yaw:.0f}_{pitch_up:.0f}.jpg"
    if not f.exists():
        f.parent.mkdir(exist_ok=True)
        u = ("https://streetviewpixels-pa.googleapis.com/v1/thumbnail?cb_client=maps_sv.tactile"
             f"&w={TW}&h={TH}&thumbfov={FOV:.0f}&pitch={-pitch_up:.0f}&panoid={pid}&yaw={yaw % 360:.0f}")
        try:
            f.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
        except Exception as e:
            raise SystemExit("tile failed: %s %s" % (e, u))
    return np.asarray(Image.open(f).convert("RGB"), dtype=np.float32)


def basis(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    fwd = np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)])
    right = np.array([math.cos(y), -math.sin(y), 0.0])
    return fwd, right, np.cross(right, fwd)


def bilinear(img, x, y):
    h, w = img.shape[:2]
    x0 = np.clip(np.floor(x).astype(int), 0, w - 2); y0 = np.clip(np.floor(y).astype(int), 0, h - 2)
    fx = np.clip(x - x0, 0, 1)[..., None]; fy = np.clip(y - y0, 0, 1)[..., None]
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)


def main():
    A, B = np.array(CFG["facade"][0]), np.array(CFG["facade"][1])
    # LEFT TO RIGHT AS SEEN FROM THE STREET (fix 3 Dec 2026: the facade was drawn A->B, which mirrored Diagonal 381).
    # The cameras stand on the street side; a viewer facing the wall has their right hand along r = (-n_y, n_x).
    v0 = next(iter(CFG["views"].values())); c0 = np.array(to.transform(v0["lon"], v0["lat"]))
    uu = (B - A) / np.linalg.norm(B - A); nn = np.array([-uu[1], uu[0]])
    if np.dot(c0 - A, nn) < 0:
        nn = -nn
    r = np.array([-nn[1], nn[0]])
    if np.dot(A, r) > np.dot(B, r):
        A, B = B, A
    L = float(np.linalg.norm(B - A)); u = (B - A) / L; n = np.array([-u[1], u[0]])
    A = A - u * MARGIN; B = B + u * MARGIN; L += 2 * MARGIN
    H = CFG["height_m"]
    nx, nz = int(L / RES), int(H / RES)
    s = (np.arange(nx) + 0.5) * RES; z = H - (np.arange(nz) + 0.5) * RES       # row 0 = top
    S, Z = np.meshgrid(s, z)
    P = np.stack([A[0] + S * u[0], A[1] + S * u[1], Z], -1)                    # facade points (E, N, up)
    stack, weight, geos = [], [], []
    for name, v in CFG["views"].items():
        cx, cy = to.transform(v["lon"], v["lat"])
        C = np.array([cx, cy, CAM_H])
        if np.dot(C[:2] - A, n) < 0:
            n = -n
        d = P - C; dist = np.linalg.norm(d, axis=-1); dn = d / dist[..., None]
        off = np.degrees(np.arccos(np.clip(-(dn[..., 0] * n[0] + dn[..., 1] * n[1]), -1, 1)))   # 0 = square-on
        yaw = np.degrees(np.arctan2(d[..., 0], d[..., 1])); pit = np.degrees(np.arcsin(dn[..., 2]))
        out = np.zeros(P.shape, np.float32); best = np.full(S.shape, 1e9)
        # tiles every 20 deg across and up, over the yaw / pitch range the wall covers from this camera
        yc = float(np.degrees(np.arctan2(*(P[nz // 2, nx // 2, :2] - C[:2]))))
        rel = (yaw - yc + 180) % 360 - 180
        for ty in np.arange(math.floor(rel.min() / 20) * 20, rel.max() + 20, 20):
            for tp in np.arange(max(-10, math.floor(pit.min() / 15) * 15), min(85, pit.max() + 15), 15):
                ya = yc + ty
                ang = np.hypot(((yaw - ya + 180) % 360 - 180) * np.cos(np.radians(pit)), pit - tp)
                take = ang < best
                if not take.any():
                    continue
                fwd, right, up = basis(ya, tp)
                zf = dn @ fwd
                f = (TW / 2) / math.tan(math.radians(FOV / 2))
                px = TW / 2 + f * (dn @ right) / zf; py = TH / 2 - f * (dn @ up) / zf
                ok = take & (zf > 0) & (px >= 0) & (px < TW - 1) & (py >= 0) & (py < TH - 1)
                if not ok.any():
                    continue
                img = tile(v["panoid"], ya, tp)
                out[ok] = bilinear(img, px[ok], py[ok]); best[ok] = ang[ok]
        seen = (best < 1e8) & (off < MAX_OFF)
        r, g, b_ = out[..., 0], out[..., 1], out[..., 2]
        leaf = (2 * g - r - b_ > 18) | ((g > r) & (g > b_) & (g - b_ > 12))          # green test for leaves
        mf = D / f"mask_{name}_PRIVATE.png"
        mf = mf if not WIDE else D / "none"                                         # SAM 3: trees, vehicles, people, poles
        if mf.exists():
            from PIL import ImageFilter
            sam = np.asarray(Image.open(mf).filter(ImageFilter.MaxFilter(9))) > 0    # grown 4 px around each thing
            if sam.shape == leaf.shape:
                leaf |= sam
        geo = np.where(seen, np.cos(np.radians(off)) / (1 + dist / 10), 0.0)     # close and square-on = sharper
        w = np.where(~leaf, geo, 0.0)
        geos.append(geo)
        Image.fromarray(np.where(seen[..., None], out, 255).astype(np.uint8)).save(D / (PRE + f"ortho_{name}_PRIVATE.jpg"), quality=90)
        stack.append(out); weight.append(w)
        print(name, v["panoid"], "sees %.0f%% of the wall clean" % (100 * (w > 0).mean()))
    X = np.stack(stack); W = np.stack(weight)                                   # views x rows x cols
    tot = W.sum(0)
    # patches, not pixels: each 0,6 m cell takes the view that sees most of it clean and square-on; then the choice
    # is smoothed so one view covers whole bays (mixing views pixel by pixel doubles balconies, which stand out)
    from scipy.ndimage import uniform_filter, median_filter
    cell = int(0.6 / RES)
    Wc = np.stack([uniform_filter(w, cell * 3) for w in W])
    pick = median_filter(np.argmax(Wc, 0), size=cell * 2)
    merged = np.take_along_axis(X, pick[None, ..., None].repeat(3, -1), 0)[0]
    chosen_w = np.take_along_axis(W, pick[None], 0)[0]
    tot = np.where(chosen_w > 0, tot, 0)                                        # chosen view blocked here = hidden
    nviews = (W > 0).sum(0)
    hidden = tot == 0                                  # no view sees this part clean: the best view, marked hidden
    G = np.stack(geos); bestv = np.argmax(G, 0)
    merged[hidden] = np.take_along_axis(X, bestv[None, ..., None].repeat(3, -1), 0)[0][hidden]
    merged[G.max(0) == 0] = 255
    Image.fromarray((hidden & (G.max(0) > 0)).astype(np.uint8) * 255).save(D / (PRE + "hidden_PRIVATE.png"))
    Image.fromarray(merged.astype(np.uint8)).save(D / (PRE + "merged_PRIVATE.jpg"), quality=92)
    cov = np.clip(nviews * 40, 0, 255).astype(np.uint8)
    Image.fromarray(cov).save(D / (PRE + "coverage_PRIVATE.png"))
    json.dump({"ref": REF, "facade_m": round(L - 2 * MARGIN, 2), "margin_m": MARGIN, "height_m": H, "res_m": RES, "camera_h_m": CAM_H,
               "views": list(CFG["views"]), "wall_seen_by_no_view_pct": round(100 * float((tot == 0).mean()), 1),
               "wall_seen_by_3plus_views_pct": round(100 * float((nviews >= 3).mean()), 1)},
              open(D / (PRE + "merged.json"), "w"), indent=1)
    print("merged: %.1f m x %.1f m, no clean view for %.1f%% of the wall, 3+ views for %.1f%%" % (
        L, H, 100 * (tot == 0).mean(), 100 * (nviews >= 3).mean()))


if __name__ == "__main__":
    main()
