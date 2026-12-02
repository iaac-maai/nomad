"""NOMAD validation - green space access (Alvaro's files/8_report_and_city/green_space_access).

The walking time NOMAD computes along real streets (OpenStreetMap network) is checked against the Ajuntament's own
2019 walking bands (Open Data BCN "proximitat-espais-verds": 5, 10, 15, more than 15 minutes), for the 6,149 empty
premises, on the same 2019 green spaces. Also shown: how the grades A-D moved from version 1 (official data only)
to version 2 (street network + OpenStreetMap green spaces).
  agreement   share of premises in the same band as the Ajuntament; within one band
  confusion   official band (rows) vs NOMAD's band (columns)

Run from the repo root (after green_access.py network):
  .venv-gpu/Scripts/python "Alvaro's files/validation/green_access/code/green_access_check.py"
In (local, read only): green_space_access/output/summary.json, baseline_summary.json
Out: validation/green_access/data/green_access_metrics.json, validation/green_access/figures/*.png
"""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parents[1]
SRC = HERE.parents[1] / "8_report_and_city" / "green_space_access" / "output"
DATA, FIG = HERE / "data", HERE / "figures"
BANDS = ["5", "10", "15", "0"]                                   # "0" = more than 15 minutes
NAMES = ["≤ 5 min", "5–10", "10–15", "> 15"]


def metrics():
    s = json.load(open(SRC / "summary.json", encoding="utf-8"))
    conf = [[s["confusion"].get(f"{a}>{b}", 0) for b in BANDS] for a in BANDS]
    out = {"premises": s["n"], "agree_same_band": round(s["agree_official_same_band"], 3),
           "agree_within_one_band": round(s["agree_within_one_band"], 3),
           "confusion_official_rows_nomad_cols": {"bands": NAMES, "counts": conf},
           "grades_v1": s["old_grades"], "grades_v2": s["grades"], "moves_v1_to_v2": s["moves"],
           "source": "green_space_access/output/summary.json (green_access.py network)"}
    DATA.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(DATA / "green_access_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def figures(m):
    FIG.mkdir(parents=True, exist_ok=True)
    c = np.array(m["confusion_official_rows_nomad_cols"]["counts"], float)
    share = c / c.sum(1, keepdims=True).clip(min=1)
    fig, ax = plt.subplots(figsize=(5.6, 4.8))
    ax.imshow(share, cmap="Blues", vmin=0, vmax=1)
    for i in range(4):
        for j in range(4):
            ax.text(j, i, f"{int(c[i, j])}\n{100 * share[i, j]:.0f} %", ha="center", va="center", fontsize=8,
                    color="white" if share[i, j] > .6 else "black")
    ax.set_xticks(range(4), NAMES); ax.set_yticks(range(4), NAMES)
    ax.set_xlabel("NOMAD (street network)"); ax.set_ylabel("Ajuntament 2019 band")
    ax.set_title(f"Walk to the nearest green space, {int(c.sum())} premises\nsame band {100 * m['agree_same_band']:.0f} %, "
                 f"within one band {100 * m['agree_within_one_band']:.1f} %", fontsize=10)
    fig.tight_layout(); fig.savefig(FIG / "01_confusion_vs_official.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    g = ["A", "B", "C", "D"]; x = np.arange(4)
    ax.bar(x - .2, [m["grades_v1"].get(k, 0) for k in g], .4, label="version 1 (official data only)", color="#a0aec0")
    ax.bar(x + .2, [m["grades_v2"].get(k, 0) for k in g], .4, label="version 2 (street network + OSM)", color="#2b6cb0")
    ax.set_xticks(x, g); ax.set_ylabel("premises"); ax.legend(fontsize=8); ax.grid(axis="y", alpha=.3)
    ax.set_title(f"Grades A–D, {m['premises']} premises" + (f" ({m['grades_v1'].get('?', 0)} had no grade in v1)" if m["grades_v1"].get("?") else ""))
    fig.tight_layout(); fig.savefig(FIG / "02_grades_v1_v2.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    m = metrics(); figures(m)
    print(f"same band {m['agree_same_band']}, within one {m['agree_within_one_band']}; grades v1 {m['grades_v1']} -> v2 {m['grades_v2']}")
