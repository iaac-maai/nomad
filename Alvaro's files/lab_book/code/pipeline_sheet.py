"""NOMAD - the whole facade method on one sheet, building by building (Alvaro, A11):
  1 the Catastro photo  2 straightened  3 what the detector found (check picture)  4 the drawing over the photo
  5 the drawn and labelled elevation.
Run from the repo root after drawing the buildings and making their overlays (overlay.py):
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/pipeline_sheet.py" <name> <ref> [<ref> ...]
Out:
  Alvaro's files/3_facade/output/sheets/<name>_PRIVATE.jpg   all five steps (Catastro photos: private use only, stays on this computer)
  Alvaro's files/lab_book/figures/<name>.png  step 5 only (NOMAD's drawings), for the notebook
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
FACADES = MINE / "3_facade" / "output"                      # one folder per building
PHOTOS = MINE / "private" / "catastro_facade_photos"        # private use only
FIG = MINE / "lab_book" / "figures"
PAPER = "#F4F4F1"
STEPS = [("1 Catastro photo", lambda r: PHOTOS / f"{r}.jpg"),
         ("2 straightened", lambda r: FACADES / r / "straight.jpg"),
         ("3 what the detector found", lambda r: FACADES / r / "check_PRIVATE.jpg"),
         ("4 the drawing over the photo", lambda r: FACADES / r / "overlay_PRIVATE.jpg"),
         ("5 drawn and labelled elevation", lambda r: FACADES / r / "elevation.png")]


def address(ref):
    return json.load(open(FACADES / ref / "facade.json", encoding="utf-8"))["address"]


def sheet(name, refs, steps, out, width_per=4.2, height_per=5.4):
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


if __name__ == "__main__":
    name, refs = sys.argv[1], sys.argv[2:]
    sheet(name, refs, STEPS, FACADES / "sheets" / f"{name}_PRIVATE.jpg")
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
