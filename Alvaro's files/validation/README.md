# Validation: proving that NOMAD's models work

What the AI Methods I course (`C:\Users\Usuario\ai-methods-1-2026`, Days 1–4 and the hackathon) teaches about
**splits, losses, metrics and validation graphs**, and **where each one applies in NOMAD**: which part, what the "true
answer" is, which number to report, which graph shows it, and what to do first. A model is only "working" when a
number on data it never saw says so, compared with a simple baseline. This folder starts with this report; the code
that makes the graphs comes next, one script, step by step (section 6).

Written by Alvaro with Claude, 2 Dec 2026. Plan only: nothing here has been run yet.

## Structure

```
validation/
└── README.md      # this report: the course toolbox, where it fits in NOMAD, the step-by-step plan
```

Coming (one file per format, when the first step starts): `code/validate.py` (one command per check),
`output/` (numbers and graphs, local only when they come from Catastro photos).

---

## 1. The course toolbox in one page

| Day / notebook | Kind of task | Loss (what training minimises) | Metrics (what we report) | Graphs that justify it | Course section |
|---|---|---|---|---|---|
| Day 1 `data_cleaning_and_EDA` | Data quality | – | duplicates, % missing, outliers (percentiles) | missing-values bar, boxplots, histograms, correlation heatmap | 1.2–1.9, 2.6 |
| Day 2 `application_of_supervised_learning` — regression | Predict a number | MSE (inside the model) | **MAE, RMSE, R², MAPE**, mean ± std over 5 folds | **predicted vs actual**, error histogram, **validation curve** (train vs CV score), model comparison bars with error bars, permutation importance | 4.1–4.8 |
| Day 2 — classification | Predict a class | cross-entropy / log-loss | **accuracy, precision, recall, F1, macro F1**, ROC AUC | **confusion matrix**, ROC curve, comparison bars | 5.4–5.10 |
| Day 3 `application_of_unsupervised_learning` | Clusters, no true answer | – (K-Means minimises inertia) | **inertia, silhouette, Davies–Bouldin, Calinski–Harabasz**; **ARI** when labels exist; stability (ARI on subsamples) | **elbow plot, silhouette-vs-k, silhouette plot per cluster**, k-distance plot, PCA explained variance | 1.2, 2.1, 5.2 |
| Day 4 `01_nn_fundamentals_and_tensors` | Neural network | **MSE** (regression), **cross-entropy** (classes), BCE (yes/no) | train / val loss and accuracy per epoch | **learning curves (loss and accuracy vs epoch)**, early-stopping point, confusion matrix | 3, 4.3–4.4, 5 |
| Day 4 `02_computer_vision_opencv` | Rule-based vision | – | none yet ("checked by eye": the notebook says this is its limit) | masks, thresholds | 2, 5.2, 12 |
| Day 4 `03_object_detection_yolo_sam` | **Detection + segmentation** | box loss, class loss (YOLO) | **IoU**, **precision, recall, AP50, mAP50, mAP50-95**, **per class** | box/class loss curves, val mAP vs epoch, **per-class confusion matrix**, **threshold sweep (precision and recall vs confidence)** | 2, 7, 8, 9.2 |
| Hackathon `01_autoencoders` | Compression, anomalies | **reconstruction MSE** | val MSE; anomaly **precision, recall, ROC AUC** with a threshold at the 95th percentile of normal errors | train vs val loss, error histogram (normal vs anomaly), UMAP of the latent space | 2, 7 |

### The honest-evaluation recipe (Day 2 checklist, used every time)

1. **Split first** and lock the test set away. Split **by source** (by building, by flat, by video), never by tile or
   frame, or the same building leaks into both sides (Day 4 nb 3, checklist).
2. **Baseline**: the dumbest answer (mean, most frequent class, "whole ground floor", "5 m + 3 m"). The model must beat it clearly.
3. **Pipeline**: every preprocessing step inside it, fitted on training data only (no leakage).
4. **Cross-validation** to compare and tune; report **mean ± std**. With small data, K-fold instead of one split.
5. **Pick the metric from the cost of the mistake** (recall when missing is worse, precision when false alarms cost).
6. **Watch the curves** while training (loss and metric, train vs validation) and stop where validation is best.
7. **Test set once**, at the end, **per class**, with a confusion matrix.
8. **Threshold** chosen on validation data from the cost of each mistake, never on the test set.

---

## 2. Which metric for which question (quick reference)

| Question NOMAD asks | Type | Report | Graph |
|---|---|---|---|
| How many floors / how high / how wide? | regression | MAE (m), RMSE (m), % within tolerance | predicted vs actual, error histogram |
| Is this a window, a balcony door, a door? | detection | precision, recall, AP50 **per class** | PR curve, threshold sweep, confusion matrix |
| Which pixels are window / wall / sky? | segmentation | **IoU per class, mIoU, Dice** (pixel accuracy is misleading: walls dominate) | train/val loss curves, per-class IoU bars, overlays |
| Is this shop allowed / risky / not allowed? | classification | confusion matrix, recall of "not allowed", macro F1 | confusion matrix |
| Is this photo usable? | yes/no classification | precision, recall, F1 | confusion matrix, threshold sweep |
| Are these shops / streets / barris groups? | clustering | silhouette, ARI vs a known grouping, stability | elbow, silhouette-vs-k |
| Does the law search find the right article? | retrieval | hit@1, hit@k, MRR | hit@k curve |
| Is this facade photo unusual? | anomaly | ROC AUC, precision/recall at a threshold | error histogram by group |

**IoU and Dice** (for boxes and masks): IoU = overlap ÷ union; Dice = 2 × overlap ÷ (size A + size B). Dice is always
≥ IoU; both are 1 when perfect. Day 4 counts a box as correct when IoU ≥ 0,5 (mAP50) and averages 0,5…0,95 (mAP50-95).

---

## 3. Where it applies in NOMAD

State today: ✔ measured · ◐ partly · ✘ not measured. Owner in brackets: only **Alvaro's files** are changed here;
Bhavini's and Bars's scripts are read, and their logs can be copied and plotted.

### 3.1 The facade (step 3, now Bhavini's; the method is in `Alvaro's files/3_facade/`)

The facade is where the course applies most: it is **detection + segmentation + regression** in one pipeline, exactly
Day 4 nb 3. Today it is measured by **one person-made reference answer** (Font de Canyelles 78: 11 of 12 checks right,
`facade_tools.py score`). That is a good start but it is **one building**: not enough to say the method works.

| Piece | Task | Truth (where it comes from) | Metric | Graph | State |
|---|---|---|---|---|---|
| Grounding DINO openings (`facade.py`, `ask()`, threshold 0,25) | detection | boxes a person marks (`facade_tools.py marks` → `corrections.json`) on 20–30 buildings | **precision, recall, AP50 per class** (window, balcony door, door, shopfront, balcony); box IoU | **threshold sweep 0,05–0,7** (as Day 4 9.2), PR curve per class, confusion matrix incl. "missed" | ✘ (README: "the detector misses elements, which is the real weak link") |
| SAM 2 outlines (A25–A26) | segmentation | the same marked elements, outlined by hand on a few buildings | **mask IoU and Dice** per element; vs the box alone (baseline) | IoU boxplot "box" vs "SAM 2"; overlays (local only) | ◐ (checked by eye in A25) |
| Floors, floor heights, facade width and height | regression | LiDAR facade top; Catastro width; person's measures (`reference_answers`) | **MAE and max error in metres**; % within 0,5 m; vs baseline **5 m + 3 m per floor** | predicted vs LiDAR scatter with the 1:1 line; error per building bars | ◐ (Diagonal 413: rule 28,55 m vs LiDAR 30,47 m; city model 23,0 m) |
| Floor count, columns, axis, opening order | classification / counts | `reference_answers` | accuracy per item over all buildings; the `score` already does it per building | stacked bar "right / wrong" per check type | ◐ (1 building) |
| `screen` (is the photo usable?) | yes/no classifier with hand thresholds | a person says usable / not for ~50 app buildings | **precision, recall, F1**; confusion matrix | confusion matrix; sweep of the 25 % / 15 % / 30 % sky thresholds | ✘ (3 of 24 passed; never checked against a person) |
| If we fine-tune (NOTES.md Part 1: OneFormer on 100–300 labelled facades) | semantic segmentation | per-pixel labels (wall, window, door, balcony, shop, cornice, sky, nature) | **cross-entropy (weighted) as loss**; **mIoU + IoU per class**, Dice | **train/val loss and val mIoU per epoch** (Day 4 nb 1 4.3), early stopping, per-class IoU bars | ✘ (not started) |
| Unusual photos (hackathon) | anomaly detection | normal = photos that passed; odd = rejected ones | ROC AUC; precision/recall at the 95th-percentile threshold | error histogram normal vs odd | ✘ (idea) |

**Rules for the facade test set:** split **by building**, never by tile; the three reference buildings (Diagonal 413,
Sortidor 4, Font de Canyelles 78) are **never** used to tune; mix styles (Eixample, post-war, modern glass,
Modernista) so the score is not one style. Catastro photos are **private use only**: the labelled boxes, the overlays
and any figure drawn on a photo stay on this PC; only the **numbers** (precision, recall, MAE) may be shared.

### 3.2 Other parts of NOMAD (read from the team's code)

| Part (owner) | Task | Truth | Metric today | What the course adds | Graph |
|---|---|---|---|---|---|
| Plan AI U-Net, `Bhavini's files/7_floor_plans/code/train_plan.py` (Bhavini) | segmentation, 9 room classes | real flats (95 % train / 5 % whole flats held out) | **weighted cross-entropy** loss; **mIoU** | per-class IoU (bedroom vs hall…), confusion matrix of rooms, learning curves from `train_log.csv` | train/val loss + val mIoU vs epoch |
| Plan reader, `eval_read_plan.py` (Bhavini) | outline segmentation | 180 test plans, 398 CubiCasa scans | ✔ **IoU 0,93** (scale given), **0,61–0,71** on scans | IoU histogram, % over 0,8; same split rule | IoU histogram per plan set |
| Wall model fine-tune, `finetune_scans.py` (Bhavini) | segmentation (floor, wall, door, window) | CubiCasa train/val; test kept unseen | log in `finetune_log.csv` | per-class IoU on the test plans, before vs after fine-tuning | loss curves; before/after bars |
| Shop shapes, `eval_cuts.py` (Bhavini) | shape (segmentation-like) | Catastro unit in the floor plans | ✔ **IoU**, covered, area ratio; **baseline = whole ground floor** | already the Day 2 baseline idea; add IoU boxplot rule A/B vs baseline | IoU boxplot by rule |
| Daylight XGBoost (Bars; dropped 9 Nov) | regression (daylight factor) | 50 Radiance runs | R² 0,80 on **10** unseen runs | 10 is too few: **5-fold CV mean ± std**, learning curve, MAE in DF %; validate on the **5 simulated shops** | predicted vs Radiance, learning curve |
| Rule cards + law search, `run_golden.py` (Bhavini) | retrieval + Q&A | golden set, 16 questions | ✔ answer accuracy 1,0, coverage 0,94, citation 1,0, **hit@1 0,81**, MRR | more questions (16 is small); hit@k curve | hit@k for k = 1…10 |
| Layout scoring, `eval_matrix.py` (Bhavini) | scoring, not a model | the team's 100-point matrix | points per layout, 40 shops | distribution and per-item pass rate | histogram of points |
| Shop category (candidate / risky / not allowed) | classification by rules | **none yet**: would need real change-of-use cases | ✘ | a small labelled sample → confusion matrix; **recall of "not allowed"** is the number that matters | confusion matrix |
| Annex 4 group (Bars, `annex4_grup.py`) | classification B / C / D | hand-checked buildings | ✔ 10/10 unit tests | a random sample checked by a person → accuracy and confusion B/C/D/unknown | confusion matrix |
| "Keep it a shop" (10 % fewest shops in 100 m) | threshold on a count | – | – | Day 3 clustering of street life as a check: does the 10 % line fall at a natural break? | histogram with the cut; elbow / silhouette |
| Green space access (`Alvaro's files/8_report_and_city/green_space_access/`) | network distance, grades A–D | official 2019 Ajuntament walking bands (`baseline` command) | ✘ (two versions exist) | **agreement** between our grade and the official band: confusion matrix A–D; **MAE in minutes** | confusion matrix; scatter our minutes vs official |
| Housing prices (`Alvaro's files/8_report_and_city/housing_prices/`) | data, no model | the official series | – | Day 1 checks only: missing values, outliers, cross-check of two sources (e.g. Generalitat vs Open Data BCN) | scatter source A vs B per barri |

---

## 4. The graphs, and the code that makes each one

All are in scikit-learn / matplotlib / Ultralytics, as in the course.

| Graph | Proves | Code (course pattern) |
|---|---|---|
| Learning curves: train vs val **loss** per epoch | it learns and does not overfit; where to stop | log `train_loss`, `val_loss` each epoch, `history.plot()` (Day 4 nb 1, 4.3) |
| Val metric per epoch (mIoU, mAP) | it gets better, not only the loss | same log (Day 4 nb 3, 7) |
| Validation curve (score vs one setting) | the right complexity | `sklearn.model_selection.validation_curve` (Day 2, 4.5) |
| Predicted vs actual + 1:1 line | regression is unbiased | `plt.scatter(y_true, y_pred)` (Day 2, 4.7) |
| Error histogram | how big typical and worst errors are | `sns.histplot(errors)` |
| Confusion matrix | **which** mistakes happen | `ConfusionMatrixDisplay.from_predictions` (Day 2, 5.4) |
| Precision / recall vs threshold | the threshold we chose and why | loop over thresholds, IoU ≥ 0,5 matching (Day 4 nb 3, 9.2) |
| PR curve / ROC curve | quality over all thresholds | `PrecisionRecallDisplay`, `RocCurveDisplay` |
| Per-class bars (AP50, IoU) | weak classes are not hidden by the mean | bar chart of per-class values (Day 4 nb 3, 8) |
| Model comparison bars with ± std | the model beats the baseline, beyond the noise | `cross_validate`, `barh(xerr=std)` (Day 2, 4.4) |
| Elbow + silhouette vs k | the number of groups | `KMeans.inertia_`, `silhouette_score` (Day 3, 2.1) |

---

## 5. What "working okay" means for us (targets to agree with the team)

These are **our assumptions, not law and not course rules**; agree them before measuring, not after.

| Part | Minimum to say "works" |
|---|---|
| Facade openings | recall ≥ 0,8 and precision ≥ 0,8 for windows and balcony doors on held-out buildings; no class below 0,6 |
| Facade heights | MAE ≤ 0,5 m on the facade height and better than the 5 m + 3 m baseline on every test building |
| Facade outlines (SAM 2) | median mask IoU ≥ 0,8 and above the box-only baseline |
| Photo screen | recall ≥ 0,9 for "usable" (do not throw away good photos) |
| Any trained model | val loss stops falling → stop; test score within one std of the CV score |

---

## 6. Step by step: what to do first

1. **Agree the targets** of section 5 with Bhavini (facade owner) and Bars.
2. **Facade test set:** pick 20–30 app buildings by style; a person marks boxes with `facade_tools.py marks`
   (truth stays local). Split: 2/3 to tune, 1/3 locked.
3. **`validation/code/validate.py facade`** (new, Alvaro's): match detector boxes to marked boxes at IoU ≥ 0,5 →
   precision, recall, AP50 per class; **threshold sweep** of `ask()`'s 0,25; confusion matrix. Uses the existing
   `facade.json` / `openings.json` outputs, so `facade.py` is not changed.
4. **`validate.py heights`:** floor heights and facade height vs LiDAR and the person's measures → MAE, scatter, vs the
   5 m + 3 m baseline.
5. **`validate.py screen`:** a person's usable / not-usable labels vs `screen` → confusion matrix.
6. **`validate.py green`:** our grade vs the official 2019 band → confusion matrix A–D and MAE in minutes (no private data: the graphs can be published).
7. **Team models:** plot Bhavini's `train_log.csv` (plan U-Net) and `finetune_log.csv` as learning curves and per-class IoU (copies of the logs, read-only).
8. **Write the numbers** in each topic's README "Results" and one entry per check in the lab book (`lab_book/experiments.json`).
9. Only after 3–5: decide whether to **fine-tune** a facade segmentation model (NOTES.md Part 1), with loss curves and mIoU from the first epoch.

---

## 7. Sources and licences

| Source | Used for | Licence |
|---|---|---|
| AI Methods I course repo (IAAC MaAI, 2026), Days 1–4 and hackathon notebooks | the methods and metrics in sections 1, 2, 4 | MIT (repo `LICENSE`) |
| scikit-learn (metrics, cross-validation, displays) | metrics and graphs | BSD-3-Clause |
| PyTorch, matplotlib, seaborn | training logs and graphs | BSD-style |
| Ultralytics YOLO (course, Day 4 nb 3) | its `val()` metrics, if a YOLO model is trained | AGPL-3.0: check before using it in NOMAD |
| Grounding DINO base, SAM 2.1 | NOMAD's facade detector and outlines | Apache-2.0 |
| Catastro facade photos | facade truth labels | **private use only**: labels, overlays and figures stay local; numbers only |
| ICGC LiDAR v3.1 | height truth | CC BY 4.0 |
| Open Data BCN green-space bands (2019) | green access truth | CC BY 4.0 |

## 8. Limits and next steps

- **Plan only:** no number in section 3 marked ✘ has been measured yet.
- **Small truth sets:** one facade reference answer, 16 golden questions, 10 daylight test runs. Every score from small sets needs mean ± std or a range, not one number.
- **Truth made by us** (person's boxes) can be wrong; a second person on a few buildings would show how much people agree (the best a model can do).
- **Rule-based parts** (shop category, Annex 4, "keep it a shop") have no labelled truth; the confusion matrix needs real cases first.
- Next: step 1 of section 6, then `code/validate.py` with the `facade` command.
