"""Alvaro Nomad Notebook - build the notebook page (Alvaro's files/lab_book/site/index.html) from
Alvaro's files/lab_book/experiments.json and Alvaro's files/lab_book/figures/.

Same format as Bhavini's NOMAD Lab Book (Bhavini's files/code/src/book/build_book.py): one sheet per experiment with
question, what we did, result, what we learned, decision and figures. Entries are numbered A01, A02, ... and say which
of Bhavini's entries (E..) they build on. Numbers written as {name} are filled from Alvaro's result files (metrics()
below), so the notebook always shows the latest run.
Run from the repo root after every experiment:
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/make_figures.py"
  .venv-gpu/Scripts/python "Alvaro's files/lab_book/code/build_notebook.py"
"""
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

MINE = Path(__file__).resolve().parents[2]                  # Alvaro's files/
BOOK = MINE / "lab_book"
SITE = BOOK / "site"
FACADES = MINE / "3_facade" / "output"

for book in ("Bhavini's files/lab_book/code", "Bhavini's files/code/src/book"):   # today's main, then the older layout
    sys.path.insert(0, str(MINE.parent / book))
from build_book import CSS                                 # the same look as Bhavini's lab book  # noqa: E402

# short names for the buildings, used in {name} placeholders, e.g. {d413_ground}
BUILDINGS = {"d413": "9331705DF2893A", "s4": "0006311DF3800E"}


def metrics():
    """Numbers from the facade results: per building ground / upper floor height, top floor, LiDAR top, openings."""
    m = {}
    for short, ref in BUILDINGS.items():
        p = FACADES / ref / "openings.json"
        f = FACADES / ref / "facade.json"
        if not (p.exists() and f.exists()):
            continue
        o, fa = json.load(open(p, encoding="utf-8")), json.load(open(f, encoding="utf-8"))
        o = o.get("measured", o)                  # A14: the numbers measured on the photo (A01 quotes them)
        lines = o["floor_lines_m"]
        upper = lines[2] - lines[1] if len(lines) > 2 else 0
        m[f"{short}_ground"] = f"{lines[1]:.2f}".replace(".", ",")
        m[f"{short}_upper"] = f"{upper:.2f}".replace(".", ",")
        m[f"{short}_top"] = f"{lines[-1] + upper:.2f}".replace(".", ",")
        m[f"{short}_lidar"] = f"{o['height_m']:.2f}".replace(".", ",")
        m[f"{short}_width"] = f"{o['facade_m']:.1f}".replace(".", ",")
        m[f"{short}_openings"] = str(sum(1 for x in o["openings"] if x["kind"] != "balcony"))
        m[f"{short}_balconies"] = str(sum(1 for x in o["openings"] if x["kind"] == "balcony"))
        m[f"{short}_scales"] = fa["check"].split("scale ")[-1]
    return m


def fill(text, m):
    for k, v in m.items():
        text = text.replace("{" + k + "}", v)
    return html.escape(text)


def figure_html(eid, n, name, cap):
    src = f"figures/{name}"
    return (f'<figure><a href="{src}" target="_blank" rel="noopener"><img src="{src}" alt="{html.escape(cap)}" loading="lazy"></a>'
            f'<figcaption><span>Fig. {eid}.{n}</span>{html.escape(cap)}</figcaption></figure>')


def entry(e, m):
    figs = [figure_html(e["id"], i + 1, f[0], f[1]) for i, f in enumerate(e["figures"]) if (BOOK / "figures" / f[0]).exists()]
    # a list of points; a single text is one point (A12-A13 were written as text and printed letter by letter)
    li = lambda xs: "<ul>" + "".join(f"<li>{fill(x, m)}</li>" for x in ([xs] if isinstance(xs, str) else xs)) + "</ul>"
    builds_on = f'<div><h3>Builds on</h3><p style="margin:0">{html.escape(e["builds_on"])}</p></div>' if e.get("builds_on") else ""
    return f"""
<article class="sheet" id="{e['id'].lower()}">
  <div class="block"><div class="id">{e['id']}</div><div><b>Stage</b>{html.escape(e['stage'])}</div><div><b>Date</b>{e['date']}</div></div>
  <div class="body">
    <h2>{fill(e['title'], m)}</h2>
    <p class="q">{fill(e['question'], m)}</p>
    {builds_on}
    <div><h3>What we did</h3>{li(e['did'])}</div>
    {figs[0] if figs else ''}
    <div><h3>Result</h3><div class="result">{fill(e['result'], m)}</div></div>
    {('<div class="two">' + ''.join(figs[1:]) + '</div>') if len(figs) > 1 else ''}
    <div><h3>What we learned</h3>{li(e['learned'])}</div>
    <div><h3>Decision</h3><p class="decision">{fill(e['decision'], m)}</p></div>
  </div>
</article>"""


def main():
    data = json.load(open(BOOK / "experiments.json", encoding="utf-8"))
    ex, m = data["experiments"], metrics()
    (SITE / "figures").mkdir(parents=True, exist_ok=True)
    used = [f[0] for e in ex for f in e["figures"]]
    for name in used:
        if (BOOK / "figures" / name).exists():
            shutil.copy2(BOOK / "figures" / name, SITE / "figures" / name)
    nav = "".join(f'<a href="#{e["id"].lower()}"><span>{e["id"]}</span><span>{html.escape(e["title"])}</span></a>' for e in ex)
    page = f"""<meta charset="utf-8">
<title>Alvaro Nomad Notebook</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@600;700&family=JetBrains+Mono:wght@400;600&family=Public+Sans:wght@400;600&display=swap">
<style>{CSS}</style>
<div class="wrap">
  <header class="book">
    <span class="eyebrow">IAAC · Master in AI for Architecture · Barcelona</span>
    <h1>Alvaro Nomad Notebook</h1>
    <p class="lede">{html.escape(data["about"])}</p>
    <div class="meta"><span>{len(ex)} experiments</span><span>{len([u for u in used if (BOOK / 'figures' / u).exists()])} figures</span><span>updated {date.today().isoformat()}</span><span>Alvaro · carries on from Bhavini's NOMAD Lab Book</span></div>
  </header>
  <nav class="index" aria-label="Experiments"><div class="h">Sheets</div>{nav}</nav>
  <main>{''.join(entry(e, m) for e in ex)}</main>
  <footer>Built by Alvaro's files/lab_book/code/build_notebook.py from Alvaro's files/lab_book/experiments.json. Figures: make_figures.py. Facade photos: Dirección General del Catastro (private use only, never shown here); heights: ICGC LiDAR (CC BY 4.0); detector: Grounding DINO base (Apache-2.0).</footer>
</div>
"""
    (SITE / "index.html").write_text(page, encoding="utf-8")
    missing = sorted(set(re.findall(r"\{([a-z0-9_]+)\}", page)))
    print(f"notebook: {len(ex)} experiments, {len(used)} figures -> {SITE / 'index.html'}")
    if missing:
        print("  ! numbers not found:", missing)


if __name__ == "__main__":
    main()
