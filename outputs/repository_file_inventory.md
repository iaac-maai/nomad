# Repository file inventory

Text files were read for inventory and static patterns. Binary assets were inventoried, not visually verified.

| File | Bytes | Notes |
|---|---:|---|
| .env.example | 254 | Text; 10 lines |
| .gitignore | 98 | Text; 10 lines |
| AGENTS.md | 3106 | Text; 50 lines |
| check_setup.py | 2303 | Text; 51 lines; Run this first: python check_setup.py |
| README.md | 1808 | Text; 49 lines |
| requirements.txt | 82 | Text; 9 lines |
| .vscode\settings.json | 176 | Text; 5 lines; JSON parses |
| Bhavini_NOMAD Files\README.md | 2734 | Text; 34 lines; original-machine path |
| Bhavini_NOMAD Files\01_Project_plan\CLAUDE.md | 38187 | Text; 317 lines |
| Bhavini_NOMAD Files\01_Project_plan\README.md | 645 | Text; 9 lines |
| Bhavini_NOMAD Files\01_Project_plan\START_HERE.md | 2547 | Text; 38 lines |
| Bhavini_NOMAD Files\02_Code\requirements.txt | 106 | Text; 8 lines |
| Bhavini_NOMAD Files\02_Code\examples\messy_plan_145057.jpg | 21207 | Binary/reference asset |
| Bhavini_NOMAD Files\02_Code\examples\messy_plan_145057.json | 129 | Text; 10 lines; JSON parses |
| Bhavini_NOMAD Files\02_Code\examples\own_plan_example.dxf | 2794 | Binary/reference asset |
| Bhavini_NOMAD Files\02_Code\examples\README.md | 773 | Text; 15 lines |
| Bhavini_NOMAD Files\02_Code\examples\test_plan_145057.json | 129 | Text; 10 lines; JSON parses |
| Bhavini_NOMAD Files\02_Code\examples\test_plan_145057.png | 35531 | Binary/reference asset |
| Bhavini_NOMAD Files\02_Code\src\README.md | 1799 | Text; 18 lines |
| Bhavini_NOMAD Files\02_Code\src\ai\generate_plans.py | 13474 | Text; 284 lines; Nomad - plans from NOMAD's plan AI (src/ai/train_plan.py), turned into real plans and checked like every library plan. |
| Bhavini_NOMAD Files\02_Code\src\ai\plan_data.py | 3133 | Text; 67 lines; Nomad - training set for NOMAD's plan AI: real flats as pictures, for a model that fills a flat's space with rooms. |
| Bhavini_NOMAD Files\02_Code\src\ai\train_plan.py | 6302 | Text; 134 lines; Nomad - train NOMAD's plan AI: a U-Net that fills a flat's space with rooms (our own code, PyTorch). |
| Bhavini_NOMAD Files\02_Code\src\app\add_deck_slides.py | 35256 | Text; 562 lines; Add Bhavini's NOMAD slides to the team deck, in its design language, one slide per stage (4 slides). |
| Bhavini_NOMAD Files\02_Code\src\app\build_site.py | 21682 | Text; 358 lines; Nomad - Stage 8: the data behind the NOMAD website (site/), gathered from NOMAD's own result files, nothing typed in. |
| Bhavini_NOMAD Files\02_Code\src\app\nomad_web.py | 7621 | Text; 125 lines; Nomad - the website's engine: NOMAD's own pipeline for one shop and the user's requirements, run in the browser |
| Bhavini_NOMAD Files\02_Code\src\app\refresh_outcomes.py | 7172 | Text; 130 lines; Nomad - rebuild the results page's data files from our outcomes (results/, docs/, book/). |
| Bhavini_NOMAD Files\02_Code\src\app\value.py | 4273 | Text; 77 lines; Nomad - a rough value for the homes NOMAD fits in each empty shop, from open data. |
| Bhavini_NOMAD Files\02_Code\src\app\viewer.html | 9616 | Text; 155 lines |
| Bhavini_NOMAD Files\02_Code\src\book\build_book.py | 11877 | Text; 185 lines; Nomad - build the lab book page (book/site/index.html) from book/experiments.json and book/figures/. |
| Bhavini_NOMAD Files\02_Code\src\book\draw_cases.py | 7801 | Text; 155 lines; Nomad - draw saved NOMAD results (results/sheets/recipes/*.json) as clean plans and 3D views, in the colour |
| Bhavini_NOMAD Files\02_Code\src\book\make_figures.py | 22682 | Text; 442 lines; Nomad - draw the lab book's figures from our result files (nothing typed by hand). |
| Bhavini_NOMAD Files\02_Code\src\building\catastro_buildings.py | 3949 | Text; 87 lines; Nomad - real Barcelona buildings from the Catastro (Dirección General del Catastro, INSPIRE Buildings, open data). |
| Bhavini_NOMAD Files\02_Code\src\building\catastro_shops.py | 9343 | Text; 144 lines; Nomad - shop outlines from the Catastro ground-floor plans, for the empty premises NOMAD could not model. |
| Bhavini_NOMAD Files\02_Code\src\building\cat_file.py | 4050 | Text; 84 lines; Nomad - the Catastro CAT file: each premises' own area and use on the ground floor, to split shared ground floors. |
| Bhavini_NOMAD Files\02_Code\src\building\clean_real_shops.py | 4419 | Text; 77 lines; Nomad - clean the real Barcelona shops before NOMAD uses them (as clean_dataset.py does for the Swiss shops). |
| Bhavini_NOMAD Files\02_Code\src\building\eval_read_plan.py | 4276 | Text; 80 lines; Nomad - grade the plan reader on the test plans with known answers (data/datasets/test_plans). |
| Bhavini_NOMAD Files\02_Code\src\building\existing_core.py | 2470 | Text; 52 lines; Nomad - the building's existing common parts on the ground floor (portal, stair, lift), for the real shops. |
| Bhavini_NOMAD Files\02_Code\src\building\finetune_scans.py | 9074 | Text; 188 lines; Nomad - Exp 1 next step: fine-tune the wall model (floorplan-to-3d, MIT; ResNet34-UNet, segmentation-models-pytorch) |
| Bhavini_NOMAD Files\02_Code\src\building\make_cubicasa_test.py | 6551 | Text; 129 lines; Nomad - Exp 1 on real scans: turn the CubiCasa5K test split into a test set like data/datasets/test_plans. |
| Bhavini_NOMAD Files\02_Code\src\building\make_messy_plans.py | 3982 | Text; 90 lines; Nomad - make "messy" copies of the test plans, closer to a real scanned drawing. |
| Bhavini_NOMAD Files\02_Code\src\building\read_plan.py | 14743 | Text; 295 lines; Nomad - Stage 4: read a floor-plan drawing (PNG / JPG / PDF) into a shell the generator can use. |
| Bhavini_NOMAD Files\02_Code\src\building\read_plan_image.py | 2981 | Text; 62 lines; Nomad - Stage 4 (first test): read a floor-plan IMAGE (png/jpg) into walls, doors and windows. |
| Bhavini_NOMAD Files\02_Code\src\building\real_shops.py | 7005 | Text; 112 lines; Nomad - NOMAD shells for Barcelona's real empty shops, from the Catastro buildings (catastro_buildings.py), the MUC |
| Bhavini_NOMAD Files\02_Code\src\building\render_test_plans.py | 4914 | Text; 89 lines; Nomad - make test plans with known answers for the plan reader. |
| Bhavini_NOMAD Files\02_Code\src\building\run_real_shops.py | 5257 | Text; 86 lines; Nomad - NOMAD (zoning + Stage 5 check + Stage 6 layouts) on Barcelona's real empty shops. |
| Bhavini_NOMAD Files\02_Code\src\check\avoid.py | 6336 | Text; 94 lines; Nomad - "avoid" as an answer: which empty shops should NOT become homes, and why (review of 29 Oct 2026). |
| Bhavini_NOMAD Files\02_Code\src\check\city_runs.py | 5829 | Text; 112 lines; Nomad - homes for the whole city, for the policy-maker view: every candidate shop and whole building run through NOMAD. |
| Bhavini_NOMAD Files\02_Code\src\check\flags.py | 14722 | Text; 252 lines; Nomad Stage 5: flags on the plan. Plain Python (runs in Grasshopper's IronPython 2.7 and in Python 3). |
| Bhavini_NOMAD Files\02_Code\src\check\README.md | 460 | Text; 7 lines |
| Bhavini_NOMAD Files\02_Code\src\check\run_flags.py | 2843 | Text; 52 lines; Nomad Stage 5: run the flags (src/check/flags.py, the same code NOMAD.gh uses) on all 180 cleaned shops. |
| Bhavini_NOMAD Files\02_Code\src\collect\build_rulebook.py | 4486 | Text; 105 lines; Nomad - Step 1 final: merge every source file into ONE rulebook. |
| Bhavini_NOMAD Files\02_Code\src\collect\fetch_bcn_guide.py | 2644 | Text; 61 lines; Nomad - Step 1e (part): Ajuntament de Barcelona guide for changing a local into housing |
| Bhavini_NOMAD Files\02_Code\src\collect\fetch_catalonia.py | 7573 | Text; 153 lines; Nomad - Step 1c: Catalan rules, from the consolidated PDFs of the Portal Jurídic de Catalunya |
| Bhavini_NOMAD Files\02_Code\src\collect\fetch_cte_db.py | 10845 | Text; 243 lines; Nomad - Step 1b: download the CTE technical documents (DB-HS, SUA, SI, HR, HE) |
| Bhavini_NOMAD Files\02_Code\src\collect\fetch_national.py | 3381 | Text; 84 lines; Nomad - Step 1a: download Spain's national laws from the BOE open-data API |
| Bhavini_NOMAD Files\02_Code\src\collect\fetch_pgm.py | 10602 | Text; 202 lines; Nomad - Step 1d: PGM (Pla General Metropolità) documents for Barcelona, from the |
| Bhavini_NOMAD Files\02_Code\src\collect\ocr_pgm.py | 3173 | Text; 75 lines; Nomad - Step 1d (OCR): make searchable copies <name>.ocr.pdf of the scanned RPUC documents. |
| Bhavini_NOMAD Files\02_Code\src\daylight\bars_daylight.py | 9409 | Text; 165 lines; Nomad - Bars's daylight model (Experiment 1, github.com/iaac-maai/nomad) applied to NOMAD's real Barcelona shops. |
| Bhavini_NOMAD Files\02_Code\src\eval\analyse_swiss_dwellings.py | 4343 | Text; 65 lines; Nomad - analyse the rule test on Swiss Dwellings (output of check_swiss_dwellings.py). |
| Bhavini_NOMAD Files\02_Code\src\eval\check_resplan.py | 4031 | Text; 82 lines; Nomad - second rule test: ResPlan (17,000 residential plans, CC BY 4.0, github.com/m-agour/ResPlan). |
| Bhavini_NOMAD Files\02_Code\src\eval\check_swiss_dwellings.py | 10079 | Text; 185 lines; Nomad - test the rulebook on real floor plans: Swiss Dwellings v3.0.0 (Zenodo 7788422, CC BY 4.0). |
| Bhavini_NOMAD Files\02_Code\src\eval\run_golden.py | 7246 | Text; 126 lines; Nomad - Stage 9: score NOMAD on the golden set (eval/golden_set.csv, 16 questions, every answer checked word for |
| Bhavini_NOMAD Files\02_Code\src\generate\better.py | 13381 | Text; 255 lines; Nomad Stage 6: better plans by the smallest intervention (plain Python: Grasshopper + Python 3). |
| Bhavini_NOMAD Files\02_Code\src\generate\building.py | 15136 | Text; 245 lines; Nomad - whole buildings: an empty warehouse (nau), commercial or office building turned into homes. |
| Bhavini_NOMAD Files\02_Code\src\generate\clean_dataset.py | 5322 | Text; 101 lines; Nomad - clean Swiss Dwellings into the inputs the floor-plan generator needs. |
| Bhavini_NOMAD Files\02_Code\src\generate\compare_v2.py | 4854 | Text; 89 lines; Nomad - old generator (layout.py + better.py) vs plan generator v2 (plan2.py), on every test shop and a sample of real |
| Bhavini_NOMAD Files\02_Code\src\generate\draw_buildings.py | 5347 | Text; 94 lines; Nomad - lab book figures and numbers for whole buildings (src/generate/building.py, E30). |
| Bhavini_NOMAD Files\02_Code\src\generate\draw_crits.py | 4006 | Text; 67 lines; Nomad - lab book figures for E32 (the 29 Oct crits): AMB, daylight zones and real lit depth, shared-space homes. |
| Bhavini_NOMAD Files\02_Code\src\generate\draw_furniture.py | 4355 | Text; 79 lines; Nomad - lab book figures for E28: real flats furnished and checked (furnish.py), your own plan read from a DXF |
| Bhavini_NOMAD Files\02_Code\src\generate\draw_layouts.py | 4116 | Text; 83 lines; Nomad - draw the layouts NOMAD makes for a few shops, side by side, to judge them by eye. |
| Bhavini_NOMAD Files\02_Code\src\generate\draw_plan3.py | 4242 | Text; 75 lines; Nomad - draw the v3 layouts (real flats, stretched) for a few shops: rooms in the E05 colours, the lobby / hall / |
| Bhavini_NOMAD Files\02_Code\src\generate\draw_samples.py | 2416 | Text; 42 lines; Draw generated plans (results/generation/sample_plans.json) as one PNG contact sheet, top view. |
| Bhavini_NOMAD Files\02_Code\src\generate\furnish.py | 23210 | Text; 467 lines; Nomad - furnish a fitted flat and check it (after Finch: furniture with clearance zones, clashes flagged). |
| Bhavini_NOMAD Files\02_Code\src\generate\layout.py | 20735 | Text; 440 lines; Nomad floor-plan generator: a shell (shop outline + façade) and a unit mix -> a housing layout. |
| Bhavini_NOMAD Files\02_Code\src\generate\learn_room_programs.py | 3676 | Text; 66 lines; Nomad - learn room programs from real flats that pass every Nomad rule (Swiss Dwellings). |
| Bhavini_NOMAD Files\02_Code\src\generate\library_fit.py | 25143 | Text; 472 lines; Nomad - fill a flat with a real plan: match, stretch, check, score (after Finch's adaptive plan library). |
| Bhavini_NOMAD Files\02_Code\src\generate\library_street.json | 987347 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\02_Code\src\generate\plan2.py | 31270 | Text; 588 lines; Nomad plan generator v2: circulation and light first, then flats, then rooms, then many scored iterations. |
| Bhavini_NOMAD Files\02_Code\src\generate\plan3.py | 40559 | Text; 702 lines; Nomad plan generator v3: real flats, stretched to fit, around a shared hall (Finch's method, the real flats' rules). |
| Bhavini_NOMAD Files\02_Code\src\generate\README.md | 514 | Text; 7 lines |
| Bhavini_NOMAD Files\02_Code\src\generate\run_better.py | 3261 | Text; 54 lines; Nomad Stage 6: v1 (the first generator), before (v2 with no building work: flats along the existing façades, |
| Bhavini_NOMAD Files\02_Code\src\generate\run_generation.py | 5471 | Text; 96 lines; Nomad - run the floor-plan generator on every clean shop shell and score the proposals. |
| Bhavini_NOMAD Files\02_Code\src\generate\run_iterations.py | 2759 | Text; 51 lines; Nomad Stage 6 demo numbers: the three 2D iterations on all 180 cleaned shops (same code as NOMAD.gh). |
| Bhavini_NOMAD Files\02_Code\src\generate\shared.py | 6834 | Text; 103 lines; Nomad - shared-space housing ("allotjaments amb espais comuns complementaris", ACEC): many small homes around shared |
| Bhavini_NOMAD Files\02_Code\src\learn\habitability.py | 12370 | Text; 202 lines; Nomad - what makes a real flat habitable: measured on the 13,444 Swiss Dwellings flats that pass every NOMAD rule. |
| Bhavini_NOMAD Files\02_Code\src\learn\habitability_summary.py | 7521 | Text; 118 lines; Nomad - the habitability rules learned from the 13,444 real flats (src/learn/habitability.py), as numbers and charts. |
| Bhavini_NOMAD Files\02_Code\src\library\build_library.py | 9688 | Text; 193 lines; Nomad - the plan library: the real flats that pass every NOMAD rule, as plan graphs ready to stretch into a shop. |
| Bhavini_NOMAD Files\02_Code\src\library\build_resplan.py | 4002 | Text; 76 lines; Nomad - ResPlan's 17,000 residential plans (CC BY 4.0, github.com/m-agour/ResPlan) added to the plan library. |
| Bhavini_NOMAD Files\02_Code\src\library\own_plans.py | 16189 | Text; 345 lines; Nomad - your own plans in the library: read a flat plan you drew, check it like every real plan, and let NOMAD use it. |
| Bhavini_NOMAD Files\02_Code\src\library\street_library.py | 3119 | Text; 57 lines; Nomad - the street-flat library: the real flats NOMAD can put along a shop's façade. |
| Bhavini_NOMAD Files\02_Code\src\model3d\export_ifc.py | 7517 | Text; 132 lines; Nomad - Stage 7 export: each layout's walls model as IFC (for BIM software) and glTF (.glb, for a web viewer). |
| Bhavini_NOMAD Files\02_Code\src\model3d\prisms.py | 3313 | Text; 69 lines; Nomad - Stage 7 outside Rhino: the walls model of a layout as plain prisms (outline, base height, height, colour). |
| Bhavini_NOMAD Files\02_Code\src\rhino\build_nomad.py | 17512 | Text; 362 lines; original-machine path; Build THE master NOMAD files (runs INSIDE Rhino 7, IronPython 2.7, then closes Rhino): |
| Bhavini_NOMAD Files\02_Code\src\rhino\build_nomad_nodes.py | 21611 | Text; 351 lines; original-machine path; Build grasshopper/NOMAD.gh as SMALL components (review of 29 Oct 2026: "a node with 15 inputs is not usable"). |
| Bhavini_NOMAD Files\02_Code\src\rhino\capture_book_views.py | 5002 | Text; 124 lines; original-machine path; Take pictures of NOMAD.gh's results for the lab book (book/figures/rhino_*.png). |
| Bhavini_NOMAD Files\02_Code\src\rhino\capture_file.py | 2507 | Text; 64 lines; original-machine path; Pictures of rhino/NOMAD.3dm as it is (opened read-only, nothing saved): the whole lab book, and the E09 / E10 rows. |
| Bhavini_NOMAD Files\02_Code\src\rhino\capture_gh.py | 2608 | Text; 70 lines; original-machine path; Screenshot of the working NOMAD.gh definition (for the presentation), in a separate Rhino that closes itself. |
| Bhavini_NOMAD Files\02_Code\src\rhino\check_licence.py | 862 | Text; 19 lines; original-machine path; Write Rhino's licence type and expiry (no serial numbers) to logs/rhino/licence_log.txt, then close Rhino. |
| Bhavini_NOMAD Files\02_Code\src\rhino\install_plugins.py | 1797 | Text; 34 lines; original-machine path; Install Grasshopper packages for Rhino 7 from .yak files in nomad/tools/rhino_plugins/ |
| Bhavini_NOMAD Files\02_Code\src\rhino\make_demo.py | 3831 | Text; 88 lines; original-machine path; NOMAD demo (Stages 4-7) in a separate Rhino, then closes it. Same code as NOMAD.gh. |
| Bhavini_NOMAD Files\02_Code\src\rhino\make_sheets.py | 3130 | Text; 72 lines; original-machine path; Make NOMAD before / after sheets in a separate Rhino (never the user's open window), then close it. |
| Bhavini_NOMAD Files\02_Code\src\rhino\nomad_core.py | 19097 | Text; 342 lines; original-machine path; NOMAD core for Rhino/Grasshopper (IronPython 2.7): where a shop comes from, and the full check. |
| Bhavini_NOMAD Files\02_Code\src\rhino\nomad_model.py | 23184 | Text; 480 lines; NOMAD Stage 7: a 3D model of each Stage 6 iteration, built in Rhino (IronPython 2.7). |
| Bhavini_NOMAD Files\02_Code\src\rhino\nomad_sheet.py | 28351 | Text; 572 lines; NOMAD before / after sheet, drawn in Rhino (IronPython 2.7) and saved as a PNG. |
| Bhavini_NOMAD Files\02_Code\src\rhino\open_nomad.py | 298 | Text; 8 lines; original-machine path; Open grasshopper/NOMAD.gh in Grasshopper (run by OPEN_NOMAD.cmd after Rhino opens rhino/NOMAD.3dm). |
| Bhavini_NOMAD Files\02_Code\src\rhino\record_experiments.py | 11108 | Text; 211 lines; original-machine path; Record every NOMAD experiment (lab book E01-E10) in THE Rhino file, rhino/NOMAD.3dm, so nothing has to be redone. |
| Bhavini_NOMAD Files\02_Code\src\rhino\redraw_demos.py | 2895 | Text; 74 lines; original-machine path; NOMAD: redraw the demos already in rhino/NOMAD.3dm with the current engine, in a separate Rhino that then closes. |
| Bhavini_NOMAD Files\02_Code\src\rhino\run_in_rhino.ps1 | 2639 | Text; 43 lines |
| Bhavini_NOMAD Files\02_Code\src\rhino\verify_experiments.py | 2604 | Text; 66 lines; original-machine path; Check that NOMAD.gh puts every saved experiment into the Rhino file, on a COPY of rhino/NOMAD.3dm |
| Bhavini_NOMAD Files\02_Code\src\rhino\verify_gh.py | 4292 | Text; 105 lines; original-machine path; Open nomad_unit_mix.gh in Grasshopper, run it, and write what the Nomad component produced |
| Bhavini_NOMAD Files\02_Code\src\rhino\verify_nodes.py | 2530 | Text; 63 lines; original-machine path; Open grasshopper/NOMAD.gh (the small-components version), set a Barcelona address, run it, and log every |
| Bhavini_NOMAD Files\02_Code\src\rhino\verify_plugins.py | 1031 | Text; 25 lines; original-machine path; List the Grasshopper plug-in libraries Rhino 7 loaded (and how many components each has). |
| Bhavini_NOMAD Files\02_Code\src\rhino\verify_zoning.py | 1369 | Text; 32 lines; original-machine path; Check, inside Rhino (IronPython 2.7), that Step 3 zoning works the way NOMAD.gh uses it. Closes Rhino. |
| Bhavini_NOMAD Files\02_Code\src\rulebook\compile_rulebook.py | 27621 | Text; 413 lines; Nomad - the rulebook as ONE book: the original official PDFs, compiled, with an index, page numbers and bookmarks. |
| Bhavini_NOMAD Files\02_Code\src\rules\build_rules.py | 8556 | Text; 132 lines; Nomad - Stage 3: the rule cards NOMAD checks, as machine-readable JSON (rules/rules.json), each tied to its |
| Bhavini_NOMAD Files\02_Code\src\sim\unit_mix.py | 6774 | Text; 128 lines; Nomad unit-mix simulation: how many dwellings of each type fit in a space, and which rules pass. |
| Bhavini_NOMAD Files\02_Code\src\zoning\amb.py | 10949 | Text; 165 lines; Nomad - the metropolitan area (AMB, 36 towns): warehouses, commercial and office buildings with no homes, and what |
| Bhavini_NOMAD Files\02_Code\src\zoning\catastro_plans.py | 5396 | Text; 86 lines; Nomad - Step 3 extra: the Catastro ground-floor plan of every empty premises' parcel. |
| Bhavini_NOMAD Files\02_Code\src\zoning\catastro_site.py | 5045 | Text; 95 lines; Nomad - the building of every empty premises, for the website (step 3 card: plans by floor, units, 3D). |
| Bhavini_NOMAD Files\02_Code\src\zoning\warehouses.py | 7364 | Text; 117 lines; Nomad - whole buildings that could become homes: warehouses (naus), commercial and office buildings with no homes. |
| Bhavini_NOMAD Files\02_Code\src\zoning\zoning.py | 10401 | Text; 170 lines; Nomad - Step 3 (Exp 5): the urban zoning of every empty ground-floor premises in Barcelona. |
| Bhavini_NOMAD Files\03_Rhino_Grasshopper\NOMAD.3dm | 51075314 | Binary/reference asset |
| Bhavini_NOMAD Files\03_Rhino_Grasshopper\NOMAD.gh | 10952 | Binary/reference asset |
| Bhavini_NOMAD Files\03_Rhino_Grasshopper\OPEN_NOMAD.cmd | 276 | Text; 4 lines; original-machine path |
| Bhavini_NOMAD Files\03_Rhino_Grasshopper\README.md | 4072 | Text; 60 lines; original-machine path |
| Bhavini_NOMAD Files\04_Website\index.html | 220737 | Text; 2451 lines |
| Bhavini_NOMAD Files\04_Website\py\worker.js | 1860 | Text; 34 lines |
| Bhavini_NOMAD Files\04_Website\py\src\better.txt | 13381 | Text; 255 lines |
| Bhavini_NOMAD Files\04_Website\py\src\building.txt | 15136 | Text; 245 lines |
| Bhavini_NOMAD Files\04_Website\py\src\flags.txt | 14722 | Text; 252 lines |
| Bhavini_NOMAD Files\04_Website\py\src\furnish.txt | 23210 | Text; 467 lines |
| Bhavini_NOMAD Files\04_Website\py\src\layout.txt | 20735 | Text; 440 lines |
| Bhavini_NOMAD Files\04_Website\py\src\library_fit.txt | 25143 | Text; 472 lines |
| Bhavini_NOMAD Files\04_Website\py\src\library_street.json | 987347 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\04_Website\py\src\nomad_core.txt | 19097 | Text; 342 lines; original-machine path |
| Bhavini_NOMAD Files\04_Website\py\src\nomad_model.txt | 23184 | Text; 480 lines |
| Bhavini_NOMAD Files\04_Website\py\src\nomad_web.txt | 7621 | Text; 125 lines |
| Bhavini_NOMAD Files\04_Website\py\src\own_plans.txt | 16189 | Text; 345 lines |
| Bhavini_NOMAD Files\04_Website\py\src\plan2.txt | 31270 | Text; 588 lines |
| Bhavini_NOMAD Files\04_Website\py\src\plan3.txt | 40559 | Text; 702 lines |
| Bhavini_NOMAD Files\04_Website\py\src\prisms.txt | 3313 | Text; 69 lines |
| Bhavini_NOMAD Files\04_Website\py\src\shared.txt | 6834 | Text; 103 lines |
| Bhavini_NOMAD Files\05_Lab_book\experiments.json | 63137 | Text; 859 lines; JSON parses |
| Bhavini_NOMAD Files\05_Lab_book\README.md | 753 | Text; 16 lines |
| Bhavini_NOMAD Files\05_Lab_book\figures\e01_rulebook_pieces.png | 95760 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e02_pass_by_bedrooms.png | 20047 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e02_rule_pass_rates.png | 60964 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e03_dataset_cleaning.png | 39078 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e04_room_programs.png | 39551 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e05_generated_plans.png | 425407 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e05_generated_plans_3d.png | 170556 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e05_generation_by_mix.png | 46335 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e06_first_reading_test.png | 80114 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e06_reader_accuracy.png | 37107 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e06_test_plan_clean_messy_read.png | 129974 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e07_readers_side_by_side.png | 179855 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e07_reader_comparison.png | 61324 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e08_flags_as_it_is.png | 327384 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e08_sheet_deep_warehouse_NO.png | 77736 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e08_sheet_large_PARTLY.png | 95333 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e08_sheet_read_plan_PARTLY.png | 117169 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e08_sheet_shop_YES.png | 119834 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e09_before_after_chart.png | 40698 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e09_narrow_NO.png | 102530 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e09_patio_before_after.png | 178452 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e09_plan_drawing.png | 78068 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e09_yes_no_change.png | 75435 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e10_board_large.png | 512197 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e10_board_no.png | 145426 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e10_board_patio.png | 165505 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e10_board_plan_drawing.png | 136994 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e10_board_yes.png | 120153 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e10_homes_chart.png | 30271 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e11_walls_patio.png | 68960 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e11_walls_plan_drawing.png | 295503 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e11_walls_yes.png | 377437 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e12_zoning_by_key.png | 25020 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e12_zoning_map.png | 623247 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e16_shells_check.png | 155345 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e17_report_page.png | 188295 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e23_layouts_new.png | 476460 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e23_layouts_old.png | 505882 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e24_reached.png | 19024 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e24_space.png | 19228 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e24_widths.png | 15709 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e25_demo_shops.png | 349586 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e25_real_shops.png | 455048 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e26_real_shops.png | 465662 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e27_street_doors.png | 357772 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e28_furniture.png | 101409 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e28_generated.png | 166430 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e28_own_plan.png | 104827 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e29_inside.png | 340038 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e30_buildings.png | 208864 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e30_candidates.png | 45872 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e32_amb.png | 139599 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\figures\e32_daylight_shared.png | 188022 | Binary/reference asset |
| Bhavini_NOMAD Files\05_Lab_book\site\index.html | 92122 | Text; 487 lines |
| Bhavini_NOMAD Files\06_Results\README.md | 611 | Text; 9 lines |
| Bhavini_NOMAD Files\06_Results\avoid\avoid.csv | 1337054 | Text; 6151 lines; 6149 data rows |
| Bhavini_NOMAD Files\06_Results\avoid\summary.json | 1695 | Text; 84 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\city\homes.csv | 242387 | Text; 4133 lines; 4131 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_page.html | 25618 | Text; 274 lines |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\by_bedrooms.csv | 159 | Text; 7 lines; 5 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\experiments.csv | 14621 | Text; 34 lines; 32 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\flags.csv | 286 | Text; 5 lines; 3 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\generation.csv | 1414 | Text; 14 lines; 12 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\github_repos.csv | 7726 | Text; 33 lines; 31 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\headline.csv | 353 | Text; 18 lines; 16 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\iterations.csv | 358 | Text; 6 lines; 4 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\plan_reading.csv | 1349 | Text; 16 lines; 14 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\resources.csv | 2241 | Text; 16 lines; 14 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\rulebook_norms.csv | 794 | Text; 24 lines; 22 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\rule_results.csv | 820 | Text; 11 lines; 9 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\stage6.csv | 289 | Text; 6 lines; 4 data rows |
| Bhavini_NOMAD Files\06_Results\dashboard\dashboard_data\stages.csv | 1700 | Text; 12 lines; 10 data rows |
| Bhavini_NOMAD Files\06_Results\daylight\lit_depth.json | 165103 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\daylight\real_shops_daylight.csv | 349697 | Text; 1652 lines; 1650 data rows |
| Bhavini_NOMAD Files\06_Results\daylight\summary.json | 401 | Text; 15 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\eval\golden_scores.csv | 2663 | Text; 18 lines; 16 data rows |
| Bhavini_NOMAD Files\06_Results\eval\golden_summary.json | 296 | Text; 15 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\figures\D0_plan_drawing_145057_p0_plan.png | 59520 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D0_plan_drawing_145057_p1_3d.png | 39044 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D0_plan_drawing_145057_p1_plan.png | 53146 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D1_shop_146519_YES_p0_plan.png | 47857 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D1_shop_146519_YES_p1_3d.png | 21028 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D1_shop_146519_YES_p1_plan.png | 65208 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D2_warehouse_154822_patio_p0_plan.png | 117517 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D2_warehouse_154822_patio_p1_3d.png | 23092 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D2_warehouse_154822_patio_p1_plan.png | 120075 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D3_large_shop_152418_p0_plan.png | 105838 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D3_large_shop_152418_p1_3d.png | 35779 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D3_large_shop_152418_p1_plan.png | 117959 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D3_large_shop_152418_p2_3d.png | 40571 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D3_large_shop_152418_p2_plan.png | 119053 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D3_large_shop_152418_p3_3d.png | 42899 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D3_large_shop_152418_p3_plan.png | 122652 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D4_warehouse_154608_NO_p0_plan.png | 104685 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D4_warehouse_154608_NO_p1_3d.png | 12406 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\D4_warehouse_154608_NO_p1_plan.png | 104685 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_messy_plan_145057_after_3d.png | 40625 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_messy_plan_145057_after_plan.png | 65286 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_messy_plan_145057_before_plan.png | 65286 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_145057_2x1bed_1x2bed_after_3d.png | 47260 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_145057_2x1bed_1x2bed_after_plan.png | 63617 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_145057_2x1bed_1x2bed_before_plan.png | 63617 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_146519_2x1bed_1x2bed_after_3d.png | 27997 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_146519_2x1bed_1x2bed_after_plan.png | 74623 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_146519_2x1bed_1x2bed_before_plan.png | 74623 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_154608_deep_2x1bed_after_3d.png | 12406 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_154608_deep_2x1bed_after_plan.png | 104685 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_154608_deep_2x1bed_before_plan.png | 104685 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_178_deep_5x1bed_2x2bed_after_3d.png | 33784 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_178_deep_5x1bed_2x2bed_after_plan.png | 58128 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_178_deep_5x1bed_2x2bed_before_plan.png | 58128 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_79_patio_2x1bed_1x2bed_after_3d.png | 30743 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_79_patio_2x1bed_1x2bed_after_plan.png | 124595 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_shop_79_patio_2x1bed_1x2bed_before_plan.png | 126168 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_test_plan_145057_after_3d.png | 40286 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_test_plan_145057_after_plan.png | 64859 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\figures\E09_test_plan_145057_before_plan.png | 64859 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\flags\summary.json | 853 | Text; 47 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\flags\verdicts.csv | 40305 | Text; 566 lines; 564 data rows |
| Bhavini_NOMAD Files\06_Results\generation\compare_v2.csv | 43788 | Text; 490 lines; 488 data rows |
| Bhavini_NOMAD Files\06_Results\generation\compare_v2.json | 1338 | Text; 69 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\generation\iterations.csv | 8781 | Text; 190 lines; 188 data rows |
| Bhavini_NOMAD Files\06_Results\generation\iterations_summary.json | 563 | Text; 36 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\generation\layouts_before.png | 505882 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\layouts_v2.png | 673329 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\layouts_v3.png | 476460 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\plan3_e28_furniture.png | 246618 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\plan3_e28_generated.png | 166430 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\plan3_e29_inside.png | 340038 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\plan3_existing.png | 261881 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\plan3_lobbies.png | 357772 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\plan3_real.png | 465662 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\plan3_swing.png | 251627 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\plan3_v3.png | 349586 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\proposals.csv | 173280 | Text; 2258 lines; 2256 data rows |
| Bhavini_NOMAD Files\06_Results\generation\README.md | 504 | Text; 8 lines |
| Bhavini_NOMAD Files\06_Results\generation\room_programs.json | 2251 | Text; 132 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\generation\sample_plans.json | 1280832 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\generation\sample_plans.png | 348027 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\generation\stage6_before_after.csv | 72662 | Text; 754 lines; 752 data rows |
| Bhavini_NOMAD Files\06_Results\generation\stage6_summary.json | 1088 | Text; 46 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\generation\summary.json | 3344 | Text; 156 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\habitability\summary.json | 7391 | Text; 421 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\habitability\units.csv | 1817559 | Text; 13446 lines; 13444 data rows |
| Bhavini_NOMAD Files\06_Results\library\library_street.json | 987347 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\library\summary.json | 714 | Text; 40 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\library\summary_resplan.json | 568 | Text; 34 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\model3d\D0_plan_drawing_145057_it1.glb | 24444 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D0_plan_drawing_145057_it1.ifc | 64187 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D1_shop_146519_YES_it1.glb | 41228 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D1_shop_146519_YES_it1.ifc | 132790 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D2_warehouse_154822_patio_it1.glb | 28104 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D2_warehouse_154822_patio_it1.ifc | 75890 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D3_large_shop_152418_it1.glb | 89240 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D3_large_shop_152418_it1.ifc | 314079 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D3_large_shop_152418_it2.glb | 124456 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D3_large_shop_152418_it2.ifc | 467786 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D3_large_shop_152418_it3.glb | 134280 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\D3_large_shop_152418_it3.ifc | 509901 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\glb_check.png | 67832 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\model3d\summary.json | 2134 | Text; 98 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\eval.csv | 29525 | Text; 362 lines; 360 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\eval_summary.json | 477 | Text; 22 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\finetune_log.csv | 853 | Text; 11 lines; 9 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\floorplan_10.plan.json | 3607 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\floorplan_10.preview.png | 28140 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\floorplan_100.plan.json | 3551 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\floorplan_100.preview.png | 27844 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\floorplan_1000.plan.json | 3961 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\floorplan_1000.preview.png | 28046 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\floorplan_2500.plan.json | 3451 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\floorplan_2500.preview.png | 27852 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\145057_read_dark.png | 140826 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\145057_read_f3d.png | 137632 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\145057_read_f3d_only.png | 137656 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\145057_read_mitunet.png | 137812 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__dark.csv | 38613 | Text; 400 lines; 398 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__dark.json | 235 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__f3d.csv | 38577 | Text; 400 lines; 398 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__f3d.json | 237 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__f3d_only.csv | 38182 | Text; 400 lines; 398 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__f3d_only.json | 237 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__mitunet.csv | 38485 | Text; 400 lines; 398 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__mitunet.json | 236 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__scans.csv | 38581 | Text; 400 lines; 398 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__scans.json | 236 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__scans_only.csv | 38571 | Text; 400 lines; 398 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_cubicasa__scans_only.json | 235 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_messy__dark.csv | 4828 | Text; 62 lines; 60 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_messy__dark.json | 235 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_messy__f3d.csv | 4822 | Text; 62 lines; 60 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_messy__f3d.json | 234 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_messy__f3d_only.csv | 4805 | Text; 62 lines; 60 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_messy__f3d_only.json | 235 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_messy__mitunet.csv | 4818 | Text; 62 lines; 60 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans_messy__mitunet.json | 234 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans__dark.csv | 4820 | Text; 62 lines; 60 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans__dark.json | 235 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans__f3d.csv | 4817 | Text; 62 lines; 60 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans__f3d.json | 234 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans__f3d_only.csv | 4818 | Text; 62 lines; 60 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans__f3d_only.json | 234 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans__mitunet.csv | 4814 | Text; 62 lines; 60 data rows |
| Bhavini_NOMAD Files\06_Results\plan_reading\compare\test_plans__mitunet.json | 235 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\plan_reading\cubicasa_previews\colorful_9448.png | 1158842 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\cubicasa_previews\high_quality_architectural_3660.png | 268880 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\cubicasa_previews\high_quality_architectural_5121.png | 203163 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\cubicasa_previews\high_quality_architectural_6123.png | 644197 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\cubicasa_previews\high_quality_architectural_7715.png | 169670 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\cubicasa_previews\high_quality_architectural_9224.png | 306681 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\from_rhino\145057.json | 808 | Text; 1 lines; JSON parses; original-machine path |
| Bhavini_NOMAD Files\06_Results\plan_reading\from_rhino\145057_read.png | 31547 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\from_rhino\messy_plan_145057.json | 801 | Text; 1 lines; JSON parses; original-machine path |
| Bhavini_NOMAD Files\06_Results\plan_reading\from_rhino\messy_plan_145057_read.png | 137632 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\from_rhino\test_plan_145057.json | 797 | Text; 1 lines; JSON parses; original-machine path |
| Bhavini_NOMAD Files\06_Results\plan_reading\from_rhino\test_plan_145057_read.png | 31547 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\plan_reading\test\145855_read.png | 5851 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\real_shops\catastro_results.csv | 85898 | Text; 539 lines; 537 data rows |
| Bhavini_NOMAD Files\06_Results\real_shops\catastro_shells.json | 204736 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\real_shops\catastro_summary.json | 458 | Text; 25 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\real_shops\cleaning_report.json | 606 | Text; 29 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\real_shops\clean_shops.csv | 2295786 | Text; 6058 lines; 6056 data rows |
| Bhavini_NOMAD Files\06_Results\real_shops\empty_shops_buildings.csv | 2077778 | Text; 6058 lines; 6056 data rows |
| Bhavini_NOMAD Files\06_Results\real_shops\nomad_results.csv | 259466 | Text; 1696 lines; 1694 data rows |
| Bhavini_NOMAD Files\06_Results\real_shops\shells_check.png | 155345 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\real_shops\summary.json | 298 | Text; 12 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\real_shops\summary_nomad.json | 552 | Text; 30 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\rule_tests\analysis.md | 3425 | Text; 61 lines |
| Bhavini_NOMAD Files\06_Results\rule_tests\resplan_summary.json | 1000 | Text; 24 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\rule_tests\resplan_units.csv | 774149 | Text; 11544 lines; 11542 data rows |
| Bhavini_NOMAD Files\06_Results\rule_tests\sd_sample.json | 1237617 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\rule_tests\sd_summary.json | 2413 | Text; 80 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\sheets\D0_plan_drawing_145057_board.png | 788516 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\sheets\D1_shop_146519_YES_board.png | 344205 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\sheets\D2_warehouse_154822_patio_board.png | 234749 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\sheets\D3_large_shop_152418_board.png | 393473 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\sheets\D4_warehouse_154608_NO_board.png | 428702 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\sheets\D5_warehouse_9569407_board.png | 1000658 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\sheets\D6_warehouse_patios_9318916_board.png | 476113 | Binary/reference asset |
| Bhavini_NOMAD Files\06_Results\value\premises_value.csv | 370466 | Text; 6151 lines; 6149 data rows |
| Bhavini_NOMAD Files\06_Results\warehouses\candidates.csv | 963796 | Text; 4825 lines; 4823 data rows |
| Bhavini_NOMAD Files\06_Results\warehouses\shells.json | 1909557 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\warehouses\test_runs.csv | 1881 | Text; 42 lines; 40 data rows |
| Bhavini_NOMAD Files\06_Results\zoning\catastro_plans.json | 374172 | Text; 26882 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\zoning\empty_premises_zoning.csv | 1722164 | Text; 6151 lines; 6149 data rows |
| Bhavini_NOMAD Files\06_Results\zoning\lookup.json | 1480906 | Text; 1 lines; JSON parses |
| Bhavini_NOMAD Files\06_Results\zoning\summary.json | 1900 | Text; 96 lines; JSON parses |
| Bhavini_NOMAD Files\07_Rules_and_evaluation\eval\golden_set.csv | 3960 | Text; 18 lines; 16 data rows |
| Bhavini_NOMAD Files\07_Rules_and_evaluation\eval\README.md | 344 | Text; 6 lines |
| Bhavini_NOMAD Files\07_Rules_and_evaluation\rules\README.md | 464 | Text; 6 lines |
| Bhavini_NOMAD Files\07_Rules_and_evaluation\rules\review.json | 230 | Text; 10 lines; JSON parses |
| Bhavini_NOMAD Files\07_Rules_and_evaluation\rules\rules.json | 14412 | Text; 386 lines; JSON parses |
| Bhavini_NOMAD Files\08_Docs_and_research\audit_2026-10-28.md | 4647 | Text; 34 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\download_checklist.md | 4287 | Text; 39 lines; original-machine path |
| Bhavini_NOMAD Files\08_Docs_and_research\finch_analysis.md | 7374 | Text; 81 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\github_repos.csv | 7728 | Text; 33 lines; 31 data rows |
| Bhavini_NOMAD Files\08_Docs_and_research\habitability_rules.md | 2642 | Text; 48 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\licences.md | 7722 | Text; 50 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\plan_datasets_2026-11-03.md | 4006 | Text; 45 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\precedents_2026-10-29.md | 6564 | Text; 58 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\proposal_warehouses.md | 3962 | Text; 63 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\review_2026-10-29.md | 8770 | Text; 103 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\sources.md | 7585 | Text; 58 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\workflow.md | 3584 | Text; 53 lines; original-machine path |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\preview_slide09.png | 153143 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\preview_slide10.png | 261955 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\preview_slide11.png | 260687 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\preview_slide12.png | 287098 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\README.md | 271 | Text; 5 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\speaker_script_bhavini.md | 4179 | Text; 53 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\talk_structure_v2.md | 2922 | Text; 21 lines |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d0_3d3.png | 80576 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d0_flags.png | 59148 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d0_it3.png | 60273 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d1_3d3.png | 65502 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d2_3d3.png | 16305 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d2_after.png | 54064 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d2_before.png | 36422 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d3_3d1.png | 28494 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d3_3d3.png | 31018 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d3_p0.png | 66063 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d3_p1.png | 65191 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d3_p2.png | 64445 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\d3_p3.png | 71877 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\e08_flags_as_it_is.png | 319829 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\e12_zoning_map.png | 623247 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\nomad_gh.png | 141694 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\read3.png | 129974 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\read_found.png | 24079 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\rh_D0_plan_drawing_145057_3d_3.png | 87930 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\rh_D0_plan_drawing_145057_walls_3.png | 92111 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\rh_D1_shop_146519_YES_walls_3.png | 75088 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\v2_d0_3d1.png | 33548 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\v2_d1_3d3.png | 23693 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\v2_d2_3d3.png | 25153 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\v2_d3_3d3.png | 39943 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\v2_d3_p0.png | 111596 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\v2_d3_p1.png | 111596 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\v2_d3_p2.png | 108996 | Binary/reference asset |
| Bhavini_NOMAD Files\08_Docs_and_research\presentation\img\v2_d3_p3.png | 123699 | Binary/reference asset |
| data\regulations\decret_141_2012.pdf | 422963 | Binary/reference asset |
| data\regulations\README.md | 1004 | Text; 17 lines |
| docs\AI_LOG.md | 2268 | Text; 17 lines |
| exp1_daylight\daylight_shops.gh | 60982 | Binary/reference asset |
| exp1_daylight\daylight_threshold.py | 2751 | Text; 59 lines; Nomad - daylight-factor thresholds for Barcelona, following the EN 17037 method. |
| exp1_daylight\daylight_thresholds.json | 289 | Text; 12 lines; JSON parses |
| exp1_daylight\daylight_v0.3dm | 33653 | Binary/reference asset |
| exp1_daylight\daylight_v0.gh | 61847 | Binary/reference asset |
| exp1_daylight\gh_read_variant.py | 2384 | Text; 57 lines |
| exp1_daylight\gh_record_result.py | 2341 | Text; 56 lines |
| exp1_daylight\make_variants.py | 2777 | Text; 74 lines; Experiment 1, step 1: make the list of factory-floor variants to simulate. |
| exp1_daylight\map_shops.py | 6336 | Text; 123 lines; Nomad - map of the predicted daylight of empty shops on top of the Catastro buildings. |
| exp1_daylight\predict_shops.py | 10437 | Text; 198 lines; Nomad - predict daylight for real Barcelona shops with the Experiment 1 model. |
| exp1_daylight\results.csv | 114184 | Text; 52 lines; 50 data rows |
| exp1_daylight\results_shops.csv | 13848 | Text; 7 lines; 5 data rows |
| exp1_daylight\shops_bcn.csv | 398776 | Text; 1378 lines; 1376 data rows |
| exp1_daylight\shops_bcn_pred.csv | 491891 | Text; 1378 lines; 1376 data rows |
| exp1_daylight\shops_from_catastro.py | 11959 | Text; 243 lines; Nomad - empty Barcelona shops (Open Data BCN census) + Catastro buildings -> shop variants CSV. |
| exp1_daylight\shops_validation.csv | 520 | Text; 7 lines; 5 data rows |
| exp1_daylight\train_daylight.py | 6864 | Text; 140 lines; Experiment 1, step 3: train the daylight predictor and compare it with the simple rule. |
| exp1_daylight\variants.csv | 2979 | Text; 52 lines; 50 data rows |
| exp2_rules\common.py | 2018 | Text; 56 lines; Shared helpers for experiment 2 (rule cards). |
| exp2_rules\draft_cards.py | 10953 | Text; 247 lines; Experiment 2, step 1: let the AI draft rule cards. |
| exp2_rules\gold_cards.csv | 1844 | Text; 11 lines; 10 data rows |
| exp2_rules\questions.csv | 1494 | Text; 12 lines; 10 data rows |
| exp2_rules\score_cards.py | 10474 | Text; 232 lines; Experiment 2, step 2: how good and how sure is the AI? |
| outputs\drafts.jsonl | 36668 | Text; 51 lines |
| outputs\exp1_importance.png | 52802 | Binary/reference asset |
| outputs\exp1_metrics.json | 267 | Text; 13 lines; JSON parses |
| outputs\exp1_pred_vs_sim.png | 70874 | Binary/reference asset |
| outputs\exp1_summary.md | 328 | Text; 10 lines |
| outputs\exp2_per_draft.csv | 8905 | Text; 53 lines; 50 data rows |
| outputs\exp2_per_question.csv | 689 | Text; 12 lines; 10 data rows |
| outputs\exp2_summary.md | 1509 | Text; 25 lines |
| outputs\shops_bcn_map.png | 233784 | Binary/reference asset |
| outputs\shops_map_catastro.png | 4285032 | Binary/reference asset |
| outputs\shops_map_catastro_zoom.png | 4113553 | Binary/reference asset |
| outputs\run_notebook\drafts.jsonl | 36668 | Text; 51 lines |
| outputs\run_notebook\exp2_per_draft.csv | 8905 | Text; 53 lines; 50 data rows |
| outputs\run_notebook\exp2_per_question.csv | 689 | Text; 12 lines; 10 data rows |
| outputs\run_notebook\exp2_summary.md | 1459 | Text; 25 lines |
| outputs\run_pdf\drafts.jsonl | 35659 | Text; 56 lines |
| outputs\run_pdf\exp2_per_draft.csv | 7228 | Text; 52 lines; 50 data rows |
| outputs\run_pdf\exp2_per_question.csv | 676 | Text; 12 lines; 10 data rows |
| outputs\run_pdf\exp2_summary.md | 1506 | Text; 25 lines |
