"""Sales Performance page — trends, YoY growth, and seasonality."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from app.utils.charts import (
    COLOR_LOSS,
    COLOR_PRIMARY,
    COLOR_PROFIT,
    monthly_sales_profit_chart,
    seasonality_heatmap,
    yearly_sales_profit_chart,
)
from app.utils.data_loader import get_orders_or_stop
from app.utils.filters import render_sidebar_filters
from app.utils.kpis import compute_kpis, format_currency, render_download_button

st.set_page_config(
    page_title="Sales Performance | RetailPulse",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Sales Performance")
st.caption("Analyze monthly and annual revenue trends, YoY growth, and seasonal patterns.")

df = render_sidebar_filters(get_orders_or_stop())
kpis = compute_kpis(df)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Gross Sales", format_currency(kpis["total_sales"]))
c2.metric("Net Sales (Excl. Returns)", format_currency(kpis["net_sales"]))
c3.metric("Total Orders", f"{kpis['total_orders']:,}")
c4.metric("Avg Order Value", format_currency(kpis["avg_order_value"]))

st.plotly_chart(monthly_sales_profit_chart(df), use_container_width=True)

monthly = df.groupby("Order Year-Month", as_index=False)[["Sales", "Profit"]].sum()
peak_row = monthly.loc[monthly["Sales"].idxmax()]
low_row = monthly.loc[monthly["Sales"].idxmin()]
st.info(
    f"**Takeaway:** Monthly revenue peaked in **{peak_row['Order Year-Month']}** "
    f"({format_currency(peak_row['Sales'])}) and hit its lowest point in "
    f"**{low_row['Order Year-Month']}** ({format_currency(low_row['Sales'])})."
)

col_left, col_right = st.columns(2)
with col_left:
    st.plotly_chart(yearly_sales_profit_chart(df), use_container_width=True)

with col_right:
    yearly = (
        df.groupby("Order Year", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Order Year")
    )
    yearly["YoY Sales Growth %"] = yearly["Sales"].pct_change() * 100.0
    yoy_plot = yearly.dropna(subset=["YoY Sales Growth %"]).copy()

    if not yoy_plot.empty:
        yoy_plot["Year"] = yoy_plot["Order Year"].astype(str)
        colors = [COLOR_LOSS if v < 0 else COLOR_PROFIT for v in yoy_plot["YoY Sales Growth %"]]
        fig_yoy = px.bar(
            yoy_plot,
            x="Year",
            y="YoY Sales Growth %",
            text=yoy_plot["YoY Sales Growth %"].map(lambda v: f"{v:+.1f}%"),
            title="Year-over-Year (YoY) Sales Growth %",
            template="plotly_white",
        )
        fig_yoy.update_traces(marker_color=colors, textposition="outside")
        fig_yoy.update_yaxes(ticksuffix="%")
        fig_yoy.update_layout(height=420, margin=dict(l=20, r=20, t=50, b=20))
        st.plotly_chart(fig_yoy, use_container_width=True)
    else:
        st.info("Select at least 2 years in the date filter to view YoY Sales Growth %.")

st.plotly_chart(seasonality_heatmap(df), use_container_width=True)

month_totals = df.groupby("Order Month Name", as_index=False)["Sales"].sum()
top_month_name = month_totals.loc[month_totals["Sales"].idxmax(), "Order Month Name"]
st.info(
    f"**Seasonality Takeaway:** **{top_month_name}** is the strongest calendar month overall, "
    f"generating **{format_currency(month_totals['Sales'].max())}** across the selected period."
)

with st.expander("Period-over-Period Comparison Table"):
    period_tbl = (
        df.groupby("Order Year", as_index=False)
        .agg(
            Orders=("Order ID", "nunique"),
            Quantity=("Quantity", "sum"),
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
        )
        .sort_values("Order Year")
    )
    period_tbl["Margin %"] = (period_tbl["Profit"] / period_tbl["Sales"] * 100).round(2)
    period_tbl["YoY Sales %"] = (period_tbl["Sales"].pct_change() * 100).round(2)
    st.dataframe(period_tbl, use_container_width=True, hide_index=True)

render_download_button(df, "retailpulse_sales_performance.csv")
