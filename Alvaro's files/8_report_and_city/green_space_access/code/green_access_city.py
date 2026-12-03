"""Green space access for every Barcelona building that is NOT under NOMAD (not an empty premises, warehouse, commercial or
office building of the app): the same measures as green_access.py, taken from the building's own postal address.

How (Alvaro, 3 Dec 2026):
  1. the buildings and their footprints: the 3D city tiles of the app (Alvaro's files/app/data/city/t_*.json, Catastro INSPIRE)
  2. the measures: green_access.py `network` already measured every postal address along real streets
     (output/addr/, local). A building takes the address inside its footprint; with several, the one nearest the
     footprint's centre; with none, the nearest address within 30 m of the footprint; beyond that it is not measured.
  3. buildings under NOMAD (app/data/premises.json, warehouses.json) are skipped: the app already has them (green.json).
Run from the repo root, after green_access.py network:
  python "Alvaro's files/8_report_and_city/green_space_access/code/green_access_city.py"
Out: Alvaro's files/app/data/green_city/g_X.json (X = the first character of the cadastral reference: few files, as the
published site holds at most 512; the app loads
one when a building is clicked): {"cols": [...], "rows": {ref: [grade, d_green_m, [green, ha, kind], walk_min, bike_min,
walk_ha_5_10_15, bike_ha_5_10_15, walk_n_5_10_15, bike_n_5_10_15, small_green_5min, address, x, y]}, "greens": [[name, ha, kind]]}
(green = an index into the file's greens)
"""
import base64, glob, json, math, os
from array import array
from collections import defaultdict
from pathlib import Path

TOPIC = Path(__file__).resolve().parents[1]
MINE = TOPIC.parents[1]
ADDR = TOPIC / "output" / "addr"
APPDATA = MINE / "app" / "data"
OUT = APPDATA / "green_city"
NEAR_M = 30.0                                            # m: an address this close to the footprint stands for the building


def inside(x, y, ring):
    a = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            a = not a
    return a


def seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def buildings():
    """ref -> list of part rings (UTM), from the app's 3D city tiles."""
    B = defaultdict(list)
    for f in glob.glob(str(APPDATA / "city" / "t_*.json")):
        t = json.load(open(f, encoding="utf-8"))
        xy = array("h"); xy.frombytes(base64.b64decode(t["xy"]))
        k = 0
        for part, n in enumerate(t["n"]):
            ring = [(t["x0"] + xy[k + 2 * i] / 10, t["y0"] + xy[k + 2 * i + 1] / 10) for i in range(n)]; k += 2 * n
            B[t["b"][t["bid"][part]][0]].append(ring)
    return B


def main():
    ix = json.load(open(ADDR / "index.json", encoding="utf-8"))
    rows = [r for f in sorted(glob.glob(str(ADDR / "a*.json"))) for r in json.load(open(f, encoding="utf-8"))["rows"]]
    grid = defaultdict(list)                                       # addresses on a 50 m grid
    for k, r in enumerate(rows):
        grid[(int(r[3] // 50), int(r[4] // 50))].append(k)
    nomad = set()                                                  # buildings under NOMAD: empty premises, warehouses, offices
    for name in ("premises.json", "warehouses.json"):
        d = json.load(open(APPDATA / name, encoding="utf-8")); c = d["cols"].index("ref")
        nomad |= {str(r[c]).strip()[:14] for r in d["rows"] if r[c]}
    B = buildings()
    out, n = defaultdict(dict), defaultdict(int)
    for ref, rings in B.items():
        if ref in nomad:
            n["under NOMAD (skipped)"] += 1; continue
        xs = [p[0] for r in rings for p in r]; ys = [p[1] for r in rings for p in r]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        cand = {k for gx in range(int((min(xs) - NEAR_M) // 50), int((max(xs) + NEAR_M) // 50) + 1)
                for gy in range(int((min(ys) - NEAR_M) // 50), int((max(ys) + NEAR_M) // 50) + 1) for k in grid.get((gx, gy), [])}
        ins = [k for k in cand if any(inside(rows[k][3], rows[k][4], r) for r in rings)]
        if ins:
            k = min(ins, key=lambda k: math.hypot(rows[k][3] - cx, rows[k][4] - cy)); n["address inside"] += 1
        else:
            dist = lambda k: min(seg_dist(rows[k][3], rows[k][4], *r[i - 1], *r[i]) for r in rings for i in range(len(r)))
            near = [(dist(k), k) for k in cand]
            near = [t for t in near if t[0] <= NEAR_M]
            if not near:
                n["no address within 30 m (not measured)"] += 1; continue
            k = min(near)[1]; n["nearest address within 30 m"] += 1
        a = rows[k]
        st = ix["streets"][a[0]]
        out[ref[:1]][ref] = [a[5], a[6], a[7], a[8], a[9], a[10], a[11], a[12], a[13], a[14], f"{st[1] or st[0]} {a[1]}", a[3], a[4]]
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("g_*.json"):
        f.unlink()
    cols = ["grade", "d_green_m", "green", "walk_min", "bike_min", "walk_ha_5_10_15", "bike_ha_5_10_15", "walk_n_5_10_15",
            "bike_n_5_10_15", "small_green_5min", "address", "x", "y"]
    for key, rs in out.items():
        used = sorted({r[2] for r in rs.values()}); gi = {g: i for i, g in enumerate(used)}   # the file's own list of nearest greens
        for r in rs.values():
            r[2] = gi[r[2]]
        json.dump({"greens": [ix["greens"][g] for g in used], "source": "green_access_city.py: green_access.py network results of the building's postal address (Open Data BCN "
                             "addresses, OpenStreetMap streets and green, Ajuntament green spaces)", "cols": cols, "rows": rs},
                  open(OUT / f"g_{key}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    size = sum(f.stat().st_size for f in OUT.glob("g_*.json"))
    print(f"{len(B)} buildings in the 3D city:", json.dumps(dict(n)))
    print(f"{sum(len(v) for v in out.values())} measured, in {len(out)} files, {size / 1e6:.1f} MB in {OUT.relative_to(MINE.parent)}")


if __name__ == "__main__":
    main()
