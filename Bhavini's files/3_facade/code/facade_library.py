"""NOMAD - facade LIBRARY (system v2, 3 Dec 2026): every building of a street front, with the full record of how its
facade was found, straightened, compared and chosen, ready for the user's approve / reject / correct.
Method: docs/facade_workflow.md, "SYSTEM v2". Everything here is PRIVATE (Google Street View + Catastro photos):
private/google_streetview_PRIVATE/<ref>/lib/ and private/facade_library_PRIVATE/, never uploaded or published.

Run (.venv):  python 3_facade/code/facade_library.py <cmd> <ref|block-ref> [...]
  street <ref>       the block front of <ref>: buildings left to right with their UTM ends (street_elevation.py)
  panos <ref>        every Street View capture within reach of the facade, with position, heading and DATE (photometa)
  ortho <ref>        rank the captures, render the best of each date exactly onto the wall plane (6 m into neighbours)
  catastro <ref>     v1 baseline: the Catastro photo, straightened + read + drawn automatically (facade.py, train-venv)
  merge <ref>        v2a baseline: the summer views merged on the wall plane (merge_views.py, SAM 3 masks)
  select <ref>       choose the source photo from the scores (obstruction share from SAM 3, angle, date) and say why
  draw <ref>         the draft elevation on the model box from my reading (reads/<ref>.json), + the A/B/C comparison
  sheet <ref>        the record sheet: every photo, every straightening, the scores, the choice, the drafts
  library            private/facade_library_PRIVATE/index.html (local page, localhost only)
SAM 3 steps run in tools/sam3-venv: facade_library_sam3.py (obstructions per ortho + automatic openings).
"""
import json
import math
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "3_facade/code"
GSV = ROOT / "private/google_streetview_PRIVATE"
STREET = ROOT / "3_facade/output/street"
READS = ROOT / "3_facade/library/reads"          # my readings of each facade (by eye, against the original photo)
LIBPAGE = ROOT / "private/facade_library_PRIVATE"
to = Transformer.from_crs(4326, 25831, always_xy=True)
back = Transformer.from_crs(25831, 4326, always_xy=True)
GROUND_HEAD = 3.4                                 # one head for every ground door / shop front / garage (user, 3 Dec)
GROUND_M, UPPER_M = 4.5, 3.0                      # City in 3D model heights (user: "keep the model's")
MARGIN = 6.0                                      # metres rendered into each neighbour (to box the boundary)
SEED = "QyOl24IKpr1fZ-6s3r7c0Q"                   # a Diagonal panorama (444 Av. Diagonal), start of every walk
UA = {"User-Agent": "Mozilla/5.0"}


def L(ref):
    d = GSV / ref / "lib"
    d.mkdir(parents=True, exist_ok=True)
    return d


def building(ref):
    """The building's row from its block's street elevation (front ends left -> right, floors, number)."""
    f = STREET / f"{ref[:5]}_street_elevation.json"
    if not f.exists():
        subprocess.run([sys.executable, str(CODE / "street_elevation.py"), ref], check=True, capture_output=True)
    rows = json.load(open(f, encoding="utf-8"))["buildings"]
    r = next((r for r in rows if r["ref"] == ref), None)
    if r is None and (STREET / "by_ref" / f"{ref}.json").exists():   # drafted from the 3D map on another side of the block
        rows = json.load(open(STREET / "by_ref" / f"{ref}.json", encoding="utf-8"))["buildings"]
        r = next((r for r in rows if r["ref"] == ref), None)
    if r is None:
        raise SystemExit(f"{ref} not on the block front of {f.name}")
    rd = READS / f"{ref}.json"                    # user: neighbouring parcels can be ONE building -> one front ("merged_with")
    mw = json.load(open(rd, encoding="utf-8")).get("merged_with", []) if rd.exists() else []
    if mw:
        rs = sorted([r] + [x for x in rows if x["ref"] in mw], key=lambda x: x["t0"])
        r = {**r, "t0": rs[0]["t0"], "t1": rs[-1]["t1"], "lr": [rs[0]["lr"][0], rs[-1]["lr"][1]],
             "front_floors": max(x["front_floors"] for x in rs), "number": "-".join(x["number"] for x in rs if x["number"]),
             "merged": [x["ref"] for x in rs],
             "profile": [[round(p[0] + x["t0"] - rs[0]["t0"], 2), round(p[1] + x["t0"] - rs[0]["t0"], 2), p[2]]
                         for x in rs for p in x.get("profile") or [[0, x["t1"] - x["t0"], x["front_floors"]]]]}
    r.setdefault("profile", [[0, round(r["t1"] - r["t0"], 2), r["front_floors"]]])
    return r


def up_at(b, x):
    """Floors of the City in 3D model at x m along the front (the model's silhouette seen from the street)."""
    P = b.get("profile") or [[0, b["t1"] - b["t0"], b["front_floors"]]]
    return next((p[2] for p in P if p[0] - 0.01 <= x <= p[1] + 0.01), min(P, key=lambda p: min(abs(p[0] - x), abs(p[1] - x)))[2])


def outline(b):
    """The model's front outline as a stepped polygon (x, z), ground floor 4,5 m + 3 m per upper floor."""
    hz = lambda up: GROUND_M + UPPER_M * (up - 1) if up else 0
    pts = [(0, 0)]
    for a, c, up in b.get("profile") or [[0, b["t1"] - b["t0"], b["front_floors"]]]:
        pts += [(a, hz(up)), (c, hz(up))]
    pts.append((pts[-1][0], 0))
    return pts


# ---------------------------------------------------------------------------------------------- 0. CITY IN 3D FIRST
_CAT = {}


def model3d(ref):
    """STEP 0 of every facade (user, 3 Dec, 379 + 381: "this is the basis of any facade development"): the building in the
    City in 3D model (Catastro INSPIRE parts, 4,5 m + 3 m per floor) BEFORE any photo: 3D from the street and from behind,
    the plan of its parts, and the model's front elevation with its dimensions. The facade is then read ON these dimensions.
    -> drafts/<ref>/model3d_city.png"""
    import gzip
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    if not _CAT:
        _CAT.update(json.load(gzip.open(ROOT / "0_shared_input/catastro/buildings.json.gz", "rt", encoding="utf-8")))
    b = building(ref)
    own_refs = b.get("merged") or [ref]
    H = lambda up: GROUND_M + UPPER_M * (max(1, up) - 1) if up else 0
    (ax_, ay_), (bx_, by_) = b["lr"]
    ux, uy = (bx_ - ax_), (by_ - ay_); ln = (ux * ux + uy * uy) ** 0.5; ux, uy = ux / ln, uy / ln
    cx, cy = (ax_ + bx_) / 2, (ay_ + by_) / 2
    parts = []
    for r, B in _CAT.items():
        for p in B.get("parts", []):
            for poly in p["poly"]:
                ring = poly[0]
                if min((x - cx) ** 2 + (y - cy) ** 2 for x, y in ring) < 45 ** 2:
                    parts.append((r, p["up"] or 0, ring))
    # local frame: u along the front (left -> right as seen from the street), v = depth into the building (away from street)
    own_pts = [(x, y) for r, up, ring in parts if r in own_refs for x, y in ring]
    vx, vy = -uy, ux
    if sum((x - cx) * vx + (y - cy) * vy for x, y in own_pts) < 0:
        vx, vy = uy, -ux
    loc = lambda x, y: ((x - ax_) * ux + (y - ay_) * uy, (x - ax_) * vx + (y - ay_) * vy)
    fig = plt.figure(figsize=(20, 9))
    for i, (el, az, t) in enumerate([(18, -90, "3D from the street"), (28, -55, "3D from the street, at an angle"), (30, 90, "3D from behind")]):
        ax = fig.add_subplot(2, 3, i + 1, projection="3d")
        for r, up, ring in parts:
            h = H(up); mine = r in own_refs
            L_ = [loc(x, y) for x, y in ring]
            P = [[(a, c, 0), (a2, c2, 0), (a2, c2, h), (a, c, h)] for (a, c), (a2, c2) in zip(L_, L_[1:] + L_[:1])] + [[(a, c, h) for a, c in L_]]
            ax.add_collection3d(Poly3DCollection(P, facecolor="#E5FF00" if mine else "#d9dbd6", edgecolor="#111" if mine else "#999",
                                                 lw=0.8 if mine else 0.4, alpha=0.95 if mine else 0.3))
        W = b["t1"] - b["t0"]
        ax.set_xlim(W / 2 - 24, W / 2 + 24); ax.set_ylim(-14, 34); ax.set_zlim(0, 40); ax.set_box_aspect((1, 1, 0.85), zoom=1.25)
        ax.view_init(el, az); ax.set_axis_off(); ax.set_title(t, fontsize=9)
    ax = fig.add_subplot(2, 3, (4, 5))
    for r, up, ring in parts:
        mine = r in own_refs; L_ = [loc(x, y) for x, y in ring]
        xs, ys = [a for a, c in L_] + [L_[0][0]], [-c for a, c in L_] + [-L_[0][1]]
        ax.fill(xs, ys, color="#E5FF00" if mine else "#EEE", ec="#111" if mine else "#BBB", lw=0.8)
        if mine and up:
            ax.text(sum(xs[:-1]) / len(L_), sum(ys[:-1]) / len(L_), f"G+{up - 1} " + f"{H(up):.1f} m", ha="center", va="center", fontsize=7)
    ax.plot([0, b["t1"] - b["t0"]], [0, 0], color="#2C5D8F", lw=3)
    ax.text((b["t1"] - b["t0"]) / 2, 1.2, f"street front {b['t1'] - b['t0']:.2f} m", ha="center", color="#2C5D8F", fontsize=9, weight="bold")
    ax.set_aspect("equal"); ax.set_xlim(-25, b["t1"] - b["t0"] + 25); ax.set_ylim(-40, 8)
    ax.set_title("plan: the building's parts (street at the top, left -> right as seen from the street)", fontsize=9, loc="left")
    ax = fig.add_subplot(2, 3, 6)
    import matplotlib.patches as mp
    ax.add_patch(mp.Polygon(outline(b), closed=True, fc="#E5FF00", ec="#111", lw=1.2))
    for a, c, up in b["profile"]:
        ax.text((a + c) / 2, H(up) + 0.6, f"{H(up):.1f} m", ha="center", fontsize=8)
        for f in range(1, up):
            ax.plot([a, c], [GROUND_M + UPPER_M * (f - 1)] * 2, color="#777", lw=0.4)
    W = b["t1"] - b["t0"]
    ax.annotate("", (0, -1.2), (W, -1.2), arrowprops=dict(arrowstyle="<->", lw=0.8)); ax.text(W / 2, -2.6, f"{W:.2f} m", ha="center", fontsize=9)
    ax.set_xlim(-2, W + 2); ax.set_ylim(-4, max(H(p[2]) for p in b["profile"]) + 3); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("the model's front elevation = THE size of the facade", fontsize=9, loc="left")
    name = address(ref, b)
    fig.suptitle(f"STEP 0 · City in 3D model · {name} ({ref}) · front {W:.2f} m · "
                 + " | ".join(f"{p[0]:.1f}-{p[1]:.1f} m: G+{p[2] - 1}" for p in b["profile"])
                 + " · neon = this building, grey = neighbours (Catastro INSPIRE parts, 4,5 m + 3 m)", fontsize=11)
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    out = ROOT / "3_facade/library/drafts" / ref; out.mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "model3d_city.png", dpi=90); plt.close(fig)
    return out / "model3d_city.png"


# ---------------------------------------------------------------------------------------------- 1. STREET
def street(ref):
    subprocess.run([sys.executable, str(CODE / "street_elevation.py"), ref], check=True)
    rows = json.load(open(STREET / f"{ref[:5]}_street_elevation.json", encoding="utf-8"))["buildings"]
    for r in rows:
        print(r["ref"], r["number"], r["front_floors"], round(r["t1"] - r["t0"], 1))


# ---------------------------------------------------------------------------------------------- 2. PANOS
def photometa(pid):
    """All panoramas Google links to <pid> (neighbours + earlier captures) with position, heading and date."""
    cache = GSV / "_photometa" / f"{pid}.json"
    if cache.exists():
        return json.load(open(cache, encoding="utf-8"))
    u = ("https://www.google.com/maps/photometa/v1?authuser=0&hl=en&gl=es&pb=!1m4!1smaps_sv.tactile!11m2!2m1!1b1!2m2!1sen!2ses"
         f"!3m3!1m2!1e2!2s{pid}!4m57!1e1!1e2!1e3!1e4!1e5!1e6!1e8!1e12!2m1!1e1!4m1!1i48!5m1!1e1!5m1!1e2!6m1!1e1!6m1!1e2"
         "!9m36!1m3!1e2!2b1!3e2!1m3!1e2!2b0!3e3!1m3!1e3!2b1!3e2!1m3!1e3!2b0!3e3!1m3!1e8!2b0!3e3!1m3!1e1!2b0!3e3"
         "!1m3!1e4!2b0!3e3!1m3!1e10!2b1!3e2!1m3!1e10!2b0!3e3")
    t = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read().decode("utf-8")
    d = json.loads(t[t.index("\n") + 1:])
    r = d[1][0]
    own_date = r[6][7] if r[6] and len(r[6]) > 7 else None
    links = r[5][0][3][0]
    dates = {e[0]: e[1] for e in (r[5][0][8] or [])}
    out = []
    for i, p in enumerate(links):
        lat, lon = p[2][0][2], p[2][0][3]
        out.append({"panoid": p[0][1], "lat": lat, "lon": lon, "heading": p[2][2][0] if len(p[2]) > 2 and p[2][2] else None,
                    "date": dates.get(i) or (own_date if i == 0 else None), "historical": i in dates})
    cache.parent.mkdir(exist_ok=True)
    json.dump(out, open(cache, "w", encoding="utf-8"))
    return out


def panos(ref):
    """Walk from panorama to panorama toward the facade, then collect every capture (all dates) within 75 m of it."""
    b = building(ref)
    (lx, ly), (rx, ry) = b["lr"]
    mx, my = (lx + rx) / 2, (ly + ry) / 2
    known, fetched = {}, set()
    def add(lst):
        for p in lst:
            x, y = to.transform(p["lon"], p["lat"])
            p["x"], p["y"], p["dist"] = x, y, math.hypot(x - mx, y - my)
            if p["panoid"] not in known or (p["date"] and not known[p["panoid"]]["date"]):
                known[p["panoid"]] = p
    # ANY BUILDING (user, 4 Dec: "click any building on the 3D map"): start the walk from the nearest panorama already known
    # (every capture cached so far, all over the city), not always from Diagonal 444
    best = (1e18, SEED)
    for f in (GSV / "_photometa").glob("*.json"):
        if f.name == "seeds.json":
            continue
        try:
            for p in json.load(open(f, encoding="utf-8")):
                if p.get("historical"):
                    continue
                x, y = to.transform(p["lon"], p["lat"]); d = math.hypot(x - mx, y - my)
                if d < best[0]:
                    best = (d, p["panoid"])
        except Exception:
            pass
    add(photometa(best[1]))
    for _ in range(250):                                       # walk: open the current panorama nearest the facade
        cur = sorted((p for p in known.values() if not p["historical"] and p["panoid"] not in fetched), key=lambda p: p["dist"])
        if not cur:
            break
        p = cur[0]
        if p["dist"] > 75 and fetched and min(known[q]["dist"] for q in fetched) < 40:
            break
        fetched.add(p["panoid"])
        add(photometa(p["panoid"]))
    near = [p for p in known.values() if p["dist"] <= 75]
    for p in sorted(near, key=lambda p: p["dist"])[:12]:       # each nearby spot lists its own earlier captures
        if not p["historical"] and p["panoid"] not in fetched:
            fetched.add(p["panoid"]); add(photometa(p["panoid"]))
    near = sorted((p for p in known.values() if p["dist"] <= 75), key=lambda p: p["dist"])
    json.dump({"ref": ref, "facade_mid": [mx, my], "fetched": len(fetched), "captures": near},
              open(L(ref) / "panos.json", "w"), indent=1)
    ds = sorted({tuple(p["date"]) for p in near if p["date"]})
    print(f"{ref}: {len(near)} captures within 75 m, {len(fetched)} spots opened; dates {ds}")


# ---------------------------------------------------------------------------------------------- 3. ORTHO
def geometry(b, x, y):
    """How a camera at (x, y) sees this facade: side, distance, angle off square-on to each end (incl. margins)."""
    (lx, ly), (rx, ry) = b["lr"]
    A, B = np.array([lx, ly]), np.array([rx, ry])
    u = (B - A) / np.linalg.norm(B - A); n = np.array([-u[1], u[0]])
    C = np.array([x, y])
    side = float(np.dot(C - A, n))
    if side < 0:
        n = -n; side = -side
    # which side is the street? the camera must be on the side away from the building (its centroid is behind A-B)
    along = float(np.dot(C - A, u))
    W = float(np.linalg.norm(B - A))
    offs = [math.degrees(math.atan2(abs(along - s), side)) for s in (-MARGIN, W + MARGIN)]
    mid_off = math.degrees(math.atan2(abs(along - W / 2), side))
    return {"side_m": round(side, 1), "along_m": round(along, 1), "mid_off_deg": round(mid_off, 1),
            "worst_end_deg": round(max(offs), 1)}


_FOOT = {}


_ADDR = {}


def address(ref, b):
    """The street name only where we know it: the library's Av. Diagonal blocks. Elsewhere (3D-map clicks) the number alone."""
    if not _ADDR:                                          # the app's premises census names the street (empty premises only)
        try:
            for r in json.load(open(ROOT / "app/data/premises.json", encoding="utf-8"))["rows"]:
                _ADDR.setdefault(r[6], f"{str(r[2]).title()} {r[3]}")
        except Exception:
            _ADDR["-"] = ""
    if ref in _ADDR:
        return _ADDR[ref]
    if not b.get("number"):
        return ref
    import re
    on_diag = False
    try:                                                    # a library block, and the number fits its Diagonal range and side
        lab = json.load(open(ROOT / "3_facade/library/buildings.json", encoding="utf-8")).get("streets", {}).get(ref[:5], "")
        a, z = map(int, re.search(r"Diagonal (\d+)-(\d+)", lab).groups())
        n = int(re.match(r"\d+", str(b["number"])).group())
        on_diag = a - 24 <= n <= z + 24 and n % 2 == a % 2
    except Exception:
        pass
    return f"Av. Diagonal {b['number']}" if on_diag else f"No. {b['number']} ({ref[:7]})"


def footprints():
    """Catastro footprints, loaded once per process (17 MB)."""
    if not _FOOT:
        import gzip
        _FOOT.update(json.load(gzip.open(ROOT / "0_shared_input/catastro/buildings.json.gz", "rt", encoding="utf-8")))
    return _FOOT


def street_side_sign(ref, b):
    import gzip
    from shapely.geometry import Polygon
    B = footprints()[ref]
    c = Polygon(max((p[0] for p in B["foot"]), key=lambda r: Polygon(r).area)).centroid
    (lx, ly), (rx, ry) = b["lr"]
    u = np.array([rx - lx, ry - ly]); u /= np.linalg.norm(u); n = np.array([-u[1], u[0]])
    return n if np.dot(np.array([c.x - lx, c.y - ly]), n) < 0 else -n      # n points into the street


def render(b, pid, x, y, out, res=0.03, H=None):
    """Project one panorama exactly onto the wall plane, left -> right as seen from the street."""
    sys.argv = ["merge_views.py", "_none_"]
    sys.path.insert(0, str(CODE))
    import importlib
    mv = importlib.import_module("merge_views") if "merge_views" in sys.modules else None
    if mv is None:
        # merge_views reads views.json at import: give it a harmless one
        (GSV / "_none_").mkdir(exist_ok=True)
        json.dump({"facade": [[0, 0], [1, 0]], "height_m": 1, "views": {}}, open(GSV / "_none_" / "views.json", "w"))
        import merge_views as mv
    (lx, ly), (rx, ry) = b["lr"]
    Lend, Rend = np.array([lx, ly]), np.array([rx, ry])
    H = H or max(GROUND_M + UPPER_M * (b["front_floors"] - 1) + 6.0, 4.4 * b["front_floors"] + 5.0)   # real floors can be ~4,4 m
    C = np.array([x, y, 2.5])
    u = (Rend - Lend) / np.linalg.norm(Rend - Lend)
    P0 = Lend - u * MARGIN; W = float(np.linalg.norm(Rend - Lend)) + 2 * MARGIN
    nx, nz = int(W / res), int(H / res)
    s = (np.arange(nx) + .5) * res; z = H - (np.arange(nz) + .5) * res
    S_, Z = np.meshgrid(s, z)
    P = np.stack([P0[0] + S_ * u[0], P0[1] + S_ * u[1], Z], -1)
    d = P - C; dist = np.linalg.norm(d, axis=-1); dn = d / dist[..., None]
    yaw = np.degrees(np.arctan2(d[..., 0], d[..., 1])); pit = np.degrees(np.arcsin(dn[..., 2]))
    img = np.zeros(P.shape, np.float32); best = np.full(S_.shape, 1e9)
    yc = float(np.degrees(np.arctan2(*(P[nz // 2, nx // 2, :2] - C[:2])))); rel = (yaw - yc + 180) % 360 - 180
    tiles = 0
    mv.D = GSV / b["ref"]
    TY = np.arange(math.floor(rel.min() / 20) * 20, rel.max() + 20, 20)
    TP = np.arange(max(-10, math.floor(pit.min() / 15) * 15), min(85, pit.max() + 15), 15)
    # FAST (4 Dec): each pixel takes the tile whose centre is nearest (the same choice as trying every tile on every pixel,
    # in one pass), and only the tiles that are used are downloaded, all at once
    cp = np.cos(np.radians(pit))
    iy0 = np.clip(np.floor((rel - TY[0]) / 20).astype(int), 0, len(TY) - 1)
    ip0 = np.clip(np.floor((pit - TP[0]) / 15).astype(int), 0, len(TP) - 1)
    bestk = np.full(rel.shape, -1); bestd = np.full(rel.shape, 1e9)
    for dy in (0, 1):
        for dp in (0, 1):
            iy = np.clip(iy0 + dy, 0, len(TY) - 1); ip = np.clip(ip0 + dp, 0, len(TP) - 1)
            dd = np.hypot((rel - TY[iy]) * cp, pit - TP[ip])
            m = dd < bestd; bestd[m] = dd[m]; bestk[m] = (iy * len(TP) + ip)[m]
    keys = {int(k): (yc + TY[k // len(TP)], TP[k % len(TP)]) for k in np.unique(bestk)}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(32) as ex:
        list(ex.map(lambda k: mv.tile(pid, *k), keys.values()))
    flat, bflat, dflat = img.reshape(-1, 3), best.reshape(-1), dn.reshape(-1, 3)
    f = (mv.TW / 2) / math.tan(math.radians(mv.FOV / 2))

    def paint(idx, ya, tp):
        fwd, rgt, up = mv.basis(ya, tp); dd_ = dflat[idx]; zf = dd_ @ fwd
        px = mv.TW / 2 + f * (dd_ @ rgt) / zf; py = mv.TH / 2 - f * (dd_ @ up) / zf
        ok = (zf > 0) & (px >= 0) & (px < mv.TW - 1) & (py >= 0) & (py < mv.TH - 1)
        if ok.any():
            t = mv.tile(pid, ya, tp); flat[idx[ok]] = mv.bilinear(t, px[ok], py[ok]); bflat[idx[ok]] = 0
        return int(ok.any())
    bk = bestk.reshape(-1)
    for k, (ya, tp) in keys.items():
        tiles += paint(np.flatnonzero(bk == k), ya, tp)
    # rare: a pixel just outside its nearest tile -> the other tiles next to it (pixels no tile can hold stay blank, as before)
    left = np.flatnonzero(bflat > 1e8)
    if len(left):
        near = {}
        for i, k in zip(left, bk[left]):
            near.setdefault(int(k), []).append(i)
        for k, idx in near.items():
            idx = np.array(idx); iy, ip = k // len(TP), k % len(TP)
            for jy in (iy - 1, iy, iy + 1):
                for jp in (ip - 1, ip, ip + 1):
                    if 0 <= jy < len(TY) and 0 <= jp < len(TP) and (jy, jp) != (iy, ip) and len(idx):
                        paint(idx, yc + TY[jy], TP[jp]); idx = idx[bflat[idx] > 1e8]
    Image.fromarray(np.where((best < 1e8)[..., None], img, 245).astype(np.uint8)).save(out, quality=92)
    return {"res_m": res, "margin_m": MARGIN, "facade_m": round(W - 2 * MARGIN, 2), "height_m": H, "tiles": tiles}


def raw_view(b, pid, x, y, out):
    """The original panorama view toward the facade middle (what the camera saw, no straightening), wide angle."""
    (lx, ly), (rx, ry) = b["lr"]
    mx, my = (lx + rx) / 2, (ly + ry) / 2
    yaw = math.degrees(math.atan2(mx - x, my - y)) % 360
    dist = math.hypot(mx - x, my - y)
    h = GROUND_M + UPPER_M * (b["front_floors"] - 1)
    pitch = min(35, math.degrees(math.atan2(h / 2 - 2.5, dist)))
    u = ("https://streetviewpixels-pa.googleapis.com/v1/thumbnail?cb_client=maps_sv.tactile"
         f"&w=1024&h=640&thumbfov=100&pitch={-pitch:.0f}&panoid={pid}&yaw={yaw:.0f}")
    if not Path(out).exists():
        Path(out).write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30).read())
    return {"yaw": round(yaw), "pitch_up": round(pitch), "fov": 100,
            "maps_link": f"https://www.google.com/maps/@?api=1&map_action=pano&pano={pid}&heading={yaw:.0f}"}


def ortho(ref, max_dates=6):
    b = building(ref)
    P = json.load(open(L(ref) / "panos.json"))
    nst = street_side_sign(ref, b)
    (lx, ly), _ = b["lr"]
    cands = []
    for p in P["captures"]:
        if not p["date"]:
            continue
        g = geometry(b, p["x"], p["y"])
        if np.dot(np.array([p["x"] - lx, p["y"] - ly]), nst) < 2:      # behind the facade line: not on the street
            continue
        g["ok"] = g["worst_end_deg"] <= 68 and g["side_m"] >= 8
        y_, m_ = p["date"][:2]
        winter = m_ in (12, 1, 2, 3)
        # geometry score: square-on and far enough to hold the whole building without steep ends
        g["geo_score"] = round(math.cos(math.radians(g["mid_off_deg"])) * min(1, g["side_m"] / 30) - g["worst_end_deg"] / 200, 3)
        cands.append({**p, **g, "winter": winter, "season": "winter (bare trees)" if winter else ("autumn" if m_ in (10, 11) else "spring/summer (leaves)")})
    by_date = {}
    for c in sorted(cands, key=lambda c: -c["geo_score"]):
        if c["ok"]:
            by_date.setdefault(tuple(c["date"]), c)
    order = sorted(by_date.values(), key=lambda c: (not c["winter"], -c["date"][0] * 12 - c["date"][1]))
    pick = order[:max_dates]
    # always keep the two best summer/other views too (for the merge baseline)
    for c in sorted((c for c in cands if c["ok"] and not c["winter"]), key=lambda c: -c["geo_score"]):
        if sum(1 for q in pick if not q["winter"]) >= 2:
            break
        if c not in pick:
            pick.append(c)
    rec = []
    for i, c in enumerate(pick, 1):
        tag = f"V{i}_{c['date'][0]}-{c['date'][1]:02d}"
        o = L(ref) / f"ortho_{tag}_PRIVATE.jpg"
        meta = render(b, c["panoid"], c["x"], c["y"], str(o))
        rv = raw_view(b, c["panoid"], c["x"], c["y"], str(L(ref) / f"raw_{tag}_PRIVATE.jpg"))
        rec.append({"tag": tag, **{k: c[k] for k in ("panoid", "lat", "lon", "date", "season", "winter", "side_m", "along_m",
                                                     "mid_off_deg", "worst_end_deg", "geo_score")}, **meta, **rv})
        print(tag, c["season"], "off", c["mid_off_deg"], "ends", c["worst_end_deg"], "side", c["side_m"])
    json.dump({"ref": ref, "address": address(ref, b), "facade_m": round(b["t1"] - b["t0"], 2),
               "floors": b["front_floors"], "captures_found": len(P["captures"]), "captures_usable": len([c for c in cands if c["ok"]]),
               "dates_found": sorted({tuple(c["date"]) for c in cands}), "rendered": rec,
               "usable": [{k: c[k] for k in ("panoid", "lat", "lon", "x", "y", "date", "winter", "along_m", "side_m", "geo_score")}
                          for c in cands if c["ok"]]},
              open(L(ref) / "orthos.json", "w"), indent=1)


# ---------------------------------------------------------------------------------------------- 4. CATASTRO (v1 baseline)
def catastro(ref):
    """v1: the Catastro facade photo, straightened by vanishing points and read + drawn automatically (Grounding DINO)."""
    ph = ROOT / "private/catastro_facade_photos" / f"{ref}.jpg"
    log = {"ref": ref}
    if not ph.exists():
        u = ("https://ovc.catastro.meh.es/OVCServWeb/OVCWcfLibres/OVCFotoFachada.svc/RecuperarFotoFachadaGet?ReferenciaCatastral=" + ref)
        try:
            data = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
            if len(data) > 3000:
                ph.write_bytes(data)
        except Exception as e:
            log["download_error"] = str(e)[:200]
    log["photo"] = ph.exists()
    out = ROOT / "3_facade/output" / ref
    if ph.exists():
        py = ROOT / "tools/train-venv/Scripts/python.exe"
        for step in ("straighten", "read", "analyse", "draw"):
            r = subprocess.run([str(py), str(CODE / "facade.py"), ref, step], capture_output=True, text=True, timeout=900)
            log[step] = "ok" if r.returncode == 0 else ("failed: " + (r.stderr.strip().splitlines() or ["?"])[-1][:200])
            if r.returncode:
                break
    log["straight"] = (out / "straight.jpg").exists()
    log["elevation"] = (out / "elevation.png").exists()
    json.dump(log, open(L(ref) / "catastro_v1.json", "w"), indent=1)
    print(log)


# ---------------------------------------------------------------------------------------------- 5. MERGE (v2a baseline)
def merge(ref):
    """Two merges on the wall plane (merge_views.py + SAM 3 obstruction masks + merge again):
    mergeA = the summer workflow of 2 Dec (up to 6 spots of the newest leafy date that has enough spots);
    mergeW = winter views from several spots and dates (trunks stand in different places in each, so they drop out)."""
    b = building(ref)
    O = json.load(open(L(ref) / "orthos.json"))
    U = O["usable"]
    def spread(cs, k=6):
        out = []
        for c in sorted(cs, key=lambda c: -c["geo_score"]):
            if all(abs(c["along_m"] - o["along_m"]) > 6 or c["date"] != o["date"] for o in out):
                out.append(c)
            if len(out) == k:
                break
        return out
    summer = [c for c in U if not c["winter"]]
    dates = sorted({tuple(c["date"]) for c in summer}, reverse=True)
    pickA = []
    for d in dates:
        pickA = spread([c for c in summer if tuple(c["date"]) == d])
        if len(pickA) >= 4:
            break
    pickW = spread([c for c in U if c["winter"]], 6)
    py3 = str(ROOT / "tools/sam3-venv/Scripts/python.exe")
    log = {}
    for name, pick in (("mergeA", pickA), ("mergeW", pickW)):
        if len(pick) < 2:
            log[name] = "not enough views"; continue
        d = GSV / ref / name
        d.mkdir(exist_ok=True)
        views = {f"{name[-1]}{i}_{c['date'][0]}-{c['date'][1]:02d}": {"panoid": c["panoid"], "lat": c["lat"], "lon": c["lon"]}
                 for i, c in enumerate(pick, 1)}
        json.dump({"ref": ref, "facade": b["lr"], "height_m": GROUND_M + UPPER_M * (b["front_floors"] - 1) + 6.0, "res_m": 0.04,
                   "views": views}, open(d / "views.json", "w"), indent=1)
        r1 = subprocess.run([sys.executable, str(CODE / "merge_views.py"), f"{ref}/{name}"], capture_output=True, text=True)
        r2 = subprocess.run([py3, str(CODE / "obstruction_masks.py"), f"{ref}/{name}"], capture_output=True, text=True)
        r3 = subprocess.run([sys.executable, str(CODE / "merge_views.py"), f"{ref}/{name}"], capture_output=True, text=True)
        log[name] = {"views": views, "first_pass": r1.stdout.strip().splitlines()[-1:], "masks": r2.returncode == 0,
                     "with_masks": r3.stdout.strip().splitlines()[-1:]}
        print(name, log[name]["with_masks"])
    json.dump(log, open(L(ref) / "merges.json", "w"), indent=1)


# ---------------------------------------------------------------------------------------------- 6. SELECT
def select(ref):
    O = json.load(open(L(ref) / "orthos.json"))
    S = json.load(open(L(ref) / "sam3.json")) if (L(ref) / "sam3.json").exists() else {}
    rows = []
    for r in O["rendered"]:
        s = S.get("views", {}).get(r["tag"], {})
        obst = s.get("obstructed_pct", None)
        r["obstructed_pct"] = obst
        r["tree_pct"] = s.get("tree_pct")
        # final score: unobstructed share counts most, then the geometry
        r["score"] = round((1 - (obst if obst is not None else 50) / 100) * 0.85 + r["geo_score"] * 0.15, 3)
        rows.append(r)
    best = max(rows, key=lambda r: r["score"])
    why = (f"{best['tag']}: {best['season']}, {best['obstructed_pct']}% of the building hidden (trees, vehicles, people; SAM 3), "
           f"{best['mid_off_deg']} deg off square-on, {best['side_m']} m from the wall; best score {best['score']} of {len(rows)} compared")
    O["rendered"] = rows; O["selected"] = best["tag"]; O["why"] = why
    json.dump(O, open(L(ref) / "orthos.json", "w"), indent=1)
    print(why)


# ---------------------------------------------------------------------------------------------- 7. DRAW (my reading)
COL = {"window": "#2C5D8F", "balcony door": "#6E9BC6", "door": "#C98A2B", "shopfront": "#3F8F5A", "balcony": "#C4473A",
       "gallery": "#8A3FA0", "garage": "#7A6A3A", "full-height window": "#1F4E79", "attic window": "#2C5D8F"}
ABBR = {"fw": "full-height window", "w": "window", "bd": "balcony door", "d": "door", "s": "shopfront", "b": "balcony", "g": "gallery", "gar": "garage", "aw": "attic window"}


def expand(R):
    """My reading (reads/<ref>.json) -> list of (kind, floor, x0, x1, seen), x in metres on the photo (0 = left end of
    the Catastro front, left as seen from the street).
      ground: [[k, x0, x1, seen]]                      ground floor openings
      typical: [{floors, cols, k, w, bw?, hidden?}]   one opening per column on those floors (bw = own balcony width)
      long: [[floor, x0, x1, seen]]                    a balcony running along several bays
      extra: [[k, floor, x0, x1, seen]]                anything else"""
    O = []
    for k, a, b, sn in R.get("ground", []):
        O.append((ABBR.get(k, k), 0, a, b, sn))
    for t in R.get("typical", []):
        hid = {tuple(h) for h in t.get("hidden", [])}
        for f in t["floors"]:
            for c in t["cols"]:
                sn = (f, c) not in hid and not t.get("all_hidden")
                O.append((ABBR.get(t["k"], t["k"]), f, c - t["w"] / 2, c + t["w"] / 2, sn))
                if t.get("bw"):
                    O.append(("balcony", f, c - t["bw"] / 2, c + t["bw"] / 2, sn))
    for f, a, b, sn in R.get("long", []):
        O.append(("balcony", f, a, b, sn))
    for k, f, a, b, sn in R.get("extra", []):
        O.append((ABBR.get(k, k), f, a, b, sn))
    # BALCONY = DOOR (user, 3 Dec, 460: "if there is a balcony, the window behind it is a full-length door through which
    # the user can access the balcony"): any window on an upper floor with a balcony in front of its middle is a balcony door
    balc = [(f, a, b) for k, f, a, b, sn in O if k == "balcony" and f > 0]
    O = [("balcony door" if k in ("window", "attic window") and f > 0 and any(bf == f and ba <= (a + b) / 2 <= bb for bf, ba, bb in balc) else k,
          f, a, b, sn) for k, f, a, b, sn in O]
    return O


def auto_top(R, b):
    """FLOOR COUNT (user, 3 Dec, 379: "count the floors in the image and what you have created ... see how much each floor
    is taking up"): when the photo shows a different number of floors than the model, the photo's floors are NOT put on the
    model's 3 m floors one by one (that left empty floors on top). The photo top (one storey above the last level read, unless
    top_m was read) is scaled onto the model top, so the photo's floors fill the model height, each as tall as it really is."""
    PL = R.get("levels_m")
    if PL and len(PL) >= 2 and not R.get("top_m") and len(PL) != b["front_floors"]:
        R["top_m"] = round(PL[-1] + (PL[-1] - PL[-2]), 2); R["top_auto"] = True
    return R



def grid_fill(ops, min_floors=3, tol=0.35):
    """PREDICT FROM REPETITION (user, 3 Dec, 9934607: "if it's literally on every other floor, obviously there is going to be an
    opening ... they maintain the columns and rows"): a column of openings found on >= min_floors upper floors is filled on every
    other upper floor that has openings but a blank at that column; the copy takes the nearest opening of that floor (kind, width,
    height) and is marked inferred. Balconies are not copied. Anything above the roof is removed later by the roof test."""
    KINDS = {"window", "balcony door", "full-height window", "gallery", "attic window"}
    up = [o for o in ops if o["floor"] >= 1 and o["kind"] in KINDS]
    attic = {o["floor"] for o in up if o["kind"] == "attic window"}
    cols = []                                    # [centre, floors]
    for o in up:
        if o["floor"] in attic:
            continue
        c = (o["x0"] + o["x1"]) / 2
        hit = next((k for k in cols if abs(k[0] - c) <= tol), None)
        if hit: hit[1].add(o["floor"])
        else: cols.append([c, {o["floor"]}])
    grid = [c for c, fl in cols if len(fl) >= min_floors]
    add = []
    for f in sorted({o["floor"] for o in up}):
        row = [o for o in up if o["floor"] == f]
        # a mansard / attic floor has its own rhythm (user, 3 Dec, 9432914: dormers sit BETWEEN the balcony columns): the
        # columns of the floors below are not copied into it, and its dormers are not copied down
        if any(o["kind"] == "attic window" for o in row):
            continue
        for c in grid:
            if any(o["x0"] - tol <= c <= o["x1"] + tol for o in row) or any(o["floor"] == f and o["x0"] <= c <= o["x1"] for o in ops):
                continue
            src = min(row, key=lambda o: abs((o["x0"] + o["x1"]) / 2 - c))
            hw = (src["x1"] - src["x0"]) / 2
            add.append({**src, "x0": round(c - hw, 2), "x1": round(c + hw, 2), "inferred": True})
    return ops + add

def to_model(R, b):
    auto_top(R, b)
    """Place the reading on the model box: width = Catastro front, floors 4,5 m + 3 m (standard opening heights)."""
    L0, R0 = R["edges_m"]
    W = b["t1"] - b["t0"]; sx = W / (R0 - L0)
    # top_m = the building's top read on the photo (user correction, 3 Dec). The City in 3D height is ALWAYS right (user):
    # the photo's floor levels and openings are scaled so that the photo top lands on the model top.
    PL = R.get("levels_m") if R.get("top_m") else None
    # height_source "photo" (user, 3 Dec, Diagonal 417: "I want the actual height"): keep the photo's height, no scaling.
    # top_model_m (3 Dec, 401): the model height the photo top belongs to (e.g. the side parts of a stepped front), default the tallest part
    fit = (R.get("top_model_m") or GROUND_M + UPPER_M * (b["front_floors"] - 1)) / R["top_m"] if PL and R.get("height_source") != "photo" else 1.0
    OH = R.get("opening_h", {})                  # per-building opening heights above the floor level, read on the photo
    lv = (lambda f: PL[f] if f < len(PL) else (PL[-1] + 3.0 / fit * (f - len(PL) + 1))) if PL else (lambda f: 0 if f == 0 else GROUND_M + UPPER_M * (f - 1))
    HM = R.get("top_model_m") or GROUND_M + UPPER_M * (b["front_floors"] - 1)   # model top: uniform openings stay under it
    ops = []
    for k, f, a, c, sn in expand(R):
        z = lv(f)
        if f == 0:
            # user, 3 Dec (375): "the door height is literally the same as the store front... don't change it": every ground
            # door / shop front / garage shares ONE head (ground_head_m read on the photo, else GROUND_HEAD); no taller main door
            z0, z1 = 0, R.get("ground_head_m") or GROUND_HEAD
            if k == "window":
                z0, z1 = 1.0, 3.0
        elif k in OH:
            z0, z1 = z + OH[k][0], z + OH[k][1]
        elif k == "full-height window":
            z0, z1 = z + 0.1, z + 2.6
        elif k == "balcony":
            z0, z1 = z, z + 1.0
        elif k == "balcony door":
            z0, z1 = z, z + (2.6 if f == 1 else 2.4)
        elif k == "window":
            z0, z1 = z + 0.9, z + 2.4
        elif k == "gallery":
            z0, z1 = z + 0.1, z + 2.9
        else:
            z0, z1 = z, z + 2.4
        ops.append({"kind": k, "floor": f, "x0": round((a - L0) * sx, 2), "x1": round((c - L0) * sx, 2),
                    # uniform_sizes (user, 3 Dec, 9933101: "same window heights, sizes, door sizes, balcony sizes, shop fronts"):
                    # only the floor level is scaled to the model, the opening keeps its real size in metres
                    "z0": round(z * fit + (z0 - z) if R.get("uniform_sizes") else z0 * fit, 2),
                    "z1": round(min(z * fit + (z1 - z), lv(f + 1) * fit - 0.15, HM - 0.15) if R.get("uniform_sizes") and f > 0
                                else (z * fit + (z1 - z) if R.get("uniform_sizes") else z1 * fit), 2), "inferred": not sn})
    # ABS (user, 3 Dec, 9934605 church: "you have stretched it too much ... do it the way it is meant to be"): buildings without
    # storeys (churches, halls) are read as openings in photo metres [k, x0, x1, z0, z1, seen], placed with the same x scale and
    # NO vertical distortion
    for k, a, c, z0, z1, sn in R.get("abs", []):
        ops.append({"kind": ABBR.get(k, k), "floor": 0 if z0 < GROUND_M else 1 + int((z0 - GROUND_M) // UPPER_M),
                    "x0": round((a - L0) * sx, 2), "x1": round((c - L0) * sx, 2), "z0": round(z0 * fit, 2), "z1": round(z1 * fit, 2), "inferred": not sn})
    ops = grid_fill(ops)
    # NOTHING OUTSIDE THE OUTLINE (user, 3 Dec, 9531602 / 9633919 / 9632704): every opening is cut at the building's ends
    for o in ops:
        o["x0"], o["x1"] = max(0.0, o["x0"]), min(W, o["x1"])
    ops = [o for o in ops if o["x1"] - o["x0"] >= 0.3]
    return ops, W


def box_levels(R, n):
    """Draft box height (always the City in 3D model's) + floor lines: the model's 4,5 + 3 m, or the photo's levels scaled to it (top_m)."""
    Hm = GROUND_M + UPPER_M * (n - 1)
    if R.get("top_m") and R.get("levels_m") and R.get("height_source") == "photo":
        return R["top_m"], R["levels_m"][1:n]
    if R.get("top_m") and R.get("levels_m"):
        Ht = R.get("top_model_m") or Hm
        ls = [round(z * Ht / R["top_m"], 2) for z in R["levels_m"][1:n]]
        while len(ls) < n - 1:                   # model floors above the photo's levels: the model's 3 m
            ls.append(round(ls[-1] + UPPER_M, 2))
        return Hm, ls
    return Hm, [GROUND_M + UPPER_M * (f - 1) for f in range(1, n)]


def draw_box(ax, ops, W, n, title, H=None, lines=None, shape=None):
    import matplotlib.patches as mp
    H = H or GROUND_M + UPPER_M * (n - 1)
    if shape:                                    # the City in 3D silhouette (stepped where the model's parts differ)
        ax.add_patch(mp.Polygon(shape, closed=True, fc="#F2F1EE", ec="#111", lw=1.2))
    else:
        ax.add_patch(mp.Rectangle((0, 0), W, H, fc="#F2F1EE", ec="#111", lw=1.2))
    for z in (lines if lines is not None else [GROUND_M + UPPER_M * (f - 1) for f in range(1, n)]):
        for x0, x1 in ([(p[0], p[1]) for p in _segs_above(shape, z)] if shape else [(0, W)]):
            ax.plot([x0, x1], [z] * 2, color="#BBB", lw=0.5)
    for o in ops:
        ax.add_patch(mp.Rectangle((o["x0"], o["z0"]), o["x1"] - o["x0"], o["z1"] - o["z0"], fill=o["kind"] == "gallery",
                                  fc="#8A3FA022", ec=COL.get(o["kind"], "#2C5D8F"), lw=1.3, ls="--" if o["inferred"] else "-"))
    ax.plot([-1, W + 1], [0, 0], color="#111", lw=2)
    ax.set_xlim(-1.5, W + 1.5); ax.set_ylim(-1.5, H + 1.5); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title(title, fontsize=9, loc="left")


def _segs_above(shape, z):
    """Runs of the stepped outline that are taller than z (floor lines are drawn only inside the model)."""
    out = []
    for (xa, za), (xb, zb) in zip(shape, shape[1:]):
        if za == zb and za > z + 0.01 and xb > xa:
            out.append((xa, xb))
    return out


def draft_json(ref):
    """The draft on the model box (draft.json) from the reading, no pictures (fast path). Returns what draw() needs."""
    b = building(ref)
    R = auto_top(json.load(open(READS / f"{ref}.json", encoding="utf-8")), b)
    O = json.load(open(L(ref) / "orthos.json"))
    src = next(r for r in O["rendered"] if r["tag"] == R["source"]) if R["source"] in [r["tag"] for r in O["rendered"]] else None
    if (READS / f"{ref}_corner.json").exists():  # corner building: one drawing per street face of the model (facade_corner.py)
        import facade_corner
        facade_corner.draw_corner(ref)
        return
    ops, W = to_model(R, b)
    n = b["front_floors"]
    # the model is ALWAYS right (user, 3 Dec, 379): an opening exists only where the model has that floor at its place
    # when the photo floors are scaled to the model height (top_m), the test is the HEIGHT, not the floor number: the photo may
    # have more or fewer floors than the model (user, 3 Dec, 379: count the floors, see how much each floor takes up)
    scaled = R.get("top_m") and R.get("height_source") != "photo"

    def roof(o):                                 # lowest model roof under the opening (both ends + middle)
        return min(GROUND_M + UPPER_M * (up_at(b, x) - 1) for x in (o["x0"] + 0.05, (o["x0"] + o["x1"]) / 2, o["x1"] - 0.05))

    def inside(o):
        up = up_at(b, (o["x0"] + o["x1"]) / 2)
        ok = o["z0"] < GROUND_M + UPPER_M * (up - 1) - 0.3 if scaled else o["floor"] < up
        # NOTHING ABOVE THE ROOF at its own x (user, 3 Dec, 9934607: "you cannot go outside the boundary")
        return ok and o["z1"] <= roof(o) + 0.05
    above = sorted({o["floor"] for o in ops if not inside(o)})
    ops = [o for o in ops if inside(o)]
    out = ROOT / "3_facade/library/drafts" / ref
    out.mkdir(parents=True, exist_ok=True)
    json.dump({"ref": ref, "address": address(ref, b), "status": "draft",
               "facade_m": round(W, 2), "floors": n, "height_m": box_levels(R, n)[0], "height_from": ("photo (user: actual height)" if R.get("height_source") == "photo" else "model; photo floors scaled to it") if R.get("top_m") else "model", "lr": b["lr"],
               "source": R["source"], "ops": ops, "floors_above_model": above, "profile": b["profile"], "notes": R.get("notes", "")}, open(out / "draft.json", "w"), indent=1)
    return b, R, O, ops, W, n, above, out


def draw(ref):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mp
    if (READS / f"{ref}_corner.json").exists():
        import facade_corner
        facade_corner.draw_corner(ref)
        return
    model3d(ref)                                 # STEP 0: the City in 3D size first (user, 3 Dec: "this is the basis")
    b, R, O, ops, W, n, above, out = draft_json(ref)
    # 1) reading on the photo(s) | draft on the model box. R["views_used"] = [{"tag", "for"}]: other straightened views whose
    # findings were combined (user, 3 Dec: "take references from two or three images"; the clearer view wins per part).
    from PIL import ImageOps
    extra = [v for v in R.get("views_used", []) if v["tag"] != R["source"]]
    fig, axs = plt.subplots(1, 2 + len(extra), figsize=(18, 9.5) if not extra else (7 * (1 + len(extra)) + 9, 10), gridspec_kw={"width_ratios": ([1.1] if not extra else [0.8] * (1 + len(extra))) + [1]})
    ax = [axs[0], axs[-1]]
    PL = R.get("levels_m")                       # floor levels READ ON THE PHOTO (real floors are not the model's 3 m)
    fit = (R.get("top_model_m") or GROUND_M + UPPER_M * (b["front_floors"] - 1)) / R["top_m"] if PL and R.get("top_m") and R.get("height_source") != "photo" else 1.0
    lv = (lambda f: PL[f] if f < len(PL) else (PL[-1] + 3.0 / fit * (f - len(PL) + 1))) if PL else (lambda f: 0 if f == 0 else GROUND_M + UPPER_M * (f - 1))
    OH = R.get("opening_h", {})
    L0, R0 = R["edges_m"]

    def photo(a, tag, title):
        if tag.startswith("merge"):
            img = Image.open(GSV / ref / tag / "merged_PRIVATE.jpg"); M = json.load(open(GSV / ref / tag / "merged.json"))
            mg, Hh, res = M["margin_m"], M["height_m"], 0.04
        else:
            r = next(r for r in O["rendered"] if r["tag"] == tag)
            img = Image.open(L(ref) / f"ortho_{tag}_PRIVATE.jpg"); mg, Hh, res = r["margin_m"], r["height_m"], r["res_m"]
        img = ImageOps.autocontrast(img.convert("RGB"), cutoff=1)      # hazy views made readable
        a.imshow(img, extent=[-mg, img.width * res - mg, 0, Hh])
        a.add_patch(mp.Rectangle((L0, 0), R0 - L0, R["top_m"] if R.get("top_m") else (R["levels_m"][-1] + 3.3) if R.get("levels_m") else GROUND_M + UPPER_M * (n - 1) + 0.5, fill=False, ec="#E5007E", lw=2.2))
        for z in (PL or [])[1:]:
            a.axhline(z, color="#00E5FF", lw=0.8, ls="-", alpha=0.8)
        for k, f, x0, x1, sn in expand(R):
            z0 = lv(f) + (0.9 if k == "window" and f else 0)
            hh = 1.0 if k == "balcony" else ((3.0 if k == "window" else R.get("ground_head_m") or GROUND_HEAD) if f == 0 else 2.3 if k != "window" else 1.5)
            # same ground head on the photo as on the draft (user, 3 Dec)
            if f and k in OH:
                z0, hh = lv(f) + OH[k][0], OH[k][1] - OH[k][0]
            a.add_patch(mp.Rectangle((x0, z0), x1 - x0, hh, fill=False, ec=COL.get(k, "#2C5D8F"), lw=1.4, ls="-" if sn else "--"))
        for c in R.get("columns", []):
            a.axvline(c, color="#E5FF00", lw=0.7, ls=":")
        a.set_xlim(L0 - 3, R0 + 3); a.set_ylim(0, min(Hh, (R.get("top_m") or Hh) + 4))
        a.set_title(title, fontsize=9, loc="left")
        a.set_xlabel("m along the front, left to right as seen from the street")

    photo(ax[0], R["source"], f"Main view {R['source']} (left = {R.get('left_neighbour', '?')}). Pink box = this building.\n"
                              "Cyan = floor levels read on the photo; boxes = what was read (dashed = inferred).")
    for i, v in enumerate(extra):
        import textwrap
        photo(axs[1 + i], v["tag"], textwrap.fill(f"Also read on {v['tag']}: {v['for']}", 70))
    BH, BL = box_levels(R, n)
    draw_box(ax[1], ops, W, n, f"DRAFT · {address(ref, b)} · {W:.1f} m · G+{n - 1} · "
                                + ((f"actual height {BH:.1f} m read on the photo (model {GROUND_M + UPPER_M * (n - 1):.1f} m)\n" if R.get("height_source") == "photo"
                                    else f"model height {BH:.1f} m; photo top {R['top_m']:.1f} m and its floors scaled to it\n") if R.get("top_m") else "model 4,5 + 3 m\n")
                                + f"solid = seen on the photo; dashed = inferred ({R.get('inferred_by', 'pattern')[:70]})"
                                + (f"\nphoto floors {above} are above the model box: not drawn (model floors to check)" if above else ""), BH, BL, shape=outline(b))
    for k, c in COL.items():
        ax[1].plot([], [], color=c, lw=2, label=k)
    ax[1].legend(loc="lower center", bbox_to_anchor=(0.5, -0.09), ncol=4, fontsize=8, frameon=False)
    fig.text(0.01, 0.005, "PRIVATE · Google Street View (private use) · Catastro INSPIRE · NOMAD draft, not approved", fontsize=7, color="#666")
    plt.tight_layout(); fig.savefig(out / "draft_PRIVATE.png", dpi=95); plt.close(fig)
    compare(ref, b, R, ops, W)
    print("draft:", out / "draft_PRIVATE.png", len(ops), "openings")


def sam_ops(ref, tag, b, R):
    """SAM 3's own boxes on one view, put on the model box with the same edges (no rules, no snapping)."""
    S = json.load(open(L(ref) / "sam3.json"))["views"].get(tag)
    if not S:
        return None
    L0, R0 = R["edges_m"]; W = b["t1"] - b["t0"]; sx = W / (R0 - L0)
    ops = []
    for o in S["sam3_openings"]:
        if o["x1"] < L0 or o["x0"] > R0:
            continue
        ops.append({"kind": o["kind"], "x0": (o["x0"] - L0) * sx, "x1": (o["x1"] - L0) * sx, "z0": o["z0"], "z1": o["z1"], "inferred": False})
    return ops


def compare(ref, b, R, ops, W):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = b["front_floors"]
    O = json.load(open(L(ref) / "orthos.json"))
    panels = []
    m3 = ROOT / "3_facade/library/drafts" / ref / "model3d_city.png"
    if m3.exists():                              # STEP 0 first (user, 3 Dec): the City in 3D size every method is drawn on
        panels.append(("img", m3, "STEP 0 · City in 3D model: the facade's size" + chr(10) + "(always right; every method below is drawn on it)"))
    v1 = ROOT / "3_facade/output" / ref / "elevation.png"
    if v1.exists():
        panels.append(("img", v1, "v1 · Catastro photo, straightened by vanishing points,\nread by Grounding DINO + rules (automatic)"))
    if (L(ref) / "sam3.json").exists():
        for tag, t in (("mergeA", "A · SAM 3 by itself on the SUMMER merge\n(views merged on the wall, no rules)"),
                       ("mergeW", "A2 · SAM 3 by itself on the WINTER merge"),
                       (O.get("selected"), f"B · SAM 3 by itself on the chosen photo {O.get('selected')}")):
            so = sam_ops(ref, tag, b, R) if tag else None
            if so is not None:
                panels.append(("ops", so, t))
    panels.append(("ops", ops, f"C · read by eye on {R['source']} + rules (symmetry test,\nrepetition, model heights) — THE DRAFT"))
    fig, ax = plt.subplots(1, len(panels), figsize=(6.2 * len(panels), 7.5))
    ax = np.atleast_1d(ax)
    for a, (k, v, t) in zip(ax, panels):
        if k == "img":
            a.imshow(Image.open(v)); a.axis("off"); a.set_title(t, fontsize=9, loc="left")
        else:
            draw_box(a, v, W, n, t, shape=outline(b))
    for k, c in COL.items():
        ax[-1].plot([], [], color=c, lw=2, label=k)
    fig.legend(*ax[-1].get_legend_handles_labels(), loc="lower center", ncol=7, fontsize=8, frameon=False)
    fig.suptitle(f"{address(ref, b)} · how much each method finds by itself", fontsize=11, x=0.01, ha="left")
    plt.tight_layout(rect=(0, 0.05, 1, 0.95))
    fig.savefig(ROOT / "3_facade/library/drafts" / ref / "compare_PRIVATE.png", dpi=85); plt.close(fig)


# ---------------------------------------------------------------------------------------------- 8. SHEET (the record)
def sheet(ref):
    """Every photo taken, every straightening, the scores, the choice: one picture, for the library."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mp
    b = building(ref)
    O = json.load(open(L(ref) / "orthos.json"))
    rv = O["rendered"]
    nc = max(len(rv), 4)
    fig = plt.figure(figsize=(3.2 * nc, 23))
    gs = fig.add_gridspec(5, nc, height_ratios=[1.3, 0.8, 1.25, 1.1, 1.1])
    W = b["t1"] - b["t0"]; Hm = GROUND_M + UPPER_M * (b["front_floors"] - 1)
    # row 0 = STEP 0, the City in 3D model (user, 3 Dec: "the basis of any facade development"; in Methods and Record too)
    dr0 = ROOT / "3_facade/library/drafts" / ref
    m3 = [f for f in (dr0 / "model3d_city.png", dr0 / "corner_faces_PRIVATE.png") if f.exists()]
    for j, f in enumerate(m3):
        a = fig.add_subplot(gs[0, j * (nc // len(m3)):(j + 1) * (nc // len(m3)) if j < len(m3) - 1 else nc]); a.axis("off")
        a.imshow(Image.open(f)); a.set_title("STEP 0 · City in 3D model: the size of the facade (always right)" if j == 0 else
                                             "STEP 0 · corner: the model's street faces unfolded + photos on them", fontsize=10, loc="left")
    gs = gs[1:, :].subgridspec(4, nc, height_ratios=[0.8, 1.25, 1.1, 1.1])
    for i, r in enumerate(rv):
        a = fig.add_subplot(gs[0, i]); a.imshow(Image.open(L(ref) / f"raw_{r['tag']}_PRIVATE.jpg")); a.axis("off")
        a.set_title(f"{r['tag']} · {r['season'].split(' ')[0]}\noriginal view, {r['side_m']:.0f} m away", fontsize=8, loc="left",
                    color="#C4473A" if r["tag"] == O.get("selected") else "#111")
        a = fig.add_subplot(gs[1, i]); im = Image.open(L(ref) / f"ortho_{r['tag']}_PRIVATE.jpg")
        a.imshow(im, extent=[-r["margin_m"], im.width * r["res_m"] - r["margin_m"], 0, r["height_m"]])
        a.add_patch(mp.Rectangle((0, 0), W, Hm, fill=False, ec="#E5007E", lw=1.6))
        a.axis("off")
        sel = r["tag"] == O.get("selected")
        a.set_title(f"straightened on the wall · {r['mid_off_deg']}° off square-on\n"
                    f"hidden {r.get('obstructed_pct', '?')}% (trees {r.get('tree_pct', '?')}%) · score {r.get('score', '?')}"
                    + ("\n★ CHOSEN" if sel else ""), fontsize=8, loc="left", color="#C4473A" if sel else "#111")
    # row 3: v1 Catastro
    ph = ROOT / "private/catastro_facade_photos" / f"{ref}.jpg"; st = ROOT / "3_facade/output" / ref / "straight.jpg"
    v1 = json.load(open(L(ref) / "catastro_v1.json")) if (L(ref) / "catastro_v1.json").exists() else {}
    for j, (f, t) in enumerate([(ph, "v1 input: Catastro facade photo"), (st, "v1 straightened (vanishing points): " + str(v1.get("straighten", "not run"))),
                                (ROOT / "3_facade/output" / ref / "elevation.png", "v1 automatic drawing: " + str(v1.get("draw", "not run")))]):
        a = fig.add_subplot(gs[2, j]); a.axis("off"); a.set_title(t[:70], fontsize=8, loc="left")
        if f.exists():
            a.imshow(Image.open(f))
        else:
            a.text(0.5, 0.5, "none", ha="center")
    # row 3/4: merges, chosen, draft
    k = 3
    for nm, t in (("mergeA", "v2a: summer views merged on the wall + SAM 3 masks"), ("mergeW", "v2b: winter views merged + SAM 3 masks")):
        f = GSV / ref / nm / "merged_PRIVATE.jpg"
        if k < nc:
            a = fig.add_subplot(gs[2, k]); a.axis("off"); a.set_title(t, fontsize=8, loc="left"); k += 1
            if f.exists():
                a.imshow(Image.open(f))
    dr = ROOT / "3_facade/library/drafts" / ref
    for j, (f, t) in enumerate([(dr / "draft_PRIVATE.png", "v2c: chosen photo read by eye -> DRAFT on the model box"),
                                (dr / "compare_PRIVATE.png", "what each method finds by itself")]):
        a = fig.add_subplot(gs[3, j * (nc // 2):(j + 1) * (nc // 2)]); a.axis("off"); a.set_title(t, fontsize=9, loc="left")
        if f.exists():
            a.imshow(Image.open(f))
    fig.suptitle(f"{address(ref, b)} ({ref}) · {O['captures_found']} captures found within 75 m, "
                 f"{O['captures_usable']} usable, {len(O['dates_found'])} dates · {len(rv)} straightened and compared\n"
                 f"CHOSEN: {O.get('why', '-')}", fontsize=11, x=0.01, ha="left")
    plt.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(dr / "record_PRIVATE.jpg", dpi=70); plt.close(fig)
    print("record:", dr / "record_PRIVATE.jpg")


def elevations(out=None):
    """Drawing-only elevations (no photo) of every facade on the map: approved (app/data/facades.json) and drafts
    (facades_auto.json), drawn from the numbers alone. For the team: the outcome without the Street View pictures."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.lines as ml
    out = Path(out or ROOT / "3_facade/output/elevations"); out.mkdir(parents=True, exist_ok=True)
    n_ = 0
    for fn, st in (("facades.json", "approved"), ("facades_auto.json", "draft, not yet approved")):
        p = ROOT / "app/data" / fn
        if not p.exists():
            continue
        for key, f in json.load(open(p, encoding="utf-8")).items():
            ops = [{"kind": o[1], "x0": o[2], "x1": o[3], "z0": o[4], "z1": o[5], "inferred": bool(o[6])} for o in f["ops"]]
            W, H, lines = f["w"], f["h"], f.get("lines") or [0.0]
            fig, ax = plt.subplots(figsize=(max(4, W / 3), max(5, H / 3) + 1.2))
            draw_box(ax, ops, W, len(lines), "", H=H, lines=[z for z in lines if 0 < z < H])
            ax.set_xlim(-1.5, W + 1.5); ax.set_ylim(-1.5, H + 1); ax.set_aspect("equal"); ax.axis("off")
            ax.set_title(f"{f.get('address') or key} · {key}" + chr(10) + f"{W:.2f} m × {H:.1f} m · {st}", fontsize=9, loc="left")
            kinds = sorted({o["kind"] for o in ops})
            ax.legend([ml.Line2D([], [], color=COL.get(k, "#2C5D8F"), lw=2) for k in kinds], kinds, fontsize=7,
                      loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3, frameon=False)
            fig.text(0.01, 0.005, "Drawn by NOMAD from its own measurements (no photo). Dashed = inferred from repetition.", fontsize=6)
            fig.savefig(out / f"{key}.png", dpi=130, bbox_inches="tight"); plt.close(fig); n_ += 1
    print(n_, "elevations ->", out)


if __name__ == "__main__":
    cmd = sys.argv[1]
    arg = sys.argv[2] if len(sys.argv) > 2 else None
    {"street": street, "panos": panos, "ortho": ortho, "catastro": catastro, "merge": merge, "select": select,
     "draw": draw, "sheet": sheet, "elevations": elevations}[cmd](arg)
