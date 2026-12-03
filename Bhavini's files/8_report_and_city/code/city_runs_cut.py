"""Nomad - homes in the empty shops that SHARE their ground floor, from their estimated shape (user, 2 Dec 2026: "yes, run it
that way": a separate number, labelled estimated, never mixed with the counted one).

Why: the city run (city_runs.py, 6 Nov) only ran shops alone on their ground floor (1,694): for the others the Catastro
footprint is the whole floor, not the shop. On 11 Nov each of those shops got an ESTIMATED shape (2_building/code/shop_data.py
step 2 -> app/data/cut_shells.json: rule A = cut to its own Catastro unit's area, rule B = the street front split between
the census doors; from the CAT file + INSPIRE, so shareable). Since 3 Dec also rule D (no shop unit on a ground-floor
code: shop-use units on other floor codes, or the street front at the door, 11,6 m deep), labelled "D". This run puts those shapes through the same engine with the
same settings as the city run (plan3.iterations, mix 2 x 1-bed + 1 x 2-bed, 3 m clear height, the daylight model's lit depth
where there is one), so the two numbers compare. Hall and stair: the Catastro's when known, else rule C (app/data/cores.json),
as the app does. Only premises in a zone that admits housing or whose plan decides (YES / CHECK).

Out: 8_report_and_city/output/city/homes_cut.csv (written as it goes; re-running continues) and
     app/data/city_homes_cut.json {ref|x|y: [homes, rule]}  (the counted run stays in homes.csv / city_homes.json)
Run: .venv/Scripts/python 8_report_and_city/code/city_runs_cut.py [workers] [limit]     (limit = first N, for a test)
     .venv/Scripts/python 8_report_and_city/code/city_runs_cut.py export
"""
import csv
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "8_report_and_city/code"))
import city_runs as C                                   # noqa: E402  the same engine call (_shop) and settings

OUT = ROOT / "8_report_and_city/output/city"
CSV = OUT / "homes_cut.csv"
HEIGHT = 3.0                                            # as the counted city run (user, 6 Nov: no LiDAR heights for the city)


def jobs():
    P = json.load(open(ROOT / "app/data/premises.json", encoding="utf-8"))
    ci = P["cols"].index
    ok, lit, nm = set(), {}, set()
    for r in P["rows"]:
        key = "%s|%s|%s" % ((r[ci("ref")] or "")[:14], r[ci("x")], r[ci("y")])
        if r[ci("housing")] in ("YES", "CHECK"):
            ok.add(key)
        if r[ci("ans")] == "not modelled" or r[ci("homes")] is None:   # handover 3 Dec: every premises with no real reading
            nm.add(key)
        if r[ci("lit")] is not None:
            lit[(r[ci("ref")] or "")[:14]] = r[ci("lit")]
    seen = set()
    for k, v in json.load(open(ROOT / "app/data/daylight.json", encoding="utf-8"))["shops"].items():   # the daylight model, as city_runs
        lit[k[:14]] = max(lit.get(k[:14]) if k[:14] in seen else 0, max(q[2] for q in v)); seen.add(k[:14])
    cut = json.load(open(ROOT / "app/data/cut_shells.json", encoding="utf-8"))
    cores = json.load(open(ROOT / "app/data/cores.json", encoding="utf-8"))
    out = []
    for key, s in sorted(cut.items()):
        if key not in ok:
            continue
        ref = key.split("|")[0]
        ex = s.get("existing") or [c["pts"] for c in cores.get(ref, [])]
        shell = {"outline": s["outline"], "facade": s["facade"], "street": s["street"], "height": HEIGHT, "existing": ex}
        out.append((key, shell, lit.get(ref), s["rule"]))
    # rule A where the building's outline already fits its one shop unit (shop_data.py step 2 -> fits_unit.json): no cut was
    # needed, the footprint itself is the estimated shape; only shops the real runs left without a reading (user, 3 Dec: "run the 86
    # through the engine"; handover 3 Dec: also "keep it a shop" / "not liveable" premises with no real reading)
    fp = ROOT / "2_building/output/real_shops/fits_unit.json"
    S = json.load(open(ROOT / "2_building/output/real_shops/shells.json", encoding="utf-8")) if fp.exists() else {}
    for key, rule in sorted((json.load(open(fp, encoding="utf-8")) if fp.exists() else {}).items()):
        ref = key.split("|")[0]
        s = S.get(ref)
        if key not in nm or key not in ok or key in cut or not s or not s.get("street"):   # only shops with no other answer
            continue
        ex = s.get("existing") or [c["pts"] for c in cores.get(ref, [])]
        shell = {"outline": s["outline"], "facade": s["facade"], "street": s["street"], "height": HEIGHT, "existing": ex}
        out.append((key, shell, lit.get(ref), rule))
    return out


def _run(job):
    key, shell, lit, rule = job
    row = C._shop((key, shell, lit))
    row.update(key=key, ref=key.split("|")[0], rule=rule)
    return row


def main(workers=4, limit=None):
    OUT.mkdir(parents=True, exist_ok=True)
    todo = jobs()
    done = set()
    if CSV.exists():
        done = {r["key"] for r in csv.DictReader(open(CSV, encoding="utf-8"))}
    todo = [j for j in todo if j[0] not in done][:limit]
    print("to run: %d shops with an estimated shape (%d done before)" % (len(todo), len(done)), flush=True)
    new = not CSV.exists()
    with open(CSV, "a", newline="", encoding="utf-8") as f, Pool(workers) as pool:
        w = csv.DictWriter(f, fieldnames=["key", "ref", "rule", "kind", "homes", "layout", "levels", "lit", "s"])
        if new:
            w.writeheader()
        n = 0
        for row in pool.imap_unordered(_run, todo, chunksize=4):
            w.writerow(row); f.flush(); n += 1
            if n % 100 == 0:
                print("shops", n, flush=True)
    export()


def export():
    rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
    out = {r["key"]: [int(r["homes"]), r["rule"]] for r in rows if not r["layout"].startswith("error")}
    json.dump(out, open(ROOT / "app/data/city_homes_cut.json", "w", encoding="utf-8"), separators=(",", ":"))
    homes = sum(v[0] for v in out.values())
    print("estimated shapes: %d shops run, %d with homes, %d homes; errors %d -> app/data/city_homes_cut.json"
          % (len(out), sum(v[0] > 0 for v in out.values()), homes, sum(r["layout"].startswith("error") for r in rows)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "export":
        export()
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 4, int(sys.argv[2]) if len(sys.argv) > 2 else None)
