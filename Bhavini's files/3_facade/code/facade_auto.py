"""NOMAD facade library - AUTOMATIC DRAFT for any building clicked on the City in 3D (user, 4 Dec 2026: "the moment we
click on a facade, the facade should be generated ... this is how we grow our dataset").

One run = the library workflow without the by-eye reading, with the rulebook (3_facade/library/learnings.json) applied
in code:
  0. City in 3D front of the block (street_elevation.py)            R02
  1. Street View captures near the facade (walk from the nearest known panorama)
  2. every capture projected onto the wall plane (ortho)
  3. SAM 3: what hides the building + windows / doors / balconies on every view
  4. least-hidden view chosen (select)                                R11
  5. AUTO READING from SAM 3 boxes on the chosen view (+ the other views where they agree):
       rows -> model floors, one height per row and kind               R04 R05 R14
       columns clustered over the floors, one width per column         R07 R08
       mirrored about the facade axis when the symmetry test passes    R06
       balcony -> the opening behind it is a balcony door              R10
       repeated columns filled where hidden (grid_fill, dashed)        R09
       nothing outside the model box or above its roof                 R01 R03
  6. draft on the model box + sheet, added to the booklet ("Yet to be reviewed") for approval  R20
  7. app/data/facades_auto.json (drafts, shown pale on the 3D map) and app/data/facades.json (APPROVED only)
A draft never becomes "approved" here: it waits in the booklet like every other facade.

Run (.venv):  python 3_facade/code/facade_auto.py <ref>        one building
              python 3_facade/code/facade_auto.py export       rebuild the two app files only
Status: 3_facade/library/auto/<ref>.json  {state: queued|running|done|error, step, msg, t}
PRIVATE: Street View derivatives stay on this computer (private/, app/data is emptied in the share copy).
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "3_facade/code"
LIB = ROOT / "3_facade/library"
AUTO = LIB / "auto"
READS = LIB / "reads"
DRAFTS = LIB / "drafts"
FROZEN = ROOT / "3_facade/output/approved_library"
APP = ROOT / "app/data"
GSV = ROOT / "private/google_streetview_PRIVATE"
PY = str(ROOT / ".venv/Scripts/python.exe")
PY3 = str(ROOT / "tools/sam3-venv/Scripts/python.exe")
G, U = 4.5, 3.0
MIN_SCORE = 0.40


def status(ref, **kw):
    AUTO.mkdir(parents=True, exist_ok=True)
    f = AUTO / f"{ref}.json"
    s = json.load(open(f, encoding="utf-8")) if f.exists() else {"ref": ref}
    s.update(kw, t=time.strftime("%Y-%m-%d %H:%M:%S"))
    f.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    return s


def run(args, py=PY, timeout=1800):
    r = subprocess.run([py] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, cwd=ROOT)
    if r.returncode:
        raise RuntimeError(((r.stderr or "").strip().splitlines() or (r.stdout or "").strip().splitlines() or ["?"])[-1][:300])
    return r.stdout


# ------------------------------------------------------------------------------------------- 5. AUTO READING (rules)
def cluster(vals, tol):
    """1-D clusters: sorted values split where the gap is larger than tol -> list of lists."""
    out = []
    for v in sorted(vals):
        if out and v - out[-1][-1] <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return out


def med(a):
    a = sorted(a)
    return a[len(a) // 2] if a else None


def auto_read(ref):
    sys.path.insert(0, str(CODE))
    import facade_library as F
    b = F.building(ref)
    W = round(b["t1"] - b["t0"], 2); n = b["front_floors"]
    O = json.load(open(F.L(ref) / "orthos.json"))
    S = json.load(open(F.L(ref) / "sam3.json"))["views"]
    tag = O.get("selected") or O["rendered"][0]["tag"]
    W0 = W
    boxes = []
    for o in S.get(tag, {}).get("sam3_openings", []):
        cx = (o["x0"] + o["x1"]) / 2
        if o["score"] < MIN_SCORE or not (0.1 < cx < W0 - 0.1) or o["z1"] - o["z0"] < 0.4:
            continue                                   # R01 only what is inside the building's own front
        cut = max(0.0, -o["x0"]) + max(0.0, o["x1"] - W0)
        if cut > 0.25 * (o["x1"] - o["x0"]):
            continue                                   # mostly on the neighbour: theirs, not ours
        boxes.append({**o, "x0": max(0.0, o["x0"]), "x1": min(W0, o["x1"])})
    if not boxes:
        raise RuntimeError(f"SAM 3 found no window, door or balcony on {tag}")
    # one box per opening: overlapping boxes (any kind but balcony) keep the best score
    def iou(a, b):
        ix = max(0, min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])); iz = max(0, min(a["z1"], b["z1"]) - max(a["z0"], b["z0"]))
        i = ix * iz; u = (a["x1"] - a["x0"]) * (a["z1"] - a["z0"]) + (b["x1"] - b["x0"]) * (b["z1"] - b["z0"]) - i
        return i / u if u else 0
    kept = []
    for o in sorted(boxes, key=lambda o: -o["score"]):
        if o["kind"] != "balcony" and o["z1"] - o["z0"] > 4.5:
            continue                                   # a box taller than a floor spans two openings: not an opening
        if any(iou(o, k) > 0.35 and (o["kind"] == "balcony") == (k["kind"] == "balcony") for k in kept):
            continue
        kept.append(o)
    boxes = kept
    if not boxes:
        raise RuntimeError(f"SAM 3 read nothing usable on {tag} (trees or an oblique view): this building needs reading by eye")
    # ground = openings that start at the street (sill < 1 m); upper rows = the rest, clustered by height
    street = min(o["z0"] for o in boxes)              # the photo's street line = the lowest box foot
    gnd = [o for o in boxes if o["kind"] != "balcony" and o["z0"] < street + 2.2 and o["z1"] < street + 5.5]
    upp = [o for o in boxes if o["kind"] != "balcony" and o["z0"] >= 1.0 and o["z0"] > max([g["z1"] for g in gnd] or [0]) - 0.5]
    rows = cluster([(o["z0"] + o["z1"]) / 2 for o in upp], 1.2)
    ground = [[0]] if gnd else []
    upper = [r for r in rows if len(r) >= 2]           # a row seen once is noise
    floor_of = {}
    for i, r in enumerate(upper, 1):
        for v in r:
            floor_of[round(v, 3)] = i if i <= n - 1 else None
    ops = []
    for o in gnd:
        k = o["kind"]
        if k == "window" and o["x1"] - o["x0"] > 2.0:
            k = "shopfront"
        ops.append({"k": k, "f": 0, "x0": o["x0"], "x1": o["x1"], "s": o["score"]})
    for o in upp:
        f = floor_of.get(round((o["z0"] + o["z1"]) / 2, 3))
        if f is None:
            continue
        ops.append({"k": "door" if o["kind"] == "door" else "window", "f": f, "x0": o["x0"], "x1": o["x1"], "s": o["score"]})
    # balconies: on the floor whose row sits just above them
    balc = []
    for o in boxes:
        if o["kind"] != "balcony":
            continue
        zc = o["z1"]
        cand = [(abs(med(r) - zc - 0.8), i) for i, r in enumerate(upper, 1) if i <= n - 1]
        if cand:
            f = min(cand)[1]
            if any(bl["f"] == f and min(bl["x1"], o["x1"]) - max(bl["x0"], o["x0"]) > 0.3 for bl in balc):
                continue                               # same balcony seen twice
            balc.append({"f": f, "x0": o["x0"], "x1": o["x1"]})
    # R07/R08 columns over the upper floors (centres within 0,6 m, seen on >= 2 floors)
    up = [o for o in ops if o["f"] > 0]
    cols = []
    for c in cluster([(o["x0"] + o["x1"]) / 2 for o in up], 0.6):
        fl = {o["f"] for o in up if abs((o["x0"] + o["x1"]) / 2 - med(c)) <= 0.6}
        if len(fl) >= 2:
            cols.append(round(sum(c) / len(c), 2))
    # R06 symmetry test about the facade middle: every column has a mirror within 0,6 m
    axis = W / 2
    sym = bool(cols) and all(any(abs((2 * axis - c) - d) <= 0.6 for d in cols) for c in cols)
    if sym:
        cols = sorted({round((c + (2 * axis - min(cols, key=lambda d: abs(d - (2 * axis - c))))) / 2, 2) for c in cols}
                      | {round(2 * axis - (c + (2 * axis - min(cols, key=lambda d: abs(d - (2 * axis - c))))) / 2, 2) for c in cols})
    # snap every upper opening to its column: ONE width per column (R07), kind per floor (balcony behind -> bd)
    def on_balc(f, c):
        return any(bl["f"] == f and bl["x0"] - 0.2 <= c <= bl["x1"] + 0.2 for bl in balc)
    typical, extra = [], []
    for c in cols:
        mine = [o for o in up if abs((o["x0"] + o["x1"]) / 2 - c) <= 0.7]
        w = round(med([o["x1"] - o["x0"] for o in mine]), 2)
        fl = sorted({o["f"] for o in mine})
        if len(fl) >= 2 and fl[-1] - fl[0] + 1 > len(fl):
            fl = list(range(fl[0], fl[-1] + 1))        # R11 predict from repetition: a gap inside the run is hidden
        for k in ("bd", "w"):
            ff = [f for f in fl if (on_balc(f, c) or any(o["f"] == f and o["k"] == "door" for o in mine)) == (k == "bd")]
            if ff:
                typical.append({"floors": ff, "cols": [c], "k": k, "w": w,
                                "hidden": [[f, c] for f in ff if not any(o["f"] == f for o in mine)]})
    loose = [o for o in up if not any(abs((o["x0"] + o["x1"]) / 2 - c) <= 0.7 for c in cols)]
    for o in loose:
        extra.append(["w" if o["k"] == "window" else "bd", o["f"], round(o["x0"], 2), round(o["x1"], 2), True])
    seen_cols = list(cols)
    # R11 predict from repetition: the column spacing runs over the whole front, inside gaps too (inferred)
    if len(cols) >= 2:
        gaps = sorted(b2 - a2 for a2, b2 in zip(cols, cols[1:]))
        p = gaps[len(gaps) // 2]
        if p >= 1.5:
            new = []
            x = cols[0] - p
            while x >= 0.6:
                new.append(round(x, 2)); x -= p
            x = cols[-1] + p
            while x <= W - 0.6:
                new.append(round(x, 2)); x += p
            for a2, b2 in zip(cols, cols[1:]):
                m = round((b2 - a2) / p)
                for i in range(1, m):
                    new.append(round(a2 + i * (b2 - a2) / m, 2))
            for x in new:
                src = min(cols, key=lambda d: abs(d - x))
                for t in [t for t in typical if t["cols"][0] == src]:
                    typical.append({**t, "cols": [x], "hidden": [[f, x] for f in t["floors"]]})
            cols = sorted(cols + new)
    # one row system: every column runs over every upper floor of the model (unseen floors inferred)
    for x in cols:
        ts = [t for t in typical if t["cols"][0] == x]
        miss = [f for f in range(1, n) if not any(f in t["floors"] for t in ts)]
        if ts and miss:
            tw = next((t for t in ts if t["k"] == "w"), ts[0])
            tw["floors"] = sorted(tw["floors"] + miss); tw["hidden"] = tw["hidden"] + [[f, x] for f in miss]
    # no two openings overlap: a column's width stops 0,15 m short of the next column's opening (strip windows stay strips)
    cs = sorted(cols)
    for t in typical:
        c = t["cols"][0]
        nb = [d for d in cs if abs(d - c) > 0.05]
        if nb:
            gap = min(abs(d - c) for d in nb)
            t["w"] = round(max(0.4, min(t["w"], gap - 0.15)), 2)
    # STRIP WINDOWS: when the windows of most floors run along the front (union >= 70 % of the width), the floor is one
    # band of glass, not columns: one strip per floor, same ends on every floor (median), unseen floors inferred
    def cover(f):
        iv = sorted((o["x0"], o["x1"]) for o in up if o["f"] == f and o["k"] == "window")
        tot, e = 0.0, -1e9
        for a2, b2 in iv:
            if b2 > e:
                tot += b2 - max(a2, e); e = b2
        return tot, (iv[0][0] if iv else None), (max(b2 for _, b2 in iv) if iv else None)
    fl_seen = sorted({o["f"] for o in up})
    cv = {f: cover(f) for f in fl_seen}
    strip = [f for f in fl_seen if cv[f][0] >= 0.7 * W]
    if fl_seen and len(strip) >= max(2, 0.6 * len(fl_seen)):
        x0s = sorted(cv[f][1] for f in strip); x1s = sorted(cv[f][2] for f in strip)
        sx0, sx1 = round(x0s[len(x0s) // 2], 2), round(x1s[len(x1s) // 2], 2)
        typical = [t for t in typical if t["k"] != "w"]
        extra = [e for e in extra if e[0] != "w"]
        for f in range(1, n):
            extra.append(["w", f, sx0, sx1, f in strip])
        cols = []
    # R07 one design per column: a balcony over one column takes that column's median balcony width, centred on it
    for c in cols:
        one = [bl for bl in balc if bl["x0"] - 0.2 <= c <= bl["x1"] + 0.2
               and sum(bl["x0"] - 0.2 <= d <= bl["x1"] + 0.2 for d in cols) == 1]
        if len(one) >= 2:
            bw = med([bl["x1"] - bl["x0"] for bl in one])
            for bl in one:
                bl["x0"], bl["x1"] = max(0.0, c - bw / 2), min(W, c + bw / 2)
    for bl in balc:
        extra.append(["b", bl["f"], round(bl["x0"], 2), round(bl["x1"], 2), True])
    # ground: doors / shop fronts / windows; R05 one head is applied in to_model; mirrored when the facade is
    gr = []
    for o in [o for o in ops if o["f"] == 0]:
        k = {"door": "d", "shopfront": "s"}.get(o["k"], "w")
        gr.append([k, round(o["x0"], 2), round(o["x1"], 2), True])
    if sym:
        for g in list(gr):
            m0, m1 = round(2 * axis - g[2], 2), round(2 * axis - g[1], 2)
            if not any(abs(h[1] - m0) < 0.8 for h in gr):
                gr.append([g[0], m0, m1, False])
    if not typical and not gr:
        raise RuntimeError(f"SAM 3 read nothing usable on {tag} (trees or an oblique view): this building needs reading by eye")
    sg = sorted(b2 - a2 for a2, b2 in zip(seen_cols, seen_cols[1:]))
    weak = ("fewer than 2 columns seen" if len(seen_cols) < 2 else
            f"columns seen {sg[len(sg) // 2]:.1f} m apart (too wide: bays missed)" if sg[len(sg) // 2] > 6 else
            f"only {len(up)} upper openings seen" if len(up) < 6 else "")
    R = {"source": tag, "views_used": [{"tag": tag, "for": "automatic SAM 3 read"}], "auto": True, "weak": weak, "edges_m": [0.0, W], "photo_edges_m": [0.0, W],
         "ground": sorted(gr, key=lambda g: g[1]), "typical": typical, "extra": extra, "long": [],
         "symmetry": f"{'passed' if sym else 'failed'} (axis {axis:.2f} m, {len(cols)} columns)",
         "floors_seen": f"{len(ground) and 1}+{len(upper)} rows of openings on the photo, model G+{n - 1}",
         "boundary": "Catastro front ends (automatic draft: not yet checked by eye)",
         "notes": (f"AUTOMATIC DRAFT from the 3D map: SAM 3 boxes on {tag} ({len(boxes)} found, score >= {MIN_SCORE}), "
                   "rulebook R04-R14 applied in code. Waits for review in the booklet." + (f" WEAK READ: {weak}; needs reading by eye." if weak else ""))}
    (READS / f"{ref}.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    return R


# ------------------------------------------------------------------------------------------- 7. APP FILES
def to_app(d, ref, kind):
    """draft.json (single front or corner faces) -> the app's facade format: [floor, kind, x0, x1, z0, z1, inferred]."""
    faces = d.get("faces") or [{"name": "front", "lr": d["lr"], "facade_m": d["facade_m"], "ops": d["ops"],
                                "profile": d.get("profile") or [[0, d["facade_m"], d.get("floors", 1)]]}]
    out = []
    for f in faces:
        up = max(p[2] for p in f.get("profile") or [[0, 0, 1]]) or 1
        out.append({"name": f.get("name", "front"), "lr": f["lr"], "w": f["facade_m"], "h": G + U * (up - 1),
                    "ops": [[o["floor"], o["kind"], o["x0"], o["x1"], o["z0"], o["z1"], int(bool(o.get("inferred")))] for o in f["ops"]]})
    main = max(out, key=lambda f: f["w"]) if d.get("faces") else out[0]
    n = round((main["h"] - G) / U) + 1
    e = {**{k: main[k] for k in ("lr", "w", "h", "ops")}, "lines": [0.0] + [G + U * i for i in range(n - 1)],
         "rule": {"ground_m": G, "upper_m": U, "source": "City in 3D model (4.5 m ground floor + 3 m per upper floor)"},
         "address": d.get("address") or ref, "status": kind,
         "source": ("Facade library: Street View read on the wall plane, drawn on the City in 3D model, " +
                    ("approved by the user." if kind == "approved" else "AUTOMATIC DRAFT, not yet approved."))}
    if d.get("faces"):
        e["faces"] = out
    return e


def export():
    """facades.json = APPROVED only (facade.py ones kept + every approved library facade, from a frozen copy);
    facades_auto.json = automatic drafts not yet approved."""
    D = json.load(open(LIB / "decisions.json", encoding="utf-8"))
    FA = json.load(open(APP / "facades.json", encoding="utf-8"))
    keep = {r: v for r, v in FA.items() if v.get("status") != "approved"}          # facade.py approvals (413, Sortidor, 381)
    approved = [r for r, v in D.items() if v.get("d") == "approve"]
    n = 0
    for ref in approved:
        src = DRAFTS / ref / "draft.json"
        fz = FROZEN / ref / "draft.json"
        if not fz.exists():                       # R20: the copy taken at approval is the one shown, never re-drawn
            if not src.exists():
                continue
            fz.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, fz)
        if ref in keep:                           # facade.py approval wins (fitted, measured copy)
            continue
        keep[ref] = to_app(json.load(open(fz, encoding="utf-8")), ref, "approved"); n += 1
    (APP / "facades.json").write_text(json.dumps(keep, ensure_ascii=False), encoding="utf-8")
    auto = {}
    for f in AUTO.glob("*.json") if AUTO.exists() else []:
        s = json.load(open(f, encoding="utf-8")); ref = s["ref"]
        if ref in keep or not (DRAFTS / ref / "draft.json").exists() or s.get("state") != "done":
            continue
        auto[ref] = to_app(json.load(open(DRAFTS / ref / "draft.json", encoding="utf-8")), ref, "auto")
    (APP / "facades_auto.json").write_text(json.dumps(auto, ensure_ascii=False), encoding="utf-8")
    print(f"facades.json {len(keep)} approved ({n} from the library) · facades_auto.json {len(auto)} drafts")


def to_booklet(ref, number):
    B = json.load(open(LIB / "buildings.json", encoding="utf-8"))
    if not any(b["ref"] == ref for b in B["buildings"]):
        B["buildings"].append({"block": ref[:5], "street": "From the 3D map · automatic draft", "ref": ref,
                               "number": number or "", "approved": False, "auto": True})
        (LIB / "buildings.json").write_text(json.dumps(B, ensure_ascii=False, indent=1), encoding="utf-8")


def front(ref):
    """Step 0 City in 3D front for one building, WITHOUT changing its block's shared street file (other facades of the
    block - approved ones too - are drawn from it): the run is kept as street/by_ref/<ref>.json, the block file restored."""
    st = ROOT / "3_facade" / "output" / "street"
    blk, png = st / f"{ref[:5]}_street_elevation.json", st / f"{ref[:5]}_street_elevation_PRIVATE.png"
    if blk.exists() and any(r["ref"] == ref for r in json.load(open(blk, encoding="utf-8"))["buildings"]):
        return
    keep = {f: f.read_bytes() for f in (blk, png) if f.exists()}
    run([str(CODE / "street_elevation.py"), ref])
    (st / "by_ref").mkdir(exist_ok=True)
    shutil.copy2(blk, st / "by_ref" / f"{ref}.json")
    if png.exists():
        shutil.copy2(png, st / "by_ref" / f"{ref}_PRIVATE.png")
    for f, b in keep.items():
        f.write_bytes(b)


def generate(ref):
    status(ref, state="running", step="City in 3D front", msg="")
    weak = ""
    try:
        if (READS / f"{ref}_corner.json").exists() or (READS / f"{ref}.json").exists() and not json.load(open(READS / f"{ref}.json", encoding="utf-8")).get("auto"):
            status(ref, step="already read by eye"); run([str(CODE / "facade_library.py"), "draw", ref])
        else:
            front(ref)
            sys.path.insert(0, str(CODE)); import facade_library as F
            b = F.building(ref)
            status(ref, step="Street View captures", number=b.get("number"), floors=b["front_floors"], width=round(b["t1"] - b["t0"], 2))
            run([str(CODE / "facade_library.py"), "panos", ref], timeout=900)
            status(ref, step="straightening every view onto the wall")
            run([str(CODE / "facade_library.py"), "ortho", ref], timeout=1800)
            status(ref, step="SAM 3: what hides it, and its openings")
            run([str(CODE / "facade_library_sam3.py"), ref], py=PY3, timeout=1800)
            status(ref, step="choosing the least hidden view")
            run([str(CODE / "facade_library.py"), "select", ref])
            status(ref, step="reading with the rulebook")
            weak = auto_read(ref).get("weak")
            status(ref, step="drawing on the City in 3D box")
            run([str(CODE / "facade_library.py"), "draw", ref])
        status(ref, step="sheet + booklet")
        try:
            run([str(CODE / "facade_library.py"), "sheet", ref])
        except Exception:
            pass
        num = json.load(open(AUTO / f"{ref}.json", encoding="utf-8")).get("number")
        to_booklet(ref, num)
        run([str(CODE / "facade_library_page.py")])
        status(ref, state="done", step="done", msg="Draft ready: in the booklet under 'Yet to be reviewed'." + (f" Weak read ({weak}): needs reading by eye." if weak else ""), weak=weak)
        export()
    except Exception as e:
        status(ref, state="error", msg=str(e)[:300])
        raise


def finish(ref):
    """After the fast path (facade_fast.py) put the draft on the map: the pictures, the sheet and the booklet page."""
    try:
        run([str(CODE / "facade_library.py"), "draw", ref])
        try:
            run([str(CODE / "facade_library.py"), "sheet", ref])
        except Exception:
            pass
        num = json.load(open(AUTO / f"{ref}.json", encoding="utf-8")).get("number")
        to_booklet(ref, num)
        run([str(CODE / "facade_library_page.py")])
        st = json.load(open(AUTO / f"{ref}.json", encoding="utf-8"))
        status(ref, msg=st.get("msg", "").replace("its booklet page follows in a minute", "in the booklet under 'Yet to be reviewed'"))
    except Exception as e:
        print("finish failed", ref, e)


if __name__ == "__main__":
    if sys.argv[1] == "export":
        export()
    elif sys.argv[1] == "finish":
        finish(sys.argv[2])
    else:
        generate(sys.argv[1])
