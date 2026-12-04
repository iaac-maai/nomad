"""Contact strip of every straightened view of a building (private, for choosing which view to read)."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]
ref = sys.argv[1]; lib = ROOT / "private/google_streetview_PRIVATE" / ref / "lib"
O = json.load(open(lib / "orthos.json")); ims = []
for r in O["rendered"]:
    im = Image.open(lib / f"ortho_{r['tag']}_PRIVATE.jpg"); s = 330 / im.height
    im = im.resize((int(im.width * s), 330)); d = ImageDraw.Draw(im)
    x0 = r["margin_m"] / r["res_m"] * s; x1 = (r["margin_m"] + r["facade_m"]) / r["res_m"] * s
    d.line([(x0, 0), (x0, 330)], fill="#E5007E", width=2); d.line([(x1, 0), (x1, 330)], fill="#E5007E", width=2)
    d.rectangle([0, 0, 120, 14], fill="white"); d.text((2, 1), r["tag"], fill="black"); ims.append(im)
W = sum(i.width for i in ims) + 6 * len(ims); out = Image.new("RGB", (W, 330), "white"); x = 0
for i in ims: out.paste(i, (x, 0)); x += i.width + 6
p = Path(sys.argv[2]) if len(sys.argv) > 2 else lib / "strip_PRIVATE.jpg"; out.save(p, quality=85); print(p)
