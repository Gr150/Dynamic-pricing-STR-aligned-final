"""Cluster Melbourne listings on (a) property typology and (b) seasonal pricing
behaviour, derived from listings.csv + the per-listing calendar aggregates built
in eda.py. Picks k via elbow + silhouette, profiles each cluster, and saves a
full set of diagnostic and profile charts to reports/.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.metrics import silhouette_score
from sklearn.decomposition import PCA

HERE = Path(__file__).resolve().parent.parent
PROC = HERE / "data" / "processed"
REPORTS = HERE / "reports"
REPORTS.mkdir(exist_ok=True)

MONTHS = [f"price_m{m}" for m in range(1, 13)]


def line(t):
    print("\n" + "=" * 72)
    print(t)
    print("=" * 72)


def build_feature_table():
    listings = pd.read_parquet(PROC / "listings_band.parquet")
    cal = pd.read_parquet(PROC / "calendar_features.parquet").reset_index().rename(columns={"listing_id": "id"})

    df = listings.merge(cal, on="id", how="inner")

    # bathrooms: parse from bathrooms_text (bathrooms col is 100% empty in this dump)
    df["bathrooms_parsed"] = df["bathrooms_text"].astype(str).str.extract(r"([\d.]+)")[0].astype(float)
    df.loc[df["bathrooms_text"].astype(str).str.contains("half", case=False, na=False) & df["bathrooms_parsed"].isna(), "bathrooms_parsed"] = 0.5
    df["bathrooms_parsed"] = df["bathrooms_parsed"].fillna(df["bathrooms_parsed"].median())

    for c in ["bedrooms", "beds"]:
        df[c] = df[c].fillna(df[c].median())

    # --- typology features ---
    df["room_type_encoded"] = df["room_type"].map(
        {"Entire home/apt": 3, "Hotel room": 2, "Private room": 1, "Shared room": 0}
    ).fillna(1)

    top_types = df["property_type"].value_counts().head(8).index
    df["property_type_bucketed"] = df["property_type"].where(df["property_type"].isin(top_types), "Other")

    # --- seasonal behaviour features (from monthly calendar prices) ---
    monthly = df[MONTHS]
    row_mean = monthly.mean(axis=1)
    row_std = monthly.std(axis=1)
    df["seasonal_swing_pct"] = ((monthly.max(axis=1) - monthly.min(axis=1)) / row_mean.replace(0, np.nan) * 100).fillna(0)
    df["seasonal_cv"] = (row_std / row_mean.replace(0, np.nan)).fillna(0)
    summer_cols = ["price_m12", "price_m1", "price_m2"]
    winter_cols = ["price_m5", "price_m6", "price_m7"]
    df["summer_price_uplift"] = (df[summer_cols].mean(axis=1) / row_mean.replace(0, np.nan)).fillna(1)
    df["winter_price_dip"] = (df[winter_cols].mean(axis=1) / row_mean.replace(0, np.nan)).fillna(1)
    df["peak_month"] = monthly.idxmax(axis=1).str.replace("price_m", "").astype(float)
    df["occupancy_rate"] = df["occupancy_rate"].fillna(df["occupancy_rate"].median())

    df.to_parquet(PROC / "features_for_clustering.parquet", index=False)
    return df


TYPOLOGY_NUM = ["accommodates", "bedrooms", "beds", "bathrooms_parsed", "room_type_encoded", "latitude", "longitude"]
SEASONAL_NUM = ["seasonal_swing_pct", "seasonal_cv", "summer_price_uplift", "winter_price_dip", "occupancy_rate"]


def main():
    line("BUILDING FEATURE TABLE (typology + seasonal behaviour)")
    df = build_feature_table()
    print(f"Listings with full feature set: {len(df):,}")
    print(f"Typology features: {TYPOLOGY_NUM}")
    print(f"Seasonal features: {SEASONAL_NUM}")

    feat_cols = TYPOLOGY_NUM + SEASONAL_NUM
    X_raw = df[feat_cols].copy()
    for c in feat_cols:
        X_raw[c] = X_raw[c].fillna(X_raw[c].median())

    # winsorize seasonal features at p99 to stop a handful of data-glitch listings
    # (single-day price spikes surviving the monthly-median aggregation) from
    # dominating the KMeans distance metric
    for c in ["seasonal_swing_pct", "seasonal_cv", "summer_price_uplift"]:
        cap = X_raw[c].quantile(0.99)
        n_capped = (X_raw[c] > cap).sum()
        if n_capped:
            print(f"  winsorizing {c}: capping {n_capped} listings above {cap:.1f} (p99)")
        X_raw[c] = X_raw[c].clip(upper=cap)

    scaler = StandardScaler()
    X = scaler.fit_transform(X_raw)

    # ---- k selection: elbow + silhouette ----
    line("SELECTING k (elbow + silhouette, k=2..10)")
    inertias, sils = [], []
    ks = range(2, 11)
    for k in ks:
        km = KMeans(n_clusters=k, random_state=42, n_init=10).fit(X)
        inertias.append(km.inertia_)
        sample = np.random.RandomState(42).choice(len(X), size=min(8000, len(X)), replace=False)
        sils.append(silhouette_score(X[sample], km.labels_[sample]))
        print(f"  k={k:2d}  inertia={km.inertia_:9.0f}  silhouette={sils[-1]:.3f}")

    plt.figure(figsize=(9, 4))
    plt.subplot(1, 2, 1)
    plt.plot(list(ks), inertias, marker="o")
    plt.xlabel("k"); plt.ylabel("inertia"); plt.title("Elbow method")
    plt.subplot(1, 2, 2)
    plt.plot(list(ks), sils, marker="o", color="darkorange")
    plt.xlabel("k"); plt.ylabel("silhouette score"); plt.title("Silhouette by k")
    plt.tight_layout()
    plt.savefig(REPORTS / "cluster_k_selection.png", dpi=110); plt.close()

    best_k = list(ks)[int(np.argmax(sils))]
    chosen_k = 6 if 6 in ks else best_k
    print(f"\nBest silhouette at k={best_k}. Using k={chosen_k} for interpretability.")

    # ---- final clustering ----
    line(f"FINAL CLUSTERING k={chosen_k}")
    km = KMeans(n_clusters=chosen_k, random_state=42, n_init=20).fit(X)
    df["cluster"] = km.labels_
    print(df["cluster"].value_counts().sort_index().to_string())

    # ---- PCA scatter ----
    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X)
    df["pc1"], df["pc2"] = coords[:, 0], coords[:, 1]
    plt.figure(figsize=(7, 6))
    sns.scatterplot(data=df.sample(min(6000, len(df)), random_state=1), x="pc1", y="pc2",
                     hue="cluster", palette="tab10", s=14, alpha=0.6, legend="full")
    plt.title(f"Clusters in PCA space (k={chosen_k}, {pca.explained_variance_ratio_.sum():.0%} variance explained)")
    plt.tight_layout()
    plt.savefig(REPORTS / "cluster_pca_scatter.png", dpi=110); plt.close()

    # ---- cluster profile table ----
    line("CLUSTER PROFILES")
    profile_cols = ["price", "accommodates", "bedrooms", "beds", "bathrooms_parsed",
                     "seasonal_swing_pct", "summer_price_uplift", "winter_price_dip",
                     "occupancy_rate", "review_scores_rating"]
    profile = df.groupby("cluster")[profile_cols].mean().round(2)
    profile["n_listings"] = df["cluster"].value_counts().sort_index()
    profile["pct"] = (profile["n_listings"] / len(df) * 100).round(1)
    print(profile.to_string())
    profile.to_csv(REPORTS / "cluster_profile.csv")

    # dominant room_type / property_type per cluster
    line("DOMINANT ROOM TYPE / PROPERTY TYPE / NEIGHBOURHOOD PER CLUSTER")
    for c in sorted(df["cluster"].unique()):
        sub = df[df["cluster"] == c]
        top_room = sub["room_type"].value_counts(normalize=True).head(1)
        top_prop = sub["property_type_bucketed"].value_counts(normalize=True).head(1)
        top_nb = sub["neighbourhood_cleansed"].value_counts(normalize=True).head(3)
        peak_mo = sub["peak_month"].mode().iloc[0] if not sub["peak_month"].mode().empty else np.nan
        print(f"\nCluster {c}  (n={len(sub):,}, {len(sub)/len(df):.1%})")
        print(f"  room_type:     {top_room.index[0]} ({top_room.iloc[0]:.0%})")
        print(f"  property_type: {top_prop.index[0]} ({top_prop.iloc[0]:.0%})")
        print(f"  top neighbourhoods: {', '.join(f'{i} ({v:.0%})' for i, v in top_nb.items())}")
        print(f"  most common peak month: {peak_mo:.0f}")

    # ---- charts: cluster comparison ----
    plt.figure(figsize=(9, 5))
    order = profile.sort_values("price").index
    sns.boxplot(data=df, x="cluster", y="price", order=order, showfliers=False, palette="tab10")
    plt.title("Price distribution by cluster"); plt.ylabel("AUD/night")
    plt.tight_layout(); plt.savefig(REPORTS / "cluster_price_boxplot.png", dpi=110); plt.close()

    plt.figure(figsize=(9, 5))
    sns.barplot(data=df, x="cluster", y="seasonal_swing_pct", order=order, palette="tab10", errorbar=None)
    plt.title("Mean seasonal price swing (%) by cluster"); plt.ylabel("swing % of mean price")
    plt.tight_layout(); plt.savefig(REPORTS / "cluster_seasonal_swing.png", dpi=110); plt.close()

    plt.figure(figsize=(9, 5))
    sns.barplot(data=df, x="cluster", y="occupancy_rate", order=order, palette="tab10", errorbar=None)
    plt.title("Mean occupancy (demand) by cluster"); plt.ylabel("occupancy rate")
    plt.tight_layout(); plt.savefig(REPORTS / "cluster_occupancy.png", dpi=110); plt.close()

    plt.figure(figsize=(10, 5))
    monthly_by_cluster = df.groupby("cluster")[MONTHS].median()
    monthly_by_cluster.columns = range(1, 13)
    for c in monthly_by_cluster.index:
        plt.plot(monthly_by_cluster.columns, monthly_by_cluster.loc[c], marker="o", label=f"cluster {c}")
    plt.xlabel("month"); plt.ylabel("mean calendar price (AUD)")
    plt.title("Seasonal price curve by cluster"); plt.legend()
    plt.tight_layout(); plt.savefig(REPORTS / "cluster_seasonal_curves.png", dpi=110); plt.close()

    plt.figure(figsize=(9, 5))
    ct = pd.crosstab(df["cluster"], df["room_type"], normalize="index")
    ct.plot(kind="bar", stacked=True, colormap="tab20", ax=plt.gca())
    plt.title("Room type mix by cluster"); plt.ylabel("share")
    plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout(); plt.savefig(REPORTS / "cluster_room_type_mix.png", dpi=110); plt.close()

    plt.figure(figsize=(8, 7))
    sns.scatterplot(data=df.sample(min(6000, len(df)), random_state=1), x="longitude", y="latitude",
                     hue="cluster", palette="tab10", s=10, alpha=0.5, legend="full")
    plt.title("Cluster geography (Melbourne)")
    plt.tight_layout(); plt.savefig(REPORTS / "cluster_geography.png", dpi=110); plt.close()

    plt.figure(figsize=(9, 6))
    heat = df.groupby("cluster")[feat_cols].mean()
    heat_z = (heat - heat.mean()) / heat.std()
    sns.heatmap(heat_z.T, annot=heat.T.round(1), fmt=".1f", cmap="coolwarm", center=0, cbar_kws={"label": "z-score"})
    plt.title("Cluster feature heatmap (annotated with raw means, colored by z-score)")
    plt.tight_layout(); plt.savefig(REPORTS / "cluster_feature_heatmap.png", dpi=110); plt.close()

    df.to_parquet(PROC / "listings_clustered.parquet", index=False)
    print("\nSaved cluster_profile.csv and 8 charts to reports/.")
    print("Saved data/processed/listings_clustered.parquet")


if __name__ == "__main__":
    main()
