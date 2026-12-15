# -*- coding: utf-8 -*-
"""NOMAD - the real openings of an approved facade, on a shop's street wall (checklist item 8, 14 Dec 2026).

An approved facade (app/data/facades.json, made by 3_facade/code/facade.py export) lists its openings as
[floor, kind, x0, x1, z0, z1, inferred]: x along the facade line from its left end lr[0] (as seen from the street),
z up from the street. This file puts the ground-floor openings in a shop's own coordinates, so the plan generator
(plan3.OPENINGS) can light rooms from the real windows and shop fronts instead of the assumed 60 % x 1,5 m glass.

  for_shop(ref, origin_utm)  -> {"line": [a, b], "ops": [...], "address", "w"} in shop coordinates, or None
  covers(...)                -> plain-Python helpers used by plan3 (also run in IronPython: no f-strings)

Assumption (not law): every existing ground-floor opening (shop front, window, door, garage) can be glazed when the shop
becomes homes; the solid wall stays solid (no new opening is cut). Openings marked inferred were hidden (trees) and drawn
from the floors above.
"""
import io
import json
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FACADES = os.path.join(ROOT, "app", "data", "facades.json")
ON_LINE = 0.6            # m: a room's front edge counts as on the facade when both ends are this close to its line
_CACHE = {}


def facades():
    """Approved library facades (app/data/facades.json) + facades a user ACCEPTED in the app (14 Dec 2026, user: "through the
    final facade, the floor plan is made"): 3_facade/library/accepted.json -> drafts/<ref>/draft.json. Approved wins."""
    if "f" not in _CACHE:
        with io.open(FACADES, encoding="utf-8") as f:
            out = json.load(f)
        acc_p = os.path.join(ROOT, "3_facade", "library", "accepted.json")
        acc = json.load(io.open(acc_p, encoding="utf-8")) if os.path.exists(acc_p) else {}
        for ref in acc:
            dp = os.path.join(ROOT, "3_facade", "library", "drafts", ref, "draft.json")
            if ref in out or not os.path.exists(dp):
                continue
            d = json.load(io.open(dp, encoding="utf-8"))
            out[ref] = {"lr": d["lr"], "address": d.get("address", ""), "w": d["facade_m"], "h": d.get("height_m"),
                        "ops": [[o["floor"], o["kind"], o["x0"], o["x1"], o["z0"], o["z1"], 1 if o.get("inferred") else 0] for o in d["ops"]],
                        "source": "facade accepted in the app (Street View, private use)", "accepted": True}
        _CACHE["f"] = out
    return _CACHE["f"]


def for_shop(ref, origin_utm):
    """Ground-floor openings of the approved facade of building `ref`, in the shop frame (UTM minus origin_utm)."""
    fa = facades().get((ref or "")[:14])
    if not fa or not origin_utm:
        return None
    (ax, ay), (bx, by) = fa["lr"]
    ox, oy = origin_utm
    a, b = (ax - ox, ay - oy), (bx - ox, by - oy)
    L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    k = L / max(fa["w"], 0.01)                     # facade width and line length agree (fit_model); scale just in case
    ops = []
    for op in fa["ops"]:
        if op[0] != 0:
            continue
        ops.append({"kind": op[1], "x0": op[2] * k, "x1": op[3] * k, "z0": op[4], "z1": op[5], "inferred": bool(op[6])})
    return {"line": [list(a), list(b)], "ops": ops, "address": fa.get("address", ""), "w": round(L, 2),
            "source": fa.get("source", "")}


def _along(line, p):
    """(distance along the facade line from its left end, distance off the line) of point p."""
    (ax, ay), (bx, by) = line
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    t = (p[0] - ax) * ux + (p[1] - ay) * uy
    off = abs((p[0] - ax) * uy - (p[1] - ay) * ux)
    return t, off


def glass(real, a, b, floor_h=2.5):
    """Real glass (m2) on the wall edge a-b counted between 0 and floor_h above the floor (Decret 141/2012 Annex 1
    3.9.1 counts openings between 0 and 2,5 m), and how many openings it meets. None when a-b is not on the facade line."""
    ta, oa = _along(real["line"], a)
    tb, ob = _along(real["line"], b)
    if oa > ON_LINE or ob > ON_LINE:
        return None
    lo, hi = min(ta, tb), max(ta, tb)
    m2, n, inf = 0.0, 0, 0
    for op in real["ops"]:
        ov = min(hi, op["x1"]) - max(lo, op["x0"])
        h = min(op["z1"], floor_h) - max(op["z0"], 0.0)
        if ov > 0.05 and h > 0:
            m2 += ov * h
            n += 1
            inf += op["inferred"]
    return m2, n, inf


def door_at(real, p, width=0.9):
    """Is there an existing opening that reaches the ground at point p (on the facade line) at least `width` wide?
    None when p is not on the facade line."""
    t, off = _along(real["line"], p)
    if off > ON_LINE:
        return None
    for op in real["ops"]:
        if op["z0"] <= 0.15 and op["x1"] - op["x0"] >= width - 0.05 and op["x0"] - 0.05 <= t <= op["x1"] + 0.05:
            return op["kind"]
    return False


def export():
    """app/data/facade_openings.json: for every approved facade whose building has a shop outline, its ground-floor
    openings in that outline's frame (the browser sends them to the engine with the shop). Private like facades.json:
    the safe-to-share copy empties it (app/code/make_share.py)."""
    S = json.load(open(os.path.join(ROOT, "2_building", "output", "real_shops", "shells.json"), encoding="utf-8"))
    out = {}
    for ref in facades():
        if ref in S and S[ref].get("origin_utm"):
            r = for_shop(ref, S[ref]["origin_utm"])
            r["line"] = [[round(v, 3) for v in q] for q in r["line"]]
            r["ops"] = [dict(o, x0=round(o["x0"], 3), x1=round(o["x1"], 3)) for o in r["ops"]]
            r.pop("source", None)
            if facades()[ref].get("accepted"):
                r["accepted"] = True
            out[ref] = r
    path = os.path.join(ROOT, "app", "data", "facade_openings.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("%d buildings with real openings -> %s" % (len(out), path))


if __name__ == "__main__" and sys.argv[1:] == ["export"]:
    export()
elif __name__ == "__main__":

    S = json.load(open(os.path.join(ROOT, "2_building", "output", "real_shops", "shells.json"), encoding="utf-8"))
    for ref in facades():
        if ref in S:
            r = for_shop(ref, S[ref]["origin_utm"])
            print(ref, r["address"], "%d ground openings" % len(r["ops"]),
                  [(o["kind"], round(o["x0"], 2), round(o["x1"], 2), o["z1"]) for o in r["ops"]])
