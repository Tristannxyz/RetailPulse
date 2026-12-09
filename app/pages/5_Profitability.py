"""Profitability page — category margins, loss-makers, and discount impact."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from app.utils.charts import (
    SEGMENT_COLORS,
    category_sales_profit_chart,
    discount_band_chart,
    discount_scatter_chart,
)
from app.utils.data_loader import get_orders_or_stop
from app.utils.filters import render_sidebar_filters
from app.utils.kpis import compute_kpis, format_currency, render_download_button

st.set_page_config(
    page_title="Profitability | RetailPulse",
    page_icon="💰",
    layout="wide",
)

st.title("💰 Profitability & Discount Impact")
st.caption("Identify profit drivers, loss-making products, and how discounting erodes margins.")

df = render_sidebar_filters(get_orders_or_stop())
kpis = compute_kpis(df)

loss_items = df[df["Profit"] < 0]
loss_pct = (len(loss_items) / len(df) * 100.0) if len(df) else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Gross Profit", format_currency(kpis["total_profit"]))
c2.metric("Overall Margin %", f"{kpis['profit_margin_pct']:.2f}%")
c3.metric("Loss-Making Line Items", f"{len(loss_items):,} ({loss_pct:.1f}%)")
c4.metric("Total Loss Amount", format_currency(float(loss_items["Profit"].sum())))

col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(category_sales_profit_chart(df), use_container_width=True)
with col2:
    st.plotly_chart(discount_band_chart(df), use_container_width=True)

band_agg = (
    df.groupby("Discount Band", as_index=False, observed=True)[["Sales", "Profit"]]
    .sum()
)
if not band_agg.empty:
    worst_band = band_agg.loc[band_agg["Profit"].idxmin()]
    best_band = band_agg.loc[band_agg["Profit"].idxmax()]
    st.info(
        f"**Discount Takeaway:** **{best_band['Discount Band']}** generates the highest total profit "
        f"(**{format_currency(best_band['Profit'])}**), whereas **{worst_band['Discount Band']}** "
        f"produces **{format_currency(worst_band['Profit'])}**."
    )

col_s, col_b = st.columns(2)
with col_s:
    st.plotly_chart(discount_scatter_chart(df), use_container_width=True)
with col_b:
    fig_box = px.box(
        df,
        x="Discount Band",
        y="Profit Margin %",
        color="Discount Band",
        color_discrete_sequence=SEGMENT_COLORS + ["#c0392b"],
        title="Profit Margin % Distribution by Discount Band",
        template="plotly_white",
    )
    fig_box.add_hline(y=0, line_dash="dash", line_color="#c0392b")
    fig_box.update_layout(showlegend=False, height=420, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig_box, use_container_width=True)

st.divider()
st.subheader("Loss-Making Sub-Categories & Top Loss-Making Products")

l1, l2 = st.columns(2)
with l1:
    sub_loss = (
        df.groupby(["Category", "Sub-Category"], as_index=False)[["Sales", "Profit"]]
        .sum()
    )
    sub_loss["Margin %"] = (sub_loss["Profit"] / sub_loss["Sales"] * 100).round(2)
    sub_loss = sub_loss[sub_loss["Profit"] < 0].sort_values("Profit")
    st.markdown("**Net Loss-Making Sub-Categories**")
    if sub_loss.empty:
        st.success("No net loss-making sub-categories under the current filters.")
    else:
        st.dataframe(sub_loss, use_container_width=True, hide_index=True)

with l2:
    prod_loss = (
        df.groupby(["Product Name", "Sub-Category"], as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Profit")
        .head(10)
    )
    prod_loss["Margin %"] = (prod_loss["Profit"] / prod_loss["Sales"] * 100).round(2)
    st.markdown("**Top 10 Loss-Making Products**")
    st.dataframe(prod_loss, use_container_width=True, hide_index=True)

render_download_button(df, "retailpulse_profitability.csv")
