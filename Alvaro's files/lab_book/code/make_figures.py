"""Alvaro Nomad Notebook - the figures, made from Alvaro's result files (Alvaro's files/3_facade/output/).

Only NOMAD's own drawings go into the notebook: never the Catastro photo or any *_PRIVATE.jpg (private use only).
Run from the repo root after every experiment, then build the page:
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/make_figures.py"
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/build_notebook.py"
Out: Alvaro's files/lab_book/figures/*.png
"""
import shutil
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
FACADES = MINE / "3_facade" / "output"                      # one folder per building
HISTORY = FACADES / "history"                               # results kept from earlier entries
FIG = MINE / "lab_book" / "figures"
PAPER = "#F4F4F1"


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


if __name__ == "__main__":
    # WRITE ONCE: an entry's figures show the results of the day it was written. An entry whose figures all exist is
    # not redrawn (later runs change the results). To redraw one on purpose: python make_figures.py a03
    FIG.mkdir(parents=True, exist_ok=True)
    want = sys.argv[1:]
    for name, files in FIGURES.items():
        if name in want or (not want and not all((FIG / f).exists() for f in files)):
            globals()[name]()
