"""Returns and Insights page — return rates and data-driven recommendations."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from app.utils.charts import COLOR_LOSS, COLOR_PRIMARY, returns_by_category_chart
from app.utils.data_loader import get_orders_or_stop
from app.utils.filters import render_sidebar_filters
from app.utils.kpis import compute_kpis, format_currency, render_download_button

st.set_page_config(
    page_title="Returns & Insights | RetailPulse",
    page_icon="🔄",
    layout="wide",
)

st.title("🔄 Returns & Business Insights")
st.caption("Monitor product return rates, regional return exposure, and actionable recommendations.")

df = render_sidebar_filters(get_orders_or_stop())
kpis = compute_kpis(df)

returned_df = df[df["Is Returned"]]
returned_sales = float(returned_df["Sales"].sum())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Item Return Rate", f"{kpis['return_rate_items_pct']:.2f}%")
c2.metric("Order Return Rate", f"{kpis['return_rate_orders_pct']:.2f}%")
c3.metric("Returned Sales Value", format_currency(returned_sales))
c4.metric("Avg Shipping Days", f"{kpis['avg_shipping_days']:.2f} days")

col_left, col_right = st.columns(2)
with col_left:
    st.plotly_chart(returns_by_category_chart(df), use_container_width=True)
    cat_ret = df.groupby("Category", as_index=False)["Is Returned"].mean()
    worst_cat = cat_ret.loc[cat_ret["Is Returned"].idxmax()]
    st.info(
        f"**Category Return Takeaway:** **{worst_cat['Category']}** has the highest item return rate "
        f"at **{worst_cat['Is Returned'] * 100:.2f}%**."
    )

with col_right:
    reg_ret = (
        df.groupby(["Region", "Regional Manager"], as_index=False)
        .agg(Return_Rate=("Is Returned", "mean"), Returned_Sales=("Sales", lambda s: s[df.loc[s.index, "Is Returned"]].sum()))
    )
    reg_ret["Return Rate %"] = reg_ret["Return_Rate"] * 100.0
    reg_ret["Label"] = reg_ret["Region"] + " (" + reg_ret["Regional Manager"] + ")"
    fig_reg = px.bar(
        reg_ret.sort_values("Return Rate %", ascending=False),
        x="Label",
        y="Return Rate %",
        text=reg_ret.sort_values("Return Rate %", ascending=False)["Return Rate %"].map(lambda v: f"{v:.2f}%"),
        title="Item Return Rate (%) by Region & Manager",
        template="plotly_white",
        color_discrete_sequence=[COLOR_PRIMARY],
    )
    fig_reg.update_traces(textposition="outside")
    fig_reg.update_yaxes(ticksuffix="%")
    fig_reg.update_layout(height=420, margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig_reg, use_container_width=True)

    worst_reg = reg_ret.loc[reg_ret["Return Rate %"].idxmax()]
    st.info(
        f"**Regional Return Takeaway:** **{worst_reg['Region']}** (**{worst_reg['Regional Manager']}**) "
        f"records the highest return rate at **{worst_reg['Return Rate %']:.2f}%**."
    )

st.divider()
st.subheader("Key Findings & Recommendations (Computed from Filtered Data)")

sub_agg = df.groupby("Sub-Category", as_index=False)["Profit"].sum()
best_sub = sub_agg.loc[sub_agg["Profit"].idxmax()]
worst_sub = sub_agg.loc[sub_agg["Profit"].idxmin()]

high_disc = df[df["Discount"] > 0.30]
high_disc_profit = float(high_disc["Profit"].sum())
no_disc_profit = float(df[df["Discount"] == 0]["Profit"].sum())

st.markdown(
    f"""
1. **Curb High Discounting (>30%):** Orders with discounts above 30% ({len(high_disc):,} line items)
   generate **{format_currency(high_disc_profit)}** in total profit, compared to
   **{format_currency(no_disc_profit)}** on full-price orders. Capping discounts at 20%—especially
   on **Tables** and **Binders**—would immediately recover margin.
2. **Reprice or Restructure `{worst_sub['Sub-Category']}`:** **{worst_sub['Sub-Category']}** is the
   lowest-profit sub-category at **{format_currency(worst_sub['Profit'])}**, whereas
   **{best_sub['Sub-Category']}** leads at **{format_currency(best_sub['Profit'])}**.
3. **Investigate High-Return Region (`{worst_reg['Region']}`):** **{worst_reg['Region']}** has a
   **{worst_reg['Return Rate %']:.2f}%** item return rate, impacting **{format_currency(returned_sales)}**
   in gross sales across all returned items.
4. **Protect Core Revenue Drivers:** Gross sales total **{format_currency(kpis['total_sales'])}**
   with a **{kpis['profit_margin_pct']:.2f}%** margin across **{kpis['total_orders']:,}** orders
   and **{kpis['unique_customers']:,}** customers.
"""
)

with st.expander("Returned Line Items Detail"):
    ret_cols = [
        "Order ID", "Order Date", "Customer Name", "Region",
        "Category", "Sub-Category", "Product Name", "Sales", "Profit",
    ]
    st.dataframe(returned_df[ret_cols].sort_values("Sales", ascending=False), use_container_width=True, hide_index=True)

render_download_button(returned_df, "retailpulse_returned_items.csv")
