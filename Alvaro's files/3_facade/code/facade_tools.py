"""NOMAD facade tools: everything around facade.py, in one file (Alvaro). facade.py reads and draws a facade; this file
fetches its inputs, reads a person's marks, checks and scores the result, and runs many buildings at once.

Run from the repo root with the GPU environment (see requirements_gpu.txt):
  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" <command> ...

  fetch   <ref>                          download one building's inputs (Catastro buildings, photo, address, LiDAR)
  marks   <ref> <picture> ["source"]     a person's coloured marks on a picture -> corrections.json
  overlay <ref> [<ref> ...]              the drawing over its photo -> output/<ref>/overlay_PRIVATE.jpg
  score   [<ref> ...]                    the drawing against a person's reference answer -> output/score.json
  batch   <name> <ref> [<ref> ...]       fetch + the whole method on several buildings -> output/runs/<name>.json
  screen  <name> <how many> [seed]       which of the app's buildings have a usable photo -> output/runs/<name>.json
  parse-test                            the A03 parsing-model test (OneFormer, rejected) -> output/parse_test.json

<ref> = the 14-character cadastral reference. Inputs and outputs stay on this PC (3_facade/input/, 3_facade/output/,
private/): they are made from Catastro photos, which are PRIVATE USE ONLY.
"""
import datetime
import gzip
import json
import math
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

import numpy as np

try:                                   # OpenCV and Pillow: marks, overlay and screen need them (the GPU environment)
    import cv2
    from PIL import Image
except ImportError:
    cv2 = Image = None

HERE = Path(__file__).resolve().parent                       # Alvaro's files/3_facade/code/
sys.path.insert(0, str(HERE))
_argv, sys.argv = sys.argv, sys.argv[:1]                     # facade.py reads argv[1] as a building ref when imported
from facade import BUILDINGS, FACADES, INPUT, PHOTOS, REPO, checked, save_corrections   # noqa: E402
sys.argv = _argv
PY = sys.executable


# ======================================================================================================================
# FETCH: the inputs of one building (was inputs.py)
# NOMAD - facade inputs: everything facade.py reads, fetched for ONE building and kept on this PC (never committed).
#
#   buildings   Catastro INSPIRE Buildings for Barcelona (open data, Dirección General del Catastro): the 49.7 MB zip is
#               read in pieces, never unpacked -> data/catastro/buildings.json.gz (footprint + building parts with floors).
#               Same code as Bhavini's src/building/catastro_buildings.py.
#   lidar       ICGC Territorial LiDAR v3.1 (2021-2023, CC BY 4.0): only the 1 km tiles under the building (+30 m), each
#               reduced to two 1 m grids (top of building points, ground points); the ~300 MB tile is then deleted
#               -> data/lidar/grid/<e><n>.npz. Same code as Bhavini's src/building/lidar_heights.py tile().
#   photo       Catastro facade photo (OVCFotoFachada, free, no sign-in). Sede legal notice: PRIVATE USE ONLY. Saved with its
#               access date -> data/catastro/facades/<ref>.jpg + <ref>.json. Never on GitHub, the site or shared.
#
# Run:  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" fetch <ref>
# (laspy[lazrs] is needed for the LiDAR: .venv-gpu has it). Everything lands in Alvaro's files/3_facade/input/ and the photos in private/catastro_facade_photos/ (git-ignored).
# ======================================================================================================================

INSPIRE = "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/08/08900-BARCELONA/A.ES.SDGC.BU.08900.zip"
ZIP = INPUT / "catastro/raw/A.ES.SDGC.BU.08900.zip"
LIDAR = ("https://datacloud.icgc.cat/datacloud/lidar-territorial/laz_unzip/full10km%02d%02d/"
         "lidar-territorial-v3r1-full1km%03d%03d-2021-2023.laz")
GRID, TMP = INPUT / "lidar/grid", INPUT / "lidar/tmp"
PHOTO_URL = "https://ovc.catastro.meh.es/OVCServWeb/OVCWcfLibres/OVCFotoFachada.svc/RecuperarFotoFachadaGet?ReferenciaCatastral=%s"
UA = {"User-Agent": "NOMAD research script (academic, non-commercial)"}


def get(url, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r, open(out, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    return out


# ---- Catastro INSPIRE buildings (Bhavini's catastro_buildings.py) ----------------------------------------------------
RE_ID = re.compile(r'gml:id="ES\.SDGC\.BU\.([0-9A-Z]{14})(?:_part(\d+))?"')
RE_POS = re.compile(r"<gml:(exterior|interior)>\s*<gml:LinearRing>\s*<gml:posList[^>]*>([^<]+)</gml:posList>")
FIELD = {k: re.compile(r"<bu-ext2d:%s[^>]*>([^<]*)</bu-ext2d:%s>" % (k, k)) for k in
         ("currentUse", "numberOfBuildingUnits", "numberOfDwellings", "numberOfFloorsAboveGround", "numberOfFloorsBelowGround")}
RE_AREA = re.compile(r"<bu-ext2d:value uom=\"m2\">([0-9.]+)</bu-ext2d:value>")


def _features(name):
    with zipfile.ZipFile(ZIP) as z, z.open(name) as f:
        buf = ""
        while True:
            chunk = f.read(8 << 20)
            if not chunk:
                break
            buf += chunk.decode("utf-8", "replace")
            parts = buf.split("</gml:featureMember>")
            buf = parts.pop()
            yield from parts


def _rings(txt):
    polys = []
    for kind, pos in RE_POS.findall(txt):
        v = [float(x) for x in pos.split()]
        ring = [[round(v[i], 2), round(v[i + 1], 2)] for i in range(0, len(v) - 1, 2)]
        if kind == "exterior":
            polys.append([ring])
        elif polys:
            polys[-1].append(ring)
    return polys


def _num(m):
    try:
        return int(float(m.group(1))) if m and m.group(1).strip() else None
    except ValueError:
        return None


def buildings():
    if BUILDINGS.exists():
        return print("have", BUILDINGS)
    if not ZIP.exists():
        print("downloading", INSPIRE); get(INSPIRE, ZIP)
    bld = {}
    for t in _features("A.ES.SDGC.BU.08900.building.gml"):
        m = RE_ID.search(t)
        if not m:
            continue
        a = RE_AREA.search(t)
        bld[m.group(1)] = {"use": (FIELD["currentUse"].search(t) or [None, ""])[1], "units": _num(FIELD["numberOfBuildingUnits"].search(t)),
                           "dwellings": _num(FIELD["numberOfDwellings"].search(t)), "area": float(a.group(1)) if a else None,
                           "foot": _rings(t), "parts": []}
    for t in _features("A.ES.SDGC.BU.08900.buildingpart.gml"):
        m = RE_ID.search(t)
        if m and m.group(1) in bld:
            bld[m.group(1)]["parts"].append({"up": _num(FIELD["numberOfFloorsAboveGround"].search(t)),
                                             "down": _num(FIELD["numberOfFloorsBelowGround"].search(t)), "poly": _rings(t)})
    with gzip.open(BUILDINGS, "wt", encoding="utf-8") as f:
        json.dump(bld, f, separators=(",", ":"))
    print("buildings:", len(bld), "->", BUILDINGS, round(BUILDINGS.stat().st_size / 1e6, 1), "MB")


# ---- ICGC LiDAR tiles (Bhavini's lidar_heights.py tile()) -------------------------------------------------------------
def tile(e, n):
    """e, n = km east, km north - 4000 (the grid file name)."""
    import laspy
    out = GRID / ("%03d%03d.npz" % (e, n))
    if out.exists():
        return "have"
    GRID.mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True)
    url, tmp = LIDAR % (e // 10, n // 10, e, n), TMP / ("%03d%03d.laz" % (e, n))
    for _ in range(3):
        try:
            print("downloading", url); get(url, tmp)
            break
        except urllib.error.HTTPError as err:
            if err.code == 404:
                np.savez_compressed(out, none=np.zeros(1))
                return "no tile"
            time.sleep(5)
        except Exception as err:
            print("retry:", err); time.sleep(5)
    else:
        return "failed"
    top, gnd = np.full((1000, 1000), np.nan, "f4"), np.full((1000, 1000), np.nan, "f4")
    with laspy.open(str(tmp)) as r:                    # in pieces: a whole tile would take over 1 GB of memory
        for L in r.chunk_iterator(2000000):
            x, y, z, c = np.asarray(L.x), np.asarray(L.y), np.asarray(L.z), np.asarray(L.classification)
            ix, iy = np.clip((x - e * 1000).astype(int), 0, 999), np.clip((y - (4000 + n) * 1000).astype(int), 0, 999)
            b = c == 6
            np.fmax.at(top, (ix[b], iy[b]), z[b].astype("f4"))
            g = c == 2
            np.fmin.at(gnd, (ix[g], iy[g]), z[g].astype("f4"))
    np.savez_compressed(out, top=top, gnd=gnd)
    tmp.unlink()
    return "ok"


def lidar(ref):
    b = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))[ref]
    a = np.array([p for poly in b["foot"] for p in poly[0]])
    for e in range(int((a[:, 0].min() - 30) // 1000), int((a[:, 0].max() + 30) // 1000) + 1):
        for n in range(int((a[:, 1].min() - 30) // 1000), int((a[:, 1].max() + 30) // 1000) + 1):
            print("LiDAR tile", "%03d%03d" % (e, n - 4000), tile(e, n - 4000))


# ---- Catastro facade photo (PRIVATE USE ONLY) -------------------------------------------------------------------------
def photo(ref):
    out = PHOTOS / f"{ref}.jpg"
    if out.exists():
        return print("have", out)
    get(PHOTO_URL % ref, out)
    if out.read_bytes()[:2] != b"\xff\xd8":
        out.unlink()
        raise SystemExit("the Catastro service sent no photo for " + ref)
    json.dump({"ref": ref, "accessed": datetime.date.today().isoformat(), "source": "Dirección General del Catastro, "
               "OVCFotoFachada (Sede Electrónica del Catastro): private use only"},
              open(out.with_suffix(".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("photo ->", out, "(private use only)")


# ---- LiDAR points around one building (A15: to measure floor heights from what stands out of the facade) -------------
POINTS = INPUT / "lidar/points"


def points(ref, margin=15.0):
    """Every LiDAR point within `margin` m of the building's Catastro footprint (x, y, z, class), saved as
    3_facade/input/lidar/points/<ref>.npz. The grids keep only the roof's top and the ground per square metre, which
    cannot show a balcony slab or a canopy in front of the facade; these points can. The tile is downloaded again from
    the ICGC (CC BY 4.0) into lidar/tmp and deleted after use."""
    import laspy
    out = POINTS / f"{ref}.npz"
    if out.exists():
        return print("have", out)
    b = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))[ref]
    a = np.array([p for poly in b["foot"] for p in poly[0]])
    x0, y0, x1, y1 = a[:, 0].min() - margin, a[:, 1].min() - margin, a[:, 0].max() + margin, a[:, 1].max() + margin
    keep = []
    TMP.mkdir(parents=True, exist_ok=True); POINTS.mkdir(parents=True, exist_ok=True)
    for e in range(int(x0 // 1000), int(x1 // 1000) + 1):
        for n in range(int(y0 // 1000) - 4000, int(y1 // 1000) - 4000 + 1):
            tmp = TMP / ("%03d%03d.laz" % (e, n))
            if not tmp.exists():
                print("downloading", LIDAR % (e // 10, n // 10, e, n)); get(LIDAR % (e // 10, n // 10, e, n), tmp)
            with laspy.open(str(tmp)) as r:
                for L in r.chunk_iterator(2000000):
                    x, y = np.asarray(L.x), np.asarray(L.y)
                    m = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
                    if m.any():
                        keep.append(np.c_[x[m], y[m], np.asarray(L.z)[m], np.asarray(L.classification)[m]])
    pts = np.vstack(keep) if keep else np.zeros((0, 4))
    np.savez_compressed(out, xyzc=pts.astype("f8"))
    print("points ->", out, len(pts), "points")


def tidy_tmp():
    """delete the downloaded tiles once every building's points are taken"""
    for p in TMP.glob("*.laz"):
        p.unlink()


# ---- Catastro address (public part of the Catastro record: street and number per unit, no owners) --------------------
ADDRESS_URL = ("https://ovc.catastro.meh.es/OVCServWeb/OVCWcfCallejero/COVCCallejero.svc/json/Consulta_DNPRC?RefCat=%s")


def address(ref):
    """The building's street addresses from the Catastro (A13): needed for a building in the app's 3D city that has no
    empty premises, so no address in the app. Saved with every unit's address; the one with the most units comes first
    (a corner building has two, e.g. Av. Diagonal 415 and C/ Paris 213)."""
    out = INPUT / "catastro/address" / f"{ref}.json"
    if out.exists():
        return print("have", out)
    raw = INPUT / "catastro/address" / f"{ref}_raw.json"
    get(ADDRESS_URL % ref, raw)
    res = json.load(open(raw, encoding="utf-8"))["consulta_dnprcResult"]
    units = (res.get("lrcdnp") or {}).get("rcdnp") or ([res["bico"]["bi"]] if "bico" in res else [])
    count = {}
    for u in units:
        d = u["dt"]["locs"]["lous"]["lourb"]["dir"]
        a = ("%s %s %s" % (d.get("tv", "").title(), d.get("nv", "").title(), d.get("pnp", ""))).strip()
        count[a] = count.get(a, 0) + 1
    if not count:
        raise SystemExit("the Catastro sent no address for " + ref)
    json.dump({"ref": ref, "accessed": datetime.date.today().isoformat(),
               "source": "Dirección General del Catastro, Consulta_DNPRC (Sede Electrónica del Catastro)",
               "addresses": [{"address": a, "units": n} for a, n in sorted(count.items(), key=lambda kv: -kv[1])]},
              open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("address ->", out, sorted(count.items(), key=lambda kv: -kv[1]))


def fetch(ref):
    buildings(); photo(ref); address(ref); lidar(ref)


# ======================================================================================================================
# MARKS: a person's boxes and lines become checked facts (was marks.py)
# MARKS: a person's boxes and lines, drawn on any picture of a building's straightened photo, become checked facts.
#
#     .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" marks <ref> <marked picture> ["who, date, what"]
#
# A24 (Alvaro on Diagonal 411: "i attach my boxes for reference, please look into it and adapt the facade"). The marked
# picture can be a screenshot of any step picture (step 3, 4 or 6), at any size: it is lined up with the building's
# straightened photo (output/<ref>/straight.jpg) by the features both share (SIFT, a scale and a shift, no turn: the step
# pictures are crops of it), and the marks are read by their colour:
#
#     blue          an opening (window or door: a door over a balcony becomes a balcony door in the drawing)
#     red           a balcony
#     yellow        a floor line (a horizontal line)
#     bright green  an edge of the building (a vertical line)
#
# They are written to 3_facade/input/corrections.json, under the building's ref (in straight.jpg pixels, with their source), where facade.py
# reads them: edges_px, floor_lines_px, openings_px. A picture of the marks back on the photo is saved for checking
# (output/<ref>/marks_PRIVATE.jpg: made from the Catastro photo, private use only).
# ======================================================================================================================

# the colours of the marks (RGB), as drawn with a pen tool at full strength; the step pictures' own lines are softer
# (#27AE60 green edges, #F1C40F roofline dots, #C0392B dashed lines) and fall outside these ranges
COLOURS = {
    "opening": lambda r, g, b: (b > 170) & (r < 90) & (g > 40) & (g < 150),
    "balcony": lambda r, g, b: (r > 200) & (g < 70) & (b < 70),
    "floor": lambda r, g, b: (r > 230) & (g > 215) & (b < 70),
    # A29 (Alvaro on Pujades 123): an edge in any green (bright, or dark: 0, 128, 86); a bright green BOX is a ground
    # floor access; a light beige line (248, 216, 197) is the facade's mirror line
    "edge": lambda r, g, b: ((g > 190) & (r < 110) & (b < 70)) | ((r < 25) & (g > 100) & (g < 160) & (b > 60) & (b < 110)),
    #        (not the step pictures' own thin green, #27AE60 = 39, 174, 96)
    "access": lambda r, g, b: (g > 190) & (r < 110) & (b < 70),
    "mirror": lambda r, g, b: (r > 230) & (g > 195) & (g < 235) & (b > 170) & (b < 215) & (r - b > 30),
}


def mask_of(rgb, kind):
    r, g, b = [rgb[..., i].astype(int) for i in range(3)]
    return COLOURS[kind](r, g, b).astype(np.uint8)


def line_up(marked, photo):
    """The scale and shift taking the marked picture's pixels to the photo's: SIFT features away from the marks, matched
    (ratio test), then a scale + shift fitted by RANSAC. Returns (scale, dx, dy, matches kept, error in photo px)."""
    any_mark = sum(mask_of(marked, k) for k in COLOURS) > 0
    keep = (cv2.dilate(any_mark.astype(np.uint8), np.ones((9, 9), np.uint8)) == 0).astype(np.uint8) * 255
    sift = cv2.SIFT_create(6000)
    g1 = cv2.cvtColor(marked, cv2.COLOR_RGB2GRAY)
    g2 = cv2.cvtColor(photo, cv2.COLOR_RGB2GRAY)
    k1, d1 = sift.detectAndCompute(g1, keep)
    k2, d2 = sift.detectAndCompute(g2, None)
    pairs = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [m for m, n in (p for p in pairs if len(p) == 2) if m.distance < 0.75 * n.distance]
    a = np.float32([k1[m.queryIdx].pt for m in good])
    b = np.float32([k2[m.trainIdx].pt for m in good])
    best = None
    rng = np.random.default_rng(0)
    for _ in range(3000):                                     # RANSAC on scale + shift (two matches fix it)
        i, j = rng.choice(len(a), 2, replace=False)
        da = np.linalg.norm(a[i] - a[j])
        if da < 20:
            continue
        s = np.linalg.norm(b[i] - b[j]) / da
        t = b[i] - s * a[i]
        err = np.linalg.norm(s * a + t - b, axis=1)
        inl = err < 3.0
        if best is None or inl.sum() > best[0].sum():
            best = (inl, s, t)
    inl = best[0]
    # refit on every match that agrees: least squares for s, tx, ty
    A = np.zeros((2 * inl.sum(), 3)); y = np.zeros(2 * inl.sum())
    A[0::2, 0], A[0::2, 1] = a[inl, 0], 1
    A[1::2, 0], A[1::2, 2] = a[inl, 1], 1
    y[0::2], y[1::2] = b[inl, 0], b[inl, 1]
    s, tx, ty = np.linalg.lstsq(A, y, rcond=None)[0]
    err = float(np.sqrt(np.mean(np.sum((s * a[inl] + [tx, ty] - b[inl]) ** 2, 1))))
    return float(s), float(tx), float(ty), int(inl.sum()), err


def boxes(mask, min_px, others):
    """Rectangles drawn as outlines, found by their SIDES. Boxes drawn touching or a few px apart (Diagonal 411: floor 3's
    three windows stand on one long balcony box, which runs along their bottoms; floor 5's balconies are 7 px apart) are
    one blob of colour, so a box is not a blob: it is a left side and the nearest right side at the same height, with a
    top or a bottom stroke between them. A side cut by a mark of another colour drawn over it (`others`) is joined
    again, up and down only."""
    # the pen's width: the most common thickness of the strokes (distance to the stroke's edge, doubled, at its middle)
    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 3)
    ridge = dist[(dist > 0) & (dist >= cv2.dilate(dist, np.ones((3, 3), np.uint8)) - 0.01)]
    pen = max(2, int(round(2 * float(np.median(ridge))))) if ridge.size else 4
    L = 3 * pen                                                 # a stroke is at least three pens long
    h_own = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (L, 1)))   # tops, bottoms
    # a stroke cut where another colour is drawn across it is one stroke (the gap lies under the other mark)
    # (A29: where one colour is drawn over another, the blended pixels either side belong to neither: the crossing mark
    # is grown by 3 px (Pujades 123's blue doors drawn over the red balconies' tops); the gap closed stays 2 pens + 4 px:
    # wider, it joined Diagonal 411's floor-5 balconies, 7 px apart)
    h_join = h_own | (cv2.morphologyEx(h_own, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (2 * pen + 4, 1)))
                      & cv2.dilate(others, np.ones((7, 7), np.uint8)))
    anyc = (mask | others) > 0                                  # a side may lie under another colour's side (A24:
    #                                                             floor 4's balcony drawn over its window's left side)

    def down(x, y):
        """how far a side runs down from row y at column x, through any colour (gaps of 4 px or less: where two
        colours meet, the blended pixels belong to neither)"""
        gap, yy = 0, y
        while yy + 1 < anyc.shape[0] and gap <= 4:
            yy += 1
            gap = 0 if anyc[yy, max(0, x - 1):x + 2].any() else gap + 1
        return yy - gap - y

    def side(x_end, inward, y):
        """the side under one end of a top: the column, within a pen of that end, whose stroke runs down furthest"""
        xs = range(x_end, x_end + inward * (pen + 1), inward)
        x_ = max(xs, key=lambda c: (down(c, y), -abs(c - x_end - inward * (pen // 2))))
        return x_, down(x_, y)
    n, lab, st, _ = cv2.connectedComponentsWithStats(h_join, 8)
    out = []
    for i in range(1, n):
        x, y, w, hh, _ = st[i]
        if w < min_px:
            continue
        yt = int(round(np.median(np.nonzero(lab[y:y + hh, x:x + w] == i)[0]))) + y        # the top stroke's middle row
        (xl, dl), (xr, dr) = side(x, 1, yt), side(x + w - 1, -1, yt)                        # its two sides
        if min(dl, dr) < L:                                     # no side going down at one end: a bottom, not a top
            continue
        end = yt + min(dl, dr)
        # the bottom: this colour's own stroke across the box, seen where the sides end; else the sides' end
        rows = [r for r in range(yt + L, min(end + pen, anyc.shape[0])) if (h_own[r, xl + pen:xr - pen] > 0).mean() >= 0.5] if xr - xl > 2 * pen else []
        low = [r for r in rows if r >= end - 2 * pen]
        yb = float(np.mean(low)) if low else end - pen / 2
        out.append([float(xl), float(yt), float(xr), yb])
    return out


def lines(mask, along, min_len, near=8):
    """Long straight marks: horizontal (along='x') or vertical (along='y'); each one's middle row or column. A box or a
    line of another colour drawn over a line cuts it into pieces (Diagonal 411: the tribuna's blue box lies on its floor
    line; every yellow line crosses the green edges), so the flat pieces on one row (or column), within `near` px, are
    one line, kept when together they are at least min_len long."""
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask, 8)
    pieces = []                                               # (place, length, pixels)
    for i in range(1, n):
        x, y, w, h, area = st[i]
        ys, xs = np.nonzero(lab == i)
        if along == "x" and w >= 3 * h and w >= 10:
            pieces.append((float(np.median(ys)), w, area))
        if along == "y" and h >= 3 * w and h >= 10:
            pieces.append((float(np.median(xs)), h, area))
    groups = []
    for p in sorted(pieces):
        if groups and p[0] - groups[-1][-1][0] <= near:
            groups[-1].append(p)
        else:
            groups.append([p])
    return sorted(round(float(np.average([q[0] for q in g], weights=[q[2] for q in g])), 1)
                  for g in groups if sum(q[1] for q in g) >= min_len)


def read_marks(ref, marked_path):
    photo = np.array(Image.open(FACADES / ref / "straight.jpg").convert("RGB"))
    marked = np.array(Image.open(marked_path).convert("RGB"))
    s, tx, ty, n_ok, err = line_up(marked, photo)
    print("lined up with straight.jpg: x %.3f + %.1f, y %.3f + %.1f (%d features agree, %.1f px off)" % (s, tx, s, ty, n_ok, err))
    to_x = lambda u: round(s * u + tx)
    to_y = lambda v: round(s * v + ty)
    min_box = max(6, int(0.006 * marked.shape[0]))
    out = {"opening": [], "balcony": [], "access": []}
    # the mirror line's colour is close to light stone (Diagonal 411's cream front has 555 such pixels): as a mark crossing
    # a box it counts only in its long vertical pieces (a tenth of the picture's height or more), not wherever it appears
    mm_ = mask_of(marked, "mirror")
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(mm_, 8)
    long_ = [i for i in range(1, n_) if st_[i][3] >= 0.1 * marked.shape[0] and st_[i][3] >= 3 * st_[i][2]]
    mirror_mask = np.isin(lab_, long_).astype(np.uint8)
    for kind in out:
        others = ((sum(mask_of(marked, k) for k in COLOURS if k not in (kind, "mirror")) + mirror_mask) > 0).astype(np.uint8)
        for x0, y0, x1, y1 in boxes(mask_of(marked, kind), min_box, others):
            out[kind].append([to_x(x0), to_y(y0), to_x(x1), to_y(y1)])
    floors = [to_y(v) for v in lines(mask_of(marked, "floor"), "x", 0.05 * marked.shape[1])]
    edges = [to_x(u) for u in lines(mask_of(marked, "edge"), "y", 0.3 * marked.shape[0])]
    mirror = [to_x(u) for u in lines(mask_of(marked, "mirror"), "y", 0.3 * marked.shape[0], near=30)]   # drawn a little slanted
    return {"line_up": {"scale": round(s, 4), "dx": round(tx, 1), "dy": round(ty, 1), "features": n_ok, "error_px": round(err, 1)},
            "openings": out["opening"], "balconies": out["balcony"], "accesses": out["access"],
            "floor_rows": sorted(floors, reverse=True), "edge_cols": sorted(edges), "mirror_cols": mirror}


def show(ref, m, out):
    """the marks back on the straightened photo, as read (private: made from the Catastro photo)"""
    img = cv2.imread(str(FACADES / ref / "straight.jpg"))
    for x0, y0, x1, y1 in m["openings"]:
        cv2.rectangle(img, (x0, y0), (x1, y1), (230, 77, 2), 2)
    for x0, y0, x1, y1 in m["balconies"]:
        cv2.rectangle(img, (x0, y0), (x1, y1), (26, 26, 228), 2)
    for x0, y0, x1, y1 in m.get("accesses", []):
        cv2.rectangle(img, (x0, y0), (x1, y1), (1, 230, 38), 2)
    for x in m.get("mirror_cols", []):
        cv2.line(img, (x, 0), (x, img.shape[0]), (197, 216, 248), 2)
    for y in m["floor_rows"]:
        cv2.line(img, (0, y), (img.shape[1], y), (2, 231, 255), 1)
    for x in m["edge_cols"]:
        cv2.line(img, (x, 0), (x, img.shape[0]), (1, 229, 40), 2)
    xs = m["edge_cols"] or [b[0] for b in m["openings"]] + [b[2] for b in m["openings"]]
    x0, x1 = max(0, min(xs) - 120), min(img.shape[1], max(xs) + 120)
    cv2.imwrite(str(out), img[:, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 90])


# ======================================================================================================================
# OVERLAY: the drawing over its photo (was overlay.py)
# NOMAD - draw a facade drawing (openings.json) over its straightened photo, to see where they differ (Alvaro, A09).
# PRIVATE: the picture contains the Catastro photo; it stays on this computer.
#
# Run:  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" overlay <ref> [<ref> ...]
# Out: Alvaro's files/3_facade/output/<ref>/overlay_PRIVATE.jpg
# ======================================================================================================================

BGR = {"window": (143, 93, 44), "balcony door": (198, 155, 110), "balcony": (58, 71, 196), "ground floor access": (90, 143, 63),
       "door": (43, 138, 201), "shopfront": (90, 143, 63)}


def overlay(ref):
    d = FACADES / ref
    img = cv2.imread(str(d / "facade_photo_m.jpg"))
    o = json.load(open(d / "openings.json", encoding="utf-8"))
    sx, sz = o["px"]["m_per_px_x"], o["px"]["m_per_px_z"]
    o = o.get("measured", o)                     # A14: the drawing as measured on the photo (not the 3D model's grid)
    off = (json.load(open(d / "facade.json", encoding="utf-8")).get("limits_m") or [0])[0]
    H = img.shape[0]
    X = lambda x: int((x + off) / sx)
    Z = lambda z: int(H - z / sz)
    for z in o["floor_lines_m"][1:]:
        cv2.line(img, (0, Z(z)), (img.shape[1], Z(z)), (0, 230, 230), 1)
    if o.get("axis") is not None:
        cv2.line(img, (X(o["axis"]), 0), (X(o["axis"]), H), (180, 105, 255), 1)
    for p in o["openings"]:
        cv2.rectangle(img, (X(p["x0"]), Z(p["head"])), (X(p["x1"]), Z(p["sill"])), BGR.get(p["kind"], (255, 255, 255)),
                      1 if p.get("inferred") else 2)
    cv2.imwrite(str(d / "overlay_PRIVATE.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(d / "overlay_PRIVATE.jpg")


# ======================================================================================================================
# SCORE: the drawing against a person's reference answer (was score.py)
# NOMAD - score a facade drawing against a person's reference answer (Alvaro, A04).
#
# A reference answer (3_facade/input/corrections.json, "reference_answers") is what a person marked on the facade: how many floors, how many
# window columns, where the symmetry axis is, which openings on each upper floor (left to right), where the balconies are,
# and the ground floor's shopfronts and door. This script compares NOMAD's drawing (3_facade/output/<ref>/openings.json)
# with it, item by item, and prints a score. These reference answers are also the first examples for training later.
#
# Run:  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" score [<ref> ...]
# (no ref: every building that has a reference answer)
# ======================================================================================================================

def columns(ops, typical):
    """Window columns of the drawing: centres of the upper floors' openings that line up (within 0,6 m)."""
    xs = sorted((o["x0"] + o["x1"]) / 2 for o in ops if o["floor"] in typical and o["kind"] != "balcony")
    cols = []
    for x in xs:
        if cols and x - cols[-1][-1] < 0.6:
            cols[-1].append(x)
        else:
            cols.append([x])
    return [float(np.median(c)) for c in cols]


def score(ref):
    lab = checked()["reference_answers"][ref]
    o = json.load(open(FACADES / ref / "openings.json", encoding="utf-8"))
    o = o.get("measured", o) | {"openings": o.get("measured", o)["openings"]}   # A14: the drawing as read on the photo
    f = json.load(open(FACADES / ref / "facade.json", encoding="utf-8"))
    ops = o["openings"]
    n = len(o["floor_lines_m"])
    checks = []

    def check(what, want, got):
        checks.append((what, want, got, want == got))

    check("floors above ground", lab["floors_above_ground"], n)
    if "facade_width_m" in lab:                              # A06: within 0,5 m of the width the person measured
        w = o["facade_m"]
        checks.append(("facade width within 0,5 m", lab["facade_width_m"], round(w, 2), abs(w - lab["facade_width_m"]) <= 0.5))
    check("reading reliable (3 % scale check)", True, f.get("scales_agree", True))
    upper = range(1, n)
    cols = columns(ops, upper)
    check("window columns", lab["columns"], len(cols))
    # the axis: between which columns (1-based) the drawing's mirror line falls
    ax = o.get("axis")
    if ax is not None and cols:
        k = sum(1 for c in cols if c < ax)
        got_axis = "between columns %d and %d" % (k, k + 1) if 0 < k < len(cols) else "on column %d" % max(1, k)
    else:
        got_axis = "none"
    check("symmetry axis", lab["axis"].split(" (")[0], got_axis)
    for fl, want in lab["upper"].items():
        row = sorted([x for x in ops if x["floor"] == int(fl) and x["kind"] != "balcony"], key=lambda x: x["x0"])
        check("floor %s openings, left to right" % fl, want, [x["kind"] for x in row])
        bal = [i + 1 for i, x in enumerate(row) if any(b["floor"] == int(fl) and b["kind"] == "balcony"
                                                      and min(b["x1"], x["x1"]) - max(b["x0"], x["x0"]) > 0.3 for b in ops)]
        check("floor %s balconies at columns" % fl, lab["balconies"][fl], bal)
    ground = sorted([x for x in ops if x["floor"] == 0 and x["kind"] != "balcony"], key=lambda x: x["x0"])
    check("ground floor, left to right", lab["ground"], [x["kind"] for x in ground])
    ok = sum(c[3] for c in checks)
    print("%s (%s): %d of %d right" % (lab["address"], ref, ok, len(checks)))
    for what, want, got, good in checks:
        print("  %s %-36s want %s, got %s" % ("OK " if good else "-- ", what, want, got))
    return {"ref": ref, "right": ok, "of": len(checks), "checks": [[w, str(a), str(b), g] for w, a, b, g in checks]}


# ======================================================================================================================
# BATCH: the whole method on several buildings (was run_batch.py)
# NOMAD - run the whole facade method on several buildings of the NOMAD app, one after the other, and collect what each
# run says about itself (Alvaro, A07). A building that fails does not stop the others.
#
# Run from the repo root (GPU environment):
#   .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" batch <name> <ref> [<ref> ...]
# Out: Alvaro's files/3_facade/output/runs/<name>.json (per building: address, floors, heights, width, checks, the drawing's counts,
#      the error if any) and each building's usual files in 3_facade/output/<ref>/.
# ======================================================================================================================

def run(args):
    r = subprocess.run([PY] + args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [l for l in (r.stdout + r.stderr).splitlines() if "W1112" not in l and "Loading weights" not in l]
    return r.returncode, lines


def batch_one(ref):
    t = time.time()
    out = {"ref": ref}
    code, log = run([str(HERE / "facade_tools.py"), "fetch", ref])
    if code:
        return dict(out, error="inputs: " + (log[-1] if log else "?"), seconds=round(time.time() - t))
    code, log = run([str(HERE / "facade.py"), ref, "straighten", "read", "analyse", "draw"])
    out["log"] = [l for l in log if l.startswith(("NOMAD app", "floors", "roofline", "sloping", "!", "edges", "limit",
                                                 "  left", "  right", "building limits", "grid", "height", "no pair"))]
    if code:
        return dict(out, error="facade: " + (log[-1] if log else "?"), seconds=round(time.time() - t))
    d = FACADES / ref
    f = json.load(open(d / "facade.json", encoding="utf-8"))
    o = json.load(open(d / "openings.json", encoding="utf-8"))
    out.update(address=f["address"], width_m=o["facade_m"], height_m=o["height_m"], floors=len(o["floor_lines_m"]),
               floor_lines_m=o["floor_lines_m"], scales_agree=f.get("scales_agree"), cover=f.get("cover"),
               edges_from=f.get("edges_from"), street=f.get("street"), axis=o.get("axis"), per_floor=o["per_floor"],
               seconds=round(time.time() - t))
    return out


# ======================================================================================================================
# SCREEN: which buildings have a usable photo (was screen.py)
# NOMAD - screen buildings of the NOMAD app for a usable Catastro facade photo (Alvaro, A08), before running the
# whole method on them. For each building: fetch the photo (private use only, stays on this computer), straighten it
# (step 1, no GPU) and keep it only if
#   - the straightening found both directions clearly: verticals >= 25 % of the line pieces, horizontals >= 15 %;
#   - the lens correction is moderate (|k| <= 0,2) and the straightened frame is at least 400 px wide;
#   - the roofline is in the photo: sky (white, grey or blue) over at least 30 % of the frame's top rows.
# Run from the repo root (GPU environment, for OpenCV):
#   .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" screen <name> <how many> [seed]
# Out: Alvaro's files/3_facade/output/runs/<name>.json (every building tried, its numbers, kept or why not), and a contact sheet of
# the kept ones (straightened photos: PRIVATE) 3_facade/output/sheets/<name>_PRIVATE.jpg.
# ======================================================================================================================

TESTED = {"9331705DF2893A", "0006311DF3800E", "1282436DF3818C", "2580804DF3828B", "2733307DF3823D", "8431601DF2883A",
          "9318915DF2891G", "7819903DF2871H", "8935403DF2883F"}


def runs(ring):
    edges = list(zip(ring, ring[1:]))
    ang = lambda e: math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])
    out, i = [], 0
    while i < len(edges):
        j = i
        while j + 1 < len(edges) and abs(math.remainder(ang(edges[j + 1]) - ang(edges[i]), 2 * math.pi)) < math.radians(12):
            j += 1
        if math.dist(edges[i][0], edges[j][1]) >= 6:
            out.append(math.dist(edges[i][0], edges[j][1]))
        i = j + 1
    return out


def roof_in_photo(ref):
    img = cv2.imread(str(FACADES / ref / "straight.jpg"))
    st = json.load(open(FACADES / ref / "straight.json", encoding="utf-8"))
    x0, x1 = st["win"]
    top = img[: max(10, img.shape[0] // 10), x0:x1]
    hsv = cv2.cvtColor(top, cv2.COLOR_BGR2HSV)
    sky = ((hsv[..., 2] > 225) & (hsv[..., 1] < 30)) | ((hsv[..., 2] > 150) & (hsv[..., 0] >= 85) & (hsv[..., 0] <= 130) & (hsv[..., 1] < 170))
    return float(sky.mean())


def screen(name, n, seed=1):
    p = json.load(open(REPO / "nomad/04_Website/data/premises.json", encoding="utf-8"))
    B = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))
    pool = []
    for r in p["rows"]:
        b = B.get(r[6])
        if not b or r[6] in TESTED or len(b["foot"]) != 1 or b["use"] != "1_residential":
            continue
        ups = [q["up"] or 0 for q in b["parts"]]
        rr = sorted(runs(b["foot"][0][0]), reverse=True)
        if ups and 4 <= max(ups) <= 8 and rr and 7 <= rr[0] <= 20 and (len(rr) < 2 or rr[1] < 0.6 * rr[0]):
            pool.append((r[6], f"{r[2].title()} {r[3]}", r[4], r[5]))   # one long front only: fewer corners
    random.seed(seed)
    tried, kept = [], []
    for ref, addr, barri, district in random.sample(pool, min(n, len(pool))):
        row = {"ref": ref, "address": addr, "barri": barri, "district": district}
        try:
            photo(ref)
            r = subprocess.run([PY, str(HERE / "facade.py"), ref, "straighten"], capture_output=True, text=True)
            st = json.load(open(FACADES / ref / "straight.json", encoding="utf-8"))
            row.update(lens_k=st["lens_k"], vertical=st["vertical_share"], horizontal=st["horizontal_share"],
                       width_px=st["win"][1] - st["win"][0], sky_top=round(roof_in_photo(ref), 2))
            why = [w for w, bad in (("weak verticals", row["vertical"] < 0.25), ("weak horizontals", row["horizontal"] < 0.15),
                                    ("strong lens correction", abs(row["lens_k"]) > 0.2), ("narrow frame", row["width_px"] < 400),
                                    ("no roofline in the photo", row["sky_top"] < 0.30)) if bad]
            row["kept"], row["why_not"] = not why, why
        except (SystemExit, Exception) as e:
            row["kept"], row["why_not"] = False, [str(e)[:80]]
        tried.append(row)
        print("%s %-32s %s" % ("KEEP" if row["kept"] else "    ", addr[:32], ", ".join(row["why_not"]) or
                                "verticals %.2f horizontals %.2f k %.2f sky %.2f" % (row["vertical"], row["horizontal"], row["lens_k"], row["sky_top"])), flush=True)
        if row["kept"]:
            kept.append(row)
    (FACADES / "runs").mkdir(parents=True, exist_ok=True)
    json.dump(tried, open(FACADES / "runs" / f"{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if kept:                                                 # contact sheet of the kept ones (private)
        thumbs = []
        for row in kept:
            im = cv2.imread(str(FACADES / row["ref"] / "straight.jpg"))
            im = cv2.resize(im, (int(im.shape[1] * 500 / im.shape[0]), 500))
            cv2.putText(im, row["address"][:28], (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            thumbs.append(im)
        (FACADES / "sheets").mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(FACADES / "sheets" / f"{name}_PRIVATE.jpg"), np.hstack(thumbs), [cv2.IMWRITE_JPEG_QUALITY, 80])
    print("kept %d of %d" % (len(kept), len(tried)))


# ======================================================================================================================
# PARSE TEST: the A03 facade-parsing model test, rejected; kept for the record (was parse_test.py)
# NOMAD - A03 test: a pretrained facade PARSING model on our three buildings (Alvaro, 12 Nov 2026).
#
# What is tested, in plain words
#   Today's method asks a detector (Grounding DINO) "where are the windows?" and finds the top of the building by
#   looking for white sky. A PARSING model instead names EVERY pixel of the photo: sky, wall, window, door, tree...
#   We take one such model as it comes (no training) and ask three questions on each straightened photo:
#     1. ROOFLINE: where does the building end and the sky begin?  (Font de Canyelles failed here: its sky is blue)
#     2. NATURE:   which part of the facade is hidden behind trees and plants?
#     3. RHYTHM:   from the windows it can see, can we rebuild the facade's grid of columns and floors, and say what is
#                  most likely behind the trees (a window where the column and the floor say there should be one)?
#   Each answer is compared with what today's method found (facade.json), and drawn in one picture per building.
#
# Model: OneFormer, Swin-L, trained on ADE20K (SHI-Labs; code and weights MIT), run with Hugging Face transformers.
# It knows 150 kinds of things; we group the ones that matter on a facade (GROUPS below).
#
# Run from the repo root (GPU environment):
#   .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade_tools.py" parse-test
# Out per building, in Alvaro's files/3_facade/output/<ref>/ (git-ignored):
#   parse_labels.png   the label map only (our own drawing, no photo pixels)
#   parse_PRIVATE.jpg  the label map over the photo (private: Catastro photo)
#   parse.json         the numbers
# and a summary: Alvaro's files/3_facade/output/parse_test.json
# ======================================================================================================================

MODEL = "shi-labs/oneformer_ade20k_swin_large"
PARSE_BUILDINGS = {"9331705DF2893A": "Av. Diagonal 413", "0006311DF3800E": "Pl. Sortidor 4", "1282436DF3818C": "Font de Canyelles 78"}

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
    import torch                                             # only this command needs PyTorch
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
    import torch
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


def parse_test():
    dev, proc, model, group_of = load()
    summary = {}
    for ref, name in PARSE_BUILDINGS.items():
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


# ======================================================================================================================
# THE COMMANDS
# ======================================================================================================================

def marks(ref, path, source=None):
    source = source or "a person's marks on the photo, %s" % date.today().isoformat()
    m = read_marks(ref, path)
    print("read: %d openings (blue), %d balconies (red), %d ground floor accesses (green boxes), %d floor lines (yellow), "
          "%d edges (green lines) %s, mirror line (beige) %s" % (len(m["openings"]), len(m["balconies"]), len(m["accesses"]),
                                                                 len(m["floor_rows"]), len(m["edge_cols"]), m["edge_cols"], m["mirror_cols"]))
    corr = checked()["corrections"].get(ref) or {"ref": ref}
    src = "%s (marks lined up with straight.jpg: %d features, %.1f px off)" % (source, m["line_up"]["features"], m["line_up"]["error_px"])
    if len(m["edge_cols"]) == 2:
        corr["edges_px"] = {"value": m["edge_cols"], "source": src}
    if len(m["mirror_cols"]) == 1:
        corr["mirror_px"] = {"value": m["mirror_cols"][0], "source": src + "; the facade's mirror line, column in straight.jpg"}
        if len(m["edge_cols"]) == 1:                        # one edge drawn: exactly there (not searched by colour)
            corr["one_edge"] = {"value": {"side": "left" if m["edge_cols"][0] < m["mirror_cols"][0] else "right",
                                          "near_px": m["edge_cols"][0], "exact": True}, "source": src}
    if m["floor_rows"]:
        corr["floor_lines_px"] = {"value": m["floor_rows"], "source": src + "; rows in straight.jpg, lowest first"}
    if m["openings"] or m["balconies"] or m["accesses"]:
        corr["openings_px"] = {"value": [{"kind": "window", "box": b} for b in m["openings"]] + [{"kind": "balcony", "box": b} for b in m["balconies"]]
                               + [{"kind": "ground floor access", "box": b} for b in m["accesses"]],
                               "source": src + "; boxes [x0, y0, x1, y1] in straight.jpg"}
    save_corrections(ref, corr)
    show(ref, m, FACADES / ref / "marks_PRIVATE.jpg")
    print("written: corrections.json ->", ref)
    print("check picture:", FACADES / ref / "marks_PRIVATE.jpg")


def score_all(refs):
    refs = refs or sorted(checked()["reference_answers"])
    out = [score(r) for r in refs]
    json.dump(out, open(FACADES / "score.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def batch(name, refs):
    res = []
    (FACADES / "runs").mkdir(parents=True, exist_ok=True)
    for ref in refs:
        r = batch_one(ref)
        res.append(r)
        print("%s %s: %s (%d s)" % (ref, r.get("address", ""), r.get("error") or "%d floors, %.1f x %.1f m, scales agree %s"
                                    % (r["floors"], r["width_m"], r["height_m"], r["scales_agree"]), r["seconds"]), flush=True)
        json.dump(res, open(FACADES / "runs" / f"{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


COMMANDS = {
    "fetch":   lambda a: fetch(a[0] if a else "9331705DF2893A"),
    "marks":   lambda a: marks(a[0], a[1], a[2] if len(a) > 2 else None),
    "overlay": lambda a: [overlay(r) for r in a],
    "score":   lambda a: score_all(a),
    "batch":   lambda a: batch(a[0], a[1:]),
    "screen":  lambda a: screen(a[0], int(a[1]), int(a[2]) if len(a) > 2 else 1),
    "parse-test": lambda a: parse_test(),
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]](sys.argv[2:])
