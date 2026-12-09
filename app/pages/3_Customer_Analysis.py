"""Customer Analysis page — segments, top customers, frequency, and AOV."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from app.utils.charts import COLOR_PRIMARY, SEGMENT_COLORS, segment_donut_chart, top_customers_chart
from app.utils.data_loader import get_orders_or_stop
from app.utils.filters import render_sidebar_filters
from app.utils.kpis import compute_kpis, format_currency, render_download_button

st.set_page_config(
    page_title="Customer Analysis | RetailPulse",
    page_icon="👥",
    layout="wide",
)

st.title("👥 Customer Analysis")
st.caption("Explore customer segments, top revenue accounts, order frequency, and average order value.")

df = render_sidebar_filters(get_orders_or_stop())
kpis = compute_kpis(df)

orders_per_cust = (
    df.groupby("Customer ID", as_index=False)["Order ID"]
    .nunique()
    .rename(columns={"Order ID": "Orders"})
)
avg_freq = float(orders_per_cust["Orders"].mean())

c1, c2, c3 = st.columns(3)
c1.metric("Unique Customers", f"{kpis['unique_customers']:,}")
c2.metric("Avg Orders / Customer", f"{avg_freq:.2f}")
c3.metric("Overall Avg Order Value", format_currency(kpis["avg_order_value"]))

col_left, col_right = st.columns(2)
with col_left:
    st.plotly_chart(segment_donut_chart(df), use_container_width=True)
    seg_sales = df.groupby("Segment", as_index=False)["Sales"].sum()
    top_seg = seg_sales.loc[seg_sales["Sales"].idxmax()]
    share_pct = top_seg["Sales"] / seg_sales["Sales"].sum() * 100
    st.info(
        f"**Segment Takeaway:** **{top_seg['Segment']}** is the largest segment, "
        f"driving **{share_pct:.1f}%** (**{format_currency(top_seg['Sales'])}**) of filtered sales."
    )

with col_right:
    st.plotly_chart(top_customers_chart(df, n=10), use_container_width=True)
    cust_sales = df.groupby("Customer Name", as_index=False)["Sales"].sum()
    top_cust = cust_sales.loc[cust_sales["Sales"].idxmax()]
    st.info(
        f"**Top Account Takeaway:** **{top_cust['Customer Name']}** ranks #1 with "
        f"**{format_currency(top_cust['Sales'])}** in total purchases."
    )

st.divider()
col_a, col_b = st.columns(2)
with col_a:
    seg_aov = (
        df.groupby("Segment", as_index=False)
        .agg(Sales=("Sales", "sum"), Orders=("Order ID", "nunique"), Profit=("Profit", "sum"))
    )
    seg_aov["Avg Order Value ($)"] = seg_aov["Sales"] / seg_aov["Orders"]
    fig_aov = px.bar(
        seg_aov,
        x="Segment",
        y="Avg Order Value ($)",
        color="Segment",
        color_discrete_sequence=SEGMENT_COLORS,
        text=seg_aov["Avg Order Value ($)"].map(lambda v: f"${v:,.0f}"),
        title="Average Order Value (AOV) by Segment",
        template="plotly_white",
    )
    fig_aov.update_traces(textposition="outside")
    fig_aov.update_yaxes(tickprefix="$", tickformat=",")
    fig_aov.update_layout(showlegend=False, height=380, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig_aov, use_container_width=True)

with col_b:
    fig_freq = px.histogram(
        orders_per_cust,
        x="Orders",
        nbins=15,
        title="Customer Purchase Frequency Distribution (Orders per Customer)",
        template="plotly_white",
        color_discrete_sequence=[COLOR_PRIMARY],
    )
    fig_freq.update_xaxes(title_text="Unique Orders per Customer")
    fig_freq.update_yaxes(title_text="Number of Customers")
    fig_freq.update_layout(height=380, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig_freq, use_container_width=True)

render_download_button(df, "retailpulse_customer_analysis.csv")
