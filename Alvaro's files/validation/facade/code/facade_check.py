"""NOMAD validation - the facade method (Alvaro's files/3_facade).

Two checks, numbers only (no Catastro photo or drawing leaves this PC):
  score    the drawing against a person's reference answer (Font de Canyelles 78, 1282436DF3818C), version by version,
           from the Alvaro Nomad Notebook (lab_book/experiments.json). Shows how the method improved and which
           changes were rejected because the score dropped.
  heights  the facade height of every building read so far: NOMAD's measured floors vs the ICGC LiDAR facade top,
           against the 3D city's estimate (5 m ground floor + 3 m per upper floor). Only buildings whose two scales
           agree (Catastro width and LiDAR height within 3 %).

Run from the repo root (GPU environment, which has numpy and matplotlib):
  .venv-gpu/Scripts/python "Alvaro's files/validation/facade/code/facade_check.py"            # metrics + figures
Out: validation/facade/data/facade_metrics.json, validation/facade/figures/*.png
In (local, read only): 3_facade/output/<ref>/facade.json and openings.json, 3_facade/output/score.json
"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parents[1]                     # validation/facade
ALVARO = HERE.parents[1]                                        # Alvaro's files
OUT = ALVARO / "3_facade" / "output"
DATA, FIG = HERE / "data", HERE / "figures"

# The score of Font de Canyelles 78 at each notebook entry (lab_book/experiments.json, quoted there).
# kept = the version stayed in the method; False = tried, the score dropped, the change was rejected.
HISTORY = [
    ("A02", "2026-11-12", 2, 11, True, "first drawing (A04: 'was 2')"),
    ("A04", "2026-11-12", 3, 11, True, "roofline on the parapet, sloping street"),
    ("A05", "2026-11-12", 11, 11, True, "width, axis, grid behind the trees"),
    ("A06", "2026-11-12", 11, 12, True, "a 12th check added: width within 0,5 m"),
    ("A13", "2026-11-18", 2, 12, False, "a side rule (rejected)"),
    ("A13", "2026-11-18", 11, 12, True, "kept version"),
    ("A16", "2026-11-22", 2, 12, False, "comparing every balcony (rejected)"),
    ("A16", "2026-11-22", 11, 12, True, "kept version"),
    ("A21", "2026-11-22", 10, 12, False, "'any colour not wall' (rejected)"),
    ("A21", "2026-11-22", 11, 12, True, "kept version"),
    ("A28", "2026-11-29", 11, 12, True, "level photos; latest check"),
]


def heights():
    rows = []
    for d in sorted(p for p in OUT.iterdir() if (p / "facade.json").exists() and (p / "openings.json").exists()):
        f = json.load(open(d / "facade.json", encoding="utf-8"))
        o = json.load(open(d / "openings.json", encoding="utf-8"))
        m = o.get("measured") or o
        lines = m.get("floor_lines_m") or []
        if not f.get("scales_agree") or len(lines) < 3 or not f.get("height_m"):
            continue
        upper = float(np.median(np.diff(lines[1:]))) if len(lines) > 2 else 3.0
        nomad = lines[-1] + upper                                  # where the top floor ends (ground + floors as measured)
        floors = int(f.get("floors") or len(lines))
        city = 5.0 + 3.0 * (floors - 1)                            # the 3D city's estimate
        lidar = float(f["height_m"])
        rows.append({"ref": d.name, "floors": floors, "lidar_m": round(lidar, 2), "nomad_m": round(nomad, 2),
                     "city_m": round(city, 2), "nomad_err_m": round(nomad - lidar, 2), "city_err_m": round(city - lidar, 2)})
    return rows


def metrics():
    h = heights()
    sc = json.load(open(OUT / "score.json", encoding="utf-8")) if (OUT / "score.json").exists() else []
    mae = lambda k: round(float(np.mean([abs(r[k]) for r in h])), 2) if h else None
    out = {"score_now": [{k: s[k] for k in ("ref", "right", "of")} | {"checks": s["checks"]} for s in sc],
           "score_history": [dict(zip(("entry", "date", "right", "of", "kept", "what"), x)) for x in HISTORY],
           "heights": h, "heights_n": len(h),
           "mae_nomad_m": mae("nomad_err_m"), "mae_city_m": mae("city_err_m"),
           "note": "LiDAR is the top of the facade (cornice or parapet included), so NOMAD's top floor is expected a little below it."}
    DATA.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(DATA / "facade_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def figures(m):
    FIG.mkdir(parents=True, exist_ok=True)
    # 1. improvement: score at each notebook entry
    fig, ax = plt.subplots(figsize=(9, 4))
    kept = [(i, r) for i, r in enumerate(m["score_history"]) if r["kept"]]
    ax.plot([i for i, _ in kept], [100 * r["right"] / r["of"] for _, r in kept], "o-", color="#2b6cb0", label="kept version")
    for i, r in enumerate(m["score_history"]):
        if not r["kept"]:
            ax.plot(i, 100 * r["right"] / r["of"], "x", color="#c53030", ms=10, mew=2)
    ax.plot([], [], "x", color="#c53030", label="tried and rejected (score dropped)")
    ax.set_xticks(range(len(m["score_history"])), [r["entry"] for r in m["score_history"]])
    ax.set_ylim(0, 105); ax.set_ylabel("checks right (%)"); ax.grid(alpha=.3)
    ax.set_title("Facade drawing vs a person's reference answer (Font de Canyelles 78), notebook entry by entry")
    ax.legend(loc="lower right"); fig.tight_layout(); fig.savefig(FIG / "01_score_history.png", dpi=130); plt.close(fig)
    # 2. heights: estimate vs LiDAR
    h = m["heights"]
    if h:
        fig, ax = plt.subplots(figsize=(5.5, 5.5))
        lid = [r["lidar_m"] for r in h]
        ax.scatter(lid, [r["nomad_m"] for r in h], label=f"NOMAD (floors measured), MAE {m['mae_nomad_m']} m", color="#2b6cb0")
        ax.scatter(lid, [r["city_m"] for r in h], label=f"3D city (5 m + 3 m), MAE {m['mae_city_m']} m", color="#dd6b20", marker="s")
        lo, hi = min(lid) - 2, max(lid) + 2
        ax.plot([lo, hi], [lo, hi], "--", color="grey", label="perfect")
        ax.set_xlabel("LiDAR facade top (m)"); ax.set_ylabel("estimated height (m)")
        ax.set_title(f"Facade height, {len(h)} buildings"); ax.legend(fontsize=8); ax.grid(alpha=.3)
        fig.tight_layout(); fig.savefig(FIG / "02_heights_vs_lidar.png", dpi=130); plt.close(fig)
    # 3. today's checks
    if m["score_now"]:
        c = m["score_now"][0]["checks"]
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.barh(range(len(c)), [1] * len(c), color=["#38a169" if x[3] else "#c53030" for x in c])
        ax.set_yticks(range(len(c)), [x[0] for x in c], fontsize=8); ax.invert_yaxis(); ax.set_xticks([])
        ax.set_title(f"Today: {m['score_now'][0]['right']} of {m['score_now'][0]['of']} checks right (green) on Font de Canyelles 78")
        fig.tight_layout(); fig.savefig(FIG / "03_checks_today.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    m = metrics(); figures(m)
    print(f"score history: {len(m['score_history'])} versions; heights: {m['heights_n']} buildings, "
          f"MAE NOMAD {m['mae_nomad_m']} m vs 3D city {m['mae_city_m']} m")
