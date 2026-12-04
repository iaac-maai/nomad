"""NOMAD facade library - symmetry + alignment pass on drafts not yet reviewed (user, 3 Dec 2026, Diagonal 417):
"alignments are very important whether balconies, windows, doors or shop fronts"; "the door also needs to maintain
symmetry: equal distances from the edges of both the buildings"; "only check the ones yet to be reviewed".

Rules (small snaps only; a big difference is a real feature of the facade and is left as read):
  1 an opening on an upper floor whose centre is within SNAP of a column goes onto the column (width kept)
  2 a side balcony on one column gets the one width of the typical balconies of that column ("all balconies one width")
  3 symmetric fronts (reading's symmetry PASSED): ground openings mirror in pairs from the outside in, equal distance
    from each building edge and equal width when they are the same kind; a door within DOOR_SNAP of a column sits on it
  4 symmetric fronts: long balconies / balustrades get equal margins at both ends
Approved drawings are never touched. Each changed reading gets a "corrections" entry and a backup.
Run (.venv): python 3_facade/code/align_pass.py [report|apply] [refs file]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIB = ROOT / "3_facade/library"
SNAP, DOOR_SNAP, MIRROR = 0.35, 0.5, 0.8          # m


def r2(x):
    return round(x, 2)


def near_col(c, cols, tol):
    k = min(cols, key=lambda q: abs(q - c)) if cols else None
    return k if k is not None and abs(k - c) <= tol else None


def tab(b, D):
    d = (D.get(b["ref"]) or {}).get("d")
    if d == "approve":
        return "approved"
    if d in ("correct", "reject"):
        return "working"
    if d in ("corrected", "review"):
        return "review"
    return "approved" if b.get("approved") else "review"


def align(R):
    log = []
    cols = R.get("columns") or []
    L0, R0 = R["edges_m"]
    sym = "PASS" in str(R.get("symmetry", "")).upper()
    bw = {}                                                # the typical balcony width per column
    for t in R.get("typical", []):
        if t.get("bw"):
            for c in t["cols"]:
                bw.setdefault(c, t["bw"])
    # 1 + 2: upper-floor extras
    for e in R.get("extra", []):
        k, f, x0, x1 = e[0], e[1], e[2], e[3]
        c = (x0 + x1) / 2
        col = near_col(c, cols, SNAP if k != "b" else 0.6)
        if col is None:
            continue
        if k == "b":
            spacing = min([abs(a - b) for a in cols for b in cols if a != b] or [99])
            if x1 - x0 >= spacing:                         # spans several columns: a long balcony, not a column one
                continue
            w = bw.get(col, x1 - x0)
        else:
            w = x1 - x0
        n0, n1 = r2(col - w / 2), r2(col + w / 2)
        if abs(n0 - x0) > 0.04 or abs(n1 - x1) > 0.04:
            log.append("floor %d %s %.2f-%.2f -> %.2f-%.2f (column %.2f%s)" % (f, k, x0, x1, n0, n1, col, ", one balcony width" if k == "b" else ""))
            e[2], e[3] = n0, n1
    if not sym:
        return log
    # 3: ground mirrors, from the outside in
    g = sorted(R.get("ground", []), key=lambda q: q[1])
    for i in range(len(g) // 2):
        a, b = g[i], g[-1 - i]
        if a[0] == "d":
            col = near_col((a[1] + a[2]) / 2, cols, DOOR_SNAP)
            if col is not None:
                w = a[2] - a[1]
                if abs(col - (a[1] + a[2]) / 2) > 0.04:
                    log.append("ground door %.2f-%.2f -> on column %.2f" % (a[1], a[2], col))
                a[1], a[2] = r2(col - w / 2), r2(col + w / 2)
        ml, mr = a[1] - L0, R0 - b[2]
        if abs(ml - mr) > 0.04 and abs(ml - mr) <= MIRROR:
            anchored = a[0] == "d" and near_col((a[1] + a[2]) / 2, cols, 0.05) is not None
            m = ml if anchored else (ml + mr) / 2
            new_a0, new_b1 = r2(L0 + m), r2(R0 - m)
            if a[0] == b[0] and not anchored and abs((a[2] - a[1]) - (b[2] - b[1])) <= MIRROR:
                w = ((a[2] - a[1]) + (b[2] - b[1])) / 2
                log.append("ground %s %.2f-%.2f and %s %.2f-%.2f -> mirrored, %.2f m from each edge, %.2f m wide" % (a[0], a[1], a[2], b[0], b[1], b[2], m, w))
                a[1], a[2], b[1], b[2] = new_a0, r2(new_a0 + w), r2(new_b1 - w), new_b1
            else:
                log.append("ground outer edges %.2f / %.2f -> %.2f m from each edge" % (a[1], b[2], m))
                a[1], b[2] = new_a0, new_b1
    R["ground"] = g
    # 4: long balconies, equal margins
    for e in R.get("long", []):
        ml, mr = e[1] - L0, R0 - e[2]
        if abs(ml - mr) > 0.04 and abs(ml - mr) <= MIRROR:
            m = (ml + mr) / 2
            log.append("floor %d long balcony %.2f-%.2f -> %.2f m from each edge" % (e[0], e[1], e[2], m))
            e[1], e[2] = r2(L0 + m), r2(R0 - m)
    return log


def main(mode="report"):
    B = json.load(open(LIB / "buildings.json", encoding="utf-8"))["buildings"]
    D = json.load(open(LIB / "decisions.json", encoding="utf-8"))
    out = {}
    for b in B:
        if tab(b, D) != "review":
            continue
        p = LIB / "reads" / (b["ref"] + ".json")
        if not p.exists():
            continue
        R = json.load(open(p, encoding="utf-8"))
        if R.get("merged_into"):
            continue
        log = align(R)
        if not log:
            continue
        out[b["ref"]] = log
        if mode == "apply":
            bk = LIB / "reads_backup_align"
            bk.mkdir(exist_ok=True)
            (bk / p.name).write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
            R.setdefault("corrections", []).append({"t": "2026-12-03", "by_user": "rule: symmetry + alignment on every draft (417)",
                                                    "done": "; ".join(log), "before": "3_facade/library/reads_backup_align/" + p.name})
            json.dump(R, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in out.items():
        print(k)
        for x in v:
            print("   ", x)
    print(len(out), "readings", "changed" if mode == "apply" else "would change")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "report")
