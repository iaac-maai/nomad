"""NOMAD facade library - a reading sheet: one straightened view of the building with a metre grid, so the facade can be
read by eye in metres (x from the left end of the Catastro front, left as seen from the street; z up from the pavement).
Run (.venv): python 3_facade/code/facade_readsheet.py <ref> <tag> [x0 x1]   -> scratch png for reading (private)"""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
ROOT = Path(__file__).resolve().parents[2]
ref, tag = sys.argv[1], sys.argv[2]
lib = ROOT / "private/google_streetview_PRIVATE" / ref / "lib"
O = json.load(open(lib / "orthos.json")); r = next(v for v in O["rendered"] if v["tag"] == tag)
im = Image.open(lib / f"ortho_{tag}_PRIVATE.jpg"); W = r["facade_m"]; mg = r["margin_m"]
x0 = float(sys.argv[3]) if len(sys.argv) > 3 else -3; x1 = float(sys.argv[4]) if len(sys.argv) > 4 else W + 3
fig, ax = plt.subplots(figsize=(max(6, (x1 - x0) * 0.5), r["height_m"] * 0.5))
ax.imshow(im, extent=[-mg, im.width * r["res_m"] - mg, 0, r["height_m"]])
import numpy as np
for x in np.arange(np.ceil(x0), x1 + 0.01, 1):
    ax.axvline(x, color="yellow" if x % 5 else "red", lw=0.5 if x % 5 else 0.9, alpha=0.8)
for z in range(0, int(r["height_m"]) + 1):
    ax.axhline(z, color="cyan", lw=0.3 if z % 5 else 0.8, alpha=0.7)
ax.axvline(0, color="#E5007E", lw=1.5); ax.axvline(W, color="#E5007E", lw=1.5)
ax.set_xlim(x0, x1); ax.set_ylim(0, r["height_m"]); ax.set_xticks(np.arange(np.ceil(x0), x1 + 0.01, 1)); ax.set_yticks(range(0, int(r["height_m"]) + 1))
ax.tick_params(labelsize=7, labeltop=True, labelright=True)
ax.set_title(f"{ref} {tag}  pink = Catastro front ends (0, {W} m)", fontsize=8)
out = Path(sys.argv[5]) if len(sys.argv) > 5 else ROOT / "private/google_streetview_PRIVATE" / ref / "lib" / f"read_{tag}_PRIVATE.png"
fig.savefig(out, dpi=80, bbox_inches="tight"); print(out)
