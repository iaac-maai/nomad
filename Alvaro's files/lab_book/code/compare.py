"""NOMAD - side by side, for Alvaro to validate (Alvaro's notebook, A05 on).

Two uses, from the repo root:
  1. Before / after a change, on the three test buildings:
       .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/compare.py" <name> <before folder> [<before folder> ...]
     e.g. compare.py a05_grid facade_a01 facade_a05_before
     Each building's 'before' drawing comes from the first folder (under Alvaro's files/3_facade/output/history/) that has it, as
     <folder>/<ref>/elevation.png or <folder>/<ref>_elevation.png; 'after' is 3_facade/output/<ref>/elevation.png.
  2. New buildings, photo | drawing:
       .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/compare.py" <name> --refs <ref> [<ref> ...]
Out:
  3_facade/output/sheets/<name>_PRIVATE.jpg               with the photo (Catastro, private use only: stays on this computer)
  lab_book/figures/<name>.png              without the photo (NOMAD's drawings only), for the notebook
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
FACADES = MINE / "3_facade" / "output"                      # one folder per building
HISTORY = FACADES / "history"                               # 'before' results kept from earlier entries
SHEETS = FACADES / "sheets"                                 # the sheets with photos (private)
FIG = MINE / "lab_book" / "figures"
PAPER = "#F4F4F1"
BUILDINGS = {"9331705DF2893A": "Av. Diagonal 413", "0006311DF3800E": "Pl. Sortidor 4", "1282436DF3818C": "Font de Canyelles 78"}


def before_of(ref, folders):
    for f in folders:
        for p in (HISTORY / f / ref / "elevation.png", HISTORY / f / f"{ref}_elevation.png"):
            if p.exists():
                return p, f
    return None, None


def name_of(ref):
    p = FACADES / ref / "facade.json"
    return json.load(open(p, encoding="utf-8"))["address"] if p.exists() else ref


def sheet(name, rows, with_photo):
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


if __name__ == "__main__":
    name = sys.argv[1]
    if "--refs" in sys.argv:
        refs = sys.argv[sys.argv.index("--refs") + 1:]
        rows = [(r, name_of(r), [(FACADES / r / "elevation.png", f"{name_of(r)}: NOMAD's drawing")]) for r in refs]
    else:
        folders = sys.argv[2:]
        rows = []
        for ref, title in BUILDINGS.items():
            before, which = before_of(ref, folders)
            rows.append((ref, title, [(before, f"before ({which})"), (FACADES / ref / "elevation.png", "after")]))
    sheet(name, rows, True)
    sheet(name, rows, False)
