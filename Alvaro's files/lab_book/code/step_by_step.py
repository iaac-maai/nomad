"""NOMAD - one building, every step of the facade method in pictures (Alvaro, A13).

  0 which building: the Catastro footprint, its sides, floors and LiDAR heights, and the neighbour it is compared with
  1 the Catastro photo              2 straightened              3 the building's edges: where the roofline steps
  4 what the detector found         5 floor types and the typical floor's openings (analyse)
  6 the drawing over the photo      7 the drawn and labelled elevation

Run from the repo root after the building has been read, analysed and drawn (facade.py <ref>; facade.py <ref> draw) and
its overlay made (overlay.py <ref>):
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/step_by_step.py" <name> <ref> [<neighbour ref>]
Out:
  Alvaro's files/3_facade/output/sheets/<name>_PRIVATE.jpg   steps 0-7 (Catastro photo: private use only, stays here)
  Alvaro's files/lab_book/figures/<name>_map.png             step 0 only (Catastro + LiDAR: no photo), for the notebook
  Alvaro's files/lab_book/figures/<name>_elevation.png       step 7 only (NOMAD's drawing), for the notebook
"""
import gzip
import json
import math
import shutil
import sys
from pathlib import Path

import cv2
import matplotlib
import numpy as np
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as Poly

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
sys.path.insert(0, str(MINE / "3_facade" / "code"))
FACADES = MINE / "3_facade" / "output"                      # one folder per building
PHOTOS = MINE / "private" / "catastro_facade_photos"        # private use only
INPUT = MINE / "3_facade" / "input"
FIG = MINE / "lab_book" / "figures"
PAPER = "#F4F4F1"
INK = "#222222"


def load(ref):
    return json.load(open(FACADES / ref / "facade.json", encoding="utf-8"))


def lidar_top(x0, y0, x1, y1):
    """the LiDAR top height (m above sea level) on a 1 m grid over the box, from the tiles in 3_facade/input/lidar/grid"""
    out = np.full((int(y1 - y0), int(x1 - x0)), np.nan)
    for e in range(int(x0 // 1000), int(x1 // 1000) + 1):
        for n in range(int(y0 // 1000), int(y1 // 1000) + 1):
            p = INPUT / "lidar/grid" / ("%03d%03d.npz" % (e, n - 4000))
            if not p.exists():
                continue
            top = np.load(p)["top"]
            for j in range(out.shape[0]):
                y = int(y0) + j
                if n * 1000 <= y < n * 1000 + 1000:
                    xs = np.arange(int(x0), int(x0) + out.shape[1])   # exactly one per column of the grid
                    ok = (xs >= e * 1000) & (xs < e * 1000 + 1000)
                    out[j, ok] = top[xs[ok] - e * 1000, y - n * 1000]
    return out


def step0_map(ax, ref, other):
    """Step 0: the building in the Catastro (parts by floors), its street sides checked with the LiDAR, the neighbour."""
    B = json.load(gzip.open(INPUT / "catastro/buildings.json.gz", "rt", encoding="utf-8"))
    f = load(ref)
    pts = [p for poly in B[ref]["foot"] for p in poly[0]] + ([p for poly in B[other]["foot"] for p in poly[0]] if other else [])
    x0, y0 = min(p[0] for p in pts) - 12, min(p[1] for p in pts) - 12
    x1, y1 = max(p[0] for p in pts) + 12, max(p[1] for p in pts) + 12
    street_z = (f.get("lidar_front") or {}).get("street_z") or 0
    top = lidar_top(x0, y0, x1, y1) - street_z
    im = ax.imshow(top, origin="lower", extent=(x0, x0 + top.shape[1], y0, y0 + top.shape[0]), cmap="Greys", vmin=0, vmax=40, alpha=0.55)
    for r, b in B.items():                                   # the other buildings of the block, in outline
        if r[:7] == ref[:7] and r not in (ref, other):
            for poly in b["foot"]:
                ax.add_patch(Poly(poly[0], closed=True, fill=False, ec="#999999", lw=0.6))
    if other:
        for poly in B[other]["foot"]:
            ax.add_patch(Poly(poly[0], closed=True, fc="#C9D6E3", ec="#3B6A93", lw=1.2))
        c = np.mean([p for poly in B[other]["foot"] for p in poly[0]], 0)
        ax.text(c[0], c[1], "%s\n%s" % (load(other)["address"], other), ha="center", va="center", fontsize=7, color="#3B6A93")
    cmap = plt.get_cmap("YlOrBr")
    for p in B[ref]["parts"]:
        if p["poly"]:
            ring = p["poly"][0][0]
            ax.add_patch(Poly(ring, closed=True, fc=cmap(0.15 + 0.08 * (p["up"] or 0)), ec="#8A5A00", lw=0.6, alpha=0.9))
            c = np.mean(ring, 0)
            ax.text(c[0], c[1], str(p["up"]), ha="center", va="center", fontsize=7, color=INK)
    a, c = f["front"]
    ax.plot([a[0], c[0]], [a[1], c[1]], color="#C0392B", lw=3.5, solid_capstyle="butt", zorder=5)
    m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
    L = math.dist(a, c)
    nx, ny = -(c[1] - a[1]) / L, (c[0] - a[0]) / L
    cx, cy = np.mean(f.get("foot") or [p for poly in B[ref]["foot"] for p in poly[0]], 0)
    if (cx - m[0]) * nx + (cy - m[1]) * ny > 0:
        nx, ny = -nx, -ny
    lf = f.get("lidar_front") or {}
    ax.annotate("street front read: %.2f m\nLiDAR facade top %.1f m" % (f["front_m"], lf.get("front_top_m") or f["height_m"]),
                xy=m, xytext=(m[0] + 9 * nx, m[1] + 9 * ny), fontsize=7.5, color="#C0392B", ha="center",
                arrowprops=dict(arrowstyle="-", color="#C0392B", lw=0.8))
    app = f.get("app") or {}
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    cb = plt.colorbar(im, ax=ax, fraction=0.035, pad=0.01); cb.set_label("LiDAR top above the street (m)", fontsize=7)
    cb.ax.tick_params(labelsize=6)
    ax.set_title("0  Which building: %s (%s)\nCatastro parts with their floors; red = the street front read; app: %s"
                 % (f["address"], ref, "3D city only (no empty premises)" if app.get("premises") == 0 else "%s premises" % app.get("premises")),
                 fontsize=8.5, loc="left")


def photo(ax, path, title, crop=None):
    ax.axis("off")
    if not Path(path).exists():
        ax.text(0.5, 0.5, "missing:\n%s" % Path(path).name, ha="center", va="center", fontsize=8, transform=ax.transAxes)
    else:
        img = plt.imread(str(path))
        if crop:
            img = img[crop[1]:crop[3], crop[0]:crop[2]]
        ax.imshow(img)
    ax.set_title(title, fontsize=8.5, loc="left")


def step3_edges(ax, ref):
    """Step 3: the straightened photo around the building, the roofline found in every column and the edges."""
    from facade import roof_rows_all                           # the same roofline the method uses (A13)
    f = load(ref)
    img = cv2.imread(str(FACADES / ref / "straight.jpg"))
    px = f["px"]
    l_, r_ = px["left"], px["right"]
    w = r_ - l_
    x0, x1 = max(0, l_ - w // 2), min(img.shape[1], r_ + w // 2)
    y0, y1 = max(0, px["y0c"] + px["top"] - 250), min(img.shape[0], px["y0c"] + px["base"] + 20)
    rows = roof_rows_all(img)
    ax.imshow(cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2RGB))
    xs = [x for x in range(x0, x1) if rows[x] is not None and y0 <= rows[x] < y1]
    ax.plot([x - x0 for x in xs], [rows[x] - y0 for x in xs], ".", ms=1.2, color="#F1C40F", label="roofline (first 25 rows that are not sky)")
    how = f.get("edges_how") or {}
    for x in how.get("not_the_building") or []:
        ax.axvline(x - x0, color="#C0392B", ls="--", lw=1.2)
        ax.text(x - x0, 15, "no step", color="#C0392B", fontsize=7, ha="center", va="top", backgroundcolor="white")
    by_person = (f.get("edges_from") or "").startswith("checked by a person")    # A24: edges a person drew
    for x in (l_, r_):
        ax.axvline(x - x0, color="#27AE60", lw=1.8)
        ax.text(x - x0, 40, "drawn by Alvaro" if by_person else "roofline steps", color="#27AE60", fontsize=7, ha="center", va="top",
                backgroundcolor="white")
    ax.axis("off")
    ax.set_title(("3  The building's edges. Green: the edges Alvaro drew (his marks, step 3m).\n" if by_person else
                  "3  The building's edges. Green: where the roofline (yellow) steps, chosen.\n") +
                 "Red dashed: the first pair tried, two lines inside the street front (no step).", fontsize=9, loc="left")


STEP_TITLES = {
    "1": "1  The Catastro photo (private use only)",
    "2": "2  Straightened: verticals and horizontals made straight, the whole width kept",
    "3m": "3m  Alvaro's marks read back on the photo (marks.py): blue opening,\nred balcony, yellow floor line, green edge",
    "4": "4  What the detector found between the edges\n(blue window, red balcony, orange door,\ngreen tree or shopfront, yellow floor lines)",
    "5": "5  Floor types (left) and the openings\nof each type's typical floor (right)",
    "6": "6  The drawing over the photo",
    "7": "7  The drawn and labelled elevation",
}


def steps(ref, other):
    """every step as (key, a function that draws it on an axis)"""
    d = FACADES / ref
    return [("0", lambda ax: step0_map(ax, ref, other)),
            ("1", lambda ax: photo(ax, PHOTOS / f"{ref}.jpg", STEP_TITLES["1"])),
            ("2", lambda ax: photo(ax, d / "straight.jpg", STEP_TITLES["2"])),
            ("3", lambda ax: step3_edges(ax, ref)),
            *([("3m", lambda ax: photo(ax, d / "marks_PRIVATE.jpg", STEP_TITLES["3m"]))] if (d / "marks_PRIVATE.jpg").exists() else []),
            ("4", lambda ax: photo(ax, d / "check_PRIVATE.jpg", STEP_TITLES["4"])),
            ("5", lambda ax: photo(ax, d / "analysis_PRIVATE.jpg", STEP_TITLES["5"])),
            ("6", lambda ax: photo(ax, d / "overlay_PRIVATE.jpg", STEP_TITLES["6"])),
            ("7", lambda ax: photo(ax, d / "elevation.png", STEP_TITLES["7"]))]


def sheet(name, ref, other):
    f = load(ref)
    d = FACADES / ref
    out_dir = FACADES / "sheets" / name                     # each step on its own, large (private: made from the photo)
    out_dir.mkdir(parents=True, exist_ok=True)
    for key, draw in steps(ref, other):
        fig, ax = plt.subplots(figsize=(10, 10), dpi=120)
        fig.patch.set_facecolor(PAPER)
        draw(ax)
        fig.savefig(out_dir / f"step{key}_PRIVATE.jpg", facecolor=PAPER, bbox_inches="tight", pil_kwargs={"quality": 90})
        plt.close(fig)
    print(out_dir, "(steps 0-7, one picture each)")
    # all the steps on one sheet: two columns, four rows
    st_ = steps(ref, other)
    rows_ = (len(st_) + 1) // 2                                # A24: a fifth row when a person's marks are a step
    fig = plt.figure(figsize=(16, 30 * rows_ / 4), dpi=100)
    fig.patch.set_facecolor(PAPER)
    gs = fig.add_gridspec(rows_, 2, height_ratios=[0.8] + [1.15] * (rows_ - 2) + [1.25], hspace=0.14, wspace=0.22, top=0.88)
    for (key, draw), i in zip(st_, range(2 * rows_)):
        draw(fig.add_subplot(gs[i // 2, i % 2]))
    fs = f.get("floor_rule") or {}
    m3 = json.load(open(d / "openings.json", encoding="utf-8")).get("model3d") or {}   # A14: the drawing on NOMAD's 3D model
    fig.suptitle("%s (%s): the facade method step by step\nmeasured: street front %.2f m (Catastro), height %.1f m (LiDAR), ground floor %.2f m, "
                 "upper floors %.2f m, 3 %% scale check %s%s" % (f["address"], ref, f["facade_m"], f["height_m"], fs.get("ground_m", float("nan")),
                                                                 fs.get("upper_m", float("nan")), "passed" if f.get("scales_agree") else "NOT passed",
                                                                 "\ndrawn on NOMAD's 3D model: %.2f x %.1f m (5 m ground floor + 3 m per upper floor)"
                                                                 % (m3["width_m"], m3["height_m"]) if m3 else ""),
                 fontsize=14, x=0.02, ha="left", y=0.94)
    out = FACADES / "sheets" / f"{name}_PRIVATE.jpg"
    fig.savefig(out, facecolor=PAPER, bbox_inches="tight", pil_kwargs={"quality": 88})
    plt.close(fig)
    print(out)
    # the public parts, for the notebook: the map (Catastro + LiDAR) and NOMAD's drawing
    fig, ax = plt.subplots(figsize=(7, 6.5), dpi=120)
    fig.patch.set_facecolor(PAPER)
    step0_map(ax, ref, other)
    fig.savefig(FIG / f"{name}_map.png", facecolor=PAPER, bbox_inches="tight")
    plt.close(fig)
    shutil.copy2(d / "elevation.png", FIG / f"{name}_elevation.png")
    print(FIG / f"{name}_map.png", FIG / f"{name}_elevation.png", sep="\n")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    sheet(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
