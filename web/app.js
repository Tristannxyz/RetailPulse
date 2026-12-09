/* RetailPulse — HTML/CSS/JS + Plotly.js Dashboard */

const CSV_URL = "../data/processed/orders_cleaned.csv";
const DISCOUNT_BANDS = ["No Discount", "Low (1-15%)", "Medium (16-30%)", "High (>30%)"];
const MONTH_ORDER = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const PLOT_CONFIG = { responsive: true, displayModeBar: false };

const PALETTE = {
  blue: "#3b82f6",
  blueDeep: "#1d4ed8",
  emerald: "#10b981",
  rose: "#ef4444",
  amber: "#f59e0b",
  slate: "#64748b"
};

const US_STATE_ABBR = {
  Alabama: "AL", Alaska: "AK", Arizona: "AZ", Arkansas: "AR", California: "CA",
  Colorado: "CO", Connecticut: "CT", Delaware: "DE", "District of Columbia": "DC",
  Florida: "FL", Georgia: "GA", Hawaii: "HI", Idaho: "ID", Illinois: "IL",
  Indiana: "IN", Iowa: "IA", Kansas: "KS", Kentucky: "KY", Louisiana: "LA",
  Maine: "ME", Maryland: "MD", Massachusetts: "MA", Michigan: "MI", Minnesota: "MN",
  Mississippi: "MS", Missouri: "MO", Montana: "MT", Nebraska: "NE", Nevada: "NV",
  "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
  "North Carolina": "NC", "North Dakota": "ND", Ohio: "OH", Oklahoma: "OK",
  Oregon: "OR", Pennsylvania: "PA", "Rhode Island": "RI", "South Carolina": "SC",
  "South Dakota": "SD", Tennessee: "TN", Texas: "TX", Utah: "UT", Vermont: "VT",
  Virginia: "VA", Washington: "WA", "West Virginia": "WV", Wisconsin: "WI", Wyoming: "WY"
};

const PAGE_META = {
  overview: ["Executive Overview", "Sample Superstore performance across 2023–2026"],
  sales: ["Sales Performance", "Monthly/annual trends, YoY growth, and seasonality"],
  products: ["Product Performance", "Category, sub-category, and top/bottom SKU profit"],
  customers: ["Customer Analysis", "Segments, top accounts, frequency, and AOV"],
  regions: ["Regional Analysis", "Managers, US choropleth map, and state rankings"],
  profitability: ["Profitability & Discounts", "Discount erosion and loss-making products"],
  returns: ["Returns & Insights", "Return rates and data-backed recommendations"]
};

const state = {
  raw: [],
  filtered: [],
  page: "overview",
  minDate: "",
  maxDate: ""
};

/* ---------- Formatting Helpers ---------- */
const fmtUsd = (n, dec = 0) => {
  const sign = n < 0 ? "-" : "";
  return `${sign}$${Math.abs(n).toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec })}`;
};
const fmtCompactUsd = (n) => {
  const abs = Math.abs(n);
  const sign = n < 0 ? "-" : "";
  if (abs >= 1e6) return `${sign}$${(abs / 1e6).toFixed(2)}M`;
  if (abs >= 1e3) return `${sign}$${(abs / 1e3).toFixed(1)}K`;
  return fmtUsd(n, 0);
};
const fmtInt = (n) => Math.round(n).toLocaleString("en-US");
const fmtPct = (n, dec = 2) => `${n.toFixed(dec)}%`;
const isDark = () => document.documentElement.getAttribute("data-theme") === "dark";

function chartLayout(extra = {}) {
  const dark = isDark();
  const grid = dark ? "rgba(255,255,255,0.07)" : "rgba(15,23,42,0.07)";
  const text = dark ? "#9ca3af" : "#6b7280";
  const hoverBg = dark ? "#181c26" : "#ffffff";
  const hoverBorder = dark ? "#2d3548" : "#e5e7eb";

  return {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: "Inter, sans-serif", color: text, size: 11.5 },
    margin: { l: 54, r: 16, t: 18, b: 36, ...extra.margin },
    xaxis: {
      showgrid: false,
      zeroline: false,
      linecolor: grid,
      tickfont: { color: text, size: 11 },
      ...extra.xaxis
    },
    yaxis: {
      showgrid: true,
      gridcolor: grid,
      griddash: "dot",
      zeroline: false,
      tickfont: { color: text, size: 11 },
      ...extra.yaxis
    },
    legend: {
      orientation: "h",
      y: 1.08,
      x: 1,
      xanchor: "right",
      font: { size: 11.5, color: dark ? "#d1d5db" : "#374151" },
      ...extra.legend
    },
    hoverlabel: {
      bgcolor: hoverBg,
      bordercolor: hoverBorder,
      font: { family: "Inter, sans-serif", size: 12, color: dark ? "#f3f4f6" : "#111827" }
    },
    bargap: 0.28,
    bargroupgap: 0.14,
    ...Object.fromEntries(
      Object.entries(extra).filter(([k]) => !["margin", "xaxis", "yaxis", "legend"].includes(k))
    )
  };
}

function cardHtml(title, subtitle, bodyHtml, footerHtml = "") {
  return `
    <div class="card">
      <div class="card-header">
        <div class="card-title">${title}</div>
        ${subtitle ? `<div class="card-sub">${subtitle}</div>` : ""}
      </div>
      ${bodyHtml}
      ${footerHtml ? `<div class="card-footer-note">${footerHtml}</div>` : ""}
    </div>`;
}

/* ---------- Data Loading & Filtering ---------- */
function parseRow(r) {
  const orderDate = String(r["Order Date"] || "").slice(0, 10);
  return {
    orderId: r["Order ID"],
    orderDate,
    orderYear: Number(r["Order Year"]),
    orderMonthName: r["Order Month Name"],
    orderYearMonth: r["Order Year-Month"],
    shipMode: r["Ship Mode"],
    shippingDays: Number(r["Shipping Days"]) || 0,
    customerId: r["Customer ID"],
    customerName: r["Customer Name"],
    segment: r["Segment"],
    country: r["Country/Region"],
    state: r["State/Province"],
    region: r["Region"],
    manager: r["Regional Manager"],
    category: r["Category"],
    subCategory: r["Sub-Category"],
    productName: r["Product Name"],
    sales: Number(r["Sales"]) || 0,
    quantity: Number(r["Quantity"]) || 0,
    discount: Number(r["Discount"]) || 0,
    discountBand: r["Discount Band"],
    profit: Number(r["Profit"]) || 0,
    marginPct: Number(r["Profit Margin %"]) || 0,
    isReturned: String(r["Is Returned"]).toLowerCase() === "true",
    netSales: Number(r["Net Sales"]) || 0,
    netProfit: Number(r["Net Profit"]) || 0
  };
}

function initFilters(rows) {
  const dates = rows.map((r) => r.orderDate).filter(Boolean).sort();
  state.minDate = dates[0];
  state.maxDate = dates[dates.length - 1];

  const startEl = document.getElementById("startDate");
  const endEl = document.getElementById("endDate");
  startEl.min = endEl.min = state.minDate;
  startEl.max = endEl.max = state.maxDate;
  startEl.value = state.minDate;
  endEl.value = state.maxDate;

  const fillSelect = (id, key) => {
    const sel = document.getElementById(id);
    const vals = [...new Set(rows.map((r) => r[key]).filter(Boolean))].sort();
    vals.forEach((v) => {
      const opt = document.createElement("option");
      opt.value = v;
      opt.textContent = v;
      sel.appendChild(opt);
    });
  };
  fillSelect("regionFilter", "region");
  fillSelect("categoryFilter", "category");
  fillSelect("segmentFilter", "segment");
}

function applyFilters() {
  const start = document.getElementById("startDate").value;
  const end = document.getElementById("endDate").value;
  const reg = document.getElementById("regionFilter").value;
  const cat = document.getElementById("categoryFilter").value;
  const seg = document.getElementById("segmentFilter").value;

  state.filtered = state.raw.filter((r) => {
    if (start && r.orderDate < start) return false;
    if (end && r.orderDate > end) return false;
    if (reg !== "ALL" && r.region !== reg) return false;
    if (cat !== "ALL" && r.category !== cat) return false;
    if (seg !== "ALL" && r.segment !== seg) return false;
    return true;
  });

  document.getElementById("rowCountBadge").textContent =
    `${fmtInt(state.filtered.length)} / ${fmtInt(state.raw.length)} items`;

  const empty = state.filtered.length === 0;
  document.getElementById("emptyBanner").classList.toggle("hidden", !empty);
  document.getElementById("pageContent").classList.toggle("hidden", empty);
  if (!empty) renderCurrentPage();
}

/* ---------- Aggregations ---------- */
function computeKpis(rows) {
  const sales = rows.reduce((s, r) => s + r.sales, 0);
  const profit = rows.reduce((s, r) => s + r.profit, 0);
  const netSales = rows.reduce((s, r) => s + r.netSales, 0);
  const qty = rows.reduce((s, r) => s + r.quantity, 0);
  const orders = new Set(rows.map((r) => r.orderId)).size;
  const customers = new Set(rows.map((r) => r.customerId)).size;
  const retOrders = new Set(rows.filter((r) => r.isReturned).map((r) => r.orderId)).size;
  const retItems = rows.filter((r) => r.isReturned).length;
  const shipSum = rows.reduce((s, r) => s + r.shippingDays, 0);

  return {
    sales,
    profit,
    netSales,
    marginPct: sales ? (profit / sales) * 100 : 0,
    orders,
    qty,
    customers,
    aov: orders ? sales / orders : 0,
    retOrderPct: orders ? (retOrders / orders) * 100 : 0,
    retItemPct: rows.length ? (retItems / rows.length) * 100 : 0,
    avgShip: rows.length ? shipSum / rows.length : 0
  };
}

function groupBy(rows, keyFn) {
  const map = new Map();
  for (const r of rows) {
    const k = keyFn(r);
    if (!map.has(k)) {
      map.set(k, { key: k, sales: 0, profit: 0, qty: 0, count: 0, retCount: 0, orders: new Set(), sample: r });
    }
    const g = map.get(k);
    g.sales += r.sales;
    g.profit += r.profit;
    g.qty += r.quantity;
    g.count += 1;
    if (r.isReturned) g.retCount += 1;
    g.orders.add(r.orderId);
  }
  return [...map.values()].map((g) => ({
    ...g,
    orderCount: g.orders.size,
    marginPct: g.sales ? (g.profit / g.sales) * 100 : 0,
    retRatePct: g.count ? (g.retCount / g.count) * 100 : 0
  }));
}

function kpiHtml(cards) {
  return `<div class="kpi-grid">${cards.map((c) => {
    const cls = c.pos === null ? "neutral" : c.pos ? "pos" : "neg";
    return `
    <div class="kpi-card">
      <div class="kpi-label">${c.label}</div>
      <div class="kpi-value">${c.value}</div>
      ${c.delta !== undefined && c.delta !== null ? `<span class="kpi-delta ${cls}">${c.delta}</span>` : ""}
    </div>`;
  }).join("")}</div>`;
}

function tableHtml(headers, rows) {
  return `<div class="table-wrap"><table>
    <thead><tr>${headers.map((h) => `<th class="${h.num ? "num" : ""}">${h.label}</th>`).join("")}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${r.map((c, i) => `<td class="${headers[i].num ? "num" : ""} ${c.cls || ""}">${c.val ?? c}</td>`).join("")}</tr>`).join("")}</tbody>
  </table></div>`;
}

/* ---------- Page Renderers ---------- */
function renderOverview(rows) {
  const k = computeKpis(rows);
  const years = [...new Set(rows.map((r) => r.orderYear))].sort();
  let deltas = {};
  if (years.length >= 2) {
    const cur = computeKpis(rows.filter((r) => r.orderYear === years[years.length - 1]));
    const prv = computeKpis(rows.filter((r) => r.orderYear === years[years.length - 2]));
    const pct = (a, b) => (b ? ((a - b) / b) * 100 : 0);
    const s = ` YoY`;
    deltas = {
      sales: { txt: `${pct(cur.sales, prv.sales) >= 0 ? "+" : ""}${pct(cur.sales, prv.sales).toFixed(1)}%${s}`, pos: cur.sales >= prv.sales },
      profit: { txt: `${pct(cur.profit, prv.profit) >= 0 ? "+" : ""}${pct(cur.profit, prv.profit).toFixed(1)}%${s}`, pos: cur.profit >= prv.profit },
      margin: { txt: `${(cur.marginPct - prv.marginPct) >= 0 ? "+" : ""}${(cur.marginPct - prv.marginPct).toFixed(2)} pts`, pos: cur.marginPct >= prv.marginPct },
      orders: { txt: `${pct(cur.orders, prv.orders) >= 0 ? "+" : ""}${pct(cur.orders, prv.orders).toFixed(1)}%${s}`, pos: cur.orders >= prv.orders }
    };
  }

  const monthly = groupBy(rows, (r) => r.orderYearMonth).sort((a, b) => a.key.localeCompare(b.key));
  const bestM = monthly.reduce((a, b) => (b.sales > a.sales ? b : a), monthly[0]);

  document.getElementById("pageContent").innerHTML = `
    ${kpiHtml([
      { label: "Total Sales", value: fmtUsd(k.sales), delta: deltas.sales?.txt, pos: deltas.sales?.pos },
      { label: "Total Profit", value: fmtUsd(k.profit), delta: deltas.profit?.txt, pos: deltas.profit?.pos },
      { label: "Profit Margin", value: fmtPct(k.marginPct), delta: deltas.margin?.txt, pos: deltas.margin?.pos },
      { label: "Total Orders", value: fmtInt(k.orders), delta: deltas.orders?.txt, pos: deltas.orders?.pos },
      { label: "Total Quantity", value: fmtInt(k.qty) },
      { label: "Avg Order Value", value: fmtUsd(k.aov) }
    ])}
    ${cardHtml(
      "Monthly Revenue & Profit",
      `${monthly[0]?.key || ""} to ${monthly[monthly.length - 1]?.key || ""}`,
      `<div class="chart-box tall" id="chartMonthly"></div>`,
      `Peak monthly revenue occurred in <strong>${bestM.key}</strong> with <strong>${fmtUsd(bestM.sales)}</strong> in sales and <strong>${fmtUsd(bestM.profit)}</strong> in profit.`
    )}
  `;

  Plotly.newPlot("chartMonthly", [
    {
      x: monthly.map((m) => m.key),
      y: monthly.map((m) => m.sales),
      name: "Sales",
      type: "scatter",
      mode: "lines",
      line: { color: PALETTE.blue, width: 2.5, shape: "spline", smoothing: 0.45 },
      fill: "tozeroy",
      fillcolor: "rgba(59, 130, 246, 0.08)",
      hovertemplate: "Sales: $%{y:,.0f}<extra></extra>"
    },
    {
      x: monthly.map((m) => m.key),
      y: monthly.map((m) => m.profit),
      name: "Profit",
      type: "scatter",
      mode: "lines",
      line: { color: PALETTE.emerald, width: 2.2, shape: "spline", smoothing: 0.45 },
      fill: "tozeroy",
      fillcolor: "rgba(16, 185, 129, 0.08)",
      hovertemplate: "Profit: $%{y:,.0f}<extra></extra>"
    }
  ], chartLayout({
    hovermode: "x unified",
    yaxis: { tickprefix: "$", tickformat: "~s" }
  }), PLOT_CONFIG);
}

function matrixCellStyle(val, minVal, maxVal, dark) {
  const ratio = maxVal > minVal ? (val - minVal) / (maxVal - minVal) : 0.5;
  if (dark) {
    const bgAlpha = 0.22 + ratio * 0.78;
    const bg = ratio > 0.72
      ? `rgba(96, 165, 250, ${0.65 + ratio * 0.35})`
      : `rgba(37, 99, 235, ${bgAlpha.toFixed(2)})`;
    const color = ratio > 0.65 ? "#f8fafc" : "#cbd5e1";
    return `background:${bg};color:${color};`;
  }
  const lightness = 94 - ratio * 48;
  const sat = 75 + ratio * 15;
  const color = ratio > 0.58 ? "#ffffff" : "#1e3a8a";
  return `background:hsl(217, ${sat.toFixed(0)}%, ${lightness.toFixed(0)}%);color:${color};`;
}

function renderSales(rows) {
  const k = computeKpis(rows);
  const yearly = groupBy(rows, (r) => r.orderYear).sort((a, b) => a.key - b.key);
  const yoy = yearly.slice(1).map((y, i) => ({
    year: String(y.key),
    growth: yearly[i].sales ? ((y.sales - yearly[i].sales) / yearly[i].sales) * 100 : 0
  }));

  let deltas = {};
  if (yearly.length >= 2) {
    const cur = yearly[yearly.length - 1];
    const prv = yearly[yearly.length - 2];
    const pct = (a, b) => (b ? ((a - b) / b) * 100 : 0);
    const vs = ` vs ${prv.key}`;
    deltas = {
      sales: { txt: `${pct(cur.sales, prv.sales) >= 0 ? "+" : ""}${pct(cur.sales, prv.sales).toFixed(1)}%${vs}`, pos: cur.sales >= prv.sales },
      profit: { txt: `${pct(cur.profit, prv.profit) >= 0 ? "+" : ""}${pct(cur.profit, prv.profit).toFixed(1)}%${vs}`, pos: cur.profit >= prv.profit },
      margin: { txt: `${(cur.marginPct - prv.marginPct) >= 0 ? "+" : ""}${(cur.marginPct - prv.marginPct).toFixed(1)} pts${vs}`, pos: cur.marginPct >= prv.marginPct }
    };
  }

  const yrsAsc = yearly.map((y) => String(y.key));
  const yrsDesc = [...yrsAsc].reverse();

  // Seasonality matrix calculations (newest year on top)
  const cellMap = new Map();
  let minVal = Infinity;
  let maxVal = -Infinity;
  let peakCell = { yr: "", m: "", val: 0 };
  let q4Sales = 0;

  for (const yr of yrsDesc) {
    for (const m of MONTH_ORDER) {
      const val = rows
        .filter((r) => String(r.orderYear) === yr && r.orderMonthName === m)
        .reduce((s, r) => s + r.sales, 0);
      cellMap.set(`${yr}-${m}`, val);
      if (val < minVal) minVal = val;
      if (val > maxVal) {
        maxVal = val;
        peakCell = { yr, m, val };
      }
      if (m === "Oct" || m === "Nov" || m === "Dec") q4Sales += val;
    }
  }
  const q4Share = k.sales ? (q4Sales / k.sales) * 100 : 0;

  const firstYr = yearly[0];
  const lastYr = yearly[yearly.length - 1];
  const annualNote = yearly.length >= 2
    ? `<strong>Profit margin moved from ${firstYr.marginPct.toFixed(1)}% to ${lastYr.marginPct.toFixed(1)}%</strong> across ${yearly.length} years, ${lastYr.marginPct >= firstYr.marginPct ? "expanding alongside revenue growth." : "growing slightly slower than top-line sales."}`
    : `Showing single-year performance for ${firstYr?.key || "selected period"}.`;

  let yoyNote = "Select at least two years to compare year-over-year growth.";
  if (yoy.length >= 2) {
    const downYrs = yoy.filter((d) => d.growth < 0);
    const prev = yoy[yoy.length - 2];
    const curr = yoy[yoy.length - 1];
    const lead = downYrs.length === 1
      ? `<strong>${downYrs[0].year} was the only down year (${downYrs[0].growth.toFixed(1)}%).</strong>`
      : `<strong>${curr.year} closed at ${curr.growth >= 0 ? "+" : ""}${curr.growth.toFixed(1)}% YoY.</strong>`;
    yoyNote = `${lead} Growth moved from ${prev.growth >= 0 ? "+" : ""}${prev.growth.toFixed(1)}% in ${prev.year} to ${curr.growth >= 0 ? "+" : ""}${curr.growth.toFixed(1)}% in ${curr.year}.`;
  } else if (yoy.length === 1) {
    yoyNote = `<strong>${yoy[0].year} grew ${yoy[0].growth >= 0 ? "+" : ""}${yoy[0].growth.toFixed(1)}%</strong> compared to ${yearly[0].key}.`;
  }

  const dark = isDark();
  const matrixHtml = `
    <div class="matrix-wrap">
      <div class="matrix-grid">
        <div></div>
        ${MONTH_ORDER.map((m) => `<div class="matrix-col-head">${m}</div>`).join("")}
        ${yrsDesc.map((yr) => `
          <div class="matrix-row-label">${yr}</div>
          ${MONTH_ORDER.map((m) => {
            const val = cellMap.get(`${yr}-${m}`) || 0;
            const isPeak = yr === peakCell.yr && m === peakCell.m && val > 0;
            return `<div class="matrix-cell ${isPeak ? "peak" : ""}" style="${matrixCellStyle(val, minVal, maxVal, dark)}" title="${m} ${yr}: ${fmtUsd(val)}"></div>`;
          }).join("")}
        `).join("")}
      </div>
      <div class="matrix-legend">
        <span>Low</span>
        <div class="matrix-legend-bar"></div>
        <span>High</span>
      </div>
    </div>`;

  const allFiltersDefault =
    document.getElementById("regionFilter").value === "ALL" &&
    document.getElementById("categoryFilter").value === "ALL" &&
    document.getElementById("segmentFilter").value === "ALL" &&
    document.getElementById("startDate").value === state.minDate &&
    document.getElementById("endDate").value === state.maxDate;

  document.getElementById("pageContent").innerHTML = `
    ${kpiHtml([
      { label: "Total sales", value: fmtCompactUsd(k.sales), delta: deltas.sales?.txt, pos: deltas.sales?.pos },
      { label: "Total profit", value: fmtCompactUsd(k.profit), delta: deltas.profit?.txt, pos: deltas.profit?.pos },
      { label: "Profit margin", value: fmtPct(k.marginPct, 1), delta: deltas.margin?.txt, pos: deltas.margin?.pos },
      { label: "Order lines", value: fmtInt(rows.length), delta: allFiltersDefault ? "All filters applied" : "Filtered view", pos: null }
    ])}
    <div class="grid-2">
      ${cardHtml("Annual sales vs. profit", "Gross revenue and profit by year", `<div class="chart-box" id="chartYearly"></div>`, annualNote)}
      ${cardHtml("Year-over-year growth", "Annual revenue % change", `<div class="chart-box" id="chartYoy"></div>`, yoyNote)}
    </div>
    ${cardHtml(
      "Seasonality matrix",
      "Monthly revenue by year, in $K",
      matrixHtml,
      `<strong>Q4 brings in ${q4Share.toFixed(0)}% of all sales.</strong> The strongest month is ${peakCell.m} ${peakCell.yr} at ${fmtCompactUsd(peakCell.val)}, outlined above.`
    )}
  `;

  Plotly.newPlot("chartYearly", [
    {
      x: yrsAsc,
      y: yearly.map((y) => y.sales),
      name: "Sales",
      type: "bar",
      marker: { color: "#4f8df9", cornerradius: 6 },
      hovertemplate: "Sales: $%{y:,.0f}<extra></extra>"
    },
    {
      x: yrsAsc,
      y: yearly.map((y) => y.profit),
      name: "Profit",
      type: "bar",
      marker: { color: "#22c55e", cornerradius: 6 },
      hovertemplate: "Profit: $%{y:,.0f}<extra></extra>"
    }
  ], chartLayout({
    barmode: "group",
    bargap: 0.34,
    bargroupgap: 0.16,
    hovermode: "x unified",
    legend: { orientation: "h", y: 1.12, x: 0, xanchor: "left" },
    yaxis: { tickprefix: "$", tickformat: "~s" }
  }), PLOT_CONFIG);

  Plotly.newPlot("chartYoy", [
    {
      x: yoy.map((d) => d.year),
      y: yoy.map((d) => d.growth),
      type: "bar",
      text: yoy.map((d) => `${d.growth >= 0 ? "+" : ""}${d.growth.toFixed(1)}%`),
      textposition: "outside",
      cliponaxis: false,
      marker: { color: yoy.map((d) => (d.growth < 0 ? "#ef5350" : "#22c55e")), cornerradius: 6 },
      hovertemplate: "%{x}: %{y:.1f}%<extra></extra>"
    }
  ], chartLayout({
    bargap: 0.45,
    yaxis: { ticksuffix: "%", zeroline: true, zerolinecolor: isDark() ? "#475569" : "#cbd5e1", zerolinewidth: 1.5 }
  }), PLOT_CONFIG);
}

function renderProducts(rows) {
  const cats = groupBy(rows, (r) => r.category).sort((a, b) => b.sales - a.sales);
  const subs = groupBy(rows, (r) => r.subCategory).sort((a, b) => a.profit - b.profit);
  const prods = groupBy(rows, (r) => r.productName);
  const top10 = [...prods].sort((a, b) => b.profit - a.profit).slice(0, 10);
  const bot10 = [...prods].sort((a, b) => a.profit - b.profit).slice(0, 10);

  const bestSub = subs[subs.length - 1];
  const lossSubs = subs.filter((s) => s.profit < 0).sort((a, b) => a.profit - b.profit);
  const lossSubTotal = lossSubs.reduce((s, x) => s + x.profit, 0);

  const catsByMargin = [...cats].sort((a, b) => a.marginPct - b.marginPct);
  const lowCat = catsByMargin[0];
  const highCat = catsByMargin[catsByMargin.length - 1];
  const midCats = catsByMargin.slice(1);

  const catNote = cats.length >= 2
    ? `<strong>${lowCat.key} keeps ${lowCat.marginPct.toFixed(1)}% of its sales as profit</strong>, against ${midCats.map((c) => `${c.marginPct.toFixed(1)}% for ${c.key}`).join(" and ")}. The percentage above each profit bar is that margin.`
    : `<strong>${lowCat?.key || "Category"}</strong> achieves a ${lowCat ? lowCat.marginPct.toFixed(1) : "0.0"}% profit margin.`;

  const subNote = lossSubs.length
    ? `<strong>${lossSubs.length} sub-categories lose money</strong> (${lossSubs.map((s) => s.key).join(", ")}), ${fmtCompactUsd(lossSubTotal)} combined. ${lossSubs[0].key} alone accounts for ${fmtCompactUsd(lossSubs[0].profit)}.`
    : `<strong>All ${subs.length} sub-categories are profitable</strong> under the current filters.`;

  const topRatio = top10.length >= 2 && top10[1].profit > 0
    ? `, about ${(top10[0].profit / top10[1].profit).toFixed(1)} times the next product on the list.`
    : ".";
  const topNote = top10.length
    ? `<strong>${top10[0].key} earns ${fmtUsd(top10[0].profit)}</strong>${topRatio}`
    : "";

  const botLossRows = bot10.filter((p) => p.profit < 0);
  const botLossSum = botLossRows.reduce((s, p) => s + p.profit, 0);
  const botNote = botLossRows.length
    ? `<strong>${botLossRows.length} loss-making SKUs</strong> shown above combine for ${fmtUsd(botLossSum)} in losses.`
    : `No loss-making products under the current filters.`;

  document.getElementById("pageContent").innerHTML = `
    ${kpiHtml([
      { label: "Most profitable sub-category", value: bestSub ? bestSub.key : "—", delta: bestSub ? `${fmtCompactUsd(bestSub.profit)} profit` : null, pos: true },
      { label: "Sub-categories losing money", value: `${lossSubs.length} of ${subs.length}`, delta: lossSubs.length ? `${fmtCompactUsd(lossSubTotal)} combined` : "None losing money", pos: lossSubs.length === 0 },
      { label: `${lowCat ? lowCat.key : "Lowest"} profit margin`, value: lowCat ? fmtPct(lowCat.marginPct, 1) : "—", delta: highCat && highCat !== lowCat ? `vs ${fmtPct(highCat.marginPct, 1)} for ${highCat.key}` : null, pos: false }
    ])}
    <div class="grid-2">
      ${cardHtml("Sales and profit by category", "Top-level product mix", `<div class="chart-box" id="chartCat"></div>`, catNote)}
      ${cardHtml("Profit by sub-category", "Sorted from highest to lowest profit", `<div class="chart-box" id="chartSub"></div>`, subNote)}
    </div>
    <div class="grid-2">
      ${cardHtml("Most profitable products", "Highest total profit SKUs", tableHtml(
        [{ label: "Product" }, { label: "Sub-category" }, { label: "Sales", num: true }, { label: "Profit", num: true }],
        top10.map((p) => [p.key, p.sample.subCategory, fmtUsd(p.sales), { val: fmtUsd(p.profit), cls: "pos-text" }])
      ), topNote)}
      ${cardHtml("Loss-making products", "Lowest total profit SKUs", tableHtml(
        [{ label: "Product" }, { label: "Sub-category" }, { label: "Sales", num: true }, { label: "Profit", num: true }],
        bot10.map((p) => [p.key, p.sample.subCategory, fmtUsd(p.sales), { val: fmtUsd(p.profit), cls: p.profit < 0 ? "neg-text" : "pos-text" }])
      ), botNote)}
    </div>
  `;

  Plotly.newPlot("chartCat", [
    {
      x: cats.map((c) => c.key),
      y: cats.map((c) => c.sales),
      name: "Sales",
      type: "bar",
      marker: { color: "#4f8df9", cornerradius: 6 },
      hovertemplate: "Sales: $%{y:,.0f}<extra></extra>"
    },
    {
      x: cats.map((c) => c.key),
      y: cats.map((c) => c.profit),
      name: "Profit",
      type: "bar",
      text: cats.map((c) => fmtPct(c.marginPct, 1)),
      textposition: "outside",
      cliponaxis: false,
      marker: { color: "#22c55e", cornerradius: 6 },
      hovertemplate: "Profit: $%{y:,.0f}<extra></extra>"
    }
  ], chartLayout({
    barmode: "group",
    bargap: 0.34,
    bargroupgap: 0.16,
    hovermode: "x unified",
    legend: { orientation: "h", y: 1.12, x: 0, xanchor: "left" },
    yaxis: { tickprefix: "$", tickformat: "~s" }
  }), PLOT_CONFIG);

  const minSub = Math.min(0, ...subs.map((s) => s.profit));
  const maxSub = Math.max(0, ...subs.map((s) => s.profit));
  const padLeft = minSub < 0 ? minSub * 1.42 : 0;
  const padRight = maxSub * 1.2;

  Plotly.newPlot("chartSub", [
    {
      x: subs.map((s) => s.profit),
      y: subs.map((s) => s.key),
      type: "bar",
      orientation: "h",
      text: subs.map((s) => fmtCompactUsd(s.profit)),
      textposition: "outside",
      cliponaxis: false,
      marker: { color: subs.map((s) => (s.profit < 0 ? "#ef5350" : "#22c55e")), cornerradius: 5 },
      hovertemplate: "%{y}: $%{x:,.0f}<extra></extra>"
    }
  ], chartLayout({
    margin: { l: 96, r: 28, t: 10, b: 36 },
    bargap: 0.28,
    xaxis: {
      range: [padLeft, padRight],
      showgrid: true,
      gridcolor: isDark() ? "rgba(255,255,255,0.07)" : "rgba(15,23,42,0.07)",
      griddash: "dot",
      tickprefix: "$",
      tickformat: "~s",
      zeroline: true,
      zerolinecolor: isDark() ? "#475569" : "#cbd5e1",
      zerolinewidth: 1.5
    },
    yaxis: { showgrid: false, automargin: true }
  }), PLOT_CONFIG);
}

function renderCustomers(rows) {
  const k = computeKpis(rows);
  const segs = groupBy(rows, (r) => r.segment).sort((a, b) => b.sales - a.sales);
  const totalSales = segs.reduce((s, g) => s + g.sales, 0);
  const custs = groupBy(rows, (r) => r.customerName);
  const top10Desc = [...custs].sort((a, b) => b.sales - a.sales).slice(0, 10);
  const top10 = [...top10Desc].reverse();
  const top10Sum = top10Desc.reduce((s, c) => s + c.sales, 0);
  const top10Share = totalSales ? (top10Sum / totalSales) * 100 : 0;

  const segAovs = segs.map((s) => ({
    key: s.key,
    aov: s.orderCount ? s.sales / s.orderCount : 0
  }));
  const segAovSorted = [...segAovs].sort((a, b) => b.aov - a.aov);
  const topAovSeg = segAovSorted[0];
  const lowAovSeg = segAovSorted[segAovSorted.length - 1];

  // Exact frequency distribution (unique orders per customer)
  const freqMap = new Map();
  for (const c of custs) {
    freqMap.set(c.orderCount, (freqMap.get(c.orderCount) || 0) + 1);
  }
  const freqEntries = [...freqMap.entries()].sort((a, b) => a[0] - b[0]);
  const modeEntry = freqEntries.reduce((a, b) => (b[1] > a[1] ? b : a), freqEntries[0] || [0, 0]);
  const avgOrdersPerCust = custs.length ? custs.reduce((s, c) => s + c.orderCount, 0) / custs.length : 0;
  const midBandCount = custs.filter((c) => c.orderCount >= 4 && c.orderCount <= 7).length;
  const midBandPct = custs.length ? (midBandCount / custs.length) * 100 : 0;

  const surface = isDark() ? "#11141b" : "#ffffff";
  const segColors = { Consumer: "#4f8df9", Corporate: "#f59e0b", "Home Office": "#22c55e" };

  // Dynamic footer takeaways
  const topSeg = segs[0];
  const otherSegs = segs.slice(1).map((s) => `${s.key} ${totalSales ? ((s.sales / totalSales) * 100).toFixed(1) : "0.0"}%`);
  const segNote = topSeg
    ? `<strong>${topSeg.key} brings ${totalSales ? ((topSeg.sales / totalSales) * 100).toFixed(1) : "0.0"}% of sales</strong> (about ${fmtCompactUsd(topSeg.sales)})${otherSegs.length ? `. ${otherSegs.join(" and add ")}.` : "."}`
    : "";

  const custRatio = top10Desc.length >= 2 && top10Desc[1].sales > 0
    ? `, about ${(top10Desc[0].sales / top10Desc[1].sales).toFixed(1)} times the next customer, ${top10Desc[1].key}.`
    : ".";
  const topCustNote = top10Desc.length
    ? `<strong>${top10Desc[0].key} leads at ${fmtCompactUsd(top10Desc[0].sales)}</strong>${custRatio} The top 10 together make up ${top10Share.toFixed(1)}% of sales.`
    : "";

  const aovGap = topAovSeg && lowAovSeg ? Math.round(topAovSeg.aov - lowAovSeg.aov) : 0;
  const aovNote = topAovSeg
    ? `<strong>${topAovSeg.key} orders are worth the most (${fmtUsd(topAovSeg.aov)})</strong>, ${fmtUsd(aovGap)} above ${lowAovSeg.key}. The gap between segments is modest, so revenue leadership comes from order volume.`
    : "";

  const freqNote = custs.length
    ? `<strong>${midBandPct.toFixed(0)}% of customers place 4 to 7 orders.</strong> ${modeEntry[0]} orders is the most common (${modeEntry[1]} customers) and the average is about ${avgOrdersPerCust.toFixed(1)} orders per customer.`
    : "";

  document.getElementById("pageContent").innerHTML = `
    ${kpiHtml([
      { label: "Top 10 customers share of sales", value: fmtPct(top10Share, 1), delta: `${fmtCompactUsd(top10Sum)} combined`, pos: null },
      { label: "Highest average order value", value: topAovSeg ? topAovSeg.key : "—", delta: topAovSeg ? `${fmtUsd(topAovSeg.aov)} per order` : null, pos: null },
      { label: "Most common purchase count", value: `${modeEntry[0]} orders`, delta: `${fmtInt(modeEntry[1])} customers`, pos: null }
    ])}
    <div class="grid-2">
      ${cardHtml("Revenue by customer segment", "Share of gross sales", `<div class="chart-box" id="chartSeg"></div>`, segNote)}
      ${cardHtml("Top 10 customers", "Ranked by total revenue", `<div class="chart-box" id="chartTopCust"></div>`, topCustNote)}
    </div>
    <div class="grid-2">
      ${cardHtml("Average order value by segment", "Revenue per unique order", `<div class="chart-box" id="chartAovSeg"></div>`, aovNote)}
      ${cardHtml("Purchase frequency", "Customers by number of unique orders", `<div class="chart-box" id="chartFreq"></div>`, freqNote)}
    </div>
  `;

  Plotly.newPlot("chartSeg", [
    {
      labels: segs.map((s) => `${s.key} ${fmtUsd(s.sales / 1000, 0)}K`),
      values: segs.map((s) => s.sales),
      type: "pie",
      hole: 0.66,
      textinfo: "percent",
      textposition: "outside",
      marker: {
        colors: segs.map((s) => segColors[s.key] || PALETTE.blue),
        line: { color: surface, width: 2.5 }
      },
      hovertemplate: "%{label}<br>$%{value:,.0f} (%{percent})<extra></extra>"
    }
  ], chartLayout({
    margin: { l: 20, r: 20, t: 20, b: 36 },
    legend: { orientation: "h", y: -0.08, x: 0.5, xanchor: "center" },
    annotations: [{
      text: `<b>${fmtCompactUsd(totalSales)}</b><br><span style="font-size:11px;color:${isDark() ? "#9ca3af" : "#6b7280"}">Total sales</span>`,
      x: 0.5, y: 0.5, showarrow: false,
      font: { size: 17, color: isDark() ? "#f3f4f6" : "#111827" }
    }]
  }), PLOT_CONFIG);

  const maxCust = Math.max(0, ...top10.map((c) => c.sales));
  Plotly.newPlot("chartTopCust", [
    {
      x: top10.map((c) => c.sales),
      y: top10.map((c) => c.key),
      type: "bar",
      orientation: "h",
      text: top10.map((c) => fmtCompactUsd(c.sales)),
      textposition: "outside",
      cliponaxis: false,
      marker: { color: "#4f8df9", cornerradius: 5 },
      hovertemplate: "%{y}<br>Sales: $%{x:,.0f}<extra></extra>"
    }
  ], chartLayout({
    margin: { l: 118, r: 30, t: 8, b: 34 },
    bargap: 0.3,
    xaxis: {
      range: [0, maxCust * 1.18],
      showgrid: true,
      gridcolor: isDark() ? "rgba(255,255,255,0.07)" : "rgba(15,23,42,0.07)",
      griddash: "dot",
      tickprefix: "$",
      tickformat: "~s"
    },
    yaxis: { showgrid: false, automargin: true }
  }), PLOT_CONFIG);

  const maxAov = Math.max(k.aov, ...segAovs.map((s) => s.aov));
  Plotly.newPlot("chartAovSeg", [
    {
      x: segAovs.map((s) => s.key),
      y: segAovs.map((s) => s.aov),
      type: "bar",
      text: segAovs.map((s) => fmtUsd(s.aov)),
      textposition: "outside",
      cliponaxis: false,
      marker: { color: segAovs.map((s) => segColors[s.key] || PALETTE.blue), cornerradius: 6 },
      hovertemplate: "%{x}: $%{y:,.2f}<extra></extra>"
    }
  ], chartLayout({
    bargap: 0.42,
    yaxis: { tickprefix: "$", range: [0, maxAov * 1.18] },
    shapes: [{
      type: "line",
      xref: "paper", x0: 0, x1: 1,
      y0: k.aov, y1: k.aov,
      line: { color: isDark() ? "#cbd5e1" : "#64748b", width: 1.2, dash: "dot" }
    }],
    annotations: [{
      xref: "paper", x: 0.99, xanchor: "right",
      y: k.aov, yanchor: "bottom",
      text: `Overall ${fmtUsd(k.aov)}`,
      showarrow: false,
      font: { size: 11, color: isDark() ? "#e5e7eb" : "#374151" }
    }]
  }), PLOT_CONFIG);

  const mutedBar = isDark() ? "#335899" : "#93c5fd";
  Plotly.newPlot("chartFreq", [
    {
      x: freqEntries.map((e) => e[0]),
      y: freqEntries.map((e) => e[1]),
      type: "bar",
      marker: {
        color: freqEntries.map((e) => (e[0] === modeEntry[0] ? "#4f8df9" : mutedBar)),
        cornerradius: 5
      },
      hovertemplate: "%{x} orders<br>%{y} customers<extra></extra>"
    }
  ], chartLayout({
    bargap: 0.25,
    xaxis: { title: { text: "Unique orders per customer", font: { size: 11 } }, dtick: 2 },
    yaxis: { title: "" }
  }), PLOT_CONFIG);
}

function renderRegions(rows) {
  const regs = groupBy(rows, (r) => r.region).sort((a, b) => b.sales - a.sales);
  const regsByMargin = [...regs].sort((a, b) => b.marginPct - a.marginPct);
  const bestReg = regsByMargin[0];
  const worstReg = regsByMargin[regsByMargin.length - 1];

  const usRows = rows.filter((r) => r.country === "United States" && US_STATE_ABBR[r.state]);
  const usStates = groupBy(usRows, (r) => r.state);
  const usSalesTotal = usRows.reduce((s, r) => s + r.sales, 0);
  const usTop2 = [...usStates].sort((a, b) => b.sales - a.sales).slice(0, 2);
  const usTop2Share = usSalesTotal ? (usTop2.reduce((s, x) => s + x.sales, 0) / usSalesTotal) * 100 : 0;

  const allStates = groupBy(rows, (r) => (r.country === "United States" ? r.state : `${r.state} (${r.country})`));
  const top10 = [...allStates].sort((a, b) => b.profit - a.profit).slice(0, 10);
  const lossStates = [...allStates].filter((s) => s.profit < 0).sort((a, b) => a.profit - b.profit);
  const bot10 = lossStates.length ? lossStates.slice(0, 10) : [...allStates].sort((a, b) => a.profit - b.profit).slice(0, 10);
  const lossShownSum = bot10.filter((s) => s.profit < 0).reduce((s, x) => s + x.profit, 0);
  const worstState = bot10[0];

  const regNote = bestReg && worstReg
    ? `<strong>${bestReg.key} keeps ${bestReg.marginPct.toFixed(1)}% of sales as profit; ${worstReg.key} keeps ${worstReg.marginPct.toFixed(1)}%.</strong> The percentage above each profit bar is the region's margin.`
    : "";

  const mapNote = usTop2.length >= 2
    ? `<strong>${usTop2[0].key} and ${usTop2[1].key} make up about ${usTop2Share.toFixed(0)}% of US sales.</strong>${lossStates.length ? ` ${lossStates.length} states currently operate at a net loss.` : ""}`
    : "";

  const topStateNote = top10.length >= 2
    ? `<strong>${top10[0].key} leads at ${fmtCompactUsd(top10[0].profit)} profit</strong> (${fmtPct(top10[0].marginPct, 1)} margin), followed by ${top10[1].key} at ${fmtCompactUsd(top10[1].profit)} (${fmtPct(top10[1].marginPct, 1)} margin).`
    : "";

  const worstByMargin = [...bot10].sort((a, b) => a.marginPct - b.marginPct)[0];
  const botStateNote = lossStates.length
    ? `<strong>The ${bot10.filter((s) => s.profit < 0).length} states shown lose ${fmtCompactUsd(lossShownSum)} in total</strong>, led by ${worstState.key} at ${fmtCompactUsd(worstState.profit)}. ${worstByMargin ? `${worstByMargin.key} has the worst margin at ${fmtPct(worstByMargin.marginPct, 1)}.` : ""}`
    : `No loss-making states or provinces under the current filters.`;

  document.getElementById("pageContent").innerHTML = `
    ${kpiHtml([
      { label: "Highest regional margin", value: bestReg ? `${bestReg.key} ${fmtPct(bestReg.marginPct, 1)}` : "—", delta: bestReg ? bestReg.sample.manager : null, pos: true },
      { label: "Lowest regional margin", value: worstReg ? `${worstReg.key} ${fmtPct(worstReg.marginPct, 1)}` : "—", delta: worstReg ? worstReg.sample.manager : null, pos: false },
      { label: "Combined loss, states shown", value: lossStates.length ? fmtCompactUsd(lossShownSum) : "$0", delta: worstState && worstState.profit < 0 ? `${worstState.key} is the largest at ${fmtCompactUsd(worstState.profit)}` : "All territories profitable", pos: lossStates.length === 0 }
    ])}
    <div class="grid-2">
      ${cardHtml("Regional and manager performance", "Gross sales and profit by territory", `<div class="chart-box" id="chartReg"></div>`, regNote)}
      ${cardHtml("US sales distribution", "State-level gross sales", `<div class="chart-box" id="chartUsMap"></div>`, mapNote)}
    </div>
    <div class="grid-2">
      ${cardHtml("Top states by profit", "Highest profit territories", tableHtml(
        [{ label: "Location" }, { label: "Sales", num: true }, { label: "Profit", num: true }, { label: "Margin", num: true }],
        top10.map((s) => [s.key, fmtUsd(s.sales), { val: fmtUsd(s.profit), cls: "pos-text" }, { val: fmtPct(s.marginPct, 1), cls: s.marginPct >= 0 ? "pos-text" : "neg-text" }])
      ), topStateNote)}
      ${cardHtml("Bottom states by profit", "Lowest profit territories", tableHtml(
        [{ label: "Location" }, { label: "Sales", num: true }, { label: "Profit", num: true }, { label: "Margin", num: true }],
        bot10.map((s) => [s.key, fmtUsd(s.sales), { val: fmtUsd(s.profit), cls: s.profit < 0 ? "neg-text" : "pos-text" }, { val: fmtPct(s.marginPct, 1), cls: s.marginPct < 0 ? "neg-text" : "pos-text" }])
      ), botStateNote)}
    </div>
  `;

  Plotly.newPlot("chartReg", [
    {
      x: regs.map((r) => `${r.key}<br>${r.sample.manager}`),
      y: regs.map((r) => r.sales),
      name: "Sales",
      type: "bar",
      marker: { color: "#4f8df9", cornerradius: 6 },
      hovertemplate: "Sales: $%{y:,.0f}<extra></extra>"
    },
    {
      x: regs.map((r) => `${r.key}<br>${r.sample.manager}`),
      y: regs.map((r) => r.profit),
      name: "Profit",
      type: "bar",
      text: regs.map((r) => fmtPct(r.marginPct, 1)),
      textposition: "outside",
      cliponaxis: false,
      marker: { color: "#22c55e", cornerradius: 6 },
      hovertemplate: "Profit: $%{y:,.0f}<extra></extra>"
    }
  ], chartLayout({
    barmode: "group",
    bargap: 0.34,
    bargroupgap: 0.16,
    hovermode: "x unified",
    legend: { orientation: "h", y: 1.12, x: 0, xanchor: "left" },
    yaxis: { tickprefix: "$", tickformat: "~s" }
  }), PLOT_CONFIG);

  const mapScale = isDark()
    ? [[0, "#1e293b"], [0.4, "#1d4ed8"], [1, "#60a5fa"]]
    : [[0, "#eff6ff"], [0.4, "#60a5fa"], [1, "#1e3a8a"]];

  Plotly.newPlot("chartUsMap", [{
    type: "choropleth",
    locationmode: "USA-states",
    locations: usStates.map((s) => US_STATE_ABBR[s.key]),
    z: usStates.map((s) => s.sales),
    text: usStates.map((s) => `${s.key}<br>Sales: ${fmtUsd(s.sales)}<br>Profit: ${fmtUsd(s.profit)}`),
    hoverinfo: "text",
    colorscale: mapScale,
    marker: { line: { color: isDark() ? "#090b0f" : "#ffffff", width: 1 } },
    colorbar: { tickprefix: "$", tickformat: "~s", thickness: 12, outlinewidth: 0 }
  }], chartLayout({
    margin: { l: 0, r: 0, t: 10, b: 10 },
    geo: {
      scope: "usa",
      bgcolor: "rgba(0,0,0,0)",
      lakecolor: "rgba(0,0,0,0)",
      landcolor: isDark() ? "#181c26" : "#f3f4f6",
      subunitcolor: isDark() ? "#1e2330" : "#e5e7eb"
    }
  }), PLOT_CONFIG);
}

function renderProfitability(rows) {
  const totalProfit = rows.reduce((s, r) => s + r.profit, 0);
  const bands = DISCOUNT_BANDS.map((b) => {
    const sub = rows.filter((r) => r.discountBand === b);
    return { band: b, profit: sub.reduce((s, r) => s + r.profit, 0), count: sub.length };
  });
  const winItems = rows.filter((r) => r.profit >= 0);
  const lossItems = rows.filter((r) => r.profit < 0);
  const winSum = winItems.reduce((s, r) => s + r.profit, 0);
  const lossSum = lossItems.reduce((s, r) => s + r.profit, 0);
  const lostShare = winSum ? (Math.abs(lossSum) / winSum) * 100 : 0;

  const subLoss = groupBy(rows, (r) => r.subCategory).filter((s) => s.profit < 0).sort((a, b) => a.profit - b.profit);
  const subLossTotal = subLoss.reduce((s, x) => s + x.profit, 0);

  const highBand = bands.find((b) => b.band === "High (>30%)");
  const posBandsSum = bands.filter((b) => b.profit > 0).reduce((s, b) => s + b.profit, 0);
  const wipePct = highBand && highBand.profit < 0 && posBandsSum ? (Math.abs(highBand.profit) / posBandsSum) * 100 : 0;

  const bandNote = highBand && highBand.profit < 0
    ? `<strong>Orders discounted above 30% lose about ${fmtCompactUsd(Math.abs(highBand.profit))}</strong>, wiping out ${wipePct.toFixed(0)}% of profit earned by lower-discount tiers.`
    : `<strong>All discount tiers remain net profitable</strong> under the current filters.`;

  const highDiscRows = rows.filter((r) => r.discount >= 0.4);
  const highDiscLossPct = highDiscRows.length ? (highDiscRows.filter((r) => r.profit < 0).length / highDiscRows.length) * 100 : 0;
  const scatterNote = highDiscRows.length
    ? `<strong>Profit falls below the break-even line as discounts rise.</strong> At 40% and above, ${highDiscLossPct.toFixed(0)}% of line items sit under $0.`
    : `<strong>Profit concentrates above the break-even line</strong> across lower discount levels.`;

  const worstSub = subLoss[0];
  const worstSubShare = subLossTotal ? (Math.abs(worstSub.profit) / Math.abs(subLossTotal)) * 100 : 0;
  const subLossNote = subLoss.length
    ? `<strong>${worstSub.key} accounts for ${worstSubShare.toFixed(0)}% of the net loss</strong> (${fmtCompactUsd(worstSub.profit)} of ${fmtCompactUsd(subLossTotal)}) and has the lowest margin at ${fmtPct(worstSub.marginPct, 1)}.`
    : "";

  document.getElementById("pageContent").innerHTML = `
    ${kpiHtml([
      { label: "Total profit", value: fmtUsd(totalProfit), delta: "After all losses", pos: totalProfit >= 0 },
      { label: "Loss-making items", value: `${fmtInt(lossItems.length)} (${fmtPct(rows.length ? (lossItems.length / rows.length) * 100 : 0, 1)})`, delta: "Of all line items", pos: null },
      { label: "Total loss amount", value: fmtUsd(lossSum), delta: "Across loss-making items", pos: false },
      { label: "Winners' profit lost to losses", value: `${lostShare.toFixed(0)}%`, delta: `Profitable items earned ${fmtUsd(winSum)}`, pos: null }
    ])}
    <div class="grid-2">
      ${cardHtml("Total profit by discount band", "Margin impact across discount tiers", `<div class="chart-box" id="chartBand"></div>`, bandNote)}
      ${cardHtml("Discount % vs. line-item profit", "Break-even threshold at $0", `<div class="chart-box" id="chartScatter"></div>`, scatterNote)}
    </div>
    ${cardHtml(
      "Net loss-making sub-categories",
      "Sub-categories with negative aggregate profit",
      subLoss.length
        ? tableHtml(
            [{ label: "Sub-category" }, { label: "Sales", num: true }, { label: "Profit", num: true }, { label: "Margin", num: true }],
            subLoss.map((s) => [s.key, fmtUsd(s.sales), { val: fmtUsd(s.profit), cls: "neg-text" }, { val: fmtPct(s.marginPct, 1), cls: "neg-text" }])
          )
        : "<p class=\"card-sub\">No net loss-making sub-categories under the current filters.</p>",
      subLossNote
    )}
  `;

  const bandVals = bands.map((b) => b.profit);
  const minBand = Math.min(0, ...bandVals);
  const maxBand = Math.max(0, ...bandVals);
  Plotly.newPlot("chartBand", [{
    x: bands.map((b) => b.band),
    y: bandVals,
    type: "bar",
    text: bandVals.map((v) => fmtCompactUsd(v)),
    textposition: "outside",
    cliponaxis: false,
    marker: { color: bandVals.map((v) => (v < 0 ? "#ef5350" : "#22c55e")), cornerradius: 6 },
    hovertemplate: "%{x}<br>Profit: $%{y:,.0f}<extra></extra>"
  }], chartLayout({
    bargap: 0.42,
    yaxis: {
      range: [minBand < 0 ? minBand * 1.25 : 0, maxBand * 1.18],
      tickprefix: "$",
      tickformat: "~s",
      zeroline: true,
      zerolinecolor: isDark() ? "#475569" : "#cbd5e1",
      zerolinewidth: 1.5
    }
  }), PLOT_CONFIG);

  const cats = [...new Set(rows.map((r) => r.category))];
  const catColors = { Technology: "#4f8df9", "Office Supplies": "#22c55e", Furniture: "#f59e0b" };
  Plotly.newPlot("chartScatter", cats.map((c) => {
    const sub = rows.filter((r) => r.category === c);
    return {
      x: sub.map((r) => r.discount * 100),
      y: sub.map((r) => r.profit),
      mode: "markers",
      type: "scatter",
      name: c,
      marker: { color: catColors[c] || PALETTE.slate, size: 6, opacity: 0.58 },
      hovertemplate: `${c}<br>Discount: %{x:.0f}%<br>Profit: $%{y:,.2f}<extra></extra>`
    };
  }), chartLayout({
    legend: { orientation: "h", y: 1.12, x: 0, xanchor: "left" },
    xaxis: { ticksuffix: "%" },
    yaxis: { tickprefix: "$", tickformat: "~s" },
    shapes: [{
      type: "line", xref: "paper", x0: 0, x1: 1, y0: 0, y1: 0,
      line: { color: "#ef5350", width: 1.3, dash: "dot" }
    }],
    annotations: [{
      xref: "paper", x: 0.99, xanchor: "right",
      y: 0, yanchor: "bottom",
      text: "Break-even",
      showarrow: false,
      font: { size: 11, color: "#ef5350" }
    }]
  }), PLOT_CONFIG);
}

function renderReturns(rows) {
  const k = computeKpis(rows);
  const catRet = groupBy(rows, (r) => r.category).sort((a, b) => a.retRatePct - b.retRatePct);
  const regRet = groupBy(rows, (r) => r.region).sort((a, b) => b.retRatePct - a.retRatePct);
  const subs = groupBy(rows, (r) => r.subCategory);
  const bestSub = subs.reduce((a, b) => (b.profit > a.profit ? b : a), subs[0]);
  const worstSub = subs.reduce((a, b) => (b.profit < a.profit ? b : a), subs[0]);
  const highDiscProfit = rows.filter((r) => r.discount > 0.3).reduce((s, r) => s + r.profit, 0);
  const retAll = rows.filter((r) => r.isReturned);
  const retSalesVal = retAll.reduce((s, r) => s + r.sales, 0);
  const retSalesPct = k.sales ? (retSalesVal / k.sales) * 100 : 0;
  const retRows = [...retAll].sort((a, b) => b.sales - a.sales).slice(0, 50);

  const minCatRet = catRet[0];
  const maxCatRet = catRet[catRet.length - 1];
  const catNote = catRet.length >= 2
    ? `<strong>Return rates are close across categories (${minCatRet.retRatePct.toFixed(1)}% to ${maxCatRet.retRatePct.toFixed(1)}%)</strong>, so category is not the main driver. ${maxCatRet.key} is highest at ${fmtPct(maxCatRet.retRatePct)}.`
    : "";

  const regRatio = regRet.length >= 2 && regRet[1].retRatePct > 0
    ? `, ${(regRet[0].retRatePct / regRet[1].retRatePct).toFixed(1)} times ${regRet[1].key} (${fmtPct(regRet[1].retRatePct)})`
    : "";
  const regNote = regRet.length
    ? `<strong>${regRet[0].key} returns ${fmtPct(regRet[0].retRatePct)} of items${regRatio}</strong>.`
    : "";

  const retTopRatio = retRows.length >= 2 && retRows[1].sales > 0
    ? `, about ${(retRows[0].sales / retRows[1].sales).toFixed(1)} times the next one.`
    : ".";
  const retTableNote = retRows.length
    ? `<strong>The largest returned item is ${fmtUsd(retRows[0].sales)}</strong>${retTopRatio} Showing top ${retRows.length} of ${fmtInt(retAll.length)} returned line items.`
    : "No returned items match the current filters.";

  document.getElementById("pageContent").innerHTML = `
    ${kpiHtml([
      { label: "Item return rate", value: fmtPct(k.retItemPct), delta: "Of line items", pos: null },
      { label: "Order return rate", value: fmtPct(k.retOrderPct), delta: "Of orders", pos: null },
      { label: "Returned sales value", value: fmtUsd(retSalesVal), delta: `${retSalesPct.toFixed(1)}% of total sales`, pos: false },
      { label: "Average shipping time", value: `${k.avgShip.toFixed(2)} days`, delta: "Order to ship", pos: null }
    ])}
    <div class="grid-2">
      ${cardHtml("Return rate by category", "Share of line items returned", `<div class="chart-box" id="chartRetCat"></div>`, catNote)}
      ${cardHtml("Return rate by region and manager", "Sorted highest to lowest", `<div class="chart-box" id="chartRetReg"></div>`, regNote)}
    </div>
    <div class="insights-grid">
      <div class="insight-card">
        <div class="insight-kicker red"><span class="kicker-dot"></span>Pricing action</div>
        <h3>Curb discounts above 30%</h3>
        <p>Line items discounted above 30% generate <strong>${fmtUsd(highDiscProfit)}</strong> in total profit. Capping discounts at 20% protects margin.</p>
      </div>
      <div class="insight-card">
        <div class="insight-kicker amber"><span class="kicker-dot"></span>Assortment mix</div>
        <h3>Restructure ${worstSub.key}</h3>
        <p><strong>${worstSub.key}</strong> is the lowest-profit sub-category (<strong>${fmtUsd(worstSub.profit)}</strong>), while <strong>${bestSub.key}</strong> leads at <strong>${fmtUsd(bestSub.profit)}</strong>.</p>
      </div>
      <div class="insight-card">
        <div class="insight-kicker blue"><span class="kicker-dot"></span>Fulfillment</div>
        <h3>Address ${regRet[0].key} returns</h3>
        <p><strong>${regRet[0].key}</strong> (${regRet[0].sample.manager}) has the highest return rate at <strong>${fmtPct(regRet[0].retRatePct)}</strong>.</p>
      </div>
    </div>
    ${cardHtml("Top returned line items", `Top 50 by gross sales · ${retRows.length} shown`, tableHtml(
      [{ label: "Order ID" }, { label: "Customer" }, { label: "Region" }, { label: "Category" }, { label: "Sales", num: true }, { label: "Profit", num: true }],
      retRows.map((r) => [r.orderId, r.customerName, r.region, r.category, fmtUsd(r.sales), { val: fmtUsd(r.profit), cls: r.profit < 0 ? "neg-text" : "pos-text" }])
    ), retTableNote)}
  `;

  const maxCatVal = Math.max(k.retItemPct, ...catRet.map((c) => c.retRatePct));
  Plotly.newPlot("chartRetCat", [{
    x: catRet.map((c) => c.key),
    y: catRet.map((c) => c.retRatePct),
    type: "bar",
    marker: { color: "#ef5350", cornerradius: 6 },
    text: catRet.map((c) => fmtPct(c.retRatePct)),
    textposition: "outside",
    cliponaxis: false,
    hovertemplate: "%{x}: %{y:.2f}%<extra></extra>"
  }], chartLayout({
    bargap: 0.42,
    yaxis: { ticksuffix: "%", range: [0, maxCatVal * 1.25] },
    shapes: [{
      type: "line", xref: "paper", x0: 0, x1: 1,
      y0: k.retItemPct, y1: k.retItemPct,
      line: { color: isDark() ? "#cbd5e1" : "#64748b", width: 1.2, dash: "dot" }
    }],
    annotations: [{
      xref: "paper", x: 0.01, xanchor: "left",
      y: k.retItemPct, yanchor: "bottom",
      text: `Overall ${fmtPct(k.retItemPct)}`,
      showarrow: false,
      font: { size: 11, color: isDark() ? "#e5e7eb" : "#374151" }
    }]
  }), PLOT_CONFIG);

  const mutedReg = isDark() ? "#335899" : "#93c5fd";
  const maxRegVal = Math.max(0, ...regRet.map((r) => r.retRatePct));
  Plotly.newPlot("chartRetReg", [{
    x: regRet.map((r) => `${r.key}<br>${r.sample.manager}`),
    y: regRet.map((r) => r.retRatePct),
    type: "bar",
    marker: {
      color: regRet.map((_, i) => (i === 0 ? "#4f8df9" : mutedReg)),
      cornerradius: 6
    },
    text: regRet.map((r) => fmtPct(r.retRatePct)),
    textposition: "outside",
    cliponaxis: false,
    hovertemplate: "%{x}: %{y:.2f}%<extra></extra>"
  }], chartLayout({
    bargap: 0.42,
    yaxis: { ticksuffix: "%", range: [0, maxRegVal * 1.18] }
  }), PLOT_CONFIG);
}

function renderCurrentPage() {
  const [title, sub] = PAGE_META[state.page];
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("pageSubtitle").textContent = sub;

  const renderers = {
    overview: renderOverview,
    sales: renderSales,
    products: renderProducts,
    customers: renderCustomers,
    regions: renderRegions,
    profitability: renderProfitability,
    returns: renderReturns
  };
  renderers[state.page](state.filtered);
}

/* ---------- Events & Boot ---------- */
document.getElementById("navMenu").addEventListener("click", (e) => {
  const btn = e.target.closest(".nav-item");
  if (!btn) return;
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.remove("active"));
  btn.classList.add("active");
  state.page = btn.dataset.page;
  if (state.filtered.length) renderCurrentPage();
});

["startDate", "endDate", "regionFilter", "categoryFilter", "segmentFilter"].forEach((id) => {
  document.getElementById(id).addEventListener("change", applyFilters);
});

document.getElementById("resetFilters").addEventListener("click", () => {
  document.getElementById("startDate").value = state.minDate;
  document.getElementById("endDate").value = state.maxDate;
  document.getElementById("regionFilter").value = "ALL";
  document.getElementById("categoryFilter").value = "ALL";
  document.getElementById("segmentFilter").value = "ALL";
  applyFilters();
});

document.getElementById("exportCsv").addEventListener("click", () => {
  const csv = Papa.unparse(state.filtered);
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `retailpulse_${state.page}_filtered.csv`;
  a.click();
});

document.getElementById("themeToggle").addEventListener("click", (e) => {
  const next = isDark() ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  const sunIcon = `<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>`;
  const moonIcon = `<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>`;
  e.currentTarget.innerHTML = next === "dark" ? `${sunIcon}<span>Light Mode</span>` : `${moonIcon}<span>Dark Mode</span>`;
  if (state.filtered.length) renderCurrentPage();
});

Papa.parse(CSV_URL, {
  download: true,
  header: true,
  skipEmptyLines: true,
  complete: (res) => {
    state.raw = res.data.map(parseRow);
    initFilters(state.raw);
    applyFilters();
  },
  error: () => {
    document.getElementById("pageContent").innerHTML =
      `<div class="card">Could not load <code>${CSV_URL}</code>. Serve the project root with <code>python -m http.server 8000</code> and open <code>http://localhost:8000/web/</code>.</div>`;
  }
});
