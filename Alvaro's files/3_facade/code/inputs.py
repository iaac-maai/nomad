"""NOMAD - facade inputs: everything facade.py reads, fetched for ONE building and kept on this PC (never committed).

  buildings   Catastro INSPIRE Buildings for Barcelona (open data, Dirección General del Catastro): the 49.7 MB zip is
              read in pieces, never unpacked -> data/catastro/buildings.json.gz (footprint + building parts with floors).
              Same code as Bhavini's src/building/catastro_buildings.py.
  lidar       ICGC Territorial LiDAR v3.1 (2021-2023, CC BY 4.0): only the 1 km tiles under the building (+30 m), each
              reduced to two 1 m grids (top of building points, ground points); the ~300 MB tile is then deleted
              -> data/lidar/grid/<e><n>.npz. Same code as Bhavini's src/building/lidar_heights.py tile().
  photo       Catastro facade photo (OVCFotoFachada, free, no sign-in). Sede legal notice: PRIVATE USE ONLY. Saved with its
              access date -> data/catastro/facades/<ref>.jpg + <ref>.json. Never on GitHub, the site or shared.

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/inputs.py" <ref>
(laspy[lazrs] is needed for the LiDAR: .venv-gpu has it). Everything lands in Alvaro's files/3_facade/input/ and the photos in private/catastro_facade_photos/ (git-ignored).
"""
import datetime
import gzip
import json
import re
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

from facade import BUILDINGS, INPUT, PHOTOS

INSPIRE = "https://www.catastro.hacienda.gob.es/INSPIRE/Buildings/08/08900-BARCELONA/A.ES.SDGC.BU.08900.zip"
ZIP = INPUT / "catastro/raw/A.ES.SDGC.BU.08900.zip"
LIDAR = ("https://datacloud.icgc.cat/datacloud/lidar-territorial/laz_unzip/full10km%02d%02d/"
         "lidar-territorial-v3r1-full1km%03d%03d-2021-2023.laz")
GRID, TMP = INPUT / "lidar/grid", INPUT / "lidar/tmp"
PHOTO_URL = "https://ovc.catastro.meh.es/OVCServWeb/OVCWcfLibres/OVCFotoFachada.svc/RecuperarFotoFachadaGet?ReferenciaCatastral=%s"
UA = {"User-Agent": "NOMAD research script (academic, non-commercial)"}


def get(url, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300) as r, open(out, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    return out


# ---- Catastro INSPIRE buildings (Bhavini's catastro_buildings.py) ----------------------------------------------------
RE_ID = re.compile(r'gml:id="ES\.SDGC\.BU\.([0-9A-Z]{14})(?:_part(\d+))?"')
RE_POS = re.compile(r"<gml:(exterior|interior)>\s*<gml:LinearRing>\s*<gml:posList[^>]*>([^<]+)</gml:posList>")
FIELD = {k: re.compile(r"<bu-ext2d:%s[^>]*>([^<]*)</bu-ext2d:%s>" % (k, k)) for k in
         ("currentUse", "numberOfBuildingUnits", "numberOfDwellings", "numberOfFloorsAboveGround", "numberOfFloorsBelowGround")}
RE_AREA = re.compile(r"<bu-ext2d:value uom=\"m2\">([0-9.]+)</bu-ext2d:value>")


def _features(name):
    with zipfile.ZipFile(ZIP) as z, z.open(name) as f:
        buf = ""
        while True:
            chunk = f.read(8 << 20)
            if not chunk:
                break
            buf += chunk.decode("utf-8", "replace")
            parts = buf.split("</gml:featureMember>")
            buf = parts.pop()
            yield from parts


def _rings(txt):
    polys = []
    for kind, pos in RE_POS.findall(txt):
        v = [float(x) for x in pos.split()]
        ring = [[round(v[i], 2), round(v[i + 1], 2)] for i in range(0, len(v) - 1, 2)]
        if kind == "exterior":
            polys.append([ring])
        elif polys:
            polys[-1].append(ring)
    return polys


def _num(m):
    try:
        return int(float(m.group(1))) if m and m.group(1).strip() else None
    except ValueError:
        return None


def buildings():
    if BUILDINGS.exists():
        return print("have", BUILDINGS)
    if not ZIP.exists():
        print("downloading", INSPIRE); get(INSPIRE, ZIP)
    bld = {}
    for t in _features("A.ES.SDGC.BU.08900.building.gml"):
        m = RE_ID.search(t)
        if not m:
            continue
        a = RE_AREA.search(t)
        bld[m.group(1)] = {"use": (FIELD["currentUse"].search(t) or [None, ""])[1], "units": _num(FIELD["numberOfBuildingUnits"].search(t)),
                           "dwellings": _num(FIELD["numberOfDwellings"].search(t)), "area": float(a.group(1)) if a else None,
                           "foot": _rings(t), "parts": []}
    for t in _features("A.ES.SDGC.BU.08900.buildingpart.gml"):
        m = RE_ID.search(t)
        if m and m.group(1) in bld:
            bld[m.group(1)]["parts"].append({"up": _num(FIELD["numberOfFloorsAboveGround"].search(t)),
                                             "down": _num(FIELD["numberOfFloorsBelowGround"].search(t)), "poly": _rings(t)})
    with gzip.open(BUILDINGS, "wt", encoding="utf-8") as f:
        json.dump(bld, f, separators=(",", ":"))
    print("buildings:", len(bld), "->", BUILDINGS, round(BUILDINGS.stat().st_size / 1e6, 1), "MB")


# ---- ICGC LiDAR tiles (Bhavini's lidar_heights.py tile()) -------------------------------------------------------------
def tile(e, n):
    """e, n = km east, km north - 4000 (the grid file name)."""
    import laspy
    out = GRID / ("%03d%03d.npz" % (e, n))
    if out.exists():
        return "have"
    GRID.mkdir(parents=True, exist_ok=True); TMP.mkdir(parents=True, exist_ok=True)
    url, tmp = LIDAR % (e // 10, n // 10, e, n), TMP / ("%03d%03d.laz" % (e, n))
    for _ in range(3):
        try:
            print("downloading", url); get(url, tmp)
            break
        except urllib.error.HTTPError as err:
            if err.code == 404:
                np.savez_compressed(out, none=np.zeros(1))
                return "no tile"
            time.sleep(5)
        except Exception as err:
            print("retry:", err); time.sleep(5)
    else:
        return "failed"
    top, gnd = np.full((1000, 1000), np.nan, "f4"), np.full((1000, 1000), np.nan, "f4")
    with laspy.open(str(tmp)) as r:                    # in pieces: a whole tile would take over 1 GB of memory
        for L in r.chunk_iterator(2000000):
            x, y, z, c = np.asarray(L.x), np.asarray(L.y), np.asarray(L.z), np.asarray(L.classification)
            ix, iy = np.clip((x - e * 1000).astype(int), 0, 999), np.clip((y - (4000 + n) * 1000).astype(int), 0, 999)
            b = c == 6
            np.fmax.at(top, (ix[b], iy[b]), z[b].astype("f4"))
            g = c == 2
            np.fmin.at(gnd, (ix[g], iy[g]), z[g].astype("f4"))
    np.savez_compressed(out, top=top, gnd=gnd)
    tmp.unlink()
    return "ok"


def lidar(ref):
    b = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))[ref]
    a = np.array([p for poly in b["foot"] for p in poly[0]])
    for e in range(int((a[:, 0].min() - 30) // 1000), int((a[:, 0].max() + 30) // 1000) + 1):
        for n in range(int((a[:, 1].min() - 30) // 1000), int((a[:, 1].max() + 30) // 1000) + 1):
            print("LiDAR tile", "%03d%03d" % (e, n - 4000), tile(e, n - 4000))


# ---- Catastro facade photo (PRIVATE USE ONLY) -------------------------------------------------------------------------
def photo(ref):
    out = PHOTOS / f"{ref}.jpg"
    if out.exists():
        return print("have", out)
    get(PHOTO_URL % ref, out)
    if out.read_bytes()[:2] != b"\xff\xd8":
        out.unlink()
        raise SystemExit("the Catastro service sent no photo for " + ref)
    json.dump({"ref": ref, "accessed": datetime.date.today().isoformat(), "source": "Dirección General del Catastro, "
               "OVCFotoFachada (Sede Electrónica del Catastro): private use only"},
              open(out.with_suffix(".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("photo ->", out, "(private use only)")


# ---- LiDAR points around one building (A15: to measure floor heights from what stands out of the facade) -------------
POINTS = INPUT / "lidar/points"


def points(ref, margin=15.0):
    """Every LiDAR point within `margin` m of the building's Catastro footprint (x, y, z, class), saved as
    3_facade/input/lidar/points/<ref>.npz. The grids keep only the roof's top and the ground per square metre, which
    cannot show a balcony slab or a canopy in front of the facade; these points can. The tile is downloaded again from
    the ICGC (CC BY 4.0) into lidar/tmp and deleted after use."""
    import laspy
    out = POINTS / f"{ref}.npz"
    if out.exists():
        return print("have", out)
    b = json.load(gzip.open(BUILDINGS, "rt", encoding="utf-8"))[ref]
    a = np.array([p for poly in b["foot"] for p in poly[0]])
    x0, y0, x1, y1 = a[:, 0].min() - margin, a[:, 1].min() - margin, a[:, 0].max() + margin, a[:, 1].max() + margin
    keep = []
    TMP.mkdir(parents=True, exist_ok=True); POINTS.mkdir(parents=True, exist_ok=True)
    for e in range(int(x0 // 1000), int(x1 // 1000) + 1):
        for n in range(int(y0 // 1000) - 4000, int(y1 // 1000) - 4000 + 1):
            tmp = TMP / ("%03d%03d.laz" % (e, n))
            if not tmp.exists():
                print("downloading", LIDAR % (e // 10, n // 10, e, n)); get(LIDAR % (e // 10, n // 10, e, n), tmp)
            with laspy.open(str(tmp)) as r:
                for L in r.chunk_iterator(2000000):
                    x, y = np.asarray(L.x), np.asarray(L.y)
                    m = (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
                    if m.any():
                        keep.append(np.c_[x[m], y[m], np.asarray(L.z)[m], np.asarray(L.classification)[m]])
    pts = np.vstack(keep) if keep else np.zeros((0, 4))
    np.savez_compressed(out, xyzc=pts.astype("f8"))
    print("points ->", out, len(pts), "points")


def tidy_tmp():
    """delete the downloaded tiles once every building's points are taken"""
    for p in TMP.glob("*.laz"):
        p.unlink()


# ---- Catastro address (public part of the Catastro record: street and number per unit, no owners) --------------------
ADDRESS_URL = ("https://ovc.catastro.meh.es/OVCServWeb/OVCWcfCallejero/COVCCallejero.svc/json/Consulta_DNPRC?RefCat=%s")


def address(ref):
    """The building's street addresses from the Catastro (A13): needed for a building in the app's 3D city that has no
    empty premises, so no address in the app. Saved with every unit's address; the one with the most units comes first
    (a corner building has two, e.g. Av. Diagonal 415 and C/ Paris 213)."""
    out = INPUT / "catastro/address" / f"{ref}.json"
    if out.exists():
        return print("have", out)
    raw = INPUT / "catastro/address" / f"{ref}_raw.json"
    get(ADDRESS_URL % ref, raw)
    res = json.load(open(raw, encoding="utf-8"))["consulta_dnprcResult"]
    units = (res.get("lrcdnp") or {}).get("rcdnp") or ([res["bico"]["bi"]] if "bico" in res else [])
    count = {}
    for u in units:
        d = u["dt"]["locs"]["lous"]["lourb"]["dir"]
        a = ("%s %s %s" % (d.get("tv", "").title(), d.get("nv", "").title(), d.get("pnp", ""))).strip()
        count[a] = count.get(a, 0) + 1
    if not count:
        raise SystemExit("the Catastro sent no address for " + ref)
    json.dump({"ref": ref, "accessed": datetime.date.today().isoformat(),
               "source": "Dirección General del Catastro, Consulta_DNPRC (Sede Electrónica del Catastro)",
               "addresses": [{"address": a, "units": n} for a, n in sorted(count.items(), key=lambda kv: -kv[1])]},
              open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("address ->", out, sorted(count.items(), key=lambda kv: -kv[1]))


def fetch(ref):
    buildings(); photo(ref); address(ref); lidar(ref)


if __name__ == "__main__":
    import sys
    fetch(sys.argv[1] if len(sys.argv) > 1 else "9331705DF2893A")
