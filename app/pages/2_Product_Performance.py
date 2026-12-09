"""Product Performance page — category, sub-category, and top/bottom products."""

from __future__ import annotations

import streamlit as st

from app.utils.charts import category_sales_profit_chart, subcategory_profit_chart
from app.utils.data_loader import get_orders_or_stop
from app.utils.filters import render_sidebar_filters
from app.utils.kpis import format_currency, render_download_button

st.set_page_config(
    page_title="Product Performance | RetailPulse",
    page_icon="📦",
    layout="wide",
)

st.title("📦 Product Performance")
st.caption("Evaluate sales and profitability across categories, sub-categories, and individual SKUs.")

df = render_sidebar_filters(get_orders_or_stop())

col_left, col_right = st.columns([1, 1.25])
with col_left:
    st.plotly_chart(category_sales_profit_chart(df), use_container_width=True)
    cat_agg = df.groupby("Category", as_index=False)[["Sales", "Profit"]].sum()
    top_cat = cat_agg.loc[cat_agg["Profit"].idxmax()]
    st.info(
        f"**Category Takeaway:** **{top_cat['Category']}** leads in total profit at "
        f"**{format_currency(top_cat['Profit'])}** on **{format_currency(top_cat['Sales'])}** in sales."
    )

with col_right:
    st.plotly_chart(subcategory_profit_chart(df), use_container_width=True)
    sub_agg = df.groupby("Sub-Category", as_index=False)["Profit"].sum()
    best_sub = sub_agg.loc[sub_agg["Profit"].idxmax()]
    worst_sub = sub_agg.loc[sub_agg["Profit"].idxmin()]
    st.info(
        f"**Sub-Category Takeaway:** **{best_sub['Sub-Category']}** is the most profitable "
        f"(**{format_currency(best_sub['Profit'])}**), while **{worst_sub['Sub-Category']}** "
        f"is the weakest (**{format_currency(worst_sub['Profit'])}**)."
    )

st.divider()
st.subheader("Top 10 & Bottom 10 Products by Profit")

prod_agg = (
    df.groupby(["Product Name", "Category", "Sub-Category"], as_index=False)
    .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Quantity=("Quantity", "sum"))
)
prod_agg["Margin %"] = (prod_agg["Profit"] / prod_agg["Sales"] * 100).round(2)

t_col1, t_col2 = st.columns(2)
with t_col1:
    st.markdown("**Top 10 Most Profitable Products**")
    top10 = prod_agg.sort_values("Profit", ascending=False).head(10)
    st.dataframe(top10, use_container_width=True, hide_index=True)

with t_col2:
    st.markdown("**Bottom 10 Least Profitable Products**")
    bot10 = prod_agg.sort_values("Profit", ascending=True).head(10)
    st.dataframe(bot10, use_container_width=True, hide_index=True)

render_download_button(df, "retailpulse_product_performance.csv")
