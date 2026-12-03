"""NOMAD - the 3 Dec 2026 handover columns in the TEAM premises.json (the file Alvaro's app reads).

Why a separate script: in the team repo premises.json is built in two steps. app/code/build_site.py (on Bhavini's PC: it
needs the census, zoning and Catastro inputs that are not in git) writes it, then Bars's
"Bars's files/5_daylight/code/apply_vsc_to_funnel.py" rewrites the answers with VSC v2 and appends "daylight", "vsc".
Running build_site.py again would drop Bars's step, and his script refuses to run twice. So this script only:
  - sets "hest" / "erule" from avoid.csv for EVERY premises that has an estimate (before: only "not modelled" ones);
  - appends "nmwhy" as the LAST column (after "daylight", "vsc"): why the premises has no real reading
    (shop_data.py step 2, e.g. "no shop unit on the ground floor in the Catastro"); null where it has a real reading.
No other column, value or the column order changes. Safe to run again (it overwrites its own column).

In:  Bhavini's files/1_find_the_shops/output/avoid/avoid.csv  (same row order as premises.json: both from the zoning CSV)
Out: Bhavini's files/app/data/premises.json (rewritten in place)
Run from the repo root: python "Bhavini's files/app/code/handover_cols.py"
"""
import csv
import json
from pathlib import Path

BH = Path(__file__).resolve().parents[2]
PREM = BH / "app/data/premises.json"
AVOID = BH / "1_find_the_shops/output/avoid/avoid.csv"


def main():
    P = json.load(open(PREM, encoding="utf-8"))
    cols, rows = P["cols"], P["rows"]
    A = list(csv.DictReader(open(AVOID, encoding="utf-8")))
    if len(A) != len(rows):
        raise SystemExit("avoid.csv has %d rows, premises.json %d: rebuild both first" % (len(A), len(rows)))
    ix = {c: i for i, c in enumerate(cols)}
    for k, (r, a) in enumerate(zip(rows, A)):          # same order: check every row is the same premises
        if (r[ix["x"]], r[ix["y"]]) != (round(float(a["X_UTM_ETRS89"])), round(float(a["Y_UTM_ETRS89"]))):
            raise SystemExit("row %d is not the same premises in avoid.csv and premises.json" % k)
    if "nmwhy" not in ix:
        cols.append("nmwhy")
        ix["nmwhy"] = len(cols) - 1
        for r in rows:
            r.append(None)
    n_est = n_why = 0
    for r, a in zip(rows, A):
        r[ix["hest"]] = int(float(a["homes_est"])) if a.get("homes_est") else None
        r[ix["erule"]] = a.get("est_rule") or None
        r[ix["nmwhy"]] = a.get("nmwhy") or None
        n_est += r[ix["hest"]] is not None
        n_why += r[ix["nmwhy"]] is not None
    json.dump(P, open(PREM, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("premises:", len(rows), " with an estimate (hest):", n_est, " with nmwhy:", n_why, " cols:", cols[-4:])


if __name__ == "__main__":
    main()
