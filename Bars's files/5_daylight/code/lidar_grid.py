"""1 m roof-top and ground grids from ICGC Territorial LiDAR v3.1 (2021-2023, CC BY 4.0), for real building heights in
the VSC screening (vsc_city.py v2).

Method by Bhavini (Bhavini's files/2_building/code/lidar_heights.py, "grids" step), rewritten here for Bars's daylight
folder and the shops' 150 m search area: each 1 km LAZ tile is downloaded, reduced to two 1 m grids, saved as .npz and
the LAZ is deleted.
  top = highest point of ASPRS class 6 (building) in each 1 m cell; gnd = lowest point of class 2 (ground). Metres
  above sea level (orthometric heights as in the LAZ). Arrays are indexed [ix, iy] from the tile's south-west corner.
Tiles: every 1 km tile that intersects a 150 m buffer around the 6,149 shops (app/data/premises.json).
Out: Bars's files/5_daylight/input/lidar/EEENNN.npz (git-ignored), log.txt next to them. Resumable: done tiles are skipped.
Source: Institut Cartogràfic i Geològic de Catalunya (ICGC), LiDAR Territorial v3r1 2021-2023, CC BY 4.0.

Run from the repo root (conda env cadaster, needs laspy + lazrs):
  python "Bars's files/5_daylight/code/lidar_grid.py" tiles                 # list the tiles
  python "Bars's files/5_daylight/code/lidar_grid.py" grids [EEENNN ...]    # all tiles (or the ones given)
  python "Bars's files/5_daylight/code/lidar_grid.py" check EEENNN          # LiDAR height vs Catastro floors
"""
import os
os.environ.setdefault("MKL_THREADING_LAYER", "SEQUENTIAL")   # conda MKL crashes (0xc06d007f) when the env is not activated
import json
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "Bars's files/app/data"
GRID = REPO / "Bars's files/5_daylight/input/lidar"
BASE = ("https://datacloud.icgc.cat/datacloud/lidar-territorial/laz_unzip/full10km%02d%02d/"
        "lidar-territorial-v3r1-full1km%03d%03d-2021-2023.laz")
BUFFER = 150.0
socket.setdefaulttimeout(60)                             # a stalled download fails after 60 s and is retried (3 tries)


def log(msg):
    GRID.mkdir(parents=True, exist_ok=True)
    line = "%s %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    with open(GRID / "log.txt", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def tiles():
    """(e, n) in km, n = northing km - 4000 (the ICGC file name), for every tile within 150 m of a shop."""
    rows = json.loads((DATA / "premises.json").read_text(encoding="utf-8"))["rows"]
    need = set()
    for r in rows:
        x, y = r[0], r[1]
        for e in range(int((x - BUFFER) // 1000), int((x + BUFFER) // 1000) + 1):
            for n in range(int((y - BUFFER) // 1000), int((y + BUFFER) // 1000) + 1):
                need.add((e, n - 4000))
    return sorted(need)


TRIES, MIN_SPEED, SPEED_WINDOW = 3, 1e6, 120.0          # retry a tile slower than 1 MB/s over 2 minutes, 3 tries


class SlowDownload(Exception):
    pass


def download(url, dest):
    """Stream url to dest. Aborts (SlowDownload) when a 2-minute window averages under 1 MB/s; a stall raises the
    60 s socket timeout. Returns the average speed in bytes/s."""
    t0 = win_t = time.time()
    total = win_n = 0
    req = urllib.request.Request(url, headers={"User-Agent": "NOMAD research (IAAC MaAI); one download per tile"})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            total += len(chunk)
            win_n += len(chunk)
            now = time.time()
            if now - win_t >= SPEED_WINDOW:
                rate = win_n / (now - win_t)
                if rate < MIN_SPEED:
                    raise SlowDownload("slow: %.2f MB/s over %.0f s after %.0f MB" % (rate / 1e6, now - win_t, total / 1e6))
                win_t, win_n = now, 0
    return total / max(time.time() - t0, 1e-6)


def grid(e, n):
    """Download one tile, write EEENNN.npz (top, gnd), delete the LAZ. Returns a status string."""
    import laspy
    name = "%03d%03d" % (e, n)
    out = GRID / (name + ".npz")
    if out.exists():
        return "have"
    tmp = GRID / "tmp" / (name + ".laz")
    tmp.parent.mkdir(parents=True, exist_ok=True)
    url = BASE % (e // 10, n // 10, e, n)
    t0 = time.time()
    for attempt in range(1, TRIES + 1):
        try:
            speed = download(url, tmp)
            break
        except urllib.error.HTTPError as err:
            if err.code == 404:
                np.savez_compressed(out, none=np.zeros(1))
                return "no tile (404)"
            log("%s try %d/%d: HTTP %d" % (name, attempt, TRIES, err.code))
        except Exception as err:                         # slow (see download), timeout, connection reset
            log("%s try %d/%d: %s" % (name, attempt, TRIES, err))
        time.sleep(10)
    else:
        if tmp.exists():
            tmp.unlink()
        return "failed download after %d tries" % TRIES
    mb, t1 = tmp.stat().st_size / 1e6, time.time()
    top = np.full((1000, 1000), np.nan, "f4")
    gnd = np.full((1000, 1000), np.nan, "f4")
    npts = 0
    with laspy.open(str(tmp)) as r:                      # in chunks: a whole tile would need over 1 GB of memory
        for L in r.chunk_iterator(2_000_000):
            x, y, z, c = np.asarray(L.x), np.asarray(L.y), np.asarray(L.z), np.asarray(L.classification)
            ix = np.clip((x - e * 1000).astype(int), 0, 999)
            iy = np.clip((y - (4000 + n) * 1000).astype(int), 0, 999)
            b, g = c == 6, c == 2
            np.fmax.at(top, (ix[b], iy[b]), z[b].astype("f4"))
            np.fmin.at(gnd, (ix[g], iy[g]), z[g].astype("f4"))
            npts += len(x)
    np.savez_compressed(out, top=top, gnd=gnd, e=e, n=n)
    tmp.unlink()
    return ("ok: %.0f MB LAZ, %.1f M points, download %.0f s (%.1f MB/s, try %d), grid %.0f s, npz %.1f MB, "
            "building cells %d, ground cells %d" % (mb, npts / 1e6, t1 - t0, speed / 1e6, attempt, time.time() - t1,
                                                    out.stat().st_size / 1e6, np.isfinite(top).sum(), np.isfinite(gnd).sum()))


def grids(names=None):
    jobs = [(int(s[:3]), int(s[3:])) for s in names] if names else tiles()
    log("grids: %d tiles" % len(jobs))
    t0 = time.time()
    for i, (e, n) in enumerate(jobs):
        try:
            st = grid(e, n)
        except Exception as err:                         # keep going; a failed tile is retried on the next run
            st = "error: %r" % err
            for p in (GRID / "tmp" / ("%03d%03d.laz" % (e, n)), GRID / ("%03d%03d.npz" % (e, n))):
                if p.exists() and st.startswith("error"):
                    p.unlink()
        log("%d/%d %03d%03d %s (%.0f s total)" % (i + 1, len(jobs), e, n, st, time.time() - t0))


def check(name):
    """Per building part inside the tile: LiDAR height = roof (75th percentile of `top` inside the footprint) minus
    ground (median of `gnd` within 20 m around it), against the Catastro floor count."""
    import shapely
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from vsc_city import City
    e, n = int(name[:3]), int(name[3:])
    d = np.load(GRID / (name + ".npz"))
    top, gnd = d["top"], d["gnd"]
    x0, y0 = e * 1000, (4000 + n) * 1000
    city = City.from_tiles(DATA / "city")
    idx = city.tree.query(shapely.box(x0 + 25, y0 + 25, x0 + 975, y0 + 975), predicate="contains")
    cx, cy = np.meshgrid(np.arange(1000) + x0 + 0.5, np.arange(1000) + y0 + 0.5, indexing="ij")
    refs = {v: k for k, v in city.ref_id.items()}
    rows = []
    for k in idx:
        g = city.geoms[k]
        if g.area < 50:
            continue
        a0, b0, a1, b1 = (int(v) for v in g.bounds)
        win = (slice(a0 - x0, a1 - x0 + 1), slice(b0 - y0, b1 - y0 + 1))
        inside = shapely.contains_xy(g, cx[win], cy[win])
        roof = top[win][inside]
        roof = roof[np.isfinite(roof)]
        ring = (slice(max(a0 - x0 - 20, 0), min(a1 - x0 + 21, 1000)), slice(max(b0 - y0 - 20, 0), min(b1 - y0 + 21, 1000)))
        gr = gnd[ring][np.isfinite(gnd[ring])]
        if len(roof) < 0.5 * inside.sum() or len(gr) < 10:
            continue
        h = float(np.percentile(roof, 75) - np.median(gr))
        rows.append((refs[city.part_ref[k]], int(city.part_up[k]), round(g.area), h))
    up = np.array([r[1] for r in rows])
    h = np.array([r[3] for r in rows])
    m4, m5 = 4 + 3 * (up - 1), 5 + 3 * (up - 1)
    print("tile %s: %d building parts with LiDAR roof cover >= 50 %% and area >= 50 m2" % (name, len(rows)))
    print("LiDAR height - model (4 m + 3 m/floor): median %+.1f m, p10 %+.1f, p90 %+.1f | model 5 m: median %+.1f m"
          % (np.median(h - m4), np.percentile(h - m4, 10), np.percentile(h - m4, 90), np.median(h - m5)))
    print("Pearson r (LiDAR height, floors) = %.3f" % np.corrcoef(h, up)[0, 1])
    for f in sorted(set(up)):
        if (up == f).sum() >= 10:
            hs = h[up == f]
            print("  floors %2d: n %4d  LiDAR median %5.1f m (p25 %5.1f, p75 %5.1f)  model 4 m %5.1f  5 m %5.1f"
                  % (f, len(hs), np.median(hs), np.percentile(hs, 25), np.percentile(hs, 75), 4 + 3 * (f - 1), 5 + 3 * (f - 1)))
    return rows


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tiles"
    if cmd == "tiles":
        T = tiles()
        print(len(T), "tiles:", " ".join("%03d%03d" % t for t in T))
    elif cmd == "grids":
        grids(sys.argv[2:] or None)
    elif cmd == "check":
        rows = check(sys.argv[2])
        for want in sys.argv[3:]:
            for r in rows:
                if r[0] == want:
                    print("  %s: floors %d, footprint %d m2, LiDAR height %.1f m, model 4 m %.0f m"
                          % (r[0], r[1], r[2], r[3], 4 + 3 * (r[1] - 1)))
