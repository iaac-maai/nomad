"""Green space access in Barcelona: for every postal address and every NOMAD empty premises, the nearest public green
space, the walking and biking time to it along streets, and how much green space is reachable in 5, 10 and 15 minutes.
Run from the repo root, in this order:
  python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" baseline   # version 1: Ajuntament data only (official
                                                                               #   walking bands, trees within 30 m)
  python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" network    # version 3: OpenStreetMap streets, every
                                                                               #   address, bike at one average speed (~5 min)
  python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" site       # output/site/: the page + its data, to publish
  python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" app [dir]  # the NOMAD app's data: app/data/green.json, green_parks.json
Inputs (input/, local only): green_raw/ (Open Data BCN), osm_raw/ (OpenStreetMap). Addresses and street names (Open Data
BCN): Alvaro's files/0_shared_input/addresses/. Premises: Bhavini's files/app/data/premises.json. Outputs: output/ (local only)."""
import csv, heapq, json, os, shutil, sqlite3, struct, sys, time, zlib
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

TOPIC = Path(__file__).resolve().parents[1]                    # Alvaro's files/8_report_and_city/green_space_access/
MINE = TOPIC.parents[1]                                        # Alvaro's files/
REPO = MINE.parent
IN, OUT = str(TOPIC / "input"), str(TOPIC / "output")
SHARED = str(MINE / "0_shared_input" / "addresses")      # used by several tests
APPDATA = REPO / "Bhavini's files" / "app" / "data"            # Bhavini's app data: read only (premises, warehouses)
MYAPP = MINE / "app" / "data"                                  # Alvaro's copy of the app: the app command writes here
PREMISES = str(APPDATA / "premises.json")
WAREHOUSES = str(APPDATA / "warehouses.json")             # the app's warehouses, commercial and office buildings


# ======================================================================================================================
# GEOMETRY helpers (no GIS libraries): GeoPackage reader, point in polygon, distances, lat/lon -> UTM 31N, DEM tile reader


def _wkb_polys(b, o):
    """Read one WKB geometry at offset o; return (list of polygons [list of rings (N,2)], new offset)."""
    bo = "<" if b[o] == 1 else ">"
    t = struct.unpack_from(bo + "I", b, o + 1)[0]; o += 5
    t2 = t % 1000; hasz = (t // 1000) in (1, 3) or bool(t & 0x80000000)
    dim = 3 if hasz else 2
    if t2 == 3:  # polygon
        nr = struct.unpack_from(bo + "I", b, o)[0]; o += 4; rings = []
        for _ in range(nr):
            n = struct.unpack_from(bo + "I", b, o)[0]; o += 4
            a = np.frombuffer(b, dtype=bo + "f8", count=n * dim, offset=o).reshape(n, dim)[:, :2]; o += 8 * n * dim
            rings.append(np.array(a))
        return [rings], o
    if t2 == 6:  # multipolygon
        n = struct.unpack_from(bo + "I", b, o)[0]; o += 4; out = []
        for _ in range(n):
            p, o = _wkb_polys(b, o); out += p
        return out, o
    raise ValueError(f"geometry type {t} not handled")


def read(path, table, cols):
    """Yield (attrs dict, polygons) for each feature."""
    c = sqlite3.connect(path)
    for row in c.execute(f'select geom, {", ".join(cols)} from "{table}"'):
        g = row[0]
        if g is None: continue
        flags = g[3]; env = (flags >> 1) & 7
        off = 8 + {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[env]
        polys, _ = _wkb_polys(g, off)
        yield dict(zip(cols, row[1:])), polys


def ring_area(r):
    x, y = r[:, 0], r[:, 1]
    return 0.5 * (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def poly_area(polys):
    return sum(abs(ring_area(p[0])) - sum(abs(ring_area(h)) for h in p[1:]) for p in polys)


def contains(polys, px, py):
    """Vectorised even-odd point-in-polygon for many points (arrays)."""
    inside = np.zeros(len(px), bool)
    for p in polys:
        for r in p:
            x1, y1 = r[:-1, 0], r[:-1, 1]; x2, y2 = r[1:, 0], r[1:, 1]
            cond = ((y1[None, :] > py[:, None]) != (y2[None, :] > py[:, None]))
            xint = x1[None, :] + (py[:, None] - y1[None, :]) * (x2 - x1)[None, :] / np.where(y2 - y1 == 0, 1e-12, y2 - y1)[None, :]
            inside ^= (np.count_nonzero(cond & (px[:, None] < xint), axis=1) % 2 == 1)
    return inside


def segs(polys):
    a = [np.column_stack([r[:-1], r[1:]]) for p in polys for r in p]
    return np.vstack(a)  # (n,4): x1,y1,x2,y2


def dist_to_boundary(S, px, py, chunk=400):
    """Minimum distance from each point to a set of segments S (n,4)."""
    out = np.empty(len(px))
    x1, y1, x2, y2 = S.T; dx, dy = x2 - x1, y2 - y1; L2 = np.maximum(dx * dx + dy * dy, 1e-12)
    for i in range(0, len(px), chunk):
        X = px[i:i + chunk, None]; Y = py[i:i + chunk, None]
        t = np.clip(((X - x1) * dx + (Y - y1) * dy) / L2, 0, 1)
        out[i:i + chunk] = np.sqrt(((x1 + t * dx - X) ** 2 + (y1 + t * dy - Y) ** 2).min(axis=1))
    return out


def to_utm31(lat, lon):
    """Krüger series, GRS80, zone 31 (central meridian 3°E). Accurate to mm in the zone."""
    lat = np.radians(np.asarray(lat, float)); lon = np.radians(np.asarray(lon, float))
    a, f = 6378137.0, 1 / 298.257222101; k0, lon0, E0 = 0.9996, np.radians(3.0), 500000.0
    n = f / (2 - f); A = a / (1 + n) * (1 + n**2 / 4 + n**4 / 64)
    al = [n / 2 - 2 * n**2 / 3 + 5 * n**3 / 16, 13 * n**2 / 48 - 3 * n**3 / 5, 61 * n**3 / 240]
    e = np.sqrt(f * (2 - f))
    t = np.sinh(np.arctanh(np.sin(lat)) - e * np.arctanh(e * np.sin(lat)))
    dl = lon - lon0; xi = np.arctan2(t, np.cos(dl)); eta = np.arctanh(np.sin(dl) / np.sqrt(1 + t * t))
    x = eta + sum(al[j] * np.cos(2 * (j + 1) * xi) * np.sinh(2 * (j + 1) * eta) for j in range(3))
    y = xi + sum(al[j] * np.sin(2 * (j + 1) * xi) * np.cosh(2 * (j + 1) * eta) for j in range(3))
    return E0 + k0 * A * x, k0 * A * y


class DEM:
    """Copernicus GLO-30 COG: float32, tiled, DEFLATE or LZW-free; handles predictor 1, 2, 3."""
    def __init__(self, path):
        b = open(path, "rb").read(); self.b = b
        bo = "<" if b[:2] == b"II" else ">"; off = struct.unpack_from(bo + "I", b, 4)[0]
        n = struct.unpack_from(bo + "H", b, off)[0]; tags = {}
        TS = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 11: 4, 12: 8, 16: 8}; FM = {1: "B", 2: "c", 3: "H", 4: "I", 5: "II", 11: "f", 12: "d", 16: "Q"}
        for i in range(n):
            tag, typ, cnt, val = struct.unpack_from(bo + "HHI4s", b, off + 2 + 12 * i)
            size = TS[typ] * cnt; data = val if size <= 4 else b[struct.unpack_from(bo + "I", val)[0]:][:size]
            if typ == 2: tags[tag] = data[:cnt].decode(errors="ignore"); continue
            vals = struct.unpack_from(bo + FM[typ] * cnt, data) if typ != 5 else struct.unpack_from(bo + "I" * 2 * cnt, data)
            tags[tag] = vals
        self.tags = tags; self.bo = bo
        self.W, self.H = tags[256][0], tags[257][0]; self.tw, self.th = tags[322][0], tags[323][0]
        self.comp = tags[259][0]; self.pred = tags.get(317, (1,))[0]
        self.offs, self.cnts = tags[324], tags[325]
        sc, tp = tags[33550], tags[33922]; self.dx, self.dy = sc[0], sc[1]; self.x0, self.y0 = tp[3], tp[4]
        self.tx = (self.W + self.tw - 1) // self.tw; self.cache = {}

    def _tile(self, k):
        if k in self.cache: return self.cache[k]
        raw = self.b[self.offs[k]:self.offs[k] + self.cnts[k]]
        if self.comp in (8, 32946): raw = zlib.decompress(raw)
        elif self.comp != 1: raise ValueError(f"compression {self.comp}")
        tw, th = self.tw, self.th
        if self.pred == 3:
            a = np.frombuffer(raw, np.uint8).reshape(th, tw * 4).astype(np.uint8)
            a = np.cumsum(a, axis=1, dtype=np.uint8)
            a = a.reshape(th, 4, tw).transpose(0, 2, 1)
            if self.bo == "<": a = a[:, :, ::-1]
            arr = np.ascontiguousarray(a).view(np.float32 if self.bo == "<" else ">f4").reshape(th, tw)
        else:
            arr = np.frombuffer(raw, self.bo + "f4").reshape(th, tw).copy()
            if self.pred == 2: arr = np.cumsum(arr, axis=1)
        self.cache[k] = arr; return arr

    def sample(self, lat, lon):
        lat = np.atleast_1d(lat); lon = np.atleast_1d(lon); out = np.empty(len(lat))
        col = (lon - self.x0) / self.dx - 0.5; row = (self.y0 - lat) / abs(self.dy) - 0.5   # pixel-is-area centres
        for i, (r, c) in enumerate(zip(row, col)):
            r0, c0 = int(np.floor(r)), int(np.floor(c)); fr, fc = r - r0, c - c0; v = 0.0
            for dr, dc, w in ((0, 0, (1 - fr) * (1 - fc)), (0, 1, (1 - fr) * fc), (1, 0, fr * (1 - fc)), (1, 1, fr * fc)):
                rr, cc = r0 + dr, c0 + dc; k = (rr // self.th) * self.tx + (cc // self.tw)
                v += w * self._tile(k)[rr % self.th, cc % self.tw]
            out[i] = v
        return out

G = T = sys.modules[__name__]                                  # the steps below call these helpers as G.x and T.x


# ======================================================================================================================
# BASELINE (version 1, 28 Nov 2026): Ajuntament de Barcelona open data only. Straight-line distance to the 190 parks of
# 0.5 ha or more, the official walking bands (isochrones at 4 and 2 km/h) and trees within 30 m.
# Out: output/baseline_points.json, baseline_map.json, baseline_summary.json
def baseline():

    R = IN + "/green_raw/"

    WALK_KMH, BIKE_KMH = 4.0, 15.0          # walk: the Ajuntament isochrone speed for adults; bike: our assumption
    MIN = [5, 10, 15]
    WALK_R = [WALK_KMH * 1000 / 60 * m for m in MIN]    # 333, 667, 1000 m
    BIKE_R = [BIKE_KMH * 1000 / 60 * m for m in MIN]    # 1250, 2500, 3750 m

    prem = json.load(open(PREMISES, encoding="utf-8")); cols = prem["cols"]; rows = prem["rows"]
    ix = {c: i for i, c in enumerate(cols)}
    px = np.array([r[ix["x"]] for r in rows], float); py = np.array([r[ix["y"]] for r in rows], float)

    # parks >= 0.5 ha
    parks = []
    for a, p in G.read(R + "2019_pev_parcs_od.gpkg", "pev_parcs_od", ["nom", "area_ha", "tipus", "municipi", "districte"]):
        parks.append((a, p, G.segs(p)))
    dmat = np.empty((len(parks), len(px)))
    for k, (a, p, sg) in enumerate(parks):
        d = G.dist_to_boundary(sg, px, py); d[G.contains(p, px, py)] = 0; dmat[k] = d
    area = np.array([a["area_ha"] for a, _, _ in parks])
    near = dmat.argmin(0); dnear = dmat.min(0)
    def reach(r): return ((dmat <= r) * area[:, None]).sum(0)
    walk_ha = [reach(r) for r in WALK_R]; bike_ha = [reach(r) for r in BIKE_R]
    walk_n = [(dmat <= r).sum(0) for r in WALK_R]; bike_n = [(dmat <= r).sum(0) for r in BIKE_R]

    # official walking-time bands (network, adults 4 km/h; vulnerable 2 km/h)
    def bands(field):
        out = np.full(len(px), -1)
        for a, p in G.read(R + "2019_pev_iso2km4km_od.gpkg", "pev_iso2km4km_od", [field]):
            allr = np.vstack([q[0] for q in p]); xmin, ymin = allr.min(0); xmax, ymax = allr.max(0)
            m = (px >= xmin) & (px <= xmax) & (py >= ymin) & (py <= ymax) & (out < 0)
            if m.any():
                idx = np.where(m)[0]; h = G.contains(p, px[idx], py[idx]); out[idx[h]] = a[field]
        return out
    adult = bands("adultBrk"); vul = bands("vulBrk")

    # trees within 30 m (street, zone and park trees)
    tx, ty = [], []
    for f in ["OD_Arbrat_Viari_BCN.csv", "OD_Arbrat_Zona_BCN.csv", "OD_Arbrat_Parcs_BCN.csv"]:
        for r in csv.DictReader(open(R + f, encoding="utf-8-sig")):
            try: tx.append(float(r["x_etrs89"])); ty.append(float(r["y_etrs89"]))
            except (ValueError, KeyError): pass
    tx = np.array(tx); ty = np.array(ty); n_trees = len(tx)
    cell = 30.0; grid = defaultdict(list)
    for i, (x, y) in enumerate(zip((tx // cell).astype(int), (ty // cell).astype(int))): grid[(x, y)].append(i)
    trees30 = np.zeros(len(px), int)
    for j in range(len(px)):
        cx, cy = int(px[j] // cell), int(py[j] // cell); cand = []
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1): cand += grid.get((cx + ddx, cy + ddy), [])
        if cand:
            c = np.array(cand); trees30[j] = int((np.hypot(tx[c] - px[j], ty[c] - py[j]) <= 30).sum())

    # grade: A = WHO/3-30-300 (>=0.5 ha within 300 m straight line); B = official walk <= 10 min; C = 10-15 min; D = beyond 15 min
    def grade(j):
        if dnear[j] <= 300: return "A"
        if adult[j] in (5, 10): return "B"
        if adult[j] == 15: return "C"
        if adult[j] == 0: return "D"
        return "?"
    gr = [grade(j) for j in range(len(px))]

    pts = []
    for j, r in enumerate(rows):
        a = parks[near[j]][0]
        pts.append([round(px[j]), round(py[j]), f"{r[ix['street']]} {r[ix['num']]}".strip(), r[ix["barri"]], r[ix["district"]], gr[j],
                    round(dnear[j]), a["nom"], round(a["area_ha"], 2), int(adult[j]), int(vul[j]),
                    [round(v, 1) for v in (w[j] for w in walk_ha)], [round(v, 1) for v in (b[j] for b in bike_ha)],
                    [int(v[j]) for v in walk_n], [int(v[j]) for v in bike_n], int(trees30[j])])
    json.dump({"cols": ["x", "y", "address", "barri", "district", "grade", "d_park_m", "park", "park_ha", "walk_band_adult", "walk_band_vulnerable",
                        "walk_ha_5_10_15", "bike_ha_5_10_15", "walk_parks_5_10_15", "bike_parks_5_10_15", "trees_30m"], "rows": pts},
              open(OUT + "/baseline_points.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    # map geometry: parks simplified (every vertex rounded to 5 m, consecutive duplicates dropped)
    mp = []
    for a, p, _ in parks:
        rings = []
        for poly in p:
            r = np.round(poly[0] / 5) * 5; keep = np.r_[True, (np.diff(r, axis=0) != 0).any(1)]; rings.append(r[keep].astype(int).tolist())
        mp.append({"n": a["nom"], "ha": round(a["area_ha"], 2), "t": a["tipus"], "r": rings})
    json.dump(mp, open(OUT + "/baseline_map.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    # summary
    dist = Counter(gr); by_d = defaultdict(Counter)
    for j, r in enumerate(rows): by_d[r[ix["district"]]][gr[j]] += 1
    cmp = {b: {"n": int((adult == b).sum()), "median_m": float(np.median(dnear[adult == b])) if (adult == b).any() else None,
               "p10": float(np.percentile(dnear[adult == b], 10)) if (adult == b).any() else None,
               "p90": float(np.percentile(dnear[adult == b], 90)) if (adult == b).any() else None} for b in [5, 10, 15, 0, -1]}
    summ = {"n": len(px), "grades": dict(dist), "by_district": {k: dict(v) for k, v in sorted(by_d.items())},
            "within300": float((dnear <= 300).mean()), "band_vs_straight": cmp,
            "vul_bands": dict(Counter(int(v) for v in vul)), "adult_bands": dict(Counter(int(v) for v in adult)),
            "walk_ha_median": [float(np.median(w)) for w in walk_ha], "bike_ha_median": [float(np.median(b)) for b in bike_ha],
            "walk_zero": [float((w == 0).mean()) for w in walk_ha],
            "trees30_median": float(np.median(trees30)), "trees30_ge3": float((trees30 >= 3).mean()), "n_trees": n_trees,
            "parks": len(parks), "parks_ha": float(area.sum()), "parks_bcn": sum(1 for a, _, _ in parks if a["municipi"] == "Barcelona"),
            "parks_types": dict(Counter(a["tipus"] for a, _, _ in parks)), "largest": sorted([(a["nom"], round(a["area_ha"], 1)) for a, _, _ in parks], key=lambda x: -x[1])[:8],
            "radii": {"walk_m": WALK_R, "bike_m": BIKE_R}}
    json.dump(summ, open(OUT + "/baseline_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: summ[k] for k in ["n", "grades", "within300", "band_vs_straight", "vul_bands", "walk_ha_median", "bike_ha_median", "walk_zero", "trees30_median", "trees30_ge3", "n_trees", "parks", "parks_ha", "largest"]}, ensure_ascii=False))



# ======================================================================================================================
# NETWORK (version 3, 1 Dec 2026): walking and biking along OpenStreetMap streets, to 1,848 green spaces (Ajuntament parks,
# OpenStreetMap parks, named gardens, woods, beaches, Collserola), for the premises AND every postal address.
# Bike: one average speed (15 km/h with stops; footways at walking pace). Reads output/baseline_points.json for the
# official bands, the trees and the version-1 grades.
# Out: output/points.json (premises), parks.json (map), summary.json, addr/index.json + addr/aNN.json (addresses by street)
def network():


    WALK_ADULT_KMH, WALK_SLOW_KMH = 4.0, 2.0        # the Ajuntament isochrone speeds
    BIKE_KMH = 15.0                                  # ours: one average urban speed incl. stops, on every street (no slope)
    BIKE_PUSH_KMH = 5.0                              # ours: walking the bike on footways/pedestrian streets
    ENTRY_M = 25.0                                   # a network node within 25 m of a green edge counts as an entrance
    MIN = [5, 10, 15]
    t0 = time.time()
    def log(*a): print(f"[{time.time() - t0:6.1f}s]", *a, flush=True)

    # ---------- premises
    prem = json.load(open(PREMISES, encoding="utf-8")); ix = {c: i for i, c in enumerate(prem["cols"])}
    NP = len(prem["rows"])
    # postal addresses: Open Data BCN adreces postals elementals (2025-09-23) + carrerer (street names), both CC BY 4.0
    streets = {r["codi_via"]: (r["nom_curt"], r["nom_oficial"]) for r in csv.DictReader(open(SHARED + "/carrerer.csv", encoding="utf-8"))}
    addr, seenA = [], set()
    for r in csv.DictReader(open(SHARED + "/adreces_postals_elementals.csv", encoding="utf-8-sig")):
        if r["codi_carrer"] not in streets or not r.get("x_etrs89") or not r.get("y_etrs89"): continue
        num = str(int(r["numpost"])) + r["llepost"].strip()
        k = (r["codi_carrer"], num)
        if k in seenA: continue
        seenA.add(k); addr.append((r["codi_carrer"], num, r["districte"], r["barri"], float(r["x_etrs89"]), float(r["y_etrs89"])))
    NA = len(addr)
    PX = np.r_[np.array([r[ix["x"]] for r in prem["rows"]], float), np.array([a[4] for a in addr])]
    PY = np.r_[np.array([r[ix["y"]] for r in prem["rows"]], float), np.array([a[5] for a in addr])]
    # the app's warehouses, commercial and office buildings: measured too, so every place the app can find has figures
    WH = json.load(open(WAREHOUSES, encoding="utf-8")); wx = {c: i for i, c in enumerate(WH["cols"])}; NW = len(WH["rows"])
    PX = np.r_[PX, np.array([r[wx["x"]] for r in WH["rows"]], float)]; PY = np.r_[PY, np.array([r[wx["y"]] for r in WH["rows"]], float)]

    # ---------- street network
    ways = json.load(open(IN + "/osm_raw/streets.json", encoding="utf-8"))["elements"]
    nid = {}; nlat = []; nlon = []
    def node(i, lat, lon):
        k = nid.get(i)
        if k is None: k = nid[i] = len(nlat); nlat.append(lat); nlon.append(lon)
        return k
    FOOTISH = {"footway", "pedestrian", "path", "steps", "corridor", "track", "bridleway"}
    walk_e, bike_e = [], []    # (u, v, length later) ; bike directed
    for w in ways:
        t = w["tags"]; h = t.get("highway"); ids = [node(i, g["lat"], g["lon"]) for i, g in zip(w["nodes"], w["geometry"])]
        if len(ids) < 2: continue
        walk_ok = t.get("foot") not in ("no", "private") and t.get("access") not in ("no", "private") and not (h in ("trunk", "trunk_link") and t.get("foot") not in ("yes", "designated"))
        bk = t.get("bicycle")
        bike_ok = bk not in ("no", "private", "dismount") and t.get("access") not in ("no", "private") and h not in ("steps", "ladder") and not (h in ("trunk", "trunk_link") and bk not in ("yes", "designated"))
        push = h in FOOTISH and bk not in ("yes", "designated", "permissive") and h != "cycleway"
        if bk == "dismount" and h not in ("steps", "ladder"): bike_ok, push = True, True
        ow = t.get("oneway"); contra = t.get("oneway:bicycle") == "no" or h == "cycleway" or any(str(t.get(k, "")).startswith("opposite") for k in ("cycleway", "cycleway:left", "cycleway:right", "cycleway:both"))
        fwd_only = ow in ("yes", "true", "1") and not contra; bwd_only = ow == "-1" and not contra
        for a, b in zip(ids[:-1], ids[1:]):
            if walk_ok: walk_e.append((a, b))
            if bike_ok:
                if not bwd_only: bike_e.append((a, b, push, h == "cycleway"))
                if not fwd_only: bike_e.append((b, a, push, h == "cycleway"))
    del ways
    nlat = np.array(nlat); nlon = np.array(nlon); NX, NY = T.to_utm31(nlat, nlon); N = len(NX)
    log("points", NP, "premises +", NA, "addresses +", NW, "warehouses"); log("nodes", N, "walk edges", len(walk_e), "bike edges", len(bike_e))

    def bike_speed(push): return (BIKE_PUSH_KMH if push else BIKE_KMH) / 3.6

    # lanes: Ajuntament bike lanes, used to tag edges that run along them (for the route share)
    lanes = json.load(open(IN + "/green_raw/CARRIL_BICI.geojson", encoding="utf-8"))["features"]
    lane_pts = []
    for f in lanes:
        gm = f["geometry"]; parts = [gm["coordinates"]] if gm["type"] == "LineString" else gm["coordinates"]
        for p in parts:
            a = np.array(p); x, y = T.to_utm31(a[:, 1], a[:, 0])
            for i in range(len(x) - 1):   # densify every 10 m
                n = max(1, int(np.hypot(x[i + 1] - x[i], y[i + 1] - y[i]) // 10))
                for s in range(n): lane_pts.append((x[i] + (x[i + 1] - x[i]) * s / n, y[i] + (y[i + 1] - y[i]) * s / n))
    lane_pts = np.array(lane_pts); lane_grid = set(zip((lane_pts[:, 0] // 12).astype(int), (lane_pts[:, 1] // 12).astype(int)))
    def on_lane(a, b):
        mx, my = (NX[a] + NX[b]) / 2, (NY[a] + NY[b]) / 2; cx, cy = int(mx // 12), int(my // 12)
        return any((cx + i, cy + j) in lane_grid for i in (-1, 0, 1) for j in (-1, 0, 1))

    # CSR graphs: walk (undirected, length m) and bike (directed, seconds), plus reverse bike for "time to reach green"
    def csr(n, src, dst, w):
        order = np.argsort(src, kind="stable"); src, dst, w = src[order], dst[order], w[order]
        ptr = np.zeros(n + 1, np.int64); np.add.at(ptr, src + 1, 1); return np.cumsum(ptr), dst, w
    we = np.array(walk_e); wl = np.hypot(NX[we[:, 0]] - NX[we[:, 1]], NY[we[:, 0]] - NY[we[:, 1]])
    WALK = csr(N, np.r_[we[:, 0], we[:, 1]], np.r_[we[:, 1], we[:, 0]], np.r_[wl, wl])
    bsec, blane, blen = [], [], []
    for a, b, push, cyc in bike_e:
        L = float(np.hypot(NX[a] - NX[b], NY[a] - NY[b])); bsec.append(L / bike_speed(push)); blen.append(L); blane.append(cyc or on_lane(a, b))
    be = np.array([(a, b) for a, b, *_ in bike_e]); bsec = np.array(bsec); blen = np.array(blen); blane = np.array(blane)
    BIKE_REV = csr(N, be[:, 1], be[:, 0], bsec)          # reversed: from green outwards = time to reach green
    log("graphs built; bike edges on a lane or cycleway", round(blen[blane].sum() / blen.sum() * 100, 1), "% of length")

    def dijkstra(g, sources, cutoff=np.inf, init=None):
        ptr, dst, w = g; dist = np.full(N, np.inf); h = []
        for s in sources:
            d0 = 0.0 if init is None else init[s]
            if d0 < dist[s]: dist[s] = d0; h.append((d0, s))
        heapq.heapify(h)
        while h:
            d, u = heapq.heappop(h)
            if d > dist[u] or d > cutoff: continue
            for k in range(ptr[u], ptr[u + 1]):
                v = dst[k]; nd = d + w[k]
                if nd < dist[v] and nd <= cutoff: dist[v] = nd; heapq.heappush(h, (nd, v))
        return dist

    # snap premises to nearest walk node and nearest bike-reachable node (grid search)
    def snapper(mask):
        idx = np.where(mask)[0]; cell = 60.0; grid = defaultdict(list)
        for i in idx: grid[(int(NX[i] // cell), int(NY[i] // cell))].append(i)
        out = np.empty(len(PX), int); dd = np.empty(len(PX))
        for j in range(len(PX)):
            cx, cy = int(PX[j] // cell), int(PY[j] // cell); r = 1
            while True:
                c = [i for a in range(-r, r + 1) for b in range(-r, r + 1) for i in grid.get((cx + a, cy + b), [])]
                if c: break
                r += 1
            c = np.array(c); d = np.hypot(NX[c] - PX[j], NY[c] - PY[j]); k = d.argmin(); out[j] = c[k]; dd[j] = d[k]
        return out, dd
    wdeg = np.diff(WALK[0]) > 0; snapW, snapWd = snapper(wdeg)
    bdeg = np.diff(BIKE_REV[0]) > 0; snapB, snapBd = snapper(bdeg)
    log("snapped; median snap", round(np.median(snapWd), 1), "m")

    # ---------- green spaces
    def rings_from_relation(e):
        segs = [[(p["lat"], p["lon"]) for p in m["geometry"]] for m in e.get("members", []) if m.get("type") == "way" and m.get("role", "outer") in ("outer", "") and m.get("geometry")]
        rings = []
        while segs:
            r = segs.pop(0)
            changed = True
            while r[0] != r[-1] and changed:
                changed = False
                for i, s in enumerate(segs):
                    if s[0] == r[-1]: r += s[1:]; segs.pop(i); changed = True; break
                    if s[-1] == r[-1]: r += s[::-1][1:]; segs.pop(i); changed = True; break
                    if s[-1] == r[0]: r = s[:-1] + r; segs.pop(i); changed = True; break
                    if s[0] == r[0]: r = s[::-1][:-1] + r; segs.pop(i); changed = True; break
            if len(r) >= 4: rings.append(r)
        return rings
    def to_xy(r):
        a = np.array(r); x, y = T.to_utm31(a[:, 0], a[:, 1]); xy = np.column_stack([x, y])
        if not np.allclose(xy[0], xy[-1]): xy = np.vstack([xy, xy[:1]])
        return xy

    spaces = []   # dict(name, kind, src, polys(list of [ring]), area_ha)
    for a, p in G.read(IN + "/green_raw/2019_pev_parcs_od.gpkg", "pev_parcs_od", ["nom", "area_ha", "tipus"]):
        spaces.append({"name": a["nom"], "kind": "park", "src": "Ajuntament 2019", "polys": p, "ha": a["area_ha"]})
    aj_polys = [s["polys"] for s in spaces]
    osm = json.load(open(IN + "/osm_raw/green.json", encoding="utf-8"))["elements"]
    skipped = Counter()
    for e in osm:
        t = e["tags"]; kind = ("collserola" if "Collserola" in t.get("name", "") and t.get("boundary") == "protected_area" else
                             "beach" if t.get("natural") == "beach" else
                             "forest" if t.get("natural") == "wood" or t.get("landuse") == "forest" else
                             "park" if t.get("leisure") in ("park", "nature_reserve") else "garden" if t.get("leisure") == "garden" else None)
        if kind is None: continue
        if kind != "collserola" and t.get("access") in ("private", "no", "customers") or t.get("garden:type") in ("residential", "private"): skipped["private"] += 1; continue
        if kind == "garden" and not (t.get("name") or t.get("access") in ("yes", "permissive")): skipped["unnamed garden"] += 1; continue
        rr = [e["geometry"]] if e["type"] == "way" else []
        rings = [[(p["lat"], p["lon"]) for p in rr[0]]] if rr else rings_from_relation(e)
        polys = [[to_xy(r)] for r in rings if len(r) >= 4]
        if not polys: continue
        ha = G.poly_area(polys) / 1e4
        cx = np.array([np.mean(polys[0][0][:, 0])]); cy = np.array([np.mean(polys[0][0][:, 1])])
        if kind in ("park", "garden") and any(G.contains(q, cx, cy)[0] for q in aj_polys): skipped["already in Ajuntament layer"] += 1; continue
        spaces.append({"name": t.get("name") or {"forest": "Wood", "beach": "Beach", "park": "Park", "garden": "Garden"}.get(kind, kind), "kind": kind, "src": "OpenStreetMap", "polys": polys, "ha": ha})
    # keep only spaces touching Barcelona's area of interest (within 4 km of a premises bbox)
    bx0, by0, bx1, by1 = PX.min() - 4000, PY.min() - 4000, PX.max() + 4000, PY.max() + 4000
    spaces = [s for s in spaces if any((r[:, 0].max() > bx0) and (r[:, 0].min() < bx1) and (r[:, 1].max() > by0) and (r[:, 1].min() < by1) for p in s["polys"] for r in p)]
    log("green spaces", len(spaces), Counter(s["kind"] for s in spaces), "skipped", dict(skipped))

    # small public green from the Ajuntament list (points, no area): parks and gardens + block-interior gardens
    small = []
    for f, enc in [("opendatabcn_cultura_parcs-i-jardins.csv", "utf-16"), ("opendatabcn_NP-NASIA_Jardins-interiors-illa-csv.csv", None)]:
        raw = open(IN + "/green_raw/" + f, "rb").read()
        txt = raw.decode(enc) if enc else (raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig"))
        seen = set()
        for r in csv.DictReader(txt.splitlines()):
            try: x, y = float(r["geo_epgs_25831_x"]), float(r["geo_epgs_25831_y"])
            except (ValueError, KeyError, TypeError): continue
            if (r["name"], round(x), round(y)) in seen: continue
            seen.add((r["name"], round(x), round(y))); small.append((r["name"], x, y))
    small = list({(n, round(x), round(y)): (n, x, y) for n, x, y in small}.values())
    log("small public green points (Ajuntament list)", len(small))

    # entrances: network nodes within ENTRY_M of a space edge, or inside it
    def entrances(polys, mask_nodes):
        allr = np.vstack([r for p in polys for r in p]); x0, y0 = allr.min(0) - ENTRY_M; x1, y1 = allr.max(0) + ENTRY_M
        cand = np.where(mask_nodes & (NX >= x0) & (NX <= x1) & (NY >= y0) & (NY <= y1))[0]
        if not len(cand): return cand
        inside = np.zeros(len(cand), bool)
        for p in polys: inside |= G.contains([p], NX[cand], NY[cand])
        d = G.dist_to_boundary(np.vstack([G.segs([p]) for p in polys]), NX[cand], NY[cand])
        return cand[inside | (d <= ENTRY_M)]
    for s in spaces:
        s["ew"] = entrances(s["polys"], wdeg); s["eb"] = entrances(s["polys"], bdeg)
    log("entrances done")

    BIG = [s for s in spaces if s["ha"] >= 0.5 or s["kind"] in ("beach", "collserola")]
    def nearest_time(g, ents, speed=None):
        src = np.unique(np.concatenate([s for s in ents if len(s)])) if ents else np.array([], int)
        d = dijkstra(g, src); return d if speed is None else d / speed
    WALK_SEC = lambda kmh: (WALK[0], WALK[1], WALK[2] / (kmh / 3.6))
    walkA = WALK_SEC(WALK_ADULT_KMH); walkS = WALK_SEC(WALK_SLOW_KMH)
    # straight-line distance to nearest big space (edge), for grade A
    segsBig = [np.vstack([G.segs([p]) for p in s["polys"]]) for s in BIG]
    dmin = np.full(len(PX), np.inf); nearest = np.zeros(len(PX), int)
    for k in sorted(range(len(BIG)), key=lambda k: -BIG[k]["ha"]):    # bbox lower bound: measure only points this space could be nearest to
        s, sg = BIG[k], segsBig[k]
        x0, y0 = sg[:, [0, 2]].min(), sg[:, [1, 3]].min(); x1, y1 = sg[:, [0, 2]].max(), sg[:, [1, 3]].max()
        lb = np.hypot(np.maximum(0, np.maximum(x0 - PX, PX - x1)), np.maximum(0, np.maximum(y0 - PY, PY - y1)))
        cand = np.where(lb < dmin)[0]
        if not len(cand): continue
        d = G.dist_to_boundary(sg, PX[cand], PY[cand])
        ci = np.where(lb[cand] == 0)[0]
        for p in s["polys"]:
            for c0 in range(0, len(ci), 1000):
                cc = ci[c0:c0 + 1000]; d[cc[G.contains([p], PX[cand][cc], PY[cand][cc])]] = 0
        better = d < dmin[cand]; dmin[cand[better]] = d[better]; nearest[cand[better]] = k
    log("straight-line distances done")

    tA = dijkstra(walkA, np.unique(np.concatenate([s["ew"] for s in BIG if len(s["ew"])])))
    tS = dijkstra(walkS, np.unique(np.concatenate([s["ew"] for s in BIG if len(s["ew"])])))
    tB = dijkstra(BIKE_REV, np.unique(np.concatenate([s["eb"] for s in BIG if len(s["eb"])])))
    # snap every point to the nearest street that is connected to the green spaces (not to an isolated OSM piece)
    snapW, snapWd = snapper(wdeg & np.isfinite(tA)); snapB, snapBd = snapper(bdeg & np.isfinite(tB))
    log("re-snapped to connected streets; median snap", round(np.median(snapWd), 1), "m")
    # check against the official layer: same 190 parks only
    AJ = [s for s in spaces if s["src"] == "Ajuntament 2019"]
    tA_aj = dijkstra(walkA, np.unique(np.concatenate([s["ew"] for s in AJ if len(s["ew"])])))
    walk_min = (tA[snapW] + snapWd / (WALK_ADULT_KMH / 3.6)) / 60
    slow_min = (tS[snapW] + snapWd / (WALK_SLOW_KMH / 3.6)) / 60
    bike_min = (tB[snapB] + snapBd / (WALK_ADULT_KMH / 3.6)) / 60
    walk_aj_min = (tA_aj[snapW] + snapWd / (WALK_ADULT_KMH / 3.6)) / 60
    log("nearest times done; median walk", round(np.median(walk_min), 1), "bike", round(np.median(bike_min), 1))

    # reach: hectares of green (excluding Collserola and woods, reported apart) within 5/10/15 min, walk and bike
    walk_ha = np.zeros((3, len(PX))); bike_ha = np.zeros((3, len(PX))); walk_n = np.zeros((3, len(PX)), int); bike_n = np.zeros((3, len(PX)), int)
    coll_walk = np.full(len(PX), np.inf); coll_bike = np.full(len(PX), np.inf)
    for s in spaces:
        if s["kind"] in ("collserola",):
            d = dijkstra(walkA, s["ew"], cutoff=45 * 60); coll_walk = np.minimum(coll_walk, (d[snapW] + snapWd / (WALK_ADULT_KMH / 3.6)) / 60)
            d = dijkstra(BIKE_REV, s["eb"], cutoff=45 * 60); coll_bike = np.minimum(coll_bike, (d[snapB] + snapBd / (WALK_ADULT_KMH / 3.6)) / 60)
            continue
        if s["kind"] == "forest" or s["ha"] < 0.05: continue
        if len(s["ew"]):
            d = (dijkstra(walkA, s["ew"], cutoff=15 * 60)[snapW] + snapWd / (WALK_ADULT_KMH / 3.6)) / 60
            for i, m in enumerate(MIN): hit = d <= m; walk_ha[i][hit] += s["ha"]; walk_n[i][hit] += 1
        if len(s["eb"]):
            d = (dijkstra(BIKE_REV, s["eb"], cutoff=15 * 60)[snapB] + snapBd / (WALK_ADULT_KMH / 3.6)) / 60
            for i, m in enumerate(MIN): hit = d <= m; bike_ha[i][hit] += s["ha"]; bike_n[i][hit] += 1
    log("reach done")

    # small squares within a 5-minute walk (count, straight line <= 333 m: the list has points only)
    sx = np.array([x for _, x, _ in small]); sy = np.array([y for _, _, y in small])
    small5 = np.concatenate([(np.hypot(sx[None, :] - PX[i:i + 2000, None], sy[None, :] - PY[i:i + 2000, None]) <= WALK_ADULT_KMH / 3.6 * 300).sum(1) for i in range(0, len(PX), 2000)]).astype(int)

    # official band per premises (from the earlier run) for the check
    base = json.load(open(OUT + "/baseline_points.json", encoding="utf-8")); band = np.array([r[base["cols"].index("walk_band_adult")] for r in base["rows"]])
    def band_of(m): return np.where(m <= 5, 5, np.where(m <= 10, 10, np.where(m <= 15, 15, 0)))
    ours_aj = band_of(walk_aj_min[:NP])
    agree_mask = band >= 0
    agree = float((ours_aj[agree_mask] == band[agree_mask]).mean()); within1 = float((np.abs(np.searchsorted([5, 10, 15, 999], walk_aj_min[:NP][agree_mask], side="left") - np.searchsorted([5, 10, 15, 999], np.where(band[agree_mask] == 0, 999, band[agree_mask]), side="left")) <= 1).mean())
    conf = Counter(zip(band[agree_mask].tolist(), ours_aj[agree_mask].tolist()))

    def fin(v):                                     # JSON has no Infinity: write null
        if isinstance(v, list): return [fin(x) for x in v]
        if isinstance(v, float) and not np.isfinite(v): return None
        return v
    def grade(j):
        if dmin[j] <= 300: return "A"
        if walk_min[j] <= 10: return "B"
        if walk_min[j] <= 15: return "C"
        return "D"
    gr = [grade(j) for j in range(len(PX))]

    # bike route share on lanes, for the nearest big space (follow predecessors on the reversed graph)
    rows = []
    TREES = [r[base["cols"].index("trees_30m")] for r in base["rows"]]
    for j, r in enumerate(prem["rows"]):
        s = BIG[nearest[j]]
        rows.append([round(PX[j]), round(PY[j]), f"{r[ix['street']]} {r[ix['num']]}".strip(), r[ix["barri"]], r[ix["district"]], gr[j],
                     round(dmin[j]), s["name"], round(s["ha"], 2), s["kind"],
                     round(float(walk_min[j]), 1), round(float(slow_min[j]), 1), round(float(bike_min[j]), 1),
                     [round(float(v), 1) for v in walk_ha[:, j]], [round(float(v), 1) for v in bike_ha[:, j]],
                     [int(v) for v in walk_n[:, j]], [int(v) for v in bike_n[:, j]],
                     None if not np.isfinite(coll_walk[j]) else round(float(coll_walk[j]), 1), None if not np.isfinite(coll_bike[j]) else round(float(coll_bike[j]), 1),
                     int(small5[j]), int(band[j]), TREES[j]])
    rows = fin(rows)
    json.dump({"cols": ["x", "y", "address", "barri", "district", "grade", "d_green_m", "green", "green_ha", "green_kind", "walk_min", "walk_slow_min", "bike_min",
                        "walk_ha_5_10_15", "bike_ha_5_10_15", "walk_n_5_10_15", "bike_n_5_10_15", "collserola_walk_min", "collserola_bike_min", "small_green_5min", "official_band", "trees_30m"],
               "rows": rows}, open(OUT + "/points.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    mp = []
    for s in spaces:
        if s["ha"] < 0.05 and s["kind"] not in ("beach",): continue
        rings = []
        for p in s["polys"]:
            r = np.round(p[0] / 5) * 5; keep = np.r_[True, (np.diff(r, axis=0) != 0).any(1)]; r = r[keep]
            if s["kind"] in ("collserola", "forest") and len(r) > 400: r = r[:: max(1, len(r) // 400)]
            rings.append(r.astype(int).tolist())
        mp.append({"n": s["name"], "ha": round(s["ha"], 2), "k": s["kind"], "s": s["src"], "r": rings})
    json.dump({"spaces": mp, "small": [[n, round(x), round(y)] for n, x, y in small]}, open(OUT + "/parks.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

    by_d = defaultdict(Counter)
    for j, r in enumerate(prem["rows"]): by_d[r[ix["district"]]][gr[j]] += 1
    old = base; oc = {c: i for i, c in enumerate(old["cols"])}
    old_g = [r[oc["grade"]] for r in old["rows"]]; moves = Counter(zip(old_g, gr[:NP]))
    summ = {"n": NP, "n_addresses": NA, "grades": dict(Counter(gr[:NP])), "grades_addresses": dict(Counter(gr[NP:NP + NA])), "grades_warehouses": dict(Counter(gr[NP + NA:])), "by_district": {k: dict(v) for k, v in sorted(by_d.items())},
            "old_grades": dict(Counter(old_g)), "moves": {f"{a}>{b}": n for (a, b), n in moves.items() if a != b},
            "spaces": dict(Counter(s["kind"] for s in spaces)), "spaces_src": dict(Counter(s["src"] for s in spaces)), "skipped": dict(skipped), "small_points": len(small),
            "agree_official_same_band": agree, "agree_within_one_band": within1, "confusion": {f"{a}>{b}": n for (a, b), n in conf.items()},
            "median": {"walk": float(np.median(walk_min[:NP])), "slow": float(np.median(slow_min[:NP])), "bike": float(np.median(bike_min[:NP])),
                       "walk_ha": [float(np.median(v[:NP])) for v in walk_ha], "bike_ha": [float(np.median(v[:NP])) for v in bike_ha]},
            "slow_over15": float((slow_min[:NP] > 15).mean()), "walk_over15": float((walk_min[:NP] > 15).mean()),
            "coll_walk_15": float((coll_walk[:NP] <= 15).mean()), "coll_bike_15": float((coll_bike[:NP] <= 15).mean()), "coll_bike_30": float((coll_bike[:NP] <= 30).mean()),
            "small5_median": float(np.median(small5[:NP])), "small5_zero": float((small5[:NP] == 0).mean()),
            "bike_lane_share_of_network": float(blen[blane].sum() / blen.sum()), "nodes": int(N), "walk_edges": len(walk_e), "bike_edges": len(bike_e),
            "assumptions": {"walk_kmh": [WALK_ADULT_KMH, WALK_SLOW_KMH], "bike_kmh": BIKE_KMH, "bike_push_kmh": BIKE_PUSH_KMH, "entry_m": ENTRY_M}}
    json.dump(summ, open(OUT + "/summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    log(json.dumps({k: summ[k] for k in ["grades", "grades_addresses", "agree_official_same_band", "median", "coll_bike_15", "coll_bike_30", "assumptions"]}, ensure_ascii=False))

    # ---------- addresses: compact lookup file; barri and district names voted from the premises at the same doorway
    tree = defaultdict(list)
    for k, a in enumerate(addr): tree[(int(a[4] // 50), int(a[5] // 50))].append(k)
    vote = defaultdict(Counter)
    for j, r in enumerate(prem["rows"]):
        x, y = PX[j], PY[j]; best, bd = None, 40.0
        for u in (-1, 0, 1):
            for v in (-1, 0, 1):
                for k in tree.get((int(x // 50) + u, int(y // 50) + v), []):
                    d = float(np.hypot(addr[k][4] - x, addr[k][5] - y))
                    if d < bd: best, bd = k, d
        if best is not None: vote[(addr[best][2], addr[best][3])][(r[ix["barri"]], r[ix["district"]])] += 1
    bname = {k: c.most_common(1)[0][0] for k, c in vote.items()}
    log("barri codes named", len(bname), "of", len({(a[2], a[3]) for a in addr}))
    SI, BI, GI = {}, {}, {}
    def idx(d, k): return d.setdefault(k, len(d))
    arows = []
    for k, a in enumerate(addr):
        j = NP + k; s = BIG[nearest[j]]
        arows.append([idx(SI, a[0]), a[1], idx(BI, bname.get((a[2], a[3]), ("", ""))), round(PX[j]), round(PY[j]), gr[j], round(dmin[j]),
                      idx(GI, (s["name"], round(s["ha"], 2), s["kind"])), round(float(walk_min[j]), 1), round(float(bike_min[j]), 1),
                      [round(float(v), 1) for v in walk_ha[:, j]], [round(float(v), 1) for v in bike_ha[:, j]],
                      [int(v) for v in walk_n[:, j]], [int(v) for v in bike_n[:, j]], int(small5[j])])
    inv = lambda d: [k for k, _ in sorted(d.items(), key=lambda t: t[1])]
    # split: streets in name order, cut into chunks of about CHUNK rows; the index says which chunk holds each street
    CHUNK = 7500
    os.makedirs(OUT + "/addr", exist_ok=True)
    for f in os.listdir(OUT + "/addr"): os.remove(OUT + "/addr/" + f)
    byS = defaultdict(list)
    for r in arows: byS[r[0]].append(r)
    order = sorted(byS, key=lambda si: streets[inv(SI)[si]][0].lower())
    chunk_of, chunks, cur = {}, [], []
    for si in order:
        if cur and len(cur) + len(byS[si]) > CHUNK: chunks.append(cur); cur = []
        cur += byS[si]; chunk_of[si] = len(chunks)
    if cur: chunks.append(cur)
    for k, rows_k in enumerate(chunks):
        json.dump({"rows": rows_k}, open(OUT + f"/addr/a{k:02d}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"source": "Open Data BCN: adreces postals elementals (2024-11-12) and carrerer (2026-12-01), CC BY 4.0", "n": len(arows),
               "streets": [list(streets[c]) + [chunk_of.get(i, -1)] for i, c in enumerate(inv(SI))], "barris": [list(b) for b in inv(BI)], "greens": [list(g) for g in inv(GI)],
               "cols": ["street", "num", "barri", "x", "y", "grade", "d_green_m", "green", "walk_min", "bike_min", "walk_ha_5_10_15", "bike_ha_5_10_15", "walk_n_5_10_15", "bike_n_5_10_15", "small_green_5min"],
               "files": len(chunks)}, open(OUT + "/addr/index.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log("addresses written", len(arows), "in", len(chunks), "chunks")
    wrows = []
    for k, r in enumerate(WH["rows"]):
        j = NP + NA + k; s = BIG[nearest[j]]
        wrows.append([r[wx["ref"]], gr[j], round(dmin[j]), [s["name"], round(s["ha"], 2), s["kind"]], fin(round(float(walk_min[j]), 1)), fin(round(float(bike_min[j]), 1)),
                      [round(float(v), 1) for v in walk_ha[:, j]], [round(float(v), 1) for v in bike_ha[:, j]],
                      [int(v) for v in walk_n[:, j]], [int(v) for v in bike_n[:, j]], int(small5[j])])
    json.dump({"cols": ["ref", "grade", "d_green_m", "green", "walk_min", "bike_min", "walk_ha_5_10_15", "bike_ha_5_10_15", "walk_n_5_10_15", "bike_n_5_10_15", "small_green_5min"],
               "rows": wrows}, open(OUT + "/warehouses.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    log("warehouses written", len(wrows))



# ======================================================================================================================
# SITE: the published page (code/page.html) with its data, in output/site/, ready to publish as the artifact
def site():
    dst = Path(OUT) / "site"
    if dst.exists(): shutil.rmtree(dst)
    dst.mkdir(parents=True)
    shutil.copy(TOPIC / "code" / "page.html", dst / "index.html")
    for f in ("points.json", "parks.json", "summary.json"): shutil.copy(Path(OUT) / f, dst / f)
    shutil.copytree(Path(OUT) / "addr", dst / "addr")
    print("site ->", dst, sum(1 for _ in dst.rglob("*") if _.is_file()), "files")


# ======================================================================================================================
# APP: the data the NOMAD app's "Green spaces" step reads, written straight into the app's data folder (team rule: the
# step writes into app/data, nothing is copied by hand). Optional argument: another app/data folder.
# Out: <app/data>/green.json (every premises in premises.json order, every warehouse by ref, the district shares) and
#      <app/data>/green_parks.json (the green spaces and small squares for the map)
def app(target=None):
    dst = Path(target) if target else MYAPP
    pts = json.load(open(OUT + "/points.json", encoding="utf-8")); c = {k: i for i, k in enumerate(pts["cols"])}
    wh = json.load(open(OUT + "/warehouses.json", encoding="utf-8")); summ = json.load(open(OUT + "/summary.json", encoding="utf-8"))
    GI = {}
    def gi(g): return GI.setdefault(tuple(g), len(GI))
    row = lambda r: [r[c["grade"]], r[c["d_green_m"]], gi([r[c["green"]], r[c["green_ha"]], r[c["green_kind"]]]), r[c["walk_min"]], r[c["bike_min"]],
                     r[c["walk_ha_5_10_15"]], r[c["bike_ha_5_10_15"]], r[c["walk_n_5_10_15"]], r[c["bike_n_5_10_15"]], r[c["small_green_5min"]]]
    out = {"source": "Alvaro's files/8_report_and_city/green_space_access (green_access.py app)",
           "cols": ["grade", "d_green_m", "green", "walk_min", "bike_min", "walk_ha_5_10_15", "bike_ha_5_10_15", "walk_n_5_10_15", "bike_n_5_10_15", "small_green_5min"],
           "premises": [row(r) for r in pts["rows"]],
           "warehouses": {w[0]: [w[1], w[2], gi(w[3])] + w[4:] for w in wh["rows"]},
           "by_district": summ["by_district"], "grades": summ["grades"], "speeds": summ["assumptions"]}
    out["greens"] = [list(g) for g, _ in sorted(GI.items(), key=lambda t: t[1])]
    json.dump(out, open(dst / "green.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    shutil.copy(Path(OUT) / "parks.json", dst / "green_parks.json")
    print("app ->", dst, "green.json", (dst / "green.json").stat().st_size // 1024, "KB, green_parks.json", (dst / "green_parks.json").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in ("baseline", "network", "site", "app"): sys.exit(__doc__)
    if cmd == "app": app(sys.argv[2] if len(sys.argv) > 2 else None)
    else: {"baseline": baseline, "network": network, "site": site}[cmd]()
