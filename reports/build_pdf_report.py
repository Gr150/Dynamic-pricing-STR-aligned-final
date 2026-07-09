"""Full technical writeup: Melbourne Dynamic Pricing Research.
Builds a PDF covering data, EDA, clustering, pricing model (3-way comparison),
SHAP, and the luxury-segment research gap, embedding the real charts and
numbers produced by eda.py, clustering.py and pricing_model.py.
"""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "deliverables" / "Melbourne_Dynamic_Pricing_Technical_Report.pdf"
OUT.parent.mkdir(exist_ok=True)

NAVY = colors.HexColor("#21295C")
TEAL = colors.HexColor("#1C7293")
DEEPBLUE = colors.HexColor("#065A82")
CORAL = colors.HexColor("#D85A30")
INK = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#64748B")
LIGHTBG = colors.HexColor("#F4F8FA")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle("H1c", parent=styles["Heading1"], textColor=NAVY, fontSize=20, spaceBefore=18, spaceAfter=10))
styles.add(ParagraphStyle("H2c", parent=styles["Heading2"], textColor=TEAL, fontSize=14, spaceBefore=14, spaceAfter=6))
styles.add(ParagraphStyle("Body", parent=styles["Normal"], fontSize=10.3, leading=15, textColor=INK, spaceAfter=8, alignment=TA_LEFT))
styles.add(ParagraphStyle("Small", parent=styles["Normal"], fontSize=8.5, leading=12, textColor=MUTED))
styles.add(ParagraphStyle("Caption", parent=styles["Normal"], fontSize=8.5, leading=11, textColor=MUTED, alignment=TA_CENTER, spaceBefore=3, spaceAfter=10))
styles.add(ParagraphStyle("TitleBig", parent=styles["Title"], fontSize=27, textColor=NAVY, spaceAfter=6))
styles.add(ParagraphStyle("Sub", parent=styles["Normal"], fontSize=13, textColor=TEAL, spaceAfter=4))
styles.add(ParagraphStyle("Callout", parent=styles["Normal"], fontSize=10.3, leading=15, textColor=INK, backColor=LIGHTBG, borderPadding=10, spaceBefore=8, spaceAfter=12))

story = []

def h1(t): story.append(Paragraph(t, styles["H1c"]))
def h2(t): story.append(Paragraph(t, styles["H2c"]))
def body(t): story.append(Paragraph(t, styles["Body"]))
def small(t): story.append(Paragraph(t, styles["Small"]))
def callout(t): story.append(Paragraph(t, styles["Callout"]))
def rule(): story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#E2E8F0"), spaceBefore=6, spaceAfter=10))
def img(path, w=15.5*cm, caption=None):
    p = HERE / path
    im = Image(str(p))
    ratio = im.imageHeight / im.imageWidth
    im.drawWidth = w
    im.drawHeight = w * ratio
    story.append(im)
    if caption:
        story.append(Paragraph(caption, styles["Caption"]))
    else:
        story.append(Spacer(1, 8))

def mktable(header, rows, colWidths=None, highlight_rows=None):
    data = [header] + rows
    t = Table(data, colWidths=colWidths, hAlign="LEFT")
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHTBG]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if highlight_rows:
        for r in highlight_rows:
            style.append(("BACKGROUND", (0, r + 1), (-1, r + 1), colors.HexColor("#FDF1EC")))
            style.append(("FONTNAME", (0, r + 1), (-1, r + 1), "Helvetica-Bold"))
    t.setStyle(TableStyle(style))
    story.append(t)
    story.append(Spacer(1, 10))

# ============================================================ COVER
story.append(Spacer(1, 2.5*cm))
story.append(Paragraph("Dynamic Pricing Research", styles["TitleBig"]))
story.append(Paragraph("for the Short-Term Rental Market", styles["Sub"]))
story.append(Spacer(1, 0.6*cm))
body("A Melbourne case study, rebuilt end-to-end on a dataset with genuine date-level pricing "
     "and a full year of daily booking data — enabling real seasonality and demand analysis, "
     "not just a price snapshot.")
story.append(Spacer(1, 1*cm))
small("20,694 listings analysed &nbsp;|&nbsp; 7.58M calendar day-records &nbsp;|&nbsp; "
      "Random Forest, XGBoost, K-Means, SHAP &nbsp;|&nbsp; Source: Inside Airbnb (via Kaggle, samibrahim/airbnb-melbourne)")
story.append(PageBreak())

# ============================================================ 1. WHY / PROBLEM
h1("1. Why this project, and why Melbourne")
body("Most published short-term-rental pricing research works from a single price snapshot per "
     "listing — there is no way to measure real seasonality or observe how a host's price actually "
     "moves across a year. An earlier version of this project (four UK cities via Inside Airbnb) hit "
     "exactly that wall: the calendar file's <i>price</i> column was present in the schema but 100% "
     "empty in that data dump.")
body("This project uses a dataset confirmed, by direct inspection, to have genuine daily prices: "
     "73.2% of Melbourne listings change their calendar price at least once across the year. That "
     "makes it possible to measure real seasonal pricing behaviour and real demand (occupancy), not "
     "just infer it.")
callout("<b>Research question:</b> can machine learning models — Random Forest and XGBoost — predict "
        "short-term rental prices meaningfully better than a traditional regression baseline? Does "
        "grouping listings by typology and seasonal behaviour (unsupervised clustering) improve that "
        "prediction? And where does the approach still fall short?")

h2("Data")
mktable(
    ["Source", "Coverage", "Scale"],
    [
        ["Kaggle: samibrahim/airbnb-melbourne\n(Inside Airbnb data)", "Mar 2023 – Mar 2024\n(1 full year)",
         "20,768 raw listings\n7,580,327 calendar-day records"],
    ],
    colWidths=[6.5*cm, 5*cm, 5.5*cm],
)
body("After filtering to a sane price band (AUD $10–$3,000), <b>20,694 listings (99.6%)</b> remained. "
     "Both <i>listings.csv</i> (property features, one row per listing) and <i>calendar.csv</i> "
     "(one row per listing per day for a year) were used.")

story.append(PageBreak())

# ============================================================ 2. EDA
h1("2. Exploratory data analysis")
body("Ten findings from the initial pass over the data, before any modelling:")

eda_points = [
    "Genuine date-level dynamic pricing already exists in this market: 73.2% of listings (15,211/20,768) change their calendar price at least once across the year.",
    "Melbourne has a real, quantifiable seasonal cycle: citywide median calendar price peaks in December/January (Australian summer) and troughs around May, a modest but real swing once outlier days are filtered with a median-based aggregation.",
    "Price and demand move together, not independently — the highest-price months are also the highest-occupancy months.",
    "Room type is the single strongest price lever: Entire home/apt median $193/night vs Private room $71 — a 2.7x gap.",
    "Size correlates most strongly with price among numeric features: bedrooms (r=0.49), accommodates (r=0.49) — both outrank raw location.",
    "Price is heavily right-skewed (skew=4.65): median $160, but the top 1% exceeds $1,143, and the max reaches $3,000 — a real luxury tail.",
    "Superhost status carries a real premium: median $180 vs $150 for non-superhosts (+20%).",
    "Geographic price spread is wide even within one city: Yarra Ranges ($274 median) vs Whittlesea ($82.50) — a 3.3x spread.",
    "Per-listing seasonal swing is itself segmentable: median swing is a modest $21, but the 90th percentile swings $203 — most listings are flat, a seasonal minority swings hard.",
    "Data-quality note: a handful of single-day price glitches (e.g. one night priced $101,843 against a $112 baseline) can distort naive monthly means; all seasonal aggregation in this project uses the median, which is robust to this.",
]
for i, pt in enumerate(eda_points, 1):
    body(f"<b>{i}.</b> {pt}")

img("eda_price_distribution.png", caption="Figure 1. Price distribution across the 20,694-listing analysis band.")
img("eda_seasonal_price_curve.png", caption="Figure 2. Citywide median calendar price by month (median-based, robust to single-day outliers).")

story.append(PageBreak())

# ============================================================ 3. CLUSTERING
h1("3. Clustering: typology and seasonal pricing behaviour")
body("Property-typology features (accommodates, bedrooms, beds, bathrooms, room type, latitude, "
     "longitude) were combined with calendar-derived seasonal-behaviour features (seasonal swing %, "
     "seasonal coefficient of variation, summer/winter price ratios, occupancy rate) and standardised "
     "before running K-means for k = 2 through 10.")

h2("Choosing k")
mktable(
    ["k", "2", "3", "4", "5", "6", "7", "8", "9", "10"],
    [["Silhouette", "0.280", "0.305", "0.223", "0.235", "0.241", "0.202", "0.205", "0.214", "0.199"]],
)
body("k=3 scored mathematically best (0.305) but collapses into a simple cheap/mid/luxury split, "
     "losing the typology-vs-seasonality distinction this project needs. <b>k=6 was used instead</b> "
     "(silhouette 0.241) — still well above the k=7-10 range, and it separates the two dimensions "
     "cleanly. A note on scale: silhouette scores of 0.2-0.3 are typical for real-world tabular data; "
     "this is a genuine limitation to state, not a red flag to hide.")
img("cluster_k_selection.png", caption="Figure 3. Elbow (inertia) and silhouette score across k=2-10.")

h2("A data-quality fix along the way")
body("A first clustering pass produced a 63-listing cluster with a 575% mean seasonal swing — traced "
     "to single-day calendar price glitches surviving a naive monthly-mean aggregation. Fix: monthly "
     "prices were aggregated with the <b>median</b>, and the remaining seasonal features were "
     "winsorised at the 99th percentile before clustering, so a handful of data-entry errors could "
     "not dominate the K-means distance metric. This is reported because it materially changed the "
     "result — the citywide seasonal swing figure dropped from an outlier-inflated 1.57x to a "
     "median-based 1.08x.")

h2("The six segments")
mktable(
    ["Cluster", "Share", "Median price", "Dominant typology", "Seasonal behaviour"],
    [
        ["0 — Budget rooms", "24.2%", "$100.65", "95% private room", "Flat (5.6% swing), 70% occupancy"],
        ["1 — Small central luxury", "1.3%", "$382.26", "94% entire home, central Melbourne", "Most seasonal (118.9% swing)"],
        ["2 — Large luxury homes", "13.7%", "$446.98", "97% entire home, 7.7 guest capacity", "Mild (13.5% swing)"],
        ["3 — Mid-market seasonal", "14.0%", "$186.87", "87% entire home, central", "Seasonal (75.8% swing)"],
        ["4 — Core rental units", "41.6%", "$205.19", "100% entire rental unit", "Flat (7.7% swing) — market centre"],
        ["5 — Rural / fringe", "5.2%", "$267.15", "75% Yarra Ranges", "Flat, but lowest occupancy (37%) — weekend-leisure pattern"],
    ],
    colWidths=[4.3*cm, 1.6*cm, 2.6*cm, 4.2*cm, 4.3*cm],
    highlight_rows=[1, 3],
)
callout("<b>Key finding:</b> typology and seasonality are genuinely independent axes. Clusters 1 and 3 "
        "are both \"entire home, central Melbourne\" typologies, yet one is far more seasonal than the "
        "other (118.9% vs 75.8%). Clusters 0 and 4 are both flat/non-seasonal but completely different "
        "typologies (private rooms vs whole units). This is direct evidence that clustering on typology "
        "<i>and</i> seasonal behaviour captures two separable dimensions, not one dressed up as two.")

img("cluster_seasonal_curves.png", caption="Figure 4. Median monthly calendar price by cluster — clusters 1 and 3 show real seasonal curves; the rest are flat.")
img("cluster_geography.png", w=13*cm, caption="Figure 5. Cluster geography — cluster 5 (rural fringe) is visibly separated in the outer east.")

story.append(PageBreak())

# ============================================================ 4. PRICING MODEL
h1("4. Pricing model: does segmentation actually help?")
body("Three approaches were tested on identical held-out data (80/20 split, 16,555 train / 4,139 test "
     "rows), to directly answer whether tailored beats generic — not assume it.")

h2("4.1 Algorithm comparison: baseline vs tailored features")
mktable(
    ["Model", "RMSE (AUD)", "MAE (AUD)", "R²"],
    [
        ["Linear Regression (baseline)", "177.10", "95.76", "0.331"],
        ["Random Forest (baseline)", "161.96", "84.35", "0.441"],
        ["XGBoost (baseline)", "161.49", "84.25", "0.444"],
        ["Linear Regression (tailored)", "175.28", "94.29", "0.345"],
        ["Random Forest (tailored)", "155.84", "78.08", "0.482"],
        ["XGBoost (tailored)", "151.70", "76.25", "0.509"],
    ],
    colWidths=[6.5*cm, 3*cm, 3*cm, 3*cm],
    highlight_rows=[5],
)
body("\"Baseline\" = property + location features only. \"Tailored\" adds cluster ID, seasonal swing, "
     "summer/winter price ratios, occupancy rate, and peak month. <b>XGBoost was the best model in "
     "both settings</b>, and both tree models substantially outperformed linear regression — RMSE cut "
     "by ~14% (baseline XGBoost vs baseline linear), confirming price depends on non-linear feature "
     "interactions. Adding seasonality/demand/segment features cut RMSE by a further 6.1% and raised "
     "R² from 0.444 to 0.509 — a real, measured, but modest lift; not the dramatic \"significantly "
     "outperform\" gap seen in some literature.")
img("model_comparison_r2.png", w=13*cm, caption="Figure 6. R² by algorithm, generic vs tailored.")

h2("4.2 Three-way comparison: generic vs global-tailored vs dedicated per-cluster models")
body("A stricter test: rather than one model with cluster as a feature, six <b>separate</b> XGBoost "
     "models were trained, one per cluster, each scored only on its own cluster's held-out test rows — "
     "directly comparable to the generic and global-tailored models on the same rows.")
mktable(
    ["Cluster", "Generic RMSE", "Tailored RMSE", "Dedicated RMSE", "Dedicated vs generic"],
    [
        ["0 — Budget rooms", "134.05", "128.77", "130.58", "+2.6%"],
        ["1 — Small central luxury", "310.69", "273.88", "216.67", "+30.3%"],
        ["2 — Large luxury homes", "266.67", "251.99", "247.90", "+7.0%"],
        ["3 — Mid-market seasonal", "110.27", "88.87", "86.59", "+21.5%"],
        ["4 — Core rental units", "141.64", "134.45", "135.28", "+4.5%"],
        ["5 — Rural / fringe", "118.64", "119.76", "119.58", "-0.8%"],
    ],
    colWidths=[4.3*cm, 2.8*cm, 2.8*cm, 2.8*cm, 3.3*cm],
    highlight_rows=[1],
)
callout("<b>Overall:</b> dedicated per-cluster models won on pooled RMSE (149.98) and R² (0.520), "
        "beating both generic (161.49 / 0.444) and global-tailored (151.70 / 0.509). But the real "
        "insight is <i>where</i> the improvement concentrates: dedicated modelling helps most in "
        "cluster 1 (+30.3%, the luxury/seasonal segment) and cluster 3 (+21.5%, mid-market seasonal) — "
        "while clusters 0, 4 and 5 see little or no benefit. <b>Segmentation pays off selectively, not "
        "universally</b> — a materially more useful finding for deployment than a single aggregate "
        "number.")
img("three_way_rmse_by_cluster.png", w=13.5*cm, caption="Figure 7. RMSE by cluster across all three modelling approaches.")

story.append(PageBreak())

# ============================================================ 5. SHAP
h1("5. What actually drives price: SHAP analysis")
body("SHAP (TreeExplainer) was run on the tailored XGBoost model to attribute each prediction to its "
     "input features. Read as: \"if you know only one thing about a listing, what should it be to "
     "guess its price correctly?\"")
mktable(
    ["Rank", "Feature", "Mean |SHAP|", "Category"],
    [
        ["1", "accommodates", "37.30", "Property"],
        ["2", "bedrooms", "31.78", "Property"],
        ["3", "occupancy_rate", "29.85", "Demand"],
        ["4", "bathrooms_parsed", "23.66", "Property"],
        ["5", "nb_price_enc (neighbourhood)", "20.84", "Location"],
        ["6", "room_type_enc", "20.42", "Property"],
        ["7", "longitude", "17.29", "Location"],
        ["8", "review_scores_rating", "17.20", "Quality"],
        ["9", "summer_price_uplift", "15.99", "Seasonality"],
        ["10", "latitude", "10.74", "Location"],
    ],
    colWidths=[1.5*cm, 6*cm, 3.5*cm, 3*cm],
    highlight_rows=[2],
)
body("Three business-readable buckets emerge: <b>\"what you're selling\"</b> (size/configuration) sets "
     "the price floor and ceiling; <b>\"how busy you are\"</b> (occupancy_rate, ranked 3rd — ahead of "
     "location) is a stronger individual demand signal than most hosts likely realise; <b>\"where and "
     "when\"</b> (location, seasonal features) fine-tunes rather than sets the baseline. No single "
     "seasonal feature ranks in the global top 3, yet the seasonal feature block's <i>combined</i> "
     "effect (Section 4.1) measurably improved accuracy — an important nuance: seasonality matters as "
     "a group, not through any one dominant feature.")
img("shap_summary_tailored.png", w=13*cm, caption="Figure 8. SHAP summary plot, tailored XGBoost model.")

story.append(PageBreak())

# ============================================================ 6. RESEARCH GAP
h1("6. Research gap: luxury and bespoke properties")
body("The luxury segment (clusters 1 and 2, ~15% of listings, $364-447/night average) is where "
     "<b>every</b> modelling approach — generic, global-tailored, and dedicated — performs worst.")
mktable(
    ["Evidence", "Figure"],
    [
        ["Sparsity", "Cluster 1 is only 1.3% of listings (266); cluster 2 is 13.7% (2,828) — vs 41.6% (8,603) in the core segment."],
        ["Worst absolute accuracy", "Even the best (dedicated) model on cluster 1/2 has RMSE $216.7-247.9 — nearly double the mid-market's $86.6."],
        ["Gap narrows, doesn't close", "Dedicated modelling gave cluster 1 the single largest improvement of any segment (+30.3%) — proving segment-specific modelling helps most here — yet absolute error remains the highest in the dataset."],
        ["Evaluation itself is fragile", "Cluster 1 has only 58 test rows; a handful of listings can swing any single accuracy metric, meaning the segment is hard to even reliably evaluate, let alone model."],
    ],
    colWidths=[4.5*cm, 11.5*cm],
)
callout("<b>Why standard literature misses this:</b> most published Airbnb pricing studies report one "
        "aggregate accuracy number, dominated by the 65%+ of listings in the flat, well-behaved core "
        "and budget segments. That aggregate masks the luxury segment's poor performance entirely. Only "
        "by clustering first and evaluating per-segment does the gap become visible — the "
        "methodological contribution of this project is as much about <i>how to measure</i> pricing "
        "accuracy as the prediction itself.")
body("<b>What would close the gap:</b> richer signal that structured columns don't capture — listing "
     "photos and descriptions (view, interior design, uniqueness), amenity detail beyond binary flags, "
     "and a larger dedicated luxury sample, since 58-266 test/train rows is not enough to fully trust "
     "either training or evaluation in this segment.")

story.append(PageBreak())

# ============================================================ 7. SUMMARY
h1("7. Summary")
mktable(
    ["Question", "Finding"],
    [
        ["Do tree models beat linear regression?", "Yes — XGBoost cuts RMSE ~14% vs linear regression, confirming non-linear feature interactions matter."],
        ["Does clustering reveal real typology + seasonal structure?", "Yes — 6 segments, with typology and seasonality shown to be independent, data-driven axes (not assumed)."],
        ["Does tailored/segmented pricing beat generic?", "Yes, measurably (R² 0.444→0.509→0.520) — but selectively: 2 of 6 clusters see no benefit, 2 see large gains."],
        ["Is there a luxury/bespoke research gap?", "Yes, and it is the most robustly evidenced finding in the project: sparsity, worst absolute accuracy, and fragile evaluation all point the same way."],
    ],
    colWidths=[6.5*cm, 9.5*cm],
)
small("Full code, data pipeline, and all reports: see the accompanying GitHub repository. "
      "Reproducibility note: raw calendar/listings CSVs are gitignored due to size (343MB); "
      "processed parquet feature tables and all reports/charts are version-controlled.")

doc = SimpleDocTemplate(str(OUT), pagesize=A4,
                         topMargin=2*cm, bottomMargin=2*cm, leftMargin=2*cm, rightMargin=2*cm,
                         title="Melbourne Dynamic Pricing Research — Technical Report")
doc.build(story)
print(f"Wrote {OUT}")
