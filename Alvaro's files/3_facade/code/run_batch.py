"""NOMAD - run the whole facade method on several buildings of the NOMAD app, one after the other, and collect what each
run says about itself (Alvaro, A07). A building that fails does not stop the others.

Run from the repo root (GPU environment):
  .venv-gpu/Scripts/python "Alvaro's files/3_facade/code/run_batch.py" <name> <ref> [<ref> ...]
Out: Alvaro's files/3_facade/output/runs/<name>.json (per building: address, floors, heights, width, checks, the drawing's counts,
     the error if any) and each building's usual files in 3_facade/output/<ref>/.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MINE = HERE.parents[1]                                       # Alvaro's files/
PY = sys.executable


def run(args):
    r = subprocess.run([PY] + args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [l for l in (r.stdout + r.stderr).splitlines() if "W1112" not in l and "Loading weights" not in l]
    return r.returncode, lines


def one(ref):
    t = time.time()
    out = {"ref": ref}
    code, log = run([str(HERE / "inputs.py"), ref])
    if code:
        return dict(out, error="inputs: " + (log[-1] if log else "?"), seconds=round(time.time() - t))
    code, log = run([str(HERE / "facade.py"), ref, "straighten", "read", "analyse", "draw"])
    out["log"] = [l for l in log if l.startswith(("NOMAD app", "floors", "roofline", "sloping", "!", "edges", "limit",
                                                 "  left", "  right", "building limits", "grid", "height", "no pair"))]
    if code:
        return dict(out, error="facade: " + (log[-1] if log else "?"), seconds=round(time.time() - t))
    d = MINE / "3_facade" / "output" / ref
    f = json.load(open(d / "facade.json", encoding="utf-8"))
    o = json.load(open(d / "openings.json", encoding="utf-8"))
    out.update(address=f["address"], width_m=o["facade_m"], height_m=o["height_m"], floors=len(o["floor_lines_m"]),
               floor_lines_m=o["floor_lines_m"], scales_agree=f.get("scales_agree"), cover=f.get("cover"),
               edges_from=f.get("edges_from"), street=f.get("street"), axis=o.get("axis"), per_floor=o["per_floor"],
               seconds=round(time.time() - t))
    return out


if __name__ == "__main__":
    name, refs = sys.argv[1], sys.argv[2:]
    res = []
    for ref in refs:
        r = one(ref)
        res.append(r)
        print("%s %s: %s (%d s)" % (ref, r.get("address", ""), r.get("error") or "%d floors, %.1f x %.1f m, scales agree %s"
                                    % (r["floors"], r["width_m"], r["height_m"], r["scales_agree"]), r["seconds"]), flush=True)
        json.dump(res, open(MINE / "3_facade" / "output" / "runs" / f"{name}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
