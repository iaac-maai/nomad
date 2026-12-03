# Rule cards and law search: right value, right article?

Reads the golden set results (Bhavini's `4_laws_and_rules/code/run_golden.py`; in `nomad/06_Results/eval/`): 16 questions, each answer checked word for word in the official text. Rule cards: answer and citation accuracy, coverage. Search (BM25 keywords): hit@k and MRR.

## Structure

```
validation/law_search/
├── README.md                  # this page
├── code/law_search_check.py    # the check: metrics + figures
├── notebook/01_law_search.ipynb # the check run and read, step by step
├── data/law_search_metrics.json # the numbers (small, committed)
└── figures/                 # the graphs (numbers only)
    ├── 01_golden_set.png
    └── 02_hit_at_k.png
```

## How to run

From the repo root (the GPU environment has numpy, matplotlib, pandas, scikit-learn, xgboost):

```
.venv-gpu/Scripts/python "Alvaro's files/validation/law_search/code/law_search_check.py"
```

Then open `notebook/01_law_search.ipynb` (kernel: `.venv-gpu`) to see the numbers and graphs with their reading.
Inputs (read only, not changed): `nomad/06_Results/eval/golden_summary.json`, `golden_scores.csv` (in git).

## Results

| Part | Metric | Result |
|---|---|---|
| Rule cards | answer accuracy · citation accuracy · coverage | **1,0 · 1,0 · 0,94** (15 of 16 checked) |
| Search (BM25) | hit@1 · hit@5 · MRR | **0,81 · 0,94 · 0,85**; not first: G01, G04, G13 |

First measured version: the baseline any better search (vector search, RAG) must beat.

## Sources and licences

The laws: official texts (BOE, DOGC, Ajuntament), see `docs/LICENCES.md`.

## Limits and next steps

- 16 questions is small: add questions before comparing search methods.
- Next: the same golden set on a vector search, to see whether hit@1 rises.
