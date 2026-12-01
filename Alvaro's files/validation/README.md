# Validation: proving that NOMAD's models work

The checks NOMAD needs to show that each part gives the right answer: what is measured already, what is not yet, and
the steps to measure it. A part "works" only when a number on data it never saw says so, compared with a simple
baseline.

## Structure

```
validation/
└── README.md      # the validation steps for NOMAD and the metrics we get
```

Coming, when step 3 starts: `code/validate.py` (one command per check) and `output/` (numbers and graphs; local only
when they come from Catastro photos).

---

## 1. Metrics we are getting today

| Part (owner) | What is checked | Truth | Metric today |
|---|---|---|---|
| Facade drawing, `3_facade/code/facade_tools.py score` (Alvaro → Bhavini) | floors, width, columns, axis, openings per floor, balconies, ground floor | Alvaro's reference answer, Font de Canyelles 78 | **11 of 12 checks right** (miss: width 12,99 m vs 14,04 m) · **1 building only** |
| Facade height, Av. Diagonal 413 | top of the floors vs LiDAR | ICGC LiDAR facade top 30,47 m | floors end at **28,55 m** (cornice band 1,9 m); 3D city estimate (5 m + 3 m) **23,0 m: 7,5 m too low** |
| Facade scale check (`facade.py`) | Catastro width and LiDAR height agree | the two scales | must agree **within 3 %**; fails on Diagonal 415 |
| Photo screen (`facade_tools.py screen`) | is the photo usable | – | **3 of 24** app buildings passed; never checked against a person |
| Plan reader, `eval_read_plan.py` (Bhavini) | outline of a plan | 180 test plans, 398 CubiCasa scans | **IoU 0,93** (scale given); **0,61–0,71** on scans |
| Shop shapes, `eval_cuts.py` (Bhavini) | assumed shop shape | Catastro unit in the floor plans | IoU, share covered, area ratio; baseline = whole ground floor |
| Plan AI U-Net, `train_plan.py` (Bhavini) | 9 room classes per pixel | 5 % of real flats held out | weighted cross-entropy loss; mIoU (log in `train_log.csv`) |
| Law search and rule cards, `run_golden.py` (Bhavini) | value and article per question | golden set, 16 questions | answer accuracy **1,0**, coverage **0,94**, citation accuracy **1,0**, search **hit@1 0,81** |
| Annex 4 group, `test_annex4_grup.py` (Bars) | group B / C / D | hand-made test cases | **10 of 10** tests |
| Daylight XGBoost (Bars; dropped 9 Nov) | daylight factor | 50 Radiance runs | R² **0,80** on **10** unseen runs (too few to trust) |
| Layouts, `eval_matrix.py` (Bhavini) | the team's 100-point matrix | – | points per layout, 40 shops |
| Shop category (candidate / risky / not allowed) | zone answer | none yet | **not measured** |
| Green space access (Alvaro) | grade A–D, minutes to a park | official 2019 Ajuntament walking bands | **not measured** (both versions exist) |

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
| Green space access | our grade vs the official 2019 band for every address | agreement %, **MAE in minutes** | confusion matrix A–D; our minutes vs official |
| Shop category | a sample of real change-of-use cases | **recall of "not allowed"**, macro F1 | confusion matrix |
| Annex 4 group | a random sample checked by a person | accuracy | confusion matrix B / C / D / unknown |
| Plan AI U-Net (Bhavini's log, read-only copy) | per-class results | IoU per room class | train vs validation loss and mIoU per epoch |
| Wall model fine-tune (Bhavini's `finetune_log.csv`) | before vs after on the unseen test plans | IoU per class | loss curves; before / after bars |
| Daylight (if it comes back) | 5-fold cross-validation; the 5 Radiance shops | MAE in DF %, R² mean ± std | predicted vs Radiance; learning curve |
| Law search | more golden questions (16 is small) | hit@k, MRR | hit@k for k = 1…10 |
| "Keep it a shop" (10 % fewest shops in 100 m) | does the 10 % line fall at a natural break? | – | histogram with the cut |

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
3. **`validate.py facade`:** match the detector's boxes to the marked ones at IoU ≥ 0,5 → precision, recall, AP50 per
   element; threshold sweep; confusion matrix. Reads `facade.json` / `openings.json`; `facade.py` is not changed.
4. **`validate.py heights`:** heights and width vs LiDAR and the person's measures → MAE, scatter, vs 5 m + 3 m.
5. **`validate.py screen`:** a person's labels vs `screen` → confusion matrix.
6. **`validate.py green`:** our grade vs the official band → confusion matrix A–D, MAE in minutes (can be published).
7. **Team models:** learning curves and per-class IoU from copies of Bhavini's `train_log.csv` and `finetune_log.csv`.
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

- Only the numbers in section 1 exist; everything in section 2 is still to measure.
- Small truth sets (1 facade answer, 16 questions, 10 daylight runs): give a range or mean ± std, not one number.
- Truth marked by one person can be wrong; a second person on a few buildings shows how much people agree.
- Shop category, Annex 4 and "keep it a shop" have no labelled truth yet.
- Next: step 1, then `code/validate.py facade`.
