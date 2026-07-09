"""EDA for the Melbourne dynamic-pricing project.

Loads listings.csv (property features) and calendar.csv (365-day price +
availability per listing), cleans price, and prints a set of insights covering
scale, price distribution, property mix, size drivers, review/host signals,
missingness, and true calendar-derived seasonality/demand. Saves charts to reports/.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent.parent
RAW = HERE / "data" / "raw"
PROC = HERE / "data" / "processed"
REPORTS = HERE / "reports"
REPORTS.mkdir(exist_ok=True)


def clean_money(s: pd.Series) -> pd.Series:
    return (
        s.astype(str)
        .str.replace(r"[\$,]", "", regex=True)
        .replace({"nan": np.nan, "": np.nan})
        .astype(float)
    )


def line(title):
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


def main():
    listings = pd.read_csv(RAW / "listings.csv", low_memory=False)
    listings["price"] = clean_money(listings["price"])

    line("1. SCALE")
    print(f"Raw listings: {len(listings):,}")
    print(f"Missing price: {listings['price'].isna().sum():,} ({listings['price'].isna().mean():.1%})")

    band = listings[(listings["price"] >= 10) & (listings["price"] <= 3000)].copy()
    print(f"In analysis band (£10-£3000... AUD $10-$3000): {len(band):,} ({len(band)/len(listings):.1%})")

    line("2. PRICE DISTRIBUTION")
    p = band["price"]
    print(p.describe(percentiles=[.05, .25, .5, .75, .9, .95, .99]).round(1).to_string())
    print(f"\nskew: {p.skew():.2f}  (right-skewed long luxury tail)")

    line("3. PRICE BY ROOM TYPE")
    rt = band.groupby("room_type")["price"].agg(["count", "median", "mean"]).round(1)
    print(rt.sort_values("count", ascending=False).to_string())

    line("4. PRICE BY PROPERTY TYPE (top 12 by count)")
    pt = band.groupby("property_type")["price"].agg(["count", "median"]).round(1)
    print(pt.sort_values("count", ascending=False).head(12).to_string())

    line("5. PRICE BY NEIGHBOURHOOD (top 10 most expensive, min 30 listings)")
    nb = band.groupby("neighbourhood_cleansed")["price"].agg(["count", "median"]).round(1)
    nb = nb[nb["count"] >= 30].sort_values("median", ascending=False)
    print(nb.head(10).to_string())
    print("\ncheapest 5 (min 30 listings):")
    print(nb.tail(5).to_string())

    line("6. SIZE DISTRIBUTION & CORRELATION WITH PRICE")
    for col in ["accommodates", "bedrooms", "beds"]:
        s = band[col].dropna()
        print(f"{col:14s} median={s.median():>5.1f}  p95={s.quantile(.95):>5.1f}  max={s.max():>6.1f}  missing={band[col].isna().mean():.1%}")
    num = band.select_dtypes("number").drop(columns=["id"], errors="ignore")
    corr = num.corr(numeric_only=True)["price"].drop("price").sort_values(key=abs, ascending=False)
    print("\nPearson correlation with price:")
    print(corr.round(3).head(12).to_string())

    line("7. REVIEWS & HOST SIGNALS")
    print(f"Median review_scores_rating: {band['review_scores_rating'].median():.2f}  (missing {band['review_scores_rating'].isna().mean():.1%})")
    print(f"Superhost share: {(band['host_is_superhost']=='t').mean():.1%}")
    sh = band.groupby("host_is_superhost")["price"].median()
    print(f"Median price — superhost: {sh.get('t', float('nan')):.0f}  non-superhost: {sh.get('f', float('nan')):.0f}")

    line("8. MISSINGNESS (worst 10 columns)")
    miss = (band.isna().mean().sort_values(ascending=False) * 100).round(1)
    print(miss[miss > 0].head(10).to_string())

    # ---------- calendar ----------
    line("9. CALENDAR — loading (this is the big file, ~7.6M rows)")
    cal = pd.read_csv(RAW / "calendar.csv", usecols=["listing_id", "date", "available", "price"])
    cal["price"] = clean_money(cal["price"])
    cal["booked"] = (cal["available"] == "f").astype(int)
    cal["month"] = pd.to_datetime(cal["date"]).dt.month
    print(f"Calendar rows: {len(cal):,}  |  date range: {cal['date'].min()} -> {cal['date'].max()}")
    print(f"Calendar price non-null: {cal['price'].notna().mean():.1%}")

    var = cal.groupby("listing_id")["price"].nunique()
    print(f"Listings with >1 distinct calendar price over the year: {(var > 1).sum():,} / {len(var):,} ({(var > 1).mean():.1%})")

    line("10. MONTHLY SEASONALITY — citywide mean calendar price & occupancy")
    monthly = cal.groupby("month").agg(mean_price=("price", "median"), occupancy=("booked", "mean")).round(2)
    print(monthly.to_string())
    peak, trough = monthly["mean_price"].idxmax(), monthly["mean_price"].idxmin()
    uplift = monthly["mean_price"].max() / monthly["mean_price"].min()
    print(f"\nPeak month: {peak}  Trough month: {trough}  Peak/trough price ratio: {uplift:.2f}x")

    line("11. PER-LISTING SEASONALITY SPREAD")
    price_range = cal.groupby("listing_id")["price"].agg(["min", "max", "mean"])
    price_range["swing_pct"] = (price_range["max"] - price_range["min"]) / price_range["mean"] * 100
    print(price_range["swing_pct"].describe(percentiles=[.25, .5, .75, .9]).round(1).to_string())

    line("12. OCCUPANCY (DEMAND) SUMMARY")
    occ = cal.groupby("listing_id")["booked"].mean()
    print(occ.describe(percentiles=[.25, .5, .75]).round(3).to_string())

    # ---------- charts ----------
    plt.figure(figsize=(8, 4))
    band["price"].clip(upper=1000).hist(bins=60)
    plt.xlabel("price (AUD/night, clipped at 1000)"); plt.ylabel("listings")
    plt.title("Melbourne — price distribution"); plt.tight_layout()
    plt.savefig(REPORTS / "eda_price_distribution.png", dpi=110); plt.close()

    plt.figure(figsize=(8, 4))
    monthly["mean_price"].plot(marker="o")
    plt.xlabel("month"); plt.ylabel("mean calendar price (AUD)")
    plt.title("Melbourne — citywide seasonal price curve"); plt.tight_layout()
    plt.savefig(REPORTS / "eda_seasonal_price_curve.png", dpi=110); plt.close()

    plt.figure(figsize=(8, 4))
    monthly["occupancy"].plot(marker="o", color="darkorange")
    plt.xlabel("month"); plt.ylabel("mean occupancy rate")
    plt.title("Melbourne — citywide seasonal demand curve"); plt.tight_layout()
    plt.savefig(REPORTS / "eda_seasonal_demand_curve.png", dpi=110); plt.close()

    band.to_parquet(PROC / "listings_band.parquet", index=False)
    cal_features = cal.groupby("listing_id").agg(
        occupancy_rate=("booked", "mean"),
        cal_price_mean=("price", "mean"),
        cal_price_min=("price", "min"),
        cal_price_max=("price", "max"),
    )
    monthly_pivot = cal.groupby(["listing_id", "month"])["price"].median().unstack("month")
    monthly_pivot.columns = [f"price_m{m}" for m in monthly_pivot.columns]
    cal_features = cal_features.join(monthly_pivot)
    cal_features.to_parquet(PROC / "calendar_features.parquet")

    print("\nSaved: reports/eda_price_distribution.png, eda_seasonal_price_curve.png, eda_seasonal_demand_curve.png")
    print("Saved: data/processed/listings_band.parquet, calendar_features.parquet")


if __name__ == "__main__":
    main()
