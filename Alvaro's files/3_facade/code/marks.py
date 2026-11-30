"""MARKS: a person's boxes and lines, drawn on any picture of a building's straightened photo, become checked facts.

    python 3_facade/code/marks.py <ref> <marked picture> ["who, date, what"]

A24 (Alvaro on Diagonal 411: "i attach my boxes for reference, please look into it and adapt the facade"). The marked
picture can be a screenshot of any step picture (step 3, 4 or 6), at any size: it is lined up with the building's
straightened photo (output/<ref>/straight.jpg) by the features both share (SIFT, a scale and a shift, no turn: the step
pictures are crops of it), and the marks are read by their colour:

    blue          an opening (window or door: a door over a balcony becomes a balcony door in the drawing)
    red           a balcony
    yellow        a floor line (a horizontal line)
    bright green  an edge of the building (a vertical line)

They are written to 3_facade/input/corrections/<ref>.json (in straight.jpg pixels, with their source), where facade.py
reads them: edges_px, floor_lines_px, openings_px. A picture of the marks back on the photo is saved for checking
(output/<ref>/marks_PRIVATE.jpg: made from the Catastro photo, private use only).
"""
import json
import sys
from datetime import date
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]                  # "Alvaro's files"
FACADES = ROOT / "3_facade" / "output"
CORR = ROOT / "3_facade" / "input" / "corrections"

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


if __name__ == "__main__":
    ref, path = sys.argv[1], sys.argv[2]
    source = sys.argv[3] if len(sys.argv) > 3 else "a person's marks on the photo, %s" % date.today().isoformat()
    m = read_marks(ref, path)
    print("read: %d openings (blue), %d balconies (red), %d ground floor accesses (green boxes), %d floor lines (yellow), "
          "%d edges (green lines) %s, mirror line (beige) %s" % (len(m["openings"]), len(m["balconies"]), len(m["accesses"]),
                                                                 len(m["floor_rows"]), len(m["edge_cols"]), m["edge_cols"], m["mirror_cols"]))
    p = CORR / f"{ref}.json"
    corr = json.load(open(p, encoding="utf-8")) if p.exists() else {"ref": ref}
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
    p.parent.mkdir(parents=True, exist_ok=True)
    json.dump(corr, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    show(ref, m, FACADES / ref / "marks_PRIVATE.jpg")
    print("written:", p)
    print("check picture:", FACADES / ref / "marks_PRIVATE.jpg")
