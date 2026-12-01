"""City-wide daylight screening of Barcelona's empty ground-floor shops (no machine learning).

For every premises row of the 2024 census (app/data/premises.json) this gives, at the shop's street facade:
  1. VSC, the Vertical Sky Component (BRE method, CIE standard overcast sky L(t) ~ 1 + 2 sin t), in %;
  2. winter sun hours (21 Sep - 21 Mar) on the same point, from the Barcelona TMYx weather file:
     main = sun above the obstruction profile AND direct normal irradiance > 120 W/m2 (WMO sunshine);
     geometric = sun above the obstruction profile only.
Classes (BRE screening, UK guidance, not Spanish law): good >= 27 %, borderline 15-27 %, poor < 15 %.

Geometry (all inputs read only):
  shops      Bars's files/app/data/premises.json (rows in this order = shop_idx, also the order of Alvaro's green.json)
  buildings  Bars's files/app/data/city/t_*.json: Catastro INSPIRE building parts with floors above ground;
             height = ground floor (4 m main run, 5 m sensitivity) + 3 m per upper floor (our assumption, not law)
  facades    Bars's files/app/data/city/index.json -> "shops": street-facade segments [x1, y1, x2, y2, answer, ref14]
  borders    Bhavini's files/app/data/amb_base.json -> "towns" (neighbouring municipalities; tiles stop at the border)
  weather    data/ESP_CT_Barcelona.081800_TMYx/*.epw (git-ignored)
Method per facade segment: reference point = middle of the segment, 0.1 m outside, 1.95 m high. Outward side = the
side not inside the own building. Rejected: party wall (another building within 0.3 m) and no open space (a building
within 3 m straight out). Obstruction angle per azimuth -90..+90 deg (1 deg) from every building wall within 150 m;
the shop's own building is ignored only within the first 1.0 m. Corner shops: nearest segment of the shop's ref, plus
every segment of the same ref within 15 m of it; best VSC reported, with each facade direction.

Run from the repo root (conda env cadaster):
  python "Bars's files/5_daylight/code/vsc_city.py" run          # 4 m main run + 5 m sensitivity -> output/*.csv
  python -m pytest "Bars's files/5_daylight/code/test_vsc_city.py" -q
"""
import argparse
import base64
import collections
import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import shapely

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "Bars's files/app/data"
OUT = REPO / "Bars's files/5_daylight/output"
EPW = REPO / "data/ESP_CT_Barcelona.081800_TMYx/ESP_CT_Barcelona.081800_TMYx.epw"
TOWNS = REPO / "Bhavini's files/app/data/amb_base.json"

Z_REF, OFFSET = 1.95, 0.1          # reference point: 1.95 m high, 0.1 m outside the facade line
RADIUS, OWN_SKIP = 150.0, 1.0      # obstructions within 150 m; own building ignored only within 1.0 m
PARTY, OPEN_RAY = 0.3, 3.0         # party wall: other building within 0.3 m; open space: nothing within 3 m straight out
CORNER, FAR, MIN_SEG = 15.0, 30.0, 1.0
UPPER = 3.0                        # m per upper floor (our assumption)
GOOD, BORDERLINE = 27.0, 15.0      # BRE screening classes (UK guidance, not Spanish law)
DNI_SUN = 120.0                    # W/m2, WMO threshold for bright sunshine
PHI = np.arange(-90.0, 91.0, 1.0)  # azimuth from the facade normal, deg
SKY_H = 7 * math.pi / 3            # horizontal illuminance of the whole CIE overcast sky (units of Lz/3)


# ---------------------------------------------------------------------------------------------- buildings
class City:
    """Building parts as extruded polygons: parts = [(ref, floors above ground incl. ground floor, ring), ...]."""

    def __init__(self, parts):
        self.ref_id, polys, refs, ups, rings = {}, [], [], [], []
        for ref, floors, ring in parts:
            r = np.asarray(ring, float)
            if len(r) > 1 and np.allclose(r[0], r[-1]):
                r = r[:-1]
            if len(r) < 3:
                continue
            g = shapely.Polygon(r)
            polys.append(g if g.is_valid else g.buffer(0))
            refs.append(self.ref_id.setdefault(ref, len(self.ref_id)))
            ups.append(floors)
            rings.append(r)
        self.part_ref = np.asarray(refs, int)
        self.part_up = np.asarray(ups, float)
        self.count = np.asarray([len(r) for r in rings], int)
        self.start = np.concatenate([[0], np.cumsum(self.count)[:-1]]).astype(int)
        self.P = np.concatenate(rings) if rings else np.zeros((0, 2))
        self.Q = np.concatenate([np.roll(r, -1, axis=0) for r in rings]) if rings else np.zeros((0, 2))
        self.edge_part = np.repeat(np.arange(len(rings)), self.count)
        self.geoms = np.asarray(polys, dtype=object)
        self.tree = shapely.STRtree(polys)

    @classmethod
    def from_tiles(cls, folder):
        parts = []
        for f in sorted(Path(folder).glob("t_*.json")):
            t = json.loads(f.read_text(encoding="utf-8"))
            xy = np.frombuffer(base64.b64decode(t["xy"]), dtype="<i2").astype(float).reshape(-1, 2) / 10.0
            xy += (t["x0"], t["y0"])
            k = 0
            for n, up, bid in zip(t["n"], t["up"], t["bid"]):
                parts.append((t["b"][bid][0], up, xy[k:k + n]))
                k += n
        return cls(parts)

    def edges_near(self, xy, radius):
        x, y = xy
        idx = self.tree.query(shapely.box(x - radius, y - radius, x + radius, y + radius))
        if idx.size == 0:
            return np.zeros(0, int)
        cnt = self.count[idx]
        return np.repeat(self.start[idx] - np.concatenate([[0], np.cumsum(cnt)[:-1]]), cnt) + np.arange(cnt.sum())

    def parts_at(self, xy, distance=0.0):
        p = shapely.Point(*xy)
        if distance > 0:
            return self.tree.query(p, predicate="dwithin", distance=distance)
        return self.tree.query(p, predicate="intersects")


def _cast(city, xy, bearings, own_ref=None, ground=4.0, z=Z_REF, radius=RADIUS, own_skip=OWN_SKIP):
    """Rays from xy along the bearings (deg). Returns (obstruction angle in deg >= 0, distance to the first wall)."""
    b = np.radians(np.asarray(bearings, float))
    u = np.stack([np.sin(b), np.cos(b)], axis=1)                       # (K, 2), x = east, y = north
    e = city.edges_near(xy, radius)
    if e.size == 0:
        return np.zeros(len(b)), np.full(len(b), np.inf)
    P = city.P[e]
    D = city.Q[e] - P
    part = city.edge_part[e]
    H = ground + UPPER * (city.part_up[part] - 1.0)
    own = city.part_ref[part] == city.ref_id.get(own_ref, -1)
    w = P - np.asarray(xy, float)
    den = u[:, :1] * D[:, 1] - u[:, 1:] * D[:, 0]                       # u x D
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (w[:, 0] * D[:, 1] - w[:, 1] * D[:, 0]) / den               # (w x D) / (u x D)
        s = (w[:, 0] * u[:, 1:] - w[:, 1] * u[:, :1]) / den             # (w x u) / (u x D)
    hit = (np.abs(den) > 1e-12) & (t > 1e-9) & (s >= 0) & (s <= 1) & (t <= radius) & ~(own & (t < own_skip))
    elev = np.where(hit, np.degrees(np.arctan2(H - z, np.where(hit, t, 1.0))), -90.0)
    return np.maximum(elev.max(axis=1), 0.0), np.where(hit, t, np.inf).min(axis=1)


def horizon(city, xy, bearing, own_ref=None, ground=4.0, z=Z_REF, radius=RADIUS, own_skip=OWN_SKIP):
    """Obstruction angle (deg, >= 0) for azimuths -90..+90 deg (1 deg) around the facade normal `bearing`."""
    return _cast(city, xy, bearing + PHI, own_ref, ground, z, radius, own_skip)[0]


# ---------------------------------------------------------------------------------------------- sky
def _sky_above(alpha_rad):
    """Integral over altitude alpha..90 deg of (1 + 2 sin t) cos^2 t dt: the CIE overcast sky on a vertical plane."""
    a = alpha_rad
    return math.pi / 4 - a / 2 - np.sin(2 * a) / 4 + 2 * np.cos(a) ** 3 / 3


def vsc(alpha_deg):
    """Vertical Sky Component in % from the obstruction profile at PHI (open sky = 39.6 %)."""
    phi = np.radians(PHI)
    return float(100 * np.trapezoid(_sky_above(np.radians(alpha_deg)) * np.cos(phi), phi) / SKY_H)


def vsc_wall(d, h, n=20001):
    """Closed-form check: VSC in front of an infinite parallel wall at distance d, h above the reference point."""
    phi = np.linspace(-math.pi / 2, math.pi / 2, n)
    a = np.arctan(h * np.cos(phi) / d) if h > 0 else np.zeros(n)
    return float(100 * np.trapezoid(_sky_above(a) * np.cos(phi), phi) / SKY_H)


# ---------------------------------------------------------------------------------------------- sun
def load_sun(epw=EPW):
    """Sun positions (mid-hour, local standard time) and DNI for every winter hour 21 Sep - 21 Mar with the sun up."""
    import pandas as pd
    from pvlib.solarposition import get_solarposition
    lines = Path(epw).read_text(encoding="utf-8", errors="replace").splitlines()
    loc = lines[0].split(",")
    lat, lon, tz, alt = float(loc[6]), float(loc[7]), float(loc[8]), float(loc[9])
    stamps, dni = [], []
    for line in lines[8:]:
        f = line.split(",")
        m, d, h = int(f[1]), int(f[2]), int(f[3])
        if (m, d) == (2, 29) or not ((m, d) >= (9, 21) or (m, d) <= (3, 21)):
            continue
        stamps.append(pd.Timestamp(year=2023, month=m, day=d, hour=h - 1, minute=30))   # EPW hour h covers h-1..h
        dni.append(float(f[14]))
    times = pd.DatetimeIndex(stamps).tz_localize("Etc/GMT%+d" % -int(tz))
    sp = get_solarposition(times, lat, lon, altitude=alt)
    el = sp["apparent_elevation"].to_numpy()
    up = el > 0
    return {"az": sp["azimuth"].to_numpy()[up], "el": el[up], "dni": np.asarray(dni)[up], "hours": len(stamps)}


def sun_hours(alpha_deg, bearing, sun):
    """(geometric hours, WMO hours): sun in front of the facade and above the obstruction profile (and DNI > 120)."""
    phi = (sun["az"] - bearing + 180.0) % 360.0 - 180.0
    vis = (np.abs(phi) < 90.0) & (sun["el"] > np.interp(phi, PHI, alpha_deg))
    return int(vis.sum()), int((vis & (sun["dni"] > DNI_SUN)).sum())


# ---------------------------------------------------------------------------------------------- facades
def facade(city, seg, own_ref):
    """Check one facade segment (x1, y1, x2, y2): outward side, reference point, party wall, open space."""
    a, b = np.asarray(seg[:2], float), np.asarray(seg[2:4], float)
    length = float(np.hypot(*(b - a)))
    mid = (a + b) / 2
    t = (b - a) / length if length > 0 else np.array([1.0, 0.0])
    n0 = np.array([-t[1], t[0]])
    own_id = city.ref_id.get(own_ref, -1)
    near = city.tree.query(shapely.box(*(mid - 30), *(mid + 30)))
    own_geoms = city.geoms[near[city.part_ref[near] == own_id]]
    sides = []
    for s in (1.0, -1.0):
        probe = mid + s * 1.5 * n0
        parts = city.parts_at(probe)
        d_own = float(shapely.distance(own_geoms, shapely.Point(*probe)).min()) if len(own_geoms) else 99.0
        free = _cast(city, mid + s * OFFSET * n0, [math.degrees(math.atan2(*(s * n0)))], own_ref, radius=30.0)[1][0]
        sides.append((bool((city.part_ref[parts] == own_id).any()), -round(d_own, 1), parts.size > 0, -min(free, 30.0), s))
    guess = sides[0][0] == sides[1][0]                                   # neither (or both) side inside own building
    s = min(sides)[4]               # not inside own building, then farther from it, then not inside another, then freer
    n = s * n0
    point = mid + OFFSET * n
    out = {"ok": False, "reason": "", "bearing": math.degrees(math.atan2(n[0], n[1])) % 360.0,
           "point": (float(point[0]), float(point[1])), "length": length, "normal_guess": bool(guess)}
    if length < MIN_SEG:
        out["reason"] = "short"
    elif (city.part_ref[city.parts_at(point, PARTY)] != own_id).any():
        out["reason"] = "party_wall"
    elif _cast(city, point, [out["bearing"]], own_ref, radius=OPEN_RAY)[1][0] <= OPEN_RAY:
        out["reason"] = "no_open_space"
    else:
        out["ok"] = True
    return out


def _seg_dist(p, s):
    a, b = np.asarray(s[:2], float), np.asarray(s[2:4], float)
    d = b - a
    k = 0.0 if not d.any() else float(np.clip(np.dot(np.asarray(p, float) - a, d) / np.dot(d, d), 0, 1))
    return float(np.hypot(*(np.asarray(p, float) - (a + k * d))))


def classify(v):
    return "good" if v >= GOOD else "borderline" if v >= BORDERLINE else "poor"


# ---------------------------------------------------------------------------------------------- city run
COLS = ["shop_idx", "key", "duplicate_of", "ref", "street", "num", "barri", "district", "housing", "status",
        "vsc_best", "bearing_best", "sun_h_wmo", "sun_h_geo", "sun_h_wmo_max", "n_facades", "facades",
        "n_segments", "n_valid", "invalid_reasons", "dist_facade_m", "far_from_facade", "seg_removed",
        "border_missing_neighbours", "normal_guess"]


def border_towns():
    T = json.loads(TOWNS.read_text(encoding="utf-8"))["towns"]
    names, polys = [], []
    for t in T:
        if t["town"].strip().lower() == "barcelona":
            continue
        for ring in t["rings"]:
            if len(ring) >= 3:
                g = shapely.Polygon(ring)
                polys.append(g if g.is_valid else g.buffer(0))
                names.append(t["town"])
    return names, shapely.STRtree(polys)


def screen(grounds=(4.0, 5.0)):
    t0 = time.time()
    P = json.loads((DATA / "premises.json").read_text(encoding="utf-8"))
    c = {k: i for i, k in enumerate(P["cols"])}
    rows = P["rows"]
    city = City.from_tiles(DATA / "city")
    segs = collections.defaultdict(list)
    for s in json.loads((DATA / "city/index.json").read_text(encoding="utf-8"))["shops"]:
        segs[s[5]].append(s)
    sun = load_sun()
    tnames, ttree = border_towns()
    print("loaded: %d premises, %d building parts, %d facade segments, %d winter sun-up hours of %d (%.0f s)"
          % (len(rows), len(city.part_up), sum(map(len, segs.values())), len(sun["az"]), sun["hours"], time.time() - t0))
    fcache, hcache, first = {}, {}, {}
    out = {g: [] for g in grounds}
    for i, r in enumerate(rows):
        ref, x, y = r[c["ref"]], r[c["x"]], r[c["y"]]
        dup = first.setdefault(tuple(r), i)
        base = {"shop_idx": i, "key": "%s|%s|%s" % (ref, x, y), "duplicate_of": "" if dup == i else dup, "ref": ref,
                "street": r[c["street"]], "num": r[c["num"]], "barri": r[c["barri"]], "district": r[c["district"]],
                "housing": r[c["housing"]]}
        near = ttree.query(shapely.Point(x, y), predicate="dwithin", distance=RADIUS)
        base["border_missing_neighbours"] = ";".join(sorted({tnames[k] for k in near}))
        S = segs.get(ref, [])
        if not S:
            for g in grounds:
                out[g].append(dict(base, status="no facade data", n_segments=0, n_valid=0))
            continue
        dists = [_seg_dist((x, y), s) for s in S]
        j = int(np.argmin(dists))
        line_j = shapely.LineString([S[j][:2], S[j][2:4]])
        use = [s for s in S if shapely.LineString([s[:2], s[2:4]]).distance(line_j) <= CORNER]
        F = []
        for s in use:
            k = tuple(s[:4])
            if k not in fcache:
                fcache[k] = facade(city, s, ref)
            F.append((s, fcache[k]))
        bad = collections.Counter(f["reason"] for _, f in F if not f["ok"])
        base.update(n_segments=len(use), n_valid=sum(f["ok"] for _, f in F), dist_facade_m=round(dists[j], 1),
                    far_from_facade=int(dists[j] > FAR), seg_removed=int(any(s[4] == "REMOVED" for s in use)),
                    invalid_reasons=";".join("%s:%d" % kv for kv in sorted(bad.items())),
                    normal_guess=int(any(f["normal_guess"] for _, f in F if f["ok"])))
        for g in grounds:
            res = []
            for s, f in F:
                if not f["ok"]:
                    continue
                k = (tuple(s[:4]), g)
                if k not in hcache:
                    a = horizon(city, f["point"], f["bearing"], own_ref=ref, ground=g)
                    hcache[k] = (vsc(a), *sun_hours(a, f["bearing"], sun))
                res.append((hcache[k][0], f["bearing"], hcache[k][1], hcache[k][2]))
            if not res:
                out[g].append(dict(base, status="no valid facade"))
                continue
            res.sort(reverse=True)
            dirs = []                                                        # distinct directions, > 30 deg apart
            for v_, b_, geo, wmo in res:
                if all(abs((b_ - d[1] + 180) % 360 - 180) > 30 for d in dirs):
                    dirs.append((v_, b_, geo, wmo))
            v_, b_, geo, wmo = res[0]
            out[g].append(dict(base, status=classify(round(v_, 1)), vsc_best=round(v_, 1), bearing_best=round(b_),
                               sun_h_wmo=wmo, sun_h_geo=geo, sun_h_wmo_max=max(q[3] for q in res), n_facades=len(dirs),
                               facades="|".join("%d:%.1f:%d" % (round(d[1]), d[0], d[3]) for d in dirs)))
        if (i + 1) % 1000 == 0:
            print("  %d / %d shops (%.0f s)" % (i + 1, len(rows), time.time() - t0))
    return out, time.time() - t0


def write(rows, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})


def summary(rows, label):
    print("\n=== %s" % label)
    st = collections.Counter(r["status"] for r in rows)
    order = ["good", "borderline", "poor", "no valid facade", "no facade data"]
    print("status (rows, n=%d):    " % len(rows) + "  ".join("%s %d" % (k, st[k]) for k in order))
    uniq = {r["key"]: r["status"] for r in rows}
    su = collections.Counter(uniq.values())
    print("status (unique ref|x|y, n=%d): " % len(uniq) + "  ".join("%s %d" % (k, su[k]) for k in order))
    V = [r for r in rows if "vsc_best" in r]
    v = np.array([r["vsc_best"] for r in V])
    print("with a VSC: %d | passes >= 27 %%: %d (%.1f %%) | >= 15 %%: %d (%.1f %%) | VSC median %.1f, p10 %.1f, p90 %.1f"
          % (len(v), (v >= GOOD).sum(), 100 * (v >= GOOD).mean(), (v >= BORDERLINE).sum(), 100 * (v >= BORDERLINE).mean(),
             np.median(v), np.percentile(v, 10), np.percentile(v, 90)))
    print("per district (good / borderline / poor / no valid / no data):")
    for d in sorted({r["district"] for r in rows}):
        cd = collections.Counter(r["status"] for r in rows if r["district"] == d)
        print("  %-22s %s" % (d, " / ".join(str(cd[k]) for k in order)))
    for k in ("sun_h_wmo", "sun_h_geo"):
        s = np.array([r[k] for r in V])
        print("%s: median %d, p25 %d, p75 %d, max %d, zero hours %d (%.1f %%)"
              % (k, np.median(s), np.percentile(s, 25), np.percentile(s, 75), s.max(), (s == 0).sum(), 100 * (s == 0).mean()))
    nf = collections.Counter(r.get("n_facades") for r in V)
    print("facade directions per shop:", dict(sorted(nf.items())))
    print("flags: duplicate rows %d | far_from_facade %d | seg_removed %d | border_missing_neighbours %d | normal_guess %d"
          % (sum(r["duplicate_of"] != "" for r in rows), sum(r.get("far_from_facade") == 1 for r in rows),
             sum(r.get("seg_removed") == 1 for r in rows), sum(bool(r["border_missing_neighbours"]) for r in rows),
             sum(r.get("normal_guess") == 1 for r in rows)))
    bt = collections.Counter(t for r in rows for t in r["border_missing_neighbours"].split(";") if t)
    print("border towns:", dict(bt.most_common()))
    rs = collections.Counter()
    for r in rows:
        for p in (r.get("invalid_reasons") or "").split(";"):
            if p:
                rs[p.split(":")[0]] += int(p.split(":")[1])
    print("rejected segments by reason:", dict(rs))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="4 m main run and 5 m sensitivity -> output/vsc_city.csv, output/vsc_city_g5.csv")
    a = ap.parse_args()
    if a.cmd == "run":
        out, sec = screen((4.0, 5.0))
        write(out[4.0], OUT / "vsc_city.csv")
        write(out[5.0], OUT / "vsc_city_g5.csv")
        summary(out[4.0], "main run: 4 m ground floor + 3 m per upper floor")
        summary(out[5.0], "sensitivity: 5 m ground floor + 3 m per upper floor")
        ch = collections.Counter((r4["status"], r5["status"]) for r4, r5 in zip(out[4.0], out[5.0]) if r4["status"] != r5["status"])
        print("\nclass changes 4 m -> 5 m: %d rows %s" % (sum(ch.values()), dict(ch)))
        print("run time %.0f s" % sec)


if __name__ == "__main__":
    sys.exit(main())
