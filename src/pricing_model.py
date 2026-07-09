"""Segment-aware dynamic pricing model.

Compares a BASELINE model (property + location features only, the kind of
generic pricer most literature builds) against a TAILORED model that adds
cluster membership (typology + seasonal-behaviour segment from clustering.py)
and calendar-derived seasonal/demand features. Trains Linear Regression,
Random Forest, and XGBoost for both feature sets on an identical train/test
split, then reports the accuracy lift from segmentation + seasonality and
breaks out error by cluster to surface the luxury/sparse-data gap.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from xgboost import XGBRegressor
import shap

HERE = Path(__file__).resolve().parent.parent
PROC = HERE / "data" / "processed"
REPORTS = HERE / "reports"
REPORTS.mkdir(exist_ok=True)

TARGET = "price"


def line(t):
    print("\n" + "=" * 72)
    print(t)
    print("=" * 72)


def target_encode(train, apply_to, col, target=TARGET, min_samples=5):
    global_mean = train[target].mean()
    stats = train.groupby(col)[target].agg(["mean", "count"])
    reliable = stats.loc[stats["count"] >= min_samples, "mean"]
    return apply_to[col].map(reliable).fillna(global_mean)


def evaluate(name, y_true, y_pred):
    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae = mean_absolute_error(y_true, y_pred)
    r2 = r2_score(y_true, y_pred)
    print(f"  {name:28s} RMSE={rmse:8.2f}  MAE={mae:8.2f}  R2={r2:.3f}")
    return {"model": name, "rmse": rmse, "mae": mae, "r2": r2}


def main():
    df = pd.read_parquet(PROC / "listings_clustered.parquet")
    df = df[(df[TARGET] >= 10) & (df[TARGET] <= 3000)].copy()
    line("DATA")
    print(f"Listings: {len(df):,}")

    train_df, test_df = train_test_split(df, test_size=0.2, random_state=42)
    print(f"Train: {len(train_df):,}  Test: {len(test_df):,}")

    # neighbourhood target encoding (fit on train only, avoid leakage)
    train_df = train_df.copy(); test_df = test_df.copy()
    train_df["nb_price_enc"] = target_encode(train_df, train_df, "neighbourhood_cleansed")
    test_df["nb_price_enc"] = target_encode(train_df, test_df, "neighbourhood_cleansed")

    room_map = {"Entire home/apt": 3, "Hotel room": 2, "Private room": 1, "Shared room": 0}
    for d in (train_df, test_df):
        d["room_type_enc"] = d["room_type"].map(room_map).fillna(1)
        d["superhost_enc"] = (d["host_is_superhost"] == "t").astype(int)
        d["instant_book_enc"] = (d["instant_bookable"] == "t").astype(int)

    BASELINE_FEATS = [
        "accommodates", "bedrooms", "beds", "bathrooms_parsed", "room_type_enc",
        "latitude", "longitude", "nb_price_enc", "minimum_nights",
        "review_scores_rating", "superhost_enc", "instant_book_enc",
    ]
    TAILORED_EXTRA = [
        "cluster", "seasonal_swing_pct", "seasonal_cv",
        "summer_price_uplift", "winter_price_dip", "occupancy_rate", "peak_month",
    ]
    TAILORED_FEATS = BASELINE_FEATS + TAILORED_EXTRA

    for feats, tag in [(BASELINE_FEATS, "baseline"), (TAILORED_FEATS, "tailored")]:
        med = train_df[feats].median(numeric_only=True)
        train_df[feats] = train_df[feats].fillna(med)
        test_df[feats] = test_df[feats].fillna(med)

    y_train, y_test = train_df[TARGET], test_df[TARGET]

    results = []

    line("BASELINE MODELS (property + location only, no segment/seasonality)")
    Xtr, Xte = train_df[BASELINE_FEATS], test_df[BASELINE_FEATS]

    lr = LinearRegression().fit(Xtr, y_train)
    results.append(evaluate("Linear Regression (baseline)", y_test, lr.predict(Xte)))

    rf_base = RandomForestRegressor(n_estimators=300, max_depth=14, min_samples_leaf=3, random_state=42, n_jobs=-1).fit(Xtr, y_train)
    results.append(evaluate("Random Forest (baseline)", y_test, rf_base.predict(Xte)))

    xgb_base = XGBRegressor(n_estimators=400, max_depth=6, learning_rate=0.05, subsample=0.8,
                             colsample_bytree=0.8, random_state=42, n_jobs=-1).fit(Xtr, y_train)
    pred_xgb_base = xgb_base.predict(Xte)
    results.append(evaluate("XGBoost (baseline)", y_test, pred_xgb_base))

    line("TAILORED MODELS (+ cluster segment + seasonality + demand)")
    Xtr_t, Xte_t = train_df[TAILORED_FEATS], test_df[TAILORED_FEATS]

    lr_t = LinearRegression().fit(Xtr_t, y_train)
    results.append(evaluate("Linear Regression (tailored)", y_test, lr_t.predict(Xte_t)))

    rf_t = RandomForestRegressor(n_estimators=300, max_depth=14, min_samples_leaf=3, random_state=42, n_jobs=-1).fit(Xtr_t, y_train)
    results.append(evaluate("Random Forest (tailored)", y_test, rf_t.predict(Xte_t)))

    xgb_t = XGBRegressor(n_estimators=400, max_depth=6, learning_rate=0.05, subsample=0.8,
                          colsample_bytree=0.8, random_state=42, n_jobs=-1).fit(Xtr_t, y_train)
    pred_xgb_t = xgb_t.predict(Xte_t)
    results.append(evaluate("XGBoost (tailored)", y_test, pred_xgb_t))

    res_df = pd.DataFrame(results)
    res_df.to_csv(REPORTS / "model_comparison.csv", index=False)

    line("HEADLINE: TAILORED vs GENERIC (best model each side)")
    base_best = res_df[res_df["model"].str.contains("baseline")].sort_values("r2", ascending=False).iloc[0]
    tail_best = res_df[res_df["model"].str.contains("tailored")].sort_values("r2", ascending=False).iloc[0]
    rmse_cut = (1 - tail_best["rmse"] / base_best["rmse"]) * 100
    print(f"Best generic model:  {base_best['model']:28s} R2={base_best['r2']:.3f}  RMSE={base_best['rmse']:.2f}")
    print(f"Best tailored model: {tail_best['model']:28s} R2={tail_best['r2']:.3f}  RMSE={tail_best['rmse']:.2f}")
    print(f"RMSE reduction from segmentation + seasonality: {rmse_cut:.1f}%")
    print(f"R2 lift: {base_best['r2']:.3f} -> {tail_best['r2']:.3f}")

    line("ERROR BY CLUSTER (tailored XGBoost) — where the model struggles")
    test_df["pred"] = pred_xgb_t
    test_df["abs_err"] = (test_df["pred"] - test_df[TARGET]).abs()
    by_cluster = test_df.groupby("cluster").apply(
        lambda g: pd.Series({
            "n_test": len(g),
            "rmse": np.sqrt(mean_squared_error(g[TARGET], g["pred"])),
            "mae": g["abs_err"].mean(),
            "r2": r2_score(g[TARGET], g["pred"]) if len(g) > 1 else np.nan,
            "mean_price": g[TARGET].mean(),
        }), include_groups=False
    ).round(2)
    print(by_cluster.to_string())
    by_cluster.to_csv(REPORTS / "error_by_cluster.csv")

    line("ERROR BY CLUSTER — baseline XGBoost, same rows, for comparison")
    test_df["pred_base"] = pred_xgb_base
    by_cluster_base = test_df.groupby("cluster").apply(
        lambda g: pd.Series({
            "rmse_baseline": np.sqrt(mean_squared_error(g[TARGET], g["pred_base"])),
            "rmse_tailored": np.sqrt(mean_squared_error(g[TARGET], g["pred"])),
        }), include_groups=False
    ).round(2)
    by_cluster_base["improvement_pct"] = (1 - by_cluster_base["rmse_tailored"] / by_cluster_base["rmse_baseline"]) * 100
    print(by_cluster_base.to_string())
    by_cluster_base.to_csv(REPORTS / "error_by_cluster_comparison.csv")

    line("DEDICATED PER-CLUSTER MODELS — one XGBoost trained ONLY on each cluster's own train rows")
    print("Compared against the two GLOBAL models above, scored on the identical held-out test rows per cluster.\n")
    DEDICATED_FEATS = BASELINE_FEATS + [
        "seasonal_swing_pct", "seasonal_cv", "summer_price_uplift", "winter_price_dip",
        "occupancy_rate", "peak_month",
    ]  # same as tailored minus 'cluster' itself, which is constant within a cluster

    dedicated_rows = []
    dedicated_pred = pd.Series(index=test_df.index, dtype=float)
    for c in sorted(train_df["cluster"].unique()):
        tr_c = train_df[train_df["cluster"] == c]
        te_c = test_df[test_df["cluster"] == c]
        if len(tr_c) < 30 or len(te_c) == 0:
            print(f"  cluster {c}: too few rows to train a dedicated model (train n={len(tr_c)}) — skipped")
            continue
        model_c = XGBRegressor(n_estimators=300, max_depth=5, learning_rate=0.05, subsample=0.8,
                                colsample_bytree=0.8, random_state=42, n_jobs=-1)
        model_c.fit(tr_c[DEDICATED_FEATS], tr_c[TARGET])
        pred_c = model_c.predict(te_c[DEDICATED_FEATS])
        dedicated_pred.loc[te_c.index] = pred_c
        rmse_c = np.sqrt(mean_squared_error(te_c[TARGET], pred_c))
        r2_c = r2_score(te_c[TARGET], pred_c) if len(te_c) > 1 else np.nan
        dedicated_rows.append({"cluster": c, "n_train": len(tr_c), "n_test": len(te_c),
                                "rmse_dedicated": round(rmse_c, 2), "r2_dedicated": round(r2_c, 3)})
    dedicated_df = pd.DataFrame(dedicated_rows).set_index("cluster")
    test_df["pred_dedicated"] = dedicated_pred

    line("THREE-WAY COMPARISON PER CLUSTER: generic vs tailored (global) vs dedicated (per-segment)")
    three_way = by_cluster_base.join(dedicated_df)
    three_way["improvement_dedicated_vs_generic_pct"] = (
        1 - three_way["rmse_dedicated"] / three_way["rmse_baseline"]
    ) * 100
    three_way["improvement_dedicated_vs_tailored_pct"] = (
        1 - three_way["rmse_dedicated"] / three_way["rmse_tailored"]
    ) * 100
    print(three_way.to_string())
    three_way.to_csv(REPORTS / "three_way_comparison_by_cluster.csv")

    overall_rmse_dedicated = np.sqrt(mean_squared_error(
        test_df.dropna(subset=["pred_dedicated"])[TARGET],
        test_df.dropna(subset=["pred_dedicated"])["pred_dedicated"],
    ))
    overall_r2_dedicated = r2_score(
        test_df.dropna(subset=["pred_dedicated"])[TARGET],
        test_df.dropna(subset=["pred_dedicated"])["pred_dedicated"],
    )
    print(f"\nOverall (pooled across clusters) dedicated-model RMSE={overall_rmse_dedicated:.2f}  R2={overall_r2_dedicated:.3f}")
    print(f"Overall generic XGBoost RMSE={base_best['rmse']:.2f}  R2={base_best['r2']:.3f}")
    print(f"Overall tailored (global+cluster-feature) XGBoost RMSE={tail_best['rmse']:.2f}  R2={tail_best['r2']:.3f}")

    # ---- charts ----
    plt.figure(figsize=(7, 6))
    plt.scatter(y_test, pred_xgb_t, s=8, alpha=0.35, label="tailored")
    lims = [0, min(2000, y_test.max())]
    plt.plot(lims, lims, "r--", lw=1)
    plt.xlim(lims); plt.ylim(lims)
    plt.xlabel("actual price (AUD)"); plt.ylabel("predicted price (AUD)")
    plt.title("Tailored XGBoost — predicted vs actual")
    plt.tight_layout(); plt.savefig(REPORTS / "pred_vs_actual_tailored.png", dpi=110); plt.close()

    plt.figure(figsize=(9, 5))
    plot_df = res_df.copy()
    plot_df["family"] = plot_df["model"].str.extract(r"\((\w+)\)")
    plot_df["algo"] = plot_df["model"].str.replace(r"\s*\(\w+\)", "", regex=True)
    sns.barplot(data=plot_df, x="algo", y="r2", hue="family")
    plt.title("R2: generic vs tailored, by algorithm"); plt.ylabel("R2 (test set)")
    plt.tight_layout(); plt.savefig(REPORTS / "model_comparison_r2.png", dpi=110); plt.close()

    plt.figure(figsize=(9, 5))
    by_cluster_base[["rmse_baseline", "rmse_tailored"]].plot(kind="bar", ax=plt.gca())
    plt.title("RMSE by cluster: generic vs tailored XGBoost"); plt.ylabel("RMSE (AUD)")
    plt.tight_layout(); plt.savefig(REPORTS / "rmse_by_cluster.png", dpi=110); plt.close()

    plt.figure(figsize=(10, 5))
    three_way[["rmse_baseline", "rmse_tailored", "rmse_dedicated"]].plot(kind="bar", ax=plt.gca())
    plt.title("RMSE by cluster: generic vs global-tailored vs dedicated per-cluster model")
    plt.ylabel("RMSE (AUD)"); plt.legend(["generic (whole market)", "tailored (cluster as feature)", "dedicated (per-cluster model)"])
    plt.tight_layout(); plt.savefig(REPORTS / "three_way_rmse_by_cluster.png", dpi=110); plt.close()

    line("SHAP — feature importance for tailored XGBoost")
    explainer = shap.TreeExplainer(xgb_t)
    sample = Xte_t.sample(min(2000, len(Xte_t)), random_state=1)
    shap_values = explainer.shap_values(sample)
    mean_abs_shap = pd.Series(np.abs(shap_values).mean(axis=0), index=TAILORED_FEATS).sort_values(ascending=False)
    print(mean_abs_shap.round(2).to_string())
    mean_abs_shap.to_csv(REPORTS / "shap_feature_importance.csv")

    plt.figure(figsize=(8, 6))
    shap.summary_plot(shap_values, sample, feature_names=TAILORED_FEATS, show=False, plot_size=None)
    plt.tight_layout(); plt.savefig(REPORTS / "shap_summary_tailored.png", dpi=110); plt.close()

    print("\nSaved: model_comparison.csv, error_by_cluster.csv, error_by_cluster_comparison.csv, shap_feature_importance.csv")
    print("Saved charts: pred_vs_actual_tailored.png, model_comparison_r2.png, rmse_by_cluster.png, shap_summary_tailored.png")


if __name__ == "__main__":
    main()
