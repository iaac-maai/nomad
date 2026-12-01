"""Alvaro Nomad Notebook: everything that makes the lab book, in one file. The entries are in experiments.json; this file
draws their figures and builds the page. Figures and page stay on this PC (git-ignored): they are made from the results,
and those are made from Catastro photos (private use only).

Run from the repo root with the GPU environment:
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" <command> ...

  figures   [a01 ...]                             each entry's figures, written once (name one to redraw it)
  notebook                                        the page lab_book/site/index.html from experiments.json + figures/
  compare   <name> <before folder> [...]          before / after on the three test buildings
  compare   <name> --refs <ref> [<ref> ...]       new buildings, photo | drawing
  elevations <name> <ref> [<ref> ...]             several buildings' elevations side by side
  pipeline  <name> <ref> [<ref> ...]              the whole method, building by building
  steps     <name> <ref> [<neighbour ref>]        one building, every step in pictures
  diagram                                         the facade pipeline in one picture -> figures/facade_pipeline.png

After every experiment: an entry in experiments.json, then `figures` and `notebook`.
Sheets with a photo go to 3_facade/output/sheets/*_PRIVATE.jpg; the notebook gets drawings only.
"""
import gzip
import html
import json
import math
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                              # noqa: E402
import numpy as np                                           # noqa: E402
from matplotlib.patches import FancyBboxPatch                # noqa: E402
from matplotlib.patches import Polygon as Poly               # noqa: E402
from PIL import Image                                        # noqa: E402

try:
    import cv2                                               # only `steps` needs OpenCV (the GPU environment)
except ImportError:
    cv2 = None

MINE = Path(__file__).resolve().parents[1]                   # Alvaro's files/
sys.path.insert(0, str(MINE / "3_facade" / "code"))                     # facade.py, for the roofline in `steps`
BOOK = MINE / "lab_book"
SITE = BOOK / "site"                                         # the page (local)
FIG = BOOK / "figures"                                       # the notebook's figures (local)
FACADES = MINE / "3_facade" / "output"                         # one folder per building (local)
HISTORY = FACADES / "history"                                # 'before' results kept from earlier entries
SHEETS = FACADES / "sheets"                                  # the sheets with photos (private)
PHOTOS = MINE / "private" / "catastro_facade_photos"         # Catastro photos: private use only
INPUT = MINE / "3_facade" / "input"
PAPER = "#F4F4F1"


# ======================================================================================================================
# FIGURES: each entry's figures, written once (was make_figures.py)
# Alvaro Nomad Notebook - the figures, made from Alvaro's result files (Alvaro's files/3_facade/output/).
#
# Only NOMAD's own drawings go into the notebook: never the Catastro photo or any *_PRIVATE.jpg (private use only).
# Run from the repo root after every experiment, then build the page:
#   .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" figures
#   .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" notebook
# Out: Alvaro's files/lab_book/figures/*.png
# ======================================================================================================================




def side_by_side(out, pictures):
    """pictures = [(png path, title), ...] -> one figure, the pictures next to each other."""
    fig, axes = plt.subplots(1, len(pictures), figsize=(6 * len(pictures), 8), dpi=130)
    fig.patch.set_facecolor(PAPER)
    for ax, (png, title) in zip(axes, pictures):
        ax.imshow(plt.imread(png))
        ax.set_title(title, fontsize=11, loc="left")
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(FIG / out, facecolor=PAPER)
    plt.close(fig)
    print("figure", out)


def a01():
    """A01: the two facades reproduced, and what transformers 5.x did to Diagonal 413."""
    d413, s4 = FACADES / "9331705DF2893A", FACADES / "0006311DF3800E"
    shutil.copy2(d413 / "elevation.png", FIG / "a01_diagonal413_elevation.png")
    shutil.copy2(s4 / "elevation.png", FIG / "a01_sortidor4_elevation.png")
    print("figure a01_diagonal413_elevation.png, a01_sortidor4_elevation.png")
    tf5 = HISTORY / "facade_tf5/9331705DF2893A/elevation.png"
    if tf5.exists():
        side_by_side("a01_transformers_4_vs_5.png", [(tf5, "transformers 5.22: 2 balcony doors per floor"),
                                                     (d413 / "elevation.png", "transformers 4.57: 5 per floor, as the building")])


def a02():
    """A02: what each photo covers after straightening (a silhouette, no photo pixels), the old frame (as wide as the
    photo's bottom row) and the facade's edges chosen with the Catastro width."""
    import json
    names = {"9331705DF2893A": "Av. Diagonal 413", "0006311DF3800E": "Pl. Sortidor 4", "1282436DF3818C": "Font de Canyelles 78"}
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.5), dpi=130)
    fig.patch.set_facecolor(PAPER)
    for ax, (ref, name) in zip(axes, names.items()):
        d = FACADES / ref
        mask = plt.imread(d / "straight_mask.png")
        st = json.load(open(d / "straight.json", encoding="utf-8"))
        f = json.load(open(d / "facade.json", encoding="utf-8"))
        ax.imshow(mask, cmap="Greys", vmin=-1, vmax=3)              # grey = the photo reaches here, white = nothing
        x0, x1 = st["win"]
        ax.axvspan(x0, x1, color="#2C5D8F", alpha=0.12, lw=0)
        top = f["px"]["top"] + max(0, 0)
        for x in (f["px"]["left"], f["px"]["right"]):
            ax.axvline(x, color="#C4473A", lw=1.6)
        cov = f.get("cover") or {}
        ax.set_title(f"{name}\nfacade edges (red) {f['facade_m']:.1f} m (Catastro); photo covers "
                     f"{100 * cov.get('street', 1):.0f} % of it at the street", fontsize=9, loc="left")
        ax.axis("off")
    fig.text(0.01, 0.02, "Grey: the part of the straightened frame the Catastro photo reaches. Blue band: the old frame "
             "(as wide as the photo's bottom row). Red: the facade's edges chosen so its width is the Catastro street front.",
             fontsize=8)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(FIG / "a02_photo_cover.png", facecolor=PAPER)
    plt.close(fig)
    print("figure a02_photo_cover.png")
    shutil.copy2(FACADES / "1282436DF3818C/elevation.png", FIG / "a02_font_de_canyelles_elevation.png")
    print("figure a02_font_de_canyelles_elevation.png")


def a03():
    """A03: the parsing model's label maps (our drawing, no photo pixels): sky, facade, nature, the roofline (yellow),
    the detector's windows (white) and the windows predicted behind nature from the rhythm (red)."""
    refs = [("9331705DF2893A", "Av. Diagonal 413"), ("0006311DF3800E", "Pl. Sortidor 4"), ("1282436DF3818C", "Font de Canyelles 78")]
    side_by_side("a03_parsing_three_buildings.png",
                 [(FACADES / r / "parse_labels.png", n) for r, n in refs])


def a04():
    """A04: Font de Canyelles 78 after the blue-sky roofline and the sloping street (NOMAD's drawing)."""
    shutil.copy2(FACADES / "1282436DF3818C/elevation.png", FIG / "a04_font_de_canyelles_elevation.png")
    print("figure a04_font_de_canyelles_elevation.png")


FIGURES = {"a01": ["a01_diagonal413_elevation.png", "a01_sortidor4_elevation.png", "a01_transformers_4_vs_5.png"],
           "a02": ["a02_photo_cover.png", "a02_font_de_canyelles_elevation.png"],
           "a03": ["a03_parsing_three_buildings.png"], "a04": ["a04_font_de_canyelles_elevation.png"]}


# ======================================================================================================================
# NOTEBOOK: the page site/index.html (was build_notebook.py)
# Alvaro Nomad Notebook - build the notebook page (Alvaro's files/lab_book/site/index.html) from
# Alvaro's files/lab_book/experiments.json and Alvaro's files/lab_book/figures/.
#
# Same format as Bhavini's NOMAD Lab Book (Bhavini's files/code/src/book/build_book.py): one sheet per experiment with
# question, what we did, result, what we learned, decision and figures. Entries are numbered A01, A02, ... and say which
# of Bhavini's entries (E..) they build on. Numbers written as {name} are filled from Alvaro's result files (metrics()
# below), so the notebook always shows the latest run.
# Run from the repo root after every experiment:
#   .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" figures
#   .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" notebook
# ======================================================================================================================

for book in ("Bhavini's files/lab_book/code", "Bhavini's files/code/src/book"):   # today's main, then the older layout
    sys.path.insert(0, str(MINE.parent / book))
from build_book import CSS                                 # the same look as Bhavini's lab book  # noqa: E402

# short names for the buildings, used in {name} placeholders, e.g. {d413_ground}
NOTEBOOK_BUILDINGS = {"d413": "9331705DF2893A", "s4": "0006311DF3800E"}


def metrics():
    """Numbers from the facade results: per building ground / upper floor height, top floor, LiDAR top, openings."""
    m = {}
    for short, ref in NOTEBOOK_BUILDINGS.items():
        p = FACADES / ref / "openings.json"
        f = FACADES / ref / "facade.json"
        if not (p.exists() and f.exists()):
            continue
        o, fa = json.load(open(p, encoding="utf-8")), json.load(open(f, encoding="utf-8"))
        o = o.get("measured", o)                  # A14: the numbers measured on the photo (A01 quotes them)
        lines = o["floor_lines_m"]
        upper = lines[2] - lines[1] if len(lines) > 2 else 0
        m[f"{short}_ground"] = f"{lines[1]:.2f}".replace(".", ",")
        m[f"{short}_upper"] = f"{upper:.2f}".replace(".", ",")
        m[f"{short}_top"] = f"{lines[-1] + upper:.2f}".replace(".", ",")
        m[f"{short}_lidar"] = f"{o['height_m']:.2f}".replace(".", ",")
        m[f"{short}_width"] = f"{o['facade_m']:.1f}".replace(".", ",")
        m[f"{short}_openings"] = str(sum(1 for x in o["openings"] if x["kind"] != "balcony"))
        m[f"{short}_balconies"] = str(sum(1 for x in o["openings"] if x["kind"] == "balcony"))
        m[f"{short}_scales"] = fa["check"].split("scale ")[-1]
    return m


def fill(text, m):
    for k, v in m.items():
        text = text.replace("{" + k + "}", v)
    return html.escape(text)


def figure_html(eid, n, name, cap):
    src = f"figures/{name}"
    return (f'<figure><a href="{src}" target="_blank" rel="noopener"><img src="{src}" alt="{html.escape(cap)}" loading="lazy"></a>'
            f'<figcaption><span>Fig. {eid}.{n}</span>{html.escape(cap)}</figcaption></figure>')


def entry(e, m):
    figs = [figure_html(e["id"], i + 1, f[0], f[1]) for i, f in enumerate(e["figures"]) if (BOOK / "figures" / f[0]).exists()]
    # a list of points; a single text is one point (A12-A13 were written as text and printed letter by letter)
    li = lambda xs: "<ul>" + "".join(f"<li>{fill(x, m)}</li>" for x in ([xs] if isinstance(xs, str) else xs)) + "</ul>"
    builds_on = f'<div><h3>Builds on</h3><p style="margin:0">{html.escape(e["builds_on"])}</p></div>' if e.get("builds_on") else ""
    return f"""
<article class="sheet" id="{e['id'].lower()}">
  <div class="block"><div class="id">{e['id']}</div><div><b>Stage</b>{html.escape(e['stage'])}</div><div><b>Date</b>{e['date']}</div></div>
  <div class="body">
    <h2>{fill(e['title'], m)}</h2>
    <p class="q">{fill(e['question'], m)}</p>
    {builds_on}
    <div><h3>What we did</h3>{li(e['did'])}</div>
    {figs[0] if figs else ''}
    <div><h3>Result</h3><div class="result">{fill(e['result'], m)}</div></div>
    {('<div class="two">' + ''.join(figs[1:]) + '</div>') if len(figs) > 1 else ''}
    <div><h3>What we learned</h3>{li(e['learned'])}</div>
    <div><h3>Decision</h3><p class="decision">{fill(e['decision'], m)}</p></div>
  </div>
</article>"""


def notebook():
    data = json.load(open(BOOK / "experiments.json", encoding="utf-8"))
    ex, m = data["experiments"], metrics()
    (SITE / "figures").mkdir(parents=True, exist_ok=True)
    used = [f[0] for e in ex for f in e["figures"]]
    for name in used:
        if (BOOK / "figures" / name).exists():
            shutil.copy2(BOOK / "figures" / name, SITE / "figures" / name)
    nav = "".join(f'<a href="#{e["id"].lower()}"><span>{e["id"]}</span><span>{html.escape(e["title"])}</span></a>' for e in ex)
    page = f"""<meta charset="utf-8">
<title>Alvaro Nomad Notebook</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700&family=JetBrains+Mono:wght@400;600&family=Public+Sans:wght@400;600&display=swap">
<style>{CSS}</style>
<div class="wrap">
  <header class="book">
    <span class="eyebrow">IAAC · Master in AI for Architecture · Barcelona</span>
    <h1>Alvaro Nomad Notebook</h1>
    <p class="lede">{html.escape(data["about"])}</p>
    <div class="meta"><span>{len(ex)} experiments</span><span>{len([u for u in used if (BOOK / 'figures' / u).exists()])} figures</span><span>updated {date.today().isoformat()}</span><span>Alvaro · carries on from Bhavini's NOMAD Lab Book</span></div>
  </header>
  <nav class="index" aria-label="Experiments"><div class="h">Sheets</div>{nav}</nav>
  <main>{''.join(entry(e, m) for e in ex)}</main>
  <footer>Built by Alvaro's files/lab_book/lab_book.py notebook from Alvaro's files/lab_book/experiments.json. Figures: lab_book.py figures. Facade photos: Dirección General del Catastro (private use only, never shown here); heights: ICGC LiDAR (CC BY 4.0); detector: Grounding DINO base (Apache-2.0).</footer>
</div>
"""
    (SITE / "index.html").write_text(page, encoding="utf-8")
    missing = sorted(set(re.findall(r"\{([a-z0-9_]+)\}", page)))
    print(f"notebook: {len(ex)} experiments, {len(used)} figures -> {SITE / 'index.html'}")
    if missing:
        print("  ! numbers not found:", missing)


# ======================================================================================================================
# COMPARE: before / after, side by side (was compare.py)
# NOMAD - side by side, for Alvaro to validate (Alvaro's notebook, A05 on).
#
# Two uses, from the repo root:
#   1. Before / after a change, on the three test buildings:
#        .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" compare <name> <before folder> [<before folder> ...]
#      e.g. lab_book.py compare a05_grid facade_a01 facade_a05_before
#      Each building's 'before' drawing comes from the first folder (under Alvaro's files/3_facade/output/history/) that has it, as
#      <folder>/<ref>/elevation.png or <folder>/<ref>_elevation.png; 'after' is 3_facade/output/<ref>/elevation.png.
#   2. New buildings, photo | drawing:
#        .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" compare <name> --refs <ref> [<ref> ...]
# Out:
#   3_facade/output/sheets/<name>_PRIVATE.jpg               with the photo (Catastro, private use only: stays on this computer)
#   lab_book/figures/<name>.png              without the photo (NOMAD's drawings only), for the notebook
# ======================================================================================================================


COMPARE_BUILDINGS = {"9331705DF2893A": "Av. Diagonal 413", "0006311DF3800E": "Pl. Sortidor 4", "1282436DF3818C": "Font de Canyelles 78"}


def before_of(ref, folders):
    for f in folders:
        for p in (HISTORY / f / ref / "elevation.png", HISTORY / f / f"{ref}_elevation.png"):
            if p.exists():
                return p, f
    return None, None


def name_of(ref):
    p = FACADES / ref / "facade.json"
    return json.load(open(p, encoding="utf-8"))["address"] if p.exists() else ref


def compare_sheet(name, rows, with_photo):
    """rows = [(title, [(picture path or None, caption), ...]), ...]"""
    cols = max(len(r[2]) for r in rows) + (1 if with_photo else 0)          # rows are (ref, title, panels)
    fig, axes = plt.subplots(len(rows), cols, figsize=(5.2 * cols, 6.2 * len(rows)), dpi=110, squeeze=False)
    fig.patch.set_facecolor(PAPER)
    for row, (ref, title, panels) in zip(axes, rows):
        panels = ([(FACADES / ref / "facade_photo_m.jpg", f"{title}: photo (Catastro, private)")] if with_photo else []) + panels
        for ax in row:
            ax.axis("off")
        for ax, (p, t) in zip(row, panels):
            ax.set_title(t, fontsize=10, loc="left")
            if p and Path(p).exists():
                ax.imshow(plt.imread(p))
    fig.tight_layout()
    out = SHEETS / f"{name}_PRIVATE.jpg" if with_photo else FIG / f"{name}.png"
    fig.savefig(out, facecolor=PAPER)
    plt.close(fig)
    print(out)


# ======================================================================================================================
# ELEVATIONS: several buildings' elevations side by side (was elevations_sheet.py)
# NOMAD - several buildings' elevations side by side, for the notebook (Alvaro, A14).
#
# Run from the repo root after drawing the buildings (facade.py <ref> draw):
#   .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" elevations <name> <ref> [<ref> ...]
# Out: Alvaro's files/lab_book/figures/<name>.png (NOMAD's drawings only: no photo, so it can go in the notebook)
# ======================================================================================================================

ELEVATIONS_PAPER = (244, 244, 241)


def elevations_sheet(name, refs, height=900):
    tiles = []
    for ref in refs:
        im = Image.open(FACADES / ref / "elevation.png").convert("RGB")
        tiles.append(im.resize((round(im.width * height / im.height), height), Image.LANCZOS))
    out = Image.new("RGB", (sum(t.width for t in tiles) + 20 * (len(tiles) - 1), height), ELEVATIONS_PAPER)
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width + 20
    out.save(FIG / f"{name}.png")
    print(FIG / f"{name}.png")


# ======================================================================================================================
# PIPELINE SHEET: the whole method, building by building (was pipeline_sheet.py)
# NOMAD - the whole facade method on one sheet, building by building (Alvaro, A11):
#   1 the Catastro photo  2 straightened  3 what the detector found (check picture)  4 the drawing over the photo
#   5 the drawn and labelled elevation.
# Run from the repo root after drawing the buildings and making their overlays (facade_tools.py overlay):
#   .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" pipeline <name> <ref> [<ref> ...]
# Out:
#   Alvaro's files/3_facade/output/sheets/<name>_PRIVATE.jpg   all five steps (Catastro photos: private use only, stays on this computer)
#   Alvaro's files/lab_book/figures/<name>.png  step 5 only (NOMAD's drawings), for the notebook
# ======================================================================================================================


STEPS = [("1 Catastro photo", lambda r: PHOTOS / f"{r}.jpg"),
         ("2 straightened", lambda r: FACADES / r / "straight.jpg"),
         ("3 what the detector found", lambda r: FACADES / r / "check_PRIVATE.jpg"),
         ("4 the drawing over the photo", lambda r: FACADES / r / "overlay_PRIVATE.jpg"),
         ("5 drawn and labelled elevation", lambda r: FACADES / r / "elevation.png")]


def address(ref):
    return json.load(open(FACADES / ref / "facade.json", encoding="utf-8"))["address"]


def pipeline_sheet(name, refs, steps, out, width_per=4.2, height_per=5.4):
    fig, axes = plt.subplots(len(refs), len(steps), figsize=(width_per * len(steps), height_per * len(refs)), dpi=110, squeeze=False)
    fig.patch.set_facecolor(PAPER)
    for row, ref in zip(axes, refs):
        for ax, (title, path) in zip(row, steps):
            ax.axis("off")
            p = path(ref)
            if p.exists():
                ax.imshow(plt.imread(p))
            ax.set_title(f"{address(ref)}: {title}" if title.startswith(("1", "5")) and len(steps) > 1 else title, fontsize=9, loc="left")
    fig.tight_layout()
    fig.savefig(out, facecolor=PAPER)
    plt.close(fig)
    print(out)


# ======================================================================================================================
# STEP BY STEP: one building, every step in pictures (was step_by_step.py)
# NOMAD - one building, every step of the facade method in pictures (Alvaro, A13).
#
#   0 which building: the Catastro footprint, its sides, floors and LiDAR heights, and the neighbour it is compared with
#   1 the Catastro photo              2 straightened              3 the building's edges: where the roofline steps
#   4 what the detector found         5 floor types and the typical floor's openings (analyse)
#   6 the drawing over the photo      7 the drawn and labelled elevation
#
# Run from the repo root after the building has been read, analysed and drawn (facade.py <ref>; facade.py <ref> draw) and
# its overlay made (facade_tools.py overlay <ref>):
#   .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" steps <name> <ref> [<neighbour ref>]
# Out:
#   Alvaro's files/3_facade/output/sheets/<name>_PRIVATE.jpg   steps 0-7 (Catastro photo: private use only, stays here)
#   Alvaro's files/lab_book/figures/<name>_map.png             step 0 only (Catastro + LiDAR: no photo), for the notebook
#   Alvaro's files/lab_book/figures/<name>_elevation.png       step 7 only (NOMAD's drawing), for the notebook
# ======================================================================================================================


STEP_INK = "#222222"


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
            ax.text(c[0], c[1], str(p["up"]), ha="center", va="center", fontsize=7, color=STEP_INK)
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
    "3m": "3m  Alvaro's marks read back on the photo (facade_tools.py marks): blue opening,\nred balcony, yellow floor line, green edge",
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


def step_sheet(name, ref, other):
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


# ======================================================================================================================
# DIAGRAM: the facade pipeline in one picture (was pipeline_diagram.py)
# NOMAD - the facade pipeline in one diagram: every source (with its licence), the input script, the five steps of
# facade.py with their functions, the files each step writes, and where the results go (Alvaro, notebook A23).
#
# Run from the repo root:
#   .venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" diagram
# Out: Alvaro's files/lab_book/figures/facade_pipeline.png (and .pdf). Only names, files and functions: no photo.
# ======================================================================================================================


DIAGRAM_PAPER = "#F7F6F2"
DIAGRAM_INK = "#1F2328"
MUTED = "#5B6470"

# what each colour means (fill, edge)
KIND = {
    "open": ("#E3EEF9", "#2F6DB5"),       # open data, with a licence that allows publishing transformed results
    "private": ("#FBE4E1", "#C0392B"),    # private use only: stays on this computer
    "person": ("#FFF1D6", "#C98A0B"),     # checked by a person (Alvaro)
    "model": ("#EEE6F7", "#7A4FB0"),      # models and libraries
    "code": ("#E7F3EA", "#2E7D4F"),       # NOMAD's own Python code
    "out": ("#FFFFFF", "#6B7280"),        # files NOMAD writes
    "no": ("#F1F1F1", "#9AA0A6"),         # not used
}

COLS = [  # (x of the column's left edge, width, title)
    (0.2, 4.6, "1  SOURCES"),
    (5.3, 4.4, "2  INPUTS  ·  facade_tools.py fetch"),
    (10.2, 6.4, "3  THE METHOD  ·  3_facade/code/facade.py"),
    (17.1, 4.5, "4  OUTPUTS  ·  3_facade/output/<ref>/"),
    (22.1, 4.7, "5  WHERE IT GOES"),
]


LINE, TOP_PAD, BOTTOM_PAD, GAP = 0.33, 0.62, 0.22, 0.28
cursor = {}                                                 # each column's next free height


def box(ax, col, kind, title, lines, size=7.4, gap=GAP):
    """a box at the top of its column's free space, as tall as its text; returns (x0, y_mid, x1, y_top, y_bottom)"""
    x, w, _ = COLS[col]
    y = cursor.get(col, 15.1)
    h = TOP_PAD + LINE * len(lines) + BOTTOM_PAD - 0.1
    fc, ec = KIND[kind]
    ax.add_patch(FancyBboxPatch((x, y - h), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=1.3))
    ax.text(x + 0.14, y - 0.2, title, fontsize=size + 1.1, fontweight="bold", color=DIAGRAM_INK, va="top")
    for i, line in enumerate(lines):
        mono = "->" in line or line.strip().startswith(("input/", "data/", "A.ES", "output/"))
        ax.text(x + 0.14, y - TOP_PAD - i * LINE, line, fontsize=size, color=MUTED if line.startswith("  ") else DIAGRAM_INK,
                va="top", family="DejaVu Sans Mono" if mono else None)
    cursor[col] = y - h - gap
    return (x, y - h / 2, x + w, y, y - h)


def arrow(ax, a, b, colour="#8A8F98", rad=0.0):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=colour, lw=1.1, shrinkA=2, shrinkB=2,
                                                    connectionstyle="arc3,rad=%s" % rad))


def diagram():
    fig, ax = plt.subplots(figsize=(27, 20.5), dpi=110)    # tall enough for the longest column and the legend
    fig.patch.set_facecolor(DIAGRAM_PAPER)
    ax.set_facecolor(DIAGRAM_PAPER)
    ax.set_xlim(0, 27)
    ax.set_ylim(-3.5, 17)
    ax.axis("off")
    ax.text(0.2, 16.75, "NOMAD · the facade pipeline (Alvaro's files, 22 Nov 2026)", fontsize=20, fontweight="bold", color=DIAGRAM_INK, va="top")
    ax.text(0.2, 16.2, "From a building's Catastro reference to a measured facade on NOMAD's 3D model. Python 3.12 on "
            "this computer, GPU environment .venv-gpu (3_facade/code/requirements_gpu.txt). Run from the repo root.",
            fontsize=10.5, color=MUTED, va="top")
    for x, w, t in COLS:
        ax.text(x, 15.55, t, fontsize=11.5, fontweight="bold", color=DIAGRAM_INK, va="top")

    # ---- 1 sources -----------------------------------------------------------------------------------------------
    s_insp = box(ax, 0, "open", "Catastro · INSPIRE buildings", [
        "A.ES.SDGC.BU.08900.zip (Barcelona)", "footprints, parts, floors, use, dwellings",
        "  cite Dirección General del Catastro"])
    s_photo = box(ax, 0, "private", "Catastro · facade photo", [
        "OVCFotoFachada (one 1024x768 JPEG)", "PRIVATE USE ONLY: never shared",
        "  only the transformed result is published"])
    s_addr = box(ax, 0, "open", "Catastro · address", [
        "Consulta_DNPRC (street and number)", "  cite Dirección General del Catastro"])
    s_lidar = box(ax, 0, "open", "ICGC · Territorial LiDAR v3r1", [
        "2021-2023 point clouds, 1 km tiles", "CC BY 4.0", "  heights, pavement, balconies"])
    s_app = box(ax, 0, "open", "NOMAD app data (team)", [
        "premises.json (empty premises)", "data/city/t_*.json (3D city)",
        "  Bhavini's files/app/data"])
    s_person = box(ax, 0, "person", "Alvaro · checked on the photo", [
        "corrections.json: corrections (edges,", "  doors, floor types) and reference",
        "  answers (for facade_tools.py score)"])
    s_model = box(ax, 0, "model", "Grounding DINO base (IDEA-Research)", [
        "open-vocabulary detector, Apache-2.0", "transformers 4.57.6 (MUST stay 4.x)",
        "PyTorch 2.11 + CUDA 12.8, RTX 5080", "  OpenCV (Apache-2.0), NumPy, Pillow"])
    box(ax, 0, "no", "Not used", [
        "Google Street View: its terms forbid", "  creating content from it (ToS 3.2.3)",
        "Mapillary (CC BY-SA 4.0): allowed, not yet"], size=7.2)

    # ---- 2 fetch --------------------------------------------------------------------------------------------------
    i_build = box(ax, 1, "code", "buildings()", ["-> input/catastro/buildings.json.gz", "  69 911 buildings, git-ignored"])
    i_photo = box(ax, 1, "private", "photo(ref)", ["-> private/catastro_facade_photos/", "  <ref>.jpg + access date"])
    i_addr = box(ax, 1, "code", "address(ref)", ["-> input/catastro/address/<ref>.json", "  every unit's address"])
    i_lidar = box(ax, 1, "code", "lidar(ref) · tile() · points(ref)", [
        "-> input/lidar/grid/<tile>.npz", "  1 m grids: roof top, ground", "-> input/lidar/points/<ref>.npz"])
    i_corr = box(ax, 1, "person", "corrections() · checked()", ["3_facade/input/corrections.json", "  (in git)"])
    box(ax, 1, "code", "fetch(ref)", ["runs buildings, photo, address, lidar", "  one command per building"])

    # ---- 3 facade.py -------------------------------------------------------------------------------------------------
    f1 = box(ax, 2, "code", "STEP 1  STRAIGHTEN · straighten()", [
        "segments(), vp(), undistort(): lens bend and", "perspective out, the whole width kept",
        "-> straight.jpg, straight.json, straight_mask.png"])
    f2 = box(ax, 2, "code", "STEP 2  READ · read()", [
        "building(): footprint, sides_across_notches(),", "  app_premises() / city_only() (3D city)",
        "street side: party walls out, low back sides out,", "  own LiDAR height (strip, front_heights)",
        "edges_of(), roof_rows_all(), roof_step():", "  roofline steps, edge under a tree, colour edge",
        "detect() + clean(): Grounding DINO boxes", "scales: Catastro width across, LiDAR height up",
        "floor fit (+ principal floor), refine()", "-> facade.json, check_PRIVATE.jpg, facade_photo_m.jpg"])
    f3 = box(ax, 2, "code", "STEP 3  ANALYSE · analyse()", [
        "level(), bands(): floors lined up", "floor types: pictures (ncc), same places,",
        "  balconies, continuous balcony, corrections",
        "vote per type + missed windows; structure():", "  piers, balcony doors",
        "-> inventory.json, analysis_PRIVATE.jpg"])
    f4 = box(ax, 2, "code", "STEP 4  DRAW · draw()", [
        "floors_uniform() / uniform(): ground, principal, upper",
        "from_inventory(), grid(), to_limits(), axis_windows()",
        "ground_floor(): accesses, arches, lamp posts,", "  pilasters, openings run to the wall",
        "rebuild_from_surest(), measure_edges()", "keep_proportions() (a squeezed photo)",
        "door_sizes(), doors_on_balconies(), one_height()",
        "to_3d_model(): 3D model's width and height,", "  floors as measured, scaled by one factor",
        "-> openings.json (3D + measured), elevation.png"])
    f5 = box(ax, 2, "code", "STEP 5  APPROVE · EXPORT", [
        "approve(): a person approves (3 % check, app premises)",
        "export(): approved facades only", "-> output/facades.json (frozen copies in approved/)"])

    # ---- 4 outputs -----------------------------------------------------------------------------------------------
    o_priv = box(ax, 3, "private", "Made from the photo (private)", [
        "straight.jpg, check_PRIVATE.jpg", "facade_photo_m.jpg, analysis_PRIVATE.jpg",
        "overlay_PRIVATE.jpg, sheets/*_PRIVATE.jpg", "  never on GitHub, the app or a commit"])
    o_fac = box(ax, 3, "out", "facade.json", ["front, edges (px), scales, floors,", "street slope, app tie, checks",
                                                          "  e.g. the 3 % scale check"])
    o_inv = box(ax, 3, "out", "inventory.json", ["floor types, each type's openings,", "  ground floor, floor photo match"])
    o_open = box(ax, 3, "out", "openings.json · elevation.png", [
        "the facade on NOMAD's 3D model", "  (Catastro width, model height)", "measured: the drawing on the photo",
        "  for the overlay, the score, the notebook"])
    o_chk = box(ax, 3, "code", "Checks · 3_facade/code/facade_tools.py", [
        "overlay -> overlay_PRIVATE.jpg", "score   -> score.json (reference answers)", "batch, screen: many at once",
        "marks: a person's marks -> corrections.json", "  every rule tried on every building"])
    o_exp = box(ax, 3, "out", "output/facades.json", ["approved facades only (none yet:", "  website use is a team decision)"])

    # ---- 5 where it goes -------------------------------------------------------------------------------------------
    w_app = box(ax, 4, "open", "NOMAD app (Bhavini's files/app)", [
        "data/facades.json -> the 3D building view:", "  floors at their measured heights,",
        "  the street face's openings", "not wired yet: team decision"])
    w_nb = box(ax, 4, "code", "Alvaro Nomad Notebook · lab_book/", [
        "lab_book.py steps: steps 0-7 per building", "lab_book.py elevations, pipeline, diagram",
        "lab_book.py figures -> figures/", "lab_book.py notebook -> site/index.html",
        "  experiments.json: A01-A22"])
    w_repo = box(ax, 4, "out", "GitHub · iaac-maai/nomad (private)", [
        "Alvaro's files/ (team layout):", "  facade/{input,output} (local), private/,", "  lab_book/, README.md, NOTES.md",
        "git-ignored: input/catastro, input/lidar,", "  output/, private/   ·   nothing pushed yet"])
    box(ax, 4, "person", "Docs", ["README.md (start here, legal notes)", "NOTES.md (analysis, functions, training)",
                                             "docs/AI_LOG.md (repo root)"])

    # ---- arrows ------------------------------------------------------------------------------------------------------
    right = lambda b: (b[2], b[1])
    left = lambda b: (b[0], b[1])
    for s, i in ((s_insp, i_build), (s_photo, i_photo), (s_addr, i_addr), (s_lidar, i_lidar), (s_person, i_corr)):
        arrow(ax, right(s), left(i))
    arrow(ax, right(s_app), (COLS[2][0], f2[1] + 0.6), rad=-0.15)
    arrow(ax, right(s_model), (COLS[2][0], f2[1] - 1.2), rad=-0.2)
    arrow(ax, right(s_model), (COLS[2][0], f3[1]), rad=-0.1)
    arrow(ax, right(i_photo), left(f1))
    arrow(ax, right(i_build), (COLS[2][0], f2[1] + 1.2), rad=0.1)
    arrow(ax, right(i_addr), (COLS[2][0], f2[1] + 0.9))
    arrow(ax, right(i_lidar), (COLS[2][0], f2[1] - 0.2))
    arrow(ax, right(i_corr), (COLS[2][0], f3[1] - 0.4), rad=0.1)
    arrow(ax, right(i_corr), (COLS[2][0], f4[1] + 0.8), rad=0.15)
    xc = COLS[2][0] + COLS[2][1] / 2
    for a_, b_ in ((f1, f2), (f2, f3), (f3, f4), (f4, f5)):
        arrow(ax, (xc, a_[4]), (xc, b_[3]), colour="#2E7D4F")
    arrow(ax, right(f1), left(o_priv))
    arrow(ax, right(f2), left(o_fac))
    arrow(ax, right(f3), left(o_inv))
    arrow(ax, right(f4), left(o_open))
    arrow(ax, right(f5), left(o_exp))
    arrow(ax, (COLS[3][0] + 1.0, o_open[4]), (COLS[3][0] + 1.0, o_chk[3]))
    arrow(ax, right(o_exp), (COLS[4][0], w_app[4] + 0.3), rad=0.12)
    arrow(ax, right(o_open), left(w_nb), rad=-0.15)
    arrow(ax, right(o_chk), left(w_nb), rad=-0.2)

    # ---- legend ------------------------------------------------------------------------------------------------------
    names = {"open": "open data / team data (licence allows publishing results)", "private": "private use only (stays on this computer)",
             "person": "checked by a person", "model": "model or library", "code": "NOMAD's own Python code",
             "out": "file NOMAD writes", "no": "not used"}
    for i, (k, (fc, ec)) in enumerate(KIND.items()):
        x = 0.2 + (i % 4) * 6.7
        y = min(cursor.values()) - 0.25 - (i // 4) * 0.5        # under the lowest box
        ax.add_patch(FancyBboxPatch((x, y - 0.28), 0.5, 0.28, boxstyle="round,pad=0.01,rounding_size=0.05", fc=fc, ec=ec, lw=1.2))
        ax.text(x + 0.65, y - 0.14, names[k], fontsize=9.5, color=DIAGRAM_INK, va="center")
    FIG.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(FIG / f"facade_pipeline.{ext}", facecolor=DIAGRAM_PAPER, bbox_inches="tight")
    plt.close(fig)
    print(FIG / "facade_pipeline.png", FIG / "facade_pipeline.pdf", sep="\n")


# ======================================================================================================================
# THE COMMANDS
# ======================================================================================================================

def figures(want):
    # WRITE ONCE: an entry's figures show the results of the day it was written. An entry whose figures all exist is
    # not redrawn (later runs change the results). To redraw one on purpose: lab_book.py figures a03
    FIG.mkdir(parents=True, exist_ok=True)
    for name, files in FIGURES.items():
        if name in want or (not want and not all((FIG / f).exists() for f in files)):
            globals()[name]()


def compare(a):
    name = a[0]
    if "--refs" in a:
        refs = a[a.index("--refs") + 1:]
        rows = [(r, name_of(r), [(FACADES / r / "elevation.png", f"{name_of(r)}: NOMAD's drawing")]) for r in refs]
    else:
        folders = a[1:]
        rows = []
        for ref, title in COMPARE_BUILDINGS.items():
            before, which = before_of(ref, folders)
            rows.append((ref, title, [(before, f"before ({which})"), (FACADES / ref / "elevation.png", "after")]))
    compare_sheet(name, rows, True)
    compare_sheet(name, rows, False)


def pipeline(name, refs):
    SHEETS.mkdir(parents=True, exist_ok=True)
    pipeline_sheet(name, refs, STEPS, SHEETS / f"{name}_PRIVATE.jpg")
    fig, axes = plt.subplots(1, len(refs), figsize=(5.2 * len(refs), 7.0), dpi=110, squeeze=False)   # drawings only
    fig.patch.set_facecolor(PAPER)
    for ax, ref in zip(axes[0], refs):
        ax.imshow(plt.imread(FACADES / ref / "elevation.png"))
        ax.set_title(address(ref), fontsize=10, loc="left")
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(FIG / f"{name}.png", facecolor=PAPER)
    plt.close(fig)
    print(FIG / f"{name}.png")


COMMANDS = {
    "figures":    lambda a: figures(a),
    "notebook":   lambda a: notebook(),
    "compare":    lambda a: compare(a),
    "elevations": lambda a: elevations_sheet(a[0], a[1:]),
    "pipeline":   lambda a: pipeline(a[0], a[1:]),
    "steps":      lambda a: step_sheet(a[0], a[1], a[2] if len(a) > 2 else None),
    "diagram":    lambda a: diagram(),
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]](sys.argv[2:])
