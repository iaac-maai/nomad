"""Build the official NOMAD website for publishing: python "Alvaro's files/app/build_site.py" (from the repo root).

The app (index.html) reads the team's data from Bhavini's files/. This copies the app and only the files it reads,
as tracked in git (never local or private files), into one folder that can be published as it is:

  Alvaro's files/app/site/            (git-ignored, rebuilt every time)
  ├── index.html                      the app, reading the team's data from bh/
  ├── data/                           the app's own data (green spaces, prices, districts)
  ├── bh/app/                         Bhavini's site data, the Python engine (Pyodide) and its images
  ├── bh/<step>/code/*.py             the engine's Python modules (the list in bh/app/py/worker.js)
  └── bh/…                            the floor-plan library, plain words and the law book index
  └── files.json                      the publish list (not published itself), in parts of at most 250 files / 60 MB

The law book's pages (the official PDFs) are not committed, so they are not published; the book shows its fallback.
Run it on main, after the pull request is merged: the published site is always main.
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "Alvaro's files" / "app"
BH = ROOT / "Bhavini's files"
OUT = APP / "site"
MINE = ["data/green.json", "data/green_parks.json", "data/prices.json", "data/districts.json"]


def tracked(prefix):
    """Files in git under a folder (so nothing private or local is ever published)."""
    out = subprocess.run(["git", "ls-files", "-z", "--", prefix], cwd=ROOT, capture_output=True, check=True).stdout
    return [ROOT / p for p in out.decode("utf-8").split("\0") if p]


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    files = {}                                            # served path -> source file

    page = (APP / "index.html").read_text(encoding="utf-8")
    old = 'const BHAVINI = "../../Bhavini\'s files/app/";'
    if page.count(old) != 1:
        sys.exit("index.html: the BHAVINI line changed; update build_site.py")
    page = page.replace(old, 'const BHAVINI = "bh/app/";')
    (OUT).mkdir(parents=True)
    (OUT / "index.html").write_text(page, encoding="utf-8", newline="")
    files["index.html"] = OUT / "index.html"
    for m in MINE:
        files[m] = APP / m

    for f in tracked("Bhavini's files/app"):              # her site's data, the engine and the images; not her page
        rel = f.relative_to(BH).as_posix()
        if rel != "app/index.html" and "/rulebook/parts/" not in rel:
            files["bh/" + rel] = f
    worker = (BH / "app" / "py" / "worker.js").read_text(encoding="utf-8")
    mods = dict(re.findall(r"(\w+):\s*\"([\w/]+)\"", worker.split("const MODULES", 1)[1].split("};", 1)[0]))
    extra = [f"{d}/{m}.py" for m, d in mods.items()] + re.findall(r'get\("([\w/.]+\.json)"\)', worker)
    extra += ["4_laws_and_rules/input/plain_words.json", "7_floor_plans/output/generation/room_programs.json",
              "4_laws_and_rules/output/rulebook/index.json", "4_laws_and_rules/output/rulebook/anchors.json"]
    for rel in extra:
        f = BH / rel
        if not tracked(f.relative_to(ROOT).as_posix()):
            sys.exit(f"not in git: {f.relative_to(ROOT)}")
        files["bh/" + rel] = f

    for served, src in files.items():                     # the folder, ready to look at or serve
        dst = OUT / served
        if dst != src:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    parts, cur, size = [], [], 0                          # the publish list, in parts the publisher accepts
    for served in sorted(files, key=lambda s: (s != "index.html", s)):
        n = (OUT / served).stat().st_size
        if cur and (len(cur) >= 250 or size + n > 60e6):
            parts.append(cur); cur, size = [], 0
        cur.append({"as": served, "path": str(OUT / served)}); size += n
    parts.append(cur)
    (OUT / "files.json").write_text(json.dumps(parts, indent=1), encoding="utf-8")
    total = sum((OUT / s).stat().st_size for s in files)
    print(f"{len(files)} files, {total / 1e6:.1f} MB in {OUT.relative_to(ROOT)}; {len(parts)} publish part(s) in files.json")


if __name__ == "__main__":
    main()
