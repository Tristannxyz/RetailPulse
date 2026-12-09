"""Reusable Plotly chart builders for the RetailPulse Streamlit app."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

COLOR_PRIMARY = "#1f4e79"
COLOR_SECONDARY = "#4a7ebb"
COLOR_PROFIT = "#2e8b57"
COLOR_LOSS = "#c0392b"
COLOR_ACCENT = "#e67e22"
SEGMENT_COLORS = [COLOR_PRIMARY, COLOR_PROFIT, COLOR_ACCENT]

US_STATE_TO_ABBR = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA", "Hawaii": "HI",
    "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA",
    "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME",
    "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE",
    "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM",
    "New York": "NY", "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH",
    "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI",
    "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX",
    "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
    "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}


def _style_fig(fig: go.Figure, title: str, height: int = 420) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, font=dict(size=16)),
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=50, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def monthly_sales_profit_chart(df: pd.DataFrame) -> go.Figure:
    monthly = (
        df.groupby("Order Year-Month", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Order Year-Month")
    )
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=monthly["Order Year-Month"],
            y=monthly["Sales"],
            name="Sales",
            mode="lines+markers",
            line=dict(color=COLOR_PRIMARY, width=2.5),
            hovertemplate="%{x}<br>Sales: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly["Order Year-Month"],
            y=monthly["Profit"],
            name="Profit",
            mode="lines+markers",
            line=dict(color=COLOR_PROFIT, width=2.2),
            hovertemplate="%{x}<br>Profit: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(title_text="Amount ($)", tickprefix="$", tickformat=",")
    fig.update_xaxes(title_text="Order Month")
    return _style_fig(fig, "Monthly Sales & Profit Trend")


def yearly_sales_profit_chart(df: pd.DataFrame) -> go.Figure:
    yearly = (
        df.groupby("Order Year", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Order Year")
    )
    yearly["Year"] = yearly["Order Year"].astype(str)
    fig = px.bar(
        yearly,
        x="Year",
        y=["Sales", "Profit"],
        barmode="group",
        color_discrete_map={"Sales": COLOR_PRIMARY, "Profit": COLOR_PROFIT},
    )
    fig.update_yaxes(title_text="Amount ($)", tickprefix="$", tickformat=",")
    fig.update_xaxes(title_text="Year")
    return _style_fig(fig, "Annual Sales vs. Profit Comparison")


def seasonality_heatmap(df: pd.DataFrame) -> go.Figure:
    month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    piv = (
        df.pivot_table(
            index="Order Year",
            columns="Order Month Name",
            values="Sales",
            aggfunc="sum",
            fill_value=0.0,
        )
        .reindex(columns=[m for m in month_order if m in df["Order Month Name"].unique()])
    )
    fig = px.imshow(
        piv,
        labels=dict(x="Month", y="Year", color="Sales ($)"),
        color_continuous_scale="Blues",
        aspect="auto",
        text_auto="$.2s",
    )
    fig.update_yaxes(type="category")
    return _style_fig(fig, "Sales Seasonality Heatmap (Year × Month)", height=360)


def category_sales_profit_chart(df: pd.DataFrame) -> go.Figure:
    cat = (
        df.groupby("Category", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Sales", ascending=False)
    )
    fig = px.bar(
        cat,
        x="Category",
        y=["Sales", "Profit"],
        barmode="group",
        color_discrete_map={"Sales": COLOR_PRIMARY, "Profit": COLOR_PROFIT},
    )
    fig.update_yaxes(title_text="Amount ($)", tickprefix="$", tickformat=",")
    return _style_fig(fig, "Sales & Profit by Category")


def subcategory_profit_chart(df: pd.DataFrame) -> go.Figure:
    sub = df.groupby("Sub-Category", as_index=False)["Profit"].sum().sort_values("Profit")
    colors = [COLOR_LOSS if v < 0 else COLOR_PROFIT for v in sub["Profit"]]
    fig = go.Figure(
        go.Bar(
            x=sub["Profit"],
            y=sub["Sub-Category"],
            orientation="h",
            marker_color=colors,
            hovertemplate="%{y}<br>Profit: $%{x:,.2f}<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_width=1, line_color="#334155")
    fig.update_xaxes(title_text="Total Profit ($)", tickprefix="$", tickformat=",")
    fig.update_yaxes(title_text="")
    return _style_fig(fig, "Total Profit by Sub-Category (Negatives in Red)", height=500)


def segment_donut_chart(df: pd.DataFrame) -> go.Figure:
    seg = df.groupby("Segment", as_index=False)["Sales"].sum()
    fig = px.pie(
        seg,
        names="Segment",
        values="Sales",
        hole=0.52,
        color_discrete_sequence=SEGMENT_COLORS,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    return _style_fig(fig, "Sales Share by Customer Segment")


def top_customers_chart(df: pd.DataFrame, n: int = 10) -> go.Figure:
    cust = (
        df.groupby("Customer Name", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Sales", ascending=False)
        .head(n)
        .sort_values("Sales")
    )
    fig = px.bar(
        cust,
        x="Sales",
        y="Customer Name",
        orientation="h",
        color_discrete_sequence=[COLOR_PRIMARY],
        hover_data={"Profit": ":$,.2f", "Sales": ":$,.2f"},
    )
    fig.update_xaxes(title_text="Total Sales ($)", tickprefix="$", tickformat=",")
    fig.update_yaxes(title_text="")
    return _style_fig(fig, f"Top {n} Customers by Sales")


def regional_sales_profit_chart(df: pd.DataFrame) -> go.Figure:
    reg = (
        df.groupby(["Region", "Regional Manager"], as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Sales", ascending=False)
    )
    reg["Region Label"] = reg["Region"] + " (" + reg["Regional Manager"] + ")"
    fig = px.bar(
        reg,
        x="Region Label",
        y=["Sales", "Profit"],
        barmode="group",
        color_discrete_map={"Sales": COLOR_PRIMARY, "Profit": COLOR_PROFIT},
    )
    fig.update_xaxes(title_text="Region (Regional Manager)")
    fig.update_yaxes(title_text="Amount ($)", tickprefix="$", tickformat=",")
    return _style_fig(fig, "Sales & Profit by Region & Manager")


def us_choropleth_map(df: pd.DataFrame) -> go.Figure:
    us_df = df[df["Country/Region"] == "United States"].copy()
    us_df["State Code"] = us_df["State/Province"].map(US_STATE_TO_ABBR)
    state_agg = (
        us_df.dropna(subset=["State Code"])
        .groupby(["State/Province", "State Code"], as_index=False)[["Sales", "Profit"]]
        .sum()
    )
    state_agg["Margin %"] = (state_agg["Profit"] / state_agg["Sales"] * 100).round(2)
    fig = px.choropleth(
        state_agg,
        locations="State Code",
        locationmode="USA-states",
        color="Sales",
        scope="usa",
        color_continuous_scale="Blues",
        hover_name="State/Province",
        hover_data={"State Code": False, "Sales": ":$,.0f", "Profit": ":$,.0f", "Margin %": ":.2f%"},
    )
    return _style_fig(fig, "US Sales by State", height=460)


def discount_scatter_chart(df: pd.DataFrame) -> go.Figure:
    fig = px.scatter(
        df,
        x="Discount",
        y="Profit",
        color="Category",
        color_discrete_sequence=SEGMENT_COLORS,
        opacity=0.65,
        hover_data=["Sub-Category", "Sales", "Profit Margin %"],
    )
    fig.add_hline(y=0, line_dash="dash", line_color=COLOR_LOSS)
    fig.update_xaxes(title_text="Discount Rate", tickformat=".0%")
    fig.update_yaxes(title_text="Profit ($)", tickprefix="$", tickformat=",")
    return _style_fig(fig, "Discount Rate vs. Line-Item Profit")


def discount_band_chart(df: pd.DataFrame) -> go.Figure:
    band = (
        df.groupby("Discount Band", as_index=False, observed=True)
        .agg(Total_Profit=("Profit", "sum"), Avg_Profit=("Profit", "mean"), Orders=("Order ID", "nunique"))
    )
    colors = [COLOR_LOSS if v < 0 else COLOR_PROFIT for v in band["Total_Profit"]]
    fig = go.Figure(
        go.Bar(
            x=band["Discount Band"].astype(str),
            y=band["Total_Profit"],
            marker_color=colors,
            hovertemplate="%{x}<br>Total Profit: $%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_width=1, line_color="#334155")
    fig.update_xaxes(title_text="Discount Band")
    fig.update_yaxes(title_text="Total Profit ($)", tickprefix="$", tickformat=",")
    return _style_fig(fig, "Total Profit by Discount Band")


def returns_by_category_chart(df: pd.DataFrame) -> go.Figure:
    ret = df.groupby("Category", as_index=False).agg(
        Return_Rate=("Is Returned", "mean"),
        Returned_Items=("Is Returned", "sum"),
    )
    ret["Return Rate %"] = ret["Return_Rate"] * 100.0
    fig = px.bar(
        ret,
        x="Category",
        y="Return Rate %",
        color_discrete_sequence=[COLOR_LOSS],
        text=ret["Return Rate %"].map(lambda v: f"{v:.2f}%"),
        hover_data={"Returned_Items": ":,", "Return Rate %": ":.2f%"},
    )
    fig.update_traces(textposition="outside")
    fig.update_yaxes(title_text="Item Return Rate (%)", ticksuffix="%")
    return _style_fig(fig, "Item Return Rate (%) by Category")
