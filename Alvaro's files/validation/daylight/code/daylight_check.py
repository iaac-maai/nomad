"""NOMAD validation - the daylight model (Bars's Exp 4: XGBoost trained on Radiance runs; dropped from the site on 9 Nov).

Bars reported R2 0,80 on 10 unseen runs. Ten runs are too few to trust one number, so this check re-measures the same
model (his features and settings, from exp1_daylight/predict_shops.py before commit cb42307) honestly:
  - 5-fold cross-validation, mean +/- std, against a baseline (always the mean) and a linear model;
  - on the first 50 runs (version 1) and on all 80 (version 1 + the 30 runs of variants_v2): does more data help?
  - a learning curve (score vs number of runs);
  - an outside check: the 5 real shops simulated in Radiance (results_shops.csv), predicted by the old model
    (pred_mean_df, as published) and by the model retrained on 80 runs.
Target: mean daylight factor (%) of the shop floor. Data read only from Bars's files/5_daylight/output/.

Run from the repo root:  .venv-gpu/Scripts/python "Alvaro's files/validation/daylight/code/daylight_check.py"
Out: validation/daylight/data/daylight_metrics.json, validation/daylight/figures/*.png
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_validate, cross_val_predict, learning_curve
from xgboost import XGBRegressor

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[2]
SRC = ROOT / "Bars's files" / "5_daylight" / "output"
DATA, FIG = HERE / "data", HERE / "figures"
FEATURES = ["depth_m", "width_m", "floor_height_m", "wwr", "win_height_m", "sill_m", "head_m",
            "lit_facades", "obs_dist_m", "obs_height_m", "obs_angle_deg", "lit_share"]       # Bars's features
CV = KFold(n_splits=5, shuffle=True, random_state=0)


def add_features(df):                                            # as in Bars's predict_shops.py
    df = df.copy()
    df["obs_angle_deg"] = np.degrees(np.arctan2(df["obs_height_m"], df["obs_dist_m"]))
    df["lit_share"] = np.minimum(1.0, df["lit_facades"] * 2.5 * df["head_m"] / df["depth_m"])
    return df


def models():
    return {"baseline (mean)": DummyRegressor(), "linear regression": LinearRegression(),
            "XGBoost (Bars's settings)": XGBRegressor(n_estimators=400, max_depth=3, learning_rate=0.05,
                                                       subsample=0.9, colsample_bytree=0.9, random_state=0)}


def runs():
    df = add_features(pd.read_csv(SRC / "results.csv").dropna(subset=["mean_df"]))
    return df[df["id"] < 50], df


def cv_table(df):
    X, y = df[FEATURES].to_numpy(float), df["mean_df"].to_numpy(float)
    out = {}
    for name, m in models().items():
        r = cross_validate(m, X, y, cv=CV, scoring={"r2": "r2", "mae": "neg_mean_absolute_error"})
        out[name] = {"r2_mean": round(float(r["test_r2"].mean()), 3), "r2_std": round(float(r["test_r2"].std()), 3),
                     "mae_mean": round(float(-r["test_mae"].mean()), 3), "mae_std": round(float(r["test_mae"].std()), 3)}
    return out


def metrics():
    v1, all_ = runs()
    shops = add_features(pd.read_csv(SRC / "results_shops.csv"))
    xgb = models()["XGBoost (Bars's settings)"].fit(all_[FEATURES].to_numpy(float), all_["mean_df"].to_numpy(float))
    new = xgb.predict(shops[FEATURES].to_numpy(float))
    out = {"runs_v1": len(v1), "runs_all": len(all_),
           "cv_v1": cv_table(v1), "cv_all": cv_table(all_),
           "shops": [{"address": a, "radiance_df": round(float(t), 3), "old_model_df": round(float(o), 3), "new_model_df": round(float(n), 3)}
                     for a, t, o, n in zip(shops["address"], shops["mean_df"], shops["pred_mean_df"], new)],
           "bars_reported": "R2 0,80 on 10 unseen runs"}
    s = out["shops"]
    out["shops_mae_old"] = round(float(np.mean([abs(r["old_model_df"] - r["radiance_df"]) for r in s])), 3)
    out["shops_mae_new"] = round(float(np.mean([abs(r["new_model_df"] - r["radiance_df"]) for r in s])), 3)
    DATA.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(DATA / "daylight_metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out


def figures(m):
    FIG.mkdir(parents=True, exist_ok=True)
    v1, all_ = runs()
    # 1. models x data versions, R2 with std
    fig, ax = plt.subplots(figsize=(8, 3.8))
    names = list(m["cv_all"]); y = np.arange(len(names))
    for dy, key, lab, col in [(-.18, "cv_v1", f"{m['runs_v1']} runs (v1)", "#a0aec0"), (.18, "cv_all", f"{m['runs_all']} runs (v1 + v2)", "#2b6cb0")]:
        ax.barh(y + dy, [m[key][n]["r2_mean"] for n in names], .34, xerr=[m[key][n]["r2_std"] for n in names], label=lab, color=col, capsize=3)
    ax.set_yticks(y, names); ax.axvline(0, color="k", lw=.8); ax.set_xlabel("R² (5-fold cross-validation, mean ± std)")
    ax.set_title("Daylight model, 5-fold cross-validation: 50 vs 80 simulated runs"); ax.legend(fontsize=8); ax.grid(axis="x", alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "01_cv_models.png", dpi=130); plt.close(fig)
    # 2. learning curve on all runs
    X, yv = all_[FEATURES].to_numpy(float), all_["mean_df"].to_numpy(float)
    sizes, tr, va = learning_curve(models()["XGBoost (Bars's settings)"], X, yv, cv=CV, scoring="r2",
                                   train_sizes=np.linspace(.3, 1, 6), shuffle=True, random_state=0)
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.plot(sizes, tr.mean(1), "o-", label="training score"); ax.plot(sizes, va.mean(1), "o-", label="cross-validation score")
    ax.fill_between(sizes, va.mean(1) - va.std(1), va.mean(1) + va.std(1), alpha=.2, color="C1")
    ax.set_xlabel("simulated runs used for training"); ax.set_ylabel("R²"); ax.set_ylim(min(0, va.mean(1).min() - .1), 1.02)
    ax.set_title("Learning curve (XGBoost, 80 runs)"); ax.legend(fontsize=8); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(FIG / "02_learning_curve.png", dpi=130); plt.close(fig)
    # 3. predicted vs Radiance (out of fold) + the 5 real shops
    pred = cross_val_predict(models()["XGBoost (Bars's settings)"], X, yv, cv=CV)
    fig, ax = plt.subplots(figsize=(5.5, 5.5))
    ax.scatter(yv, pred, s=18, alpha=.7, label="80 variants (out of fold)")
    s = m["shops"]
    ax.scatter([r["radiance_df"] for r in s], [r["old_model_df"] for r in s], marker="s", color="#dd6b20", label=f"5 real shops, old model (MAE {m['shops_mae_old']})")
    ax.scatter([r["radiance_df"] for r in s], [r["new_model_df"] for r in s], marker="^", color="#38a169", label=f"5 real shops, 80-run model (MAE {m['shops_mae_new']})")
    hi = max(yv.max(), pred.max()) * 1.05; ax.plot([0, hi], [0, hi], "--", color="grey")
    ax.set_xlabel("Radiance mean daylight factor (%)"); ax.set_ylabel("predicted (%)"); ax.legend(fontsize=7); ax.grid(alpha=.3)
    ax.set_title("Predicted vs simulated"); fig.tight_layout(); fig.savefig(FIG / "03_predicted_vs_radiance.png", dpi=130); plt.close(fig)


if __name__ == "__main__":
    m = metrics(); figures(m)
    x1, x2 = m["cv_v1"]["XGBoost (Bars's settings)"], m["cv_all"]["XGBoost (Bars's settings)"]
    print(f"XGBoost R2 {x1['r2_mean']}+/-{x1['r2_std']} (50 runs) -> {x2['r2_mean']}+/-{x2['r2_std']} (80 runs); "
          f"5 shops MAE old {m['shops_mae_old']} new {m['shops_mae_new']}")
