"""RetailPulse — Home & Executive Overview."""

from __future__ import annotations

import streamlit as st

from app.utils.charts import monthly_sales_profit_chart
from app.utils.data_loader import get_orders_or_stop
from app.utils.filters import render_sidebar_filters
from app.utils.kpis import (
    compute_kpis,
    compute_latest_year_deltas,
    format_currency,
    render_download_button,
)

st.set_page_config(
    page_title="RetailPulse | Executive Overview",
    page_icon="📊",
    layout="wide",
)

st.title("📊 RetailPulse — Retail Sales Performance & BI Dashboard")
st.markdown(
    "Interactive analytics for **Sample Superstore** retail transactions (`2023–2026`), "
    "powered by Python, Plotly, and Streamlit. Use the **Global Filters** in the sidebar "
    "to slice all pages by date range, region, category, and customer segment."
)

raw_df = get_orders_or_stop()
df = render_sidebar_filters(raw_df)

kpis = compute_kpis(df)
deltas = compute_latest_year_deltas(df)
delta_suffix = (
    f" ({deltas['latest_year']} vs {deltas['prev_year']})"
    if deltas["latest_year"] is not None
    else ""
)

def _fmt_pct_delta(val: float | None) -> str | None:
    return f"{val:+.1f}%{delta_suffix}" if val is not None else None

col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric("Total Sales", format_currency(kpis["total_sales"]), _fmt_pct_delta(deltas["sales_delta_pct"]))
col2.metric("Total Profit", format_currency(kpis["total_profit"]), _fmt_pct_delta(deltas["profit_delta_pct"]))
col3.metric(
    "Profit Margin %",
    f"{kpis['profit_margin_pct']:.2f}%",
    f"{deltas['margin_delta_pts']:+.2f} pts{delta_suffix}" if deltas["margin_delta_pts"] is not None else None,
)
col4.metric("Total Orders", f"{kpis['total_orders']:,}", _fmt_pct_delta(deltas["orders_delta_pct"]))
col5.metric("Total Quantity", f"{kpis['total_quantity']:,}", _fmt_pct_delta(deltas["qty_delta_pct"]))
col6.metric("Avg Order Value", format_currency(kpis["avg_order_value"]), _fmt_pct_delta(deltas["aov_delta_pct"]))

st.divider()

fig = monthly_sales_profit_chart(df)
st.plotly_chart(fig, use_container_width=True)

monthly = df.groupby("Order Year-Month", as_index=False)[["Sales", "Profit"]].sum()
best_month = monthly.loc[monthly["Sales"].idxmax()]
st.info(
    f"**Takeaway:** Across the selected filters, peak monthly revenue occurred in "
    f"**{best_month['Order Year-Month']}** with **{format_currency(best_month['Sales'])}** in sales "
    f"and **{format_currency(best_month['Profit'])}** in profit."
)

col_left, col_right = st.columns([2, 1])
with col_left:
    st.subheader("Explore Dashboard Pages")
    st.markdown(
        "- **1. Sales Performance:** Monthly/yearly trends, YoY growth, and seasonality heatmap.\n"
        "- **2. Product Performance:** Top/bottom products, category & sub-category profitability.\n"
        "- **3. Customer Analysis:** Segment share, top 10 customers, purchase frequency & AOV.\n"
        "- **4. Regional Analysis:** Regional & manager scorecards, US choropleth map, top/bottom states.\n"
        "- **5. Profitability:** Loss-making products, discount vs. profit scatter, and discount bands.\n"
        "- **6. Returns & Insights:** Return rates by category/region and data-backed recommendations."
    )
with col_right:
    st.subheader("Export Filtered Data")
    st.write(f"Currently showing **{len(df):,}** line items across **{kpis['total_orders']:,}** orders.")
    render_download_button(df, "retailpulse_home_filtered.csv")
