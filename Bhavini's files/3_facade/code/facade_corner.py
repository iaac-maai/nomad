"""NOMAD facade library - CORNER buildings (user, 3 Dec 2026, 9933101 on the corner of Av. Diagonal: "first do the 3D, get
the dimensions from the 3D city map ... it's at the corner, it has a slanting facade ... split it into three: the left,
the centre and the right").

STEP 0 for a corner: the City in 3D model gives the faces and their sizes; photos are only overlaid on them.
  faces   the street faces of the Catastro footprint (edges with no neighbour behind them), in three parts:
          the main front (the street the library walks), the corner (chamfer / curve, everything between), the side street.
          Each face: its ends left -> right as seen from the street, its length, and the model's silhouette on it
          (the tallest INSPIRE part standing on that face at each point, ground 4,5 m + 3 m per upper floor).
  render  every face projected exactly onto its own wall plane (facade_library.render) from the best captures facing it
          (winter first, square-on); the curved corner is projected on its chord.
  sheet   drafts/<ref>/corner_faces.png: the three faces unfolded side by side on the model sizes + the photos per face.
Run (.venv): python 3_facade/code/facade_corner.py <ref> [faces|render|sheet|all]
Outputs: private/google_streetview_PRIVATE/<ref>/lib/corner.json + corner_F<k>_<tag>_PRIVATE.jpg (private photos).
"""
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import facade_library as F                                   # noqa: E402

ROOT = F.ROOT
NAMES = ["main front", "corner", "side street"]


def _cat():
    if not F._CAT:
        F._CAT.update(json.load(gzip.open(ROOT / "0_shared_input/catastro/buildings.json.gz", "rt", encoding="utf-8")))
    return F._CAT


def faces(ref):
    C = _cat(); b = F.building(ref)
    ring = max((p[0] for p in C[ref]["foot"]), key=lambda r: Polygon(r).area)
    me = Polygon(ring)
    others = [Polygon(f[0]) for k, v in C.items() if k != ref for f in v["foot"] if len(f[0]) >= 3]
    others = [o for o in others if o.distance(me) < 3]
    pj = F.L(ref) / "panos.json"
    caps = [np.array([p["x"], p["y"]]) for p in json.load(open(pj))["captures"]] if pj.exists() else None
    n = len(ring)
    E = []
    for i in range(n):
        a, c = ring[i], ring[(i + 1) % n]
        e = LineString([a, c])
        if e.length < 0.3:
            continue
        mid = e.interpolate(0.5, normalized=True)
        street = min(o.distance(mid) for o in others) > 1.0 if others else True
        if street and caps is not None:              # a street face has Street View captures standing in front of it
            u_ = np.array(c) - np.array(a); L_ = np.linalg.norm(u_); u_ = u_ / L_; nn = np.array([-u_[1], u_[0]])
            if me.contains(Point(*(np.array(mid.coords[0]) + nn * 0.5))):
                nn = -nn
            street = any(4 < (q - np.array(a)) @ nn < 25 and -3 < (q - np.array(a)) @ u_ < L_ + 3 for q in caps)
        E.append({"i": i, "a": a, "c": c, "len": e.length, "street": street,
                  "brg": math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))})
    (lx, ly), (rx, ry) = b["lr"]
    fb = math.degrees(math.atan2(ry - ly, rx - lx))
    par = lambda x, y: abs((x - y + 90) % 180 - 90)          # angle between two lines, 0..90
    # the main front = street edges parallel to the library's front line and close to it
    fl = LineString(b["lr"])
    cand = [e for e in E if e["street"] and par(e["brg"], fb) < 12 and fl.distance(LineString([e["a"], e["c"]])) < 2]
    flip_lr = False
    if not cand:
        # the library's front line is not on a street face (user, 3 Dec, 9432914: "this is a corner building ... do it again"):
        # its line lay on the back party wall. Main front = the longest street face the captures stand in front of; left/right
        # as seen by a viewer standing in the street
        best = max((e for e in E if e["street"]), key=lambda e: e["len"])
        fb = best["brg"]; cand = [best]; flip_lr = True
    k = E.index(max(cand, key=lambda e: e["len"]))             # one contiguous straight run around the longest edge
    ok = lambda e: e["street"] and par(e["brg"], fb) < 12
    i0, i1 = k, k
    while ok(E[(i0 - 1) % len(E)]) and i1 - i0 < len(E):
        i0 -= 1
    while ok(E[(i1 + 1) % len(E)]) and i1 - i0 < len(E):
        i1 += 1
    main = [E[j % len(E)] for j in range(i0, i1 + 1)]
    # walk the ring from BOTH ends of the main front (user, 3 Dec: 405-407 has its rounded corner on the LEFT), away from it:
    # corner bits first, then the straight side-street run. Left/right as seen from the street.
    (lx, ly), (rx, ry) = b["lr"]
    idxs = list(range(i0, i1 + 1))
    rgt = np.array([rx, ry])
    if flip_lr:
        ek = E[k]; A_, B_ = np.array(ek["a"]), np.array(ek["c"]); u_ = (B_ - A_) / np.linalg.norm(B_ - A_)
        nn = np.array([-u_[1], u_[0]])
        mid_ = (A_ + B_) / 2
        if me.contains(Point(*(mid_ + nn * 0.5))):
            nn = -nn                                            # outward
        d_ = -nn                                                # viewer looks at the wall
        rgt = mid_ + np.array([d_[1], -d_[0]]) * 1000.0         # the viewer's right hand
    lo, hi = E[idxs[0] % len(E)], E[idxs[-1] % len(E)]
    rdir = -1 if np.linalg.norm(np.array(lo["a"]) - rgt) < np.linalg.norm(np.array(hi["c"]) - rgt) else +1
    used = {j % len(E) for j in idxs}

    def walk(step):
        j = (idxs[0] - 1) if step < 0 else (idxs[-1] + 1)
        ch = []
        while E[j % len(E)]["street"] and (j % len(E)) not in used:
            e = E[j % len(E)]; used.add(j % len(E))
            ch.append({**e, "p0": e["c"] if step < 0 else e["a"], "p1": e["a"] if step < 0 else e["c"]}); j += step
        return ch

    def split(ch):
        if not ch:
            return [], []
        sb = max(ch, key=lambda e: e["len"])["brg"]
        cut = len(ch)
        while cut > 0 and par(ch[cut - 1]["brg"], sb) < 12:
            cut -= 1
        return ch[:cut], ch[cut:]

    rchain = walk(rdir)
    lchain = walk(-rdir)
    start = hi["c"] if rdir > 0 else lo["a"]                    # main front's right end
    mp0 = np.array(lo["a"] if rdir > 0 else hi["c"])           # main front's left end
    rc, rs = split(rchain)
    lc, ls_ = split(lchain)
    face = lambda name, grp: {"name": name, "edges": [[e["p0"], e["p1"]] for e in grp], "lr": [list(grp[0]["p0"]), list(grp[-1]["p1"])],
                              "length_m": round(sum(e["len"] for e in grp), 2)}
    # left chain walks leftwards: reverse it so every face reads left -> right
    rev = lambda grp: [{**e, "p0": e["p1"], "p1": e["p0"]} for e in reversed(grp)]
    left = (len(lc) + len(ls_)) > 0
    out = []
    tiny = lambda grp: sum(e["len"] for e in grp) < 2.0
    lc, ls_, rc, rs = [g if not tiny(g) else [] for g in (lc, ls_, rc, rs)]
    left = (len(lc) + len(ls_)) > 0
    if ls_:
        out.append(face("left side street" if rs or rc else "side street", rev(ls_)))
    if lc:
        out.append(face("left corner" if rs or rc else "corner", rev(lc)))
    out.append({"name": "main front", "edges": [[e["a"], e["c"]] for e in main], "lr": [mp0.tolist(), list(start)],
                "length_m": round(sum(e["len"] for e in main), 2)})
    if rc:
        out.append(face("right corner" if left else "corner", rc))
    if rs:
        out.append(face("right side street" if left else "side street", rs))
    # orient each face so the street is in front: viewer outside the footprint
    for f in out:
        A, B_ = np.array(f["lr"][0]), np.array(f["lr"][1])
        u = (B_ - A) / np.linalg.norm(B_ - A); nrm = np.array([-u[1], u[0]])
        c = np.array(me.centroid.coords[0])
        f["outward"] = (nrm if np.dot(c - A, nrm) < 0 else -nrm).round(4).tolist()
        # seen from outside, "left" is on the viewer's left: flip if the outward normal says so
        f["width_m"] = round(float(np.linalg.norm(B_ - A)), 2)
        f["profile"] = profile(ref, f["lr"])
    return out


def profile(ref, lr):
    """The model's silhouette on one face: at each point the tallest part of this building standing on the face line."""
    C = _cat()
    (lx, ly), (rx, ry) = lr
    L = LineString(lr)
    u = np.array([rx - lx, ry - ly]); W = float(np.linalg.norm(u)); u = u / W
    t = lambda x, y: (x - lx) * u[0] + (y - ly) * u[1]
    segs = []
    for p in C[ref]["parts"]:
        if not p["up"]:
            continue
        for poly in p["poly"]:
            g = Polygon(poly[0])
            if g.distance(L) > 1.5:
                continue
            s = g.intersection(L.buffer(1.5))
            if s.is_empty:
                continue
            ts = [t(x, y) for gg in getattr(s, "geoms", [s]) for x, y in gg.exterior.coords]
            segs.append((max(0.0, float(min(ts))), min(W, float(max(ts))), int(p["up"])))
    cuts = sorted({round(v, 2) for a, c, _ in segs for v in (a, c)} | {0.0, round(W, 2)})
    prof = []
    for a, c in zip(cuts, cuts[1:]):
        m = (a + c) / 2
        up = max([s[2] for s in segs if s[0] <= m <= s[1]] or [0])
        if prof and prof[-1][2] == up:
            prof[-1][1] = round(c, 2)
        else:
            prof.append([round(a, 2), round(c, 2), up])
    return prof


def render_faces(ref, per_face=3):
    lib = F.L(ref)
    FC = json.load(open(lib / "corner.json"))
    P = json.load(open(lib / "panos.json"))
    for k, f in enumerate(FC["faces"]):
        A, B_ = np.array(f["lr"][0]), np.array(f["lr"][1])
        u = (B_ - A) / np.linalg.norm(B_ - A); nrm = np.array(f["outward"]); W = float(np.linalg.norm(B_ - A))
        cands = []
        for p in P["captures"]:
            if not p["date"]:
                continue
            d = np.array([p["x"], p["y"]]) - A
            side, along = float(d @ nrm), float(d @ u)
            if side < 5:
                continue
            off = math.degrees(math.atan2(abs(along - W / 2), side))
            if off > 55 or side > 40:
                continue
            winter = p["date"][1] in (12, 1, 2, 3)
            cands.append((math.cos(math.radians(off)) * min(1, side / 25) + (0.25 if winter else 0), p, side, off, winter))
        cands.sort(key=lambda c: -c[0])
        pick, dates = [], set()
        for sc, p, side, off, winter in cands:
            if tuple(p["date"]) in dates:
                continue
            dates.add(tuple(p["date"])); pick.append((sc, p, side, off, winter))
            if len(pick) >= per_face:
                break
        top = max([F.GROUND_M + F.UPPER_M * (q[2] - 1) for q in f["profile"] if q[2]] or [20])
        fb = {"ref": ref, "lr": f["lr"], "front_floors": max([q[2] for q in f["profile"]] or [1])}
        f["renders"] = []
        for i, (sc, p, side, off, winter) in enumerate(pick, 1):
            tag = f"F{k}_V{i}_{p['date'][0]}-{p['date'][1]:02d}"
            meta = F.render(fb, p["panoid"], p["x"], p["y"], str(lib / f"corner_{tag}_PRIVATE.jpg"), H=max(top + 12, 38))   # whole building, roof included (user, 407)
            f["renders"].append({"tag": tag, "panoid": p["panoid"], "date": p["date"], "side_m": round(side, 1),
                                 "off_deg": round(off, 1), "winter": winter, **meta})
            print(f["name"], tag, "side", round(side, 1), "off", round(off, 1), "winter" if winter else "")
    json.dump(FC, open(lib / "corner.json", "w"), indent=1)


def sheet(ref):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mp
    from PIL import Image, ImageOps
    lib = F.L(ref)
    FC = json.load(open(lib / "corner.json"))
    fs = FC["faces"]
    H = lambda up: F.GROUND_M + F.UPPER_M * (up - 1) if up else 0
    nr = max(len(f.get("renders", [])) for f in fs)
    fig, axs = plt.subplots(1 + nr, len(fs), figsize=(7 * len(fs), 6 * (1 + nr)), squeeze=False,
                            gridspec_kw={"width_ratios": [max(f["width_m"], 6) for f in fs]})
    for j, f in enumerate(fs):
        ax = axs[0][j]
        W = f["width_m"]
        pts = [(0, 0)] + [pt for a, c, up in f["profile"] for pt in ((a, H(up)), (c, H(up)))] + [(W, 0)]
        ax.add_patch(mp.Polygon(pts, closed=True, fc="#E5FF00", ec="#111", lw=1.2))
        for a, c, up in f["profile"]:
            for q in range(1, up):
                ax.plot([a, c], [F.GROUND_M + F.UPPER_M * (q - 1)] * 2, color="#777", lw=0.4)
            if up:
                ax.text((a + c) / 2, H(up) + 0.6, f"G+{up - 1} · {H(up):.1f} m", ha="center", fontsize=8)
        ax.annotate("", (0, -1.2), (W, -1.2), arrowprops=dict(arrowstyle="<->", lw=0.8))
        ax.text(W / 2, -2.8, f"{W:.2f} m", ha="center", fontsize=10, weight="bold")
        ax.set_xlim(-2, W + 2); ax.set_ylim(-4, 40); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(f"{j + 1} · {f['name'].upper()} · model {W:.2f} m", fontsize=11, loc="left")
        for i in range(nr):
            a = axs[1 + i][j]
            if i < len(f.get("renders", [])):
                r = f["renders"][i]
                img = ImageOps.autocontrast(Image.open(lib / f"corner_{r['tag']}_PRIVATE.jpg").convert("RGB"), cutoff=1)
                MJ = json.load(open(lib / "morph.json")) if (lib / "morph.json").exists() else {"faces": []}
                M = next((x for x in MJ["faces"] if x["name"] == f["name"] and x["tag"] == r["tag"]), None)
                if M:                                    # the found boundary (neon) on the photo the morph used
                    a.add_patch(mp.Rectangle((M["left_m"], 0), M["right_m"] - M["left_m"], M["photo_top_m"], fill=False, ec="#E5FF00", lw=2.5))
                a.imshow(img, extent=[-r["margin_m"], img.width * r["res_m"] - r["margin_m"], 0, r["height_m"]])
                a.add_patch(mp.Polygon(pts, closed=True, fill=False, ec="#E5007E", lw=2))
                a.set_xlim(-r["margin_m"], W + r["margin_m"]); a.set_ylim(0, r["height_m"])
                a.set_title(f"{r['tag']} · {r['date'][0]}-{r['date'][1]:02d}{' winter' if r['winter'] else ''} · {r['side_m']} m away, {r['off_deg']}° off", fontsize=9, loc="left")
            else:
                a.axis("off")
    fig.suptitle(f"STEP 0 for a corner · {ref} · the City in 3D faces unfolded left -> right (pink = the model's outline on each photo)", fontsize=13, x=0.01, ha="left")
    plt.tight_layout(rect=(0, 0, 1, 0.97))
    out = ROOT / "3_facade/library/drafts" / ref / "corner_faces_PRIVATE.png"
    fig.savefig(out, dpi=80); plt.close(fig)
    print(out)


def draw_corner(ref):
    """The corner draft: each street face of the City in 3D model drawn on its own size (left -> centre -> right, unfolded),
    from reads/<ref>_corner.json (one reading per face, x in metres on the face's model plane, 0 = its left end)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mp
    from PIL import Image, ImageOps
    lib = F.L(ref)
    FC = json.load(open(lib / "corner.json"))
    RC = json.load(open(F.READS / f"{ref}_corner.json", encoding="utf-8"))
    byname = {r.get("name"): r for r in RC["faces"]}
    pairs = [(f, byname[f["name"]]) for f in FC["faces"] if f["name"] in byname] if all(r.get("name") for r in RC["faces"]) else list(zip(FC["faces"], RC["faces"]))
    FC["faces"] = [f for f, _ in pairs]
    out = F.ROOT / "3_facade/library/drafts" / ref; out.mkdir(parents=True, exist_ok=True)
    fig, axs = plt.subplots(2, len(FC["faces"]), figsize=(8 * len(FC["faces"]), 19), squeeze=False,
                            gridspec_kw={"width_ratios": [f["width_m"] for f in FC["faces"]]})
    res = {"ref": ref, "kind": "corner", "status": "draft", "faces": []}
    for j, (f, rd) in enumerate(pairs):
        W = f["width_m"]; prof = f["profile"]
        if rd.get("true_height_m"):
            # a single tall volume (church nave): Catastro counts it as few storeys, so the 4,5 + 3 m model is far too low;
            # the face is drawn to the height read on the photo (rounded up to the model's storey grid), not squashed into it
            nt = 1 + math.ceil(max(0.0, rd["true_height_m"] - F.GROUND_M) / F.UPPER_M)
            prof = [[p[0], p[1], max(p[2], nt) if p[2] else 0] for p in prof]
        if rd.get("one_height_up"):
            # ONE BUILDING, ONE HEIGHT (user, 3 Dec, 9633916: "It is one structure, and the height is the same. Keep all the
            # elevations uniform"): Catastro parts with no floors inside one continuous wall are filled to one storey count
            prof = [[0.0, W, int(rd["one_height_up"])]]
        for x0, x1 in rd.get("not_ours_m", []):
            # NOT THIS BUILDING (user, 3 Dec, 9632707: "the third elevation is a different building altogether ... remove that"):
            # a footprint part that the photos show belongs to the neighbour is drawn as no building
            prof = [[p[0], p[1], 0 if p[0] >= x0 - 0.05 and p[1] <= x1 + 0.05 else p[2]] for p in prof]
        n = max(p[2] for p in prof)
        b = {"t0": 0.0, "t1": W, "front_floors": n, "profile": prof, "lr": f["lr"]}
        R = {"edges_m": rd.get("photo_edges_m") or [0.0, W], "levels_m": rd.get("levels_m"), "top_m": rd.get("top_m"), "top_model_m": rd.get("top_model_m"), "typical": rd.get("typical", []), "extra": rd.get("extra", []), "opening_h": rd.get("opening_h", {}),
             "long": rd.get("long", []), "ground": rd.get("ground", []), "ground_head_m": rd.get("ground_head_m"), "uniform_sizes": rd.get("uniform_sizes"), "abs": rd.get("abs", []), "height_source": rd.get("height_source")}
        ops, _ = F.to_model(R, b)
        cut = sorted({o["floor"] for o in ops if o["floor"] >= F.up_at(b, (o["x0"] + o["x1"]) / 2)})
        ops = [o for o in ops if o["floor"] < F.up_at(b, (o["x0"] + o["x1"]) / 2)]
        # nothing above the model's roof at its own x (user, 3 Dec, 9531602: "you can't go outside the boundary of the building"):
        # photo-scaled floors can push a row over a lower roof of a stepped front
        topx = lambda o: min(F.GROUND_M + F.UPPER_M * (F.up_at(b, x) - 1) for x in (o["x0"] + 0.05, (o["x0"] + o["x1"]) / 2, o["x1"] - 0.05))
        cut += sorted({o["floor"] for o in ops if o["z1"] > topx(o) + 0.05 and o["floor"] not in cut})
        ops = [o for o in ops if o["z1"] <= topx(o) + 0.05]
        for o in ops:                                # nothing outside the model's face
            o["x0"], o["x1"] = max(o["x0"], 0.0), min(o["x1"], W)
        ops = [o for o in ops if o["x1"] - o["x0"] >= 0.2]
        BH, BL = F.box_levels(R, n)
        if rd.get("true_height_m"):
            BL = []                                   # one tall volume: no storey lines
            BH = rd["true_height_m"]                  # the wall's own height, read on the photo
        OUT = [(0, 0), (0, BH), (W, BH), (W, 0)] if rd.get("true_height_m") else F.outline(b)
        if rd.get("true_profile_m"):
            # TRUE HEIGHT, STEPPED (user, 3 Dec, 9232612: "use the LiDAR system well"): parts of one face at their own measured
            # height, e.g. a palace wall at 20 m and a low annex at 7,5 m; openings above a part's top are dropped
            tp = rd["true_profile_m"]; BH = max(h for _, _, h in tp)
            OUT = [(tp[0][0], 0)] + [pt for a_, c_, h in tp for pt in ((a_, h), (c_, h))] + [(tp[-1][1], 0)]
            ops = [o for o in ops if o["z1"] <= next((h for a_, c_, h in tp if a_ - 0.01 <= (o["x0"] + o["x1"]) / 2 <= c_ + 0.01), BH) + 0.05]
        side = f"{j + 1}/{len(FC['faces'])}"
        F.draw_box(axs[0][j], ops, W, n, f"{side} · {f['name']} · {W:.2f} m · model " + " | ".join(f"G+{p[2] - 1}" if p[2] else "no building" for p in f["profile"]) + (f" -> one building, one height G+{n - 1}" if rd.get("one_height_up") else "")
                   + chr(10) + (f"true height {rd['true_height_m']:.1f} m, 1:1" if rd.get("true_height_m") else f"photo top {rd['top_m']:.1f} m scaled to the model" if rd.get("top_m") else "drawn on the model's own floors (4,5 + 3 m)") + "; solid = seen, dashed = inferred"
                   + (chr(10) + f"photo floors {cut} above the model here: not drawn" if cut else ""), BH, BL, OUT)
        # EACH FACE ON ITS OWN, LARGE (user, 3 Dec, 9933301: "I need to see the elevations for each side very clearly ... it's very tiny"):
        # the same drawing alone on one sheet, 0,4 inch per metre, sharp
        fz, az = plt.subplots(figsize=(max(8, W * 0.42 + 2), max(8, BH * 0.42 + 3)))
        F.draw_box(az, ops, W, n, f"{f['name']} · {W:.2f} m · model " + " | ".join(f"G+{p[2] - 1}" if p[2] else "no building" for p in prof)
                   + chr(10) + "solid = seen, dashed = inferred", BH, BL, OUT)
        fz.tight_layout(); fz.savefig(out / f"face_F{j}_PRIVATE.png", dpi=130); plt.close(fz)
        r = next((x for x in f["renders"] if x["tag"] == rd["source"]), f["renders"][0])   # main front read on the library view: show its own face photo
        a = axs[1][j]
        MJ = json.load(open(lib / "morph.json")) if (lib / "morph.json").exists() else {"faces": []}
        mk = next((i for i, x in enumerate(MJ["faces"]) if x["name"] == f["name"]), None)
        if mk is not None and (lib / f"morph_F{mk}_PRIVATE.jpg").exists():
            # MORPHED (user, 407): the photo cut at the building's own boundary (SAM 3 top, wall-colour break at party walls)
            # and stretched onto the model face, so photo and drawing sit 1:1
            M = MJ["faces"][mk]; Hm = M["model_h"]
            ctxf = lib / f"morphctx_F{mk}_PRIVATE.jpg"
            if M.get("ctx_extent") and ctxf.exists():     # the wide cut: the whole facade round the face (user, 407)
                CE = M["ctx_extent"]
                a.imshow(ImageOps.autocontrast(Image.open(ctxf).convert("RGB"), cutoff=1), extent=CE)
            else:
                CE = [-1.5, W + 1.5, -1.5, max(Hm, BH) + 1.5]
                img = ImageOps.autocontrast(Image.open(lib / f"morph_F{mk}_PRIVATE.jpg").convert("RGB"), cutoff=1)
                a.imshow(img, extent=[0, W, 0, Hm])
            a.add_patch(mp.Polygon(OUT, closed=True, fill=False, ec="#E5007E", lw=2))
            for o in ops:
                a.add_patch(mp.Rectangle((o["x0"], o["z0"]), o["x1"] - o["x0"], o["z1"] - o["z0"], fill=False, ec="#E5FF00", lw=0.9,
                                         ls="--" if o["inferred"] else "-"))
            a.set_xlim(CE[0], CE[1]); a.set_ylim(min(0, CE[2]), max(CE[3], BH + 1.5)); a.set_aspect("equal")
            a.set_title(f"{r['tag']} morphed onto the model face: cut {M['left_m']}-{M['right_m']} m x 0-{M['photo_top_m']} m ({M['top_from']}),"
                        + chr(10) + f"stretched x{M['stretch_x']} wide, x{M['stretch_z']} high · neon = the drawing on top", fontsize=9, loc="left")
        else:
            img = ImageOps.autocontrast(Image.open(lib / f"corner_{r['tag']}_PRIVATE.jpg").convert("RGB"), cutoff=1)
            a.imshow(img, extent=[-r["margin_m"], img.width * r["res_m"] - r["margin_m"], 0, r["height_m"]])
            a.add_patch(mp.Polygon(OUT, closed=True, fill=False, ec="#E5007E", lw=2))
            for z in (rd.get("levels_m") or [])[1:]:
                a.axhline(z, color="#00E5FF", lw=0.7, alpha=0.8)
            a.set_xlim(-r["margin_m"], W + r["margin_m"]); a.set_ylim(0, r["height_m"])
            a.set_title(f"read on {r['tag']} (also {', '.join(rd.get('views_used', []))}) · pink = the model's face, cyan = floors on the photo", fontsize=9, loc="left")
        lb = F.building(ref)["lr"]; ua = np.array(lb[1]) - np.array(lb[0]); ua = ua / np.linalg.norm(ua)
        res["faces"].append({"off_m": round(float((np.array(f["lr"][0]) - np.array(lb[0])) @ ua), 2), "name": f["name"], "facade_m": W, "lr": f["lr"], "profile": f["profile"], "ops": ops, "floors_above_model": cut,
                             "source": rd["source"], "notes": rd.get("notes", "")})
    for k, c in F.COL.items():
        axs[0][-1].plot([], [], color=c, lw=2, label=k)
    fig.legend(*axs[0][-1].get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.497), ncol=9, fontsize=9, frameon=False)
    # ONE BUILDING, ONE HEIGHT ON THE SHEET (user, 3 Dec, 9934605: "it looks like three different facades ... make the heights the same"):
    # every face of the top row shares the same height range
    Ymax = max(a.get_ylim()[1] for a in axs[0]); Ymin = min(a.get_ylim()[0] for a in axs[0])
    for a in axs[0]:
        a.set_ylim(Ymin, Ymax)
    fig.suptitle(f"DRAFT · corner building {ref} · the City in 3D street faces unfolded left -> right: "
                 + " + ".join(f"{f['name']} {f['width_m']:.2f} m" for f in FC["faces"])
                 + f" = {sum(f['width_m'] for f in FC['faces']):.2f} m · {RC.get('symmetry', '')}", fontsize=12, x=0.01, ha="left")
    fig.text(0.01, 0.003, "PRIVATE · Google Street View (private use) · Catastro INSPIRE · NOMAD draft, not approved", fontsize=8, color="#666")
    plt.tight_layout(rect=(0, 0.01, 1, 0.96))
    # same metres per inch on every face of the top row (heights compare 1:1), true proportions inside each face
    fw_, fh_ = fig.get_size_inches()
    y0 = max(a.get_position().y0 for a in axs[0]); y1 = min(a.get_position().y1 for a in axs[0])
    for a in axs[0]:                              # one ground line, one panel height for every face
        bb = a.get_position(); a.set_position([bb.x0, y0, bb.width, y1 - y0])
    sc = (Ymax - Ymin) / ((y1 - y0) * fh_)         # m per inch, the same on every face
    for a in axs[0]:
        bb = a.get_position(); cx = sum(a.get_xlim()) / 2
        a.set_aspect("auto"); a.set_xlim(cx - bb.width * fw_ * sc / 2, cx + bb.width * fw_ * sc / 2)
        a.set_ylim(Ymin, Ymin + bb.height * fh_ * sc)
    fig.savefig(out / "draft_PRIVATE.png", dpi=80); plt.close(fig)
    json.dump(res, open(out / "draft.json", "w"), indent=1)
    print("corner draft:", out / "draft_PRIVATE.png", sum(len(f["ops"]) for f in res["faces"]), "openings")


if __name__ == "__main__":
    ref = sys.argv[1]
    step = sys.argv[2] if len(sys.argv) > 2 else "all"
    if step in ("faces", "all"):
        fs = faces(ref)
        json.dump({"ref": ref, "faces": fs}, open(F.L(ref) / "corner.json", "w"), indent=1)
        for f in fs:
            print(f["name"], f["width_m"], "m (edges", f["length_m"], "m)", f["profile"])
    if step in ("render", "all"):
        render_faces(ref)
    if step in ("sheet", "all"):
        sheet(ref)
    if step in ("draw", "all") and (F.READS / f"{ref}_corner.json").exists():
        draw_corner(ref)
