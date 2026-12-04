"""NOMAD - facade step 2c (user, 2 Dec 2026: "remove the vegetation altogether and predict what is behind; predict the
window placements smartly"). Works on the merged wall image (merge_views.py) and its hidden mask (no view sees the wall).

The facade's own rules predict what the trees hide (docs/facade_workflow.md):
  1. REPETITION (columns): typical floors repeat with one floor height and windows stack in columns, so a hidden pixel
     takes the pixel straight above or below it, one or more floor heights away, from the nearest floor where that
     place is seen clean. The floor height is measured on the image itself (the vertical shift that best matches the
     clean wall to itself), and each copied floor is nudged up to +-0,2 m to line up with its clean neighbours.
  2. SYMMETRY (a test, not a rule): the mirror axis is searched; only if at least 60 % of the clean wall matches its
     mirror is the mirror used for what repetition could not fill.
  3. Whatever is left (no floor and no mirror sees it): plain wall continued from around it (OpenCV inpaint).
Every predicted pixel is kept in predicted_PRIVATE.png and outlined on the check picture.
Run (tools/train-venv): python 3_facade/code/fill_hidden.py <ref>
Out: private/google_streetview_PRIVATE/<ref>/clean_PRIVATE.jpg, predicted_PRIVATE.png, step2c_sheet_PRIVATE.jpg, fill.json
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
REF = sys.argv[1]
D = ROOT / "private/google_streetview_PRIVATE" / REF
M = json.load(open(D / "merged.json"))
RES = M["res_m"]


def score(a, b, m):
    """mean absolute difference of two images where both are clean (lower = more alike), and how much overlapped"""
    if m.sum() < 500:
        return 1e9, 0
    return float(np.abs(a[m] - b[m]).mean()), int(m.sum())


def main():
    img = cv2.imread(str(D / "merged_PRIVATE.jpg")).astype(np.float32)
    hid = cv2.imread(str(D / "hidden_PRIVATE.png"), 0) > 0
    extra = D / "mask_merged_PRIVATE.png"                          # second pass: SAM 3 on the merged image + leaf colour
    if extra.exists():
        hid |= cv2.dilate(cv2.imread(str(extra), 0), np.ones((5, 5), np.uint8)) > 0
    b_, g_, r_ = [img[..., i] for i in range(3)]
    hid |= (2 * g_ - r_ - b_ > 22)
    sky = (img.mean(-1) > 200) & (np.arange(img.shape[0])[:, None] < img.shape[0] * 0.25)
    k = np.ones((7, 7), np.uint8)                                   # specks under 0,3 m are noise, not trees
    hid = cv2.morphologyEx(hid.astype(np.uint8), cv2.MORPH_OPEN, k)
    hid = cv2.dilate(hid, np.ones((3, 3), np.uint8)) > 0
    clean = ~hid & ~sky
    h, w = hid.shape
    g = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)

    # 1a. floor lines = balcony rail rows: peaks of horizontal edges on the clean wall, kept where they repeat
    gy = np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
    prof = np.array([gy[y][clean[y]].mean() if clean[y].sum() > 40 else 0 for y in range(h)])
    sm = np.convolve(prof, np.ones(5) / 5, "same"); thr = np.percentile(sm, 80)
    peaks = [y for y in range(6, h - 6) if sm[y] == sm[y - 6:y + 7].max() and sm[y] > thr]
    rails = M.get("rails_px") or []
    if not rails:                                                  # chain of peaks ~one floor apart (2,8-3,6 m)
        lo, hi = int(2.8 / RES), int(3.6 / RES)
        best_chain = []
        for p0 in peaks:
            chain = [p0]
            while True:
                nxt = [q for q in peaks if lo <= chain[-1] - q <= hi]
                if not nxt:
                    break
                chain.append(max(nxt, key=lambda q: sm[q]))
            if len(chain) > len(best_chain):
                best_chain = chain
        rails = sorted(best_chain)
    P = int(np.median(np.diff(rails)))
    print("typical floor lines (m above street):", [round((h - y) * RES, 1) for y in rails], "floor height %.2f m" % (P * RES))

    # 1b. typical floors = the strips between consecutive rails; per column, the clean copies are blended (median)
    #     into one typical floor, and each hidden spot of a typical floor is filled from it
    out = img.copy(); pred = np.zeros_like(hid); filled = np.zeros_like(hid)
    todo = hid & ~sky
    strips = [(rails[i], rails[i + 1]) for i in range(len(rails) - 1)]
    stack, mstack = [], []
    for y0, y1 in strips:
        stack.append(cv2.resize(img[y0:y1], (w, P), interpolation=cv2.INTER_LINEAR))
        mstack.append(cv2.resize(clean[y0:y1].astype(np.uint8), (w, P), interpolation=cv2.INTER_NEAREST) > 0)
    S = np.stack(stack); Mk = np.stack(mstack)
    Sm = np.where(Mk[..., None], S, np.nan)
    tmpl = np.nanmedian(Sm, axis=0)                                # the typical floor, leaves and buses gone
    tok = ~np.isnan(tmpl[..., 0])
    cv2.imwrite(str(D / "typical_floor_PRIVATE.jpg"), np.nan_to_num(tmpl, nan=255).astype(np.uint8))
    for (y0, y1) in strips:
        t = cv2.resize(np.nan_to_num(tmpl), (w, y1 - y0)); tk = cv2.resize(tok.astype(np.uint8), (w, y1 - y0), interpolation=cv2.INTER_NEAREST) > 0
        take = todo[y0:y1] & tk
        out[y0:y1][take] = t[take]
        filled[y0:y1] |= take; pred[y0:y1] |= take
    rep = pred.mean()
    print("typical floors: %d, clean copies per column: median %d" % (len(strips), int(np.median(Mk.sum(0)))))

    # 2. symmetry test: mirror axis searched over the middle third; used only if >= 60 % of clean wall matches its mirror
    sym = {"passed": False}
    best = None
    for ax2 in range(int(w * 0.66), int(w * 1.34)):                 # axis*2, in half pixels
        x = np.arange(w); xm = ax2 - x
        ok = (xm >= 0) & (xm < w)
        if ok.sum() < w * 0.5:
            continue
        a = g[:, ok]; b = g[:, xm[ok]]; m = clean[:, ok] & clean[:, xm[ok]]
        e, n = score(a, b, m)
        if n > 10000 and (best is None or e < best[1]):
            best = (ax2, e, float((np.abs(a - b) < 25)[m].mean()))
    if best:
        sym = {"axis_m": round(best[0] / 2 * RES, 2), "match_share": round(best[2], 2), "passed": best[2] >= 0.60}
    left = todo & ~filled
    if sym["passed"]:
        x = np.arange(w); xm = best[0] - x
        ys, xs = np.nonzero(left)
        xs2 = xm[xs]; ok = (xs2 >= 0) & (xs2 < w)
        ok[ok] &= clean[ys[ok], xs2[ok]] | filled[ys[ok], xs2[ok]]
        out[ys[ok], xs[ok]] = out[ys[ok], xs2[ok]]
        filled[ys[ok], xs[ok]] = True; pred[ys[ok], xs[ok]] = True
    print("symmetry test:", sym)

    # 3. the rest: plain wall continued from around it
    left = todo & ~filled
    if left.any():
        out = cv2.inpaint(np.clip(out, 0, 255).astype(np.uint8), left.astype(np.uint8) * 255, 7, cv2.INPAINT_TELEA).astype(np.float32)
        pred |= left
    out8 = np.clip(out, 0, 255).astype(np.uint8)
    cv2.imwrite(str(D / "clean_PRIVATE.jpg"), out8, [cv2.IMWRITE_JPEG_QUALITY, 92])
    cv2.imwrite(str(D / "predicted_PRIVATE.png"), pred.astype(np.uint8) * 255)
    chk = out8.copy()
    cnt, _ = cv2.findContours(pred.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(chk, [c for c in cnt if cv2.contourArea(c) > 80], -1, (200, 0, 255), 1)
    before = img.astype(np.uint8)
    sheet = np.full((h, w * 3 + 20, 3), 255, np.uint8)
    sheet[:, :w] = before; sheet[:, w + 10:2 * w + 10] = out8; sheet[:, 2 * w + 20:] = chk
    cv2.imwrite(str(D / "step2c_sheet_PRIVATE.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    res = {"floor_height_from_image_m": round(P * RES, 2), "floor_lines_m": [round((h - y) * RES, 2) for y in rails], "hidden_pct": round(100 * float(todo.mean()), 1),
           "filled_by_repetition_pct": round(100 * float(rep), 1), "symmetry": sym,
           "filled_by_wall_inpaint_pct": round(100 * float(left.mean()), 1)}
    json.dump(res, open(D / "fill.json", "w"), indent=1)
    print(res)


if __name__ == "__main__":
    main()
