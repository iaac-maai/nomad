"""NOMAD - facade: one file that reads a building's facade from a photo and draws it (10 Nov 2026 method,
docs/facade_workflow.md). Read it top to bottom. It runs in five steps:

  STEP 1  STRAIGHTEN  the photo: lens bend, vertical and horizontal vanishing points, turned to face the facade
                      -> 3_facade/output/<ref>/straight.jpg, straight.json
  STEP 2  HEIGHTS     (helpers) street level and cornice from ICGC LiDAR, measured where the facade is
  STEP 3  READ        edges, windows / doors / shopfronts / balconies / trees (Grounding DINO), floor lines
                      -> facade.json, facade_crop.jpg, facade_photo_m.jpg, check_PRIVATE.jpg
  STEP 4  DRAW        the facade rules: one size per floor type, symmetry as a test, balconies, ground-floor rhythm
                      -> openings.json, elevation.png
  STEP 5  EXPORT      every APPROVED facade, for the app -> 3_facade/output/facades.json, local (runs by itself after step 4)
  APPROVE (checkpoint) the user looks at elevation.png and approves: facade.py <ref> approve -> the app, 3D and plans

ALVARO'S COPY (12 Nov 2026), carried on from Bhavini's files/3_facade/code/facade.py. Run from the repo root,
with the GPU environment (.venv-gpu, see Alvaro's files/tools/requirements_gpu.txt: transformers MUST stay 4.x):
  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/inputs.py" <ref>                 inputs, on this PC only
  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade.py" <ref>                 straighten, read, analyse
  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade.py" <ref> draw            the drawing
(<ref> = 14-character cadastral reference; default 9331705DF2893A, Av. Diagonal 413.)
Folders (the team layout, 18 Nov): inputs in 3_facade/input/ (Catastro buildings, LiDAR grids, reference answers),
the Catastro photos in private/catastro_facade_photos/ (private use only), outputs in 3_facade/output/<ref>/ (git-ignored:
made from the photos). EXPORT writes 3_facade/output/facades.json, NOT the website: what the site may show from a
facade is still a team decision.
Changes from Bhavini's copy: paths; building() computes the floors and LiDAR roof itself (no heights.csv); the photo's
access date comes from the file saved with it; export stays local. The method and every rule are unchanged
(checked: Diagonal 413 and Sortidor 4 give Bhavini's numbers, Alvaro Nomad Notebook A01).

LICENCE: the photo comes from the Catastro facade photo service (Sede Electrónica del Catastro). The Sede legal notice
allows download and PRIVATE use only, so the photo, the check pictures AND the results made from it stay on this computer;
they are not published or shared (see docs/licences.md). The code holds no Catastro data.
Detector: Grounding DINO base (IDEA-Research, Apache-2.0). LiDAR: ICGC (CC BY 4.0). OpenCV (Apache-2.0).
Drawing it in Rhino: src/rhino/record_facade.py (runs inside Rhino, so it stays a separate file).
"""
import csv
import datetime
import gzip
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
try:                                   # steps 1 and 3 need OpenCV and Pillow (tools/train-venv); steps 4-5 run without them
    import cv2
    from PIL import Image, ImageDraw
except ImportError:
    cv2 = Image = ImageDraw = None

ROOT = Path(__file__).resolve().parents[2]                  # nomad/
REPO = ROOT                                                 # (Alvaro's copy: the team repo root)
INPUT = ROOT / "3_facade" / "input"                         # corrections a person checked, Catastro addresses
PHOTOS = ROOT / "private" / "catastro_facade_photos"        # Catastro facade photos: PRIVATE USE ONLY, never shared
BUILDINGS = ROOT / "0_shared_input/catastro/buildings.json.gz"   # Catastro INSPIRE buildings
PREMISES = ROOT / "app/data/premises.json"                  # the NOMAD app's premises (its city tiles: app/data/city)
FACADES = ROOT / "3_facade" / "output"                      # one folder per building, approved/, approved.json
APP_FACADES = ROOT / "app/data/facades.json"                # what the app reads: approved facades only
REF = sys.argv[1] if len(sys.argv) > 1 and len(sys.argv[1]) == 14 else "9331705DF2893A"
PHOTO = PHOTOS / f"{REF}.jpg"           # PRIVATE USE ONLY (Catastro Sede): never committed or published
D = FACADES / REF                                           # every output of this building


def accessed(ref=REF):
    """The date the Catastro photo was downloaded (saved next to it by inputs.py)."""
    p = PHOTOS / f"{ref}.json"
    if p.exists():
        return json.load(open(p, encoding="utf-8"))["accessed"]
    import datetime
    ph = PHOTOS / f"{ref}.jpg"
    return datetime.date.fromtimestamp(ph.stat().st_mtime).isoformat() if ph.exists() else "unknown date"


# ======================================================================================================================
# STEP 1  STRAIGHTEN the photo automatically
#   1. Find straight line pieces in the photo (OpenCV line segment detector).
#   2. Lens bend: try a range of lens corrections (one-number "division" model) and keep the one where the near-vertical
#      pieces best meet in ONE vanishing point (a bent lens makes long verticals curve, so they miss it).
#   3. Vanishing points: verticals (up) and facade horizontals (along the street).
#   4. From those two points the camera's focal length follows (they are at right angles in the real world); the photo
#      is then turned so the facade faces us: verticals vertical and parallel, horizontals horizontal, true proportions.
#   Frame: the street level across the photo (bottom row) up to the top of the photo's centre line.
# ======================================================================================================================

rng = np.random.default_rng(0)


def segments(gray):
    lsd = cv2.createLineSegmentDetector()
    s = lsd.detect(gray)[0].reshape(-1, 4)
    L = np.hypot(s[:, 2] - s[:, 0], s[:, 3] - s[:, 1])
    return s[L > 20]


def norm_pts(p, c, S):
    return (p - c) / S


def undistort(p, k):
    """division model: undistorted = distorted / (1 + k r^2), r in normalised units."""
    r2 = (p ** 2).sum(-1, keepdims=True)
    return p / (1 + k * r2)


def distort(u, k):
    """inverse of undistort (solve r_d from r_u)."""
    ru = np.sqrt((u ** 2).sum(-1, keepdims=True)) + 1e-12
    if abs(k) < 1e-9:
        return u
    disc = np.clip(1 - 4 * k * ru ** 2, 0, None)
    rd = (1 - np.sqrt(disc)) / (2 * k * ru)
    return u * rd / ru


def lines_of(seg):
    a = np.c_[seg[:, :2], np.ones(len(seg))]; b = np.c_[seg[:, 2:], np.ones(len(seg))]
    l = np.cross(a, b)
    return l / np.linalg.norm(l[:, :2], axis=1, keepdims=True)


def vp(seg, w, iters=400, tol=0.004):
    """vanishing point by RANSAC over pairs, refined by least squares on the inliers."""
    l = lines_of(seg)
    best, bi = None, None
    for _ in range(iters):
        i, j = rng.choice(len(l), 2, replace=False, p=w / w.sum())
        v = np.cross(l[i], l[j])
        if abs(v).max() < 1e-12:
            continue
        v = v / np.linalg.norm(v)
        d = abs(l @ v) / max(abs(v[2]), 1e-9) if abs(v[2]) > 1e-3 else abs(l[:, :2] @ v[:2] / np.linalg.norm(v[:2]))
        inl = d < tol if abs(v[2]) > 1e-3 else d < 0.02
        score = (w * inl).sum()
        if best is None or score > best:
            best, bi = score, inl
    A = (l[bi] * np.sqrt(w[bi])[:, None])
    v = np.linalg.svd(A)[2][-1]
    res = abs(l[bi] @ v)
    return v / np.linalg.norm(v), bi, float((w[bi] * res ** 2).sum() / w[bi].sum()), float(w[bi].sum() / w.sum())


def angle_sel(seg, vertical):
    a = np.degrees(np.arctan2(seg[:, 3] - seg[:, 1], seg[:, 2] - seg[:, 0])) % 180
    return (abs(a - 90) < 25) if vertical else ((a < 25) | (a > 155))


LEVELLED = False        # A28: the photo is levelled at most once per read


def level_y(lev, x, y):
    """A28: where a point (x, y) of the photo lands on the levelled photo (x does not move). The horizontals' tilt on the
    front is slope = a + b * y at its middle column xc, i.e. they run to a vanishing point (xc - 1/b, -a/b); each column
    is stretched about that horizon row by 1 / (1 + b (x - xc)), which makes every line through the point horizontal.
    With no change of tilt with height (b about 0) it is a plain shear."""
    a, b, xc = lev["a"], lev["b"], lev["xc"]
    if abs(b) < 1e-7:
        return y - (x - xc) * a
    vy = -a / b
    return vy + (y - vy) / (1 + b * (x - xc))


def measure_level(img, x0, x1, y0, y1):
    """A28: the tilt of the long near-horizontal lines (cornices, slabs, balconies, sills) on the building's own front
    (between its edges, street to roofline), as slope = a + b * y, weighted by length. None if too few lines."""
    x0, x1, y0, y1 = max(0, int(x0)), min(img.shape[1], int(x1)), max(0, int(y0)), min(img.shape[0], int(y1))
    g = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    s = cv2.createLineSegmentDetector().detect(g)[0]
    if s is None:
        return None
    s = s.reshape(-1, 4)
    dx, dy = s[:, 2] - s[:, 0], s[:, 3] - s[:, 1]
    L = np.hypot(dx, dy)
    keep = (L > 0.06 * (x1 - x0)) & (np.abs(dy) < 0.15 * np.abs(dx) + 1e-9)
    if keep.sum() < 6:
        return None
    yc = (s[keep, 1] + s[keep, 3]) / 2 + y0
    a, b = np.linalg.lstsq(np.c_[np.ones(keep.sum()), yc] * L[keep, None], dy[keep] / dx[keep] * L[keep], rcond=None)[0]
    xc = (x0 + x1) / 2
    tilt = [float(np.degrees(np.arctan(a + b * y))) for y in (y0, y1)]
    return {"a": float(a), "b": float(b), "xc": float(xc), "rows": [y0, y1], "tilt_deg": [round(t, 2) for t in tilt],
            "lines": int(keep.sum())}


def apply_level(lev):
    """A28: level straight.jpg and its mask (each column stretched up or down, nothing moves across), record it in
    straight.json, and move a person's marks onto the levelled photo."""
    img = cv2.imread(str(D / "straight.jpg"))
    mask = cv2.imread(str(D / "straight_mask.png"), cv2.IMREAD_GRAYSCALE)
    H, W = img.shape[:2]
    xs, ys = np.meshgrid(np.arange(W, dtype=np.float64), np.arange(H, dtype=np.float64))
    a, b, xc = lev["a"], lev["b"], lev["xc"]
    if abs(b) < 1e-7:
        src = ys + (xs - xc) * a
    else:
        vy = -a / b
        src = vy + (ys - vy) * (1 + b * (xs - xc))
    xs, src = xs.astype(np.float32), src.astype(np.float32)
    cv2.imwrite(str(D / "straight.jpg"), cv2.remap(img, xs, src, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                                   borderValue=(244, 244, 241)), [cv2.IMWRITE_JPEG_QUALITY, 88])
    if mask is not None:
        cv2.imwrite(str(D / "straight_mask.png"), cv2.remap(mask, xs, src, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0))
    st = json.load(open(D / "straight.json", encoding="utf-8"))
    st.setdefault("level", []).append(lev)
    json.dump(st, open(D / "straight.json", "w"), indent=1)
    move_corrections(lev)


def move_corrections(lev):
    """A28: a person's marks in straight.jpg pixels (corrections floor_lines_px, openings_px) moved onto the levelled
    photo (level_y); x does not change, so edges_px and one_edge stay as they are. A floor line, drawn level on the old
    photo, is moved at the middle of the building's edges. Each levelling is recorded in the file."""
    p = INPUT / "corrections" / f"{REF}.json"
    if not p.exists():
        return
    c = json.load(open(p, encoding="utf-8"))
    ny = lambda x, y: round(float(level_y(lev, x, y)), 1)
    moved = []
    if "floor_lines_px" in c:
        e_ = (c.get("edges_px") or {}).get("value") or [lev["xc"], lev["xc"]]
        xm = (e_[0] + e_[1]) / 2
        c["floor_lines_px"]["value"] = [ny(xm, y) for y in c["floor_lines_px"]["value"]]
        moved.append("floor_lines_px")
    if "openings_px" in c:
        for o in c["openings_px"]["value"]:
            x0, y0, x1, y1 = o["box"]
            o["box"] = [x0, min(ny(x0, y0), ny(x1, y0)), x1, max(ny(x0, y1), ny(x1, y1))]
        moved.append("openings_px")
    if moved:
        c.setdefault("levelled", []).append({"value": lev, "source": "A28: %s moved onto the levelled straight.jpg (%s)"
                                             % (", ".join(moved), datetime.date.today().isoformat())})
        json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("a person's marks moved onto the levelled photo:", moved)


def straighten():
    D.mkdir(parents=True, exist_ok=True)
    img = cv2.imread(str(PHOTO)); H0, W0 = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    seg = segments(gray)
    c, S = np.array([W0 / 2, H0 / 2]), np.hypot(W0, H0) / 2
    P = norm_pts(seg.reshape(-1, 2), c, S).reshape(-1, 4)
    L = np.hypot(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1])

    # lens bend: the k that makes the verticals meet best
    tries = []
    for k in np.linspace(-0.45, 0.25, 29):
        U = undistort(P.reshape(-1, 2), k).reshape(-1, 4)
        sel = angle_sel(U, True)
        _, inl, res, share = vp(U[sel], L[sel], iters=250)
        tries.append((res / max(share, 1e-3), k))
    k = min(tries)[1]
    U = undistort(P.reshape(-1, 2), k).reshape(-1, 4)

    # vanishing points
    sv, sh = angle_sel(U, True), angle_sel(U, False)
    v, _, _, vshare = vp(U[sv], L[sv])
    h, _, _, hshare = vp(U[sh], L[sh])

    # focal length from the two right-angled directions, then turn the camera to face the facade
    vv = v[:2] / v[2] if abs(v[2]) > 1e-9 else None
    hh = h[:2] / h[2] if abs(h[2]) > 1e-9 else None
    f2 = -(vv @ hh) if (vv is not None and hh is not None) else -1
    f = float(np.sqrt(f2)) if f2 > 0.05 else 1.0                # fallback: about 90 degrees wide
    K = np.diag([f, f, 1.0]); Ki = np.linalg.inv(K)
    dv = Ki @ v; dv /= np.linalg.norm(dv)
    if dv[1] > 0:                                             # point "up" (image y grows downwards)
        dv = -dv
    dh = Ki @ h; dh /= np.linalg.norm(dh)
    if dh[0] < 0:
        dh = -dh
    dh = dh - (dh @ dv) * dv; dh /= np.linalg.norm(dh)
    n = np.cross(dh, -dv)
    R = np.stack([dh, -dv, n])                                # new x = along street, new y = down, z = into the facade
    Hn = K @ R @ Ki                                           # normalised undistorted -> frontal (normalised)

    # output frame: where the photo's own pixels land (the sky corners would stretch to infinity)
    def fwd(pts):
        r = (Hn @ np.c_[undistort(norm_pts(np.array(pts, float), c, S), k), np.ones(len(pts))].T).T
        return r[:, :2] / r[:, 2:]
    bot = fwd([(x, H0 - 1) for x in np.linspace(0.02 * W0, 0.98 * W0, 30)])
    top = fwd([(W0 / 2, 0.02 * H0)])
    lo = np.array([bot[:, 0].min(), top[0, 1]]); hi = np.array([bot[:, 0].max(), bot[:, 1].max()])
    scale = 1500 / max(hi - lo)
    # WHOLE WIDTH (Alvaro, A02): looking up, the photo's upper rows see a wider stretch of the facade than its bottom
    # row (Font de Canyelles 78: 3 times wider at the top). The frame above was only as wide as the bottom row, so the
    # sides of the upper floors were cut off. Keep the same scale, but widen the frame to everything the photo shows
    # between the street and the frame's top; 'win' remembers the old frame, where the edge search starts.
    edge = [(x, y) for y in np.linspace(0, H0 - 1, 60) for x in (0, W0 - 1)] + [(x, y) for x in np.linspace(0, W0 - 1, 60) for y in (0, H0 - 1)]
    allp = fwd(edge)
    allp = allp[(allp[:, 1] >= lo[1]) & (allp[:, 1] <= hi[1])]
    old_lo, old_hi = lo[0], hi[0]
    lo[0], hi[0] = min(lo[0], allp[:, 0].min()), max(hi[0], allp[:, 0].max())
    hi[0] = min(hi[0], old_hi + 3 * (old_hi - old_lo)); lo[0] = max(lo[0], old_lo - 3 * (old_hi - old_lo))   # no endless sky
    pad = int(np.ceil((old_lo - lo[0]) * scale / 80)) * 80   # whole 16 px JPEG blocks and whole 5 px edge steps: the old
    #                                                       frame's pixels and edge positions stay identical
    lo[0] = old_lo - pad / scale
    win = [pad, pad + int((old_hi - old_lo) * scale)]
    Wo, Ho = int((hi - lo)[0] * scale), int((hi - lo)[1] * scale)
    ox, oy = np.meshgrid(np.arange(Wo), np.arange(Ho))
    Q = np.c_[ox.ravel() / scale + lo[0], oy.ravel() / scale + lo[1], np.ones(ox.size)]
    pu = (np.linalg.inv(Hn) @ Q.T).T
    pu = pu[:, :2] / pu[:, 2:]
    pd = distort(pu, k) * S + c
    mx, my = pd[:, 0].reshape(Ho, Wo).astype(np.float32), pd[:, 1].reshape(Ho, Wo).astype(np.float32)
    out = cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(244, 244, 241))
    cv2.imwrite(str(D / "straight.jpg"), out, [cv2.IMWRITE_JPEG_QUALITY, 88])
    # which output pixels come from the photo (white) and which are only background (black): the coverage check in read()
    seen = cv2.remap(np.full((H0, W0), 255, np.uint8), mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    cv2.imwrite(str(D / "straight_mask.png"), seen)
    info = {"ref": REF, "lens_k": round(float(k), 3), "focal_norm": round(f, 3), "vertical_share": round(vshare, 2),
            "horizontal_share": round(hshare, 2), "size": [Wo, Ho], "win": win,
            "map": {"lo": lo.tolist(), "scale": scale, "c": c.tolist(), "S": S}, "H": Hn.tolist()}
    json.dump(info, open(D / "straight.json", "w"), indent=1)
    print(json.dumps({k_: info[k_] for k_ in ("lens_k", "focal_norm", "vertical_share", "horizontal_share", "size", "win")}))


# ======================================================================================================================
# STEP 2  HEIGHTS from ICGC LiDAR (CC BY 4.0), measured where the facade is, not over the whole plot
#   street level = LiDAR ground on the pavement strip 1-4 m in front of the facade line
#   front top    = LiDAR top-of-building in the strip 0,5-2,5 m behind the facade line (the front wall's top: cornice /
#                  parapet); median, plus the 90th percentile along the facade (ornaments, pediment)
#   deep roof    = the same 6-12 m behind the line, for comparison (setbacks, attics, rooftop huts)
#   Grids: data/lidar/grid/<e><n>.npz, 1 m cells, 'top' and 'gnd' (from src/building/lidar_heights.py).
# ======================================================================================================================

GRID = ROOT / "0_shared_input/lidar/grid"
_cache = {}


def _cell(x, y, key):
    e, n = int(x // 1000), int(y // 1000)
    k = (e, n)
    if k not in _cache:
        f = GRID / ("%03d%03d.npz" % (e, n - 4000))
        _cache[k] = np.load(f) if f.exists() else None
    d = _cache[k]
    if d is None:
        return np.nan
    return float(d[key][int(x - e * 1000), int(y - n * 1000)])


def strip(a, c, foot, s0, s1, key, step=0.5, end=1.0, keep=None):
    """values of grid `key` in a strip parallel to the facade line a-c, s0..s1 m from it (+ = street side).
    keep(x, y): only points it says yes to (A02: only over the building part on the street front)."""
    L = math.dist(a, c)
    ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
    nx, ny = -uy, ux
    cx, cy = np.mean([p[0] for p in foot]), np.mean([p[1] for p in foot])
    mx, my = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
    if (cx - mx) * nx + (cy - my) * ny > 0:              # normal must point away from the building: to the street
        nx, ny = -nx, -ny
    out = []
    for t in np.arange(end, L - end + 1e-6, step):
        for s in np.arange(s0, s1 + 1e-6, step):
            x, y = a[0] + ux * t + nx * s, a[1] + uy * t + ny * s
            if keep and not keep(x, y):
                continue
            v = _cell(x, y, key)
            if not math.isnan(v):
                out.append((t, v))
    return out


def front_parts(parts, a, c):
    """A02 (Alvaro): the Catastro building parts that stand ON the street front a-c (at least 2 corners within 0,5 m of
    the facade line, spread along it). A building can have taller parts behind the facade (Font de Canyelles 78:
    4 floors on the street, 5 and 6 behind); the facade has the floors of its front part, not of the tallest part."""
    L = math.dist(a, c)
    ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
    out = []
    for p in parts:
        if not p["poly"] or not p["up"]:
            continue
        ring = p["poly"][0][0]
        on = [(q[0] - a[0]) * ux + (q[1] - a[1]) * uy for q in ring if abs((q[0] - a[0]) * uy - (q[1] - a[1]) * ux) < 0.5]
        if len(on) >= 2 and max(on) - min(on) >= 2.0:
            out.append({"floors": p["up"], "ring": ring, "along": [round(min(on), 1), round(max(on), 1)]})
    return out


def front_heights(a, c, foot, keep=None):
    street = [v for _, v in strip(a, c, foot, 1.0, 4.0, "gnd")]
    front = strip(a, c, foot, -2.5, -0.5, "top", keep=keep)
    deep = [v for _, v in strip(a, c, foot, -12.0, -6.0, "top")]
    if len(street) < 5 or len(front) < 5:
        return None
    z0 = float(np.median(street))
    fv = np.array([v for _, v in front]) - z0
    prof = {}                                            # along the facade: the top of each 1 m slice
    for t, v in front:
        k = int(t)
        prof[k] = max(prof.get(k, -1e9), v - z0)
    return {"street_z": round(z0, 2), "street_spread": round(float(np.percentile(street, 90) - np.percentile(street, 10)), 2),
            "front_top_m": round(float(np.median(fv)), 2), "front_p90_m": round(float(np.percentile(fv, 90)), 2),
            "front_p10_m": round(float(np.percentile(fv, 10)), 2),
            "deep_roof_m": round(float(np.median(deep) - z0), 2) if deep else None,
            "along": [round(prof[k], 1) for k in sorted(prof)]}


# ======================================================================================================================
# STEP 3  READ the straightened photo
#   Detector: Grounding DINO base, asked in words for each element, on the whole facade and in enlarged overlapping
#   tiles (small windows are seen), then duplicates cleaned. Edges: of the long vertical lines either side, the pair whose
#   width fits the Catastro street front at the LiDAR height scale. Floors: lines from the facade's horizontal edges,
#   moved onto balcony bottoms (+0,15 m slab), above the heads below (+0,30 m), then the rule: the ground floor has its
#   own height, every floor above one same height (least squares). Trees are asked for and marked "hidden".
# ======================================================================================================================

MODEL = "IDEA-Research/grounding-dino-base"
ASK = {"window": "window. balcony door. french window", "door": "entrance door", "shopfront": "shop front. arched shop window",
       "balcony": "balcony railing"}
ASK_GROUND = {"shopfront": "shop front. shop window. arched opening", "door": "entrance door. doorway"}   # 2nd look at the ground floor
TILES = (3, 3)        # the photo is also read in overlapping tiles, enlarged, so small windows are seen
COL_CHECK = {"window": (44, 93, 143), "door": (201, 138, 43), "shopfront": (63, 143, 90), "balcony": (196, 71, 58),
             "balcony door": (110, 155, 198), "ground floor access": (63, 143, 90)}   # A29: a person's green box
OFFX = 0              # px from the true left edge to the crop
_M = {}


def _model():
    if not _M:
        import torch
        from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        _M.update(dev=dev, proc=AutoProcessor.from_pretrained(MODEL),
                  model=AutoModelForZeroShotObjectDetection.from_pretrained(MODEL).to(dev), torch=torch)
    return _M["dev"], _M["proc"], _M["model"]


def ask(im, words, threshold=0.25):
    """One question about one picture: boxes and scores (picture pixels)."""
    dev, proc, model = _model()
    inp = proc(images=im, text=words + ".", return_tensors="pt").to(dev)
    with _M["torch"].no_grad():
        out = model(**inp)
    r = proc.post_process_grounded_object_detection(out, inp.input_ids, threshold=threshold, text_threshold=threshold - 0.05,
                                                    target_sizes=[im.size[::-1]])[0]
    return list(zip(r["boxes"].tolist(), r["scores"].tolist()))


def detect(im, words=None):
    """Every element asked for in `words` (default ASK), on the whole picture and in enlarged overlapping tiles."""
    words = words or ASK
    dev, proc, model = _model()
    W, H = im.size
    views = [(0, 0, W, H)]
    tw, th = W / (TILES[0] - 0.5), H / (TILES[1] - 0.5)  # tiles overlap by half
    for i in range(TILES[0]):
        for j in range(TILES[1]):
            x0, y0 = min(i * tw / 1.5 * 1.0, W - tw), min(j * th / 1.5, H - th)
            views.append((int(x0), int(y0), int(x0 + tw), int(y0 + th)))
    found = []
    for (vx0, vy0, vx1, vy1) in views:
        crop = im.crop((vx0, vy0, vx1, vy1))
        k = 2 if (vx1 - vx0) < W else 1
        crop = crop.resize((crop.width * k, crop.height * k))
        for kind, w in words.items():                    # one question per element: cleaner labels
            inp = proc(images=crop, text=w + ".", return_tensors="pt").to(dev)
            with _M["torch"].no_grad():
                out = model(**inp)
            r = proc.post_process_grounded_object_detection(out, inp.input_ids, threshold=0.25, text_threshold=0.20,
                                                            target_sizes=[crop.size[::-1]])[0]
            for box, s in zip(r["boxes"].tolist(), r["scores"].tolist()):
                b = [box[0] / k + vx0, box[1] / k + vy0, box[2] / k + vx0, box[3] / k + vy0]
                edge = min(b[0] - vx0, vx1 - b[2], b[1] - vy0, vy1 - b[3])
                if k > 1 and edge < 3:
                    continue                             # cut by the tile edge: another tile sees it whole
                found.append({"kind": kind, "score": round(s, 2), "box": [round(v, 1) for v in b]})
    return found


SAM = "facebook/sam2.1-hiera-large"      # A26: SAM 2.1 (Meta, Apache-2.0), on this PC; needs torchvision


def sam_outlines(pil, boxes, grow=0.15, cover=0.5, sure=0.80, grows=None):
    """A26 (Alvaro: "yes, try it", after A25): THE ELEMENT'S OWN OUTLINE INSIDE A PERSON'S BOX. SAM 2 is given each box
    [x0, y0, x1, y1] (px on `pil`) and draws the element's outline; its tight box replaces the drawn box when the outline
    stays within the box grown by 15 %, covers at least half its width and height, and SAM 2 is sure (0,80 or more).
    Otherwise the drawn box is kept (A25: Diagonal 411's floor-6 centre door ran into the balustrade). Returns, per box,
    (box, how)."""
    if not boxes:
        return []
    grows = grows or [grow] * len(boxes)                   # how far across each outline may reach past its box
    if "sam" not in _M:
        import torch
        from transformers import Sam2Model, Sam2Processor
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        _M.update(sam=Sam2Model.from_pretrained(SAM).to(dev).eval(), sam_proc=Sam2Processor.from_pretrained(SAM), sam_dev=dev, torch=torch)
    proc, sam, dev = _M["sam_proc"], _M["sam"], _M["sam_dev"]
    inp = proc(images=pil, input_boxes=[[list(map(float, b)) for b in boxes]], return_tensors="pt").to(dev)
    with _M["torch"].no_grad():
        out = sam(**inp, multimask_output=False)
    masks = proc.post_process_masks(out.pred_masks.cpu(), inp["original_sizes"])[0][:, 0].numpy()
    scores = out.iou_scores.cpu().numpy().reshape(len(boxes), -1)[:, 0]
    res = []
    for m, b, s, g in zip(masks, boxes, scores, grows):
        w, h = b[2] - b[0], b[3] - b[1]
        # the outline is CUT at the box grown by g (A26: a door's outline runs on into its railing; a balcony's takes in
        # its slab and brackets): only what lies in the person's box counts
        keep = np.zeros_like(m, bool)
        keep[int(max(0, b[1] - grow * h)):int(b[3] + grow * h), int(max(0, b[0] - g * w)):int(b[2] + g * w)] = True
        ys, xs = np.nonzero(m & keep)
        if not len(xs):
            res.append((list(b), "drawn (SAM 2 found nothing)")); continue
        t = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        if g > 0:
            # an opening's width from the upper 55 % of its box, above any railing in front of it (a door's outline
            # takes in its balcony's railing, wider than the door: Diagonal 411's floor-4 doors, 1,42 -> 1,83 m)
            up = xs[ys < b[1] + 0.55 * h]
            if len(up):
                t[0], t[2] = int(up.min()), int(up.max()) + 1
        big = (t[2] - t[0]) >= cover * w and (t[3] - t[1]) >= cover * h
        if big and s >= sure:
            res.append((t, "SAM 2 outline (%.2f)" % s))
        else:
            res.append((list(b), "drawn (SAM 2 %.2f%s)" % (s, "" if big else ", too small")))
    return res


def inside(poly, x, y):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    return i / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i + 1e-9)


def _share(a, b):
    """share of box a inside box b."""
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix * iy / ((a[2] - a[0]) * (a[3] - a[1]) + 1e-9)


def clean(found, corners):
    """Duplicates out: keep the best of overlapping boxes, drop boxes outside the facade (corners) or as big as the
    whole building, and a window inside a bigger window."""
    keep = []
    for f in sorted(found, key=lambda f: -f["score"]):
        x0, y0, x1, y1 = f["box"]
        if not inside(corners, (x0 + x1) / 2, (y0 + y1) / 2):
            continue                                     # neighbours' facades
        if (x1 - x0) * (y1 - y0) > 0.08 * 1024 * 768:
            continue                                     # "the whole building" boxes
        if any(iou(f["box"], k["box"]) > 0.5 and (k["kind"] == f["kind"] or {k["kind"], f["kind"]} <= {"window", "door", "shopfront"})
               for k in keep):
            continue
        keep.append(f)
    OPEN = {"window", "door", "shopfront"}
    out = []
    for f in keep:                                       # a window inside a window: keep the outer one
        if f["kind"] in OPEN and any(g is not f and g["kind"] in OPEN and _share(f["box"], g["box"]) > 0.6
                                     and (g["box"][2] - g["box"][0]) * (g["box"][3] - g["box"][1]) > (f["box"][2] - f["box"][0]) * (f["box"][3] - f["box"][1])
                                     for g in keep):
            continue
        out.append(f)
    return out


def building(ref):
    """The building from the Catastro footprint and NOMAD's heights: candidate street fronts (runs of nearly straight
    footprint edges >= 6 m; the photo picks one later), floors, LiDAR roof."""
    p = json.load(open(PREMISES, encoding="utf-8"))
    rows = [r for r in p["rows"] if r[6] == ref]
    b = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))[ref]
    area = lambda r: abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:]))) / 2
    ring = max((poly[0] for poly in b["foot"]), key=area)           # the main piece (a footprint can have small extra pieces)
    if rows:
        app = app_premises(ref, b, ring, rows)
    else:
        app = city_only(ref, b)
    h = roof(b, ring)
    edges = list(zip(ring, ring[1:]))
    ang = lambda e: math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])
    runs, i = [], 0
    while i < len(edges):
        j = i
        while j + 1 < len(edges) and abs(math.remainder(ang(edges[j + 1]) - ang(edges[i]), 2 * math.pi)) < math.radians(12):
            j += 1
        a, c = edges[i][0], edges[j][1]
        if math.dist(a, c) >= 6:
            runs.append((round(math.dist(a, c), 2), a, c))
        i = j + 1
    runs = sides_across_notches(edges, runs)                 # A19: a side broken by a projecting bay is one side
    # A22: the outlines of the other buildings of the same block (same first 5 characters of the reference), to tell a
    # party wall from a street front
    allB = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))
    neigh = [max((p[0] for p in nb["foot"]), key=area) for r_, nb in allB.items() if r_ != ref and r_[:5] == ref[:5] and nb["foot"]]
    a, c = max(runs)[1:]
    return {"address": app["address"], "front_m": round(math.dist(a, c), 2), "front": [a, c], "runs": runs,
            "floors": int(h["floors"]), "roof_m": float(h["roof_p75"]), "roof_p50": float(h["roof_p50"]),
            "foot": ring, "parts": b["parts"], "app": app, "neighbours": neigh}


def sides_across_notches(edges, runs, turn=10.0, off=1.6, gap=2.0):
    """A19 (Alvaro on Diagonal 417, its street front marked on the map): THE SIDES OF A FOOTPRINT AS STRAIGHT LINES. The
    runs above join consecutive edges while they turn less than 12 degrees, so a bay standing 1,3 m out of the front
    (Diagonal 417's centre bay) cuts it into pieces under 6 m, and the front is never a candidate (417 was read on its
    8,66 m party wall instead of its 12,7 m front on the Diagonal). Here every edge at the same angle (within 10 degrees)
    and within 1,6 m of one line belongs to one side, as long as what they cover along it has no gap over 2 m; the line
    stands where most of their length lies (the facade plane, not the bay's face). A side found this way replaces the
    runs on its line only when it is at least 1,5 m longer, so footprints read well before keep their runs exactly."""
    ang = lambda e: math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])
    used, lines_ = set(), []
    for i in sorted(range(len(edges)), key=lambda i: -math.dist(*edges[i])):
        if i in used or math.dist(*edges[i]) < 1.0:
            continue
        p, q = edges[i]
        th = ang(edges[i])
        ux, uy = math.cos(th), math.sin(th)
        perp = lambda pt: (pt[0] - p[0]) * -uy + (pt[1] - p[1]) * ux
        along = lambda pt: (pt[0] - p[0]) * ux + (pt[1] - p[1]) * uy
        mem = [j for j, e in enumerate(edges) if math.dist(*e) > 0.05
               and abs(math.remainder(ang(e) - th, math.pi)) < math.radians(turn)
               and abs(perp(e[0])) <= off and abs(perp(e[1])) <= off]
        spans = sorted(sorted((along(edges[j][0]), along(edges[j][1]))) for j in mem)
        # the stretch along the line that holds the longest edge, without a gap over 2 m
        cover = [list(spans[0])]
        for s0, s1 in spans[1:]:
            if s0 - cover[-1][1] <= gap:
                cover[-1][1] = max(cover[-1][1], s1)
            else:
                cover.append([s0, s1])
        t0, t1 = next(cv for cv in cover if cv[0] - 1e-6 <= min(along(p), along(q)) and max(along(p), along(q)) <= cv[1] + 1e-6)
        mem = [j for j in mem if t0 - 1e-6 <= min(along(edges[j][0]), along(edges[j][1])) and max(along(edges[j][0]), along(edges[j][1])) <= t1 + 1e-6]
        used.update(mem)
        w = [math.dist(*edges[j]) for j in mem]
        d = [(perp(edges[j][0]) + perp(edges[j][1])) / 2 for j in mem]
        o_ = sorted(zip(d, w))
        half, acc, dmed = sum(w) / 2, 0.0, o_[0][0]
        for dv, wv in o_:                                     # the length-weighted median offset: the facade plane
            acc += wv
            if acc >= half:
                dmed = dv
                break
        pt = lambda t: (round(p[0] + ux * t - uy * dmed, 2), round(p[1] + uy * t + ux * dmed, 2))
        lines_.append((round(t1 - t0, 2), pt(t0), pt(t1), th, p, dmed))
    out = list(runs)
    for L, a, c, th, p, dmed in lines_:
        if L < 6:
            continue
        ux, uy = math.cos(th), math.sin(th)
        on = lambda r: abs(math.remainder(math.atan2(r[2][1] - r[1][1], r[2][0] - r[1][0]) - th, math.pi)) < math.radians(turn) and \
            all(abs((pt_[0] - p[0]) * -uy + (pt_[1] - p[1]) * ux - dmed) <= off for pt_ in (r[1], r[2]))
        same = [r for r in out if on(r)]
        if L >= max([r[0] for r in same] or [0]) + 1.5:
            out = [r for r in out if r not in same] + [(L, a, c)]
            print("side across notches: %.2f m (was %s)" % (L, [r[0] for r in same] or "not a side"))
    return out


def city_only(ref, b):
    """A building of the app's 3D city with no empty premises (A13, Alvaro: the building next to Diagonal 413). The same
    Catastro reference must be in the app's city tiles with the same use, dwellings and floors, and the address comes
    from the Catastro's own record (inputs.py address). It can be read and drawn, but NEVER approved or exported."""
    rec = None
    for t in sorted((PREMISES.parent / "city").glob("t_*.json")):
        rec = next((m for m in json.load(open(t, encoding="utf-8")).get("b", []) if m[0] == ref), None)
        if rec:
            break
    if rec is None:
        raise SystemExit("%s is neither an app premises nor a building of the app's 3D city: every facade must be a building of the app" % ref)
    floors = max([q["up"] or 0 for q in b["parts"]] or [0])
    if (rec[1], rec[2], rec[3]) != (b["use"], b["dwellings"], floors):
        raise SystemExit("the app's 3D city and the Catastro disagree on %s (use, dwellings, floors: %s vs %s): check before reading"
                         % (ref, rec[1:4], (b["use"], b["dwellings"], floors)))
    p = INPUT / "catastro/address" / f"{ref}.json"
    if not p.exists():
        raise SystemExit("no Catastro address for %s: run  .venv-gpu/Scripts/python \"Alvaro's files/3_facade/code/inputs.py\" %s" % (ref, ref))
    adr = json.load(open(p, encoding="utf-8"))["addresses"]
    app = {"ref": ref, "in_app": "3D city only: no empty premises, so it can be drawn but never approved or exported",
           "address": adr[0]["address"], "addresses": adr, "city": {"use": rec[1], "dwellings": rec[2], "floors": rec[3]},
           "door_utm": None, "door_to_footprint_m": None, "premises": 0, "catastro_use": b["use"], "catastro_dwellings": b["dwellings"]}
    print("NOMAD app: 3D city only (no empty premises); Catastro %s: same reference, use %s, %d dwellings, %d floors in both; "
          "Catastro addresses: %s" % (ref, b["use"], b["dwellings"], floors, ", ".join("%s (%d units)" % (x["address"], x["units"]) for x in adr)))
    return app


def app_premises(ref, b, ring, rows):
    """A building with empty premises in the app: the census door point must lie on the Catastro footprint."""
    row = rows[0]
    # THE SAME BUILDING IN THE APP AND IN THE CATASTRO (Alvaro, A02): same cadastral reference, and the app's door point
    # (census of premises, EPSG:25831 like the Catastro) must lie on this footprint, within 8 m (the tolerance Bhavini's
    # zoning step uses for census door points, which are not exact)
    door = (float(row[0]), float(row[1]))
    d_foot = 0.0 if inside(ring, *door) else min(_seg_dist(door, q0, q1) for q0, q1 in zip(ring, ring[1:]))
    app = {"ref": ref, "address": f"{row[2].title()} {row[3]}", "barri": row[4], "district": row[5], "zone": row[8],
           "door_utm": [round(door[0], 1), round(door[1], 1)], "door_to_footprint_m": round(d_foot, 1), "premises": len(rows),
           "catastro_use": b["use"], "catastro_dwellings": b["dwellings"]}
    print("NOMAD app: %s, %s (%s), zone %s, %d empty premises; Catastro %s: same reference, use %s; app door %.1f m from the footprint"
          % (app["address"], row[4], row[5], row[8], len(rows), ref, b["use"], d_foot))
    if d_foot > 8:
        raise SystemExit("the app's door point is %.1f m from the Catastro footprint of %s: not the same building, check before reading" % (d_foot, ref))
    return app


def _seg_dist(p, a, c):
    """distance (m) from point p to the segment a-c."""
    ax, ay, cx, cy = a[0], a[1], c[0], c[1]
    L2 = (cx - ax) ** 2 + (cy - ay) ** 2
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * (cx - ax) + (p[1] - ay) * (cy - ay)) / L2))
    return math.dist(p, (ax + t * (cx - ax), ay + t * (cy - ay)))


def roof(b, ring):
    """What Bhavini's heights.csv gave for one building (src/building/lidar_heights.py heights, same numbers): floors
    above ground (the Catastro building part with most floors) and the roof above the street from the LiDAR grids:
    street = median ground in the footprint's box + 25 m; roof = 50th / 75th percentile of building tops inside it."""
    floors = max((p["up"] or 0) for p in b["parts"]) if b["parts"] else 0
    a = np.array(ring)
    x0, x1, y0, y1 = int(a[:, 0].min()) - 25, int(a[:, 0].max()) + 26, int(a[:, 1].min()) - 25, int(a[:, 1].max()) + 26
    top, gnd, inn = [], [], []
    for x in range(x0, x1):
        for y in range(y0, y1):
            g = _cell(x + 0.5, y + 0.5, "gnd")
            if not math.isnan(g):
                gnd.append(g)
            if inside(ring, x + 0.5, y + 0.5):
                inn.append(1)
                t = _cell(x + 0.5, y + 0.5, "top")
                if not math.isnan(t):
                    top.append(t)
    if len(top) < 8 or len(gnd) < 8:
        raise SystemExit("no LiDAR under %s: run  .venv-gpu/Scripts/python \"Alvaro's files/3_facade/code/inputs.py\" %s" % (REF, REF))
    h = np.array(top) - float(np.median(gnd))
    print("building: %d floors above ground (Catastro); LiDAR roof p50 %.1f m, p75 %.1f m above the street; %d m2, roof cover %.2f"
          % (floors, np.percentile(h, 50), np.percentile(h, 75), len(inn), len(top) / max(len(inn), 1)))
    return {"floors": floors, "roof_p50": round(float(np.percentile(h, 50)), 1), "roof_p75": round(float(np.percentile(h, 75)), 1)}


def edges_of(img, win=None):
    """Candidate building edges (long vertical lines left and right of the centre, with their strength) and the
    roofline (median first non-sky row between the strongest pair).
    win = [x0, x1], the old straightened frame (as wide as the photo's bottom row; A02). The strongest pair, where the
    detection starts, is looked for inside it as before; the candidates for the true edges may lie anywhere left of
    its left third or right of its right third, because the facade can be wider than the old frame."""
    h, w = img.shape[:2]
    x0w, x1w = win if win else (0, w)
    ww = x1w - x0w
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    s = cv2.createLineSegmentDetector().detect(g)[0].reshape(-1, 4)
    v = s[(abs(s[:, 0] - s[:, 2]) < 4) & (abs(s[:, 1] - s[:, 3]) > 40)]
    acc = {}
    for x, l in zip(np.round((v[:, 0] + v[:, 2]) / 2 / 5) * 5, abs(v[:, 1] - v[:, 3])):
        acc[float(x)] = acc.get(float(x), 0) + float(l)
    L = {x: a for x, a in acc.items() if x0w <= x < x0w + 0.35 * ww}
    R = {x: a for x, a in acc.items() if x0w + 0.65 * ww < x <= x1w}
    allL = {x: a for x, a in acc.items() if x < x0w + 0.35 * ww}          # candidates: the whole picture
    allR = {x: a for x, a in acc.items() if x > x0w + 0.65 * ww}
    # A07: a photo with no strong vertical line in the frame's left or right third (Consell de Cent 161, Novell 88,
    # Alfons XII 37) stopped here; then the strongest line anywhere on that side is taken, or the frame's own side
    L, R = L or allL or {float(x0w): 1.0}, R or allR or {float(x1w): 1.0}
    left, right = max(L, key=L.get), max(R, key=R.get)
    L = allL or {float(left): L[left]}
    R = allR or {float(right): R[right]}
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    white = (hsv[..., 2] > 225) & (hsv[..., 1] < 30)         # white or grey sky (Bhavini)
    # A04 (Alvaro): a BLUE sky too (Font de Canyelles 78: the roofline was found in the sky): bright, blue hue
    # (OpenCV hue 85-130 of 180), not too saturated
    blue = white | ((hsv[..., 2] > 150) & (hsv[..., 0] >= 85) & (hsv[..., 0] <= 130) & (hsv[..., 1] < 170))

    def roof_rows(sky):
        tops = []
        for x in range(int(left) + 10, int(right) - 10, 3):
            run = np.convolve((~sky[:, x]).astype(int), np.ones(25, int), "valid")
            if run.max() >= 25:
                tops.append(int(np.argmax(run >= 25)))
        return tops
    # the white-sky roofline first, as before; the blue-sky one only when it lies clearly lower (more than 20 px): then
    # the white-sky search stopped in a blue sky. A pixel or two of 'blue' in a grey sky must not move the roofline,
    # because the detector reads a crop that starts from it (Diagonal 413 moved by 10 cm for 1 px).
    tops = roof_rows(white)
    tops_blue = roof_rows(blue)
    if tops and tops_blue and np.median(tops_blue) > np.median(tops) + 20:
        print("roofline: the sky is blue here; the top of the facade moves down from row %d to row %d"
              % (np.median(tops), np.median(tops_blue)))
        tops = tops_blue
    Lc = sorted(x for x, a in L.items() if a >= 0.25 * L[left])     # candidates: at least a quarter as strong as the strongest
    Rc = sorted(x for x, a in R.items() if a >= 0.25 * R[right])
    return Lc, Rc, int(left), int(right), int(np.median(tops))


def roof_rows_all(img):
    """A13: the roofline's row in every column of the straightened photo (the first 25 rows in a row that are not sky:
    white, grey or blue sky, or the empty paper around the straightened photo), None where there is no roof."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    sky = (((hsv[..., 2] > 225) & (hsv[..., 1] < 30))
           | ((hsv[..., 2] > 150) & (hsv[..., 0] >= 85) & (hsv[..., 0] <= 130) & (hsv[..., 1] < 170))
           | (np.abs(img.astype(int) - [241, 244, 244]).sum(2) < 25))
    out = []
    for x in range(img.shape[1]):
        run = np.convolve((~sky[:, x]).astype(int), np.ones(25, int), "valid")
        out.append(int(np.argmax(run >= 25)) if run.max() >= 25 else None)
    return out


def roof_step(rows, x, w=45, gap=8):
    """A13: how far (px) the roofline steps across column x: the roofline just left of it minus just right of it (the
    lower quarter of each side's rows, so a white pilaster read as sky in a few columns does not count). 0 if unknown."""
    l = [rows[c] for c in range(max(0, x - w), max(0, x - gap)) if rows[c] is not None]
    r = [rows[c] for c in range(min(len(rows), x + gap), min(len(rows), x + w)) if rows[c] is not None]
    if len(l) < 10 or len(r) < 10:
        return 0
    return round(float(np.percentile(l, 25) - np.percentile(r, 25)))


def floor_lines(gray, base, top, sz, n):
    """Floor lines from the facade's own horizontal edges (slabs, balcony edges), in metres via the LiDAR scale.
    Model (our assumption, typical of Barcelona blocks): ground floor g, first floor t, then n-2 floors of equal
    height s; the top floor must keep >= 2,6 m below the roof. Each line is then moved to the strongest edge within 0,4 m."""
    e = (np.abs(cv2.Sobel(gray.astype(float), cv2.CV_64F, 0, 1, ksize=3)) > 60).mean(1)
    prof = np.convolve(e, np.ones(5) / 5, "same")
    H = (base - top) * sz
    at = lambda z: prof[int(round(base - z / sz))] if 0 <= base - z / sz < len(prof) else 0
    memo = {}

    def near(z, r=0.3):
        k = round(z, 3)                                  # the same height is asked many times: remember it (speed only)
        if k not in memo:
            memo[k] = max(at(z + d) for d in np.arange(-r, r + 1e-6, sz))
        return memo[k]
    if n <= 1:
        return [0.0]
    # Bhavini's ranges first (Eixample-size floors), then lower floors (A02, Alvaro: ground from 2,8 m, first and upper
    # floors from 2,6 m, typical of post-war blocks; our assumption, not law). The old ranges are searched first, so
    # a facade that had an answer before keeps it when a lower one only ties.
    G = list(np.arange(3.5, 7.6, 0.1)) + list(np.arange(2.8, 3.45, 0.1))
    T = list(np.arange(3.0, 6.6, 0.1)) + list(np.arange(2.6, 2.95, 0.1))
    Sx = list(np.arange(2.9, 4.6, 0.05)) + list(np.arange(2.6, 2.86, 0.05))
    best = None
    for g in G:
        for t in T:
            for s in Sx:
                L = ([g, g + t] + [g + t + s * i for i in range(1, n - 2)])[:n - 1]
                if H - L[-1] < 2.6:
                    continue
                sc = sum(near(z) for z in L)
                if best is None or sc > best[0]:
                    best = (sc, L)
    if best is None:
        raise SystemExit("no floor lines fit: %d floors under a %.1f m facade. Check the floor count or the LiDAR height." % (n, H))
    out = [0.0]
    for z in best[1]:
        cand = np.arange(z - 0.4, z + 0.4 + 1e-6, sz)
        out.append(round(float(max(cand, key=at)), 2))
    return out


def refine(pil, found, lines, base, sz, sx, roof):
    """Three fixes after the first look.
    1. Trees and palms: asked for by name; their area is 'hidden', not 'no window'.
    2. Bay by bay: columns = where the upper floors' openings line up; each floor x column cell is cut out, enlarged and
       asked again for a balcony (iron or stone) and for a window / balcony door. A small close picture is read better.
    3. A cell hidden by a tree with no opening found takes the opening of the same column on the nearest floor that
       has one, marked inferred."""
    W = pil.width
    to_m = lambda b: [round((b[0] + OFFX) * sx, 2), round(max(0, (base - b[3]) * sz), 2), round((b[2] + OFFX) * sx, 2), round((base - b[1]) * sz, 2)]
    hidden = []
    for b, s in ask(pil, "tree. palm tree. leaves", 0.30):
        if (b[2] - b[0]) * (b[3] - b[1]) < 0.6 * W * pil.height:
            hidden.append({"box": [round(v, 1) for v in b], "m": to_m(b), "score": round(s, 2)})
    xs = sorted((((f["m"][0] + f["m"][2]) / 2, f) for f in found if f["floor"] >= 2 and f["kind"] in ("window", "door")), key=lambda t: t[0])
    cols = []                                            # columns from floors >= 2 (the first floor is often wider bays)
    for x, f in xs:
        if cols and x - cols[-1]["xs"][-1] < 1.2:
            cols[-1]["xs"].append(x); cols[-1]["f"].append(f)
        else:
            cols.append({"xs": [x], "f": [f]})
    cols = [c for c in cols if len(c["xs"]) >= 2]
    for c in cols:
        c["x0"] = float(np.median([f["m"][0] for f in c["f"]])); c["x1"] = float(np.median([f["m"][2] for f in c["f"]]))
    n = len(lines)
    tops = lines[1:] + [roof]
    added = 0
    for fl in range(2, n):
        for c in cols:
            m0, m1 = max(0, c["x0"] - 0.6), min((W + OFFX) * sx, c["x1"] + 0.6)
            px0, px1 = max(0, int(m0 / sx - OFFX)), min(W, int(m1 / sx - OFFX))
            py0, py1 = int(base - tops[fl] / sz), int(base - lines[fl] / sz) + 8
            cell = pil.crop((px0, py0, px1, py1))
            k = max(1, int(240 / max(1, cell.height)))
            big = cell.resize((cell.width * k, cell.height * k))
            back = lambda b: [b[0] / k + px0, b[1] / k + py0, b[2] / k + px0, b[3] / k + py0]
            have = [f for f in found if f["floor"] == fl and min(f["m"][2], m1) - max(f["m"][0], m0) > 0.3]
            if fl < n - 1 and not any(f["kind"] == "balcony" for f in have):     # top floor (attic): its own pattern
                got = ask(big, "balcony. stone balustrade. curved balcony. balcony railing", 0.30)
                if got:
                    b, s = max(got, key=lambda t: t[1]); b = back(b)
                    low = b[3] > py1 - 0.35 * (py1 - py0)              # stands on the floor: bottom in the lowest third
                    alone = not any(g["kind"] == "balcony" and _share(b, g["box"]) > 0.3 for g in found)
                    if (b[3] - b[1]) * sz < 3.5 and low and alone:      # a balcony, not the whole cell or the parapet
                        found.append({"kind": "balcony", "score": round(s, 2), "box": [round(v, 1) for v in b], "m": to_m(b),
                                      "floor": fl, "by": "bay check"}); added += 1
            if not any(f["kind"] in ("window", "door") for f in have):
                got = ask(big, "window. balcony door. french window", 0.30)
                if got:
                    b, s = max(got, key=lambda t: t[1]); b = back(b)
                    found.append({"kind": "window", "score": round(s, 2), "box": [round(v, 1) for v in b], "m": to_m(b),
                                  "floor": fl, "by": "bay check"}); added += 1
                    continue
                cbox = [px0, py0, px1, py1]
                cov = max([_share(cbox, h_["box"]) for h_ in hidden] or [0])
                if cov > 0.3:                                        # hidden by a tree: copy the column's nearest floor
                    near = sorted(((abs(f["floor"] - fl), f) for f in c["f"] if f["floor"] != fl), key=lambda t: t[0])
                    if near:
                        g = near[0][1]; dz = lines[fl] - lines[g["floor"]]
                        m = [g["m"][0], round(g["m"][1] + dz, 2), g["m"][2], round(g["m"][3] + dz, 2)]
                        found.append({"kind": g["kind"], "score": 0, "box": [g["box"][0], g["box"][1] - dz / sz, g["box"][2], g["box"][3] - dz / sz],
                                      "m": m, "floor": fl, "inferred": True, "by": "hidden by a tree: copied from floor %d" % g["floor"]})
                        added += 1
    print("bay check: %d columns, %d added; %d tree areas" % (len(cols), added, len(hidden)))
    return hidden


def axis_of(cs, cap=None):
    """A05: the mirror axis of a set of opening centres (px or m): the position that maps them best onto each other
    (the same search symmetry() does, Bhavini's method), searched between the outermost centres. An opening with no
    partner (a neighbour's window, a false detection) costs at most `cap` (default: a tenth of the spread), so it cannot
    pull the axis (Font de Canyelles 78: a neighbour's window had moved it by one column)."""
    cs = sorted(cs)
    span = cs[-1] - cs[0]
    cap = cap if cap is not None else 0.1 * span
    steps = np.linspace(cs[0] + 0.25 * span, cs[-1] - 0.25 * span, 400)
    return float(min(steps, key=lambda a: sum(min(min(abs(2 * a - c - d) for d in cs), cap) for c in cs)))


def read():
    global OFFX
    info = building(REF)
    img = cv2.imread(str(D / "straight.jpg"))
    st = json.load(open(D / "straight.json", encoding="utf-8"))
    Lc, Rc, left0, right0, top = edges_of(img, st.get("win"))
    # DETECTION always on the crop between the strongest edge lines (stable: the same picture gives the same boxes);
    # the true edges only change the measuring (OFFX = pixels between the true left edge and the crop's left)
    y0c = max(0, top - 15)                                     # no sky above the roofline
    crop = img[y0c:, left0:right0]; top -= y0c
    pil = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
    whole = [(0, 0), (pil.width, 0), (pil.width, pil.height), (0, pil.height)]
    found = clean(detect(pil), whole)
    # street level: the bottom of the ground-floor doors and shopfronts, but only those standing in the lowest fifth of
    # the photo (the straightened photo ends at the pavement); a "shopfront" found higher up is a mistake and is dropped
    low = 0.80 * pil.height
    found = [f for f in found if f["kind"] not in ("door", "shopfront") or f["box"][3] >= low]
    ground = [f["box"][3] for f in found if f["kind"] in ("door", "shopfront")]
    base = int(np.median(ground)) if ground else pil.height - 1
    # which footprint side is in the photo: the side whose width and height have the photo's proportions. The height is
    # the side's OWN LiDAR facade top when the LiDAR sees a street in front of it (A13, Diagonal 415: its Diagonal front,
    # 12,18 m x 30,5 m, and its back on C/ Paris, 11,07 m x 18,2 m, are nearly as wide, so the whole building's roof,
    # 32,7 m, could not tell them apart); otherwise the whole building's roof, as before (enough to tell 21 m from 38 m)
    def side_h(r):
        # read only over the Catastro part standing on that side (A02), as the height is read below: a taller part
        # behind the facade must not lift it (Font de Canyelles 78: 4 floors on the street, 5 and 6 behind).
        # None where the LiDAR sees no street in front of the side.
        fp_ = front_parts(info["parts"], r[1], r[2])
        keep_ = (lambda x, y: any(inside(p["ring"], x, y) for p in fp_)) if fp_ else None
        h_ = front_heights(r[1], r[2], info["foot"], keep_)
        return h_["front_top_m"] if h_ else None
    fit = lambda r, H_: abs(math.log(r[0] / (right0 - left0) / (H_ / (base - top))))
    # A19 (Diagonal 417 was read on its 11,44 m back side, where the Catastro part has 1 floor of 7): a side where the
    # Catastro part standing on it has less than half the building's floors is a back yard or a low annex, not the facade
    def tall_enough(r):
        fp_ = front_parts(info["parts"], r[1], r[2])
        return not fp_ or max(p["floors"] for p in fp_) >= 0.5 * info["floors"]

    # A22 (Diagonal 411 read on its 19,41 m side along Diagonal 413, as 417 had been on its wall with 415): A PARTY WALL
    # IS NOT A FACADE. A side whose points (every 0,5 m) lie within 0,6 m of another building's outline in the block, over
    # most (60 %) of its length, is shared with a neighbour, and the photo cannot show it
    # ... AND a building stands right behind it: the LiDAR's building roof 1-4 m beyond the side, over half the strip or
    # more, 6 m or more above the ground (Diagonal 413's roof behind 411's shared wall). The Catastro's outlines alone
    # are not enough: a small parcel overlaps Avila 91's street front in the data, another runs along Sortidor 4's
    gnd_ = [v for r_ in info["runs"] for _, v in strip(r_[1], r_[2], info["foot"], 1.0, 6.0, "gnd")]
    ground_ = float(np.median(gnd_)) if gnd_ else None

    def party_wall(r):
        L_, p0, p1 = r
        pts_ = [(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t) for t in np.linspace(0.05, 0.95, max(3, int(L_ / 0.5)))]
        near = sum(1 for q in pts_ if any(min(_seg_dist(q, s0, s1) for s0, s1 in zip(nr, nr[1:])) <= 0.6 for nr in info.get("neighbours") or []))
        if near < 0.6 * len(pts_) or ground_ is None:
            return False
        tops_ = [v - ground_ for _, v in strip(p0, p1, info["foot"], 1.0, 4.0, "top", end=0.5)]
        expected = max(1, len(np.arange(0.5, L_ - 0.5 + 1e-6, 0.5)) * len(np.arange(1.0, 4.0 + 1e-6, 0.5)))
        return len(tops_) >= 0.5 * expected and float(np.median(tops_)) >= 6.0
    walls = [r for r in info["runs"] if party_wall(r)]
    cand = [r for r in info["runs"] if tall_enough(r) and r not in walls] or info["runs"]
    if walls:
        print("party walls left out (shared with a neighbour's outline): %s" % [r[0] for r in walls])
    if len(cand) < len(info["runs"]) - len(walls):
        print("sides left out (their Catastro part has under half the floors): %s" % [r[0] for r in info["runs"] if r not in cand and r not in walls])
    L, a, c = min(cand, key=lambda r: fit(r, info["roof_m"]))                    # as before: the whole building's roof
    # the sides compared FAIRLY: only when the side chosen has a street the LiDAR sees, it is chosen again among the
    # sides that have one, each with its own height (sides without a street keep the choice above: Font de Canyelles
    # 78 and Avila 91 read as before)
    if side_h((L, a, c)) is not None:
        streets = [(r, side_h(r)) for r in cand]
        streets = [(r, h_) for r, h_ in streets if h_ is not None]
        L, a, c = min(streets, key=lambda rh: fit(rh[0], rh[1]))[0]
    info.update(front_m=L, front=[a, c])
    # CROSS-CHECK THE STREET FRONT (A09, Alvaro: "always crosscheck the CAT and Catastro info"): for every side of the
    # Catastro footprint, the LiDAR pavement in front of it (1-4 m) and the NOMAD app's door. A side with pavement and the
    # door close is a street front; the side chosen from the photo is flagged when it has neither and another has both.
    # (A warning, not a switch: Avila 91's right side shows no pavement either, hidden by cars or a narrow pavement.)
    door = info["app"]["door_utm"]                             # None for a 3D-city-only building (A13): pavement only
    sides = []
    for L_, a_, c_ in info["runs"]:
        sides.append({"m": L_, "pavement": len(strip(a_, c_, info["foot"], 1.0, 4.0, "gnd")),
                      "door_m": round(_seg_dist(door, a_, c_), 1) if door else None, "used": (a_, c_) == (a, c)})
    street = [s_ for s_ in sides if s_["pavement"] >= 20 and (s_["door_m"] is None or s_["door_m"] <= 3)]
    used = next(s_ for s_ in sides if s_["used"])
    info["sides"] = sides
    if street and used not in street and used["pavement"] < 5:
        best = max(street, key=lambda s_: s_["pavement"])
        print("! FRONT: the side used (%.2f m) has no pavement in front (app door %s m away); the side of %.2f m has "
              "%d pavement points (app door %s m away): the photo may show another side, or the wrong edges were taken"
              % (used["m"], used["door_m"], best["m"], best["pavement"], best["door_m"]))
        info["front_warning"] = best
    # the app's door should be on the street front we read (a corner building has two fronts: say which one)
    if door:
        info["app"]["door_to_front_m"] = round(_seg_dist(door, a, c), 1)
        if info["app"]["door_to_front_m"] > 8 and info["app"]["door_to_footprint_m"] > 0:   # a point inside the footprint is
            # the census's point for the parcel, not the door (Sortidor 4: 13 m inside), so it says nothing about the side
            print("! the app's door is %.1f m from this street front: the photo may show another side of the building"
                  % info["app"]["door_to_front_m"])
    # FLOORS of the facade = the Catastro part on this street front (A02); the tallest part may stand further back
    fp = front_parts(info["parts"], a, c)
    if fp:
        n_front = max(p["floors"] for p in fp)
        if n_front != info["floors"]:
            print("floors: %d on the street front (Catastro part along the facade), %d in the tallest part behind it"
                  % (n_front, info["floors"]))
        info["floors"] = n_front
    keep = (lambda x, y: any(inside(p["ring"], x, y) for p in fp)) if fp else None
    # HEIGHT, measured where the facade is: street = pavement in front; facade top = the front wall's top (cornice),
    # read only over the front part (A02), so a taller part close behind the facade does not lift it
    fh = front_heights(a, c, info["foot"], keep)
    H_c = fh["front_top_m"] if fh else info["roof_m"]
    info["lidar_front"] = fh
    pxm = (base - top) / H_c                                   # px per metre, up the facade (LiDAR)
    # EDGES: of the candidate lines, the pair whose width equals the Catastro front at that same scale
    # A02 (Alvaro): the facade must hold the openings found on it. With the whole-width photo there are more candidate
    # lines (neighbours' edges too); a pair that leaves out more than 10 % of the openings found is not this facade.
    cx_ = [left0 + (f["box"][0] + f["box"][2]) / 2 for f in found if f["kind"] in ("window", "door", "shopfront")]
    holds = lambda l, r: not cx_ or sum(1 for x in cx_ if l <= x <= r) >= 0.9 * len(cx_)
    pairs = [(abs((r - l) / pxm - L), l, r) for l in Lc for r in Rc if r - l > 0.5 * (right0 - left0) and holds(l, r)]
    err, left, right = min(pairs) if pairs else (0.0, left0, right0)
    # The wider photo only when it is needed (A02): if a pair inside the old frame (as wide as the photo's bottom row)
    # gives the Catastro width within the method's 3 %, keep it, as before; look outside it only when no pair inside
    # fits, i.e. the facade really is wider than the old frame.
    x0w, x1w = st.get("win") or (0, img.shape[1])
    inner = [p for p in pairs if p[1] >= x0w and p[2] <= x1w and p[0] <= 0.03 * L]
    if inner:
        err, left, right = min(inner)
    elif pairs:
        print("no pair of edges inside the old frame fits the Catastro width: using the whole photo")
    # EDGES FROM THE SYMMETRY AXIS (A05, Alvaro): when no pair of lines in the photo gives the Catastro width within 3 %
    # (Font de Canyelles 78: the photo does not reach the ends of the 18 m front), the facade's width in pixels comes
    # from the scale up (LiDAR height: Catastro width x px per metre), centred on the mirror axis of the windows found
    # on the upper floors. This is an assumption (the facade is centred on its windows' axis), marked as such; the 3 %
    # check cannot test it, because the two scales are then the same by construction.
    info["edges_from"] = "photo lines at the Catastro width"
    # EDGES WHERE THE ROOFLINE STEPS (A13, Diagonal 415: between a taller and a lower neighbour). A building's own edge
    # is where its roofline meets a neighbour of another height. When NEITHER edge of the pair chosen has the roofline
    # stepping (by 1,5 m or more), the pair may be two lines inside the street front (Diagonal 415: a pilaster of
    # Diagonal 413 and 415's own mullion pilaster); if another pair steps at BOTH ends and is within 10 % of the Catastro
    # width (a straightened photo can be a few % off in width), that pair is the building. The 3 % check still says
    # whether the two scales agree. A facade whose neighbours are as tall (no step) reads exactly as before.
    rr = roof_rows_all(img)
    stepped = lambda x: abs(roof_step(rr, int(x))) >= 1.5 * pxm
    # A22 (Diagonal 411: no pair within 3 %, so its width would be assumed around a mirror axis drawn from Diagonal 409's
    # windows; its own edges, where the roofline steps at both ends, are 11 % off the scale): with no pair within 3 %,
    # a pair where the roofline steps at both ends, within 15 % of the Catastro width, is the building
    tol_ = 0.15 if err > 0.03 * L else 0.10
    if pairs and (err > 0.03 * L or (not stepped(left) and not stepped(right))):
        both = [p for p in pairs if p[0] <= tol_ * L and stepped(p[1]) and stepped(p[2])]
        if both:
            err0, l0_, r0_ = err, left, right
            err, left, right = min(both)
            info["edges_from"] = "photo lines where the roofline steps, within 10 % of the Catastro width"
            info["edges_how"] = {"not_the_building": [int(l0_), int(r0_)], "steps_px": [roof_step(rr, int(left)), roof_step(rr, int(right))]}
            print("edges: the pair %d-%d px (width off by %.2f m) has no roofline step at either end; the pair %d-%d px, "
                  "where the roofline steps at both ends (%d and %d px), is the building (width off by %.2f m)"
                  % (l0_, r0_, err0, left, right, roof_step(rr, int(left)), roof_step(rr, int(right)), err))
    # A19 (Diagonal 417: a tree hides its whole left side up to the sky, so the pair that fits the scale best took its
    # left edge 2 m inside Diagonal 415): AN EDGE UNDER A TREE, FROM THE GROUND FLOOR. When the roofline cannot be read
    # on one side (a tree all the way up) while it steps at the other edge (1,5 m or more), that side's edge is where the
    # ground floor stops being this facade's wall: from the outermost ground-floor opening on that side outwards, the
    # first column whose colour (ground floor band, 0,4 m above the street to 2,4 m) is more than 25 Lab units from the
    # facade's own wall there. The width then comes from the Catastro across that pair, and the 3 % check says whether
    # the two scales agree.
    if pairs and info["edges_from"] == "photo lines at the Catastro width":
        hsv_ = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        leafy = lambda x: rr[int(x)] is None or rr[int(x)] < 5 or ((hsv_[max(0, rr[int(x)]):rr[int(x)] + 30, int(x), 0] >= 30) &
                                                                    (hsv_[max(0, rr[int(x)]):rr[int(x)] + 30, int(x), 0] <= 90) &
                                                                    (hsv_[max(0, rr[int(x)]):rr[int(x)] + 30, int(x), 1] > 35)).mean() > 0.3
        lab_ = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(float)
        street_row = y0c + base
        b0, b1 = int(street_row - 2.4 * pxm), int(street_row - 0.4 * pxm)
        boxes_ = [(left0 + f["box"][0], left0 + f["box"][2]) for f in found if f["kind"] in ("door", "shopfront")]
        for side_, x_side, x_other in (("left", left, right), ("right", right, left)):
            if not (leafy(x_side) and stepped(x_other)) or not boxes_ or b1 - b0 < 5:
                continue
            # the facade's own ground-floor wall: the band between its openings (inside the pair, no opening there)
            free_ = np.zeros(img.shape[1], bool)
            free_[int(min(x0_ for x0_, _ in boxes_)):int(max(x1_ for _, x1_ in boxes_))] = True
            for x0_, x1_ in boxes_:
                free_[int(x0_):int(x1_)] = False
            if free_.sum() < 5:
                continue
            wall_ = np.median(lab_[b0:b1][:, free_].reshape(-1, 3), 0)
            start = int(min(x0_ for x0_, _ in boxes_)) if side_ == "left" else int(max(x1_ for _, x1_ in boxes_))
            step_ = -1 if side_ == "left" else 1
            x = start + step_ * max(2, int(0.1 * pxm))           # just outside the opening's frame
            limit = None
            while 0 < x < img.shape[1] - 1 and abs(x - start) < 3.0 * pxm:
                col = lab_[b0:b1, x - 1:x + 2].reshape(-1, 3).mean(0)
                if np.linalg.norm(col - wall_) > 25:
                    limit = x
                    break
                x += step_
            if limit is not None:
                old_ = (left, right)
                left, right = (limit, right) if side_ == "left" else (left, limit)
                err = abs((right - left) / pxm - L)
                info["edges_from"] = "photo lines; the %s edge under a tree, where the ground floor's wall ends" % side_
                info["edges_how"] = {"not_the_building": [int(v) for v in old_], "ground_floor_edge": int(limit)}
                print("edges: a tree hides the %s side's roofline; the ground floor's wall ends at %d px: edges %d-%d px "
                      "(the pair %d-%d fitted the scale)" % (side_, limit, left, right, old_[0], old_[1]))
    # A19: edges a person checked on the photo (3_facade/input/corrections/<ref>.json) win, with their source
    chk = corrections().get("edges_px")
    if chk:
        left, right = chk["value"]
        err = abs((right - left) / pxm - L)
        info["edges_from"] = "checked by a person: " + chk["source"]
        print("edges: %d-%d px, checked by a person" % (left, right))
    # A27 (Alvaro on Pujades 123: "the left edge is the clear brown-to-white change, and the Catastro width gives the
    # right edge"; the photo does not reach the facade's right end and the roofline does not step): ONE EDGE A PERSON
    # NAMED, FOUND BY COLOUR. Corrections "one_edge": {"side": "left" or "right", "near_px": x}: that edge is the
    # strongest change of the facade's colour over its height (Lab, 0,4 m strips either side) within 0,5 m of x; the other
    # edge is the Catastro width away at the LiDAR scale. The 3 % check cannot test it (the width comes from the scale up).
    chk1 = corrections().get("one_edge")
    if chk1 and not chk:
        side1, near1 = chk1["value"]["side"], chk1["value"]["near_px"]
        lab1 = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(float)
        ya, yb = y0c + top + int(0.1 * (base - top)), y0c + base - int(0.1 * (base - top))
        prof1 = lab1[ya:yb].mean(0)
        sw1 = max(3, int(0.4 * pxm))
        ce1 = lambda x: float(np.linalg.norm(prof1[x - sw1:x].mean(0) - prof1[x:x + sw1].mean(0))) if sw1 <= x < img.shape[1] - sw1 else 0.0
        # (A29: an edge a person DREW, "exact", is where it was drawn; one they only named is searched by colour)
        xe = int(round(near1)) if chk1["value"].get("exact") else max(range(int(near1 - 0.5 * pxm), int(near1 + 0.5 * pxm)), key=ce1)
        w1 = L * pxm
        left, right = (xe, xe + w1) if side1 == "left" else (xe - w1, xe)
        err = 0.0
        info["edges_from"] = ("checked by a person (%s): the %s edge where the facade's colour changes (%d px, %.0f Lab); the "
                              "other the Catastro width away at the LiDAR scale" % (chk1["source"], side1, xe, ce1(xe)))
        print("edges: the %s edge where the colour changes, %d px (%.0f Lab, a person's check); the other %d px, the Catastro "
              "width %.2f m at the LiDAR scale (the 3 %% check cannot test this)" % (side1, xe, ce1(xe), right if side1 == "left" else left, L))
    # A22 (Diagonal 411: no pair fits; its right edge steps against 413, but on its left Diagonal 409's white top is read
    # as sky and its edge line lies outside the candidates): ONE SURE EDGE, THE OTHER BY COLOUR. With no pair within 3 %
    # and the roofline stepping (1,5 m or more) at exactly one strong line, the other edge is the strongest change of the
    # facade's colour over its whole height (Lab, 0,4 m strips either side), at the Catastro width (within 15 %) from it
    if err > 0.03 * L and info["edges_from"] == "photo lines at the Catastro width" and not chk and not chk1:
        lab_c =cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(float)
        y_a, y_b = y0c + top + int(0.1 * (base - top)), y0c + base - int(0.1 * (base - top))
        prof_c = lab_c[y_a:y_b].mean(0)
        sw = max(3, int(0.4 * pxm))
        def colour_edge(x):
            if x - sw < 0 or x + sw >= img.shape[1]:
                return 0.0
            return float(np.linalg.norm(prof_c[x - sw:x].mean(0) - prof_c[x:x + sw].mean(0)))
        # every line where the roofline steps may be the sure edge; its partner is the strongest colour change at the
        # Catastro width from it; the combination with the strongest colour change wins (Diagonal 409's attic set-backs
        # step too, but no colour change stands at 10,7 m from them)
        w_ = L * pxm
        combos = []
        for side_, xs_ in (("right", [x for x in Rc if stepped(x)]), ("left", [x for x in Lc if stepped(x)])):
            for x_s in xs_:
                span = range(int(x_s - 1.15 * w_), int(x_s - 0.85 * w_)) if side_ == "right" else range(int(x_s + 0.85 * w_), int(x_s + 1.15 * w_))
                b_ = max(span, key=colour_edge, default=None)
                if b_ is not None:
                    combos.append((colour_edge(b_), side_, int(x_s), b_))
        if combos:
            ce_, side_, x_s, best_ = max(combos)
            if ce_ >= 15:
                left, right = (best_, int(x_s)) if side_ == "right" else (int(x_s), best_)
                err = abs((right - left) / pxm - L)
                info["edges_from"] = "photo: the roofline steps at the %s edge; the other edge where the facade's colour changes" % side_
                print("edges: the roofline steps at %d px (%s); the facade's colour changes most at %d px (%.0f Lab): edges %d-%d px"
                      % (x_s, side_, best_, colour_edge(best_), left, right))
    up_c = [left0 + (f["box"][0] + f["box"][2]) / 2 for f in found if f["kind"] == "window" and f["box"][3] < 0.8 * pil.height]
    if err > 0.03 * L and len(up_c) >= 4 and info["edges_from"] == "photo lines at the Catastro width":
        half = L * pxm / 2
        # the first look covered only the middle of the photo: look again over the whole width the facade can cover
        # (the facade's width either side of the first guess), so the axis is found from ALL its window columns
        g0 = axis_of(up_c)
        wx0, wx1 = max(0, int(g0 - 2 * half)), min(img.shape[1], int(g0 + 2 * half))
        wide = Image.fromarray(cv2.cvtColor(img[y0c:, wx0:wx1], cv2.COLOR_BGR2RGB))
        w_all = [wx0 + (o["box"][0] + o["box"][2]) / 2 for o in clean(detect(wide, {"window": ASK["window"]}),
                                                                   [(0, 0), (wide.width, 0), (wide.width, wide.height), (0, wide.height)])
                 if o["box"][3] < 0.8 * wide.height]
        ax_px = axis_of(w_all) if len(w_all) >= 4 else g0
        print("mirror axis of the windows: first look %d px, whole width %d px (%d windows)" % (g0, ax_px, len(w_all)))
        left, right, err = ax_px - half, ax_px + half, 0.0
        info["edges_from"] = "ASSUMED: Catastro width at the LiDAR scale, centred on the windows' mirror axis"
        print("edges: no pair of lines fits the Catastro width; the facade (%.1f m = %d px at the LiDAR scale) is centred "
              "on the windows' mirror axis (x = %d px). Assumed, not measured." % (L, 2 * half, ax_px))
    left, right = int(left), int(right)
    sx = L / (right - left)                                    # m per px across (Catastro)
    sz = 1 / pxm                                               # m per px up (LiDAR)
    OFFX = left0 - left
    # (A22: also when the first window sticks out past the building's edges by more than 10 % of its width: Diagonal 411's
    # reached 150 px into Diagonal 409, and 409's windows were read as 411's)
    if right0 - left0 < 0.85 * (right - left) or left0 < left - 0.1 * (right - left) or right0 > right + 0.1 * (right - left):
        # the strongest lines were inside the facade (a pilaster, a bay edge): part of the facade was never searched.
        # Search again between the true edges; street level and the up scale follow the new detections.
        print("detection crop %d px < 85 %% of the facade %d px: searching the whole facade again" % (right0 - left0, right - left))
        left0, right0, OFFX = left, right, 0
        crop = img[y0c:, left:right]
        pil = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
        whole = [(0, 0), (pil.width, 0), (pil.width, pil.height), (0, pil.height)]
        found = [f for f in clean(detect(pil), whole) if f["kind"] not in ("door", "shopfront") or f["box"][3] >= 0.80 * pil.height]
        ground = [f["box"][3] for f in found if f["kind"] in ("door", "shopfront")]
        base = int(np.median(ground)) if ground else pil.height - 1
        pxm = (base - top) / H_c
        sx, sz = L / (right - left), 1 / pxm
    # A28 (Alvaro: "the roofline and the ground line should be completely horizontal (unless the street has a slope, then
    # the ground line is not, but the roofline always is); that should always be done when straightening"): LEVEL THE
    # PHOTO ON THE BUILDING'S OWN FRONT. A front photographed at an angle keeps its horizontals converging after the
    # verticals are made vertical (Pujades 123: +6,2 deg at the roofline, -6,6 deg at the street). Measured between the
    # edges just found, street to roofline (the whole photo misleads: neighbours, street, sky; 28 Nov, a first try on it
    # found 18,6 deg on Diagonal 413, whose front is level). Over 1 deg, straight.jpg is levelled for good (each column
    # stretched up or down, nothing moves across, so the edges stay), a person's marks move with it, and the read
    # starts again on the levelled photo. A sloping street stays sloping: it is not a line of the front.
    global LEVELLED
    hold = corrections().get("level")                   # A28 (Alvaro, 28 Nov): "restore them for now" (Sortidor 4,
    if hold and hold["value"] == "hold":                # Diagonal 417 and 411 read worse once levelled, until fixed)
        print("level: on hold for this building (%s)" % hold["source"])
    elif not LEVELLED:
        lev = measure_level(img, left, right, y0c + top - 20, y0c + base + 5)
        if lev and max(abs(t_) for t_ in lev["tilt_deg"]) > 1.0:
            print("level: the front's horizontals tilt %+.1f deg at the roofline and %+.1f deg at the street (%d lines): "
                  "straight.jpg levelled, read again" % (lev["tilt_deg"][0], lev["tilt_deg"][1], lev["lines"]))
            apply_level(lev)
            LEVELLED = True
            return read()
        if lev:
            print("level: the front's horizontals within 1 deg (%+.1f / %+.1f deg): the photo is left as it is" % tuple(lev["tilt_deg"]))
    # A24 (Alvaro's marks on Diagonal 411, marks.py): FLOOR LINES A PERSON DREW. With one line more than the floors
    # inside the facade, the top one is the cornice, and the scale up runs from the street to it at the LiDAR front
    # height (Diagonal 411: the roofline read at row 722 crossed the attic windows, its crown taken for sky; Alvaro's
    # cornice, row 669, makes the two scales agree within 3,5 % instead of 6 %)
    chk_l = corrections().get("floor_lines_px")
    rows_p = sorted(chk_l["value"], reverse=True) if chk_l else []
    if len(rows_p) == info["floors"]:
        top = int(round(rows_p[-1])) - y0c
        pxm = (base - top) / H_c
        sz = 1 / pxm
        err = abs((right - left) / pxm - L)
        print("the cornice a person drew (row %d): the scale up is %.4f m per px" % (rows_p[-1], sz))
    # SLOPING STREET (A04, Alvaro's drawing of Font de Canyelles 78): the roofline and the floor lines are horizontal,
    # the street may not be. Its slope along the facade comes from the LiDAR pavement strip (a straight line fitted along
    # it). Every height is then measured from the street at the facade's MIDDLE (where the LiDAR street level is), the
    # street line slopes by that much, and shopfronts and doors go down to it. A drop under 0,5 m over the facade counts
    # as flat, as before (our assumption: about the method's floor tolerance), so flat streets read exactly as before.
    st_pts = strip(a, c, info["foot"], 1.0, 4.0, "gnd")
    k = float(np.polyfit([p[0] for p in st_pts], [p[1] for p in st_pts], 1)[0]) if len(st_pts) >= 5 else 0.0
    lr = left_right(REF, [a, c])
    k_lr = k if list(lr[0]) == list(a) else -k             # rise per metre to the RIGHT, as seen from the street
    info["street"] = {"slope_pct": round(100 * k_lr, 1), "drop_m": round(abs(k_lr) * L, 2), "k": 0.0, "x_ref": round(L / 2, 2)}
    if abs(k_lr) * L > 0.5:
        info["street"]["k"] = round(k_lr, 4)
        # A05 (Alvaro): floor 0 is where the windows' mirror axis meets the street (the entrance is there), not the
        # facade's middle. Heights are measured from the street at x_ref = that axis.
        wx = [((f["box"][0] + f["box"][2]) / 2 + OFFX) * sx for f in found if f["kind"] == "window" and f["box"][3] < 0.8 * pil.height]
        x_ref = axis_of(wx) if len(wx) >= 4 else L / 2
        info["street"]["x_ref"] = round(x_ref, 2)
        H_c = H_c - k_lr * (x_ref - L / 2)                   # the facade top above the street AT the axis
        # the street's row at x_ref, from the ground-floor doors and shopfronts: each one's bottom, moved to x_ref along
        # the sloping street
        mids = [f["box"][3] + k_lr * (((f["box"][0] + f["box"][2]) / 2 + OFFX) * sx - x_ref) / sz
                for f in found if f["kind"] in ("door", "shopfront")]
        if mids:
            base = int(np.median(mids))
            pxm = (base - top) / H_c
            sz = 1 / pxm
            if info["edges_from"].startswith("ASSUMED"):        # A05: an assumed width follows the new scale up
                c_ = (left + right) / 2
                left, right = int(c_ - L * pxm / 2), int(c_ + L * pxm / 2)
                sx, OFFX = L / (right - left), left0 - left
        print("sloping street: %.1f %% along the facade, %.2f m from one end to the other (LiDAR); heights from the street "
              "where the windows' mirror axis meets it (x = %.2f m)" % (100 * k_lr, abs(k_lr) * L, x_ref))
    info["roof_m"] = H_c
    # THE 3 % CHECK of the method (facade_workflow.md step 3), now enforced (A02): the scale across (Catastro width) and
    # the scale up (LiDAR height) must agree within 3 %; if not, the reading is not a measurement: "check on site"
    gap = abs(sx / sz - 1)
    info["scales_agree"] = gap <= 0.03
    if info["edges_from"].startswith("ASSUMED"):
        print("  (the 3 %% check cannot test this facade: its width was set from the scale up)")
    if not info["scales_agree"]:
        print("! NOT RELIABLE: the scale across (Catastro width) and up (LiDAR height) differ by %d %% (the method allows 3 %%). "
              "Check on site or use another photo; do not approve this facade." % round(100 * gap))
    # COVERAGE (A02): does the photo show the whole street front? Share of the facade's width that is real photo (not
    # background) along the street and at the top. Under 98 %: part of the facade is not in this photo.
    mask = cv2.imread(str(D / "straight_mask.png"), cv2.IMREAD_GRAYSCALE)
    cover = {}
    if mask is not None:
        for name, row in (("street", y0c + base - 3), ("top", y0c + top + 3)):
            r = mask[min(max(row, 0), mask.shape[0] - 1), left:right]
            cover[name] = round(float((r > 0).mean()), 2) if r.size else 0.0
        if min(cover.values()) < 0.98:
            print("! the photo does not show the whole street front: %d %% at the street, %d %% at the top. "
                  "Openings in the missing part are not read: check this facade or use another photo."
                  % (100 * cover["street"], 100 * cover["top"]))
    info["cover"] = cover
    ks = info["street"]["k"]
    sam_refine(pil, found)                                      # step 3 + SAM 2 outlines (E52), opt-in with "sam"
    for f in found:
        x0, y0, x1, y1 = f["box"]
        street_here = ks * (((x0 + x1) / 2 + OFFX) * sx - info["street"]["x_ref"])   # 0 on a flat street
        f["m"] = [round(max(0, (x0 + OFFX) * sx), 2), round(max(min(0, street_here), (base - y1) * sz), 2),
                  round(min(L, (x1 + OFFX) * sx), 2), round((base - y0) * sz, 2)]
    found = [f for f in found if f["m"][3] > 0.3 and f["m"][1] < H_c + 1]
    Image.fromarray(cv2.cvtColor(img[y0c + top:y0c + base, left:right], cv2.COLOR_BGR2RGB)).save(D / "facade_photo_m.jpg", quality=90)
    n = info["floors"]
    lines = floor_lines(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), base, top, sz, n)
    # a balcony stands on its floor: where balconies sit on a line, the floor is at their bottom (+0,15 m slab)
    fixed = {}
    for i in range(1, n):
        b = [f["m"][1] for f in found if f["kind"] == "balcony" and abs((f["m"][1] + f["m"][3]) / 2 - lines[i]) < 1.5]
        if b:
            fixed[i] = round(float(min(b)) + 0.15, 2)          # lowest railing bottom = the slab
    up = sorted(i for i in fixed if i >= 2)
    if len(up) >= 2:                                         # upper floors evenly spaced from the balcony floors
        s_ = float(np.median([(fixed[b] - fixed[a]) / (b - a) for a, b in zip(up, up[1:])]))
        for i in range(2, n):
            if i not in fixed:
                j = min(up, key=lambda j: abs(j - i))
                fixed[i] = round(fixed[j] + s_ * (i - j), 2)
    for i, z in fixed.items():
        lines[i] = z
    # second look at the ground floor alone: shop arches and doors
    g_top = int(base - lines[1] / sz)
    band = pil.crop((0, g_top, pil.width, base + 5))
    extra = clean([dict(f, box=[f["box"][0], f["box"][1] + g_top, f["box"][2], f["box"][3] + g_top]) for f in detect(band, ASK_GROUND)], whole)
    for f in extra:
        if not any(iou(f["box"], g["box"]) > 0.3 for g in found):
            x0, y0, x1, y1 = f["box"]
            f["m"] = [round((x0 + OFFX) * sx, 2), round(max(0, (base - y1) * sz), 2), round((x1 + OFFX) * sx, 2), round((base - y0) * sz, 2)]
            found.append(f)
    for f in found:
        if f["kind"] == "balcony":                           # a balcony belongs to the floor line nearest its bottom
            f["floor"] = min(range(1, len(lines)), key=lambda i: abs(lines[i] - f["m"][1]))
            continue
        z = (f["m"][1] + f["m"][3]) / 2
        f["floor"] = max(i for i, l in enumerate(lines) if l <= z + 1e-6)
    hidden = refine(pil, found, lines, base, sz, sx, info["roof_m"])
    # balconies found bay by bay also place their floor (lowest bottom + 0,15 m slab), if within 1,2 m of the line
    for i in range(2, n):
        b = [f["m"][1] for f in found if f["kind"] == "balcony" and f.get("by") == "bay check" and f["floor"] == i]
        if b and abs(min(b) + 0.15 - lines[i]) < 1.2 and not any(g["kind"] == "balcony" and g.get("by") != "bay check" and g["floor"] == i for g in found):
            lines[i] = round(min(b) + 0.15, 2)
    for f in found:
        if f.get("inferred"):
            continue
        if f["kind"] == "balcony":
            f["floor"] = min(range(1, len(lines)), key=lambda i: abs(lines[i] - f["m"][1]))
            continue
        z = (f["m"][1] + f["m"][3]) / 2
        f["floor"] = max(i for i, l in enumerate(lines) if l <= z + 1e-6)
    # a floor line must sit above the heads of the floor below (+ 0,30 m lintel, our assumption) and not above the
    # sills of its own openings; where it does not, it moves up to that point and the openings are re-assigned
    moved = []
    for i in range(1, n):
        hb = [f["m"][3] for f in found if f["floor"] == i - 1 and f["kind"] in ("window", "door") and not f.get("inferred")]
        sa = [f["m"][1] for f in found if f["floor"] == i and f["kind"] in ("window", "door") and not f.get("inferred")]
        if len(hb) >= 2:
            lo = float(np.median(hb)) + 0.30
            hi = float(np.median(sa)) if sa else lo
            if lines[i] < lo and hi >= lo:
                moved.append((i, lines[i], round(lo, 2)))
                lines[i] = round(lo, 2)
    if moved:
        print("floor lines moved above the heads below:", moved)
        for f in found:
            if f["kind"] == "balcony" or f.get("inferred"):
                continue
            z = (f["m"][1] + f["m"][3]) / 2
            f["floor"] = max(i for i, l in enumerate(lines) if l <= z + 1e-6)
    # RULE (user, 10 Nov): the ground floor has its own height; every floor above has one same height.
    # Fit: line k (k = 1..n-1) = g + (k-1) * s, least squares on the measured lines; what is left above the top
    # floor up to the LiDAR cornice is the cornice / parapet band.
    measured = list(lines)
    k = np.arange(1, n)
    A = np.c_[np.ones(n - 1), k - 1]
    g, s_ = np.linalg.lstsq(A, np.array(lines[1:]), rcond=None)[0]
    fit = [0.0] + [round(float(g + (i - 1) * s_), 2) for i in range(1, n)]
    band = round(float(H_c - (fit[-1] + s_)), 2)
    resid = [round(m_ - f_, 2) for m_, f_ in zip(measured[1:], fit[1:])]
    # A23 (Diagonal 411: its principal floor, floor 1, is 4,75 m against 3,6-3,7 m above; one height for every upper floor
    # missed it by 0,98 m and pushed the ground floor up 1 m): A PRINCIPAL FLOOR. When the one-height fit misses a
    # measured line by more than 0,6 m (the buildings read before: 0,53 m at most), floor 1 may have its own height p:
    # kept if it halves the error and p is 0,5 m or more over the floors above
    principal = None
    if n >= 4 and max(abs(r_) for r_ in resid) > 0.6:
        A3 = np.array([[1, 0, 0]] + [[1, 1, kk - 2] for kk in range(2, n)], float)
        g3, p3, s3 = np.linalg.lstsq(A3, np.array(measured[1:]), rcond=None)[0]
        fit3 = [0.0] + [round(float(v), 2) for v in A3 @ np.array([g3, p3, s3])]
        rms2 = float(np.sqrt(np.mean(np.square(resid))))
        rms3 = float(np.sqrt(np.mean(np.square([m_ - f_ for m_, f_ in zip(measured[1:], fit3[1:])]))))
        if rms3 <= 0.5 * rms2 and p3 >= s3 + 0.5:
            principal = round(float(p3), 2)
            g, s_, fit = g3, s3, fit3
            band = round(float(H_c - (fit[-1] + s_)), 2)
            print("a principal floor: floor 1 is %.2f m, the floors above %.2f m (error %.2f m rms, one height for all: %.2f m)"
                  % (p3, s3, rms3, rms2))
            resid = [round(m_ - f_, 2) for m_, f_ in zip(measured[1:], fit[1:])]
    print("fit: ground %.2f m, upper floors %.2f m each, cornice band %.2f m; measured minus fit %s" % (g, s_, band, resid))
    lines = fit
    floor_rule = {"ground_m": round(float(g), 2), "upper_m": round(float(s_), 2), "cornice_band_m": band, "measured_minus_fit_m": resid} \
        | ({"principal_m": principal} if principal else {})
    # A24: floor lines a person drew win over the fit (as their edges and floor types do), each where it was drawn
    drawn_lines = None
    if len(rows_p) >= n - 1:
        street_row = y0c + base
        drawn_lines = [0.0] + [round((street_row - r_) * sz, 2) for r_ in rows_p[:n - 1]]
        measured = list(drawn_lines)
        # A24b (Alvaro: "distance between floors should be the same ... generally the ground floor has more height, but
        # always check that it fits the Catastro 3D information"): the 12 Nov rule holds for drawn lines too. The ground
        # floor g and one height s for every floor above, fitted to the drawn lines (least squares); with the cornice
        # drawn, the top floor ends exactly there (g + (n-1) s = facade height), so the floors fill the height the 3D model
        # is scaled to; g is at least s
        ks_ = np.arange(1, n)
        if len(rows_p) == n:
            s_ = float(np.sum((np.array(drawn_lines[1:]) - H_c) * (ks_ - n)) / np.sum((ks_ - n) ** 2))
            g = H_c - (n - 1) * s_
            if g < s_:
                g = s_ = H_c / n
        else:
            g, s_ = np.linalg.lstsq(np.c_[np.ones(n - 1), ks_ - 1], np.array(drawn_lines[1:]), rcond=None)[0]
            g = max(g, s_)
        g, s_ = round(float(g), 2), round(float(s_), 2)
        lines = [0.0] + [round(g + (k_ - 1) * s_, 2) for k_ in range(1, n)]
        floor_rule = {"ground_m": g, "upper_m": s_, "cornice_band_m": round(H_c - lines[-1] - s_, 2),
                      "measured_minus_fit_m": [round(a_ - b_, 2) for a_, b_ in zip(drawn_lines[1:], lines[1:])],
                      "by": "a person's lines, one height above the ground floor: " + chk_l["source"]}
        print("floor lines drawn by a person: %s m; one height: ground %.2f m, every floor above %.2f m, the top floor ending "
              "at %.2f m (facade %.2f m); drawn minus fit %s" % (drawn_lines, g, s_, lines[-1] + s_, H_c, floor_rule["measured_minus_fit_m"]))
    for f in found:
        if f["kind"] == "balcony":
            f["floor"] = min(range(1, n), key=lambda i: abs(lines[i] - f["m"][1]))
        elif not f.get("inferred"):
            z = (f["m"][1] + f["m"][3]) / 2
            f["floor"] = max(i for i, l in enumerate(lines) if l <= z + 1e-6)
    # A24 (Alvaro: "i attach my boxes for reference, please look into it and adapt the facade"): BOXES A PERSON DREW
    # (marks.py: blue an opening, red a balcony) replace the detector's on every floor where the person drew any; a
    # floor left unmarked (Diagonal 411's ground floor) keeps the detector's. They are measured like the detector's boxes
    # (the same pixels, the same scales), so every measuring rule after this treats them alike.
    chk_o = corrections().get("openings_px")
    if chk_o:
        mine = []
        # A26: each box refined to its element's own outline by SAM 2 (sizes from the photo, not from the pen)
        # (a balcony's outline may only narrow its box: SAM 2 takes in the slab and brackets, wider than the railing)
        refined = (sam_outlines(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)), [b_["box"] for b_ in chk_o["value"]],
                                grows=[0.0 if b_["kind"] == "balcony" else 0.05 for b_ in chk_o["value"]])
                   if "--no-sam" not in sys.argv else [(b_["box"], "drawn") for b_ in chk_o["value"]])
        to_m = lambda box: [round(max(0, (box[0] + OFFX) * sx), 2),
                            round(max(min(0, ks * (((box[0] + box[2]) / 2 + OFFX) * sx - info["street"]["x_ref"])), (base - box[3]) * sz), 2),
                            round(min(L, (box[2] + OFFX) * sx), 2), round((base - box[1]) * sz, 2)]
        for b_, (rb, how) in zip(chk_o["value"], refined):
            x0, y0, x1, y1 = b_["box"]
            drawn_m = to_m([x0 - left0, y0 - y0c, x1 - left0, y1 - y0c])
            box = [rb[0] - left0, rb[1] - y0c, rb[2] - left0, rb[3] - y0c]
            mm = to_m(box)
            it = {"kind": b_["kind"], "box": box, "score": 1.0, "by": "person", "m": mm, "outline": how, "drawn_m": drawn_m}
            dl_ = drawn_lines or lines                          # the floor as drawn: the box keeps its place on it
            it["floor"] = (min(range(1, n), key=lambda i: abs(dl_[i] - drawn_m[1])) if b_["kind"] == "balcony"
                           else max(i for i, l in enumerate(dl_) if l <= (drawn_m[1] + drawn_m[3]) / 2 + 1e-6))
            it["rel"] = [round(mm[1] - dl_[it["floor"]], 2), round(mm[3] - dl_[it["floor"]], 2)]   # sill, head above it
            mine.append(it)
        marked_fl = {i["floor"] for i in mine}
        dropped = [i for i in found if i["floor"] in marked_fl]
        found = [i for i in found if i["floor"] not in marked_fl] + mine
        print("boxes drawn by a person: %d on floors %s (the detector's %d there left out; %s)"
              % (len(mine), sorted(marked_fl), len(dropped), chk_o["source"]))
        for i in sorted(mine, key=lambda i: (i["floor"], i["kind"], i["m"][0])):
            print("  floor %d %-7s drawn %.2f x %.2f m -> %.2f x %.2f m (%s)" % (
                i["floor"], i["kind"], i["drawn_m"][2] - i["drawn_m"][0], i["drawn_m"][3] - i["drawn_m"][1],
                i["m"][2] - i["m"][0], i["m"][3] - i["m"][1], i["outline"]))
    raw = [dict(f, m=list(f["m"])) for f in found]
    if "rules" in sys.argv:                                  # step 3a detection rules (E51), opt-in: see E52
        found = detection_rules(found, lines, info["roof_m"])
    res = {"ref": REF, **{k: info[k] for k in ("address", "front_m", "front", "floors", "roof_m")},
           "facade_m": info["front_m"], "height_m": info["roof_m"], "floor_lines_m": lines, "floor_lines_measured_m": measured,
           "floor_rule": floor_rule,
           "floor_heights_m": [round(b_ - a_, 2) for a_, b_ in zip(lines, lines[1:] + [info["roof_m"]])],
           "clear_heights_m": [round(b_ - a_ - 0.30, 2) for a_, b_ in zip(lines, lines[1:])],   # minus 0,30 m slab (our assumption)
           "px": {"left": left, "right": right, "crop_left": left0, "top": top, "base": base, "m_per_px_x": round(sx, 4), "m_per_px_z": round(sz, 4),
                  "y0c": y0c},                                  # the crop's first row in straight.jpg (A05)
           "check": f"edges chosen so the Catastro width fits the LiDAR height scale (off by {err:.2f} m); scale {1 / sx:.1f} px/m across, {1 / sz:.1f} px/m up",
           "cover": info.get("cover"),                            # share of the front that is in the photo (A02)
           "street": info.get("street"),                          # the street's slope along the facade (A04)
           "edges_from": info.get("edges_from"),                  # measured, or assumed from the axis (A05)
           "edges_how": info.get("edges_how"),                    # A13: the pair rejected and the roofline steps chosen
           "scales_agree": info.get("scales_agree"),              # the method's 3 % check (A02); False = not reliable
           "app": info.get("app"),                                # the same building in the NOMAD app (A02)
           "sides": info.get("sides"), "front_warning": info.get("front_warning"),   # the street front cross-checked (A09)
           "lidar_front": info.get("lidar_front"),
           "detector": MODEL + " (Apache-2.0)",
           "source": f"Photo: Dirección General del Catastro, accessed {accessed()}. Heights: ICGC LiDAR (CC BY 4.0). Drawing: NOMAD.",
           "hidden": hidden, "items": found, "items_raw": raw}
    json.dump(res, open(D / "facade.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    pil.save(D / "facade_crop.jpg", quality=88)
    d = ImageDraw.Draw(pil)                                    # private check picture (never published)
    for h_ in hidden:
        d.rectangle(h_["box"], outline=(0, 160, 0), width=2)
    for f in found:
        d.rectangle(f["box"], outline=COL_CHECK[f["kind"]], width=3 if not f.get("inferred") else 1)
    for z in lines[1:]:
        y = base - z / sz
        d.line([(0, y), (pil.width, y)], fill=(229, 255, 0), width=2)
    d.line([(0, top), (pil.width, top)], fill=(255, 0, 255), width=2); d.line([(0, base), (pil.width, base)], fill=(255, 0, 255), width=2)
    pil.save(D / "check_PRIVATE.jpg", quality=85)
    cnt = {}
    for f in found:
        cnt.setdefault(f["floor"], {}).setdefault(f["kind"], 0); cnt[f["floor"]][f["kind"]] += 1
    print(res["check"]); print(json.dumps({k: cnt[k] for k in sorted(cnt)})); print("floor lines", lines)
    print("floor heights", res["floor_heights_m"], "clear", res["clear_heights_m"], "edges px", left, right)


# ======================================================================================================================
# STEP 3a DETECTION RULES (user, 26 Nov 2026: "fix detection rules"; found by E50 in the City in 3D frame)
#   The detector's own mistakes, fixed right after reading, before anything is drawn. Each rule says what it fixes.
#   R1 balcony door: an opening that starts behind a balcony's railing is a balcony door seen only above the railing;
#      it goes down to its floor (floor line + 5 cm threshold, our drawing value).
#   R2 a tall "balcony" box (over 1,8 m) one bay wide (<= 3,2 m) on an upper floor is a balcony door with its railing:
#      it becomes a balcony door (a wider one is a real balcony running along several bays and stays).
#   R3 no opening crosses a floor line: the head stays 0,30 m under the next floor line (lintel + slab, our assumption),
#      the sill stays on or above its own floor line.
#   R4 repeat: openings of one kind on one floor share their sill and head (median); balcony doors on all middle upper
#      floors share them measured from their floor line (the facade repeats; one-off misreads are outvoted).
#   R5 duplicates: two openings of one kind on one floor that overlap more than half across AND up are one (the wider is kept);
#      an opening under 30 % of the median size of its kind is dropped (a fragment, a sign, a shadow).
# ======================================================================================================================
LINTEL = 0.30
SILL_DOOR = 0.05
SAM_MODEL = "facebook/sam2.1-hiera-large"      # Meta, Apache-2.0; ungated
USE_SAM = "sam" in sys.argv                    # opt-in (E52): on the final drawing it moved Diagonal 413 away from the approved one


def sam_refine(pil, found):
    """E52 (user, 26 Nov 2026: "use the same rules and make SAM work accordingly"): SAM 2 traces the object inside each
    detector box; the traced outline's tight box replaces the detector's box (the detector's own box is kept as
    box_dino). The detection rules R1-R5 then run on these outlines as on any read. Tested (sam_rules_check.py):
    about 1 cm closer to the approved facades than the detector's boxes with the same rules, one more opening of the
    right kind on each. Skipped (with a note) when SAM 2 is not installed or "nosam" is given."""
    if not USE_SAM or not found:
        return
    try:
        import torch
        from transformers import Sam2Model, Sam2Processor
        if "sam" not in _M:
            dev = "cuda" if torch.cuda.is_available() else "cpu"
            _M["sam"] = (Sam2Processor.from_pretrained(SAM_MODEL), Sam2Model.from_pretrained(SAM_MODEL).to(dev).eval(), dev)
        proc, model, dev = _M["sam"]
    except Exception as e:                                   # no SAM here: the detector's boxes are used as before
        print("SAM 2 not used (%s)" % str(e)[:80])
        return
    boxes = [list(map(float, f["box"])) for f in found]
    inp = proc(images=pil.convert("RGB"), input_boxes=[boxes], return_tensors="pt").to(dev)
    with torch.no_grad():
        out = model(**inp, multimask_output=False)
    masks = proc.post_process_masks(out.pred_masks.cpu(), inp["original_sizes"].cpu())[0][:, 0].numpy()
    scores = out.iou_scores.cpu().numpy().reshape(-1)
    used = 0
    for f, mk, sc in zip(found, masks, scores):
        ys, xs = np.nonzero(mk)
        if len(xs) < 20:
            continue
        f["box_dino"] = f["box"]
        f["box"] = [float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1)]
        f["sam_score"] = round(float(sc), 3)
        used += 1
    print("SAM 2 outlines: %d of %d boxes" % (used, len(found)))


def detection_rules(found, lines, roof):
    """Apply R1-R5 to the read openings (metres: [x0, sill, x1, head]); returns the cleaned list, each fix noted in
    f['rules'] so the check picture and the user can see what changed."""
    n = len(lines)
    top = lines[-1] + (lines[-1] - lines[-2] if n > 2 else 3.0)          # top of the top floor
    nxt = lambda i: lines[i + 1] if i + 1 < n else min(top, roof)
    note = lambda f, r: f.setdefault("rules", []).append(r)
    ops = [f for f in found if not f.get("inferred")]
    bal = [f for f in ops if f["kind"] == "balcony"]
    for f in ops:                                                      # R2
        x0, z0, x1, z1 = f["m"]
        if f["kind"] == "balcony" and f.get("floor", 0) >= 1 and z1 - z0 > 1.8 and x1 - x0 <= 3.2:   # one bay only
            f["kind"] = "balcony door"; note(f, "R2")
    for f in ops:                                                      # R1
        if f["kind"] not in ("window", "door", "balcony door"):
            continue
        x0, z0, x1, z1 = f["m"]
        i = f.get("floor", 0)
        if i < 1:
            continue
        for b in bal:
            bx0, bz0, bx1, bz1 = b["m"]
            over = max(0, min(x1, bx1) - max(x0, bx0)) / max(1e-6, x1 - x0)
            if over >= 0.5 and bz0 - 0.3 <= z0 <= bz1 + 0.6 and b.get("floor") == i:
                f["kind"] = "balcony door"
                f["m"][1] = round(lines[i] + SILL_DOOR, 2); note(f, "R1")
                break
    for f in ops:                                                      # R3
        i = f.get("floor", 0)
        if f["kind"] == "balcony":
            continue
        hi = nxt(i) - LINTEL
        if f["m"][3] > hi + 0.05:
            f["m"][3] = round(hi, 2); note(f, "R3 head")
        lo = lines[i] + (SILL_DOOR if f["kind"] in ("balcony door", "door", "shopfront") and i >= 1 else 0.0)
        if f["m"][1] < lo - 0.05:
            f["m"][1] = round(lo, 2); note(f, "R3 sill")
    # R4: same kind on one floor -> shared sill and head; balcony doors on middle floors share them from the floor line
    groups = {}
    for f in ops:
        if f["kind"] != "balcony":
            groups.setdefault((f.get("floor", 0), f["kind"]), []).append(f)
    for (i, k), g in groups.items():
        if len(g) >= 2:
            s = float(np.median([f["m"][1] for f in g])); h = float(np.median([f["m"][3] for f in g]))
            for f in g:
                if abs(f["m"][1] - s) > 0.05 or abs(f["m"][3] - h) > 0.05:
                    f["m"][1], f["m"][3] = round(s, 2), round(h, 2); note(f, "R4 floor")
    mid = [f for f in ops if f["kind"] == "balcony door" and 2 <= f.get("floor", 0) <= n - 2]
    if len({f["floor"] for f in mid}) >= 2:
        rs = float(np.median([f["m"][1] - lines[f["floor"]] for f in mid]))
        rh = float(np.median([f["m"][3] - lines[f["floor"]] for f in mid]))
        for f in mid:
            s, h = round(lines[f["floor"]] + rs, 2), round(lines[f["floor"]] + rh, 2)
            if abs(f["m"][1] - s) > 0.05 or abs(f["m"][3] - h) > 0.05:
                f["m"][1], f["m"][3] = s, h; note(f, "R4 repeat")
    # R5: duplicates and fragments
    keep = []
    for f in sorted(ops, key=lambda f: -(f["m"][2] - f["m"][0])):
        dup = next((k for k in keep if k["kind"] == f["kind"] and k.get("floor") == f.get("floor")
                    and max(0, min(k["m"][2], f["m"][2]) - max(k["m"][0], f["m"][0])) > 0.5 * (f["m"][2] - f["m"][0])
                    and max(0, min(k["m"][3], f["m"][3]) - max(k["m"][1], f["m"][1])) > 0.5 * (f["m"][3] - f["m"][1])), None)
        if dup is not None and f["kind"] != "balcony":
            note(dup, "R5 merged a duplicate"); continue
        keep.append(f)
    size = {}
    for f in keep:
        size.setdefault(f["kind"], []).append((f["m"][2] - f["m"][0]) * (f["m"][3] - f["m"][1]))
    med = {k: float(np.median(v)) for k, v in size.items()}
    out = [f for f in keep if (f["m"][2] - f["m"][0]) * (f["m"][3] - f["m"][1]) >= 0.3 * med[f["kind"]]]
    dropped = len(keep) - len(out)
    out += [f for f in found if f.get("inferred")]
    fixed = sum(1 for f in out if f.get("rules"))
    print("detection rules: %d openings fixed, %d duplicates merged, %d fragments dropped" % (
        fixed, len(ops) - len(keep), dropped))
    return out


# ======================================================================================================================
# STEP 3b ANALYSE before drawing (user, 12 Nov: "first analyse the image, then draw")
#   1. Level: the straightened photo can keep a little perspective (horizontals that tilt more the higher they are).
#      The tilt of every long near-horizontal line is measured against its height and taken out (rows sheared about the
#      facade's middle), so balconies and sills of one floor line up across the whole facade.
#   2. Repeat: each upper floor is cut into a band (between its floor lines) and the bands are compared (correlation of
#      the grey images). Floors that look alike form one TYPE; usually all upper floors are one type.
#   3. Template: the bands of one type are blended (pixel median): trees, blinds, people and one-off detection errors
#      fade, the repeated design stays. The openings are read on that clean typical floor, once.
#   4. Inventory: per type, every opening (kind, place across, sill and head above its floor), and the ground floor's
#      shopfronts and doors; saved for the user to check BEFORE the drawing (inventory.json, analysis.png).
# ======================================================================================================================

SAME = 0.55           # two floor bands whose grey images correlate at least this much are the same floor type


def level(img):
    """Measure the leftover tilt of the horizontals against height and take it out. Returns the levelled image and
    the tilt (degrees) found at the top and at the bottom."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    s = cv2.createLineSegmentDetector().detect(g)[0].reshape(-1, 4)
    dx, dy = s[:, 2] - s[:, 0], s[:, 3] - s[:, 1]
    L = np.hypot(dx, dy)
    keep = (L > 0.06 * img.shape[1]) & (np.abs(dy) < 0.15 * np.abs(dx) + 1e-9)
    if keep.sum() < 6:
        return img, (0.0, 0.0)
    slope = dy[keep] / dx[keep]
    yc = (s[keep, 1] + s[keep, 3]) / 2
    A = np.c_[np.ones(keep.sum()), yc]
    coef = np.linalg.lstsq(A * L[keep, None], slope * L[keep], rcond=None)[0]   # slope = a + b * y, weighted by length
    h, w = g.shape
    xc = w / 2
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    src_y = ys + (xs - xc) * (coef[0] + coef[1] * ys)
    out = cv2.remap(img, xs, src_y.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return out, (float(np.degrees(np.arctan(coef[0]))), float(np.degrees(np.arctan(coef[0] + coef[1] * h))))


def bands(img, lines, top_m, sz, base):
    """The upper floors' bands (floor 1 up), each from its floor line up one typical floor height."""
    out = []
    for k in range(1, len(lines)):
        z0, z1 = lines[k], (lines[k + 1] if k + 1 < len(lines) else top_m)
        y0, y1 = int(round(base - z1 / sz)), int(round(base - z0 / sz))
        out.append((k, max(0, y0), min(img.shape[0], y1)))
    return out


def ncc(a, b):
    a = a.astype(float) - a.mean(); b = b.astype(float) - b.mean()
    return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))


def structure(tpl, ops, sx, sz, hb):
    """The typical floor read as an architect would, after the vote:
    1. a "window" that is really the balcony's railing (mostly inside a balcony, head under 1,9 m) goes;
    2. a wide window with a bright pier down its middle is two windows (column brightness on the clean typical floor);
    3. every balcony has a door behind it: asked for just above the balcony on the typical floor; if none is read, a
       door of 0,55 x the balcony's width, centred, up to the floor's typical head (marked inferred)."""
    W = tpl.shape[1]
    bal = [o for o in ops if o["kind"] == "balcony"]
    inside = lambda o, b: max(0, min(o["x1"], b["x1"]) - max(o["x0"], b["x0"])) / max(1e-6, o["x1"] - o["x0"])
    ops = [o for o in ops if not (o["kind"] == "window" and o["head"] < 1.9 and any(inside(o, b) > 0.6 for b in bal))]
    g = cv2.cvtColor(tpl, cv2.COLOR_BGR2GRAY).astype(float)
    out = []
    for o in ops:
        if o["kind"] == "window" and o["x1"] - o["x0"] > 1.0:
            c0, c1 = int(o["x0"] / sx), int(o["x1"] / sx)
            r0, r1 = int(hb - o["head"] / sz), int(hb - o["sill"] / sz)
            prof = g[max(0, r0):max(1, r1), c0:c1].mean(0)
            mid = prof[int(0.2 * len(prof)):int(0.8 * len(prof))]
            j = int(np.argmax(mid)) + int(0.2 * len(prof))
            # A13 (Diagonal 415: a reflection on the glass, +27, read as a pier beside +98 white pilasters): a pier is
            # WALL, so where the wall beside the window is clearly brighter than the glass (by 30 or more), the pier must
            # be at least half as bright above the glass as the wall is. A facade with darker walls keeps the old rule.
            beside = [g[max(0, r0):max(1, r1), a_:b_] for a_, b_ in ((max(0, c0 - int(0.30 / sx)), max(0, c0 - int(0.05 / sx))),
                                                                     (c1 + int(0.05 / sx), c1 + int(0.30 / sx)))]
            beside = [b_ for b_ in beside if b_.size]
            wall = float(np.median(np.concatenate([b_.ravel() for b_ in beside]))) - np.median(prof) if beside else 0.0
            # A16 (Diagonal 417: its balcony doors and its big floor-1 window were cut in two at a door's middle frame
            # and at white curtains): ONE BALCONY, ONE DOOR, so an opening over a balcony is never split; and the pier
            # must be at least 75 % as bright above the glass as the wall beside (measured: real piers 86-192 %, the
            # curtains 66 %, Diagonal 415's reflection 28 %)
            pier_min = np.median(prof) + (max(15, 0.75 * wall) if wall >= 30 else 15)
            over_bal = any(min(o["x1"], b["x1"]) - max(o["x0"], b["x0"]) > 0.3 for b in bal)
            xs_ = o["x0"] + j * sx
            if len(mid) and prof[j] > pier_min and not over_bal:   # a bright pier: two windows
                out += [dict(o, x1=round(xs_ - 0.06, 2), split="pier"), dict(o, x0=round(xs_ + 0.06, 2), split="pier")]
                continue
        out.append(o)
    heads = [o["head"] for o in out if o["kind"] == "window"]
    head = float(np.median(heads)) if heads else 2.4
    for b in [o for o in out if o["kind"] == "balcony"]:
        if any(o["kind"] in ("window", "door") and inside(o, b) > 0.5 and o["head"] > 1.9 for o in out):
            continue
        c0, c1 = max(0, int(b["x0"] / sx)), min(W, int(b["x1"] / sx))
        r0, r1 = max(0, int(hb - (head + 0.4) / sz)), int(hb - 0.05 / sz)
        crop = tpl[r0:r1, c0:c1]
        got = []
        if crop.size:
            k3 = 3
            pil = Image.fromarray(cv2.cvtColor(cv2.resize(crop, (crop.shape[1] * k3, crop.shape[0] * k3), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB))
            got = [(bx, sc) for bx, sc in ask(pil, "door. french window. roller shutter. balcony door", 0.25)
                   if (bx[3] - bx[1]) / k3 * sz > 1.2 and 0.5 <= (bx[2] - bx[0]) / k3 * sx < 0.95 * (b["x1"] - b["x0"])]
        if got:
            bx, sc = max(got, key=lambda t: t[1])
            out.append({"kind": "window", "x0": round(b["x0"] + bx[0] / 3 * sx, 2), "x1": round(b["x0"] + bx[2] / 3 * sx, 2),
                        "sill": 0.05, "head": round((hb - (r0 + bx[1] / 3)) * sz, 2), "by": "door behind the balcony"})
        else:
            w_ = 0.55 * (b["x1"] - b["x0"]); c = (b["x0"] + b["x1"]) / 2
            out.append({"kind": "window", "x0": round(c - w_ / 2, 2), "x1": round(c + w_ / 2, 2), "sill": 0.05, "head": round(head, 2),
                        "inferred": True, "by": "a balcony has a door: placed centred", "bal": b})
    # a balcony like another (width within 25 %) takes that balcony's door, read, at the same place in its own balcony
    read_ = [(o, b) for o in out if o.get("by") == "door behind the balcony" for b in out if b["kind"] == "balcony" and inside(o, b) > 0.5]
    for o in [q for q in out if q.get("bal")]:
        b = o.pop("bal")
        like = [(d, bb) for d, bb in read_ if abs((bb["x1"] - bb["x0"]) - (b["x1"] - b["x0"])) < 0.25 * (bb["x1"] - bb["x0"])]
        if like:
            d, bb = like[0]
            off = ((d["x0"] + d["x1"]) / 2 - (bb["x0"] + bb["x1"]) / 2)
            c = (b["x0"] + b["x1"]) / 2 - off if (b["x0"] + b["x1"]) / 2 > (bb["x0"] + bb["x1"]) / 2 else (b["x0"] + b["x1"]) / 2 + off
            w_ = d["x1"] - d["x0"]
            o.update(x0=round(c - w_ / 2, 2), x1=round(c + w_ / 2, 2), head=d["head"], by="the same door as the matching balcony")
    return out


def analyse():
    f = json.load(open(D / "facade.json", encoding="utf-8"))
    img = cv2.imread(str(D / "facade_photo_m.jpg"))            # the facade alone, edge to edge, street to cornice
    H_px = img.shape[0]
    sz, sx = f["px"]["m_per_px_z"], f["px"]["m_per_px_x"]
    lines, H = f["floor_lines_m"], f["height_m"]
    lev, tilt = level(img)
    cv2.imwrite(str(D / "facade_level.jpg"), lev, [cv2.IMWRITE_JPEG_QUALITY, 90])
    upper = f["floor_rule"]["upper_m"]
    base = H_px                                                   # the picture's bottom row is the street
    B = bands(lev, lines, H, sz, base)
    hb = int(round(upper / sz))                                   # one typical floor, in px
    ks = list(range(1, len(lines)))
    gry = lambda m: cv2.cvtColor(m, cv2.COLOR_BGR2GRAY)

    def win(k, d):
        """floor k's window: one typical floor high, bottom on its floor line moved up by d px (padded at the top)"""
        y1 = int(round(base - lines[k] / sz)) - d
        y0 = y1 - hb
        m = lev[max(0, y0):max(1, y1)]
        return cv2.copyMakeBorder(m, max(0, -y0), 0, 0, 0, cv2.BORDER_REPLICATE) if y0 < 0 else m

    # A05 (Alvaro): TREES LEFT OUT. A floor half behind leaves does not look like the floor above it, so the floors
    # were split into as many types as floors (Font de Canyelles 78). The areas hidden by trees (found by the detector,
    # f["hidden"]) are masked: floors are lined up, compared and blended only on what is seen on both.
    tree = np.zeros(lev.shape[:2], np.uint8)
    for h_ in f.get("hidden") or []:
        x0_, z0_, x1_, z1_ = h_["m"]
        tree[max(0, int(base - z1_ / sz)):max(0, int(base - z0_ / sz)), max(0, int(x0_ / sx)):max(0, int(x1_ / sx))] = 1

    def twin(k, d):
        """the same window as win(), on the tree mask"""
        y1 = int(round(base - lines[k] / sz)) - d
        y0 = y1 - hb
        m = tree[max(0, y0):max(1, y1)]
        return cv2.copyMakeBorder(m, max(0, -y0), 0, 0, 0, cv2.BORDER_REPLICATE) if y0 < 0 else m

    def ncc_seen(a, b, ma, mb):
        """ncc on the pixels seen in both (not behind a tree); all pixels if too few are seen"""
        ok = (ma == 0) & (mb == 0)
        if ok.mean() < 0.3:
            return ncc(a, b)
        return ncc(a[ok], b[ok])

    # line each floor up with a middle floor: real floors are not exactly equal, so slide each by up to 0,8 m
    refk = ks[(len(ks) - 1) // 2]
    R = int(0.8 / sz)
    shift = {k: max(range(-R, R + 1, 2), key=lambda d: ncc_seen(gry(win(k, d)), gry(win(refk, 0)), twin(k, d), twin(refk, 0)))
             for k in ks}
    W_ = {k: win(k, shift[k]) for k in ks}
    T_ = {k: twin(k, shift[k]) for k in ks}
    sim = {(a_, b_): ncc_seen(gry(W_[a_]), gry(W_[b_]), T_[a_], T_[b_]) for a_ in ks for b_ in ks}
    # A05 (Alvaro): THE SAME OPENINGS IN THE SAME PLACES. Two floors are also one type when at least 60 % of the openings
    # seen on each have an opening within 0,4 m across on the other (detector, step 3). Trees and blinds make the
    # pictures of equal floors differ (Font de Canyelles 78: 0,1-0,4), but not where their windows are.
    xs_of = {k: [(i["m"][0] + i["m"][2]) / 2 for i in f["items"] if i["floor"] == k and i["kind"] in ("window", "door")
                 and not i.get("inferred")] for k in ks}

    # A16 (Alvaro on Diagonal 417: floor 1 has a big window and no balcony in the centre, the attic one long balustrade):
    # THE SAME BALCONIES TOO. For every column of openings, does the floor have a balcony there? (a balcony box, or a low
    # box from below the floor to under 1,8 m: a railing read as a window). A balcony along 60 % of the front or more is a
    # continuous balcony, its own kind. A column behind a tree on a floor is unknown there and matches anything.
    cols_ = []
    for x in sorted(x for k in ks for x in xs_of[k]):
        if cols_ and x - cols_[-1][-1] < 0.6:
            cols_[-1].append(x)
        else:
            cols_.append([x])
    cols_ = [float(np.median(c)) for c in cols_]

    def balconies(k):
        z = lines[k]
        rail = [i for i in f["items"] if i["floor"] == k and not i.get("inferred") and (i["kind"] == "balcony" or
                (i["kind"] in ("window", "door") and i["m"][1] - z <= 0.1 and i["m"][3] - z <= 1.8))]
        if any(i["kind"] == "balcony" and i["m"][2] - i["m"][0] >= 0.6 * f["facade_m"] for i in rail):
            return "continuous"
        hid = [h_["m"] for h_ in f.get("hidden") or [] if h_["m"][1] < z + 1.5 and h_["m"][3] > z]
        return tuple(None if any(h0 <= c <= h1 for h0, _, h1, _ in hid) else any(i["m"][0] <= c <= i["m"][2] for i in rail)
                     for c in cols_)
    bal_of = {k: balconies(k) for k in ks}
    # the detector's balconies are noisy (Avila 91: none read on floor 1; Font de Canyelles 78: one extra on floor 2), so
    # only ONE pattern makes a floor different: it LACKS a balcony in one column where every other floor (two or more)
    # has one, and agrees with the others everywhere else (Diagonal 417's floor 1: a big window, no balcony, in the centre)
    plain = [k for k in ks if bal_of[k] != "continuous"]

    def odd(k):
        if k not in plain:
            return False
        others = [j for j in plain if j != k]
        lacks, differs = 0, 0
        for c in range(len(cols_)):
            v = bal_of[k][c]
            seen_ = [bal_of[j][c] for j in others if bal_of[j][c] is not None]
            if v is None or not seen_:
                continue
            if v is False and len(seen_) >= 2 and all(seen_):
                lacks += 1
            elif v != (sum(seen_) * 2 >= len(seen_)):
                differs += 1
        return lacks == 1 and differs == 0
    odd_ = {k for k in ks if odd(k)}

    def same_balconies(a_, b_):
        A, B_ = bal_of[a_], bal_of[b_]
        if "continuous" in (A, B_):
            return A == B_
        return (a_ in odd_) == (b_ in odd_)

    def same_places(a_, b_):
        A, B_ = xs_of[a_], xs_of[b_]
        if len(A) < 2 or len(B_) < 2:
            return False
        hit = lambda P, Q: sum(1 for x in P if any(abs(x - y) < 0.4 for y in Q)) / len(P)
        return min(hit(A, B_), hit(B_, A)) >= 0.6 and same_balconies(a_, b_)
    print("balconies per column %s: %s; a floor of its own: %s" % ([round(c, 1) for c in cols_], {k: v for k, v in bal_of.items()},
                                                                   sorted(odd_) or "none"))
    for a_ in ks:
        for b_ in ks:
            if a_ != b_ and sim[(a_, b_)] < SAME and same_places(a_, b_):
                print("floors %d and %d: pictures differ (%.2f) but the openings stand in the same places: one type" % (a_, b_, sim[(a_, b_)]))
                sim[(a_, b_)] = SAME                     # counted as the same type
    core = max(ks, key=lambda a_: sum(sim[(a_, b_)] for b_ in ks))
    types = [[k for k in ks if sim[(core, k)] >= SAME]]
    rest = [k for k in ks if k not in types[0]]
    while rest:
        c = rest[0]; t = [k for k in rest if sim[(c, k)] >= SAME]; types.append(t); rest = [k for k in rest if k not in t]
    # A22: floor types a person checked on the photo win (3_facade/input/corrections/<ref>.json "floor_types": a list of
    # floor groups, or "each_own"): Diagonal 411's floors differ in design floor by floor, and its pictures are as alike
    # as Avila 91's equal floors, so the photo alone cannot tell them apart
    chk_t = corrections().get("floor_types")
    if chk_t:
        types = [[k] for k in ks] if chk_t["value"] == "each_own" else [[k for k in g_ if k in ks] for g_ in chk_t["value"]]
        types = [t for t in types if t]
        print("floor types checked by a person: %s (%s)" % (types, chk_t["source"]))
    inv = {"ref": REF, "address": f["address"], "tilt_deg": {"top": round(tilt[0], 2), "bottom": round(tilt[1], 2)},
           "floors": len(lines), "ground_m": lines[1], "upper_m": upper,
           "shift_m": {str(k): round(shift[k] * sz, 2) for k in ks},
           "similarity": {"%d-%d" % k_: round(v, 2) for k_, v in sim.items() if k_[0] < k_[1]}, "types": []}
    tiles = []
    for ti, t in enumerate(types):
        stack = np.stack([W_[k] for k in t]).astype(float)                      # the clean typical floor:
        hid = np.stack([np.repeat(T_[k][..., None], 3, 2) for k in t]).astype(bool)   # median of what is seen (A05)
        seen_px = np.where(hid, np.nan, stack)
        tpl = np.where(hid.all(0), np.median(stack, 0), np.nanmedian(np.where(hid.all(0), 0, seen_px), 0)).astype(np.uint8)
        cv2.imwrite(str(D / ("type_%d.jpg" % ti)), tpl)
        # A24: a type whose every floor a person marked (marks.py) is read from the person's boxes: no vote, no door
        # guessed behind a balcony, no pier split; each box's sill and head above its own floor line
        mine = {k: [i for i in f["items"] if i["floor"] == k and i.get("by") == "person"] for k in t}
        if all(mine.values()):
            # the typical floor as it stands (not slid to line up with the others), so the boxes sit where they were drawn
            tpl = np.median(np.stack([win(k, 0) for k in t]).astype(float), 0).astype(np.uint8)
            cv2.imwrite(str(D / ("type_%d.jpg" % ti)), tpl)
            ops = []
            for k in t:
                for i in mine[k]:
                    rel = i.get("rel") or [round(i["m"][1] - lines[k], 2), round(i["m"][3] - lines[k], 2)]
                    ops.append({"kind": i["kind"], "x0": i["m"][0], "x1": i["m"][2], "sill": rel[0], "head": rel[1], "by": "person"})
            if len(t) > 1:                                        # several floors marked: their median, column by column
                cols = []
                for o in sorted(ops, key=lambda o: (o["kind"], o["x0"])):
                    g_ = next((g for g in cols if g[0]["kind"] == o["kind"] and abs((g[0]["x0"] + g[0]["x1"]) / 2 - (o["x0"] + o["x1"]) / 2) < 0.45), None)
                    (g_.append(o) if g_ else cols.append([o]))
                ops = [{"kind": g[0]["kind"], "by": "person", **{q: round(float(np.median([o[q] for o in g])), 2) for q in ("x0", "x1", "sill", "head")}}
                       for g in cols]
            ops.sort(key=lambda o: o["x0"])
            print("  floors %s: the person's %d boxes" % (t, len(ops)))
            inv["types"].append({"floors": t, "openings": ops, "by": "person",
                                 "count": {k_: sum(1 for o in ops if o["kind"] == k_) for k_ in ("window", "balcony")}})
            tiles.append((ti, tpl, ops))
            continue
        # VOTE: read every floor of the type (enlarged) and keep what most floors agree on, at the median size
        seen = []
        for k in t:
            k3 = 2
            pil = Image.fromarray(cv2.cvtColor(cv2.resize(W_[k], (W_[k].shape[1] * k3, hb * k3), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB))
            whole = [(0, 0), (pil.width, 0), (pil.width, pil.height), (0, pil.height)]
            for o in clean(detect(pil, {"window": "window. french window. balcony door", "balcony": "balcony railing. balcony"}), whole):
                x0, y0, x1, y1 = [v / k3 for v in o["box"]]
                sill, head = (hb - y1) * sz, (hb - y0) * sz
                if o["kind"] == "balcony" and head - sill < 0.6:
                    continue                                      # a ledge, not a balcony
                if o["kind"] == "window" and head - sill < 0.4:
                    continue                                      # A16: a sliver (Diagonal 417: 0,1 m under a cornice), not a window
                if o["kind"] == "balcony" and sill > upper / 3:
                    continue                                      # A05: a balcony stands in the lowest third of its floor
                    #                                               (Bhavini's rule in refine(), now here too: a blind is not one)
                seen.append({"floor": k, "kind": o["kind"], "x0": x0 * sx, "x1": x1 * sx, "sill": sill, "head": head})
        groups = []
        for o in sorted(seen, key=lambda o: (o["kind"], (o["x0"] + o["x1"]) / 2)):
            c = (o["x0"] + o["x1"]) / 2
            g_ = next((g for g in groups if g["kind"] == o["kind"] and abs(g["c"] - c) < 0.45), None)
            if g_:
                g_["m"].append(o); g_["c"] = float(np.median([(q["x0"] + q["x1"]) / 2 for q in g_["m"]]))
            else:
                groups.append({"kind": o["kind"], "c": c, "m": [o]})
        need = 1 if len(t) == 1 else max(2, int(np.ceil(0.5 * len(t))))
        ops, left_out = [], []
        for g in groups:
            fl_ = {q["floor"] for q in g["m"]}
            # A05 (rhythm behind the trees): an opening seen on fewer floors than the vote needs is kept when, on every
            # other floor of the type, its place is behind a tree (not seen, so not contradicted)
            def hidden_on(k):
                c0, c1 = int(np.median([q["x0"] for q in g["m"]]) / sx), int(np.median([q["x1"] for q in g["m"]]) / sx)
                r0, r1 = int(hb - np.median([q["head"] for q in g["m"]]) / sz), int(hb - np.median([q["sill"] for q in g["m"]]) / sz)
                cell = T_[k][max(0, r0):max(1, r1), max(0, c0):max(1, c1)]
                return cell.size > 0 and cell.mean() > 0.5
            behind = len(fl_) < need and all(hidden_on(k) for k in t if k not in fl_)
            if len(fl_) >= need or behind:
                med = lambda k_: round(float(np.median([q[k_] for q in g["m"]])), 2)
                ops.append({"kind": g["kind"], "x0": med("x0"), "x1": med("x1"), "sill": med("sill"), "head": med("head"),
                            "floors_seen": len(fl_), "of": len(t)} | ({"by": "seen on one floor, behind trees on the others"} if behind else {}))
            else:                                                 # A13: say what the vote leaves out, and why
                print("  vote: %s at %.2f-%.2f m seen on floors %s only (needs %d of %d): left out" % (
                    g["kind"], np.median([q["x0"] for q in g["m"]]), np.median([q["x1"] for q in g["m"]]),
                    sorted(fl_), need, len(t)))
                left_out.append((g, fl_))
        # A13 (Diagonal 415: its 4,6 m centre window was boxed on 3 of 7 floors, and in two ways): A WINDOW THE DETECTOR
        # MISSED. Left-out window boxes that overlap by half the narrower one are one opening boxed in different ways:
        # merged, over the span they cover together. It is kept when, on the floors where it was not boxed, the photo
        # shows the same picture in its place (correlation >= SAME, the method's own 'same floor', trees left out) on
        # enough floors to reach the vote, and it fills a gap: it does not overlap a kept opening by more than 20 % of
        # its width (balconies included). Windows only: a balcony brings a door with it (structure()), so it still
        # needs the detector.
        span = lambda g: (float(np.median([q["x0"] for q in g["m"]])), float(np.median([q["x1"] for q in g["m"]])))
        merged = []
        for g, fl_ in [gf for gf in left_out if gf[0]["kind"] == "window"]:
            a0, a1 = span(g)
            mg = next((m_ for m_ in merged if min(a1, m_["x1"]) - max(a0, m_["x0"]) >= 0.5 * min(a1 - a0, m_["x1"] - m_["x0"])), None)
            if mg:
                mg.update(x0=min(mg["x0"], a0), x1=max(mg["x1"], a1), m=mg["m"] + g["m"], fl=mg["fl"] | fl_)
            else:
                merged.append({"x0": a0, "x1": a1, "m": list(g["m"]), "fl": set(fl_)})
        for mg in sorted(merged, key=lambda m_: -len(m_["fl"])):
            g, fl_ = mg, mg["fl"]
            med = lambda k_: round(float(np.median([q[k_] for q in g["m"]])), 2)
            x0m, x1m = round(mg["x0"], 2), round(mg["x1"], 2)
            # the gap must be free of every kept opening, balconies too: behind a balcony is its door, which
            # structure() adds (Sortidor 4: a window here took the right balcony door's place)
            if any(min(x1m, o["x1"]) - max(x0m, o["x0"]) > 0.2 * (x1m - x0m) for o in ops):
                continue
            c0, c1 = max(0, int(x0m / sx)), int(x1m / sx)
            r0, r1 = max(0, int(hb - med("head") / sz)), int(hb - med("sill") / sz)
            ref_ = np.mean([gry(W_[k])[r0:r1, c0:c1].astype(float) for k in fl_], 0)
            score_ = {k: ncc_seen(gry(W_[k])[r0:r1, c0:c1], ref_, T_[k][r0:r1, c0:c1], np.zeros_like(T_[k][r0:r1, c0:c1]))
                      for k in t if k not in fl_}
            alike = sorted(k for k, v in score_.items() if v >= SAME)
            print("  vote: window at %.2f-%.2f m boxed on floors %s, the same picture on floors %s (correlation %s)" % (
                x0m, x1m, sorted(fl_), alike, {k: round(v, 2) for k, v in score_.items()}))
            if len(fl_) + len(alike) >= need:
                ops.append({"kind": "window", "x0": x0m, "x1": x1m, "sill": med("sill"), "head": med("head"),
                            "floors_seen": len(fl_), "of": len(t),
                            "by": "boxed on floors %s; the photo shows the same on floors %s" % (sorted(fl_), alike)})
        # A16 (Diagonal 417's attic: one balustrade along the whole front, lost by the vote on the enlarged attic band): a
        # type whose every floor has a continuous balcony on the photo (step 3) keeps it, at the median of what was read
        cont = [i for k in t for i in f["items"] if i["floor"] == k and i["kind"] == "balcony" and i["m"][2] - i["m"][0] >= 0.6 * f["facade_m"]]
        if cont and all(bal_of.get(k) == "continuous" for k in t) and not any(
                o["kind"] == "balcony" and o["x1"] - o["x0"] >= 0.6 * f["facade_m"] for o in ops):
            ops.append({"kind": "balcony", "x0": round(float(np.median([i["m"][0] for i in cont])), 2),
                        "x1": round(float(np.median([i["m"][2] for i in cont])), 2), "sill": 0.0, "head": 1.0,
                        "floors_seen": len({i["floor"] for i in cont}), "of": len(t), "by": "continuous balcony read on the photo (step 3)"})
            print("  continuous balcony on floors %s: %.2f-%.2f m, from the photo" % (t, ops[-1]["x0"], ops[-1]["x1"]))
        # one box over a pair: drop an opening that holds the centres of two narrower kept openings of the same kind
        cen2 = lambda o: (o["x0"] + o["x1"]) / 2
        ops = [o for o in ops if not (sum(1 for q in ops if q is not o and q["kind"] == o["kind"] and o["x0"] < cen2(q) < o["x1"]
                                          and q["x1"] - q["x0"] < 0.7 * (o["x1"] - o["x0"])) >= 2)]
        ops = structure(tpl, ops, sx, sz, hb)
        ops.sort(key=lambda o: o["x0"])
        inv["types"].append({"floors": t, "openings": ops,
                             "count": {k_: sum(1 for o in ops if o["kind"] == k_) for k_ in ("window", "balcony")}})
        tiles.append((ti, tpl, ops))
    # ground floor: shopfronts and doors, on the levelled photo
    g_top = int(round(base - lines[1] / sz))
    gpil = Image.fromarray(cv2.cvtColor(lev[g_top:base], cv2.COLOR_BGR2RGB))
    gw = [(0, 0), (gpil.width, 0), (gpil.width, gpil.height), (0, gpil.height)]
    gfound = clean(detect(gpil, {"shopfront": "shop front. shop window. glazed shopfront", "door": "entrance door. doorway. door"}), gw)
    inv["ground"] = sorted([{"kind": "door" if (o["box"][2] - o["box"][0]) * sx < 1.3 else o["kind"],      # a narrow glazed opening is a door
                             "x0": round(o["box"][0] * sx, 2), "x1": round(o["box"][2] * sx, 2),
                             "head": round((gpil.height - o["box"][1]) * sz, 2), "score": o["score"]}
                            for o in gfound if o["box"][3] > 0.8 * gpil.height], key=lambda o: o["x0"])
    # A29: ground-floor accesses a person drew (green boxes) are the ground floor, as drawn (SAM 2 sized, A26)
    mine_g = [i for i in f["items"] if i["floor"] == 0 and i.get("by") == "person"]
    if mine_g:
        inv["ground"] = sorted([{"kind": "door" if i["m"][2] - i["m"][0] < 1.3 else "shopfront", "x0": i["m"][0], "x1": i["m"][2],
                                 "head": i["m"][3], "score": 1.0, "by": "person"} for i in mine_g], key=lambda o: o["x0"])
        print("ground floor: the person's %d accesses" % len(mine_g))
    # each floor found by sliding the typical floor (type with most floors) up the levelled facade
    big = max(range(len(types)), key=lambda i: len(types[i]))
    tg = cv2.cvtColor(tiles[big][1], cv2.COLOR_BGR2GRAY).astype(np.float32)
    score = cv2.matchTemplate(cv2.cvtColor(lev, cv2.COLOR_BGR2GRAY).astype(np.float32), tg, cv2.TM_CCOEFF_NORMED)[:, 0]
    zof = lambda y: (base - (y + hb)) * sz
    found_ = []
    for k in ks:
        cand = [y for y in range(len(score)) if abs(zof(y) - lines[k]) <= 1.0]
        if cand:
            y = max(cand, key=lambda y: score[y])
            if score[y] >= 0.6:
                found_.append([k, round(zof(y), 2), round(float(score[y]), 2)])
    inv["floor_photo"] = found_                              # [floor, line (m), match]
    json.dump(inv, open(D / "inventory.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # the analysis picture: levelled facade with floor lines and types | each type's clean typical floor with what was read
    colours = [(0, 200, 255), (255, 120, 0), (0, 180, 0), (200, 0, 200)]
    show = lev.copy()
    for k, y0, y1 in B:
        ti = next(i for i, t in enumerate(types) if k in t)
        cv2.rectangle(show, (2, y0 + 2), (show.shape[1] - 3, y1 - 2), colours[ti % 4], 3)
        cv2.putText(show, "floor %d: type %s" % (k, "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[ti]), (8, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, colours[ti % 4], 2)
    cv2.rectangle(show, (2, g_top), (show.shape[1] - 3, base - 2), (60, 60, 60), 3)
    for o in inv["ground"]:
        cv2.rectangle(show, (int(o["x0"] / sx), int(base - o["head"] / sz)), (int(o["x1"] / sx), base - 3), (0, 140, 255) if o["kind"] == "door" else (90, 160, 60), 3)
    panels = []
    for ti, tpl, ops in tiles:
        p = cv2.resize(tpl, (tpl.shape[1] * 2, tpl.shape[0] * 2))
        for o in ops:
            c = (60, 60, 200) if o["kind"] == "balcony" else (200, 90, 40)
            cv2.rectangle(p, (int(o["x0"] / sx * 2), int((hb - o["head"] / sz) * 2)), (int(o["x1"] / sx * 2), int((hb - o["sill"] / sz) * 2)), c, 3)
        cv2.putText(p, "type %s (floors %s)" % ("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[ti], ",".join(map(str, types[ti]))), (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
        panels.append(p)
    right = np.vstack([cv2.copyMakeBorder(p, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=(255, 255, 255)) for p in panels])
    hgt = max(show.shape[0], right.shape[0])
    pad = lambda m: cv2.copyMakeBorder(m, 0, hgt - m.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.imwrite(str(D / "analysis_PRIVATE.jpg"), np.hstack([pad(show), pad(right)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print("tilt left in the photo: %.2f deg at the top, %.2f deg at the bottom (taken out)" % tilt)
    print("floors lined up (shift, m):", inv["shift_m"])
    print("floor types:", {"ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i]: t for i, t in enumerate(types)})
    print("similarity:", inv["similarity"])
    for i, t in enumerate(inv["types"]):
        print("type %s openings:" % "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i], [(o["kind"], o["x0"], o["x1"], o["sill"], o["head"]) for o in t["openings"]])
    print("ground:", [(o["kind"], o["x0"], o["x1"], o["head"]) for o in inv["ground"]])


# ======================================================================================================================
# STEP 4  DRAW the facade as an architect reads it
#   tidy:     per floor, overlapping openings merge; windows share the floor's head; a window over a balcony is a balcony
#             door; on the typical floors every opening snaps to its column and takes the column's typical width.
#   symmetry: a TEST, not a rule: the facade counts as symmetrical only if >= 60 % of the openings seen have a mirror
#             partner within 0,8 m AND the mirror line is within 8 % of the width from the facade's middle; then one template width, mirrored columns, pairs by order from the outside in,
#             balconies from their doors + the middle balcony's margin, repetition stamps missing balconies, one width and
#             head for the ground-floor rhythm, one opening height on the typical floors. Inferred items are marked.
# ======================================================================================================================

COL = {"window": "#2C5D8F", "balcony door": "#6E9BC6", "door": "#C98A2B", "shopfront": "#3F8F5A", "balcony": "#C4473A",
       "ground floor access": "#3F8F5A"}                    # A08: doors and shopfronts are one kind
INK, PAPER = "#111211", "#F4F4F1"


def street_at(f, x):
    """A04: the street's height (m) at x metres from the facade's left end, relative to the street at x_ref (A05: where
    the windows' mirror axis meets the street; before: the middle); 0 on a
    flat street (or a drop under 0,5 m, which counts as flat)."""
    k = (f.get("street") or {}).get("k", 0.0)
    return round(k * (x - (f.get("street") or {}).get("x_ref", f["facade_m"] / 2)), 2)


def tidy(f):
    """Detections -> a regular facade drawing (exemplar method). Ground floor, first floor and top floor keep their
    own pattern (shops, bay windows, attic)."""
    W, H = f["facade_m"], f["height_m"]
    lines = f["floor_lines_m"] + [H]
    n = len(lines) - 1
    floors = {}
    for fl in range(n):
        row = [i for i in f["items"] if i["floor"] == fl]
        ops = sorted([i for i in row if i["kind"] != "balcony"], key=lambda i: i["m"][0])
        merged = []
        for i in ops:
            a_, b_ = i["m"][0], i["m"][2]
            if merged and a_ < merged[-1]["x1"] - 0.2:
                m = merged[-1]; m["x1"] = max(m["x1"], b_); m["lo"] = min(m["lo"], i["m"][1]); m["hi"] = max(m["hi"], i["m"][3])
                m["seen"] = m["seen"] or not i.get("inferred")
                if i["kind"] in ("door", "shopfront"):
                    m["kind"] = i["kind"]
            else:
                merged.append({"x0": a_, "x1": b_, "kind": i["kind"], "lo": i["m"][1], "hi": i["m"][3], "seen": not i.get("inferred")})
        bal = []
        # a "balcony" under 0,6 m tall is a stone ledge or a sill, not a balcony (real ones measured 1,0 m and more)
        for q in sorted([i for i in row if i["kind"] == "balcony" and fl < n - 1 and i["m"][3] - i["m"][1] >= 0.6], key=lambda i: i["m"][0]):   # attic: none
            if bal and q["m"][0] < bal[-1][1] - 0.2:
                bal[-1][1] = max(bal[-1][1], q["m"][2])
            else:
                bal.append([q["m"][0], q["m"][2]])
        floors[fl] = {"ops": [m for m in merged if m["x1"] - m["x0"] >= 0.5], "bal": bal}
    typical = range(2, n - 1)
    every = [m for fl in typical for m in floors[fl]["ops"]]
    cen_ = lambda m: (m["x0"] + m["x1"]) / 2

    def bridge(m):
        """a box over two narrower openings seen in the same place on other floors (one box caught a pair)"""
        inner = sorted(cen_(q) for q in every if q is not m and m["x0"] < cen_(q) < m["x1"] and q["x1"] - q["x0"] < 0.7 * (m["x1"] - m["x0"]))
        return len(inner) >= 2 and inner[-1] - inner[0] > 0.4
    pts = sorted((cen_(m), m["x1"] - m["x0"], m["seen"]) for m in every if not bridge(m))
    # openings join one column when their centres are closer than 1,2 m and than 0,9 x the narrower one's width
    # (pairs of narrow windows side by side are two columns, not one)
    cols = []
    for x, w, seen in pts:
        if cols and x - cols[-1]["x"][-1] < min(1.2, 0.9 * min(w, cols[-1]["w"][-1][0])):
            cols[-1]["x"].append(x); cols[-1]["w"].append((w, seen))
        else:
            cols.append({"x": [x], "w": [(w, seen)]})
    axes = []
    for c in cols:
        if len(c["x"]) >= 2:
            ws = [w for w, s in c["w"] if s] or [w for w, s in c["w"]]
            axes.append((float(np.median(c["x"])), float(np.median(ws))))
    out = []
    for fl in range(n):
        ops, bal = floors[fl]["ops"], floors[fl]["bal"]
        if fl in typical:
            split = []
            for m in ops:                                    # a box over a pair: one opening per column it covers
                inside_ = [a for a in axes if m["x0"] < a[0] < m["x1"]]
                if bridge(m) and len(inside_) >= 2:
                    split += [dict(m, x0=a[0] - a[1] / 2, x1=a[0] + a[1] / 2) for a in inside_]
                else:
                    split.append(m)
            ops[:] = split
            for m in ops:
                cx = (m["x0"] + m["x1"]) / 2
                ax_ = min(axes, key=lambda a: abs(a[0] - cx), default=None)
                if ax_ and abs(ax_[0] - cx) < 0.9:
                    m["x0"], m["x1"] = ax_[0] - ax_[1] / 2, ax_[0] + ax_[1] / 2
            edges = [e for a in axes for e in (a[0] - a[1] / 2 - 0.3, a[0] + a[1] / 2 + 0.3)]
            for q in bal:
                for j in (0, 1):
                    e = min(edges, key=lambda e: abs(e - q[j]), default=None)
                    if e is not None and abs(e - q[j]) < 0.9:
                        q[j] = e
        if fl in typical and len(bal) >= 2:                  # hidden bay on a balcony floor: stamp the floor's balcony
            for m in ops:
                cx = (m["x0"] + m["x1"]) / 2
                hid = any(h_["m"][0] <= cx <= h_["m"][2] and h_["m"][1] <= lines[fl] + 1 <= h_["m"][3] for h_ in f.get("hidden", []))
                if hid and not any(min(m["x1"], q[1]) - max(m["x0"], q[0]) > 0.3 for q in bal):
                    bal.append([m["x0"] - 0.3, m["x1"] + 0.3, True])
        win = [m["hi"] for m in ops if m["kind"] == "window" and m["seen"]]
        head = min(float(np.median(win)) if win else lines[fl + 1] - 0.6, lines[fl + 1] - 0.3)
        for m in ops:
            a_, b_, k = max(0.0, m["x0"]), min(W, m["x1"]), m["kind"]
            if fl == 0:
                sill, top = street_at(f, (a_ + b_) / 2), min(m["hi"], lines[1] - 0.3)   # down to the street (A04)
                if k == "window" and m["lo"] < 0.6:
                    k = "shopfront"                          # down to the pavement on the ground floor
            else:
                over = any(min(b_, q[1]) - max(a_, q[0]) > 0.3 for q in bal)
                k = "balcony door" if over else k
                sill = lines[fl] + 0.05 if over else max(lines[fl] + 0.6, min(m["lo"], head - 1.0))
                top = head
            out.append({"floor": fl, "kind": k, "x0": round(a_, 2), "x1": round(b_, 2), "sill": round(sill, 2), "head": round(top, 2),
                        "inferred": not m["seen"]})
        for q in bal:
            out.append({"floor": fl, "kind": "balcony", "x0": round(max(0, q[0]), 2), "x1": round(min(W, q[1]), 2),
                        "sill": round(lines[fl], 2), "head": round(lines[fl] + 1.0, 2), "inferred": len(q) > 2})
    return out


def symmetry(f, out):
    """Template + repetition grid + symmetry (after the user's note).
    1. Mirror axis: the line that best maps the openings seen onto each other (searched, not assumed).
    2. Typical floors: every opening takes one template width (median of the single openings really seen) and sits on
       columns mirrored about the axis.
    3. Other floors: mirrored pairs get equal width and mirrored places (a seen opening wins over a hidden one); a hidden
       opening inside the mirror of a bigger seen one is replaced by that mirror.
    4. Balconies: from the doors they serve (on the wall, so free of perspective) plus the side margin of the middle
       balcony, where the photo's perspective is smallest."""
    W, items = f["facade_m"], f["items"]
    n = len(f["floor_lines_m"])
    typical = set(range(2, n - 1))
    hidden = f.get("hidden", [])

    def in_hidden(x, z):
        return any(h["m"][0] <= x <= h["m"][2] and h["m"][1] <= z <= h["m"][3] for h in hidden)

    cen = lambda o: (o["x0"] + o["x1"]) / 2
    ops = [o for o in out if o["kind"] != "balcony"]
    seen = [o for o in ops if not o.get("inferred") and not in_hidden(cen(o), (o["sill"] + o["head"]) / 2)]
    cs = [cen(o) for o in seen]
    axis = float(min(np.arange(0.35 * W, 0.65 * W, 0.01), key=lambda a: sum(min(abs(2 * a - c - d) for d in cs) for c in cs)))
    # TEST, not a rule (user): symmetrical only if most openings seen have a mirror partner on the same floor within 0,8 m
    hits = sum(1 for o in seen if any(abs((2 * axis - cen(o)) - cen(q)) < 0.8 for q in seen if q["floor"] == o["floor"]))
    share = hits / max(1, len(seen))
    if share < 0.6:
        print("not symmetrical: %d of %d openings have a mirror partner; column grid only" % (hits, len(seen)))
        return out, None
    if abs(axis - W / 2) > 0.08 * W:                       # a mirror line far from the middle: few columns pair by chance
        print("not symmetrical: the best mirror line is %.2f m from the facade's middle (more than 8 %% of %.1f m); column grid only"
              % (abs(axis - W / 2), W))
        return out, None
    print("symmetrical: %d of %d openings have a mirror partner" % (hits, len(seen)))
    singles = [i["m"][2] - i["m"][0] for i in items if i["floor"] in typical and i["kind"] == "window"
               and not i.get("inferred") and i["m"][2] - i["m"][0] < 2.2]
    tw = float(np.median(singles)) if singles else None
    offs = sorted((abs(cen(o) - axis), o["x1"] - o["x0"]) for o in ops if o["floor"] in typical and o["x1"] - o["x0"] < 3.0)
    groups = []                                          # column offsets from the axis, over all typical floors
    for d, w in offs:
        if groups and d - groups[-1][-1][0] < min(0.9, 0.9 * (tw or 1.0)):
            groups[-1].append((d, w))
        else:
            groups.append([(d, w)])
    # a column ON the axis only when its openings sit close to it (under a quarter of the template width): a pair of
    # narrow windows either side of the axis stays a pair. Each column keeps its own width when it differs from the
    # template by more than 25 % on the narrow side (narrow windows beside wide balcony doors)
    col = [0.0 if np.mean([d for d, _ in g]) < 0.25 * (tw or 2.4) else float(np.mean([d for d, _ in g])) for g in groups]
    colw = []
    for g in groups:
        w_ = float(np.median([w for _, w in g]))
        colw.append(w_ if tw and w_ < 0.75 * tw else tw)       # only narrower columns (wider ones are often merged boxes)
    res = []
    for fl in range(n):
        row = [o for o in ops if o["floor"] == fl]
        if fl in typical and tw:
            cols = sorted({axis + s_ * x for x in col for s_ in (-1, 1)})
            split = []
            for o in row:                                     # one box over two doors (merged): one opening per column
                inside_ = [c for c in cols if o["x0"] <= c <= o["x1"]]
                if o["x1"] - o["x0"] >= 3.0 and len(inside_) >= 2:
                    split += [dict(o, x0=c - 0.1, x1=c + 0.1) for c in inside_]
                else:
                    split.append(o)
            for o in split:
                k_ = min(range(len(col)), key=lambda i: abs(abs(cen(o) - axis) - col[i]))
                d, w_ = col[k_], colw[k_]
                c2 = axis + (d if cen(o) >= axis else -d)
                res.append(dict(o, x0=round(c2 - w_ / 2, 2), x1=round(c2 + w_ / 2, 2)))
            continue
        hid = lambda o: bool(o.get("inferred")) or in_hidden(cen(o), (o["sill"] + o["head"]) / 2)
        # pair by order (1st from the left with 1st from the right ...): robust to the perspective shift of parts that
        # stand out of the wall, like bay windows. Hidden ones are left out and rebuilt by mirroring.
        vis = sorted([o for o in row if not hid(o)], key=cen)
        out_fl = []
        i, j = 0, len(vis) - 1
        while i < j:
            o, p = vis[i], vis[j]
            if cen(o) < axis < cen(p) and abs((cen(o) + cen(p)) / 2 - axis) < 1.5:
                w2 = ((o["x1"] - o["x0"]) + (p["x1"] - p["x0"])) / 2
                d2 = (abs(cen(o) - axis) + abs(cen(p) - axis)) / 2
                out_fl.append(dict(o, x0=round(axis - d2 - w2 / 2, 2), x1=round(axis - d2 + w2 / 2, 2)))
                out_fl.append(dict(p, x0=round(axis + d2 - w2 / 2, 2), x1=round(axis + d2 + w2 / 2, 2)))
                i += 1; j -= 1
            else:
                break
        rest = vis[i:j + 1]
        for o in rest:
            c, w = cen(o), o["x1"] - o["x0"]
            if abs(c - axis) < 0.6 + w / 4:                      # the middle one: centred on the axis
                out_fl.append(dict(o, x0=round(axis - w / 2, 2), x1=round(axis + w / 2, 2)))
                continue
            out_fl.append(o)
            m0, m1 = 2 * axis - o["x1"], 2 * axis - o["x0"]      # its mirror falls behind the tree: draw it there
            if any(h["m"][0] - 0.5 <= m0 and m1 <= h["m"][2] + 0.5 for h in hidden) and not any(
                    min(m1, q["x1"]) - max(m0, q["x0"]) > 0.3 for q in out_fl):
                out_fl.append(dict(o, x0=round(m0, 2), x1=round(m1, 2), inferred=True))
        res += out_fl
    lines_ = f["floor_lines_m"]
    # balconies from their doors
    bal = [o for o in out if o["kind"] == "balcony"]
    margin = None
    for fl in sorted(typical):
        mid = [i for i in items if i["floor"] == fl and i["kind"] == "balcony" and i["m"][0] < axis < i["m"][2]
               and i["m"][2] - i["m"][0] < 5]
        if mid and tw:
            margin = ((mid[0]["m"][2] - mid[0]["m"][0]) - tw) / 2
            break
    margin = margin if margin is not None and 0.2 < margin < 1.2 else 0.5
    uniq = []
    for b in sorted(bal, key=lambda b: bool(b.get("inferred"))):
        if not any(u["floor"] == b["floor"] and min(u["x1"], b["x1"]) - max(u["x0"], b["x0"]) > 0.5 * (b["x1"] - b["x0"]) for u in uniq):
            uniq.append(b)
    for b in uniq:
        doors = [r for r in res if r["floor"] == b["floor"] and min(b["x1"], r["x1"]) - max(b["x0"], r["x0"]) > 0.3]
        if b["floor"] in typical and doors:
            res.append(dict(b, x0=round(min(r["x0"] for r in doors) - margin, 2), x1=round(max(r["x1"] for r in doors) + margin, 2)))
        elif b["x0"] < axis < b["x1"]:                      # e.g. the terrace rail over the bay windows: mirror it
            d = max(axis - b["x0"], b["x1"] - axis)
            res.append(dict(b, x0=round(axis - d, 2), x1=round(axis + d, 2)))
        else:
            res.append(b)
    # mirror (symmetrical facades): an opening whose mirror partner on the same floor has a balcony gets one too
    for fl in sorted(typical):
        bls = [r for r in res if r["floor"] == fl and r["kind"] == "balcony"]
        for r in [q for q in res if q["floor"] == fl and q["kind"] != "balcony"]:
            if any(min(r["x1"], b["x1"]) - max(r["x0"], b["x0"]) > 0.3 for b in bls):
                continue
            m0, m1 = 2 * axis - r["x1"], 2 * axis - r["x0"]
            mb = [b for b in bls if min(m1, b["x1"]) - max(m0, b["x0"]) > 0.3]
            if mb and abs(cen(r) - axis) > 0.6:
                b = mb[0]
                res.append(dict(b, x0=round(2 * axis - b["x1"], 2), x1=round(2 * axis - b["x0"], 2), inferred=True))
                r.update(kind="balcony door", sill=round(lines_[fl] + 0.05, 2), inferred=True)
                bls = [q for q in res if q["floor"] == fl and q["kind"] == "balcony"]
    # repetition (stamp): on a typical floor where most openings have a balcony, an opening without one gets the floor's
    # template balcony and becomes a balcony door (inferred)
    lines = f["floor_lines_m"]
    for fl in sorted(typical):
        opn = [r for r in res if r["floor"] == fl and r["kind"] != "balcony"]
        bls = [r for r in res if r["floor"] == fl and r["kind"] == "balcony"]
        cov = lambda r: any(min(r["x1"], b["x1"]) - max(r["x0"], b["x0"]) > 0.3 for b in bls)
        if opn and sum(map(cov, opn)) >= 0.6 * len(opn):
            for r in opn:
                # only in a column that has balconies on most typical floors (a column of plain windows keeps none)
                same = [q for q in res if q["floor"] in typical and q["kind"] != "balcony" and abs(cen(q) - cen(r)) < 0.4]
                withb = [q for q in same if any(b["floor"] == q["floor"] and b["kind"] == "balcony" and min(q["x1"], b["x1"]) - max(q["x0"], b["x0"]) > 0.3 for b in res)]
                if not cov(r) and len(withb) >= 0.6 * len(same):
                    res.append({"floor": fl, "kind": "balcony", "x0": round(r["x0"] - margin, 2), "x1": round(r["x1"] + margin, 2),
                                "sill": round(lines[fl], 2), "head": round(lines[fl] + 1.0, 2), "inferred": True})
                    r.update(kind="balcony door", sill=round(lines[fl] + 0.05, 2), inferred=True)
    # ground floor: openings in one rhythm (shopfronts and the entrance under the same arches) share one width and one
    # head height, the medians of the ground floor; the entrance keeps its kind
    g0 = [r for r in res if r["floor"] == 0 and r["kind"] != "balcony"]
    if len(g0) >= 3:
        ws = [r["x1"] - r["x0"] for r in g0]
        if max(ws) <= 1.4 * min(ws):                         # one rhythm only (no wide garage door etc.)
            gw, gh = float(np.median(ws)), float(np.median([r["head"] for r in g0]))
            for r in g0:
                c = (r["x0"] + r["x1"]) / 2
                r.update(x0=round(c - gw / 2, 2), x1=round(c + gw / 2, 2), head=round(gh, 2))
            print("ground floor: %d openings, one width %.2f m, head %.2f m" % (len(g0), gw, gh))
    # one opening height on the typical floors (same rule as the width): the median head above each floor line
    rel = [r["head"] - lines[r["floor"]] for r in res if r["floor"] in typical and r["kind"] != "balcony" and not r.get("inferred")]
    if rel:
        th = float(np.median(rel))
        for r in res:
            if r["floor"] in typical and r["kind"] != "balcony":
                r["head"] = round(lines[r["floor"]] + th, 2)
        print("template opening height %.2f m above the floor" % th)
    print("axis %.2f m (facade centre %.2f), template width %s m, balcony margin %.2f m, columns %s"
          % (axis, W / 2, round(tw, 2) if tw else None, margin, [round(c, 2) for c in col]))
    return res, axis


def elevation(f, ops):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Rectangle
    W, H = f["facade_m"], f["height_m"]
    fig, ax = plt.subplots(figsize=(6.4, 8.6), dpi=150)
    fig.patch.set_facecolor(PAPER); ax.set_facecolor(PAPER)
    s0, s1 = street_at(f, 0), street_at(f, W)                 # the street at the left and right ends (A04: may slope)
    ax.add_patch(Polygon([(0, s0), (W, s1), (W, H), (0, H)], closed=True, fc="#D9D9D4", ec=INK, lw=1.4))
    if s0 != s1:
        ax.text(W / 2, min(s0, s1) - 0.6, f"street slopes {abs(s1 - s0):.2f} m along the facade (LiDAR)", ha="center",
                fontsize=6, family="monospace")
    for fl, z in enumerate(f["floor_lines_m"]):
        if fl:
            ax.plot([0, W], [z, z], color="#8A8A85", lw=0.6, ls=(0, (4, 3)))
        ax.text(W + 0.4, z + 0.8, f"floor {fl}  +{z:.1f} m", fontsize=6.5, family="monospace", va="center")
    for o in ops:
        if o["kind"] == "balcony":
            ax.add_patch(Rectangle((o["x0"], o["sill"]), o["x1"] - o["x0"], (o["head"] - o["sill"]) if o.get("head", 0) > o["sill"] else 1.0, fc="none", ec=COL["balcony"], lw=1.4, hatch="||||",
                                   ls=(0, (3, 2)) if o.get("inferred") else "-"))
        elif o.get("arch_m"):                               # A08: an arched opening
            r_, w_ = o["arch_m"], o["x1"] - o["x0"]
            t_ = np.linspace(np.pi, 0, 24)
            pts = [(o["x0"], o["sill"]), (o["x0"], o["head"] - r_)] + \
                  [(o["x0"] + w_ / 2 + w_ / 2 * np.cos(a), o["head"] - r_ + r_ * np.sin(a)) for a in t_] + [(o["x1"], o["sill"])]
            ax.add_patch(Polygon(pts, closed=True, fc=COL[o["kind"]], ec=INK, lw=0.6, alpha=0.45 if o.get("inferred") else 0.9))
        else:
            ax.add_patch(Rectangle((o["x0"], o["sill"]), o["x1"] - o["x0"], o["head"] - o["sill"], fc=COL[o["kind"]], ec=INK, lw=0.6,
                                   alpha=0.45 if o.get("inferred") else 0.9, hatch="////" if o.get("inferred") else None))
    # A06 (Alvaro): the areas hidden by trees are drawn again (A05 had taken them out)
    for h_ in f.get("hidden", []):
        x0, z0, x1, z1 = h_["m"]
        if x1 < 0 or x0 > W:
            continue
        x0, x1 = max(0.0, x0), min(W, x1)
        ax.add_patch(Rectangle((x0, z0), x1 - x0, min(z1, H) - z0, fc="none", ec="#3F8F5A", lw=0.9, ls=(0, (3, 2))))
        ax.text(x0 + 0.3, min(z1, H) - 0.9, "hidden by a tree", fontsize=5.5, color="#3F8F5A", family="monospace")
    if f.get("axis"):
        ax.plot([f["axis"], f["axis"]], [-0.5, H + 0.5], color="#C4473A", lw=0.6, ls=(0, (8, 3, 2, 3)))
        ax.text(f["axis"] + 0.2, H + 0.6, "mirror axis", fontsize=5.5, color="#C4473A", family="monospace")
    ax.annotate("", (0, -1.2), (W, -1.2), arrowprops=dict(arrowstyle="<->", lw=0.8))
    lim = (f.get("model3d") or {}).get("limits_m")
    if lim:                                                  # A14: on the 3D model, the A06 limits are marked, not cut
        for x_ in lim:
            ax.plot([x_, x_], [0, H], color="#C4473A", lw=0.9, ls=(0, (5, 3)))
        ax.text((lim[0] + lim[1]) / 2, H + 1.4, "the building's limits on the photo: %.1f m" % (lim[1] - lim[0]), ha="center",
                fontsize=5.5, color="#C4473A", family="monospace")
    if f.get("model3d"):
        ax.text(W / 2, -2.2, f"{W:.1f} m street front (Catastro = NOMAD 3D model)", ha="center", fontsize=7, family="monospace")
        ax.text(W / 2, -3.1, "height and width of NOMAD's 3D model; floors as measured on the photo,\n"
                             "every height scaled by %.2f to the model's height" % f["model3d"]["height_factor"],
                ha="center", va="top", fontsize=5.5, family="monospace", color="#555555")
    elif f.get("catastro_front_m"):                          # A06: the building's own limits on the photo
        ax.text(W / 2, -2.2, f"{W:.1f} m between the building's limits on the photo (Catastro street front {f['catastro_front_m']:.1f} m)",
                ha="center", fontsize=6.5, family="monospace")
    else:
        ax.text(W / 2, -2.2, f"{W:.1f} m street front (Catastro)", ha="center", fontsize=7, family="monospace")
    ax.annotate("", (-1.2, 0), (-1.2, H), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(-2.0, H / 2, f"{H:.1f} m (City in 3D model)" if f.get("fit") else
            f"{H:.1f} m (3D model; LiDAR {f['model3d']['lidar_top_m']:.1f} m)" if f.get("model3d")
            else f"{H:.1f} m (ICGC LiDAR)", rotation=90, ha="center", va="center", fontsize=7, family="monospace")
    for k, c in [(k, c) for k, c in COL.items() if any(o["kind"] == k for o in ops)]:   # only the kinds drawn (A08)
        ax.add_patch(Rectangle((0, 0), 0, 0, fc=c, label=k))
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=4, frameon=False, fontsize=7)
    ax.set_xlim(-3.5, W + 4.5); ax.set_ylim(-4.6 if f.get("model3d") else -3, H + (2 if (f.get("model3d") or {}).get("limits_m") else 1)); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(f"{f['address']}: facade drawn by NOMAD from a photo" + (", on NOMAD's 3D model" if f.get("model3d") else ""),
                 fontsize=9, loc="left")
    fig.text(0.02, 0.03, "Hatched / dashed = inferred: hidden by a tree, taken from the same column or floor.", fontsize=5.5, family="monospace")
    marked = sorted({o["floor"] for o in ops if o.get("by") == "person"})    # A24: say whose openings they are
    who = ("Openings: floors %s as Alvaro marked them on the photo; the others found by Grounding DINO, tidied per floor."
           % ", ".join(map(str, marked)) if marked else "Openings found by Grounding DINO, tidied per floor.")
    fig.text(0.02, 0.01, who + " Photo: Dirección General del Catastro, accessed " + accessed() + ".",
             fontsize=5.5, family="monospace")
    fig.savefig(D / "elevation.png", facecolor=PAPER, bbox_inches="tight"); plt.close(fig)


def quad(x0, x1, z0, z1, y):
    return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]


def model3d(f, ops):
    """Facade wall with the openings cut out (wall = strips between openings), glass set back, balcony slabs out.
    Not run: the 3D facade waits until it is asked for (user, 10 Nov)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    W, H, DEP = f["facade_m"], f["height_m"], 12.0
    faces, cols = [], []
    xs = sorted({0.0, W} | {o["x0"] for o in ops if o["kind"] != "balcony"} | {o["x1"] for o in ops if o["kind"] != "balcony"})
    holes = [o for o in ops if o["kind"] != "balcony"]
    for a, b in zip(xs, xs[1:]):                            # each vertical strip: wall wherever no opening
        cuts = sorted((o["sill"], o["head"]) for o in holes if o["x0"] <= a + 1e-6 and o["x1"] >= b - 1e-6)
        z = 0.0
        for s, h in cuts + [(H, H)]:
            if s > z + 1e-6:
                faces.append(quad(a, b, z, s, 0)); cols.append("#D9D9D4")
            z = max(z, h)
    for o in holes:                                         # glass 0,25 m back
        faces.append(quad(o["x0"], o["x1"], o["sill"], o["head"], 0.25)); cols.append(COL[o["kind"]])
    for o in ops:
        if o["kind"] == "balcony":
            x0, x1, s = o["x0"], o["x1"], o["sill"]
            faces.append([(x0, 0, s), (x1, 0, s), (x1, -0.9, s), (x0, -0.9, s)]); cols.append("#8A8A85")
            faces.append(quad(x0, x1, s, s + 1.0, -0.9)); cols.append(COL["balcony"])
    faces += [[(0, 0, H), (W, 0, H), (W, DEP, H), (0, DEP, H)], [(0, 0, 0), (0, DEP, 0), (0, DEP, H), (0, 0, H)]]
    cols += ["#BDBDB8", "#C9C9C4"]
    fig = plt.figure(figsize=(7.5, 7.5), dpi=150); fig.patch.set_facecolor(PAPER)
    ax = fig.add_subplot(projection="3d"); ax.set_facecolor(PAPER)
    ax.add_collection3d(Poly3DCollection(faces, facecolors=cols, edgecolors=[("#555" if c != "#D9D9D4" else c) for c in cols],
                                         linewidths=0.3))
    ax.set_xlim(-2, W + 2); ax.set_ylim(-6, DEP); ax.set_zlim(0, H)
    ax.set_box_aspect((W + 4, DEP + 6, H)); ax.view_init(elev=14, azim=-62); ax.axis("off")
    ax.set_title(f"{f['address']}: the same facade in 3D, openings cut in the wall", fontsize=9, loc="left")
    fig.savefig(D / "facade_3d.png", facecolor=PAPER, bbox_inches="tight"); plt.close(fig)


def uniform(meas, n, top, principal=False):
    """User's rule (12 Nov): the ground floor has its own height g, every floor above one same height s, both rounded to
    5 cm. meas = [[floor, line m], ...] measured on the photo; top = the facade's top from LiDAR. Best fit on a 5 cm grid,
    with the top floor ending no more than 0,5 m above the LiDAR top. A23: with principal=True (read() found a principal
    floor), floor 1 has its own height p too (0,5 m or more over s). Returns (error, g, s, p or None)."""
    best = None
    for g in np.arange(2.5, 7.01, 0.05):
        for s_ in np.arange(2.6, 4.51, 0.05):
            for p in (np.arange(s_ + 0.5, 6.01, 0.05) if principal else [None]):
                p_ = s_ if p is None else p
                if g + p_ + (n - 2) * s_ > top + 0.5:
                    continue
                e = float(np.sqrt(np.mean([(z - (g if k == 1 else g + p_ + (k - 2) * s_)) ** 2 for k, z in meas])))
                if best is None or e < best[0]:
                    best = (e, round(float(g), 2), round(float(s_), 2), None if p is None else round(float(p), 2))
    return best


def floors_uniform(f):
    """The floor lines from the uniform rule; measured on the analysed photo when there is an inventory, else the lines
    the reader measured (balcony bottoms). A24: floor lines a person drew are kept as drawn."""
    n = len(f["floor_lines_m"])
    if (f.get("floor_rule") or {}).get("by"):
        print("floors: drawn by a person, kept: %s m" % f["floor_lines_m"])
        return f
    inv_p = D / "inventory.json"
    meas = [[k, z] for k, z, _ in json.load(open(inv_p, encoding="utf-8")).get("floor_photo", [])] if inv_p.exists() else []
    if len(meas) < 2:
        meas = [[k, z] for k, z in enumerate(f["floor_lines_measured_m"]) if k >= 1]
    principal = bool((f.get("floor_rule") or {}).get("principal_m"))      # A23: read() found a principal floor
    e, g, s_, p = uniform(meas, n, f["height_m"], principal)
    p_ = s_ if p is None else p
    lines = [0.0] + [round(g if k == 1 else g + p_ + (k - 2) * s_, 2) for k in range(1, n)]
    f["floor_lines_m"] = lines
    f["floor_rule"] = {"ground_m": g, "upper_m": s_, "cornice_band_m": round(f["height_m"] - (lines[-1] + s_), 2),
                       "rounded_to_m": 0.05, "fit_rms_m": round(e, 2), "measured_m": meas,
                       "city_model_m": round(5 + 3 * (n - 1), 1), "lidar_top_m": f["height_m"]} | ({"principal_m": p} if p else {})
    print("floors: ground %.2f m,%s every upper floor %.2f m (5 cm steps; photo fit %.2f m rms); top floor ends at %.2f m, "
          "LiDAR facade top %.2f m, city model estimate %.1f m" % (g, " principal floor %.2f m," % p if p else "", s_, e,
                                                                   lines[-1] + s_, f["height_m"], 5 + 3 * (n - 1)))
    # HEIGHT CHECK (Alvaro, A03): the scale up stays the measured LiDAR height; the NOMAD app's estimate (5 m + 3 m per
    # upper floor, from the Catastro floors) is reported next to it, and a difference over 3 m is flagged
    app_h = 5 + 3 * (n - 1)
    f["floor_rule"]["app_vs_lidar_m"] = round(f["height_m"] - app_h, 1)
    if abs(f["height_m"] - app_h) > 3:
        print("! height: LiDAR facade top %.1f m, NOMAD app estimate %.1f m (%d floors): %+.1f m. The scale uses LiDAR; "
              "the app's 3D height for this building is off by that much" % (f["height_m"], app_h, n, f["height_m"] - app_h))
    return f


def from_inventory(f, inv):
    """Every floor drawn from its type in the inventory (step 3b): the same openings on every floor of a type, at that
    floor's line; a window over a balcony is its balcony door; the ground floor from the inventory's ground openings."""
    lines = f["floor_lines_m"]
    ops = [{"floor": 0, "kind": g["kind"], "x0": g["x0"], "x1": g["x1"], "sill": street_at(f, (g["x0"] + g["x1"]) / 2),
            "head": round(min(g["head"], lines[1] - 0.3), 2), "inferred": False} for g in inv["ground"]]
    for t in inv["types"]:
        bal = [o for o in t["openings"] if o["kind"] == "balcony"]
        top_head = max([o["head"] for o in t["openings"] if o["kind"] != "balcony"] or [2.4])
        person = t.get("by") == "person"                         # A24: drawn by a person, kept as drawn
        for k in t["floors"]:
            z = lines[k]
            room = (lines[k + 1] if k + 1 < len(lines) else f["height_m"]) - z - 0.3    # up to the next floor (or cornice), minus a lintel
            fit_ = 1.0 if person else min(1.0, room / top_head)  # a lower floor (often the top one) keeps the openings, scaled to fit
            for o in t["openings"]:
                if o["kind"] == "balcony":
                    ops.append({"floor": k, "kind": "balcony", "x0": o["x0"], "x1": o["x1"], "sill": round(z + o["sill"] if person else z, 2),
                                "head": round(z + o["head"] if person else z + 1.0, 2), "inferred": False} | ({"by": "person"} if person else {}))
                    continue
                # A16 (Alvaro): an opening standing over a balcony is its balcony DOOR, and a balcony door touches the
                # floor (Diagonal 417's centre doors were read 0,44 m up, as windows)
                # (A17, Alvaro: behind a continuous balcony too: Diagonal 417's attic openings are balcony doors)
                over = any(min(o["x1"], b["x1"]) - max(o["x0"], b["x0"]) > 0.3 for b in bal)
                ops.append({"floor": k, "kind": "balcony door" if over else "window", "x0": o["x0"], "x1": o["x1"],
                            "sill": round(z if over else z + o["sill"] * fit_, 2), "head": round(z + o["head"] * fit_, 2),
                            "inferred": bool(o.get("inferred"))} | ({"by": "person"} if person else {}))
    cen = [(o["x0"] + o["x1"]) / 2 for o in ops if o["floor"] > 0]
    W = f["facade_m"]
    axis = float(min(np.arange(0.35 * W, 0.65 * W, 0.01), key=lambda a: sum(min(abs(2 * a - c - d) for d in cen) for c in cen))) if cen else None
    return ops, axis if axis is not None and abs(axis - W / 2) <= 0.08 * W else None


def unseen(f, x, z):
    """A05: is the point (x m across, z m up) NOT seen on the photo: behind a tree (detector's tree areas) or outside
    the photo (the straightening mask)?"""
    if any(h["m"][0] <= x <= h["m"][2] and h["m"][1] <= z <= h["m"][3] for h in f.get("hidden") or []):
        return True
    mask = cv2.imread(str(D / "straight_mask.png"), cv2.IMREAD_GRAYSCALE) if cv2 is not None else None
    px = f["px"]
    if mask is None or "y0c" not in px:
        return False
    col = int(px["left"] + x / px["m_per_px_x"])
    row = int(px["y0c"] + px["base"] - (z - street_at(f, x)) / px["m_per_px_z"])
    if not (0 <= row < mask.shape[0] and 0 <= col < mask.shape[1]):
        return True
    return mask[row, col] == 0


def complete(f, ops, axis):
    """A05 (Alvaro's corrections on Font de Canyelles 78), for a symmetrical facade drawn from its inventory:
    1. DOOR ON THE AXIS: if the ground-floor opening nearest the mirror axis (centre within 1 m) is not a door, it is the
       entrance door, and the other 'doors' wider than 1,3 m become shopfronts (a glazed opening under 1,3 m is a door,
       Bhavini's rule).
    2. EQUAL SIZES: on the upper floors, windows of about the same width (within 25 %) take one size (the median of
       those seen), and so do balcony doors and balconies; each keeps its centre and its floor.
    3. MIRROR INTO THE UNSEEN: an opening whose mirror place has nothing of its kind, and is NOT seen on the photo (a tree,
       or outside the photo), gets its mirror image there, marked inferred. What is seen is never overwritten."""
    cen = lambda o: (o["x0"] + o["x1"]) / 2
    lines = f["floor_lines_m"]
    # 1. the door on the axis
    g = [o for o in ops if o["floor"] == 0]
    on = sorted([o for o in g if abs(cen(o) - axis) < 1.0], key=lambda o: abs(cen(o) - axis))[:1]   # nearest the axis
    if on and not any(o["kind"] == "door" for o in on):
        on[0]["kind"] = "door"
        for o in g:
            if o is not on[0] and o["kind"] == "door" and o["x1"] - o["x0"] > 1.3:
                o["kind"] = "shopfront"
        print("door on the mirror axis (%.2f m); other wide 'doors' are shopfronts" % axis)
    # 2. equal sizes on the upper floors (sill and head measured from each opening's own floor line)
    for kind in ("window", "balcony door", "balcony"):
        group = sorted([o for o in ops if o["floor"] > 0 and o["kind"] == kind], key=lambda o: o["x1"] - o["x0"])
        sets = []
        for o in group:
            if sets and (o["x1"] - o["x0"]) <= 1.25 * (sets[-1][0]["x1"] - sets[-1][0]["x0"]):
                sets[-1].append(o)
            else:
                sets.append([o])
        for st_ in sets:
            seen_ = [o for o in st_ if not o.get("inferred")] or st_
            w_ = float(np.median([o["x1"] - o["x0"] for o in seen_]))
            s_ = float(np.median([o["sill"] - lines[o["floor"]] for o in seen_]))
            h_ = float(np.median([o["head"] - lines[o["floor"]] for o in seen_]))
            for o in st_:
                c = cen(o)
                o.update(x0=round(c - w_ / 2, 2), x1=round(c + w_ / 2, 2), sill=round(lines[o["floor"]] + s_, 2),
                         head=round(lines[o["floor"]] + h_, 2))
    # 3. mirror into what the photo does not show
    added = 0
    for o in list(ops):
        if o.get("inferred"):
            continue
        m0, m1 = 2 * axis - o["x1"], 2 * axis - o["x0"]
        mc, mz = (m0 + m1) / 2, (o["sill"] + o["head"]) / 2
        if m0 < 0 or m1 > f["facade_m"]:
            continue
        if any(q["floor"] == o["floor"] and q["kind"] == o["kind"] and min(m1, q["x1"]) - max(m0, q["x0"]) > 0.5 * (m1 - m0) for q in ops):
            continue
        if unseen(f, mc, mz):
            ops.append(dict(o, x0=round(m0, 2), x1=round(m1, 2), inferred=True, by="mirror of a seen opening (A05)"))
            added += 1
    print("completed by the mirror axis: %d openings added where the photo does not show the facade" % added)
    return ops


def limits(f, x_from, x_to):
    """A06 (Alvaro): THE BUILDING'S OWN LIMITS on the photo, where the facade ends because the height changes (a taller or
    lower neighbour: the roofline steps by more than 0,2 m, over at least 0,5 m) or the facade's colour changes (the
    parapet band just under the roofline, clear of trees: a lightness change of more than 40 %, over at least 1 m;
    shadows on the parapet change it by 25-40 %). Searched outwards
    from x_from (left) and x_to (right) in metres, the outer window columns. Returns (left, right) in metres of the
    current drawing, None for a side where nothing is found."""
    img = cv2.imread(str(D / "straight.jpg"))
    px = f["px"]
    if img is None or "y0c" not in px:
        return None, None
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    light = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)[..., 0].astype(float)
    paper = np.abs(img.astype(int) - [241, 244, 244]).sum(2) < 25
    sky = ((hsv[..., 2] > 225) & (hsv[..., 1] < 30)) | ((hsv[..., 2] > 150) & (hsv[..., 0] >= 85) & (hsv[..., 0] <= 130) & (hsv[..., 1] < 170)) | paper
    green = (hsv[..., 0] >= 30) & (hsv[..., 0] <= 90) & (hsv[..., 1] > 35)
    top = px["y0c"] + px["top"]
    sx = px["m_per_px_x"]
    col_of = lambda xm: int(px["left"] + xm / sx)
    step = 0.5                                                  # metres between samples

    def sample(xm):
        c = col_of(xm)
        if not 0 <= c < img.shape[1] - 10:
            return None
        run = np.convolve((~sky[:, c:c + 10].any(1)).astype(int), np.ones(15, int), "valid")
        roof = int(np.argmax(run >= 15)) if run.max() >= 15 else None
        band = slice(top + 10, top + 70)
        m = ~green[band, c:c + 10] & ~paper[band, c:c + 10]
        return roof, (float(np.median(light[band, c:c + 10][m])) if m.mean() > 0.2 else None)
    mids = [sample(x) for x in np.arange(x_from, x_to, step)]
    roof0 = np.median([m[0] for m in mids if m and m[0] is not None])
    l0 = np.median([m[1] for m in mids if m and m[1] is not None])

    def step_up(sm):
        return sm is None or (sm[0] is not None and abs(sm[0] - roof0) * f["px"]["m_per_px_z"] > 0.2)

    def colour(sm):
        return sm is not None and sm[1] is not None and abs(sm[1] - l0) > 0.40 * l0
    # HOW SURE (A07, Alvaro: "whenever it is not sure, mirror the side that is more reliable"): a limit is SURE where
    # the facade's colour changes, or where the roofline steps and then stays level (a neighbour's wall, seen face on);
    # it is UNSURE where the roofline keeps rising (a neighbour seen at an angle) or where the photo ends.
    out = []
    for start, direction in ((x_from, -1), (x_to, 1)):
        found, x = None, start
        while 0 <= x <= f["facade_m"] + 4:
            a_, b_, c_ = sample(x), sample(x + direction * step), sample(x + 2 * direction * step)
            if colour(a_) and colour(b_) and colour(c_):
                found = (x - direction * step / 2, True, "facade colour changes")
                break
            if step_up(a_) and step_up(b_):
                level = None not in (b_, c_) and None not in (b_[0], c_[0]) and abs(b_[0] - c_[0]) * f["px"]["m_per_px_z"] <= 0.2
                beyond = [sample(x + j * direction * step) for j in (1, 2, 3)]
                if not level and sum(colour(q) for q in beyond) >= 2:       # the colour confirms it just beyond (2 of 3: a post may stand in front)
                    found = (x - direction * step / 2, True, "roofline changes and the facade colour changes just beyond")
                else:
                    found = (x - direction * step / 2, level, "roofline steps and stays level" if level else
                             ("the photo ends" if a_ is None else "roofline keeps rising (a neighbour seen at an angle)"))
                break
            x += direction * step
        out.append((round(found[0], 2), found[1], found[2]) if found else None)
    return out[0], out[1]


def grid(f, old):
    """A05 (Alvaro): THE FACADE'S GRID, for symmetrical facades. Instead of voting floor by floor (noisy behind trees),
    the upper floors are rebuilt from the columns found when reading the photo (step 3):
      1. COLUMNS: centres of the windows and doors seen on the upper floors that line up (closer than 0,6 x the typical
         width). A column seen on one floor only is kept if it has a mirror partner.
      2. AXIS: the mirror line of the columns (an unpaired column cannot pull it). The facade counts as symmetrical if
         at least 60 % of the sightings have a partner and the axis is within 15 % of the width from the middle.
      3. MIRROR ONLY THE UNSEEN: a column without a partner gets one at its mirror place only if the photo does not show
         that place (a tree, or outside the photo). Pairs are set exactly symmetric.
      4. SIZES: one width per group of similar columns (within 25 %), one sill and one head per kind (window, balcony
         door), measured from each floor line, from the openings seen.
      5. BALCONIES: a column with a balcony seen on any floor gets a balcony and a balcony door (down to the floor line)
         on every typical floor; its mirror column too.
      6. WHICH FLOORS: a floor is typical when at least 60 % of the openings seen on it stand on the columns and they are
         about the template width; other floors (bay windows, attics) keep the drawing they had.
      7. GROUND FLOOR: the opening nearest the axis (within 1 m) is the door, the others shopfronts; openings are mirrored
         into unseen places; they go down to the street line.
    Returns (ops, axis), or None when the facade is not symmetrical (then the drawing it had stays)."""
    W, lines = f["facade_m"], f["floor_lines_m"]
    n = len(lines)
    # 0. ONLY WHERE PART OF THE FACADE IS NOT SEEN (Alvaro): behind trees (over 5 % of the facade) or outside the photo
    #    (under 90 % of the street front in it). A facade seen whole keeps the drawing it had (Sortidor 4: its analysed
    #    drawing splits the pair of narrow windows that one detection box had joined).
    tree_share = sum(max(0, h["m"][2] - h["m"][0]) * max(0, min(h["m"][3], f["height_m"]) - h["m"][1]) for h in f.get("hidden") or []) / (W * f["height_m"])
    street_cover = (f.get("cover") or {}).get("street", 1.0)
    if tree_share <= 0.05 and street_cover >= 0.9:
        print("grid: the whole facade is seen (trees %.0f %%, photo covers %.0f %% of the front): the drawing stays"
              % (100 * tree_share, 100 * street_cover))
        return None
    print("grid: part of the facade is not seen (trees %.0f %%, photo covers %.0f %% of the front)" % (100 * tree_share, 100 * street_cover))
    top_of = lambda k: lines[k + 1] if k + 1 < n else f["height_m"]
    items = [i for i in f["items"] if not i.get("inferred")]
    cen = lambda b: (b[0] + b[2]) / 2
    up = [i for i in items if i["floor"] >= 1 and i["kind"] in ("window", "door") and 0 < cen(i["m"]) < W]
    if len(up) < 4:
        return None
    wmed = float(np.median([i["m"][2] - i["m"][0] for i in up]))
    # 1. columns
    cols = []
    for x, i in sorted(((cen(i["m"]), i) for i in up), key=lambda t: t[0]):
        if cols and x - cols[-1]["xs"][-1] < 0.6 * wmed:
            cols[-1]["xs"].append(x); cols[-1]["items"].append(i)
        else:
            cols.append({"xs": [x], "items": [i]})
    for c in cols:
        c["x"] = float(np.median(c["xs"])); c["floors"] = {i["floor"] for i in c["items"]}
        c["w"] = float(np.median([i["m"][2] - i["m"][0] for i in c["items"]]))
    # 2. axis and the symmetry test
    axis = axis_of([c["x"] for c in cols for _ in c["floors"]], cap=0.5 * wmed)
    partner = lambda c: any(d is not c and abs(2 * axis - c["x"] - d["x"]) < 0.5 * wmed for d in cols) or abs(c["x"] - axis) < 0.25 * wmed
    seen_n = sum(len(c["floors"]) for c in cols)
    paired = sum(len(c["floors"]) for c in cols if partner(c))
    if paired < 0.6 * seen_n or abs(axis - W / 2) > 0.15 * W:
        print("grid: not symmetrical (%d of %d sightings paired, axis %.2f m, middle %.2f m): the drawing stays" % (paired, seen_n, axis, W / 2))
        return None
    keep = [c for c in cols if len(c["floors"]) >= 2 or partner(c)]
    # 3. mirror into the unseen; pairs exactly symmetric
    floors_up = sorted({i["floor"] for i in up})
    for c in list(keep):
        if partner(c):
            continue
        m = 2 * axis - c["x"]
        if 0 < m < W and all(unseen(f, m, lines[k] + 1.0) for k in floors_up):
            keep.append({"x": m, "w": c["w"], "floors": set(), "items": [], "mirrored": True})
    keep.sort(key=lambda c: c["x"])
    for c in keep:
        d = min((d for d in keep if d is not c), key=lambda d: abs(2 * axis - c["x"] - d["x"]), default=None)
        if d is not None and abs(2 * axis - c["x"] - d["x"]) < 0.5 * wmed:
            off = (abs(c["x"] - axis) + abs(d["x"] - axis)) / 2
            c["x_sym"] = axis + off if c["x"] > axis else axis - off
        elif abs(c["x"] - axis) < 0.25 * wmed:
            c["x_sym"] = axis
        else:
            c["x_sym"] = c["x"]
    # REGULAR SPACING (A06, Alvaro): when every column has its mirror partner, the columns stand at one spacing about the
    # axis (the median of the spacings seen)
    xs_ = sorted(c["x_sym"] for c in keep)
    if len(xs_) >= 4 and all(any(abs(2 * axis - a - b) < 0.3 for b in xs_) for a in xs_):
        sp = float(np.median(np.diff(xs_)))
        k_ = len(xs_)
        for j, c in enumerate(sorted(keep, key=lambda c: c["x_sym"])):
            c["x_sym"] = axis + (j - (k_ - 1) / 2) * sp
        print("grid: columns at one spacing, %.2f m" % sp)
    # 5. balconies: seen on any upper floor at a column, and at its mirror
    # WHICH BALCONIES ARE REAL (A05, from Font de Canyelles 78):
    #  - a balcony belongs to the floor line nearest its bottom (Bhavini); its bottom lies between 0,7 m below that line
    #    (the slab under the railing, seen from below) and a third of the floor above it (an awning higher up is not one)
    #  - it is at most twice a window's width
    #  - a 'balcony' box that repeats a window box (same place, same bottom) is that window labelled twice
    near_line = lambda z: min(range(1, n), key=lambda k: abs(lines[k] - z))
    def real_balcony(b):
        k = near_line(b["m"][1])
        dz = b["m"][1] - lines[k]
        if not (-0.7 <= dz <= (top_of(k) - lines[k]) / 3) or b["m"][2] - b["m"][0] > 2 * wmed:
            return False
        bw = b["m"][2] - b["m"][0]
        return not any(w["kind"] == "window" and min(w["m"][2], b["m"][2]) - max(w["m"][0], b["m"][0]) > 0.8 * bw
                       and abs(w["m"][1] - b["m"][1]) < 0.2 for w in items)
    bal = [i for i in items if i["kind"] == "balcony" and real_balcony(i)]
    bal_floors = {near_line(b["m"][1]) for b in bal}
    for c in keep:
        c["balcony"] = any(abs(cen(b["m"]) - c["x"]) < 0.5 * wmed + 0.3 for b in bal)
    for c in keep:
        if any(d["balcony"] and abs(2 * axis - c["x_sym"] - d["x_sym"]) < 0.3 for d in keep):
            c["balcony"] = True
    # 4. sizes: one width per group of similar columns (balcony-door columns and window columns apart)
    for kind in (True, False):
        grp = sorted([c for c in keep if c["balcony"] == kind], key=lambda c: c["w"])
        sets = []
        for c in grp:
            if sets and c["w"] <= 1.25 * sets[-1][0]["w"]:
                sets[-1].append(c)
            else:
                sets.append([c])
        for st_ in sets:
            w_ = float(np.median([c["w"] for c in st_ if not c.get("mirrored")] or [c["w"] for c in st_]))
            for c in st_:
                c["w"] = w_

    # 6. typical floors: their openings stand on the columns and are about the template width
    def typical(k):
        seen_k = [i for i in up if i["floor"] == k]
        if not seen_k:
            return False
        on = [i for i in seen_k if any(abs(cen(i["m"]) - c["x"]) < 0.5 * wmed for c in keep)]
        wide = np.median([i["m"][2] - i["m"][0] for i in seen_k])
        return len(on) >= 0.6 * len(seen_k) and wide <= 1.3 * wmed
    typ = [k for k in range(1, n) if typical(k)]
    # FLOOR LINES FROM THE SILLS (A06, Alvaro): on this kind of facade the windows stand 0,90 m above their floor, so
    # each typical floor's line is its windows' median sill minus 0,90 m; then Bhavini's rule (one ground height, one
    # upper height, 5 cm steps, top floor at most 0,5 m over the LiDAR top) fits them.
    win_cols = [c for c in keep if not c["balcony"]]
    meas = []
    for k in typ:
        sills = [i["m"][1] for i in up if i["floor"] == k and any(abs(cen(i["m"]) - c["x"]) < 0.5 * wmed for c in win_cols)]
        if sills:
            meas.append([k, float(np.median(sills)) - 0.90])
    if len(meas) >= 2:
        e_, g_, s_, _ = uniform(meas, n, f["height_m"])
        lines = [0.0] + [round(g_ + (k - 1) * s_, 2) for k in range(1, n)]
        f["floor_lines_m"] = lines
        f["floor_rule"].update(ground_m=g_, upper_m=s_, from_sills=True, measured_m=meas,
                               cornice_band_m=round(f["height_m"] - (g_ + (n - 1) * s_), 2))
        print("grid: floor lines from the window sills (sill 0,90 m above the floor): ground %.2f m, upper %.2f m" % (g_, s_))

    def rel(balcony, j):
        v = [i["m"][j] - lines[i["floor"]] for i in up if i["floor"] in typ and
             any(abs(cen(i["m"]) - c["x"]) < 0.5 * wmed and c["balcony"] == balcony for c in keep)]
        return float(np.median(v)) if v else None
    # A06 (Alvaro): windows and balcony doors share ONE head (the median of the heads seen, both kinds); window sills
    # stand 0,90 m above their floor line (Alvaro's reading of Font de Canyelles 78; our assumption for this kind of
    # facade, not law); balcony doors go down to the floor line
    heads = [h for h in (rel(False, 3), rel(True, 3)) if h is not None]
    w_head = d_head = float(np.median(heads)) if heads else 2.2
    w_sill = 0.90
    ops = [o for o in old if o["floor"] not in typ and o["floor"] != 0]
    for k in typ:
        z = lines[k]
        room = top_of(k) - z - 0.3
        for c in keep:
            seen_here = any(i["floor"] == k and abs(cen(i["m"]) - c["x"]) < 0.5 * wmed for i in up)
            x0, x1 = round(c["x_sym"] - c["w"] / 2, 2), round(c["x_sym"] + c["w"] / 2, 2)
            if c["balcony"] and (k in bal_floors or all(unseen(f, c["x_sym"], z + 0.5) for _ in [0])):
                ops.append({"floor": k, "kind": "balcony door", "x0": x0, "x1": x1, "sill": round(z + 0.05, 2),
                            "head": round(z + min(d_head, room), 2), "inferred": not seen_here})
                ops.append({"floor": k, "kind": "balcony", "x0": round(x0 - 0.3, 2), "x1": round(x1 + 0.3, 2), "sill": round(z, 2),
                            "head": round(z + 1.0, 2), "inferred": not seen_here})
            else:
                ops.append({"floor": k, "kind": "window", "x0": x0, "x1": x1, "sill": round(z + w_sill, 2),
                            "head": round(z + min(w_head, room), 2), "inferred": not seen_here})
    # 7. ground floor
    g = [i for i in items if i["floor"] == 0 and i["kind"] in ("door", "shopfront", "window") and 0 < cen(i["m"]) < W]
    if g:
        gops = []
        for i in sorted(g, key=lambda i: cen(i["m"])):
            if gops and i["m"][0] < gops[-1]["x1"] - 0.2:
                continue                                         # overlapping boxes: the first one stays
            gops.append({"floor": 0, "kind": "shopfront", "x0": i["m"][0], "x1": i["m"][2], "head": i["m"][3]})
        door = min(gops, key=lambda o: abs((o["x0"] + o["x1"]) / 2 - axis))
        if abs((door["x0"] + door["x1"]) / 2 - axis) < 1.0:
            door["kind"] = "door"
        for o in list(gops):
            m0, m1 = 2 * axis - o["x1"], 2 * axis - o["x0"]
            if o["kind"] == "door" or m0 < 0 or m1 > W:
                continue
            if not any(min(m1, q["x1"]) - max(m0, q["x0"]) > 0.3 for q in gops) and unseen(f, (m0 + m1) / 2, 1.0):
                gops.append(dict(o, x0=m0, x1=m1, inferred=True))
        # RHYTHM TO THE ENDS (A05): the shopfronts repeat their width and spacing towards each end of the facade, one
        # step at a time, as long as the next place fits and the photo does not show it (outside the photo, a tree)
        shops = sorted([o for o in gops if o["kind"] == "shopfront"], key=lambda o: o["x0"])
        if shops:
            sw = float(np.median([o["x1"] - o["x0"] for o in shops]))
            ordered = sorted(gops, key=lambda o: o["x0"])
            gaps = [b["x0"] - a["x1"] for a, b in zip(ordered, ordered[1:]) if b["x0"] - a["x1"] > 0]
            gap = float(np.median(gaps)) if gaps else 0.5
            added = {}
            for side in (-1, 1):                              # one step per side (Alvaro's drawing: one outer shopfront)
                end = min(gops, key=lambda o: o["x0"]) if side < 0 else max(gops, key=lambda o: o["x1"])
                x0 = end["x0"] - gap - sw if side < 0 else end["x1"] + gap
                x1 = x0 + sw
                if 0 <= x0 and x1 <= W and unseen(f, (x0 + x1) / 2, 1.0):
                    added[side] = {"floor": 0, "kind": "shopfront", "x0": x0, "x1": x1, "head": shops[0]["head"], "inferred": True}
                    gops.append(added[side])
            # a symmetrical facade's ground floor too: a step added on one side only is mirrored to the other
            for side, o in list(added.items()):
                if -side not in added:
                    m0, m1 = 2 * axis - o["x1"], 2 * axis - o["x0"]
                    if 0 <= m0 and m1 <= W and not any(min(m1, q["x1"]) - max(m0, q["x0"]) > 0.3 for q in gops):
                        gops.append(dict(o, x0=m0, x1=m1))
        head = float(np.median([o["head"] for o in gops if o["kind"] == "shopfront"] or [o["head"] for o in gops]))
        for o in gops:
            c_ = (o["x0"] + o["x1"]) / 2
            ops.append({"floor": 0, "kind": o["kind"], "x0": round(o["x0"], 2), "x1": round(o["x1"], 2),
                        "sill": street_at(f, c_), "head": round(min(head if o["kind"] == "shopfront" else o["head"], lines[1] - 0.3), 2),
                        "inferred": bool(o.get("inferred"))})
    else:
        ops += [o for o in old if o["floor"] == 0]
    print("grid: axis %.2f m, %d columns (%d mirrored into unseen places), balconies at columns %s, typical floors %s"
          % (axis, len(keep), sum(1 for c in keep if c.get("mirrored")), [j + 1 for j, c in enumerate(keep) if c["balcony"]], typ))
    return ops, axis


def to_limits(f, ops, axis):
    """A06: when the facade's width was ASSUMED (no photo lines at the Catastro width), the drawing is cut to the
    building's own limits found on the photo (limits()), and everything is moved so x = 0 is the left limit. A side
    with no limit found takes the mirror of the other. The Catastro width is kept in the record, with the difference."""
    cols = [o for o in ops if o["floor"] > 0 and o["kind"] != "balcony"]
    if not cols:
        return ops, axis
    x_from, x_to = min(o["x0"] for o in cols), max(o["x1"] for o in cols)
    L_, R_ = limits(f, x_from, x_to)
    if L_ is None and R_ is None:
        return ops, axis
    for name, side in (("left", L_), ("right", R_)):
        print("limit %s: %s" % (name, "%.2f m, %s (%s)" % (side[0], "sure" if side[1] else "UNSURE", side[2]) if side else "not found"))
    sure = lambda side: side is not None and side[1]
    # whenever a side is not sure, it takes the mirror of the side that is (about the windows' axis)
    if sure(L_) and not sure(R_):
        lo, hi = L_[0], 2 * axis - L_[0]
        print("  right limit mirrored from the left (the left is the sure one)")
    elif sure(R_) and not sure(L_):
        lo, hi = 2 * axis - R_[0], R_[0]
        print("  left limit mirrored from the right (the right is the sure one)")
    else:
        lo = L_[0] if L_ else 2 * axis - R_[0]
        hi = R_[0] if R_ else 2 * axis - L_[0]
    f["limits_how"] = {"left": L_, "right": R_}
    lo, hi = max(lo, -2.0), min(hi, f["facade_m"] + 2.0)
    print("building limits on the photo: %.2f to %.2f m (width %.2f m; Catastro street front %.2f m)" % (lo, hi, hi - lo, f["facade_m"]))
    f["catastro_front_m"] = f["facade_m"]
    f["limits_m"] = [lo, hi]
    out = []
    for o in ops:
        if o["x1"] <= lo or o["x0"] >= hi:
            continue
        out.append(dict(o, x0=round(max(o["x0"], lo) - lo, 2), x1=round(min(o["x1"], hi) - lo, 2)))
    for h in f.get("hidden") or []:
        h["m"] = [round(h["m"][0] - lo, 2), h["m"][1], round(h["m"][2] - lo, 2), h["m"][3]]
    if f.get("street"):
        f["street"]["x_ref"] = round(f["street"]["x_ref"] - lo, 2)
    f["facade_m"] = round(hi - lo, 2)
    return out, axis - lo


def measure_sill(f, ops, floors):
    """A08: the windows' sill above their floor, read on the straightened facade: in each window's column, the strongest
    horizontal edge (the stone sill) between 0,5 and 1,2 m above the floor line, the profiles of every window and floor
    taken together. Returns metres, or None if no edge stands out."""
    img = cv2.imread(str(D / ("facade_level.jpg" if (D / "facade_level.jpg").exists() else "facade_photo_m.jpg")), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return None
    sx, sz = f["px"]["m_per_px_x"], f["px"]["m_per_px_z"]
    H_px = img.shape[0]
    edge = np.abs(cv2.Sobel(img.astype(float), cv2.CV_64F, 0, 1, ksize=3))
    zs = np.arange(0.5, 1.2001, 0.02)
    prof = []
    for o in ops:
        if o["kind"] != "window" or o["floor"] not in floors:
            continue
        c0, c1 = int(o["x0"] / sx) + 3, int(o["x1"] / sx) - 3
        z0 = f["floor_lines_m"][o["floor"]]
        rows = [int(round(H_px - (z0 + z) / sz)) for z in zs]
        if c1 > c0 and all(0 <= r < H_px for r in rows):
            prof.append([edge[r, c0:c1].mean() for r in rows])
    if not prof:
        return None
    m = np.median(np.array(prof), 0)
    if m.max() < 1.5 * np.median(m):
        return None
    return float(zs[int(np.argmax(m))])


def axis_windows(f, ops, axis):
    """A08 (Alvaro on Àvila 91), on floors that have both windows and balcony doors: the windows take ONE width (their
    median), stand exactly mirrored about the axis, reach the SAME HEAD as the balcony doors, and their sill is the one
    measured on the photo (measure_sill), kept within 0,80-0,90 m above the floor (Alvaro's rule). A sliver under 0,4 m
    right beside another opening is part of it."""
    lines = f["floor_lines_m"]
    mixed = sorted({o["floor"] for o in ops if o["floor"] > 0 and o["kind"] == "window"} &
                   {o["floor"] for o in ops if o["floor"] > 0 and o["kind"] == "balcony door"})
    if not mixed:
        return ops
    # a sliver (under 0,4 m) right beside another opening (gap under 0,2 m), on either side, is part of it
    holes = [o for o in ops if o["floor"] in mixed and o["kind"] in ("window", "balcony door")]
    for o in sorted(holes, key=lambda o: o["x1"] - o["x0"]):
        if o["x1"] - o["x0"] >= 0.4 or o not in ops:
            continue
        near = [q for q in ops if q is not o and q["floor"] == o["floor"] and q["kind"] in ("window", "balcony door")
                and min(abs(q["x0"] - o["x1"]), abs(o["x0"] - q["x1"])) < 0.2]
        if near:
            q = near[0]
            q.update(x0=min(q["x0"], o["x0"]), x1=max(q["x1"], o["x1"]), merged=True)
            ops = [x for x in ops if x is not o]
    # mirrored balcony columns take ONE size: the clean side's (not made of merged pieces), mirrored; else the mean
    for kind in ("balcony door", "balcony"):
        for o in [x for x in ops if x["floor"] in mixed and x["kind"] == kind]:
            c = (o["x0"] + o["x1"]) / 2
            if c >= axis:
                continue
            m = [q for q in ops if q["floor"] == o["floor"] and q["kind"] == kind and abs(2 * axis - c - (q["x0"] + q["x1"]) / 2) < 0.8]
            if not m:
                continue
            q = m[0]
            src = q if o.get("merged") and not q.get("merged") else o
            if src is o and q.get("merged") is None and not o.get("merged"):
                w_ = ((o["x1"] - o["x0"]) + (q["x1"] - q["x0"])) / 2
                off = (axis - c + (q["x0"] + q["x1"]) / 2 - axis) / 2
                o.update(x0=round(axis - off - w_ / 2, 2), x1=round(axis - off + w_ / 2, 2))
                q.update(x0=round(axis + off - w_ / 2, 2), x1=round(axis + off + w_ / 2, 2))
                continue
            dst = q if src is o else o
            dst.update(x0=round(2 * axis - src["x1"], 2), x1=round(2 * axis - src["x0"], 2), sill=src["sill"], head=src["head"])
    for o in ops:
        o.pop("merged", None)
    doors = [o for o in ops if o["floor"] in mixed and o["kind"] == "balcony door"]
    wins = [o for o in ops if o["floor"] in mixed and o["kind"] == "window"]
    head = float(np.median([o["head"] - lines[o["floor"]] for o in doors]))
    # A18 (Alvaro on Diagonal 417's floor-1 centre window, marked 1,99 x 3,19 m): A WINDOW CLEARLY TALLER THAN THE DOORS
    # (its own head 0,80 m or more above theirs: Diagonal 417's, 1,45 m) is another element, not one of the windows beside
    # the doors: it keeps its own width and head, and the sill measured on its own column (measure_sill), without the
    # 0,80-0,90 m range. Avila 91's twin windows, whose boxes reach 0,39 m over the doors with their carved lintel, stay A08's
    big = [o for o in wins if o["head"] - lines[o["floor"]] >= head + 0.80]
    for o in big:
        s_ = measure_sill(f, [o], [o["floor"]])
        if s_ is not None:
            o["sill"] = round(lines[o["floor"]] + s_, 2)
        o["big"] = True
        print("a big window, its own size: %.2f-%.2f m, %.2f-%.2f m above its floor (sill %s)" % (
            o["x0"], o["x1"], o["sill"] - lines[o["floor"]], o["head"] - lines[o["floor"]], "measured" if s_ is not None else "as read"))
    wins = [o for o in wins if o not in big]
    if not wins:
        return ops
    width = float(np.median([o["x1"] - o["x0"] for o in wins]))
    sill = measure_sill(f, ops, mixed)
    sill_used = min(0.90, max(0.80, sill)) if sill is not None else 0.85
    print("windows by the axis: one width %.2f m, head %.2f m (= balcony doors), sill measured %s m -> %.2f m"
          % (width, head, "%.2f" % sill if sill is not None else "none", sill_used))
    for o in wins:
        c = (o["x0"] + o["x1"]) / 2
        mates = [q for q in wins if q is not o and q["floor"] == o["floor"] and abs(2 * axis - c - (q["x0"] + q["x1"]) / 2) < 0.5]
        if mates:                                            # exactly mirrored about the axis
            off = (abs(c - axis) + abs((mates[0]["x0"] + mates[0]["x1"]) / 2 - axis)) / 2
            c = axis + off if c > axis else axis - off
        z = lines[o["floor"]]
        o.update(x0=round(c - width / 2, 2), x1=round(c + width / 2, 2), sill=round(z + sill_used, 2), head=round(z + head, 2))
    f["windows_rule"] = {"width_m": round(width, 2), "head_m": round(head, 2), "sill_measured_m": sill, "sill_m": sill_used}
    return ops


GROUND_ASK = {"access": "door. doorway. arched doorway. entrance. shop front. shop window. garage door. shutter",
              "window": "window. barred window"}


def arched(gray, box):
    """A08: is an opening arched? The shape of its top edge, column by column (the strongest vertical change of
    brightness in the box's top 45 %): an arch's edge stands lower at the sides than in the middle, by more than 10 % of
    the opening's width; a square head is level. Tested on four buildings: no square opening called arched, but the
    detector's box often stops under the arch's top, so some arches are missed: ground_floor() then lets the openings
    of one rhythm share their shape. Returns True or False."""
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    if w < 20 or h < 20:
        return False
    gy = np.abs(cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=5))
    t = np.array([int(np.argmax(gy[y0:y0 + int(0.45 * h), x])) for x in range(x0 + 2, x1 - 2, max(1, w // 20))])
    k = len(t)
    if k < 10:
        return False
    sides = np.median(np.r_[t[:k // 5], t[-(k // 5):]])
    middle = np.median(t[2 * k // 5:3 * k // 5])
    return (sides - middle) > 0.10 * w


def ground_floor(f, ops):
    """A08 (Alvaro): THE GROUND FLOOR, read again on the straightened photo. No difference between door and shopfront:
    an opening that reaches the street is a 'ground floor access'; one that does not is a 'window'. Each keeps the size
    measured on the photo and its shape (arched or square). A box that holds the centres of two or more smaller ones is
    the detector's 'whole ground floor' box and is dropped. Openings the drawing had marked as inferred (behind trees,
    mirrored) stay."""
    img = cv2.imread(str(D / "facade_photo_m.jpg"))
    if img is None or Image is None:
        return ops
    sx, sz = f["px"]["m_per_px_x"], f["px"]["m_per_px_z"]
    lines = f["floor_lines_m"]
    H_px = img.shape[0]
    g_top = max(0, int(round(H_px - lines[1] / sz)))
    band = Image.fromarray(cv2.cvtColor(img[g_top:], cv2.COLOR_BGR2RGB))
    whole = [(0, 0), (band.width, 0), (band.width, band.height), (0, band.height)]
    found = clean(detect(band, GROUND_ASK), whole)
    cen = lambda b: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    held = lambda o: [q for q in found if q is not o and o["box"][0] < cen(q["box"])[0] < o["box"][2]
                      and (q["box"][2] - q["box"][0]) < 0.7 * (o["box"][2] - o["box"][0])]
    # A13 (Diagonal 415): A LAMP POST IS NOT A PIER. A box holding two or more smaller ones is the 'whole ground floor'
    # box and goes (Avila 91: real stone piers between its openings), UNLESS every gap between the smaller ones is
    # covered by a post standing in front of the facade: thin (at most 1 m), from the street to well above the ground
    # floor (1,5 times its height). Then it is one opening seen behind the post (Diagonal 415's shop window), the box
    # stays and the pieces either side of the post go.
    H_ = img.shape[0]
    poles = [(b[0], b[2]) for b, sc in ask(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)), "lamp post. street light pole. pole", 0.25)
             if (b[2] - b[0]) * sx <= 1.0 and (H_ - b[3]) * sz < 0.5 and (H_ - b[1]) * sz > 1.5 * lines[1]]

    def behind_post(o):
        spans = []
        for q in sorted(held(o), key=lambda q: q["box"][0]):
            if spans and q["box"][0] <= spans[-1][1]:
                spans[-1][1] = max(spans[-1][1], q["box"][2])
            else:
                spans.append([q["box"][0], q["box"][2]])
        gaps = [(a_[1], b_[0]) for a_, b_ in zip(spans, spans[1:])]
        return bool(gaps) and all(any(p0 - 0.15 / sx <= g0 and g1 <= p1 + 0.15 / sx for p0, p1 in poles) for g0, g1 in gaps)
    whole_kept = [o for o in found if len(held(o)) >= 2 and behind_post(o)]
    for o in whole_kept:
        print("ground floor: one opening %.2f-%.2f m behind a lamp post (the pieces either side of the post are not openings)"
              % (o["box"][0] * sx, o["box"][2] * sx))
    gone = {id(q) for o in whole_kept for q in held(o)}
    boxes = [o for o in found if id(o) not in gone and (o in whole_kept or len(held(o)) < 2)]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)
    new = []
    for o in sorted(boxes, key=lambda o: o["box"][0]):
        x0, y0, x1, y1 = o["box"]
        if new and x0 < new[-1]["_x1"] - 5:
            continue                                         # overlapping: the first (best kept by clean) stays
        off = (f.get("limits_m") or [0.0])[0]               # the drawing may be cut to the building's limits (A06)
        xm0, xm1 = x0 * sx - off, x1 * sx - off
        if xm1 <= 0 or xm0 >= f["facade_m"]:
            continue                                         # outside the building's limits
        xm0, xm1 = max(0.0, xm0), min(f["facade_m"], xm1)
        street = street_at(f, (xm0 + xm1) / 2)
        bottom, top = (band.height - y1) * sz, (band.height - y0) * sz
        touches = bottom - street < 0.5 or y1 > 0.97 * band.height   # reaches the street (a ground-floor window's sill is
        #                                                             higher than 0,5 m), or the photo band's bottom
        rise = arched(gray, [x0, y0 + g_top, x1, y1 + g_top])        # (the band ends at the street at the axis)
        new.append({"floor": 0, "kind": "ground floor access" if touches else "window", "x0": round(xm0, 2), "x1": round(xm1, 2),
                    "sill": street if touches else round(bottom, 2), "head": round(min(top, lines[1] - 0.2), 2),
                    "arched": rise, "inferred": False, "_x1": x1})
    for o in new:
        o.pop("_x1")
    # A14 (Alvaro on Diagonal 415's left pilaster: "a clear change in colour, clearly not an entrance"): A BOX THE COLOUR OF
    # THE WALL IS WALL. The ground floor's own wall is what no box covers in the ground floor band (clear of the slab and the
    # pavement); a box whose middle is mostly that colour (35 % or more of its pixels within 15 Lab units of the wall's
    # colour) is a pilaster or a pier, not an opening. Tested on five buildings: the pilaster 53 %, real openings 0-13 %.
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(float)
    off_ = (f.get("limits_m") or [0.0])[0]
    W_px = img.shape[1]
    rb0, rb1 = max(0, int(H_px - (lines[1] - 0.4) / sz)), int(H_px - 0.4 / sz)
    free = np.ones(W_px, bool)
    # the wall is what no opening and no tree covers: the boxes found now, the ground openings inferred behind trees
    # (added back below) and the tree areas themselves (Font de Canyelles 78: trees in the sample made a real access
    # look like wall)
    trees = [{"x0": h_["m"][0], "x1": h_["m"][2]} for h_ in f.get("hidden") or [] if h_["m"][1] < lines[1]]
    for o in new + [q for q in ops if q["floor"] == 0 and q.get("inferred")] + trees:
        free[max(0, int((o["x0"] + off_) / sx)):max(0, int((o["x1"] + off_) / sx))] = False
    free[:max(0, int(off_ / sx))] = False
    free[min(W_px, int((f["facade_m"] + off_) / sx)):] = False
    if rb1 - rb0 > 5 and free.sum() * sx >= 0.5:                # at least 0,5 m of wall to compare with
        wall_lab = np.median(lab[rb0:rb1][:, free].reshape(-1, 3), 0)
        keep_ = []
        for o in new:
            c0, c1 = int((o["x0"] + off_) / sx), int((o["x1"] + off_) / sx)
            mid = lab[rb0:rb1, c0 + (c1 - c0) // 5:max(c0 + (c1 - c0) // 5 + 1, c1 - (c1 - c0) // 5)].reshape(-1, 3)
            like = float((np.linalg.norm(mid - wall_lab, axis=1) < 15).mean()) if mid.size else 0.0
            # ... AND AS SMOOTH AS STONE: a closed shop shutter can be the wall's colour too (Font de Canyelles 78, 37 %),
            # but it is slatted. Fine horizontal texture: the spread of the box's row profile around its own 0,25 m
            # smoothing (grey levels): the pilaster 5, the shutter 13; smooth means under 8
            g_ = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(float)[rb0:rb1, c0 + (c1 - c0) // 5:max(c0 + (c1 - c0) // 5 + 1, c1 - (c1 - c0) // 5)]
            prof_ = g_.mean(1)
            k_ = max(3, int(0.25 / sz) | 1)
            fine = float(np.std(prof_ - np.convolve(np.pad(prof_, k_ // 2, mode="edge"), np.ones(k_) / k_, "valid"))) if prof_.size > k_ else 99.0
            if like >= 0.35 and fine < 8:
                print("ground floor: %.2f-%.2f m is the wall's colour (%d %% of it) and smooth (%.1f): a pilaster, not an opening"
                      % (o["x0"], o["x1"], round(100 * like), fine))
            else:
                if like >= 0.35:
                    print("ground floor: %.2f-%.2f m is the wall's colour (%d %%) but not smooth (%.1f): a closed shutter, kept"
                          % (o["x0"], o["x1"], round(100 * like), fine))
                keep_.append(o)
        new = keep_
        # A21 (Alvaro on Diagonal 417: "the ground floor access is much wider, look at the change of colour"): AN OPENING
        # RUNS UNTIL THE WALL. The detector boxes a shop's middle (417: 156-249 px of a frame from 125 to 277 px). Each
        # access grows outwards, column by column, while the ground floor band there is not the facade's wall colour (more
        # than 20 Lab units from it), and stops at the first 3 columns of wall, at a neighbouring opening, or 2 m out.
        grown = []
        for o in sorted(new, key=lambda o: o["x0"]):
            c0, c1 = int((o["x0"] + off_) / sx), int((o["x1"] + off_) / sx)
            # each column's colour at the opening's own mid-height (30-70 % of it): there a pilaster is plain stone (over
            # the whole band, Sortidor 4's pilaster has a dark base and a lantern, and its last door grew into a shrub)
            m0 = max(0, int(H_px - (o["sill"] + 0.7 * (o["head"] - o["sill"])) / sz))
            m1 = min(H_px, int(H_px - (o["sill"] + 0.3 * (o["head"] - o["sill"])) / sz))
            col_lab = np.median(lab[m0:max(m0 + 1, m1)], 0)
            hsv_g = cv2.cvtColor(img[m0:max(m0 + 1, m1)], cv2.COLOR_BGR2HSV)
            # only through columns clearly DARKER than the wall (Lab lightness 40 or more under it): a shop's dark frame
            # against light stone (Alvaro: "look at the change of colour"); any non-wall colour let Diagonal 413's arches,
            # Sortidor 4's last door and Font de Canyelles 78's access grow into rings, planters and signs
            # ... and not a plant (Sortidor 4: a dark potted shrub beside its last door): green columns stop it too
            plant =(((hsv_g[..., 0] >= 30) & (hsv_g[..., 0] <= 90) & (hsv_g[..., 1] > 35)).mean(0)) > 0.3
            is_wall = (col_lab[:, 0] > wall_lab[0] - 40) | plant
            # never closer than 0,3 m to a neighbouring opening: a pier stays a pier (Diagonal 413's arches had joined)
            pier_ = int(0.3 / sx)
            lo_lim = max([int((q["x1"] + off_) / sx) + pier_ for q in new if q is not o and q["x1"] <= o["x0"]] + [int(off_ / sx)])
            hi_lim = min([int((q["x0"] + off_) / sx) - pier_ for q in new if q is not o and q["x0"] >= o["x1"]] + [min(W_px, int((f["facade_m"] + off_) / sx))])
            for d_ in (-1, 1):
                x, run = (c0 - 1, 0) if d_ < 0 else (c1, 0)
                edge = c0 if d_ < 0 else c1
                while lo_lim <= x < hi_lim and abs(x - (c0 if d_ < 0 else c1)) * sx < 2.0:
                    run = run + 1 if is_wall[x] else 0
                    if run >= 3:
                        break
                    if not is_wall[x]:
                        edge = x if d_ < 0 else x + 1
                    x += d_
                # only a real missed stretch (0,5 m or more: Diagonal 417's shop, 1,2 m) moves the edge; a frame or a
                # shadow of 0,15-0,42 m (Avila 91, Sortidor 4, Diagonal 413) leaves the box as it is
                if abs(edge - (c0 if d_ < 0 else c1)) * sx < 0.5:
                    continue
                if d_ < 0:
                    c0 = edge
                else:
                    c1 = edge
            # a side that did not grow keeps its number exactly (no round trip through pixels)
            nx0 = o["x0"] if c0 == int((o["x0"] + off_) / sx) else round(max(0.0, c0 * sx - off_), 2)
            nx1 = o["x1"] if c1 == int((o["x1"] + off_) / sx) else round(min(f["facade_m"], c1 * sx - off_), 2)
            if (nx0, nx1) != (o["x0"], o["x1"]):
                grown.append("%.2f-%.2f -> %.2f-%.2f" % (o["x0"], o["x1"], nx0, nx1))
            o.update(x0=nx0, x1=nx1)
        if grown:
            print("ground floor: openings run until the wall's colour: %s" % ", ".join(grown))
    # A16 (Diagonal 417: its shop entrance was read as two pieces, 4,26-5,21 and 5,24-7,19 m, split at the glass door's
    # frame): TWO OPENINGS THAT TOUCH ARE ONE. Ground floor accesses less than 0,15 m apart (no wall between them) are
    # joined; the result is arched only if both were
    new.sort(key=lambda o: o["x0"])
    joined = []
    for o in new:
        p_ = joined[-1] if joined else None
        # (0,25 m: a glass door's frame; real piers between ground-floor openings are 0,59 m or more on the buildings read)
        if p_ and p_["kind"] == o["kind"] == "ground floor access" and o["x0"] - p_["x1"] < 0.25:
            print("ground floor: %.2f-%.2f and %.2f-%.2f m touch: one opening" % (p_["x0"], p_["x1"], o["x0"], o["x1"]))
            p_.update(x1=max(p_["x1"], o["x1"]), head=max(p_["head"], o["head"]), sill=min(p_["sill"], o["sill"]),
                      arched=bool(p_["arched"] and o["arched"]))
        else:
            joined.append(o)
    new = joined
    # THE RHYTHM SHARES THE SHAPE (A08, Alvaro's rhythm): openings of one width (within 25 %) on the ground floor have one
    # shape; if one of them is clearly arched, so are the others. An arch is drawn as a half circle, at most 0,35 of the
    # opening's height.
    for o in new:
        if o["arched"]:
            for q in new:
                if q["kind"] == o["kind"] and abs((q["x1"] - q["x0"]) - (o["x1"] - o["x0"])) <= 0.25 * (o["x1"] - o["x0"]):
                    q["arched_by_rhythm"] = not q["arched"]
    for o in new:
        arch = o.pop("arched") or o.pop("arched_by_rhythm", False)
        o.pop("arched_by_rhythm", None)
        o["arch"] = bool(arch)
    # ONE RHYTHM, ONE SIZE (A09, Alvaro on Diagonal 413): accesses of one rhythm (width within 25 % of each other) share
    # one width and one head (their medians), each keeping its centre, as Bhavini's drawing had them
    acc = sorted([o for o in new if o["kind"] == "ground floor access"], key=lambda o: o["x1"] - o["x0"])
    sets = []
    for o in acc:
        if sets and (o["x1"] - o["x0"]) <= 1.25 * (sets[-1][0]["x1"] - sets[-1][0]["x0"]):
            sets[-1].append(o)
        else:
            sets.append([o])
    for st_ in sets:
        if len(st_) >= 2:
            w_ = float(np.median([o["x1"] - o["x0"] for o in st_]))
            h_ = float(np.median([o["head"] for o in st_]))
            for o in st_:
                c_ = (o["x0"] + o["x1"]) / 2
                o.update(x0=round(c_ - w_ / 2, 2), x1=round(c_ + w_ / 2, 2), head=round(h_, 2))
    for o in new:
        arch = o.pop("arch")
        o["arch_m"] = round(min((o["x1"] - o["x0"]) / 2, 0.35 * (o["head"] - o["sill"])), 2) if arch else 0.0
    if not new:
        return ops
    kept = [o for o in ops if o["floor"] == 0 and o.get("inferred") and not any(min(o["x1"], q["x1"]) - max(o["x0"], q["x0"]) > 0.3 for q in new)]
    for o in kept:
        if o["kind"] in ("door", "shopfront"):
            o["kind"] = "ground floor access"
    print("ground floor: %s" % ", ".join("%s %.2f-%.2f m%s" % (o["kind"], o["x0"], o["x1"], " (arched)" if o.get("arch_m") else "")
                                          for o in sorted(new + kept, key=lambda o: o["x0"])))
    return [o for o in ops if o["floor"] != 0] + new + kept


def measure_edges(f, gray, o):
    """A09: the real left and right edges of one opening on the straightened photo, without the decoration around it.
    Across the middle of the opening (from 30 % above its sill to 20 % under its head), the brightness of every column
    is compared with the opening's own middle (glass, shutter, shadow) and with the wall 0,35 m outside the detector's
    box; the opening runs, from its middle outwards, as far as the brightness stays on the opening's side of half way.
    Returns (x0, x1, certainty) in metres of the drawing, the certainty being the contrast between opening and wall
    (grey levels): under about 40 the measure is not to be trusted (a shutter the colour of the wall)."""
    sx, sz = f["px"]["m_per_px_x"], f["px"]["m_per_px_z"]
    off = (f.get("limits_m") or [0.0])[0]
    H_px, W_px = gray.shape
    x0, x1 = int((o["x0"] + off) / sx), int((o["x1"] + off) / sx)
    pad = int(0.35 / sx)
    z0, z1 = o["sill"] + 0.3 * (o["head"] - o["sill"]), o["head"] - 0.2 * (o["head"] - o["sill"])
    r0, r1 = max(0, int(H_px - z1 / sz)), min(H_px, int(H_px - z0 / sz))
    a, b = max(0, x0 - pad), min(W_px, x1 + pad)
    if r1 - r0 < 3 or b - a < 2 * pad + 4 or pad < 2:
        return None
    prof = np.median(gray[r0:r1, a:b], 0)
    c = (x0 + x1) // 2 - a
    inner = np.median(prof[max(0, c - (x1 - x0) // 6):c + (x1 - x0) // 6 + 1])
    wall = np.median(np.r_[prof[:pad // 2], prof[-(pad // 2):]])
    thr = (inner + wall) / 2
    inside = (prof < thr) if inner < wall else (prof > thr)
    L = R = c
    while L > 0 and inside[L - 1]:
        L -= 1
    while R < len(prof) - 1 and inside[R + 1]:
        R += 1
    return (a + L) * sx - off, (a + R + 1) * sx - off, float(abs(wall - inner))


def rebuild_from_surest(f, ops, axis):
    """A09 (Alvaro): ONCE ONE IS CERTAIN, REBUILD THE OTHERS. The detector's boxes take in decoration (Avila 91: balcony
    doors drawn 1,40 m wide, really about 0,90 m). Each opening's real edges are measured (measure_edges); the same
    element repeated (same kind, same column on every floor, and its mirror column across the axis) takes the width
    and the distance from the axis of its surest instance (the highest contrast, at least 40, at least 0,4 m wide).
    A group with no sure instance stays as it was."""
    img = cv2.imread(str(D / "facade_photo_m.jpg"), cv2.IMREAD_GRAYSCALE) if cv2 is not None else None
    if img is None:
        return ops
    gray = img.astype(float)
    cen = lambda o: (o["x0"] + o["x1"]) / 2
    up = [o for o in ops if o["floor"] > 0 and o["kind"] in ("window", "balcony door")]
    # groups: by kind and by distance from the axis (both sides together), or by column when there is no axis
    groups = []
    for o in sorted(up, key=lambda o: abs(cen(o) - axis) if axis is not None else cen(o)):
        key = abs(cen(o) - axis) if axis is not None else cen(o)
        w0 = o["x1"] - o["x0"]                                 # one element: same kind, place AND about the same box width
        g = next((g for g in groups if g["kind"] == o["kind"] and abs(g["key"] - key) < 0.4
                  and abs(w0 - g["w"]) <= 0.25 * g["w"]), None)
        if g:
            g["m"].append(o)
        else:
            groups.append({"kind": o["kind"], "key": key, "m": [o], "w": w0})
    for g in groups:
        best = {}                                            # the surest instance on each side of the axis
        sure = []
        for o in g["m"]:
            r = measure_edges(f, gray, o)
            box_w = o["x1"] - o["x0"]                         # taking decoration off only narrows an opening
            side = "one" if axis is None else ("right" if cen(o) >= axis else "left")
            if r and r[2] >= 40 and max(0.4, 0.5 * box_w) <= r[1] - r[0] <= box_w:
                sure.append((side, o, r))
        # A13 (Diagonal 415: floor 1's glass reflects the street; it measured 1,54 m where floors 2-7 agree on about
        # 2 m, and won on contrast): A MEASURE STOPPED SHORT IS NOT THE SUREST. measure_edges() runs from the opening's
        # middle outwards, so a reflection or a glazing bar inside the glass stops it early: with three or more sure
        # measures, one more than 20 % NARROWER than their median is left out; then the highest contrast, as before.
        # (A wider one stays: Avila 91's approved drawing is centred on one, 1,11 m against 0,91 m.)
        # A16 (Alvaro on Diagonal 417's narrow doors, 0,61 m against 0,85 m: "check sizes"): with only two sure
        # measures, the narrower is the one stopped short when it is under 80 % of the wider
        if len(sure) >= 2:
            mw = float(np.median([r[1] - r[0] for _, _, r in sure])) if len(sure) >= 3 else max(r[1] - r[0] for _, _, r in sure)
            for side, o, r in sure:
                if (r[1] - r[0]) < 0.80 * mw:
                    print("  stopped short: %s floor %d (%s) measured %.2f m wide, the others %.2f m (contrast %.0f)"
                          % (g["kind"], o["floor"], side, r[1] - r[0], mw, r[2]))
            sure = [s_ for s_ in sure if (s_[2][1] - s_[2][0]) >= 0.80 * mw]
        if g["kind"] == "balcony door":                      # A16: every sure door measure, for door_sizes()
            f.setdefault("door_measures", []).extend(round(r[1] - r[0], 2) for _, _, r in sure)
        # A14 (Alvaro: "the straightening deforms the photo; take the lower levels as reference, they are not so
        # deformed"): the surest is the LOWEST floor with a GOOD measure (contrast 60 or more, half again the bare 40);
        # on one floor, the highest contrast. With no good measure, the highest contrast as before (Font de Canyelles
        # 78: its floor 1 is behind trees, and its weakest measure, 42, put a balcony door half on the wall)
        lower = lambda b: (0, b[0]["floor"], -b[1][2]) if b[1][2] >= 60 else (1, 0, -b[1][2])
        if sure:
            print("  measures of %d %s(s): %s" % (len(g["m"]), g["kind"], ", ".join(
                "f%d%s %.2f m/%.0f" % (o["floor"], side[0].upper(), r[1] - r[0], r[2]) for side, o, r in sorted(sure, key=lambda s_: (s_[1]["floor"], s_[0])))))
        for side, o, r in sure:
            if side not in best or lower((o, r)) < lower(best[side]):
                best[side] = (o, r)
        if not best:
            continue
        o_, (m0, m1, cert) = min(best.values(), key=lower)
        w = m1 - m0
        if axis is not None and len(best) == 2:
            # A10: BOTH SIDES MEASURED. The pair's spacing and its middle come from the two measured centres (Avila 91: the
            # drawing's axis was 7 cm off the pair's real middle, and mirroring one side closed the wall between them).
            cl = sum(best["left"][1][:2]) / 2
            cr = sum(best["right"][1][:2]) / 2
            mid, d_ = (cl + cr) / 2, (cr - cl) / 2
            if abs(mid - axis) > 0.25:                       # the two sides do not make a pair about this axis
                mid, d_ = axis, abs((m0 + m1) / 2 - axis)
        elif axis is not None:
            mid, d_ = axis, abs((m0 + m1) / 2 - axis)
        else:
            mid, d_ = None, None
        for o in g["m"]:
            c = (mid + d_ if cen(o) >= axis else mid - d_) if axis is not None else (m0 + m1) / 2
            o.update(x0=round(c - w / 2, 2), x1=round(c + w / 2, 2))
        print("rebuilt from the surest: %d %s(s) %.2f m wide%s (contrast %.0f, floor %d%s)"
              % (len(g["m"]), g["kind"], w, (", %.2f m either side of %.2f m" % (d_, mid)) if d_ is not None else "", cert,
                 o_["floor"], "; both sides measured" if len(best) == 2 else ""))
    return ops


def one_height(f, ops):
    """A14 (Alvaro on Diagonal 415: "window heights are wrong, they have to be the same height"): ONE SILL AND ONE HEAD.
    On the upper floors, the openings of one kind (windows; balcony doors) whose heights are within 25 % of each other
    share one sill and one head above their floor line, taken from the LOWEST floor that has them (the least deformed by
    the straightening). Openings of clearly another height (a small window over a bench) keep theirs."""
    lines = f["floor_lines_m"]
    rel = lambda o: (o["sill"] - lines[o["floor"]], o["head"] - lines[o["floor"]])
    for kind in ("window", "balcony door"):
        groups = []
        for o in sorted([o for o in ops if o["kind"] == kind and o["floor"] >= 1], key=lambda o: rel(o)[1] - rel(o)[0]):
            h = rel(o)[1] - rel(o)[0]
            g = next((g for g in groups if abs(h - g["h"]) <= 0.25 * g["h"]), None)
            if g:
                g["m"].append(o)
            else:
                groups.append({"h": h, "m": [o]})
        for g in groups:
            if len(g["m"]) < 2:
                continue
            seen = [o for o in g["m"] if not o.get("inferred")] or g["m"]
            low = min(o["floor"] for o in seen)
            s_ = float(np.median([rel(o)[0] for o in seen if o["floor"] == low]))
            h_ = float(np.median([rel(o)[1] for o in seen if o["floor"] == low]))
            if kind == "balcony door":
                s_ = 0.0                                     # A16 (Alvaro): a balcony door touches the floor
            moved = 0
            for o in g["m"]:
                ns, nh = round(lines[o["floor"]] + s_, 2), round(lines[o["floor"]] + h_, 2)
                moved += (ns, nh) != (o["sill"], o["head"])
                o.update(sill=ns, head=nh)
            print("one height: %d %s(s), sill %.2f m and head %.2f m above their floor, from floor %d (%d changed)"
                  % (len(g["m"]), kind, s_, h_, low, moved))
    return ops


DOOR_MIN = 0.70          # A16 (Alvaro): a door is at least 80 cm wide; A17 (Alvaro on Diagonal 417: "maybe they are 70 cm";
#                          its centre door's glass measures 0,69 m): at least 70 cm


def doors_on_balconies(f, ops):
    """A17 (Alvaro on Diagonal 417: the doors "have to be centred with the balcony"; the attic's openings "are balcony
    doors, aligned with the ones on the other floors"): a balcony door stands in the MIDDLE of its balcony. The BALCONY
    moves onto the door, not the door onto the balcony: a balcony stands out ~0,6 m from the facade, so on a photo taken
    from one side it shows shifted sideways (Diagonal 417's left bay: 0,17 m), while the door lies on the facade plane the
    straightening corrects (moving doors put Font de Canyelles 78's right door half on the wall). Behind a continuous
    balcony (60 % of the front or more) each door stands in the column of the doors on the other floors."""
    W = f["facade_m"]
    doors = [o for o in ops if o["kind"] == "balcony door" and o["floor"] >= 1]
    cen = lambda o: (o["x0"] + o["x1"]) / 2
    moved = []
    for o in doors:
        bals = [b for b in ops if b["kind"] == "balcony" and b["floor"] == o["floor"] and min(o["x1"], b["x1"]) - max(o["x0"], b["x0"]) > 0.2]
        own = [b for b in bals if b["x1"] - b["x0"] < 0.6 * W]
        # a balcony centres its door only when it has ONE door (Diagonal 413: one balcony along two doors on floor 4)
        own = [b for b in own if sum(1 for q in doors if q["floor"] == o["floor"] and min(q["x1"], b["x1"]) - max(q["x0"], b["x0"]) > 0.2) == 1]
        if own:
            b = max(own, key=lambda b: min(o["x1"], b["x1"]) - max(o["x0"], b["x0"]))
            bw = b["x1"] - b["x0"]
            if abs(cen(b) - cen(o)) > 0.005:
                moved.append(round(cen(o) - cen(b), 2))
            b.update(x0=round(cen(o) - bw / 2, 2), x1=round(cen(o) + bw / 2, 2))   # the balcony under its door
            continue
        elif bals:                                           # a continuous balcony: the column of the doors below and above
            col = [cen(q) for q in doors if q["floor"] != o["floor"] and abs(cen(q) - cen(o)) < 0.9
                   and not any(b["x1"] - b["x0"] >= 0.6 * W for b in ops if b["kind"] == "balcony" and b["floor"] == q["floor"])]
            if not col:
                continue
            c = float(np.median(col))
        else:
            continue
        w = o["x1"] - o["x0"]
        if abs(c - cen(o)) > 0.005:
            moved.append(round(c - cen(o), 2))
        o.update(x0=round(c - w / 2, 2), x1=round(c + w / 2, 2))
    if moved:
        print("doors on their balconies: %d balcony(ies) centred under their door, or door(s) in their column (%.2f m at most)"
              % (len(moved), max(abs(m_) for m_ in moved)))
    return ops


def corrections(ref=None):
    """A17: facts a person checked on the photo for one building, used by the drawing (3_facade/input/corrections/<ref>.json,
    each with its source). Diagonal 417: its balcony doors are 0,70 m wide (Alvaro; the centre door's glass on floor 3
    measures 0,69 m), which the photo is too small to measure door by door (37 px per metre)."""
    p = INPUT / "corrections" / f"{ref or REF}.json"
    return json.load(open(p, encoding="utf-8")) if p.exists() else {}


def door_sizes(f, ops):
    """A16 (Alvaro on Diagonal 417: "the middle ones are balcony doors of the same size as the right and left ones";
    "as a door it should be at least 80 cm"): ONE SIZE FOR THE BALCONY DOORS. On the upper floors, balcony doors whose
    widths are within 35 % of each other are one door, each keeping its centre, at least 0,80 m wide. Its width is the
    median of the doors' own measures on the photo (rebuild_from_surest) when there are three or more: the boxes take in
    the stone surround (Diagonal 417: 1,31 m boxes, 0,97-1,20 m doors). Doors of clearly another size stay apart (Diagonal
    413: 0,92 m in the middle, 1,29 m at the sides). And every balcony door has ONE HEIGHT (the median), on the floor;
    windows that the A08 rule gave the doors' head follow it (Diagonal 417's floor-1 doors were read 1,91 m tall)."""
    lines = f["floor_lines_m"]
    doors_all = [o for o in ops if o["kind"] == "balcony door" and o["floor"] >= 1]
    if len(doors_all) >= 2:
        old = (f.get("windows_rule") or {}).get("head_m")
        H = float(np.median([o["head"] - lines[o["floor"]] for o in doors_all]))
        for o in doors_all:
            o.update(sill=round(lines[o["floor"]], 2), head=round(lines[o["floor"]] + H, 2))
        if old is not None and abs(old - H) > 0.01:
            mixed = {o["floor"] for o in doors_all}
            for o in ops:
                if o["kind"] == "window" and o["floor"] in mixed and abs(o["head"] - lines[o["floor"]] - old) < 0.05:
                    o["head"] = round(lines[o["floor"]] + H, 2)
            f["windows_rule"]["head_m"] = round(H, 2)
        print("door sizes: %d balcony door(s) one height, %.2f m, on the floor" % (len(doors_all), H))
    measures = f.get("door_measures") or []
    doors = sorted([o for o in ops if o["kind"] == "balcony door" and o["floor"] >= 1], key=lambda o: o["x1"] - o["x0"])
    groups = []
    for o in doors:
        w = o["x1"] - o["x0"]
        g = next((g for g in groups if w <= 1.35 * g["w0"]), None)
        if g:
            g["m"].append(o)
        else:
            groups.append({"w0": w, "m": [o]})
    corr = corrections().get("balcony_door_width_m")     # A17: a width a person checked on the photo wins
    if corr:
        print("door sizes: balcony doors %.2f m wide, checked by a person (%s)" % (corr["value"], corr["source"]))
    for g in groups:
        boxes = [o["x1"] - o["x0"] for o in g["m"]]
        own = [m_ for m_ in measures if min(boxes) / 1.35 <= m_ <= max(boxes) * 1.05]   # this group's own measures
        w = corr["value"] if corr else max(DOOR_MIN, float(np.median(own if len(own) >= 3 else boxes)))
        moved = 0
        for o in g["m"]:
            c = (o["x0"] + o["x1"]) / 2
            new = (round(c - w / 2, 2), round(c + w / 2, 2))
            moved += new != (o["x0"], o["x1"])
            o.update(x0=new[0], x1=new[1])
        print("door sizes: %d balcony door(s) one width, %.2f m (at least %.2f m; %d changed)" % (len(g["m"]), w, DOOR_MIN, moved))
    return ops


def keep_proportions(f, ops, axis):
    """A20 (Alvaro on Diagonal 417: "the proportions of the window and balcony door should have stayed the same, as it is
    what we got right from the picture; balconies should be more separated but their proportions remain the same; respect
    the facade's pattern and rhythm; the balcony doors are symmetrical about the mirror line"): A SQUEEZED PHOTO. When the
    scale across (Catastro width over the photo's width) and the scale up (LiDAR) differ by more than 15 % (Diagonal 417's
    very wide-angle photo: 0,64; a small gap, like Diagonal 415's 6 %, comes from elsewhere), every opening and balcony
    keeps the size the photo shows at the scale up (its own proportions), and stays centred where it is across the
    Catastro width: the extra width goes to the wall between the bays, and the mirror pairs stay mirrored about the axis.
    A continuous balcony (60 % of the front or more) keeps its extent along the front."""
    sx, sz = f["px"]["m_per_px_x"], f["px"]["m_per_px_z"]
    k = sz / sx
    if abs(k - 1) <= 0.15 or (f.get("edges_from") or "").startswith("ASSUMED"):
        return ops, axis
    W = f["facade_m"]
    n = 0
    cen = lambda q: (q["x0"] + q["x1"]) / 2
    for o in ops:
        # A21 (Alvaro: "balconies should be wider as per the photo"; the ground floor access "much wider"): balconies and
        # ground-floor openings fill their bays, so they spread with the Catastro width like the spacing; only the doors
        # and windows keep the photo's proportions
        if o["kind"] == "balcony" or o["floor"] == 0:
            continue
        c, w = cen(o), (o["x1"] - o["x0"]) * k
        # the centre of the rhythm: an opening within 0,5 m of the mirror line with no mirrored partner on its floor
        # stands on the line (Diagonal 417's centre column was 0,16-0,21 m off, the squeeze is not even across)
        if axis is not None and abs(c - axis) < 0.5 and not any(
                q is not o and q["floor"] == o["floor"] and q["kind"] == o["kind"] and abs(2 * axis - c - cen(q)) < 0.5
                and abs(cen(q) - axis) >= 0.5 for q in ops):
            c = axis
        o.update(x0=round(c - w / 2, 2), x1=round(c + w / 2, 2))
        n += 1
    if f.get("door_measures"):
        f["door_measures"] = [round(m_ * k, 2) for m_ in f["door_measures"]]
    print("a squeezed photo (scale up / across = %.2f): %d openings and balconies keep the photo's proportions, centred "
          "where they stand across the Catastro width" % (k, n))
    # a squeezed photo is not squeezed evenly, so its mirror line drifts: within 5 % of the front's middle, the mirror
    # line IS the middle (Diagonal 417: 6,00 m on a 12,66 m front; the Catastro's projecting bay is centred at 6,36 m)
    if axis is not None and abs(axis - W / 2) <= 0.05 * W:
        d = W / 2 - axis
        for o in ops:
            if o["kind"] == "balcony" and o["x1"] - o["x0"] >= 0.6 * W:
                continue
            o.update(x0=round(o["x0"] + d, 2), x1=round(o["x1"] + d, 2))
        print("  the mirror line moves %.2f m onto the front's middle (%.2f m)" % (d, W / 2))
        axis = W / 2
    # mirrored pairs share ONE size: two openings (or balconies) of one kind on one floor, mirrored about the line within
    # 0,5 m, take the mean of their widths, each about its own centre (Diagonal 417's balconies: 2,02 and 2,26 m)
    if axis is not None:
        done = set()
        for o in ops:
            if id(o) in done or cen(o) >= axis - 0.25 or (o["kind"] == "balcony" and o["x1"] - o["x0"] >= 0.6 * W):
                continue
            mate = [q for q in ops if q["floor"] == o["floor"] and q["kind"] == o["kind"] and cen(q) > axis + 0.25
                    and abs(2 * axis - cen(o) - cen(q)) < 0.5 and id(q) not in done]
            if mate:
                q = mate[0]
                w = ((o["x1"] - o["x0"]) + (q["x1"] - q["x0"])) / 2
                for z in (o, q):
                    cz = cen(z)
                    z.update(x0=round(cz - w / 2, 2), x1=round(cz + w / 2, 2))
                done.update({id(o), id(q)})
    return ops, axis


def to_3d_model(f, ops, axis):
    """A14 (Alvaro: "the building's height and width should match NOMAD's 3D model, as it is where we will place the
    windows"): THE DRAWING ON THE 3D MODEL. The app's 3D city raises every Catastro part to 5 m + 3 m per upper floor
    (Bhavini's app, buildTile: h = 5 + 3 * (floors - 1)) on the Catastro footprint: the model gives the facade's overall
    HEIGHT and WIDTH, nothing more. A15 (Alvaro: "only take the height and width from our 3D map"; the 5 m + 3 m floor
    grid of A14 broke the proportions: Font de Canyelles 78's 2,6 m ground floor became 5 m): the floors inside stay as
    measured on the photo (A01-A10 method), and every height is scaled by one factor, the model's height over the
    measured facade height, so the ground floor, the upper floors and the cornice keep their measured proportions.
    Across, the drawing is already at the Catastro width; where it was cut to the building's limits on the photo (A06),
    it goes back to its place on the Catastro front, unstretched, and the limits are marked. Returns the facade record,
    the openings and the axis in the model's metres."""
    L, n = f["floor_lines_m"], len(f["floor_lines_m"])
    top3 = 5.0 + 3.0 * (n - 1)
    kz = top3 / f["height_m"]                                 # one factor for every height
    L3 = [round(z * kz, 2) for z in L]

    def z3(z):
        return round(z * kz, 2)
    dx = (f.get("limits_m") or [0.0])[0] if f.get("catastro_front_m") else 0.0
    W3 = f.get("catastro_front_m") or f["front_m"]
    ops3 = []
    for o in ops:
        q = dict(o, x0=round(max(0.0, o["x0"] + dx), 2), x1=round(min(W3, o["x1"] + dx), 2), sill=z3(o["sill"]), head=z3(o["head"]))
        if q.get("arch_m"):
            q["arch_m"] = round(min(q["arch_m"], (q["x1"] - q["x0"]) / 2, 0.35 * (q["head"] - q["sill"])), 2)
        if o["kind"] == "balcony" and o["floor"] >= 1:
            # A24c (Alvaro): a railing is a real size, not scaled with the floors: on the model too a balcony stands on
            # its floor line and its railing is 0,90-1,00 m (scaled by 0,86, Diagonal 411's 1,00 m became 0,86 m)
            q.update(sill=L3[o["floor"]], head=round(L3[o["floor"]] + min(BALCONY_RAIL[1], max(BALCONY_RAIL[0], o["head"] - o["sill"])), 2))
        ops3.append(q)
    f3 = dict(f, facade_m=round(W3, 2), height_m=top3, floor_lines_m=L3,
              hidden=[dict(h, m=[h["m"][0] + dx, z3(h["m"][1]), h["m"][2] + dx, z3(h["m"][3])]) for h in f.get("hidden") or []],
              street=dict(f["street"], x_ref=round(f["street"]["x_ref"] + dx, 2), k=round(f["street"]["k"] * kz, 4)) if f.get("street") else None,
              axis=round(axis + dx, 2) if axis is not None else None,
              model3d={"rule": "NOMAD 3D model's height (5 m + 3 m per upper floor) and width (Catastro footprint); "
                               "floors as measured on the photo, every height scaled by one factor",
                       "height_m": top3, "width_m": round(W3, 2), "lidar_top_m": f["height_m"], "height_factor": round(kz, 4),
                       "measured_floor_lines_m": L, "limits_m": f.get("limits_m")})
    f3.pop("catastro_front_m", None)
    print("NOMAD 3D model: %.2f m wide (Catastro), %.1f m high (LiDAR %.1f m: heights x %.3f); floor lines %s%s"
          % (W3, top3, f["height_m"], kz, L3, "; drawing placed back on the Catastro front at %.2f m" % dx if dx else ""))
    return f3, ops3, f3["axis"]


def mirror_marked(f, ops, axis):
    """A29 (Alvaro on Pujades 123, its right end outside the photo: "I've drawn what is on the mirror line and to the left;
    on the right it should be the same"): WHEN A PERSON DREW THE MIRROR LINE, every element they marked on one side of
    it (more than 0,5 m off) has its mirror image on the other side, unless something of its kind is already there;
    the image is the same element (same size, same floor), marked as the mirror of a marked one."""
    if axis is None or not corrections().get("mirror_px"):
        return ops
    W = f["facade_m"]
    cen = lambda o: (o["x0"] + o["x1"]) / 2
    added = []
    for o in [o for o in ops if o.get("by") == "person" and abs(cen(o) - axis) > 0.5]:
        m0, m1 = round(2 * axis - o["x1"], 2), round(2 * axis - o["x0"], 2)
        if m1 <= 0 or m0 >= W:
            continue
        if any(q is not o and q["floor"] == o["floor"] and q["kind"] == o["kind"] and min(m1, q["x1"]) - max(m0, q["x0"]) > 0.5 * (m1 - m0)
               for q in ops + added):
            continue
        added.append(dict(o, x0=max(0.0, m0), x1=min(W, m1), by="mirror of a marked element (A29)"))
    print("mirror line %.2f m: %d marked elements mirrored to the other side: %s"
          % (axis, len(added), [(o["floor"], o["kind"], o["x0"], o["x1"]) for o in added]))
    return ops + added


def to_mirror_line(f, ops, axis):
    """A27 (Alvaro on Pujades 123: "use the Catastro's dimensions, then find the mirror line and adjust to that"): when
    one edge is sure and the other comes from the Catastro width (corrections "one_edge"), the facade's mirror line is
    the middle of the Catastro front. The openings seen are symmetric about their own axis (Pujades 123: the centre
    window, 4,3 m from the sure left edge, not 4,72 m), so every opening's distance from the sure edge is stretched by
    one factor that puts that axis on the middle; each keeps its size (the extra width goes to the wall between the
    bays, as A20 did for a squeezed photo)."""
    if axis is None or "Catastro width away" not in (f.get("edges_from") or ""):
        return ops, axis
    W = f["facade_m"]
    right_sure = "the right edge where the facade's colour changes" in f["edges_from"]   # the side the check names
    k = (W / 2) / (W - axis) if right_sure else (W / 2) / axis
    if abs(k - 1) < 0.01:
        return ops, axis
    for o in ops:
        c, w = (o["x0"] + o["x1"]) / 2, o["x1"] - o["x0"]
        c2 = W - (W - c) * k if right_sure else c * k
        o.update(x0=round(max(0.0, c2 - w / 2), 2), x1=round(min(W, c2 + w / 2), 2))
    print("mirror line: the middle of the Catastro front, %.2f m; the openings seen were symmetric about %.2f m, so their "
          "distances from the sure %s edge are stretched by %.3f, sizes kept" % (W / 2, axis, "right" if right_sure else "left", k))
    return ops, W / 2


def mirror_outside(f, ops, axis):
    """A27 (Alvaro on Pujades 123: "the upper floors are completed by their mirror symmetry"): an upper-floor opening
    whose mirror place, across the axis, lies OUTSIDE THE PHOTO (the straightening mask) and has nothing of its kind gets
    its mirror image there, marked inferred. Only outside the photo: a place behind a tree is not filled here (A05's
    complete() did both; Font de Canyelles 78 is drawn from its own rules). A photo that shows the whole front gains
    nothing."""
    if axis is None:
        return ops
    mask = cv2.imread(str(D / "straight_mask.png"), cv2.IMREAD_GRAYSCALE)
    px = f["px"]
    if mask is None or "y0c" not in px:
        return ops

    def outside(x, z):
        col = int(px["left"] + x / px["m_per_px_x"])
        row = int(px["y0c"] + px["base"] - (z - street_at(f, x)) / px["m_per_px_z"])
        return not (0 <= row < mask.shape[0] and 0 <= col < mask.shape[1]) or mask[row, col] == 0
    W, added = f["facade_m"], []
    for o in [o for o in ops if o["floor"] >= 1 and not o.get("inferred")]:
        m0, m1 = round(2 * axis - o["x1"], 2), round(2 * axis - o["x0"], 2)
        if m0 < 0 or m1 > W + 0.05:
            continue
        if any(q["floor"] == o["floor"] and q["kind"] == o["kind"] and min(m1, q["x1"]) - max(m0, q["x0"]) > 0.5 * (m1 - m0) for q in ops + added):
            continue
        if outside((m0 + m1) / 2, (o["sill"] + o["head"]) / 2):
            added.append(dict(o, x0=m0, x1=min(m1, W), inferred=True, by="mirror of a seen opening; its place is outside the photo (A27)"))
    if added:
        print("outside the photo: %d upper-floor openings drawn as the mirror of those seen (axis %.2f m): %s"
              % (len(added), axis, [(o["floor"], o["kind"], o["x0"], o["x1"]) for o in added]))
    return ops + added


def as_marked(f, ops, axis):
    """A24 (Alvaro's boxes on Diagonal 411): THE FLOORS A PERSON MARKED ARE DRAWN AS MARKED. The rules before this one
    repair the detector's boxes (decoration taken in, doors too narrow, heights that differ floor to floor); a person's
    boxes need none of that, so on a marked floor the drawing goes back to the boxes (from the inventory), keeping only
    Alvaro's own rules: an opening over a balcony is its balcony door and touches the floor (A16); openings of one kind
    on one floor whose heights differ by under 15 % (the pen's jitter) share one sill and one head (A14); mirrored pairs
    about the axis share one width, each about its own centre (A20). The other floors keep what the rules drew."""
    p = D / "inventory.json"
    inv = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    marked = {k for t in inv.get("types", []) if t.get("by") == "person" for k in t["floors"]}
    if any(g.get("by") == "person" for g in inv.get("ground", [])):
        marked.add(0)                                        # A29: the ground floor a person drew
    if not marked:
        return ops
    mine = [o for o in from_inventory(f, inv)[0] if o["floor"] in marked]
    for o in mine:
        if o["floor"] == 0:
            o.update(kind="ground floor access", by="person")
    lines = f["floor_lines_m"]
    cen = lambda o: (o["x0"] + o["x1"]) / 2
    for k in marked:
        for kind in ("window", "balcony door"):
            groups = []
            for o in sorted([o for o in mine if o["floor"] == k and o["kind"] == kind], key=lambda o: o["head"] - o["sill"]):
                g = next((g for g in groups if abs((o["head"] - o["sill"]) - g["h"]) <= 0.15 * g["h"]), None)
                (g["m"].append(o) if g else groups.append({"h": o["head"] - o["sill"], "m": [o]}))
            for g in groups:
                s_ = lines[k] if kind == "balcony door" else round(float(np.median([o["sill"] for o in g["m"]])), 2)
                h_ = round(float(np.median([o["head"] for o in g["m"]])), 2)
                for o in g["m"]:
                    o.update(sill=round(s_, 2), head=h_)
    if axis is not None:
        # A24b (Alvaro: "the balcony doors on the left and right of the mirror line should be the same size, only the
        # central windows have different sizes; the balcony doors have to be centred with the balcony; check the distance
        # between the balconies"): THE SIDE DOORS ARE ONE DOOR. Every balcony door standing off the mirror line on a
        # marked floor takes one width and one height (the medians of all of them; sill on the floor) and stands in one
        # pair of mirrored columns (the median distance from the line). An opening on the line (within 0,5 m) keeps its
        # own size and stands on it.
        side = [o for o in mine if o["kind"] == "balcony door" and abs(cen(o) - axis) >= 0.5]
        if len(side) >= 2:
            w = float(np.median([o["x1"] - o["x0"] for o in side]))
            h = float(np.median([o["head"] - o["sill"] for o in side]))
            d = float(np.median([abs(cen(o) - axis) for o in side]))
            for o in side:
                c = axis + d if cen(o) > axis else axis - d
                o.update(x0=round(c - w / 2, 2), x1=round(c + w / 2, 2), sill=round(lines[o["floor"]], 2), head=round(lines[o["floor"]] + h, 2))
            print("side balcony doors: %d, one size %.2f x %.2f m, %.2f m either side of the mirror line (%.2f m)" % (len(side), w, h, d, axis))
        for o in mine:
            if o["kind"] != "balcony" and abs(cen(o) - axis) < 0.5:
                w_ = o["x1"] - o["x0"]
                o.update(x0=round(axis - w_ / 2, 2), x1=round(axis + w_ / 2, 2))
        # A29 (Alvaro: "the size of the same windows and balconies should be the same"): openings of one kind ON the
        # mirror line, on the upper floors, whose widths are within 25 % of each other, share one size (the medians),
        # each on its own floor (sill above it as measured)
        for kind in ("window", "balcony door"):
            on = sorted([o for o in mine if o["floor"] >= 1 and o["kind"] == kind and abs(cen(o) - axis) < 0.5], key=lambda o: o["x1"] - o["x0"])
            groups = []
            for o in on:
                g = next((g for g in groups if (o["x1"] - o["x0"]) <= 1.25 * (g[0]["x1"] - g[0]["x0"])), None)
                (g.append(o) if g else groups.append([o]))
            for g in [g for g in groups if len(g) >= 2]:
                w_ = float(np.median([o["x1"] - o["x0"] for o in g]))
                s_ = float(np.median([o["sill"] - lines[o["floor"]] for o in g]))
                h_ = float(np.median([o["head"] - o["sill"] for o in g]))
                for o in g:
                    z = lines[o["floor"]] + (0.0 if kind == "balcony door" else s_)
                    o.update(x0=round(axis - w_ / 2, 2), x1=round(axis + w_ / 2, 2), sill=round(z, 2), head=round(z + h_, 2))
                print("on the mirror line: %d %s(s), one size %.2f x %.2f m" % (len(g), kind, w_, h_))
        # each balcony under its door (A17); the side balconies (off the line, not continuous) share one width on every
        # marked floor, as their doors do, so the distance between the balconies is the same pattern floor by floor
        mine = doors_on_balconies(f, mine)
        W = f["facade_m"]
        sb = [b for b in mine if b["kind"] == "balcony" and b["x1"] - b["x0"] < 0.6 * W and abs(cen(b) - axis) >= 0.5]
        if len(sb) >= 2:
            bw0 = float(np.median([b["x1"] - b["x0"] for b in sb]))
            for b in sb:
                cb = cen(b)
                b.update(x0=round(cb - bw0 / 2, 2), x1=round(cb + bw0 / 2, 2))
            print("side balconies: %d, one width %.2f m" % (len(sb), bw0))
        for k in marked:
            bals = [b for b in mine if b["floor"] == k and b["kind"] == "balcony" and b["x1"] - b["x0"] < 0.6 * W]
            for b in bals:
                if abs(cen(b) - axis) < 0.5:
                    bw = b["x1"] - b["x0"]
                    b.update(x0=round(axis - bw / 2, 2), x1=round(axis + bw / 2, 2))
            left_ = [b for b in bals if cen(b) < axis - 0.5]
            right_ = [b for b in bals if cen(b) > axis + 0.5]
            if len(left_) == 1 and len(right_) == 1:
                bw = ((left_[0]["x1"] - left_[0]["x0"]) + (right_[0]["x1"] - right_[0]["x0"])) / 2
                for b in left_ + right_:
                    cb = cen(b)
                    b.update(x0=round(cb - bw / 2, 2), x1=round(cb + bw / 2, 2))
            row = sorted(bals, key=lambda b: b["x0"])
            if len(row) >= 2:
                gaps = [round(b["x0"] - a["x1"], 2) for a, b in zip(row, row[1:])]
                print("  floor %d: balconies %s m wide, %s m apart%s" % (k, [round(b["x1"] - b["x0"], 2) for b in row], gaps,
                                                                      "  ! they overlap" if min(gaps) < 0 else ""))
    # A24c (Alvaro, as on Diagonal 417: "balconies should all start from the floor level and be between 90 and 100 cm"):
    # a balcony stands on its floor line and its railing is 0,90-1,00 m high (the drawn height, kept within that; a box
    # drawn round the whole balcony, brackets included, is taller)
    for b in [b for b in mine if b["kind"] == "balcony"]:
        z = lines[b["floor"]]
        b.update(sill=round(z, 2), head=round(z + min(BALCONY_RAIL[1], max(BALCONY_RAIL[0], b["head"] - b["sill"])), 2))
    print("floors %s drawn as a person marked them (%d openings and balconies; balconies on the floor, railing %.2f-%.2f m)"
          % (sorted(marked), len(mine), *BALCONY_RAIL))
    return [o for o in ops if o["floor"] not in marked] + mine


BALCONY_RAIL = (0.90, 1.00)     # A24c (Alvaro): a balcony's railing, from its floor line


def draw():
    f = floors_uniform(json.load(open(D / "facade.json", encoding="utf-8")))
    if (D / "inventory.json").exists():                    # analysed first (step 3b): draw from the inventory
        ops, axis = from_inventory(f, json.load(open(D / "inventory.json", encoding="utf-8")))
        print("drawn from the inventory (step 3b)")
    else:
        ops, axis = symmetry(f, tidy(f))
    chk_m = corrections().get("mirror_px")                  # A29: the mirror line a person drew is the axis
    if chk_m:
        axis = round((chk_m["value"] - f["px"]["left"]) * f["px"]["m_per_px_x"], 2)
        print("mirror line drawn by a person: %.2f m from the left edge (%s)" % (axis, chk_m["source"]))
    # A05: the grid steps in only when the drawing found no symmetry (axis None) and part of the facade is not seen;
    # a facade drawn well already (Diagonal 413, Sortidor 4) keeps its drawing
    g = grid(f, ops) if axis is None and "--no-grid" not in sys.argv else None
    if g:
        ops, axis = g
        if (f.get("edges_from") or "").startswith("ASSUMED"):
            ops, axis = to_limits(f, ops, axis)
    if axis is not None and "--no-a08" not in sys.argv:
        ops = axis_windows(f, ops, axis)                    # A08: windows by the axis (Alvaro on Avila 91)
    if "--no-a08" not in sys.argv:
        ops = ground_floor(f, ops)                          # A08: ground floor accesses and windows, size and shape
    if "--no-a09" not in sys.argv:
        ops = rebuild_from_surest(f, ops, axis)             # A09: real edges; repeats from the surest instance
    ops, axis = keep_proportions(f, ops, axis)              # A20: a squeezed photo keeps its elements' proportions
    ops = door_sizes(f, ops)                                # A16-A17: one size for the balcony doors (their glass), at least 0,70 m
    ops = doors_on_balconies(f, ops)                        # A17: each door in the middle of its balcony, or in its column
    ops = one_height(f, ops)                                # A14: one sill and one head per kind, from the lowest floor
    ops = as_marked(f, ops, axis)                           # A24: the floors a person marked, as marked
    ops = mirror_marked(f, ops, axis)                       # A29: one side marked, the other the same
    ops, axis = to_mirror_line(f, ops, axis)                # A27: one sure edge + the Catastro width: the mirror line
    ops = mirror_outside(f, ops, axis)                      # A27: the upper floors completed outside the photo
    # A24b (Alvaro on Diagonal 411: "there is a window on the ground floor on the left that doesn't exist, there are only
    # two ground floor accesses"): what a person checked is on the ground floor (corrections "ground_floor": {kind:
    # count}); openings of other kinds there are left out, and a kind with more openings than checked keeps the widest
    chk_g = corrections().get("ground_floor")
    if chk_g:
        lines = f["floor_lines_m"]
        # the detector may cut one arch in two (Diagonal 411: its left arch read as a window 0,70-3,03 m and an access
        # 3,26-4,24 m): with more openings than checked, the two closest are one opening, until the count is reached
        g0 = sorted([dict(o) for o in ops if o["floor"] == 0], key=lambda o: o["x0"])
        before = [(o["kind"], o["x0"], o["x1"]) for o in g0]
        total = sum(chk_g["value"].values())
        while len(g0) > total:
            i = min(range(len(g0) - 1), key=lambda i: g0[i + 1]["x0"] - g0[i]["x1"])
            a, b = g0[i], g0.pop(i + 1)
            a.update(x0=min(a["x0"], b["x0"]), x1=max(a["x1"], b["x1"]), head=max(a["head"], b["head"]), sill=min(a["sill"], b["sill"]))
        if len(chk_g["value"]) == 1:                         # one kind checked: every opening left is of that kind
            for o in g0:
                o["kind"] = next(iter(chk_g["value"]))
        # A24c (Alvaro: "the ground floor access on the left has the wrong size"): the detector's box takes in the stone
        # surround and the band above. Each access is measured on the facade photo: its sides are the sharpest change from
        # wall to dark (left) and dark to wall (right) across the ground band (0,3-2,5 m), within 0,5 m of its box; its top
        # is where its middle turns back to the wall's brightness (Diagonal 411's arches: about 3,4 m, the boxes 4,2 m).
        # The inside's brightness alone is no test: a shop window holds bright goods.
        img_g = cv2.imread(str(D / "facade_photo_m.jpg"))
        if img_g is not None:
            Lg = cv2.cvtColor(img_g, cv2.COLOR_BGR2LAB)[..., 0].astype(float)
            sxp, szp, hp = f["px"]["m_per_px_x"], f["px"]["m_per_px_z"], Lg.shape[0]
            prof = np.convolve(Lg[int(hp - 2.5 / szp):int(hp - 0.3 / szp)].mean(0), np.ones(3) / 3, "same")
            kk = max(1, int(round(0.1 / sxp)))                  # the change across 0,2 m (an edge spreads over px)
            step = np.zeros(len(prof))
            step[kk:-kk] = prof[2 * kk:] - prof[:-2 * kk]
            out_ = np.ones(len(prof), bool)
            for o in g0:
                out_[max(0, int(o["x0"] / sxp)):int(o["x1"] / sxp)] = False
            wall_g = float(np.median(prof[out_])) if out_.any() else float(np.median(prof))
            for o in g0:
                c = int((o["x0"] + o["x1"]) / 2 / sxp)
                a0, a1 = max(1, int((o["x0"] - 0.5) / sxp)), min(len(prof) - 1, int((o["x1"] + 0.5) / sxp))
                if not (a0 < c < a1):
                    continue
                l_ = a0 + int(np.argmin(step[a0:c]))
                r_ = c + int(np.argmax(step[c:a1]))
                if -step[l_] < 30 or step[r_] < 30:
                    continue
                m0, m1 = l_ + (r_ - l_) // 3, r_ - (r_ - l_) // 3
                inside = float(np.median(Lg[int(hp - 2.5 / szp):int(hp - 1.5 / szp), m0:m1]))
                head, run = None, 0
                for z in np.arange(2.0, lines[1], szp):
                    row = float(Lg[int(hp - z / szp), m0:m1].mean())
                    run = run + 1 if row > (inside + wall_g) / 2 else 0
                    if run >= 3:
                        head = z - 2 * szp
                        break
                old = (o["x0"], o["x1"], o["head"])
                o.update(x0=round(l_ * sxp, 2), x1=round(r_ * sxp, 2))
                if head:
                    o["head"] = round(min(head, lines[1] - 0.3), 2)
                print("  ground floor %s measured on the photo: %.2f-%.2f m, top %.2f m (box %.2f-%.2f m, top %.2f m)"
                      % (o["kind"], o["x0"], o["x1"], o["head"], *old))
        # two openings either side of the mirror line: one width, one distance from it (A20's mirrored pairs)
        if axis is not None and len(g0) == 2 and (g0[0]["x0"] + g0[0]["x1"]) / 2 < axis < (g0[1]["x0"] + g0[1]["x1"]) / 2:
            w_ = float(np.mean([o["x1"] - o["x0"] for o in g0]))
            d_ = float(np.mean([abs((o["x0"] + o["x1"]) / 2 - axis) for o in g0]))
            # and one height: the lower (Diagonal 411: the carving over the left arch reads dark, 4,00 m against 3,43 m)
            h_ = min(o["head"] for o in g0)
            for o, sgn in zip(g0, (-1, 1)):
                o.update(x0=round(axis + sgn * d_ - w_ / 2, 2), x1=round(axis + sgn * d_ + w_ / 2, 2), head=h_)
        ops = [o for o in ops if o["floor"] != 0] + g0
        print("ground floor checked by a person (%s): %s; read %s -> drawn %s" % (chk_g["source"], chk_g["value"], before,
                                                                                [(o["kind"], o["x0"], o["x1"]) for o in g0]))
    count = {}
    for o in ops:
        count.setdefault(str(o["floor"]), {}).setdefault(o["kind"], 0)
        count[str(o["floor"])][o["kind"]] += 1
    f["axis"] = round(float(axis), 2) if axis is not None else None
    # A14: the drawing on NOMAD's 3D model is what the app gets (and the elevation shows); the drawing as measured on the
    # photo is kept beside it, for the overlay on the photo, the score and the notebook
    f3, ops3, axis3 = to_3d_model(f, ops, axis)
    measured = {k: f.get(k) for k in ("facade_m", "height_m", "floor_lines_m", "hidden", "axis", "street", "limits_m")} | {"openings": ops}
    json.dump({k: f3[k] for k in ("ref", "address", "facade_m", "height_m", "floors", "floor_lines_m", "front", "px", "source", "hidden", "axis")}
              | {"street": f3.get("street"), "model3d": f3["model3d"]} | {"per_floor": count, "openings": ops3, "measured": measured},
              open(D / "openings.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    elevation(f3, ops3)
    print(json.dumps(count))
    export()                                                # the app, its 3D and the plans follow every new drawing


# ======================================================================================================================
# STEP 5  EXPORT every facade read so far for the app: 3_facade/output/facades.json (local). Only what NOMAD made (sizes, floor
#   heights, openings); never the photo. Private use only (Catastro Sede legal notice): never in a shared or published copy.
# ======================================================================================================================

def left_right(ref, front):
    """The facade line's two ends in UTM, ordered left to right as seen from the street (the drawing's x runs that way)."""
    a, c = front
    b = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))[ref]
    area = lambda r: abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:]))) / 2
    ring = max((poly[0] for poly in b["foot"]), key=area)
    cx, cy = np.mean([p[0] for p in ring]), np.mean([p[1] for p in ring])
    L = math.dist(a, c); ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
    nx, ny = -uy, ux                                             # normal to the street (away from the building)
    if (cx - (a[0] + c[0]) / 2) * nx + (cy - (a[1] + c[1]) / 2) * ny > 0:
        nx, ny = -nx, -ny
    rx, ry = -ny, nx                                             # the viewer looks along -n; their right hand points this way
    return [list(a), list(c)] if a[0] * rx + a[1] * ry < c[0] * rx + c[1] * ry else [list(c), list(a)]


APPROVED = FACADES / "approved.json"     # {ref: date}: ONLY these go to the app, its 3D and the plans


def approved():
    return json.load(open(APPROVED, encoding="utf-8")) if APPROVED.exists() else {}


def approve():
    """CHECKPOINT (user, 12 Nov): a facade reaches the app only after the user has looked at its drawing and approved it."""
    import datetime
    import shutil
    fj = json.load(open(D / "facade.json", encoding="utf-8"))
    if fj.get("scales_agree") is False:
        raise SystemExit("%s failed the 3 %% scale check (not reliable): it cannot be approved. Use another photo." % REF)
    if (fj.get("app") or {}).get("premises") == 0:
        raise SystemExit("%s has no empty premises in the app (3D city only, A13): it can be drawn, never approved." % REF)
    a = approved()
    a[REF] = datetime.date.today().isoformat()
    json.dump(a, open(APPROVED, "w", encoding="utf-8"), indent=1)
    keep = FACADES / "approved" / REF               # a frozen copy: later code changes do not touch it
    keep.mkdir(parents=True, exist_ok=True)
    for n_ in ("facade.json", "openings.json", "elevation.png"):
        shutil.copy2(D / n_, keep / n_)
    print("approved:", REF)
    export()


def export():
    """Every APPROVED facade, for the app. Runs by itself after every drawing and every approval, so the app, its 3D and
    the plans always use the latest approved drawing; a drawing not approved yet never leaves 3_facade/output."""
    out, ok = {}, approved()
    for p in sorted((FACADES / "approved").glob("*/openings.json")):   # the frozen approved copies only
        o = json.load(open(p, encoding="utf-8"))
        if o["ref"] not in ok:
            continue
        f = json.load(open(p.parent / "facade.json", encoding="utf-8"))
        out[o["ref"]] = {
            "lr": left_right(o["ref"], f["front"]),             # the facade line, left end then right end (UTM)
            "address": o["address"], "w": o["facade_m"], "h": o["height_m"], "lines": o["floor_lines_m"],
            "rule": f.get("floor_rule"), "axis": o.get("axis"), "street_z": (f.get("lidar_front") or {}).get("street_z"),
            "ops": [[x["floor"], x["kind"], x["x0"], x["x1"], x["sill"], x["head"], int(bool(x.get("inferred")))] for x in o["openings"]],
            "hidden": [h["m"] for h in o.get("hidden") or []],
            "source": "Facade read by NOMAD from the Catastro facade photo (Dirección General del Catastro, accessed " + accessed(o["ref"]) + "); "
                      + ("heights fitted to the City in 3D model (5 m ground floor + 3 m per upper floor)." if f.get("fit")
                         else "heights ICGC LiDAR (CC BY 4.0)."),
        }
    json.dump(out, open(APP_FACADES, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(len(out), "approved facades ->", APP_FACADES, "| waiting for approval:",
          sorted(p.parent.name for p in FACADES.glob("*/openings.json") if p.parent.name not in ok))


RAIL = 0.9            # m, balcony rail drawn this high (a typical rail; NOMAD's drawing choice, not a measured value)


def columns():
    """ONE COLUMN GRID (user, 25 Nov 2026: "fix 1-4"): an approved facade is tidied to the columns its typical floors show.
    1. Columns = the centres of the openings on the typical floors (the most frequent number of doors/windows per floor;
       the median centre of each rank).
    2. A floor whose openings do not sit on those columns (other count, or a centre > 0,5 m off) is rebuilt: one opening
       per column, as wide as that floor's own opening that already sits on a column (else the typical width), at the
       floor's median sill and head; the head stays >= 0,6 m below the facade top. Rebuilt openings not seen in the
       photo are marked inferred.
    3. Balconies: one that joins some (not all) columns is split into one per column at the typical balcony width; one
       running the whole front is kept (a continuous balcony). Every rail is RAIL m high.
    The version before is kept in approved/<ref>/before_columns/."""
    import shutil
    from collections import Counter
    keep = ROOT / "3_facade/output/approved" / REF
    old = keep / "before_columns"
    if not old.exists():
        old.mkdir()
        for n_ in ("facade.json", "openings.json", "elevation.png"):
            shutil.copy2(keep / n_, old / n_)
    f = json.load(open(old / "facade.json", encoding="utf-8"))
    o = json.load(open(old / "openings.json", encoding="utf-8"))
    ops, W, H = o["openings"], o["facade_m"], o["height_m"]
    floors = sorted({x["floor"] for x in ops})
    mid = lambda x: (x["x0"] + x["x1"]) / 2
    holes = {fl: sorted((x for x in ops if x["floor"] == fl and x["kind"] != "balcony" and fl > 0), key=mid) for fl in floors}
    n = Counter(len(v) for fl, v in holes.items() if v).most_common(1)[0][0]
    typical = [v for v in holes.values() if len(v) == n]
    C = [round(float(np.median([mid(v[i]) for v in typical])), 2) for i in range(n)]
    w_typ = float(np.median([x["x1"] - x["x0"] for v in typical for x in v]))
    gap = min(b - a for a, b in zip(C, C[1:]))
    on_col = lambda x: min(abs(mid(x) - c) for c in C) <= 0.5
    covers = lambda x: [c for c in C if x["x0"] - 0.3 <= c <= x["x1"] + 0.3]
    out, log = [x for x in ops if x["floor"] == 0], []
    for fl in floors:
        if fl == 0:
            continue
        hs = holes[fl]
        if len(hs) == n and all(on_col(x) for x in hs):
            out += hs
        elif hs:
            # one opening per column: an opening near the column keeps its own width (re-centred); one spanning several
            # columns is split, each part as wide as this floor's narrowest one-column opening; an empty column gets that too
            single = [x["x1"] - x["x0"] for x in hs if len(covers(x)) <= 1]
            w1 = min(single) if single else w_typ
            sill = float(np.median([x["sill"] for x in hs]))
            head = min(float(np.median([x["head"] for x in hs])), H - 0.6)
            kind = Counter(x["kind"] for x in hs).most_common(1)[0][0]
            for c in C:
                near = [x for x in hs if abs(mid(x) - c) < gap / 2 and len(covers(x)) <= 1]
                span = [x for x in hs if len(covers(x)) > 1 and c in covers(x)]
                w = (near[0]["x1"] - near[0]["x0"]) if near else w1
                src = (near or span or [None])[0]
                out.append({"floor": fl, "kind": kind, "x0": round(c - w / 2, 2), "x1": round(c + w / 2, 2), "sill": round(sill, 2),
                            "head": round(head, 2), "inferred": bool(src.get("inferred")) if src else True})
            log.append(f"floor {fl}: {len(hs)} openings -> {n} on the columns, widths "
                       f"{[round(x['x1'] - x['x0'], 2) for x in out if x['floor'] == fl and x['kind'] != 'balcony']}, {sill:.2f}-{head:.2f} m")
        bal = [x for x in ops if x["floor"] == fl and x["kind"] == "balcony"]
        singles = [x for x in bal if sum(x["x0"] - 0.3 <= c <= x["x1"] + 0.3 for c in C) == 1]
        wb = float(np.median([x["x1"] - x["x0"] for x in singles])) if singles else None
        for x in bal:
            cover = [c for c in C if x["x0"] - 0.3 <= c <= x["x1"] + 0.3]
            if 1 < len(cover) < n and wb is None:
                wb = float(np.median([y["x1"] - y["x0"] for y in ops if y["kind"] == "balcony"
                                      and sum(y["x0"] - 0.3 <= c <= y["x1"] + 0.3 for c in C) == 1]))
            if 1 < len(cover) < n:
                for c in cover:
                    out.append({**x, "x0": round(c - wb / 2, 2), "x1": round(c + wb / 2, 2), "head": round(x["sill"] + RAIL, 2)})
                log.append(f"floor {fl}: balcony over {len(cover)} columns split into {len(cover)}")
            else:
                out.append({**x, "head": round(x["sill"] + RAIL, 2)})
    o["openings"] = out
    o["columns_m"] = C
    o["per_floor"] = {str(fl): dict(Counter(x["kind"] for x in out if x["floor"] == fl)) for fl in floors}
    note = "tidied to one column grid (user, 25 Nov 2026); before: approved/%s/before_columns" % REF
    o["columns_note"] = f["columns_note"] = note
    json.dump(f, open(keep / "facade.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(o, open(keep / "openings.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    global D
    D = keep
    elevation(f, out)
    print("columns (m):", C, "| typical width %.2f m" % w_typ)
    print("\n".join(log))
    export()


def fit_model():
    """FIT TO THE CITY IN 3D (user, 22 Nov 2026: "the 3D model dimensions are right"): the approved facade is redrawn to the
    model's size: width = the Catastro street front, ground floor 5 m, every upper floor 3 m (the City in 3D rule,
    5 + 3 x (floors - 1)). Each opening keeps its floor and its place in that floor (sill and head scaled to the new
    floor height); the cornice band above the top floor goes. The LiDAR-measured copy is kept in approved/<ref>/lidar/."""
    import shutil
    keep = ROOT / "3_facade/output/approved" / REF
    old = keep / "lidar"
    if not old.exists():                                        # keep the measured version once, never overwrite it
        old.mkdir()
        for n_ in ("facade.json", "openings.json", "elevation.png"):
            shutil.copy2(keep / n_, old / n_)
    f = json.load(open(old / "facade.json", encoding="utf-8"))
    o = json.load(open(old / "openings.json", encoding="utf-8"))
    n = o["floors"]
    L0 = o["floor_lines_m"]                                      # measured floor lines
    up0 = f["floor_rule"]["upper_m"]
    top0 = L0[-1] + up0                                          # measured top of the top floor (cornice band left out)
    L1 = [0.0] + [5.0 + 3.0 * k for k in range(n - 1)]           # the model's floor lines
    H1 = 5.0 + 3.0 * (n - 1)
    knots0, knots1 = L0 + [top0], L1 + [H1]

    def z(v):                                                    # measured height -> model height, floor by floor
        if v >= top0:
            return H1
        k = max(i for i in range(len(knots0) - 1) if knots0[i] <= v)
        return round(knots1[k] + (v - knots0[k]) * (knots1[k + 1] - knots1[k]) / (knots0[k + 1] - knots0[k]), 2)

    for x in o["openings"]:
        x["sill"], x["head"] = z(x["sill"]), z(x["head"])
    for h in o.get("hidden") or []:
        h["m"] = [h["m"][0], z(h["m"][1]), h["m"][2], z(min(h["m"][3], top0))]
    note = "fitted to the City in 3D (user, 22 Nov 2026): ground floor 5 m, upper floors 3 m; measured copy in approved/%s/lidar" % REF
    o.update(height_m=H1, floor_lines_m=L1, fit=note)
    f.update(height_m=H1, roof_m=H1, floor_lines_m=L1, floor_heights_m=[5.0] + [3.0] * (n - 1),
             clear_heights_m=[4.7] + [2.7] * (n - 1), hidden=o.get("hidden"), fit=note,
             floor_rule={"ground_m": 5.0, "upper_m": 3.0, "cornice_band_m": 0.0, "source": "City in 3D model (5 m + 3 m per floor)",
                         "measured": f["floor_rule"]})
    json.dump(f, open(keep / "facade.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(o, open(keep / "openings.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    global D
    D = keep                                                     # the drawing goes next to the approved copy
    elevation(f, o["openings"])
    print("fitted %s to the model: %.2f x %.2f m, lines %s" % (REF, f["facade_m"], H1, L1))
    export()


# ======================================================================================================================

if __name__ == "__main__":
    if "approve" in sys.argv[1:]:
        approve(); sys.exit()
    if "fit_model" in sys.argv[1:]:
        fit_model(); sys.exit()
    if "columns" in sys.argv[1:]:
        columns(); sys.exit()
    steps = [a for a in sys.argv[1:] if a in ("straighten", "read", "analyse", "draw", "export")] or ["straighten", "read", "analyse"]
    for s in steps:
        print("== STEP", {"straighten": "1 STRAIGHTEN", "read": "3 READ", "analyse": "3b ANALYSE", "draw": "4 DRAW", "export": "5 EXPORT"}[s], REF)
        {"straighten": straighten, "read": read, "analyse": analyse, "draw": draw, "export": export}[s]()
