# AGENTS.md — Nomad

## Current team layout
The personal team folders are `Alvaro's files/`, `Bhavini's files/` and `Bars's files/`. **The official website is
`Alvaro's files/app/`**: Alvaro owns its UI/UX and compiles the teammates' data into it; Bhavini and Bars work on the
data and push it when their part is finished (decided by Alvaro, 3 Dec 2026). **The app reads only `Alvaro's files/`**:
`python "Alvaro's files/app/build_site.py" sync` copies the teammates' pushed files it needs (Bhavini's app/data, py, img, models and the engine's modules)
into Alvaro's folder and applies Alvaro's compile rules; those copies are never edited by hand.
Do not edit Bhavini's folder when working on Bars's branch. Bars's checked rule cards are in
`Bars's files/4_laws_and_rules/output/rules/`; his former site is in `Bars's files/app/`. Run the official site with
`python serve.py` (the default, `--site alvaro`); Bhavini's site with `--site bhavini`, Bars's previous site with `--site bars`.
Use each step's README for its current input, code, and output paths; older path references below describe the prior layout.

Context for AI coding assistants (Claude Code, Copilot, Cursor) working in this repo.

## What Nomad is
Nomad answers one question for an empty building in Barcelona, starting with empty ground-floor shops (locals):
can its zone take homes, how risky is it, and which laws decide it (Decret 141/2012, the CTE, the PGM and Barcelona's
rules)? The website is the product: `python serve.py` opens it. README.md has the map of every folder.

## What is on main and what is not
- `main`: shared pipeline files and both team folders. The personal files use `Bhavini's files/` and `Bars's files/`;
  see the current team layout above. Older path references in this file describe the pre-reorganization layout.
- `parked/before-cleanup`: the parked website features (layout engine, weights, plan upload, Ask NOMAD). See Bars's files/docs/PARKED.md.
- `archive/experiments`: every experiment not used by the site (Exp 2/3 rule-card drafting, Bhavini's lab book E01–E32,
  Rhino/Grasshopper, results). See Bars's files/lab_book/README.md.
- `parked/bhavini-v43`: Bhavini's site versions v41–v43, untouched.

## Rule card format
Rule cards live in `Bars's files/4_laws_and_rules/output/rules/rules.json` (the site reads a copy in
`Bars's files/app/data/nomad.json`). Each card has a value, the article, and the exact sentence of the law (`quote`) in its
original language, plus how that sentence was checked (`checked`). Run
`python "Bars's files/4_laws_and_rules/code/check_quotes.py"` to check Bars's cards.

## Rules for agents
- **In every pull request, update the author's row in README.md "Who is working on what"** (what they work on now, where, the date). Edit only that person's row.
- Only change the folder of the person you work for. Other teammates' folders are read only: copy what you need into your person's folder.
  **Exception: `Alvaro's files/` is open to the whole team** (Alvaro, Bhavini, Bars): anyone may edit anything in it, including the app in `Alvaro's files/app/`.
- Never put API keys in code, notebooks, .gh files or commits. Read them from `.env` (never committed).
- Never invent regulation values. A value without an exact quote from the official text is not a card.
- Never use OCR text as a quote without checking it against the official page.
- Do not commit the law PDFs, the built rulebook pages or `data/ESP_CT_Barcelona.081800_TMYx/` (see .gitignore).
- Keep scripts runnable from the repo root.
- **Keep the repo small and easy to read: the fewest files per topic.** Before adding a file, extend the one that
  already covers its topic (a new command in an existing script, a new section in an existing doc, a new entry in an
  existing JSON). One script per tool, not one per step; one notes file per person, not one per subject. Generated
  files (figures, pages, results, caches, virtual environments such as `.venv*/`) are git-ignored and rebuilt by a
  script, never committed. After any change, `git status` must list only the files you meant to change; if it lists
  hundreds, something is missing from `.gitignore`: fix that first.
- Log AI-assisted work in `docs/AI_LOG.md`.
- Shop conversions fall under Decret 141/2012 Annex 4, Group C (minimum ceiling height 2,40 m).
- Bars's law versions are pinned in `Bars's files/4_laws_and_rules/input/rulebook/sources.lock.json`. Never edit it by hand; run
  `python "Bars's files/4_laws_and_rules/code/get_rulebook.py" --check`, show the person the changed articles, and run `--accept` only when they agree.
- **Standing rule: publish the website only from `main`, only after a PR is merged**, and only to the official
  link in README.md ("Open the website"), owned by Alvaro: `python "Alvaro's files/app/build_site.py" sync` (commit the copies), then `... site`
  and publish `Alvaro's files/app/site/`. Never to Bhavini's or anyone else's artifact. The old link
  (claude.ai/artifact/MBLnc4q9R1XusSQQyjkvYX, Bars's and Bhavini's earlier site) is no longer updated.
