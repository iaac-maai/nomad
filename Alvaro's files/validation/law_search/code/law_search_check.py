"""NOMAD validation - the rule cards and the law search (Bhavini's 4_laws_and_rules/code/run_golden.py).

Reads the golden-set results already in the repo (nomad/06_Results/eval/, read only): 16 questions, each answer checked
word for word in its official text.
  Rules:  answer accuracy, citation accuracy, coverage (questions NOMAD checks at all)
  Search: BM25 keyword search over the rulebook pieces; hit@k = the right piece is in the top k; MRR = mean of 1 / rank
This is the first measured version: the search is the part to improve (see the optimisation report: vector search, RAG).

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/validation/law_search/code/law_search_check.py"
Out: validation/law_search/data/law_search_metrics.json, validation/law_search/figures/*.png
"""
import csv, json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
SRC = ROOT / "nomad" / "06_Results" / "eval"
DATA, FIG = HERE / "data", HERE / "figures"


def metrics():
    s = json.load(open(SRC / "golden_summary.json", encoding="utf-8"))
    rows = list(csv.DictReader(open(SRC / "golden_scores.csv", encoding="utf-8")))
    ranks = [int(r["search_rank"]) if r["search_rank"] not in ("", None) else None for r in rows]
    hit = {k: round(sum(1 for x in ranks if x and x <= k) / len(ranks), 3) for k in range(1, 11)}
    out = {"summary": s, "hit_at_k": hit, "ranks": {r["qid"]: rk for r, rk in zip(rows, ranks)},
           "missed_at_1": [r["qid"] for r, rk in zip(rows, ranks) if rk != 1],
           "source": "nomad/06_Results/eval (Bhavini's run_golden.py)"}
    DATA.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(DATA / "law_search_metrics.json", "w", encoding="utf-8"), indent=1)
    return out


def figures(m):
    FIG.mkdir(parents=True, exist_ok=True)
    s = m["summary"]
    fig, ax = plt.subplots(figsize=(6.5, 3.6))
    names = ["answer accuracy", "citation accuracy\n(when checked)", "coverage", "search hit@1", "search MRR"]
    vals = [s["answer_accuracy"], s["citation_accuracy_when_checked"], s["coverage"], s["search_hit@1"], s["search_mrr"]]
    ax.bar(names, vals, color=["#2b6cb0"] * 3 + ["#dd6b20"] * 2)
    for i, v in enumerate(vals):
        ax.text(i, v + .02, f"{v:.2f}", ha="center")
    ax.set_ylim(0, 1.12); ax.set_title(f"Golden set, {s['questions']} questions (blue: rule cards, orange: search)")
    ax.tick_params(axis="x", labelsize=8); fig.tight_layout(); fig.savefig(FIG / "01_golden_set.png", dpi=130); plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ks = list(m["hit_at_k"]); ax.plot([int(k) for k in ks], list(m["hit_at_k"].values()), "o-", color="#dd6b20")
    ax.set_xlabel("k (top results read)"); ax.set_ylabel("hit@k"); ax.set_ylim(0, 1.05); ax.grid(alpha=.3)
    ax.set_title("BM25 law search: the right article in the top k")
    fig.tight_layout(); fig.savefig(FIG / "02_hit_at_k.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    m = metrics(); figures(m)
    print(f"answer accuracy {m['summary']['answer_accuracy']}, hit@1 {m['hit_at_k'][1]}, MRR {m['summary']['search_mrr']}; "
          f"not first: {m['missed_at_1']}")
