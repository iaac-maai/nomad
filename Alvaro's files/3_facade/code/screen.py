"""NOMAD - screen buildings of the NOMAD app for a usable Catastro facade photo (Alvaro, A08), before running the
whole method on them. For each building: fetch the photo (private use only, stays on this computer), straighten it
(step 1, no GPU) and keep it only if
  - the straightening found both directions clearly: verticals >= 25 % of the line pieces, horizontals >= 15 %;
  - the lens correction is moderate (|k| <= 0,2) and the straightened frame is at least 400 px wide;
  - the roofline is in the photo: sky (white, grey or blue) over at least 30 % of the frame's top rows.
Run from the repo root (GPU environment, for OpenCV):
  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/screen.py" <name> <how many> [seed]
Out: Alvaro's files/3_facade/output/runs/<name>.json (every building tried, its numbers, kept or why not), and a contact sheet of
the kept ones (straightened photos: PRIVATE) 3_facade/output/sheets/<name>_PRIVATE.jpg.
"""
import gzip
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
MINE = HERE.parents[1]
REPO = MINE.parent
sys.path.insert(0, str(HERE))
sys.argv = sys.argv[:1] + ["x"] + sys.argv[1:]              # facade.py reads argv[1] as a ref; keep ours after it
import inputs                                                # noqa: E402
from facade import BUILDINGS, FACADES                        # noqa: E402

TESTED = {"9331705DF2893A", "0006311DF3800E", "1282436DF3818C", "2580804DF3828B", "2733307DF3823D", "8431601DF2883A",
          "9318915DF2891G", "7819903DF2871H", "8935403DF2883F"}


def runs(ring):
    edges = list(zip(ring, ring[1:]))
    ang = lambda e: math.atan2(e[1][1] - e[0][1], e[1][0] - e[0][0])
    out, i = [], 0
    while i < len(edges):
        j = i
        while j + 1 < len(edges) and abs(math.remainder(ang(edges[j + 1]) - ang(edges[i]), 2 * math.pi)) < math.radians(12):
            j += 1
        if math.dist(edges[i][0], edges[j][1]) >= 6:
            out.append(math.dist(edges[i][0], edges[j][1]))
        i = j + 1
    return out


def roof_in_photo(ref):
    img = cv2.imread(str(FACADES / ref / "straight.jpg"))
    st = json.load(open(FACADES / ref / "straight.json", encoding="utf-8"))
    x0, x1 = st["win"]
    top = img[: max(10, img.shape[0] // 10), x0:x1]
    hsv = cv2.cvtColor(top, cv2.COLOR_BGR2HSV)
    sky = ((hsv[..., 2] > 225) & (hsv[..., 1] < 30)) | ((hsv[..., 2] > 150) & (hsv[..., 0] >= 85) & (hsv[..., 0] <= 130) & (hsv[..., 1] < 170))
    return float(sky.mean())


def main(name, n, seed):
    p = json.load(open(REPO / "nomad/04_Website/data/premises.json", encoding="utf-8"))
    B = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))
    pool = []
    for r in p["rows"]:
        b = B.get(r[6])
        if not b or r[6] in TESTED or len(b["foot"]) != 1 or b["use"] != "1_residential":
            continue
        ups = [q["up"] or 0 for q in b["parts"]]
        rr = sorted(runs(b["foot"][0][0]), reverse=True)
        if ups and 4 <= max(ups) <= 8 and rr and 7 <= rr[0] <= 20 and (len(rr) < 2 or rr[1] < 0.6 * rr[0]):
            pool.append((r[6], f"{r[2].title()} {r[3]}", r[4], r[5]))   # one long front only: fewer corners
    random.seed(seed)
    tried, kept = [], []
    for ref, addr, barri, district in random.sample(pool, min(n, len(pool))):
        row = {"ref": ref, "address": addr, "barri": barri, "district": district}
        try:
            inputs.photo(ref)
            r = subprocess.run([sys.executable, str(HERE / "facade.py"), ref, "straighten"], capture_output=True, text=True)
            st = json.load(open(FACADES / ref / "straight.json", encoding="utf-8"))
            row.update(lens_k=st["lens_k"], vertical=st["vertical_share"], horizontal=st["horizontal_share"],
                       width_px=st["win"][1] - st["win"][0], sky_top=round(roof_in_photo(ref), 2))
            why = [w for w, bad in (("weak verticals", row["vertical"] < 0.25), ("weak horizontals", row["horizontal"] < 0.15),
                                    ("strong lens correction", abs(row["lens_k"]) > 0.2), ("narrow frame", row["width_px"] < 400),
                                    ("no roofline in the photo", row["sky_top"] < 0.30)) if bad]
            row["kept"], row["why_not"] = not why, why
        except (SystemExit, Exception) as e:
            row["kept"], row["why_not"] = False, [str(e)[:80]]
        tried.append(row)
        print("%s %-32s %s" % ("KEEP" if row["kept"] else "    ", addr[:32], ", ".join(row["why_not"]) or
                                "verticals %.2f horizontals %.2f k %.2f sky %.2f" % (row["vertical"], row["horizontal"], row["lens_k"], row["sky_top"])), flush=True)
        if row["kept"]:
            kept.append(row)
    json.dump(tried, open(MINE / "3_facade" / "output" / "runs" / f"{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if kept:                                                 # contact sheet of the kept ones (private)
        thumbs = []
        for row in kept:
            im = cv2.imread(str(FACADES / row["ref"] / "straight.jpg"))
            im = cv2.resize(im, (int(im.shape[1] * 500 / im.shape[0]), 500))
            cv2.putText(im, row["address"][:28], (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            thumbs.append(im)
        cv2.imwrite(str(MINE / "3_facade" / "output" / "sheets" / f"{name}_PRIVATE.jpg"), np.hstack(thumbs), [cv2.IMWRITE_JPEG_QUALITY, 80])
    print("kept %d of %d" % (len(kept), len(tried)))


if __name__ == "__main__":
    a = sys.argv[2:]
    main(a[0], int(a[1]), int(a[2]) if len(a) > 2 else 1)
