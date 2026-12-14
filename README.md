# NOMAD — empty shops into homes, Barcelona

NOMAD shows Barcelona's housing and planning teams which of the city's 6,149 empty ground-floor shops (census 2024) can legally and decently become homes, how many households that could serve, and which rule changes would open more. It is an academic, non-commercial IAAC MaAI project (2026-27) by Alvaro, Bars and Bhavini: a first check, not a licence.

## Who is working on what (keep this up to date)
**Mandatory:** every teammate updates their own row in every pull request: what you are working on now, where, and
the date. A pull request that does not update its author's row is not approved. Edit only your own row.

| Who | Working on now | Where | Updated |
| --- | --- | --- | --- |
| Alvaro | **The official website** (UI/UX) (13 Dec: Facades page in Research, with Bhavini's process and the library of 70 facades opening in the 3D city; 12 Dec: The city holds Explore, with district ticks, swapping, thumbnails and the assumptions behind each place; Your Shop holds Your Homes; Bars's Sustainability, Noise and Housing prices cards in the Green spaces style, Cost moved to Investing; Alvaro's files/app/index.html) and compiling the team's data into it (build_site.py sync; new noise_streets command); publishing it (build_site.py site); validation checks (Alvaro's files/validation/). **From 12 Dec Bhavini also edits the app.** **The facade work is handed over to Bhavini**: Alvaro's files/3_facade/README.md | Alvaro's files/app/, Alvaro's files/validation/, CLAUDE.md | 13 Dec 2026 |
| Bhavini | **Facade pop-up in the Facades library** (13 Dec): a card opens that facade's booklet page over the library (Previous / Next through the library, the cross or Escape goes back to the same spot); tabs Drawing, Draft, Photos, Methods, Record, Street, Model 3D; See it in 3D and back. Data: app/data/facade_booklet.json (status, lessons, rules, picture list); the Street View + Catastro picture packs are added only when publishing (app/facade_photos/, git-ignored). Before that: the law book on the official site (PRs #88, #89) | Alvaro's files/app/build_site.py, Alvaro's files/4_laws_and_rules/output/rulebook/, Bhavini's files/3_facade/ | 13 Dec 2026 |
| Bars | **"Keep as a shop" on the site** (14 Dec): the retail rule "keep it a shop" is not used any more (it did not work well); "Not liveable" is shown as "Keep as a shop" with one sentence in EN, CA and ES (in Research and Your shop, and as a tooltip on the map counter); energy, CO2, cost and housing totals rebuilt for the 1,258 candidates. Also Bars's: daylight (VSC v2), energy, noise, housing need and sustainability data behind the site's Sustainability, Noise and Housing cards | Alvaro's files/app/ (index.html, build_site.py, data), Bars's files/5_daylight/, 9_energy/, 10_sustainability/, 11_noise/, 12_housing/ | 14 Dec 2026 |

## How the repo is organised
Each teammate keeps their work in their own folder with the same numbered steps (0_START_HERE.md, 1_find_the_shops … 8_report_and_city, app, lab_book, docs; each step has input/, code/, output/). At the end of the project the folders are merged step by step into one NOMAD folder. See Bhavini's files/docs/TEAM_FOLDER_GUIDE.md.

| Folder | What it holds |
| --- | --- |
| Bhavini's files/ | Data for the website (app/data/, the Python engine in app/py/), zoning, buildings, floor-plan scenarios, city report |
| Bars's files/ | Rule cards and law texts (incl. energy and funding cards), Annex 4 conversion groups, daylight, energy of existing homes (9_energy), sustainability (10_sustainability: daylight + energy per shop); the earlier version of the site (app/) |
| Alvaro's files/ | **The official website** (app/: Alvaro's UI; the app reads only Alvaro's files/, where build_site.py sync copies the team's data and applies Alvaro's compile rules; build_site.py site makes the folder to publish), facade method handed over (3_facade), green space access and housing prices (8_report_and_city), validation plan (validation), pipeline diagrams (docs); start at 0_START_HERE.md |
| docs/ | Shared: LICENCES.md (every source and its licence), AI_LOG.md (every use of AI), DATA_INVENTORY.md |
| nomad/ | Older shared scripts and local data (raw data is never in git) |

## Open the website
Python 3.10+, then in this folder:
```
python serve.py                 # the official website (Alvaro's app)
python serve.py --site bhavini  # Bhavini's site
python serve.py --site bars     # the earlier version
```
Published: only from `main`, after a merge, by `python "Alvaro's files/app/build_site.py" sync` (commit), then `... site`, and publishing
`Alvaro's files/app/site/` (see AGENTS.md). **The official website: https://claude.ai/artifact/95JaRFmm5ABYW9CTxmkJQs** (owned by Alvaro, who shares it).
The team website needs its data in Bhavini's files/app/data/ (being added to the repo).

## How we work
- Start from the latest main; work on your own branch, in your own folder. Never change a teammate's folder: read or copy from it, then work on the copy in yours.
  **Exception: Alvaro's files/ is open to the whole team.** Bhavini and Bars may edit anything in it, including the app (Alvaro's files/app/). Alvaro's decision, 1 Dec 2026.
- In every pull request, update your row in "Who is working on what" above.
- Every change goes through a pull request that another teammate approves.
- Every new data source goes into docs/LICENCES.md before use; private or licence-restricted data (Catastro CAT file, Visor, facade photos) stays on our computers.
- Every use of AI goes into docs/AI_LOG.md (IAAC rule).
- The website is published only from main, after a merged pull request.
- API keys only in .env, never in git. The repo is private.

## Branches
main = the current work · archive/experiments = past experiments · parked/before-cleanup and parked/bhavini-v43 = earlier versions, kept untouched.