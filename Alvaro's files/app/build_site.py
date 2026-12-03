"""The official NOMAD website from Alvaro's folder. Two commands, run from the repo root:

  python "Alvaro's files/app/build_site.py" sync    copy the teammates' pushed files the app reads into Alvaro's folder,
                                                   then apply Alvaro's compile rules to data/premises.json
  python "Alvaro's files/app/build_site.py" site    the folder to publish: Alvaro's files/app/site/ (git-ignored)

Alvaro's folder is the app's only source (Alvaro, 3 Dec 2026): Bhavini and Bars push their data to their own folders,
Alvaro runs `sync`, checks the app, and commits the copies. Only files tracked in git are copied (nothing local or private).
Copied from Bhavini's files/ (same paths inside Alvaro's files/, never edited by hand: `sync` overwrites them):
  app/data/**  app/py/**  app/img/**  app/models/**  app/code/nomad_web.py
  the Python engine's modules (the list in app/py/worker.js), 7_floor_plans/output/library/*.json,
  7_floor_plans/output/generation/room_programs.json, 4_laws_and_rules/input/plain_words.json,
  4_laws_and_rules/output/rulebook/index.json + anchors.json
Alvaro's own files in app/data/ (green.json, green_parks.json, prices.json, districts.json, green_city/) are never overwritten.

Compile rules applied by `sync` to app/data/premises.json (NOMAD design choices, not law):
  keep a shop, one per group   Bhavini's 'keep it a shop' (few shops within 100 m) marks every empty shop of a quiet street.
                               Empty shops with that answer within 50 m of each other form one group; the most central
                               (nearest the group's centre) keeps the answer, the others go to their next answer:
                               a real outline with homes -> candidate; no real outline -> not modelled, with Bhavini's
                               estimate from app/data/city_homes_cut.json when there is one.
"""
import csv, json, math, re, shutil, subprocess, sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AL = ROOT / "Alvaro's files"
APP = AL / "app"
BH = ROOT / "Bhavini's files"
OUT = APP / "site"
MINE = {"data/green.json", "data/green_parks.json", "data/prices.json", "data/districts.json"}
GROUP_M = 50.0                                          # m: 'keep a shop' premises this close form one group


def tracked(folder):
    """Files in git under a folder (so nothing private or local is ever copied or published)."""
    out = subprocess.run(["git", "ls-files", "-z", "--", str(folder.relative_to(ROOT))], cwd=ROOT, capture_output=True, check=True).stdout
    return [ROOT / p for p in out.decode("utf-8").split("\0") if p]


def bhavini_files():
    """What the app reads from Bhavini's folder, as paths relative to her folder."""
    rels = []
    for f in tracked(BH / "app"):
        rel = f.relative_to(BH).as_posix()
        if re.match(r"app/(data|py|img|models)/", rel) and "/rulebook/parts/" not in rel:
            rels.append(rel)
    worker = (BH / "app" / "py" / "worker.js").read_text(encoding="utf-8")
    mods = dict(re.findall(r"(\w+):\s*\"([\w/]+)\"", worker.split("const MODULES", 1)[1].split("};", 1)[0]))
    rels += [f"{d}/{m}.py" for m, d in mods.items()] + re.findall(r'get\("([\w/.]+\.json)"\)', worker)
    rels += ["4_laws_and_rules/input/plain_words.json", "7_floor_plans/output/generation/room_programs.json",
             "4_laws_and_rules/output/rulebook/index.json", "4_laws_and_rules/output/rulebook/anchors.json"]
    for rel in rels:
        if not tracked(BH / rel):
            sys.exit(f"not in git: Bhavini's files/{rel}")
    return sorted(set(rels))


def keep_one_per_group(prem):
    """Alvaro's rule: one 'keep it a shop' per group of such premises within 50 m, the most central; the others move on."""
    c = prem["cols"]; ix = {k: c.index(k) for k in ("x", "y", "ref", "ans", "awhy", "homes", "hest", "erule")}
    rows = prem["rows"]
    cut = json.load(open(APP / "data" / "city_homes_cut.json", encoding="utf-8"))
    K = [i for i, r in enumerate(rows) if r[ix["ans"]] == "keep it a shop"]
    par = {i: i for i in K}
    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for a in range(len(K)):
        for b in range(a + 1, len(K)):
            ra, rb = rows[K[a]], rows[K[b]]
            if math.hypot(ra[ix["x"]] - rb[ix["x"]], ra[ix["y"]] - rb[ix["y"]]) <= GROUP_M:
                par[find(K[a])] = find(K[b])
    groups = defaultdict(list)
    for i in K:
        groups[find(i)].append(i)
    RULE = {"A": "rule A, its own Catastro unit", "B": "rule B, shared ground floor split between doors"}
    n = defaultdict(int)
    for g in groups.values():
        if len(g) == 1:
            n["kept (alone)"] += 1
            continue
        cx = sum(rows[i][ix["x"]] for i in g) / len(g); cy = sum(rows[i][ix["y"]] for i in g) / len(g)
        keep = min(g, key=lambda i: math.hypot(rows[i][ix["x"]] - cx, rows[i][ix["y"]] - cy))
        note = f"one shop kept per group of 'keep a shop' premises within {GROUP_M:.0f} m, the most central ({len(g)} in this group; NOMAD choice, not law)"
        w, sep, est = (rows[keep][ix["awhy"]] or "").partition("; estimate:")     # the rule's note goes before Bhavini's estimate
        rows[keep][ix["awhy"]] = f"{w}; {note}" + (sep + est if sep else "")
        n["kept (most central of a group)"] += 1
        for i in g:
            if i == keep:
                continue
            r = rows[i]; h = r[ix["homes"]]
            if h:                                                    # a real outline where homes fit
                r[ix["ans"]] = "candidate"
                r[ix["awhy"]] = f"{h} home{'s' if h != 1 else ''} fit; released from 'keep it a shop': {note}"
                n["released -> candidate"] += 1
            elif h == 0:
                r[ix["ans"]] = "not liveable"
                r[ix["awhy"]] = f"no home that passes the rules fits; released from 'keep it a shop': {note}"
                n["released -> not liveable"] += 1
            else:                                                    # no real outline: not modelled, with the estimate if any
                r[ix["ans"]] = "not modelled"
                why = f"zone and street allow it; no clean outline yet (shared ground floor or no street façade); released from 'keep it a shop': {note}"
                e = [r[ix["hest"]], r[ix["erule"]]] if r[ix["hest"]] is not None else                     cut.get(f"{(r[ix['ref']] or '')[:14]}|{round(r[ix['x']])}|{round(r[ix['y']])}")   # Bhavini's estimate (premises.json, else city_homes_cut.json)
                if e is not None:
                    r[ix["hest"]], r[ix["erule"]] = e[0], e[1]
                    why += f"; estimate: {e[0]} home{'s' if e[0] != 1 else ''} fit on its estimated shape ({RULE.get(e[1], 'rule ' + str(e[1]))})"
                    n["released -> not modelled, estimate with homes" if e[0] else "released -> not modelled, estimate: no home"] += 1
                else:
                    n["released -> not modelled, no estimate"] += 1
                r[ix["awhy"]] = why
    return dict(n)


def sync():
    """Copy the teammates' files into Alvaro's folder, then Alvaro's compile rules."""
    rels = bhavini_files()
    changed = 0
    for rel in rels:
        src, dst = BH / rel, AL / rel
        if rel.startswith("app/data/") and "data/" + rel.split("app/data/", 1)[1] in MINE:
            sys.exit(f"name clash with Alvaro's own file: {rel}")
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst); changed += 1
    prem_path = APP / "data" / "premises.json"
    prem = json.load(open(prem_path, encoding="utf-8"))
    counts = keep_one_per_group(prem)
    prem_path.write_text(json.dumps(prem, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ans = defaultdict(int)
    for r in prem["rows"]:
        ans[r[prem["cols"].index("ans")]] += 1
    print(f"{len(rels)} files from Bhavini's folder, {changed} new or changed")
    print("keep a shop, one per group within 50 m:", json.dumps(counts, ensure_ascii=False))
    print("answers now:", json.dumps(dict(ans), ensure_ascii=False))


def site():
    """The folder to publish: index.html at the top (reading app/), every tracked file the app reads under its own path."""
    if OUT.exists():
        shutil.rmtree(OUT)
    files = {}
    page = (APP / "index.html").read_text(encoding="utf-8")
    old = 'const BASE = "";'
    if page.count(old) != 1:
        sys.exit("index.html: the BASE line changed; update build_site.py")
    OUT.mkdir(parents=True)
    page = page.replace(old, 'const BASE = "app/";').replace('src="img/', 'src="app/img/')   # pictures written in the page
    (OUT / "index.html").write_text(page, encoding="utf-8", newline="")
    files["index.html"] = OUT / "index.html"
    rels = bhavini_files()
    own = sorted(f.relative_to(AL).as_posix() for f in tracked(APP / "data"))   # Alvaro's own data (green, prices, green_city/...)
    rels = rels + [r for r in own if r not in set(rels)]
    for rel in rels:
        src = AL / rel
        if not tracked(src):
            sys.exit(f"not in git yet: Alvaro's files/{rel} (run sync, then commit)")
        files[rel] = src
    for served, src in files.items():
        dst = OUT / served
        if dst != src:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
    parts, cur, size = [], [], 0                          # the publish list, in parts the publisher accepts
    for served in sorted(files, key=lambda s: (s != "index.html", s)):
        b = (OUT / served).stat().st_size
        if cur and (len(cur) >= 250 or size + b > 60e6):
            parts.append(cur); cur, size = [], 0
        cur.append({"as": served, "path": str(OUT / served)}); size += b
    parts.append(cur)
    (OUT / "files.json").write_text(json.dumps(parts, indent=1), encoding="utf-8")
    total = sum((OUT / s).stat().st_size for s in files)
    print(f"{len(files)} files, {total / 1e6:.1f} MB in {OUT.relative_to(ROOT)}; {len(parts)} publish part(s) in files.json")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "site"
    {"sync": sync, "site": site}.get(cmd, lambda: sys.exit("commands: sync, site"))()
