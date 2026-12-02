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
side not inside the own building (if neither side is: the side farther from it, flag normal_guess, and the observer
moves to 0.1 m outside the nearest parallel own-footprint edge within 12 m, flag observer_moved). Segments < 1 m are
skipped. Rejected: party wall (another building within 0.3 m) and no open space (a building within 1.5 m straight
out). Obstruction angle per azimuth -90..+90 deg (1 deg) from every building wall within 150 m;
the shop's own building is ignored only within the first 1.0 m. Corner shops: nearest segment of the shop's ref, plus
every segment of the same ref within 15 m of it; best VSC reported, with each facade direction.

Run from the repo root (conda env cadaster):
  python "Bars's files/5_daylight/code/vsc_city.py" run          # 4 m main run + 5 m sensitivity -> output/*.csv
  python "Bars's files/5_daylight/code/vsc_city.py" validate     # vs the Radiance runs -> output/vsc_validation.csv
  python "Bars's files/5_daylight/code/vsc_city.py" v2           # LiDAR heights -> output/daylight_vsc_v2.csv/.json
  python -m pytest "Bars's files/5_daylight/code/test_vsc_city.py" -q
"""
import os
os.environ.setdefault("MKL_THREADING_LAYER", "SEQUENTIAL")   # conda MKL crashes (0xc06d007f) when the env is not activated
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
PARTY, OPEN_RAY = 0.3, 1.5         # party wall: other building within 0.3 m; open space: nothing within 1.5 m straight out
CORNER, FAR, MIN_SEG = 15.0, 30.0, 1.0   # corner search, far-from-facade flag, segments shorter than 1 m are skipped
MOVE_MAX = 12.0                    # normal_guess: observer moved to the own footprint edge if it is within 12 m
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


def _cast(city, xy, bearings, own_ref=None, ground=4.0, z=Z_REF, radius=RADIUS, own_skip=OWN_SKIP, heights=None):
    """Rays from xy along the bearings (deg). Returns (obstruction angle in deg >= 0, distance to the first wall).
    heights: optional height of every city edge (e.g. LiDAR cornice, absolute); then z is in the same frame. Without
    it: ground floor `ground` + 3 m per upper floor, above flat ground (v1)."""
    b = np.radians(np.asarray(bearings, float))
    u = np.stack([np.sin(b), np.cos(b)], axis=1)                       # (K, 2), x = east, y = north
    e = city.edges_near(xy, radius)
    if e.size == 0:
        return np.zeros(len(b)), np.full(len(b), np.inf)
    P = city.P[e]
    D = city.Q[e] - P
    part = city.edge_part[e]
    H = heights[e] if heights is not None else ground + UPPER * (city.part_up[part] - 1.0)
    own = city.part_ref[part] == city.ref_id.get(own_ref, -1)
    w = P - np.asarray(xy, float)
    den = u[:, :1] * D[:, 1] - u[:, 1:] * D[:, 0]                       # u x D
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (w[:, 0] * D[:, 1] - w[:, 1] * D[:, 0]) / den               # (w x D) / (u x D)
        s = (w[:, 0] * u[:, 1:] - w[:, 1] * u[:, :1]) / den             # (w x u) / (u x D)
    hit = (np.abs(den) > 1e-12) & (t > 1e-9) & (s >= 0) & (s <= 1) & (t <= radius) & ~(own & (t < own_skip))
    elev = np.where(hit, np.degrees(np.arctan2(H - z, np.where(hit, t, 1.0))), -90.0)
    return np.maximum(elev.max(axis=1), 0.0), np.where(hit, t, np.inf).min(axis=1)


def horizon(city, xy, bearing, own_ref=None, ground=4.0, z=Z_REF, radius=RADIUS, own_skip=OWN_SKIP, heights=None):
    """Obstruction angle (deg, >= 0) for azimuths -90..+90 deg (1 deg) around the facade normal `bearing`."""
    return _cast(city, xy, bearing + PHI, own_ref, ground, z, radius, own_skip, heights)[0]


# ---------------------------------------------------------------------------------------------- LiDAR heights (v2)
class Lidar:
    """1 m grids of building top (class 6 max) and ground (class 2 min), metres above sea level, from
    lidar_grid.py (ICGC Territorial LiDAR v3.1, CC BY 4.0). tiles = {(e_km, n_km): (top, gnd)}, arrays [ix, iy]."""

    def __init__(self, tiles):
        self.tiles = tiles

    @classmethod
    def from_folder(cls, folder=REPO / "Bars's files/5_daylight/input/lidar"):
        tiles = {}
        for f in sorted(Path(folder).glob("*.npz")):
            d = np.load(f)
            if "top" in d:
                tiles[(int(f.stem[:3]), 4000 + int(f.stem[3:]))] = (d["top"], d["gnd"])
        return cls(tiles)

    def sample(self, xs, ys, which=0):
        """Value of the grid (0 = top, 1 = ground) at each point; NaN where there is no tile or no LiDAR point."""
        xs, ys = np.asarray(xs, float), np.asarray(ys, float)
        out = np.full(xs.shape, np.nan, "f4")
        te, tn = np.floor(xs / 1000).astype(int), np.floor(ys / 1000).astype(int)
        for key in set(zip(te.ravel().tolist(), tn.ravel().tolist())):
            if key not in self.tiles:
                continue
            m = (te == key[0]) & (tn == key[1])
            g = self.tiles[key][which]
            out[m] = g[np.clip((xs[m] - key[0] * 1000).astype(int), 0, 999), np.clip((ys[m] - key[1] * 1000).astype(int), 0, 999)]
        return out

    def ground_at(self, x, y):
        """Local ground (m a.s.l.): median of the ground cells within 3 m, else 10, 25, 50, 100 m (narrow lanes have
        few ground points); NaN if none."""
        for r in (3, 10, 25, 50, 100):
            gx, gy = np.meshgrid(np.arange(-r, r + 1) + x, np.arange(-r, r + 1) + y)
            v = self.sample(gx, gy, 1)
            v = v[np.isfinite(v)]
            if v.size:
                return float(np.median(v))
        return float("nan")


def edge_heights(city, lidar, chunk=200_000):
    """Absolute height of every city edge (wall) from LiDAR, and how it was found.
    cornice: median LiDAR top of the cells 0.5-2 m inside the wall (6 points along it x 4 depths);
    p75: the part's roof, 75th percentile of the top cells inside it (the sensitivity run; also the cornice fallback);
    model: v1's 4 m + 3 m per upper floor on the LiDAR ground at the part, when the LiDAR has no building cells.
    Returns (cornice, p75_per_edge, source) with source 0 = cornice, 1 = p75 fallback, 2 = model fallback, 3 = none."""
    n_parts = len(city.part_up)
    area2 = np.zeros(n_parts)
    np.add.at(area2, city.edge_part, city.P[:, 0] * city.Q[:, 1] - city.Q[:, 0] * city.P[:, 1])
    ccw = area2[city.edge_part] > 0                                     # inside is on the left of a CCW ring
    D = city.Q - city.P
    L = np.hypot(D[:, 0], D[:, 1]) + 1e-9
    nin = np.stack([-D[:, 1], D[:, 0]], 1) / L[:, None] * np.where(ccw, 1.0, -1.0)[:, None]
    fr = (np.arange(6) + 0.5) / 6.0
    dep = np.array([0.5, 1.0, 1.5, 2.0])
    E = len(city.P)
    cornice = np.full(E, np.nan)
    for a in range(0, E, chunk):
        b = min(E, a + chunk)
        px = city.P[a:b, None, None, 0] + D[a:b, None, None, 0] * fr[None, :, None] + nin[a:b, None, None, 0] * dep[None, None, :]
        py = city.P[a:b, None, None, 1] + D[a:b, None, None, 1] * fr[None, :, None] + nin[a:b, None, None, 1] * dep[None, None, :]
        v = lidar.sample(px, py, 0).reshape(b - a, -1)
        with np.errstate(all="ignore"):
            import warnings
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                cornice[a:b] = np.nanmedian(v, axis=1)
    p75 = np.full(n_parts, np.nan)
    gpart = np.full(n_parts, np.nan)
    for k, g in enumerate(city.geoms):
        if g.is_empty:                                       # an invalid footprint emptied by buffer(0): walls only
            continue
        x0, y0, x1, y1 = g.bounds
        gx, gy = np.meshgrid(np.arange(np.floor(x0), np.ceil(x1) + 1) + 0.5, np.arange(np.floor(y0), np.ceil(y1) + 1) + 0.5)
        inside = shapely.contains_xy(g, gx, gy)
        if inside.any():
            v = lidar.sample(gx[inside], gy[inside], 0)
            v = v[np.isfinite(v)]
            if v.size >= max(3, 0.3 * inside.sum()):
                p75[k] = np.percentile(v, 75)
        if not np.isfinite(p75[k]):
            c = g.representative_point()
            gpart[k] = lidar.ground_at(c.x, c.y)
    model = gpart + 4.0 + UPPER * (city.part_up - 1.0)
    src = np.zeros(E, int)
    out = cornice.copy()
    miss = ~np.isfinite(out)
    out[miss] = p75[city.edge_part[miss]]
    src[miss] = 1
    miss = ~np.isfinite(out)
    out[miss] = model[city.edge_part[miss]]
    src[miss] = 2
    p75e = p75[city.edge_part]
    p75e = np.where(np.isfinite(p75e), p75e, out)                      # same fallbacks for the p75 run
    src[~np.isfinite(out)] = 3
    return out, p75e, src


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
    moved = False
    if guess and len(own_geoms):
        # the map's facade line is off the Catastro footprint: put the observer 0.1 m outside the nearest own-footprint
        # edge that is roughly parallel (< 30 deg), behind the line and within MOVE_MAX, and not inside another own part
        own_parts = near[city.part_ref[near] == own_id]
        e = np.concatenate([np.arange(city.start[k], city.start[k] + city.count[k]) for k in own_parts])
        P, D = city.P[e], city.Q[e] - city.P[e]
        L2 = (D ** 2).sum(axis=1)
        ok = L2 > 1e-6
        k = np.clip(((mid - P) * D).sum(axis=1) / np.where(ok, L2, 1.0), 0, 1)
        foot = P + k[:, None] * D
        dist = np.hypot(*(foot - mid).T)
        par = np.abs(D @ n) / np.sqrt(np.where(ok, L2, 1.0)) < math.sin(math.radians(30))
        behind = (foot - mid) @ n <= 0.05
        for j in np.argsort(np.where(ok & par & behind & (dist <= MOVE_MAX), dist, np.inf)):
            if not (ok[j] and par[j] and behind[j] and dist[j] <= MOVE_MAX):
                break
            cand = foot[j] + OFFSET * n
            # it must see straight back out to the street: no wall at all (own or other) between it and the map's
            # facade line plus the open-space distance; else it sits in a light well or a gap between own parts
            back = _cast(city, cand, [math.degrees(math.atan2(n[0], n[1]))], own_ref, radius=dist[j] + OPEN_RAY,
                         own_skip=0.05)[1][0]
            if back > dist[j] + OPEN_RAY and not (city.part_ref[city.parts_at(cand)] == own_id).any():
                point, moved = cand, bool(dist[j] > 1e-6)
                break
    bearing = math.degrees(math.atan2(n[0], n[1])) % 360.0

    def reason(p):
        if length < MIN_SEG:
            return "short"
        if (city.part_ref[city.parts_at(p, PARTY)] != own_id).any():
            return "party_wall"
        if _cast(city, p, [bearing], own_ref, radius=OPEN_RAY)[1][0] <= OPEN_RAY:
            return "no_open_space"
        return ""
    why = reason(point)
    if why and moved:                                   # a move must never make a facade invalid: back to the map line
        point, moved = mid + OFFSET * n, False
        why = reason(point)
    return {"ok": not why, "reason": why, "bearing": bearing, "point": (float(point[0]), float(point[1])),
            "length": length, "normal_guess": bool(guess), "moved": moved}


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
        "border_missing_neighbours", "normal_guess", "observer_moved"]
NO_DATA = {"n_facades": 0, "n_segments": 0, "n_valid": 0, "far_from_facade": 0, "seg_removed": 0, "normal_guess": 0,
           "observer_moved": 0}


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


def screen(runs=None, city=None):
    """runs = {label: {"ground": m} (v1: floors model) or {"heights": per-edge absolute heights, "lidar": Lidar} (v2)}.
    Returns ({label: rows}, seconds). Facade checks do not depend on the heights, so they are shared by every run."""
    runs = runs or {4.0: {"ground": 4.0}, 5.0: {"ground": 5.0}}
    t0 = time.time()
    P = json.loads((DATA / "premises.json").read_text(encoding="utf-8"))
    c = {k: i for i, k in enumerate(P["cols"])}
    rows = P["rows"]
    city = city or City.from_tiles(DATA / "city")
    segs = collections.defaultdict(list)
    for s in json.loads((DATA / "city/index.json").read_text(encoding="utf-8"))["shops"]:
        segs[s[5]].append(s)
    sun = load_sun()
    tnames, ttree = border_towns()
    print("loaded: %d premises, %d building parts, %d facade segments, %d winter sun-up hours of %d (%.0f s)"
          % (len(rows), len(city.part_up), sum(map(len, segs.values())), len(sun["az"]), sun["hours"], time.time() - t0))
    fcache, hcache, first, zcache = {}, {}, {}, {}
    out = {g: [] for g in runs}
    grounds = list(runs)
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
                out[g].append(dict(base, status="no facade data", **NO_DATA))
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
                    normal_guess=int(any(f["normal_guess"] for _, f in F if f["ok"])),
                    observer_moved=int(any(f["moved"] for _, f in F if f["ok"])))
        for g in grounds:
            res = []
            for s, f in F:
                if not f["ok"]:
                    continue
                k = (tuple(s[:4]), g)
                if k not in hcache:
                    m = runs[g]
                    if "heights" in m:                                 # v2: absolute heights, observer on the LiDAR ground
                        if f["point"] not in zcache:
                            zcache[f["point"]] = m["lidar"].ground_at(*f["point"])
                        z = zcache[f["point"]] + Z_REF
                        if not np.isfinite(z):                         # no LiDAR ground within 100 m: no result here
                            hcache[k] = None
                            continue
                        a = horizon(city, f["point"], f["bearing"], own_ref=ref, z=z, heights=m["heights"])
                    else:
                        a = horizon(city, f["point"], f["bearing"], own_ref=ref, ground=m["ground"])
                    hcache[k] = (vsc(a), *sun_hours(a, f["bearing"], sun))
                if hcache[k] is not None:
                    res.append((hcache[k][0], f["bearing"], hcache[k][1], hcache[k][2]))
            if not res:
                out[g].append(dict(base, status="no valid facade", n_facades=0))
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
          " | observer_moved %d"
          % (sum(r["duplicate_of"] != "" for r in rows), sum(r.get("far_from_facade") == 1 for r in rows),
             sum(r.get("seg_removed") == 1 for r in rows), sum(bool(r["border_missing_neighbours"]) for r in rows),
             sum(r.get("normal_guess") == 1 for r in rows), sum(r.get("observer_moved") == 1 for r in rows)))
    bt = collections.Counter(t for r in rows for t in r["border_missing_neighbours"].split(";") if t)
    print("border towns:", dict(bt.most_common()))
    rs = collections.Counter()
    for r in rows:
        for p in (r.get("invalid_reasons") or "").split(";"):
            if p:
                rs[p.split(":")[0]] += int(p.split(":")[1])
    print("rejected segments by reason:", dict(rs))


# ---------------------------------------------------------------------------------------------- v2 (LiDAR heights)
V2_COLS = COLS + ["ground_z_m", "climate_zone", "vsc_v1", "status_v1", "vsc_p75", "status_p75"]
ZONE_LIMIT_M = 250.0               # CTE DB-HE Anejo B, province of Barcelona: C2 up to 250 m, D2 above (to 450 m)


def first_wall(city, xy, bearing, radius=RADIUS, own_ref=None):
    """Index of the first wall straight out along `bearing` (own building ignored within 1 m), or None."""
    b = math.radians(bearing)
    u = np.array([math.sin(b), math.cos(b)])
    e = city.edges_near(xy, radius)
    if e.size == 0:
        return None
    P, D = city.P[e], city.Q[e] - city.P[e]
    w = P - np.asarray(xy, float)
    den = u[0] * D[:, 1] - u[1] * D[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (w[:, 0] * D[:, 1] - w[:, 1] * D[:, 0]) / den
        s = (w[:, 0] * u[1] - w[:, 1] * u[0]) / den
    own = city.part_ref[city.edge_part[e]] == city.ref_id.get(own_ref, -1)
    ok = (np.abs(den) > 1e-12) & (t > 1e-9) & (s >= 0) & (s <= 1) & (t <= radius) & ~(own & (t < OWN_SKIP))
    return int(e[np.argmin(np.where(ok, t, np.inf))]) if ok.any() else None


def run_v2():
    t0 = time.time()
    city = City.from_tiles(DATA / "city")
    lidar = Lidar.from_folder()
    print("LiDAR tiles: %d" % len(lidar.tiles))
    H, P75, src = edge_heights(city, lidar)
    n_src = collections.Counter(src.tolist())
    print("wall heights: cornice %d, p75 fallback %d, floor-model fallback %d, none %d (%.0f s)"
          % (n_src[0], n_src[1], n_src[2], n_src[3], time.time() - t0))
    H = np.where(np.isfinite(H), H, -1e6)
    P75 = np.where(np.isfinite(P75), P75, -1e6)
    out, sec = screen({"cornice": {"heights": H, "lidar": lidar}, "p75": {"heights": P75, "lidar": lidar}}, city=city)
    v1 = list(csv.DictReader(open(OUT / "vsc_city.csv", encoding="utf-8")))
    gz = {}
    rows = []
    for r, p, o in zip(out["cornice"], out["p75"], v1):
        assert r["key"] == o["key"]
        if r["key"] not in gz:
            _, x, y = r["key"].split("|")
            gz[r["key"]] = lidar.ground_at(float(x), float(y))
        g = gz[r["key"]]
        rows.append(dict(r, ground_z_m=round(g, 1) if np.isfinite(g) else "",
                         climate_zone=("D2" if g > ZONE_LIMIT_M else "C2") if np.isfinite(g) else "",
                         vsc_v1=o["vsc_best"], status_v1=o["status"], vsc_p75=p.get("vsc_best", ""), status_p75=p["status"]))
    with open(OUT / "daylight_vsc_v2.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, V2_COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in V2_COLS})

    order = ["good", "borderline", "poor", "no valid facade", "no facade data"]
    cnt = lambda key: {k: sum(r[key] == k for r in rows) for k in order}
    rank = {"poor": 0, "borderline": 1, "good": 2}
    moves = collections.Counter((r["status_v1"], r["status"]) for r in rows if r["status_v1"] != r["status"])
    up = sum(v for (a, b), v in moves.items() if a in rank and b in rank and rank[b] > rank[a])
    down = sum(v for (a, b), v in moves.items() if a in rank and b in rank and rank[b] < rank[a])
    dist = {}
    for d in sorted({r["district"] for r in rows}):
        R = [r for r in rows if r["district"] == d]
        dist[d] = {"v1": {k: sum(r["status_v1"] == k for r in R) for k in order[:3]},
                   "v2": {k: sum(r["status"] == k for r in R) for k in order[:3]},
                   "down": sum(1 for r in R if r["status_v1"] in rank and r["status"] in rank and rank[r["status"]] < rank[r["status_v1"]]),
                   "up": sum(1 for r in R if r["status_v1"] in rank and r["status"] in rank and rank[r["status"]] > rank[r["status_v1"]]),
                   "D2": sum(r["climate_zone"] == "D2" for r in R)}
    both = [r for r in rows if r.get("vsc_best", "") != "" and r.get("vsc_v1", "") != ""]
    dv = np.array([float(r["vsc_best"]) - float(r["vsc_v1"]) for r in both])

    # the 5 biggest changes: the first building straight out from the best facade, floors vs LiDAR
    seen, big = set(), []
    for r in sorted(both, key=lambda r: -abs(float(r["vsc_best"]) - float(r["vsc_v1"]))):
        if r["key"] in seen:
            continue
        seen.add(r["key"])
        segs = [s for s in json.loads((DATA / "city/index.json").read_text(encoding="utf-8"))["shops"] if s[5] == r["ref"]] \
            if len(big) < 5 else []
        info = ""
        for s in segs:
            f = facade(city, s, r["ref"])
            if f["ok"] and abs((f["bearing"] - float(r["bearing_best"]) + 180) % 360 - 180) < 1:
                e = first_wall(city, f["point"], f["bearing"], own_ref=r["ref"])
                if e is not None:
                    k = city.edge_part[e]
                    g0 = gz[r["key"]]
                    info = {"opposite_ref": [n for n, i in city.ref_id.items() if i == city.part_ref[k]][0],
                            "floors": int(city.part_up[k]), "v1_height_m": 4 + 3 * (int(city.part_up[k]) - 1),
                            "lidar_cornice_above_ground_m": round(float(H[e] - g0), 1) if H[e] > -1e5 else None}
                break
        big.append({"key": r["key"], "address": "%s %s" % (r["street"], r["num"]), "district": r["district"],
                    "vsc_v1": float(r["vsc_v1"]), "vsc_v2": float(r["vsc_best"]), "opposite": info})
        if len(big) == 5:
            break

    # Av. Diagonal 413 (9331705DF2893A): street walls of its tallest part, cornice above the street
    diag = []
    ref_i = city.ref_id.get("9331705DF2893A")
    if ref_i is not None:
        parts = np.where(city.part_ref == ref_i)[0]
        main = parts[np.argmax(city.part_up[parts])]
        for e in range(city.start[main], city.start[main] + city.count[main]):
            a, b = city.P[e], city.Q[e]
            d = b - a
            Ln = float(np.hypot(*d))
            if Ln < 3:
                continue
            n = np.array([d[1], -d[0]]) / Ln
            mid = (a + b) / 2
            if (city.part_ref[city.parts_at(mid + 3 * n)] == ref_i).any():   # make n point outwards
                n = -n
            out_pt = mid + 3 * n
            if city.parts_at(out_pt).size:                                    # another building: not a street wall
                continue
            g0 = lidar.ground_at(*out_pt)
            diag.append({"wall_m": round(Ln, 1), "cornice_above_street_m": round(float(H[e] - g0), 2),
                         "roof_p75_above_street_m": round(float(P75[e] - g0), 2), "source": int(src[e])})
    climate = {"D2_above_250m": sum(r["climate_zone"] == "D2" for r in rows),
               "unique_premises_D2": len({r["key"] for r in rows if r["climate_zone"] == "D2"}),
               "no_ground": sum(r["climate_zone"] == "" for r in rows),
               "max_ground_m": round(max(v for v in gz.values() if np.isfinite(v)), 1)}
    summary = {"about": "VSC v2: obstruction heights from ICGC Territorial LiDAR v3.1 (2021-2023, CC BY 4.0) cornices; "
                        "observer 1.95 m above the local LiDAR ground. Built by Bars's files/5_daylight/code/vsc_city.py v2.",
               "wall_height_sources": {"cornice": n_src[0], "p75_fallback": n_src[1], "model_fallback": n_src[2], "none": n_src[3]},
               "status_v1": cnt("status_v1"), "status_v2": cnt("status"), "status_v2_p75": cnt("status_p75"),
               "class_changes_v1_to_v2": {"%s -> %s" % k: v for k, v in moves.most_common()}, "up": up, "down": down,
               "vsc_change": {"median": round(float(np.median(dv)), 2), "p10": round(float(np.percentile(dv, 10)), 2),
                              "p90": round(float(np.percentile(dv, 90)), 2)},
               "by_district": dist, "biggest_changes": big, "diagonal_413": diag, "climate": climate,
               "seconds": round(time.time() - t0)}
    (OUT / "daylight_vsc_v2.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in summary if k not in ("by_district",)}, ensure_ascii=False, indent=1))
    print("by district:")
    for d, v in dist.items():
        print("  %-22s v1 %s | v2 %s | down %d up %d | D2 %d" % (d, v["v1"], v["v2"], v["down"], v["up"], v["D2"]))


# ---------------------------------------------------------------------------------------------- validation
def _box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def variant_vsc(width, depth, obs_dist, obs_height):
    """VSC at the middle of a Radiance variant's street window (gh_read_variant.py geometry: shop box W x D, street
    facade at y = 0 facing south, opposite block x -20..W+20, y -(d+10)..-d, obs_height high). Observer 0.1 m out,
    1.95 m high. Returns (analytic infinite wall, engine on an infinite wall, engine on the Radiance block)."""
    pt, own = (width / 2, -OFFSET), ("OWN", 1, _box(0, 0, width, depth))
    if obs_height <= 0.5:                                         # no building opposite in the Radiance run
        open_sky = vsc(np.zeros(len(PHI)))
        return vsc_wall(1.0, 0.0), open_sky, open_sky
    h, d = obs_height - Z_REF, obs_dist - OFFSET
    inf = City([own, ("OPP", 1, _box(-20000, -(obs_dist + 10), 20000, -obs_dist))])
    blk = City([own, ("OPP", 1, _box(-20, -(obs_dist + 10), width + 20, -obs_dist))])
    # up = 1, so the part's height is `ground`: the block's real height in metres
    return (vsc_wall(d, h), vsc(horizon(inf, pt, 180.0, "OWN", ground=obs_height, radius=5000.0)),
            vsc(horizon(blk, pt, 180.0, "OWN", ground=obs_height)))


def validate():
    """(a) analytic vs engine VSC for the 80 Radiance variants; (b) Spearman VSC vs Radiance mean daylight factor,
    for the variants (n = 80) and for the real shops joined by address to output/vsc_city.csv."""
    from scipy.stats import spearmanr
    V = list(csv.DictReader(open(OUT / "results.csv", encoding="utf-8")))
    rows = []
    for r in V:
        a, e_inf, e_blk = variant_vsc(float(r["width_m"]), float(r["depth_m"]), float(r["obs_dist_m"]), float(r["obs_height_m"]))
        rows.append({"set": "variant", "id": r["id"], "address": "", "obs_dist_m": r["obs_dist_m"], "obs_height_m": r["obs_height_m"],
                     "lit_facades": r["lit_facades"], "vsc_analytic_inf": round(a, 2), "vsc_engine_inf": round(e_inf, 2),
                     "vsc_engine_block": round(e_blk, 2), "vsc_city": "", "mean_df": r["mean_df"]})
    city = list(csv.DictReader(open(OUT / "vsc_city.csv", encoding="utf-8")))
    by_addr = collections.defaultdict(list)
    for c in city:
        by_addr[("%s %s" % (c["street"], c["num"])).strip().upper()].append(c)
    S = list(csv.DictReader(open(OUT / "results_shops.csv", encoding="utf-8")))
    for r in S:
        m = [c for c in by_addr.get(r["address"].strip().upper(), []) if c["vsc_best"]]
        vals = sorted({float(c["vsc_best"]) for c in m})
        a, e_inf, e_blk = variant_vsc(float(r["width_m"]), float(r["depth_m"]), float(r["obs_dist_m"]), float(r["obs_height_m"]))
        rows.append({"set": "real shop", "id": r["id"], "address": r["address"], "obs_dist_m": r["obs_dist_m"],
                     "obs_height_m": r["obs_height_m"], "lit_facades": r["lit_facades"], "vsc_analytic_inf": round(a, 2),
                     "vsc_engine_inf": round(e_inf, 2), "vsc_engine_block": round(e_blk, 2),
                     "vsc_city": ";".join("%.1f" % x for x in vals), "mean_df": r["mean_df"]})
    cols = list(rows[0])
    with open(OUT / "vsc_validation.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(rows)

    var = [r for r in rows if r["set"] == "variant"]
    da = np.array([r["vsc_engine_inf"] - r["vsc_analytic_inf"] for r in var])
    db = np.array([r["vsc_engine_block"] - r["vsc_engine_inf"] for r in var])
    print("(a) %d variants: engine (infinite wall) - analytic: mean %+.3f, max |diff| %.3f VSC points"
          % (len(var), da.mean(), np.abs(da).max()))
    print("    finite Radiance block vs infinite wall: engine VSC higher by mean %.2f, max %.2f points" % (db.mean(), db.max()))
    df = np.array([float(r["mean_df"]) for r in var])
    for k in ("vsc_engine_block", "vsc_analytic_inf"):
        rho, p = spearmanr([r[k] for r in var], df)
        print("(b) variants: Spearman %s vs Radiance mean_df: rho = %.3f, p = %.2g, n = %d" % (k, rho, p, len(var)))
    for lit in ("1", "2"):
        sub = [r for r in var if r["lit_facades"] == lit]
        if len(sub) >= 3:
            rho, p = spearmanr([r["vsc_engine_block"] for r in sub], [float(r["mean_df"]) for r in sub])
            print("    lit_facades = %s: rho = %.3f, p = %.2g, n = %d" % (lit, rho, p, len(sub)))
    # one lit facade: does VSC still rank daylight once window size and room depth are accounted for?
    from scipy.stats import rankdata, t as student_t
    one = [(r, v) for r, v in zip(var, V) if r["lit_facades"] == "1"]
    X = {"vsc": np.array([r["vsc_engine_block"] for r, _ in one], float),
         "wwr": np.array([float(v["wwr"]) for _, v in one]), "depth": np.array([float(v["depth_m"]) for _, v in one])}
    y = np.array([float(r["mean_df"]) for r, _ in one])
    n1, k = len(y), 2
    R = {name: rankdata(a) for name, a in X.items()}
    C = np.column_stack([np.ones(n1), R["wwr"], R["depth"]])
    res = lambda a: a - C @ np.linalg.lstsq(C, a, rcond=None)[0]
    pr = float(np.corrcoef(res(R["vsc"]), res(rankdata(y)))[0, 1])
    tt = pr * math.sqrt((n1 - 2 - k) / (1 - pr ** 2))
    pp = 2 * student_t.sf(abs(tt), n1 - 2 - k)
    print("(b) one lit facade: partial Spearman VSC vs mean_df, controlling for wwr and depth: rho = %.3f, p = %.2g, n = %d"
          % (pr, pp, n1))
    Z = lambda a: (a - a.mean()) / a.std()
    A = np.column_stack([np.ones(n1), Z(X["vsc"]), Z(X["wwr"]), Z(X["depth"])])
    beta, *_ = np.linalg.lstsq(A, Z(y), rcond=None)
    r2 = 1 - ((Z(y) - A @ beta) ** 2).sum() / (Z(y) ** 2).sum()
    print("    linear model mean_df ~ VSC + wwr + depth, standardized betas: VSC %+.2f, wwr %+.2f, depth %+.2f (R2 = %.2f, n = %d)"
          % (beta[1], beta[2], beta[3], r2, n1))
    shops = [r for r in rows if r["set"] == "real shop"]
    for r in shops:
        print("    real shop %-20s city VSC %-12s Radiance-setup VSC %5.1f  mean_df %s"
              % (r["address"], r["vsc_city"] or "NOT MATCHED", r["vsc_engine_block"], r["mean_df"]))
    ok = [r for r in shops if r["vsc_city"] and ";" not in r["vsc_city"]]
    n_multi = sum(1 for r in shops if ";" in r["vsc_city"])
    if len(ok) >= 3:
        rho, p = spearmanr([float(r["vsc_city"]) for r in ok], [float(r["mean_df"]) for r in ok])
        print("(b) real shops: Spearman city VSC vs mean_df: rho = %.3f, p = %.2g, n = %d (of %d; %d with several VSC values left out)"
              % (rho, p, len(ok), len(shops), n_multi))
    else:
        print("(b) real shops: only %d of %d matched to one VSC value: too few for a rank correlation" % (len(ok), len(shops)))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, ink2, c1, c2, c3 = "#191919", "#666666", "#257de0", "#f47230", "#00b894"
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.6))
    x = [r["vsc_analytic_inf"] for r in var]
    ax[0].plot([0, 40], [0, 40], color=ink2, lw=1, ls="--", label="identity")
    ax[0].scatter(x, [r["vsc_engine_inf"] for r in var], s=36, color=c1, edgecolor="white", lw=1, label="engine, infinite wall")
    ax[0].scatter(x, [r["vsc_engine_block"] for r in var], s=36, color=c2, edgecolor="white", lw=1, label="engine, Radiance block")
    ax[0].set(xlabel="analytic VSC, infinite wall (%)", ylabel="engine VSC (%)", title="(a) engine vs analytic, n = %d" % len(var))
    for lit, col, lab in (("1", c1, "variant, 1 lit facade"), ("2", c2, "variant, 2 lit facades")):
        sub = [r for r in var if r["lit_facades"] == lit]
        ax[1].scatter([r["vsc_engine_block"] for r in sub], [float(r["mean_df"]) for r in sub], s=36, color=col,
                      edgecolor="white", lw=1, label="%s (n = %d)" % (lab, len(sub)))
    if ok:
        ax[1].scatter([float(r["vsc_city"]) for r in ok], [float(r["mean_df"]) for r in ok], s=70, marker="D", color=c3,
                      edgecolor=ink, lw=1, label="real shop, city VSC (n = %d)" % len(ok))
    ax[1].set(xlabel="VSC at the window (%)", ylabel="Radiance mean daylight factor (%)", title="(b) VSC vs Radiance mean DF")
    for a_ in ax:
        a_.grid(color="#e6e6e6", lw=0.8)
        a_.legend(frameon=False, fontsize=8, labelcolor=ink)
        for s in ("top", "right"):
            a_.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "vsc_validation.png", dpi=130)
    print("wrote output/vsc_validation.csv and output/vsc_validation.png (local only)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="4 m main run and 5 m sensitivity -> output/vsc_city.csv, output/vsc_city_g5.csv")
    sub.add_parser("validate", help="analytic check and Spearman vs the Radiance runs -> output/vsc_validation.csv")
    sub.add_parser("v2", help="LiDAR heights (cornice; roof p75 sensitivity) -> output/daylight_vsc_v2.csv/.json")
    a = ap.parse_args()
    if a.cmd == "validate":
        validate()
    if a.cmd == "v2":
        run_v2()
    if a.cmd == "run":
        out, sec = screen()
        write(out[4.0], OUT / "vsc_city.csv")
        write(out[5.0], OUT / "vsc_city_g5.csv")
        summary(out[4.0], "main run: 4 m ground floor + 3 m per upper floor")
        summary(out[5.0], "sensitivity: 5 m ground floor + 3 m per upper floor")
        ch = collections.Counter((r4["status"], r5["status"]) for r4, r5 in zip(out[4.0], out[5.0]) if r4["status"] != r5["status"])
        print("\nclass changes 4 m -> 5 m: %d rows %s" % (sum(ch.values()), dict(ch)))
        print("run time %.0f s" % sec)


if __name__ == "__main__":
    sys.exit(main())
