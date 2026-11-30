"""NOMAD - several buildings' elevations side by side, for the notebook (Alvaro, A14).

Run from the repo root after drawing the buildings (facade.py <ref> draw):
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/elevations_sheet.py" <name> <ref> [<ref> ...]
Out: Alvaro's files/lab_book/figures/<name>.png (NOMAD's drawings only: no photo, so it can go in the notebook)
"""
import sys
from pathlib import Path

from PIL import Image

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
FACADES = MINE / "3_facade" / "output"
FIG = MINE / "lab_book" / "figures"
PAPER = (244, 244, 241)


def sheet(name, refs, height=900):
    tiles = []
    for ref in refs:
        im = Image.open(FACADES / ref / "elevation.png").convert("RGB")
        tiles.append(im.resize((round(im.width * height / im.height), height), Image.LANCZOS))
    out = Image.new("RGB", (sum(t.width for t in tiles) + 20 * (len(tiles) - 1), height), PAPER)
    x = 0
    for t in tiles:
        out.paste(t, (x, 0))
        x += t.width + 20
    out.save(FIG / f"{name}.png")
    print(FIG / f"{name}.png")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    sheet(sys.argv[1], sys.argv[2:])
