const pptxgen = require("pptxgenjs");

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.3 x 7.5
pres.author = "Melbourne Dynamic Pricing Research";
pres.title = "Dynamic Pricing for Short-Term Rentals — Melbourne";

// Palette: Ocean Gradient — deep blue / teal / midnight
const NAVY = "21295C";
const DEEPBLUE = "065A82";
const TEAL = "1C7293";
const MINT = "5EEAD4";
const WHITE = "FFFFFF";
const OFFWHITE = "F4F8FA";
const INK = "1E293B";
const MUTED = "64748B";
const CORAL = "D85A30"; // sharp accent for luxury/gap callouts

const W = 13.333, H = 7.5;

function titleSlideBg(slide) {
  slide.background = { color: NAVY };
}

function sectionLabel(slide, text) {
  slide.addText(text.toUpperCase(), {
    x: 0.6, y: 0.45, w: 8, h: 0.4, fontSize: 13, color: TEAL, bold: true,
    fontFace: "Calibri", charSpacing: 2,
  });
}

function pageNum(slide, n) {
  slide.addText(String(n), {
    x: W - 0.9, y: H - 0.55, w: 0.5, h: 0.35, fontSize: 11, color: MUTED,
    align: "right", fontFace: "Calibri",
  });
}

// ---------- Slide 1: Title ----------
{
  const s = pres.addSlide();
  titleSlideBg(s);
  s.addText("Dynamic pricing for short-term rentals", {
    x: 0.8, y: 2.15, w: 11.7, h: 1.3, fontSize: 37, bold: true, color: WHITE,
    fontFace: "Cambria", valign: "top",
  });
  s.addText("A Melbourne case study: from raw booking data to segment-aware pricing", {
    x: 0.8, y: 3.65, w: 11.5, h: 0.6, fontSize: 18, color: MINT, fontFace: "Calibri",
  });
  s.addShape(pres.shapes.OVAL, { x: 0.8, y: 4.65, w: 0.12, h: 0.12, fill: { color: MINT } });
  s.addText("20,694 listings   |   7.58M calendar-days   |   Random Forest, XGBoost, K-Means, SHAP", {
    x: 1.05, y: 4.58, w: 10, h: 0.35, fontSize: 13, color: OFFWHITE, fontFace: "Calibri",
  });
}

// ---------- Slide 2: The story arc ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "The story");
  s.addText("From data to decision, in five steps", {
    x: 0.6, y: 0.85, w: 11, h: 0.6, fontSize: 30, bold: true, color: INK, fontFace: "Cambria",
  });

  const steps = [
    ["01", "Collect", "20,694 Melbourne listings + a full year of daily calendar data"],
    ["02", "Explore", "Find what actually drives price and demand"],
    ["03", "Segment", "Let the data group listings by type and seasonal behaviour"],
    ["04", "Predict", "Test whether segment-aware pricing beats one-size-fits-all"],
    ["05", "Diagnose", "Find where pricing breaks down — and why"],
  ];
  const cardW = 2.28, gap = 0.18, startX = 0.6, y = 2.0, cardH = 3.9;
  steps.forEach((st, i) => {
    const x = startX + i * (cardW + gap);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y, w: cardW, h: cardH, rectRadius: 0.08,
      fill: { color: i % 2 === 0 ? OFFWHITE : WHITE },
      line: { color: "E2E8F0", width: 1 },
      shadow: { type: "outer", color: "000000", blur: 8, offset: 3, angle: 90, opacity: 0.08 },
    });
    s.addText(st[0], { x: x + 0.18, y: y + 0.25, w: cardW - 0.36, h: 0.6, fontSize: 26, bold: true, color: TEAL, fontFace: "Cambria" });
    s.addText(st[1], { x: x + 0.18, y: y + 0.95, w: cardW - 0.36, h: 0.4, fontSize: 16, bold: true, color: INK, fontFace: "Calibri" });
    s.addText(st[2], { x: x + 0.18, y: y + 1.4, w: cardW - 0.36, h: 2.3, fontSize: 12, color: MUTED, fontFace: "Calibri", valign: "top" });
  });
  pageNum(s, 2);
}

// ---------- Slide 3: What we started with ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "The data");
  s.addText("A full year of real pricing behaviour, not a single snapshot", {
    x: 0.6, y: 0.85, w: 11.8, h: 0.6, fontSize: 28, bold: true, color: INK, fontFace: "Cambria",
  });

  const stats = [
    ["20,694", "listings analysed"],
    ["7.58M", "calendar day-records"],
    ["73%", "of listings change price across the year"],
    ["1 year", "Mar 2023 – Mar 2024 coverage"],
  ];
  const cw = 2.85, gap = 0.25, sx = 0.6, sy = 2.15;
  stats.forEach((st, i) => {
    const x = sx + i * (cw + gap);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y: sy, w: cw, h: 2.0, rectRadius: 0.08, fill: { color: DEEPBLUE },
    });
    s.addText(st[0], { x, y: sy + 0.3, w: cw, h: 0.9, fontSize: 34, bold: true, color: WHITE, align: "center", fontFace: "Cambria" });
    s.addText(st[1], { x: x + 0.15, y: sy + 1.25, w: cw - 0.3, h: 0.6, fontSize: 13, color: MINT, align: "center", fontFace: "Calibri" });
  });

  s.addText([
    { text: "Why this matters: ", options: { bold: true, color: INK } },
    { text: "most rental-pricing research uses a single price snapshot per listing. We had a genuine daily price history, which is what makes measuring real seasonality possible.", options: { color: MUTED } },
  ], { x: 0.6, y: 4.6, w: 11.8, h: 1.0, fontSize: 15, fontFace: "Calibri", valign: "top" });
  pageNum(s, 3);
}

// ---------- Slide 4: Market shape (chart) ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "What we found first");
  s.addText("A market with a long luxury tail", {
    x: 0.6, y: 0.85, w: 11, h: 0.6, fontSize: 28, bold: true, color: INK, fontFace: "Cambria",
  });

  s.addChart(pres.charts.BAR, [{
    name: "Median price (AUD)",
    labels: ["Private room", "Shared room", "Entire home/apt", "Hotel room"],
    values: [71, 50, 193, 273],
  }], {
    x: 0.6, y: 1.75, w: 6.6, h: 4.6, barDir: "col",
    chartColors: [DEEPBLUE],
    chartArea: { fill: { color: WHITE } },
    catAxisLabelColor: MUTED, valAxisLabelColor: MUTED,
    valGridLine: { color: "E2E8F0", size: 0.5 }, catGridLine: { style: "none" },
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 12,
    showLegend: false, showTitle: true, title: "Price by room type (AUD/night)", titleColor: INK, titleFontSize: 14,
  });

  const bullets = [
    "Median price: $160/night, but the top 1% exceed $1,143",
    "Room type alone creates a 2.7x price gap",
    "Yarra Ranges (rural fringe): $274 median vs Whittlesea: $82 — a 3.3x spread within one city",
    "Superhosts command a 20% premium ($180 vs $150 median)",
  ];
  s.addText(bullets.map((b, i) => ({ text: b, options: { bullet: true, breakLine: i < bullets.length - 1, color: INK } })), {
    x: 7.55, y: 1.9, w: 5.2, h: 4.2, fontSize: 15, fontFace: "Calibri", valign: "top", paraSpaceAfter: 14,
  });
  pageNum(s, 4);
}

// ---------- Slide 5: Segments found ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "Segmentation");
  s.addText("Six segments emerged — typology and seasonality are separate axes", {
    x: 0.6, y: 0.85, w: 12, h: 0.6, fontSize: 26, bold: true, color: INK, fontFace: "Cambria",
  });

  const segs = [
    ["Budget rooms", "24%", "$100", "Flat · 70% occupancy"],
    ["Core rental units", "42%", "$205", "Flat · the market centre"],
    ["Rural fringe", "5%", "$220–265", "Flat · low occupancy (37%)"],
    ["Large luxury homes", "14%", "$447", "Mildly seasonal"],
    ["Mid-market central", "14%", "$187–275", "Seasonal (76% swing)"],
    ["Small central luxury", "1.3%", "$364", "Most seasonal (119% swing)"],
  ];
  const cw = 3.85, ch = 1.65, gapx = 0.18, gapy = 0.18, sx = 0.6, sy = 1.75;
  segs.forEach((seg, i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = sx + col * (cw + gapx), y = sy + row * (ch + gapy);
    const seasonal = seg[3].startsWith("Seasonal") || seg[3].startsWith("Most");
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y, w: cw, h: ch, rectRadius: 0.07,
      fill: { color: seasonal ? "FDF1EC" : OFFWHITE },
      line: { color: seasonal ? "F0997B" : "E2E8F0", width: 1 },
    });
    s.addText(seg[0], { x: x + 0.18, y: y + 0.12, w: cw - 1.3, h: 0.45, fontSize: 13, bold: true, color: INK, fontFace: "Calibri", valign: "top" });
    s.addText(seg[1], { x: x + cw - 1.1, y: y + 0.12, w: 0.95, h: 0.4, fontSize: 14, bold: true, color: TEAL, align: "right", fontFace: "Calibri" });
    s.addText(seg[2], { x: x + 0.18, y: y + 0.65, w: cw - 0.36, h: 0.45, fontSize: 20, bold: true, color: seasonal ? CORAL : DEEPBLUE, fontFace: "Cambria" });
    s.addText(seg[3], { x: x + 0.18, y: y + 1.15, w: cw - 0.36, h: 0.4, fontSize: 12, color: MUTED, fontFace: "Calibri" });
  });
  pageNum(s, 5);
}

// ---------- Slide 6: Method note on clustering ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "How we chose 6 segments");
  s.addText("Optimised for business interpretability, not just the math", {
    x: 0.6, y: 0.85, w: 11.5, h: 0.6, fontSize: 26, bold: true, color: INK, fontFace: "Cambria",
  });

  s.addChart(pres.charts.LINE, [{
    name: "Silhouette score",
    labels: ["2", "3", "4", "5", "6", "7", "8", "9", "10"],
    values: [0.280, 0.305, 0.223, 0.235, 0.241, 0.202, 0.205, 0.214, 0.199],
  }], {
    x: 0.6, y: 1.85, w: 6.8, h: 4.3, lineSize: 3, lineSmooth: false,
    chartColors: [TEAL],
    chartArea: { fill: { color: WHITE } },
    catAxisLabelColor: MUTED, valAxisLabelColor: MUTED,
    valGridLine: { color: "E2E8F0", size: 0.5 }, catGridLine: { style: "none" },
    showLegend: false, showTitle: true, title: "Silhouette score by k (cluster count)", titleColor: INK, titleFontSize: 14,
    catAxisTitle: "k", showCatAxisTitle: true, valAxisTitle: "silhouette", showValAxisTitle: true,
  });

  const notes = [
    "k=3 scored mathematically best (0.305) — but collapses into just cheap / mid / luxury",
    "We chose k=6 (0.241): still well-structured, but separates property type from seasonal behaviour",
    "That distinction is what the pricing model needed — and what paid off downstream",
  ];
  s.addText(notes.map((n, i) => ({ text: n, options: { bullet: true, breakLine: i < notes.length - 1, color: INK } })), {
    x: 7.7, y: 2.0, w: 5.1, h: 4.0, fontSize: 15, fontFace: "Calibri", valign: "top", paraSpaceAfter: 16,
  });
  pageNum(s, 6);
}

// ---------- Slide 7: Model comparison ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "Prediction accuracy");
  s.addText("Tree models beat linear regression — segmentation adds a further lift", {
    x: 0.6, y: 0.85, w: 12.2, h: 0.6, fontSize: 26, bold: true, color: INK, fontFace: "Cambria",
  });

  s.addChart(pres.charts.BAR, [
    { name: "Generic", labels: ["Linear Regression", "Random Forest", "XGBoost"], values: [0.331, 0.441, 0.444] },
    { name: "Tailored (segment-aware)", labels: ["Linear Regression", "Random Forest", "XGBoost"], values: [0.345, 0.482, 0.509] },
  ], {
    x: 0.6, y: 1.85, w: 8.3, h: 4.3, barDir: "col", barGrouping: "clustered",
    chartColors: [MUTED, DEEPBLUE],
    chartArea: { fill: { color: WHITE } },
    catAxisLabelColor: MUTED, valAxisLabelColor: MUTED,
    valGridLine: { color: "E2E8F0", size: 0.5 }, catGridLine: { style: "none" },
    showValue: true, dataLabelPosition: "outEnd", dataLabelColor: INK, dataLabelFontSize: 10,
    showTitle: true, title: "R² (test set) — higher is better", titleColor: INK, titleFontSize: 14,
    legendPos: "b",
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x: 9.15, y: 1.95, w: 3.6, h: 2.0, rectRadius: 0.08, fill: { color: DEEPBLUE },
  });
  s.addText("XGBoost, tailored", { x: 9.35, y: 2.1, w: 3.2, h: 0.35, fontSize: 13, color: MINT, fontFace: "Calibri" });
  s.addText("R² = 0.509", { x: 9.35, y: 2.4, w: 3.2, h: 0.6, fontSize: 30, bold: true, color: WHITE, fontFace: "Cambria" });
  s.addText("vs. 0.444 generic — the best model overall", { x: 9.35, y: 3.05, w: 3.2, h: 0.8, fontSize: 12, color: OFFWHITE, fontFace: "Calibri", valign: "top" });

  s.addText("Segment-aware pricing cut RMSE by 6.1% and lifted R² by 0.065 over the best generic model, using data the business already collects.", {
    x: 9.15, y: 4.2, w: 3.6, h: 1.9, fontSize: 13, color: MUTED, fontFace: "Calibri", valign: "top",
  });
  pageNum(s, 7);
}

// ---------- Slide 8: Where tailoring pays off ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "The real insight");
  s.addText("Segmentation helps selectively — not everywhere equally", {
    x: 0.6, y: 0.85, w: 11.8, h: 0.6, fontSize: 28, bold: true, color: INK, fontFace: "Cambria",
  });

  const segLabels = ["Budget rooms", "Small luxury", "Large luxury", "Mid-market seasonal", "Core units", "Rural fringe"];
  s.addChart(pres.charts.BAR, [
    { name: "Generic (whole market)", labels: segLabels, values: [134.1, 310.7, 266.7, 110.3, 141.6, 118.6] },
    { name: "Dedicated (per-segment)", labels: segLabels, values: [130.6, 216.7, 247.9, 86.6, 135.3, 119.6] },
  ], {
    x: 0.6, y: 1.85, w: 11.9, h: 4.3, barDir: "col", barGrouping: "clustered",
    chartColors: [MUTED, CORAL],
    chartArea: { fill: { color: WHITE } },
    catAxisLabelColor: MUTED, valAxisLabelColor: MUTED, catAxisLabelFontSize: 11,
    valGridLine: { color: "E2E8F0", size: 0.5 }, catGridLine: { style: "none" },
    showTitle: true, title: "RMSE by segment (AUD, lower is better)", titleColor: INK, titleFontSize: 14,
    legendPos: "b",
  });
  pageNum(s, 8);
}

// ---------- Slide 9: SHAP in business language ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "What actually drives price");
  s.addText("Size sells the room. Demand adjusts the price. Location fine-tunes it.", {
    x: 0.6, y: 0.85, w: 12.3, h: 0.9, fontSize: 26, bold: true, color: INK, fontFace: "Cambria",
  });

  const rows = [
    ["1", "What you're selling", "Bedrooms, bathrooms, capacity, room type", DEEPBLUE],
    ["2", "How busy you already are", "Occupancy rate — ranked 3rd overall, ahead of location", TEAL],
    ["3", "Where and when", "Neighbourhood, lat/long, seasonal uplift — fine-tuning, not the baseline", "8AA6B1"],
  ];
  let y = 2.1;
  rows.forEach((r) => {
    s.addShape(pres.shapes.OVAL, { x: 0.7, y, w: 0.55, h: 0.55, fill: { color: r[3] } });
    s.addText(r[0], { x: 0.7, y, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle", fontFace: "Cambria" });
    s.addText(r[1], { x: 1.5, y: y - 0.05, w: 5.0, h: 0.5, fontSize: 17, bold: true, color: INK, fontFace: "Calibri" });
    s.addText(r[2], { x: 1.5, y: y + 0.42, w: 10.5, h: 0.6, fontSize: 13, color: MUTED, fontFace: "Calibri" });
    y += 1.25;
  });

  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 6.0, w: 12.1, h: 1.0, rectRadius: 0.08, fill: { color: "EAF3DE" } });
  s.addText([
    { text: "Actionable pattern: ", options: { bold: true, color: "27500A" } },
    { text: "a listing with high occupancy at a flat price is under-priced. This is an automatable pricing alert — not just a research finding.", options: { color: "27500A" } },
  ], { x: 0.85, y: 6.15, w: 11.6, h: 0.7, fontSize: 14, fontFace: "Calibri", valign: "top" });
}

// ---------- Slide 10: The research gap ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  sectionLabel(s, "The research gap");
  s.addText([{ text: "Luxury and bespoke properties are where every model struggles most", options: { color: WHITE } }], {
    x: 0.6, y: 0.85, w: 12.2, h: 0.9, fontSize: 27, bold: true, fontFace: "Cambria",
  });

  const cards = [
    ["1.3%", "of listings are the small luxury segment — 30% less data than needed to fully trust the model"],
    ["$217–248", "RMSE for luxury segments — nearly double the mid-market's $87"],
    ["30%", "error cut from dedicated modelling in the luxury segment — the largest gain anywhere, but the gap doesn't close"],
  ];
  const cw = 3.85, gap = 0.2, sx = 0.6, sy = 2.15;
  cards.forEach((c, i) => {
    const x = sx + i * (cw + gap);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y: sy, w: cw, h: 2.7, rectRadius: 0.08, fill: { color: DEEPBLUE },
    });
    s.addText(c[0], { x: x + 0.2, y: sy + 0.25, w: cw - 0.4, h: 0.8, fontSize: 32, bold: true, color: MINT, fontFace: "Cambria" });
    s.addText(c[1], { x: x + 0.2, y: sy + 1.1, w: cw - 0.4, h: 1.4, fontSize: 13, color: OFFWHITE, fontFace: "Calibri", valign: "top" });
  });

  s.addText("Standard Airbnb-focused literature reports one aggregate accuracy number — which hides this entirely, because 65% of listings are easy to price. Only segment-level evaluation reveals where pricing actually fails.", {
    x: 0.6, y: 5.15, w: 12.1, h: 1.3, fontSize: 15, color: OFFWHITE, fontFace: "Calibri", valign: "top", italic: true,
  });
  pageNum(s, 10);
}

// ---------- Slide 11: What we'd do next ----------
{
  const s = pres.addSlide();
  s.background = { color: WHITE };
  sectionLabel(s, "Next steps");
  s.addText("Where the next investment should go", {
    x: 0.6, y: 0.85, w: 10, h: 0.6, fontSize: 28, bold: true, color: INK, fontFace: "Cambria",
  });

  const items = [
    ["Richer luxury signal", "Bring in photos and descriptions — the one place structured data has hit its ceiling"],
    ["More luxury data", "266–2,828 listings isn't enough to fully trust segment-level evaluation"],
    ["Operational alerting", "Turn the occupancy-vs-price pattern into a live ‘underpriced listing’ flag"],
    ["Selective rollout", "Apply segment-aware pricing where it helps (luxury, seasonal) — skip it where it doesn't (core, budget)"],
  ];
  const cw = 5.7, ch = 2.0, gapx = 0.3, gapy = 0.3, sx = 0.6, sy = 1.8;
  items.forEach((it, i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = sx + col * (cw + gapx), y = sy + row * (ch + gapy);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, {
      x, y, w: cw, h: ch, rectRadius: 0.08, fill: { color: OFFWHITE }, line: { color: "E2E8F0", width: 1 },
    });
    s.addText(String(i + 1).padStart(2, "0"), { x: x + 0.25, y: y + 0.2, w: 1.2, h: 0.5, fontSize: 20, bold: true, color: TEAL, fontFace: "Cambria" });
    s.addText(it[0], { x: x + 0.25, y: y + 0.75, w: cw - 0.5, h: 0.45, fontSize: 16, bold: true, color: INK, fontFace: "Calibri" });
    s.addText(it[1], { x: x + 0.25, y: y + 1.2, w: cw - 0.5, h: 0.7, fontSize: 12.5, color: MUTED, fontFace: "Calibri", valign: "top" });
  });
  pageNum(s, 11);
}

// ---------- Slide 12: Closing ----------
{
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addText("The takeaway", { x: 0.8, y: 2.0, w: 8, h: 0.5, fontSize: 15, color: TEAL, bold: true, fontFace: "Calibri", charSpacing: 2 });
  s.addText("Data-driven segmentation beats one-size-fits-all pricing — selectively, measurably, and with a clear map of where the next investment should go.", {
    x: 0.8, y: 2.5, w: 11.5, h: 2.2, fontSize: 28, bold: true, color: WHITE, fontFace: "Cambria", valign: "top",
  });
  s.addText("Full methodology, code, and results: github.com/Gr150/Dynamic-pricing-STR-aligned-final", {
    x: 0.8, y: 5.4, w: 11, h: 0.5, fontSize: 14, color: MINT, fontFace: "Calibri",
  });
}

pres.writeFile({ fileName: "Melbourne_Dynamic_Pricing_Business_Story.pptx" }).then(() => console.log("done"));
