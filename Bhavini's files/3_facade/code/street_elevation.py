"""NOMAD - street elevation of one block, drawn from the City in 3D model (17 Nov 2026 data, 22 Nov 2026 script).

What it draws: the buildings of one Catastro block along one street, seen from that street, exactly as the app's
City in 3D raises them:
  - every INSPIRE building part with floors, height = 5 m ground floor + 3 m per upper floor (the 3D model's rule,
    app/index.html; the Catastro gives floors, not metres);
  - parts on the street line are drawn solid, parts set back behind them lighter (you see them only where taller);
  - approved facades (app/data/facades.json) put their openings on their building, as the 3D does.

Run:   .venv/Scripts/python 3_facade/code/street_elevation.py <ref>      (default 9331705DF2893A, Av. Diagonal 413)
Out:   3_facade/output/street/<block>_street_elevation_PRIVATE.png  (+ .json with the numbers)
       PRIVATE because approved facades come from Catastro facade photos (private use only).
Sources: Catastro INSPIRE buildings and addresses (cite "Dirección General del Catastro"); facades: NOMAD's reading.
"""
import gzip
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from shapely.geometry import LineString, Point, Polygon

ROOT = Path(__file__).resolve().parents[2]
REF = sys.argv[1] if len(sys.argv) > 1 else "9331705DF2893A"
OUT = ROOT / "3_facade/output/street"
ON_STREET = 1.5          # m: a part this close to the street line stands on the street front
GROUND_M, UPPER_M = 4.5, 3.0  # the City in 3D floor rule (user, 30 Nov 2026), same as facade.py
PAPER, INK = "#FFFFFF", "#111211"
FRONT, BACK = "#E4E4DF", "#C9CBC6"
COL = {"window": "#2C5D8F", "balcony door": "#6E9BC6", "door": "#C98A2B", "shopfront": "#3F8F5A", "balcony": "#C4473A"}


def height(up):
    return GROUND_M + UPPER_M * (up - 1)          # the City in 3D rule (4,5 m + 3 m since 30 Nov 2026)


def street_line(ref, B, E, F):
    """The street line through the building's front, as [left, right] seen from the street (unit vector u to the right)."""
    V = ROOT / "private/google_streetview_PRIVATE" / ref / "views.json"
    if ref in F:                                             # an approved facade knows its ends, left to right
        L, R = F[ref]["lr"]
    elif V.exists():                                         # the street front checked on Street View (2 Dec 2026)
        L, R = json.load(open(V, encoding="utf-8"))["facade"]
    else:                                                    # else: the footprint side nearest the building's entrance
        ring = max((p[0] for p in B[ref]["foot"]), key=lambda r: Polygon(r).area)
        ex, ey = E[ref][0][:2]
        L, R = min(zip(ring, ring[1:]), key=lambda e: LineString(e).distance(Point(ex, ey)))
    # LEFT TO RIGHT AS SEEN FROM THE STREET (fix 3 Dec 2026, Diagonal 381 came out mirrored): the viewer stands on the
    # side away from the building and faces it; their right hand points along r = (-n_y, n_x), n = away from the building.
    c = Polygon(max((p[0] for p in B[ref]["foot"]), key=lambda r: Polygon(r).area)).centroid
    n = math.dist(L, R); ux, uy = (R[0] - L[0]) / n, (R[1] - L[1]) / n
    nx, ny = -uy, ux
    if (c.x - (L[0] + R[0]) / 2) * nx + (c.y - (L[1] + R[1]) / 2) * ny > 0:
        nx, ny = -nx, -ny
    if L[0] * -ny + L[1] * nx > R[0] * -ny + R[1] * nx:
        L, R = R, L
    return L, ((R[0] - L[0]) / n, (R[1] - L[1]) / n)


def compute(REF, B, E, F):
    """The block front of REF from the City in 3D data (no drawing): rows left to right with ends, floors, profile."""
    L, u = street_line(REF, B, E, F)
    far = LineString([(L[0] - 500 * u[0], L[1] - 500 * u[1]), (L[0] + 500 * u[0], L[1] + 500 * u[1])])
    t = lambda x, y: (x - L[0]) * u[0] + (y - L[1]) * u[1]          # metres along the street, left to right
    block = REF[:5]                                           # Catastro: 5 digits block (manzana), 2 digits parcel

    rows = []
    for ref in sorted(k for k in B if k[:5] == block):
        foot = [Polygon(p[0]) for p in B[ref]["foot"] if len(p[0]) >= 3]
        if min(g.distance(far) for g in foot) > ON_STREET:
            continue                                                 # this building faces another street
        num = next((str(e[2]) for e in E.get(ref, []) if far.distance(Point(e[0], e[1])) < 3), "")
        parts = []
        for p in B[ref]["parts"]:
            if not p["up"]:
                continue
            for poly in p["poly"]:
                g = Polygon(poly[0])
                front = g.distance(far) <= ON_STREET
                # a part on the street shows only the width it has ON the street line (deep parts run back at an angle)
                seen = g.intersection(far.buffer(ON_STREET)) if front else g
                if seen.is_empty:
                    continue
                xy = [c for gg in getattr(seen, "geoms", [seen]) for c in gg.exterior.coords]
                ts = [t(x, y) for x, y in xy]
                parts.append({"t0": min(ts), "t1": max(ts), "h": height(p["up"]), "up": p["up"],
                              "back": round(g.distance(far), 1), "front": front})
        fr = [q for q in parts if q["front"]] or parts
        r0, r1 = min(q["t0"] for q in fr), max(q["t1"] for q in fr)
        # PROFILE (user, 3 Dec, 379: "the height and the width from the 3D model are absolutely right"): the City in 3D
        # silhouette of the front seen from the street = at each point the tallest part standing on the street line there.
        cuts = sorted({round(v, 2) for q in fr for v in (q["t0"], q["t1"])})
        prof = []
        for a, c in zip(cuts, cuts[1:]):
            m = (a + c) / 2
            up = max([q["up"] for q in fr if q["t0"] <= m <= q["t1"]] or [0])
            if prof and prof[-1][2] == up:
                prof[-1][1] = round(c - r0, 2)
            else:
                prof.append([round(a - r0, 2), round(c - r0, 2), up])
        prof = [x for x in prof if x[1] - x[0] > 0.3 or x[2]] or prof
        rows.append({"ref": ref, "number": num, "use": B[ref]["use"], "t0": r0, "t1": r1,
                     "front_floors": max(q["up"] for q in fr), "profile": prof, "parts": parts})
    rows.sort(key=lambda r: r["t0"])
    for r in rows:                                                   # the front's two ends in UTM, left then right (for facade_library)
        r["lr"] = [[round(L[0] + u[0] * r[k], 2), round(L[1] + u[1] * r[k], 2)] for k in ("t0", "t1")]
    return rows, L, u, block, t


def main():
    B = json.load(gzip.open(ROOT / "0_shared_input/catastro/buildings.json.gz", "rt", encoding="utf-8"))
    E = json.load(open(ROOT / "0_shared_input/catastro/entrances.json", encoding="utf-8"))
    F = json.load(open(ROOT / "app/data/facades.json", encoding="utf-8"))
    rows, L, u, block, t = compute(REF, B, E, F)
    t_min, t_max = min(r["t0"] for r in rows), max(r["t1"] for r in rows)
    H = max(q["h"] for r in rows for q in r["parts"])

    fig, ax = plt.subplots(figsize=(14, 6), dpi=170)
    fig.patch.set_facecolor(PAPER); ax.set_facecolor(PAPER)
    plt.rcParams["font.family"] = "Arial"
    # set-back parts first (lighter), then the street-front parts over them
    for r in rows:
        for q in sorted(r["parts"], key=lambda q: -q["back"]):
            if not q["front"]:
                ax.add_patch(Rectangle((q["t0"], 0), q["t1"] - q["t0"], q["h"], fc=BACK, ec="#8A8A85", lw=0.5))
    for r in rows:
        for q in r["parts"]:
            if q["front"]:
                ax.add_patch(Rectangle((q["t0"], 0), q["t1"] - q["t0"], q["h"], fc=FRONT, ec=INK, lw=1.0))
        for k in range(1, r["front_floors"]):                       # floor lines of the model (4,5 m + 3 m)
            ax.plot([r["t0"], r["t1"]], [GROUND_M + UPPER_M * (k - 1)] * 2, color="#A5A5A0", lw=0.35)
        mid = (r["t0"] + r["t1"]) / 2
        rd = ROOT / "3_facade/library/reads" / f"{r['ref']}.json"
        if rd.exists() and json.load(open(rd, encoding="utf-8")).get("merged_into"):    # one building with its neighbour (user)
            ax.text(mid, H + 1.2, "same building as the left parcel", ha="center", fontsize=6, color="#C4473A")
        ax.text(mid, -1.6, f"Diagonal {r['number']}" if r["number"] else r["ref"], ha="center", fontsize=8, weight="bold")
        ax.text(mid, -3.0, f"{r['front_floors']} floors · {r['t1'] - r['t0']:.1f} m", ha="center", fontsize=6.5, color="#555")
        ax.text(mid, -4.2, r["use"].split("_", 2)[-1], ha="center", fontsize=6, color="#777")
        f = F.get(r["ref"])
        if f:                                                        # the approved facade's openings, as in the 3D
            off = t(*f["lr"][0])
            # its measured height (LiDAR) next to the model's 4,5 m + 3 m estimate: the openings belong to the measured one
            if abs(f["h"] - height(r["front_floors"])) > 0.5:          # only when the facade's height is not the model's
                ax.add_patch(Rectangle((r["t0"], 0), r["t1"] - r["t0"], f["h"], fc="none", ec="#3F8F5A", lw=1.0, ls=(0, (4, 2))))
                ax.text(r["t1"] - 0.3, f["h"] - 1.0, f"facade {f['h']:.1f} m", ha="right", fontsize=6, color="#3F8F5A")
            for fl, kind, a, b, sill, head, inf in f["ops"]:
                if kind == "balcony":
                    ax.add_patch(Rectangle((off + a, sill), b - a, head - sill if head > sill else 1.0, fc="none", ec=COL[kind], lw=0.8, hatch="||||",
                                           alpha=0.5 if inf else 1))
                else:
                    ax.add_patch(Rectangle((off + a, sill), b - a, head - sill, fc=COL.get(kind, COL["window"]), ec=INK, lw=0.3,
                                           alpha=0.45 if inf else 0.9))
            ax.text(mid, max(H, f["h"]) + 1.2, "facade read from photo (approved)", ha="center", fontsize=6, color="#3F8F5A")
        dj = ROOT / "3_facade/library/drafts" / r["ref"] / "draft.json"
        if not f and dj.exists():                                    # a DRAFT from the facade library (not approved): dashed
            dr = json.load(open(dj, encoding="utf-8"))
            if dr.get("height_from", "model").startswith("photo"):            # height corrected from the photo (user): show it next to the model's
                ax.add_patch(Rectangle((r["t0"], 0), dr.get("facade_m", r["t1"] - r["t0"]), dr["height_m"], fc="none", ec="#C4473A", lw=1.0, ls=(0, (4, 2)), zorder=5))
                ax.text(r["t0"] + dr.get("facade_m", r["t1"] - r["t0"]) - 0.3, dr["height_m"] - 1.0, f"photo {dr['height_m']:.1f} m", ha="right", fontsize=6, color="#C4473A")
                H = max(H, dr["height_m"])
            mf = None if "ops" in dr else next((f for f in dr["faces"] if f["name"] == "main front"), dr["faces"][0])
            for o in (dr["ops"] if mf is None else mf["ops"]):   # corner draft: its main face, placed where it starts on this street
                k = o["kind"]
                ax.add_patch(Rectangle((r["t0"] + (mf or {}).get("off_m", 0) + o["x0"], o["z0"]), o["x1"] - o["x0"], o["z1"] - o["z0"], fill=False,
                                       ec=COL.get(k, "#8A3FA0" if k == "gallery" else COL["window"]), lw=0.6,
                                       ls=(0, (2, 1.5)) if o["inferred"] else "-", alpha=0.9, zorder=5))
            ax.text(mid, H + 1.2, "DRAFT (not approved)", ha="center", fontsize=6, color="#C4473A")
    ax.plot([t_min - 3, t_max + 3], [0, 0], color=INK, lw=1.6)            # the pavement
    ax.annotate("", (t_min, -5.6), (t_max, -5.6), arrowprops=dict(arrowstyle="<->", lw=0.7))
    ax.text((t_min + t_max) / 2, -6.7, f"{t_max - t_min:.1f} m of block front", ha="center", fontsize=7)
    for z in range(0, int(H) + 1, 5):
        ax.text(t_max + 1.5, z, f"+{z} m", fontsize=6, va="center", color="#777")
    ax.set_xlim(t_min - 4, t_max + 6); ax.set_ylim(-10.5, max([H] + [F[r["ref"]]["h"] for r in rows if r["ref"] in F]) + 3); ax.set_aspect("equal"); ax.axis("off")
    me = next(r for r in rows if r["ref"] == REF)
    ax.set_title(f"Street elevation · block {block}, the street side of Diagonal {me['number']} · from the City in 3D model",
                 fontsize=10, loc="left")
    ax.text(t_min - 4, -9.5, "Heights as in the City in 3D: 4,5 m ground floor + 3 m per upper floor (Catastro floors; an estimate, not measured). "
             "Dark outline = on the street line; light grey = set back behind. Source: Dirección General del Catastro (INSPIRE buildings, "
             "addresses). Openings: NOMAD's approved facade reading (private use only).", fontsize=6, color="#555", va="top")
    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / f"{block}_street_elevation_PRIVATE.png"
    fig.savefig(png, facecolor=PAPER, bbox_inches="tight"); plt.close(fig)
    json.dump({"block": block, "street_from": REF, "buildings": [{k: v for k, v in r.items() if k != "parts"} for r in rows]},
              open(OUT / f"{block}_street_elevation.json", "w", encoding="utf-8"), indent=1)
    for r in rows:
        print(f"{r['number'] or r['ref']:>6}  {r['front_floors']} floors  {r['t1'] - r['t0']:5.1f} m  {r['use']}")
    print("->", png)


if __name__ == "__main__":
    main()
