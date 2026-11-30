"""NOMAD - draw a facade drawing (openings.json) over its straightened photo, to see where they differ (Alvaro, A09).
PRIVATE: the picture contains the Catastro photo; it stays on this computer.

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/overlay.py" <ref> [<ref> ...]
Out: Alvaro's files/3_facade/output/<ref>/overlay_PRIVATE.jpg
"""
import json
import sys
from pathlib import Path

import cv2

MINE = Path(__file__).resolve().parents[2]
FACADES = MINE / "3_facade" / "output"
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


if __name__ == "__main__":
    for r in sys.argv[1:]:
        overlay(r)
