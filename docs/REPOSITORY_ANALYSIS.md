# NOMAD repository analysis

Date: 3 November 2026. Scope: the 489 files present before this review created its reports (excluding `.git`). This is a repository-wide inventory and targeted static review of the main execution paths, not a line-by-line certification of every file.

All recognized text files were read programmatically for inventory and static patterns; all 60 JSON files parsed successfully. CSV files were counted and their headers loaded. Key code, documentation and saved results were examined in detail. Binary assets were inventoried, not opened in Rhino or visually verified. Python, `py`, `conda` and Node were not available through this terminal's command lookup, so Python scripts and runtime tests were not executed. No API calls, downloads, model training or legal-source verification were performed.

## Overall assessment

NOMAD contains useful research evidence and substantial prototype code. It is currently two projects sharing a repository: a relatively portable starter experiment and a much larger exported snapshot. It is not yet a reproducible, integrated application from a fresh checkout.

The strongest next step is to make the existing pipeline runnable and its decisions traceable before expanding its features. The most consequential issue is that quotation grounding and repeated agreement are currently allowed to approve answers that the project's own gold data marks wrong.

## File map

The original inventory contains 109 Python files, 64 CSV files, 60 JSON files, 37 Markdown files, 16 text files, 3 JSONL files, 4 HTML files, 1 JavaScript file, 171 PNGs, 1 JPG, 1 PDF, 3 Grasshopper files, 2 Rhino models, 6 IFC files, 6 GLB files, a DXF example and supporting configuration/launch files. A file-by-file inventory is in `outputs/repository_file_inventory.md`.

| Location | Purpose and assessment |
|---|---|
| `AGENTS.md` | Project architecture and engineering constraints: exact legal quotes, deterministic building checks, secrets in `.env`, AI-use log. |
| `README.md` | Starter setup and experiment instructions. Predates the large snapshot; references a missing `exp1_daylight/fake_results.py`. |
| `check_setup.py` | Checks interpreter, environment, dependencies, credentials, PDF and optional notebook API. Useful, but has failure-reporting defects below. |
| `requirements.txt` | Starter dependencies, unpinned. Does not cover the later geospatial scripts. |
| `.env.example`, `.gitignore` | Environment configuration template and exclusions. Template values are examples, not verified service configuration. |
| `exp2_rules/common.py` | PDF extraction and normalization shared by retrieval and scoring. |
| `exp2_rules/draft_cards.py` | Keyword/vector retrieval, provider calls, repeated JSON drafting and resumable JSONL storage. |
| `exp2_rules/score_cards.py` | Quote/number checks, agreement, gold comparisons, heuristic approval and leave-one-question-out logistic regression. |
| `exp2_rules/questions.csv`, `gold_cards.csv` | Ten evaluation questions and manually supplied reference answers. Scope/version reconciliation is needed with the larger rule set. |
| `exp1_daylight/make_variants.py` | Generates the 50 simulation input variants. |
| `exp1_daylight/gh_read_variant.py`, `gh_record_result.py` | Grasshopper simulation input/output bridge; requires the Rhino/Honeybee workflow. |
| `exp1_daylight/train_daylight.py` | Fixed-seed holdout and five-fold validation of the daylight regressor against a fitted light-band baseline. |
| `exp1_daylight/shops_from_catastro.py` | Derives shop features from census and building geometry; explicitly uses whole-building rectangle dimensions and assumed window/height parameters. |
| `exp1_daylight/predict_shops.py` | Fits predictors, flags domain coverage, predicts lit depth, writes classifications and checks five validation shops. |
| `exp1_daylight/daylight_threshold.py`, `daylight_thresholds.json` | Weather-derived daylight threshold calculation and saved settings. Calculation provenance should travel with predictions. |
| `exp1_daylight/map_shops.py` | Map presentation of predicted shops. |
| Remaining experiment CSVs | Simulation inputs/results, shop features, predictions and validation fixtures; retain stable IDs and provenance. |
| `data/regulations/` | Starter legal PDF and acquisition notes. The snapshot's larger compiled rulebook is absent. |
| `outputs/` | Saved experiment tables, metrics and plots, including separate keyword/vector runs. Saved evidence is not a rerun performed during this review. |
| `Bhavini_NOMAD Files/01_Project_plan/` | Rich historical plan and decision log. Many paths and instructions describe the original computer and earlier versions. |
| `02_Code/src/collect/`, `rulebook/`, `rules/` | Downloads/chunks legal texts, compiles rulebook and builds a second rule-card schema. Required original project layout/data are missing here. |
| `02_Code/src/zoning/` | MUC/PGM gate, Catastro plans, warehouse candidates and AMB expansion. Depends on external source data and project-relative output directories. |
| `02_Code/src/building/` | Plan reader, segmentation training/evaluation, Catastro geometry and real-shop cleaning. Includes dependencies and external models absent from checkout. |
| `02_Code/src/sim/`, `eval/`, `learn/` | Rule calculator, dataset rule evaluation, golden evaluation and learned room programs. Golden evaluation checks literals rather than executing all rules. |
| `02_Code/src/library/` | Swiss/ResPlan libraries, street-facing subsets and own-plan import. Dataset dimensions and door scaling carry assumptions. |
| `02_Code/src/generate/` | Multiple generator generations, library fitting, circulation, furniture, shared housing and whole buildings. `plan3.py` is the current path named by the core. |
| `02_Code/src/check/` | Plan checks and verdicts, city runs and candidate/avoid classifications. Distinguish rule failures, assumptions and missing evidence. |
| `02_Code/src/daylight/` | Adapter for Bars's model on snapshot shop shells; uses a different lit-depth target from the newer root experiment. |
| `02_Code/src/rhino/` | Shared core, Rhino/Grasshopper construction, rendering, verification and launch helpers. Heavy dependency on original paths and Rhino APIs. |
| `02_Code/src/model3d/` | Prism geometry and IFC/GLB export; additional export dependencies are undeclared. |
| `02_Code/src/app/`, `book/` | Website/lab-book construction, presentation editing and figures. Source and historical generated outputs coexist. |
| `03_Rhino_Grasshopper/` | Saved model, Grasshopper graph and launcher; launcher still targets the original machine and Rhino 7. |
| `04_Website/` | HTML, worker and browser Python copies. Runtime files and data bundles needed for a standalone build are missing. |
| `05_Lab_book/` | Experiment records through E32, figures and built HTML. Research history, not proof that the checkout reproduces each experiment. |
| `06_Results/` | Saved zoning, plans, evaluation, generation, city, library, daylight and export artifacts. Contains outputs from several pipeline versions. |
| `07_Rules_and_evaluation/` | Sixteen structured rule cards, a review queue and golden questions. Separate schema from the root experiment. |
| `08_Docs_and_research/` | Sources, licences, critiques, prior audits, precedents and presentation material. Historical assertions need to be read with their dates. |

## Priority findings

### 1. Approval signals do not establish correctness — high

`exp2_rules/score_cards.py` approves from `agreement * grounding >= 0.8`. Saved keyword results contain **3 wrong majority answers among 7 auto-approved questions**; saved vector results contain **2 among 9**. Vector questions Q04 and Q05 have confidence 1.00 while marked incorrect against gold.

Quote presence proves textual grounding, not that a clause applies to the requested room, annex or building type. The logistic model is evaluated but does not control the approval decision. Keep the automatic decision experimental; introduce explicit applicability/version checks and expert approval state before cards enter the building engine.

### 2. The exported snapshot cannot run at its current location — high

`02_Code/src/rhino/nomad_core.py` sets `ROOT` to `C:\Bhavini\AI\ADs\nomad`; the launcher uses that location too. Many other scripts use `Path(__file__).resolve().parents[2]`, which now resolves to `02_Code`, then expect old siblings such as `data`, `results`, `eval` and `rules`. The actual snapshot stores results and rules in numbered sibling folders.

The snapshot README explicitly says datasets, external repositories and the compiled rulebook were omitted. A simple path replacement will therefore not restore the entire application. Add one configured path model, document required assets and provide a small runnable fixture.

### 3. Browser runtime packaging is incomplete — high

`04_Website/py/worker.js` loads `pyodide.js` and `python_stdlib.json`; neither exists in that directory. The snapshot does include the browser engine source. All **14 uniquely matched Python modules** in `py/src/*.txt` are byte-identical to their Python source counterparts, which is good evidence against current source drift. It does not establish that the standalone page runs.

### 4. Rule cards are not the executable source of truth — high

The root cards use `check/value/unit/quote/page/applies_to`. The snapshot cards use `rule_id/parameter/operator/source/...`. The building checks largely apply hard-coded constants rather than loading a versioned, approved card library. Editing or approving a JSON card does not necessarily change the executable check.

The snapshot review queue still flags the corridor card for failed quote/value checks. `build_rules.py` also describes the 2.40 m card as `not used yet`, while current `flags.py` uses 2.40 m. Generate rule parameters from approved cards or add explicit consistency checks and rule-version identifiers.

### 5. Gold evaluation overstates behavioral coverage — medium/high

`02_Code/src/eval/run_golden.py` compares a hard-coded answer table to gold and searches for an expected literal in source. Its reported 100% answer accuracy does not demonstrate correct behavior on boundary geometry, current `plan3` logic, conditional applicability or end-to-end verdicts. Citation matching extracts an article number rather than checking the complete source identity.

Keep this as a traceability check. Add executable boundary and counterexample cases for the active engine, including missing evidence and repeated requests.

### 6. Daylight evidence has limited domain coverage — high for interpretation

The root prediction table has 1,376 shops; only **57 (4.1%)** carry `in_training_range = 1`. The adapter's separate saved run reports 211 of 1,650 (12.8%). These are different pipelines/populations. Per-feature range inclusion also does not guarantee adequate training support for their combinations.

The root feature builder explicitly approximates individual shops using whole-building rectangle dimensions, assumed height and glazing. Predictions are screening estimates. Preserve assumptions and coverage flags in downstream decisions; validate against measured shop geometry before interpreting city totals as reliable capacity.

### 7. The two daylight integrations use different targets — medium/high

Root `predict_shops.py` derives lit depth from sensor values and `daylight_thresholds.json`. Snapshot `bars_daylight.py` trains from `share_df2` (DF >= 2%) and then multiplies by depth. `plan3.py` also describes the adapter output as a 2% target. Both can be deterministic, but they are not interchangeable measurements. Version the target, weather data, model inputs and threshold with each prediction.

### 8. Setup and dependency declarations need repair — medium

`check_setup.py` can print that `python-dotenv` is missing and then crash importing it if `.env` exists. It does not return a failing process exit code when checks fail. Its `sys.prefix != sys.base_prefix` test recognizes venv-style activation but can incorrectly reject a Conda environment. An absolute `REG_PDF` outside the repo can fail in `relative_to(ROOT)`.

The starter requirements omit `geopandas` and `shapely` used by its Catastro script. Snapshot requirements omit directly used packages such as NumPy, SciPy, Pillow, OpenCV, PyTorch, XGBoost, pyproj, python-pptx, IfcOpenShell and trimesh; some may arrive transitively, but this is not a reproducible declaration. Separate base, geospatial, model-training, export and Rhino requirements.

### 9. Experiment resume/scoring can mix configurations — medium

`draft_cards.py` resumes by question/run/provider/model but does not include retrieval mode, source PDF version, prompt version or `--k`. Changing retrieval without `--fresh` can skip the intended new experiment. `score_cards.py` takes the last successful question/run record without filtering provider/model/retrieval. Store a run manifest and score an explicit run directory.

`parse_card()` parses JSON and coerces values but does not validate the full card schema, allowed check, required quote, unit or scope. `same_card()` ignores units and applicability. The reported accuracy is therefore narrower than full rule-card correctness.

### 10. Geometry and mutable state need targeted tests — medium

`flags.inside_card()` and `plan3` containment logic check room vertices with a tolerance. For concave outlines, all vertices can be inside while an edge crosses outside. Use complete polygon containment/intersection when validating final layouts.

`plan3.set_own()` compares only plan IDs, so edited geometry under the same IDs can be ignored in a persistent worker. Generator configuration and caches are mutable module globals. Most are reset in `iterations()`, but this should be tested with A/B/A requests and mode switches before concurrent server use.

`plan3._lit_share()` and its caller treat zero lit depth as false, skipping the daylight check. Other paths use `shop.get('lit_depth') or default`, replacing zero with the default. Distinguish a measured zero from missing data.

## What the saved results support

| Experiment | Saved result | Interpretation |
|---|---|---|
| Root daylight holdout | 50 variants; 40 train / 10 test; model R² 0.802, MAE 0.293; baseline R² 0.654, MAE 0.444 | Promising performance on a small simulation sample. |
| Root daylight five-fold CV | R² 0.739; MAE 0.375 | More informative than one ten-case holdout; still limited to the synthetic parameter distribution. |
| Keyword rule retrieval | 23/50 drafts correct; 74% grounded | Grounding is substantially higher than correctness. |
| Vector rule retrieval | 38/50 correct; 100% grounded | Better retrieval, with remaining applicability errors. |
| Vector trust classifier | Accuracy 0.76, baseline 0.76 | No demonstrated accuracy gain over the majority-class baseline in this saved run. |
| Snapshot plan reader, known scale | Median IoU 0.928; median area error 0.046 on 180 plans | Good result on that evaluation set; does not generalize automatically to arbitrary scans. |
| Snapshot plan reader, estimated scale | Median IoU 0.231; median scale error 0.542 | A known dimension is a critical input. |
| Snapshot golden set | 16 questions; saved answer accuracy 1.0 | Source-literal consistency evidence, not comprehensive engine validation. |

Some snapshot generation results are explicitly from older versions: `compare_v2.json` still records failing flats shown (13 real, 11 test), while later project notes describe further fixes and v3. Do not combine historical totals into a single current performance claim.

The root gold set still contains a 20 m² living/dining/kitchen answer, while snapshot project notes mark the corresponding clause as not in force. This is an internal version/scope conflict requiring source reconciliation, not a legal conclusion from this review. Likewise, the root 2.50 m question describes general habitable rooms, whereas project instructions specify 2.40 m for shop conversion; make those scopes explicit rather than replacing values indiscriminately.

## Recommended implementation order

1. Centralize paths and document the snapshot's omitted inputs; make `check_setup.py` report accurately and exit nonzero on failure.
2. Establish one versioned rule schema with quote provenance, applicability and explicit expert approval; bind the active checks to it.
3. Separate run directories and manifests for retrieval, scoring, models and generated layouts.
4. Add a small representative fixture and meaningful behavioral checks for the active generator, rule boundaries, zero daylight, concave geometry and request-state isolation.
5. Reconcile daylight target definitions and propagate input assumptions and domain flags into reports.
6. Restore browser runtime packaging, dependency groups and a reproducible build; preserve the currently matching source copies through generation.
7. Refresh the root README and label saved results by pipeline/model/rule version and dataset.

No source code or existing experiment outputs were changed during this review. Added this analysis, a file inventory, and an AI-use log entry.
