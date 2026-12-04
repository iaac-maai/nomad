"""NOMAD - FAST facade on a City in 3D click (user, 4 Dec 2026: "it should happen immediately, 10-15 seconds max").

Same method and rules as facade_auto.py, without the waiting:
  - ONE process stays open (tools/sam3-venv): SAM 3, the Catastro footprints and the Street View index are loaded once
  - the nearest Street View spot comes from the city-wide cache of every panorama seen so far (a short walk only when
    the building is new ground), then that spot's own dates; ONE best view (winter first, square-on, whole front)
  - every photo tile of that view is downloaded at once (16 at a time), then straightened onto the wall plane
  - SAM 3 on that one view (window, door, balcony, shop window), read with the rulebook (facade_auto.auto_read),
    drawn on the City in 3D box (draft.json) and put on the map (facades_auto.json)
  - the booklet page, sheets and pictures follow in the background (facade_auto.py finish <ref>)

Run: tools/sam3-venv/Scripts/python 3_facade/code/facade_fast.py serve      (library_server.py starts it)
     tools/sam3-venv/Scripts/python 3_facade/code/facade_fast.py <ref> ...  (one-off, prints the time of each step)
PRIVATE: Street View stays on this computer (private/google_streetview_PRIVATE/<ref>/lib/).
"""
import json
import math
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))
import facade_library as F   # noqa: E402
import facade_auto as A      # noqa: E402

OPEN = {"window": "window", "door": "door", "balcony": "balcony", "shopfront": "shop window"}
NEAR_OK = 30.0        # m: a cached panorama this close to the facade middle needs no walk
RES = 0.04            # m per pixel of the straightened view (library: 0.03; SAM 3 reads it at 1008 px anyway)


class Fast:
    def __init__(self):
        import torch
        from transformers import Sam3Model, Sam3Processor
        t = time.time()
        src = str(F.ROOT / "tools/models/sam3")
        self.torch, self.dev = torch, ("cuda" if torch.cuda.is_available() else "cpu")
        self.proc = Sam3Processor.from_pretrained(src)
        self.model = Sam3Model.from_pretrained(src, dtype=torch.bfloat16 if self.dev == "cuda" else torch.float32).to(self.dev).eval()
        self._blockers()
        import street_elevation as SE
        self.SE = SE
        self.E = json.load(open(F.ROOT / "0_shared_input/catastro/entrances.json", encoding="utf-8"))
        self.pano = {}                                      # panoid -> (x, y): every live panorama seen so far
        for f in (F.GSV / "_photometa").glob("*.json"):
            if f.name != "seeds.json":
                try:
                    self._index(json.load(open(f, encoding="utf-8")))
                except Exception:
                    pass
        self.ready = round(time.time() - t, 1)

    def _blockers(self):
        """Every Catastro footprint with floors above ground, in one spatial index (sight-line test)."""
        from shapely.geometry import Polygon
        from shapely.strtree import STRtree
        polys, refs = [], []
        for r, v in F.footprints().items():
            for part in v.get("parts") or []:
                if (part.get("up") or 0) < 1:
                    continue
                for poly in part["poly"]:
                    try:
                        g = Polygon(poly[0], poly[1:])
                    except Exception:
                        continue
                    if g.is_valid and g.area > 1:
                        polys.append(g); refs.append(r)
        self.bl_poly, self.bl_ref, self.bl_tree = polys, refs, STRtree(polys)

    def blocked(self, ref, b, x, y):
        """True when another building stands between the camera and the front (its middle or either end)."""
        from shapely.geometry import LineString
        (lx, ly), (rx, ry) = b["lr"]
        for f in (0.1, 0.5, 0.9):                           # just inside each end, and the middle
            tx, ty = lx + (rx - lx) * f, ly + (ry - ly) * f
            ln = LineString([(x, y), (tx, ty)])
            for i in self.bl_tree.query(ln):
                if self.bl_ref[i] != ref and ln.intersection(self.bl_poly[i]).length > 0.5:
                    return True
        return False

    def _index(self, lst):
        for p in lst:
            if not p.get("historical") and p["panoid"] not in self.pano:
                self.pano[p["panoid"]] = F.to.transform(p["lon"], p["lat"])

    def meta(self, pid):
        lst = F.photometa(pid)
        self._index(lst)
        return lst

    # ------------------------------------------------------------------ step 0: the City in 3D front (no drawing)
    def front(self, ref):
        blk = F.STREET / f"{ref[:5]}_street_elevation.json"
        if blk.exists() and any(r["ref"] == ref for r in json.load(open(blk, encoding="utf-8"))["buildings"]):
            return
        if (F.STREET / "by_ref" / f"{ref}.json").exists():
            return
        app = json.load(open(F.ROOT / "app/data/facades.json", encoding="utf-8"))
        rows, L, u, block, _ = self.SE.compute(ref, F.footprints(), self.E, app)
        out = {"block": block, "street_from": ref, "buildings": [{k: v for k, v in r.items() if k != "parts"} for r in rows]}
        (F.STREET / "by_ref").mkdir(parents=True, exist_ok=True)
        json.dump(out, open(F.STREET / "by_ref" / f"{ref}.json", "w", encoding="utf-8"), indent=1)
        if not blk.exists():                                # first building of its block: the block file too
            json.dump(out, open(blk, "w", encoding="utf-8"), indent=1)

    # ------------------------------------------------------------------ step 1: Street View captures near the front
    def captures(self, b):
        (lx, ly), (rx, ry) = b["lr"]
        mx, my = (lx + rx) / 2, (ly + ry) / 2
        d = lambda q: math.hypot(q[0] - mx, q[1] - my)
        known = {}

        def add(lst):
            for p in lst:
                x, y = F.to.transform(p["lon"], p["lat"])
                p["x"], p["y"], p["dist"] = x, y, math.hypot(x - mx, y - my)
                if p["panoid"] not in known or (p["date"] and not known[p["panoid"]]["date"]):
                    known[p["panoid"]] = p
        fetched = set()
        start = min(self.pano, key=lambda k: d(self.pano[k]))
        add(self.meta(start)); fetched.add(start)
        for _ in range(60):                                 # short walk only on new ground
            live = [p for p in known.values() if not p["historical"]]
            if min(p["dist"] for p in live) <= NEAR_OK and any(known[q]["dist"] <= NEAR_OK for q in fetched if q in known):
                break
            cur = sorted((p for p in live if p["panoid"] not in fetched), key=lambda p: p["dist"])
            if not cur:
                break
            fetched.add(cur[0]["panoid"]); add(self.meta(cur[0]["panoid"]))
        near = sorted((p for p in known.values() if not p["historical"] and p["dist"] <= 75 and p["panoid"] not in fetched),
                      key=lambda p: p["dist"])[:12]
        with ThreadPoolExecutor(12) as ex:                   # each nearby spot lists its own earlier captures (dates)
            for lst in ex.map(lambda p: self.meta(p["panoid"]), near):
                add(lst)
        return [p for p in known.values() if p["dist"] <= 75 and p["date"]]

    # ------------------------------------------------------------------ step 2: the one best view, straightened
    def best(self, ref, b, caps):
        try:
            return self._best(ref, b, caps, 68, 8) + (False,)
        except RuntimeError:                                # wide fronts: accept steeper ends (still the whole front)
            return self._best(ref, b, caps, 76, 6) + (True,)

    def _best(self, ref, b, caps, max_end, min_side):
        nst = F.street_side_sign(ref, b)
        (lx, ly), _ = b["lr"]
        cands, hidden = [], 0
        for p in caps:
            if np.dot(np.array([p["x"] - lx, p["y"] - ly]), nst) < 2:
                continue                                    # behind the facade line
            g = F.geometry(b, p["x"], p["y"])
            if not (g["worst_end_deg"] <= max_end and g["side_m"] >= min_side):
                continue
            if self.blocked(ref, b, p["x"], p["y"]):
                hidden += 1
                continue                                    # a neighbour building stands in front: SAM 3 would read its wall
            g["geo_score"] = round(math.cos(math.radians(g["mid_off_deg"])) * min(1, g["side_m"] / 30) - g["worst_end_deg"] / 200, 3)
            m_ = p["date"][1]
            cands.append({**p, **g, "winter": m_ in (12, 1, 2, 3)})
        if not cands:
            raise RuntimeError("other buildings stand between every Street View spot and this front (it faces a courtyard or a neighbour, not a street)"
                               if hidden else "no Street View capture sees this front square-on from the street")
        # winter first (bare trees), then the best geometry of the most recent winters (same order as facade_library.ortho)
        by_date = {}
        for c in sorted(cands, key=lambda c: -c["geo_score"]):
            by_date.setdefault(tuple(c["date"]), c)
        order = sorted(by_date.values(), key=lambda c: (not c["winter"], -round(c["geo_score"], 1), -c["date"][0] * 12 - c["date"][1]))
        return order[0], len(cands)

    def straighten(self, ref, b, c):
        tag = f"F1_{c['date'][0]}-{c['date'][1]:02d}"
        F.L(ref)
        o = F.L(ref) / f"ortho_{tag}_PRIVATE.jpg"
        meta = F.render(b, c["panoid"], c["x"], c["y"], str(o), res=RES)
        rec = {"tag": tag, **{k: c[k] for k in ("panoid", "lat", "lon", "date", "winter", "side_m", "along_m", "mid_off_deg",
                                                "worst_end_deg", "geo_score")},
               "season": "winter (bare trees)" if c["winter"] else "other", **meta}
        return tag, o, rec

    # ------------------------------------------------------------------ step 3: SAM 3 on that view
    def sam(self, path, rec):
        torch = self.torch
        im = Image.open(path).convert("RGB")
        ii = self.proc(images=im, return_tensors="pt").to(self.dev)
        with torch.no_grad():
            ve = self.model.get_vision_features(pixel_values=ii.pixel_values.to(self.model.dtype))
        sizes = ii.get("original_sizes").tolist()
        res, mg, H = rec["res_m"], rec["margin_m"], rec["height_m"]
        ops = []
        for kind, wd in OPEN.items():
            ti = self.proc(text=wd, return_tensors="pt").to(self.dev)
            with torch.no_grad():
                out = self.model(vision_embeds=ve, input_ids=ti.input_ids, attention_mask=ti.get("attention_mask"))
            r = self.proc.post_process_instance_segmentation(out, threshold=0.35, mask_threshold=0.5, target_sizes=sizes)[0]
            if not len(r["masks"]):
                continue
            M = r["masks"] > 0.5                              # mask extents on the GPU, all masks at once (same numbers as np.nonzero)
            cols, rows, n = M.any(1), M.any(2), M.flatten(1).sum(1)
            Wd, Hd = M.shape[2], M.shape[1]
            x0 = cols.float().argmax(1); x1 = Wd - 1 - cols.flip(1).float().argmax(1)
            y0 = rows.float().argmax(1); y1 = Hd - 1 - rows.flip(1).float().argmax(1)
            for i, s_ in enumerate(r["scores"].float().cpu().tolist()):
                if int(n[i]) < 30:
                    continue
                ops.append({"kind": kind, "score": round(s_, 2),
                            "x0": round(int(x0[i]) * res - mg, 2), "x1": round(int(x1[i]) * res - mg, 2),
                            "z0": round(H - int(y1[i]) * res, 2), "z1": round(H - int(y0[i]) * res, 2)})
        return ops

    # ------------------------------------------------------------------ the whole click
    def run(self, ref):
        T, t = {}, time.time()
        def lap(k):
            nonlocal t
            T[k] = round(time.time() - t, 2); t = time.time()
        A.status(ref, state="running", step="City in 3D front", msg="", weak="")
        rd = F.READS / f"{ref}.json"
        if (F.READS / f"{ref}_corner.json").exists() or rd.exists() and not json.load(open(rd, encoding="utf-8")).get("auto"):
            if (F.ROOT / "3_facade/library/drafts" / ref / "draft.json").exists():
                A.status(ref, state="done", step="done", msg="Read by eye in the library: its drawing is in the booklet.")
                A.export(); return {"ref": ref, "ok": True, "times": T, "library": True}
            raise RuntimeError("read by eye in the library but not drawn yet")
        self.front(ref); b = F.building(ref); lap("front")
        A.status(ref, step="Street View near the front", number=b.get("number"), floors=b["front_floors"], width=round(b["t1"] - b["t0"], 2))
        caps = self.captures(b); lap("street view")
        c, usable, steep = self.best(ref, b, caps)
        A.status(ref, step=f"straightening the {c['date'][0]}-{c['date'][1]:02d} view onto the wall")
        tag, path, rec = self.straighten(ref, b, c); lap("straighten")
        A.status(ref, step="SAM 3 reading the photo")
        ops = self.sam(path, rec); lap("sam 3")
        F.L(ref)
        json.dump({"ref": ref, "address": F.address(ref, b), "facade_m": round(b["t1"] - b["t0"], 2),
                   "floors": b["front_floors"], "captures_found": len(caps), "captures_usable": usable, "rendered": [rec],
                   "selected": tag, "why": f"{tag}: fast path, one view ({rec['season']}, {rec['mid_off_deg']} deg off square-on)",
                   "usable": []}, open(F.L(ref) / "orthos.json", "w"), indent=1)
        json.dump({"views": {tag: {"obstructed_pct": None, "sam3_openings": ops}}}, open(F.L(ref) / "sam3.json", "w"), indent=1)
        A.status(ref, step="reading with the rulebook")
        R = A.auto_read(ref)
        F.draft_json(ref); lap("read + draft")
        weak = R.get("weak") or ""
        D = json.load(open(F.ROOT / "3_facade/library/drafts" / ref / "draft.json", encoding="utf-8"))
        inf = sum(1 for o in D["ops"] if o.get("inferred")) / max(1, len(D["ops"]))
        if not weak and inf > 0.5:
            weak = f"{round(100 * inf)} % of the openings inferred, not seen"
        if steep:
            weak = (weak + "; " if weak else "") + "only a steep view of this front"
        A.status(ref, state="done", step="done", weak=weak,
                 msg="Draft on the map; its booklet page follows in a minute." + (f" Weak read ({weak}): needs reading by eye." if weak else ""))
        A.export(); lap("map")
        return {"ref": ref, "ok": True, "times": T, "total": round(sum(T.values()), 1), "openings": len(ops), "weak": weak}


def main():
    f = Fast()
    if sys.argv[1:] == ["serve"]:
        print(json.dumps({"ready": f.ready}), flush=True)
        for line in sys.stdin:
            ref = line.strip()
            if not ref:
                continue
            try:
                out = f.run(ref)
            except BaseException as e:                     # SystemExit too (a tile or the block front failed)
                msg = str(e)[:300] or type(e).__name__
                A.status(ref, state="error", msg=msg)
                out = {"ref": ref, "ok": False, "msg": msg}
            print(json.dumps(out), flush=True)
        return
    print("loaded in", f.ready, "s")
    for ref in sys.argv[1:]:
        print(json.dumps(f.run(ref)))


if __name__ == "__main__":
    main()
