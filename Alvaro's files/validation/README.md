# Validation: proving that NOMAD's models work

The checks NOMAD needs to show that each part gives the right answer: what is measured already, what is not yet, and
the steps to measure it. A part "works" only when a number on data it never saw says so, compared with a simple
baseline.

## Structure

One folder per check, each with `README.md`, `code/` (the script), `notebook/` (the check read step by step),
`data/` (the numbers) and `figures/` (the graphs; numbers only, never a Catastro photo).

```
validation/
├── README.md         # this page: the steps and the metrics we get
├── facade/           # drawing vs a person's answer, version by version; facade height vs LiDAR     (measured)
├── plan_reader/      # outline IoU: scale given, every wall reader, the fine-tuned model             (measured)
├── law_search/       # golden set: rule-card accuracy, search hit@k and MRR                         (measured)
├── daylight/         # XGBoost re-measured: 5-fold CV, 50 vs 80 runs, the 5 real shops              (measured)
├── green_access/     # NOMAD's walk vs the Ajuntament's 2019 bands; grades v1 vs v2                 (measured)
├── plan_unet/        # room classes: loss and mIoU curves                                           (waiting for data)
├── shop_shapes/      # assumed shop outline vs the Catastro unit                                    (waiting for data)
├── photo_screen/     # usable photo: precision, recall                                              (waiting for data)
└── shop_category/    # candidate / risky / not allowed vs real cases                                (waiting for data)
```

## How to run

From the repo root, in the GPU environment (numpy, matplotlib, pandas, scikit-learn, xgboost, nbformat, nbclient):

```
.venv-gpu/Scripts/python "Alvaro's files/validation/<check>/code/<check>_check.py"
```

Each script writes its `data/*.json` and `figures/*.png`; open `notebook/01_<check>.ipynb` for the reading.

## Results of the checks (2 Dec 2026)

| Check | Key number | How it improved |
|---|---|---|
| Facade drawing | **11 of 12** checks right (Font de Canyelles 78) | 2 of 11 → 3 of 11 → 11 of 11 → 11 of 12 (a check added); 3 changes rejected because the score dropped |
| Facade height | MAE **1,65 m** vs LiDAR (11 buildings) | 3D city's 5 m + 3 m: 2,32 m |
| Plan reader | median IoU **0,93** (scale given) | scale estimated: 0,23; on scans 0,61–0,71, the fine-tuned model **did not** improve (0,62 vs 0,69) |
| Law search | hit@1 **0,81**, MRR 0,85; rule-card accuracy 1,0 | first measured version: the baseline for a better search |
| Daylight | R² **0,69 ± 0,15** (80 runs, 5-fold) | 5 real shops: MAE 0,27 → **0,18** DF points with 80 runs instead of 50 |
| Green access | **79 %** same band as the Ajuntament, 99,8 % within one | v1 → v2: 943 premises moved, 40 got a grade |

---

## 1. Metrics we are getting today

| Part (owner) | What is checked | Truth | Metric today |
|---|---|---|---|
| Facade drawing, `3_facade/code/facade_tools.py score` (Alvaro → Bhavini) | floors, width, columns, axis, openings per floor, balconies, ground floor | Alvaro's reference answer, Font de Canyelles 78 | **11 of 12 checks right** (miss: width 12,99 m vs 14,04 m) · **1 building only** |
| Facade height (`validation/facade`) | top of the floors vs LiDAR, 11 buildings | ICGC LiDAR facade top | MAE **1,65 m** (3D city 5 m + 3 m: 2,32 m); Diagonal 413: 28,55 m vs 30,47 m, 3D city 7,5 m too low |
| Facade scale check (`facade.py`) | Catastro width and LiDAR height agree | the two scales | must agree **within 3 %**; fails on Diagonal 415 |
| Photo screen (`facade_tools.py screen`) | is the photo usable | – | **3 of 24** app buildings passed; never checked against a person |
| Plan reader, `eval_read_plan.py` (Bhavini; `validation/plan_reader`) | outline of a plan | 180 test plans, 398 CubiCasa scans | **IoU 0,93** (scale given); **0,61–0,71** on scans; the fine-tuned model did not improve |
| Shop shapes, `eval_cuts.py` (Bhavini) | assumed shop shape | Catastro unit in the floor plans | IoU, share covered, area ratio; baseline = whole ground floor |
| Plan AI U-Net, `train_plan.py` (Bhavini) | 9 room classes per pixel | 5 % of real flats held out | weighted cross-entropy loss; mIoU (log in `train_log.csv`) |
| Law search and rule cards, `run_golden.py` (Bhavini) | value and article per question | golden set, 16 questions | answer accuracy **1,0**, coverage **0,94**, citation accuracy **1,0**, search **hit@1 0,81** |
| Annex 4 group, `test_annex4_grup.py` (Bars) | group B / C / D | hand-made test cases | **10 of 10** tests |
| Daylight XGBoost (Bars; dropped 9 Nov; `validation/daylight`) | daylight factor | 80 Radiance runs, 5 real shops | 5-fold R² **0,73 ± 0,13** (50 runs), **0,69 ± 0,15** (80 runs); Bars reported 0,80 on 10 runs; 5 shops MAE **0,18** DF points |
| Layouts, `eval_matrix.py` (Bhavini) | the team's 100-point matrix | – | points per layout, 40 shops |
| Shop category (candidate / risky / not allowed) | zone answer | none yet | **not measured** |
| Green space access (Alvaro; `validation/green_access`) | walking band to a park | official 2019 Ajuntament walking bands | **79 %** same band, **99,8 %** within one band (6,108 premises) |

---

## 2. The checks to add, part by part

### 2.1 The facade (first priority)

| Piece | Truth | Metric | Graph |
|---|---|---|---|
| Openings found by Grounding DINO (`facade.py`, `ask()`, threshold 0,25) | boxes a person marks with `facade_tools.py marks` on 20–30 buildings | **precision, recall and AP50 per element** (window, balcony door, door, shopfront, balcony); a box counts when IoU ≥ 0,5 | precision and recall vs threshold (0,05–0,7); confusion matrix with "missed" |
| Outlines from SAM 2 | the same elements outlined by hand on a few buildings | **mask IoU and Dice** per element, vs the box alone | IoU boxplot "box" vs "SAM 2" |
| Floor heights, facade height and width | LiDAR, Catastro width, the person's measures | **MAE and largest error in metres**, % within 0,5 m, vs the 5 m + 3 m estimate | measured vs LiDAR with the 1:1 line; error per building |
| Floors, columns, axis, opening order | `reference_answers` in `corrections.json` | share right per check, over all buildings | right / wrong bars per check |
| Photo screen | a person's usable / not usable for ~50 app buildings | **precision, recall, F1** | confusion matrix; the 25 % / 15 % / 30 % thresholds swept |
| If a segmentation model is fine-tuned (`docs/NOTES.md` Part 1) | per-pixel labels on 100–300 facades | weighted cross-entropy as loss; **IoU per class and mIoU** | train vs validation loss and mIoU per epoch; stop when validation stops improving |

**Test set rules:** split **by building**; Diagonal 413, Sortidor 4 and Font de Canyelles 78 are never used to tune;
mix styles (Eixample, post-war, glass office, Modernista). Catastro photos are **private use only**: marked boxes,
overlays and any figure drawn on a photo stay on this PC; only the numbers may be shared.

### 2.2 The rest of NOMAD

| Part | Check to add | Metric | Graph |
|---|---|---|---|
| Shop category | a sample of real change-of-use cases | **recall of "not allowed"**, macro F1 | confusion matrix |
| Annex 4 group | a random sample checked by a person | accuracy | confusion matrix B / C / D / unknown |
| Plan AI U-Net (Bhavini's log, read-only copy) | per-class results | IoU per room class | train vs validation loss and mIoU per epoch |
| Wall model fine-tune (Bhavini's `finetune_log.csv`) | before vs after on the unseen test plans | IoU per class | loss curves; before / after bars |
| Daylight (if it comes back) | more runs where the real shops are (deep, narrow, high obstruction) | MAE in DF %, R² mean ± std | as in `validation/daylight` |
| Law search | more golden questions (16 is small) | hit@k, MRR | hit@k for k = 1…10 |
| "Keep it a shop" (10 % fewest shops in 100 m): rule not used since 14 Dec 2026, it did not work well | does the 10 % line fall at a natural break? | – | histogram with the cut |

---

## 3. What "works" means (targets to agree with the team)

Our assumptions, not law; agree them **before** measuring.

| Part | Minimum |
|---|---|
| Facade openings | precision ≥ 0,8 and recall ≥ 0,8 for windows and balcony doors on held-out buildings; no element below 0,6 |
| Facade heights | MAE ≤ 0,5 m, and better than 5 m + 3 m on every test building |
| SAM 2 outlines | median mask IoU ≥ 0,8, above the box alone |
| Photo screen | recall ≥ 0,9 for "usable" |
| Any trained model | stop when validation loss stops falling; test score within one std of the validation score |

---

## 4. Steps, in order

1. **Agree the targets** of section 3 with Bhavini (facade owner) and Bars.
2. **Facade test set:** 20–30 app buildings by style; a person marks boxes (`facade_tools.py marks`). 2/3 to tune, 1/3 locked.
3. **Detector check** (new script in `validation/facade/code/`): match the detector's boxes to the marked ones at IoU ≥ 0,5 → precision, recall, AP50 per
   element; threshold sweep; confusion matrix. Reads `facade.json` / `openings.json`; `facade.py` is not changed.
4. **Heights:** done for 11 buildings (`validation/facade`); add the width and the person's measures.
5. **Photo screen** (`validation/photo_screen`): a person's labels vs `screen` → confusion matrix.
6. **Green access:** done (`validation/green_access`).
7. **Team models** (`validation/plan_unet`, `validation/shop_shapes`): learning curves and per-class IoU from copies of Bhavini's logs.
8. **Write the numbers** here (section 1) and one lab book entry per check (`lab_book/experiments.json`).
9. After 3–5: decide whether to fine-tune a facade segmentation model.

---

## 5. Sources and licences

| Source | Used for | Licence |
|---|---|---|
| scikit-learn, PyTorch, matplotlib, seaborn | metrics and graphs | BSD-style |
| Grounding DINO base, SAM 2.1 | facade detector and outlines | Apache-2.0 |
| Catastro facade photos | facade truth labels | **private use only**: labels, overlays and figures stay local; numbers only |
| ICGC LiDAR v3.1 | height truth | CC BY 4.0 |
| Open Data BCN green-space bands (2019) | green access truth | CC BY 4.0 |

## 6. Limits and next steps

- Measured: facade score and heights, plan reader, law search, daylight, green access. Section 2 lists what is still to measure.
- Small truth sets (1 facade answer, 16 questions, 80 daylight runs, 5 real shops): give a range or mean ± std, not one number.
- Truth marked by one person can be wrong; a second person on a few buildings shows how much people agree.
- Shop category and Annex 4 have no labelled truth yet. The retail rule "keep it a shop" had none either; NOMAD no longer uses it since 14 Dec 2026, because it did not work well.
  "Keep as a shop" (key `not liveable`) means something else: NOMAD could not fit a home that passes its checks there.
- Next: step 1, then the detector check in `validation/facade`.
