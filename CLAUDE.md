# CLAUDE.md — NOMAD, state of the project and how to continue

Claude Code loads this file at the start of every session in this folder. It says where everything is, what has
happened up to **11 Dec 2026**, and what comes next. The project's own rules are in AGENTS.md, imported here:

@AGENTS.md

When this file and the code disagree, the code and git history win; update this file in the same PR.

---

## 1. Where things are

| What | Where |
| --- | --- |
| The repo on this PC | `C:\Users\Usuario\nomad` (Windows 11, PowerShell 5.1; Git Bash also available) |
| GitHub (private) | https://github.com/iaac-maai/nomad (`gh` CLI is logged in) |
| **The official website** | https://claude.ai/artifact/95JaRFmm5ABYW9CTxmkJQs (owned by Alvaro). Publish only from `main`, after a merged PR (AGENTS.md). The old link MBLnc4q9R1XusSQQyjkvYX is no longer updated |
| The website's source | `Alvaro's files/app/` only: `index.html` (Alvaro's UI) + `build_site.py`. The app reads **only** `Alvaro's files/` |
| Take in teammates' data | `python "Alvaro's files/app/build_site.py" sync`: copies Bhavini's app data, py, img, models and engine modules into Alvaro's folder and removes Bhavini's retail rule 'keep it a shop' (not used since 14 Dec 2026: it did not work well; each of those shops gets its next answer). On the site the answer `not liveable` is shown as "Keep as a shop": NOMAD could not fit a home that passes its checks there. Copies are never edited by hand; commit them |
| Build to publish | `python "Alvaro's files/app/build_site.py" site` → `Alvaro's files/app/site/` (every file in `site/files.json`; max 512 files) |
| Open it locally | `python serve.py` → http://localhost:8000/Alvaro's%20files/app/ (`--site bhavini`, `--site bars` for the others) |
| Map of Alvaro's folder | `Alvaro's files/0_START_HERE.md` |
| Who works on what | README.md "Who is working on what" (update the author's row in every PR) |

**Who's who.** IAAC MaAI 2026-27 master's project, academic and non-commercial. Team: **Alvaro** (git user
`alvaromin-e`, the person working on this PC): owns the official website's UI/UX and compiles the team's data into it.
**Bars** (`barsbabila`): rule cards and law texts, Annex 4, daylight (VSC v2), energy, sustainability, noise, housing,
cost. **Bhavini** (`bhavinimanot-arch`): the data and Python engine behind the app (funnel, shop shapes, rules A–E,
estimates), floor plans, and now the facade. Every person is "they" in docs unless they say otherwise.

**Team folders** (AGENTS.md): `Alvaro's files/`, `Bhavini's files/`, `Bars's files/`, each with the same numbered steps
(`0_START_HERE.md`, `1_find_the_shops` … `12_housing`, `app/`, `docs/`, `lab_book/`). Only edit your person's folder;
**`Alvaro's files/` is open to the whole team**. Shared: `docs/` (LICENCES.md, AI_LOG.md, DATA_INVENTORY.md),
`tools/`, `nomad/` (older shared scripts), `serve.py`, `check_setup.py`.

**State of this PC (11 Dec 2026)**

- `.venv`: Python 3.12 with numpy, pandas, shapely, pillow, Flask, rhino3dm. `.venv-gpu`: torch 2.11 + CUDA 12.8,
  works on the RTX 5080 (16 GB, Blackwell: needs CUDA 12.8+ builds).
- Not on this PC / not in git: raw data, the Catastro CAT file, facade photos (`Alvaro's files/private/`), Street View
  images, law PDFs and built rulebook pages, Rhino files.
- Untracked and out of date: `docs/REPOSITORY_ANALYSIS.md` (AI review from 3 Nov). Do not commit or trust it.

---

## 2. What NOMAD is (one paragraph)

For an empty ground-floor shop (local) in Barcelona, NOMAD answers: can it legally and decently become homes, how many
households could it serve, how risky is it, and which laws decide it. It covers the **6,149 empty premises** of the
city's 2024 census. Every rule is a **rule card** with the exact sentence of the law. A first check, not a licence.
Laws: Decret 141/2012 (habitability; conversions = **Annex 4**), CTE (incl. HE0/HE1 change of use), PGM (MPGM 1999
art. 225), MPGM 2004, Ajuntament guide on change of use (2025), Barcelona noise ordinance (OMA 2022).

### What the official app shows (Alvaro's app, on `main` after PR #84)

| Part | What |
| --- | --- |
| Opening page | NOMAD / BARCELONA, two doors: a shop or the city |
| Map (central) | 2D light plan with building footprints when close, or the 3D city; every empty shop by category (candidate, likely candidate with estimated shape, needs check, not modelled); noise map |
| Shop card | Zone answer, why, category, Bhavini's estimated homes, Annex 4 group, icon circles: daylight (VSC v2), sustainability / energy, noise, cost, green spaces within a 10-min walk |
| Your homes | Layouts for the shop shape, Co-living option, Compare the options |
| Explore | Three groups of layers (2D/3D tags) |
| Future view | Top-left switch (the "Working on" ideas) |
| For the city | Counts per district |
| Research / laws | Rule cards, the law book, sources |

---

## 3. History, in order

| Date (2026) | What happened |
| --- | --- |
| 26 Oct–3 Nov | Experiments: daylight in Radiance, rule cards drafted with Gemini, Bhavini's pipeline and lab book E01–E32. |
| 9–11 Nov | Post-midterm cleanup (PR #1, CLEANUP.md), law versions pinned, 3D city, Annex 4 v2 on the CAT file (B 60, C 5,094, D 151, unknown 767), licence audit, Bhavini's shop data (PRs #1–#14). |
| 12–13 Nov | PR #16–#21: team folders (`Bhavini's files/`, `Bars's files/`) with the same numbered steps; README shorter. |
| 30 Nov | PR #23–#24: `Alvaro's files/` (facade method A01–A29, handover). **Facade handed over to Bhavini** (`Alvaro's files/3_facade/README.md`). Catastro figures off git. |
| 1 Dec | PR #25: website redesign (two starts, then a map-first app). |
| 2 Dec | Bars: daylight VSC v2 replaces XGBoost (PR #26, #29), energy v1/v1.1, sustainability v1 (PR #30–#32). |
| 3 Dec | **Alvaro's app becomes the official website** (PR #34–#35, #50: Alvaro's folder is the app's only source). Bhavini: estimated shapes, rules D and E (Not modelled 2,143 → 58), handover (PR #36, #38, #52, #59). Bars: energy bill, CO2, cost (ICIO ×1.19), energy poverty, noise (MES 2017, acoustic zones, ZUT), housing need, funnel sync (likely candidates 2,198) (PR #37–#81). Alvaro: 2D map plan, fewer site files (PR #47–#80). |
| 4 Dec | Bhavini PR #82: facade click-to-draft (`facade_fast.py`, SAM 3, Street View, 3–15 s per building; data private). |
| 8–10 Dec | Alvaro PR #83–#84: icon circles, fonts, opening page, Future view, sustainability/noise/cost circles, noise map, Explore regrouped, Co-living. |

### Branches right now

| Branch | State |
| --- | --- |
| `main` | Last merge: PR #84 (`b1222a5`). |
| `table-fix-2026-12-10` | **Local only, not pushed, no PR.** One commit `a326b40` "Key figures table readable in narrow panels". Push and open a PR when ready. |
| `parked/before-cleanup`, `parked/bhavini-v43`, `archive/experiments` | Kept on purpose; do not merge or delete. |
| Merged feature branches | Already in `main`; nothing left on them. |

---

## 4. Rules that matter every session (in addition to AGENTS.md)

- **Branch → PR → merge.** Never commit to `main`. One branch per task, named `<topic>-YYYY-MM-DD`. Fill
  `.github/pull_request_template.md`. Update the author's row in README "Who is working on what". Small commits.
- **Publish** only from `main`, after the PR is merged, only to the official link. Never to Bhavini's or Bars's artifacts.
- **Site limit:** the published artifact holds at most 512 files: group new data into existing files.
- **No repeated UI:** each control or piece of information appears once in the app; keep the map central.
- **AI log:** add a row to `docs/AI_LOG.md` for every piece of AI-assisted work.
- **Law values:** no value without an exact quote from the official text; never OCR text as a quote unless checked.
  Mark our own numbers as "our assumption, not law". Bars's cards: `python "Bars's files/4_laws_and_rules/code/check_quotes.py"`.
- **Law versions:** never hand-edit `sources.lock.json`; `get_rulebook.py --check`, show the changes, `--accept` only when the person agrees.
- **Images:** no Google Street View in Alvaro's work; Mapillary (CC BY-SA) and own photos are fine; Catastro facade
  photos are private use only (never on the site, GitHub or in a commit).
- **Licences:** research project; record sources in `docs/LICENCES.md`, but don't block work on licence questions until Alvaro asks.
- **Never commit:** law PDFs, built rulebook pages, raw data, photos, `.env`, virtual environments, generated figures.
- **Scripts run from the repo root.** Windows: read and write text as UTF-8. Keep law quotes as written ("2,40 m").
- Shop conversions = Decret 141/2012 **Annex 4**, Grup C usual (min. ceiling 2,40 m). Details: `Bars's files` Annex 4 docs, open readings in the team docs.

---

## 5. Current work

- **Alvaro:** the official website's UI/UX (`Alvaro's files/app/index.html`) and syncing the team's pushed data
  (`build_site.py sync`); validation checks (`Alvaro's files/validation/`).
- **Bhavini:** the facade, click to draft (`Bhavini's files/3_facade/`); handover to Bars (openings for daylight) and
  Alvaro (the workflow page) in `Bhavini's files/docs/handoff_bars_facade.md`.
- **Bars:** sustainability, energy, noise, housing, cost per shop (`Bars's files/9_energy` … `12_housing`).

**Open with the team:** whether the 3D city uses measured facade heights instead of 5 m + 3 m (and how the app labels
measured vs estimated); what the app may show from a facade; open legal questions (Annex 4 "sobre o sota rasant",
Grup B 90 % threshold, MPGM 2004 area/facade minimums after the OME). Parked features: `Bars's files/docs/PARKED.md`.

---

## 6. Commands

```powershell
python check_setup.py                                   # what is ready
python serve.py                                         # the official app on http://localhost:8000
python "Alvaro's files/app/build_site.py" sync          # take in teammates' data (then check the app, commit)
python "Alvaro's files/app/build_site.py" site          # build the folder to publish (on main, after a merge)
git fetch origin; git switch -c <topic>-YYYY-MM-DD origin/main   # start a task
git push -u origin <branch>; gh pr create --fill        # then fill the template
```

## 7. Read these when the task touches them

| Topic | File |
| --- | --- |
| Every folder, who works on what | README.md |
| Agent rules | AGENTS.md |
| Alvaro's folder map and commands | `Alvaro's files/0_START_HERE.md` |
| Team folder layout | `Bhavini's files/docs/TEAM_FOLDER_GUIDE.md` |
| Licences, AI use, data files | `docs/LICENCES.md`, `docs/AI_LOG.md`, `docs/DATA_INVENTORY.md` |
| Facade (Alvaro's handover / Bhavini's current) | `Alvaro's files/3_facade/README.md`, `Bhavini's files/docs/handoff_bars_facade.md` |
| Alvaro's notes and lab book | `Alvaro's files/docs/NOTES.md`, `Alvaro's files/lab_book/` |
