# Alvaro's files — start here

Alvaro's tests for NOMAD, one folder per test, inside the team's step folders (`Bhavini's files/docs/TEAM_FOLDER_GUIDE.md`:
the same step numbers and names for everyone, so the folders can be merged at the end). **Every test folder has the same
three boxes:**

- **input** — what goes in (downloads; kept on this computer, not on GitHub)
- **code** — the Python that does the work, and the page when the test is published as an artifact
- **output** — what comes out (kept on this computer, except the pipeline diagrams)

**Open to the team:** Bhavini and Bars may edit anything in this folder, including the app (`app/`). Say what you changed
in your pull request and in your row of the README's "Who is working on what".

Each test has its own `README.md`: what it does, its structure, how to run it, results, sources and licences, limits.

## The map: what is where

| Folder | What it does | Published |
|---|---|---|
| `app/` | Alvaro's copy of the NOMAD app: the interface work (reads Bhavini's app data read-only; Alvaro's own data in `app/data/`) | PR #25 |
| `0_shared_input/` | Data that several tests use, kept **once**: Barcelona's postal addresses and street names (Open Data BCN) | — |
| `3_facade/` | Catastro facade photo → straightened, measured, labelled elevation (windows, doors, balconies, floors) | handover, 30 Nov 2026 |
| `8_report_and_city/green_space_access/` | For every Barcelona address: nearest green space, walk and bike times, green space reachable | artifact *Barcelona Green Space Access* |
| `8_report_and_city/housing_prices/` | Rent and sale prices by city, district and barri, from official sources only | artifact *Barcelona Housing Price Sources* |
| `validation/` | NOMAD's validation checks, one folder per test (code, notebook, data, figures): the metrics we get and how each model improved | — |
| `docs/pipeline_diagrams/` | The NOMAD and MiraTuZona pipelines as diagrams, Miro boards and pseudocode posters | pages on this computer |
| `lab_book/` | The Alvaro Nomad Notebook: `experiments.json` and `lab_book.py` (figures and page: local) | — |
| `docs/` | `NOTES.md`: training plan, the whole team repo, every function (18 Nov 2026) | — |
| `private/` | Catastro facade photos and raw marks: **never shared** | never |

**The rule:** each file lives in one place. If two tests need it, it goes in `0_shared_input/`. A new step of a test
is a new command in that test's script, not a new script. A new test goes in the team step it belongs to (for example
`8_report_and_city/<test>/`), with the same three boxes and a README.

## How to run things

Every command runs **from the repo root**; each script prints its commands when run with none.

| I want to… | Do this |
|---|---|
| Open my app (the official website) | `python serve.py` at the repo root: it opens http://localhost:8000/Alvaro's%20files/app/ (keep the window open; double-clicking `index.html` cannot load the data) |
| Take in the teammates' new data | `python "Alvaro's files/app/build_site.py" sync`: copies what the app reads from Bhavini's folder into mine (app/data, py, img, models; 4_laws_and_rules, 6_check_the_shop, 7_floor_plans, rhino_grasshopper: copies, never edit them) and removes the retail rule 'keep it a shop' (not used since 14 Dec 2026: it did not work well; each of those shops gets its next answer); check the app, then commit |
| Publish the website | On `main` after a merge: `python "Alvaro's files/app/build_site.py" site`, then publish `Alvaro's files/app/site/` (every file in `site/files.json`) |
| Read a facade | `.venv-gpu/Scripts/python "Alvaro's files/3_facade/code/facade.py" <ref>` (see `3_facade/README.md`) |
| Rebuild the green space data | `python "Alvaro's files/8_report_and_city/green_space_access/code/green_access.py" baseline`, then `network`, then `site` |
| Rebuild the price data | `python "Alvaro's files/8_report_and_city/housing_prices/code/prices.py" sales`, then `data`, then `site` |
| Redraw the pipeline diagrams | `python "Alvaro's files/docs/pipeline_diagrams/code/diagrams.py"` |
| Build the notebook | `.venv-gpu/Scripts/python "Alvaro's files/lab_book/lab_book.py" figures`, then `notebook` |

The inputs of a test are not on GitHub (size and licences). Each README lists every file it needs and where it comes
from. Before every commit: `git status` lists only the files you meant to change.
