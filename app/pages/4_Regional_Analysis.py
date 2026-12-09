"""Regional Analysis page — regional managers, state performance, and US map."""

from __future__ import annotations

import streamlit as st

from app.utils.charts import regional_sales_profit_chart, us_choropleth_map
from app.utils.data_loader import get_orders_or_stop
from app.utils.filters import render_sidebar_filters
from app.utils.kpis import format_currency, render_download_button

st.set_page_config(
    page_title="Regional Analysis | RetailPulse",
    page_icon="🗺️",
    layout="wide",
)

st.title("🗺️ Regional Analysis")
st.caption("Compare regional sales, profit, margins, and state-level performance across the US and Canada.")

df = render_sidebar_filters(get_orders_or_stop())

col_left, col_right = st.columns([1.1, 1.2])
with col_left:
    st.plotly_chart(regional_sales_profit_chart(df), use_container_width=True)
    reg_agg = (
        df.groupby(["Region", "Regional Manager"], as_index=False)[["Sales", "Profit"]]
        .sum()
    )
    reg_agg["Margin %"] = reg_agg["Profit"] / reg_agg["Sales"] * 100
    top_reg = reg_agg.loc[reg_agg["Sales"].idxmax()]
    st.info(
        f"**Regional Takeaway:** **{top_reg['Region']}** (managed by **{top_reg['Regional Manager']}**) "
        f"leads with **{format_currency(top_reg['Sales'])}** in sales and a **{top_reg['Margin %']:.2f}%** margin."
    )

with col_right:
    us_count = int((df["Country/Region"] == "United States").sum())
    if us_count > 0:
        st.plotly_chart(us_choropleth_map(df), use_container_width=True)
    else:
        st.info("No United States records in the current filter selection to plot on the US map.")

st.divider()
st.subheader("Best & Worst States/Provinces by Profit")

state_tbl = (
    df.groupby(["Country/Region", "State/Province", "Region"], as_index=False)
    .agg(Orders=("Order ID", "nunique"), Sales=("Sales", "sum"), Profit=("Profit", "sum"))
)
state_tbl["Margin %"] = (state_tbl["Profit"] / state_tbl["Sales"] * 100).round(2)

s1, s2 = st.columns(2)
with s1:
    st.markdown("**Top 10 Most Profitable States/Provinces**")
    st.dataframe(state_tbl.sort_values("Profit", ascending=False).head(10), use_container_width=True, hide_index=True)

with s2:
    st.markdown("**Bottom 10 Least Profitable States/Provinces**")
    st.dataframe(state_tbl.sort_values("Profit", ascending=True).head(10), use_container_width=True, hide_index=True)

render_download_button(df, "retailpulse_regional_analysis.csv")
