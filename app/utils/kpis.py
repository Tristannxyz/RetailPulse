"""Reusable KPI calculations and formatting helpers for RetailPulse."""

from __future__ import annotations

import pandas as pd
import streamlit as st


def compute_kpis(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute core retail performance KPIs from a filtered orders DataFrame."""
    if df.empty:
        return {
            "total_sales": 0.0,
            "total_profit": 0.0,
            "profit_margin_pct": 0.0,
            "total_orders": 0,
            "total_quantity": 0,
            "avg_order_value": 0.0,
            "unique_customers": 0,
            "return_rate_orders_pct": 0.0,
            "return_rate_items_pct": 0.0,
            "avg_shipping_days": 0.0,
            "net_sales": 0.0,
            "net_profit": 0.0,
        }

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = int(df["Order ID"].nunique())
    total_quantity = int(df["Quantity"].sum())
    returned_orders = int(df.loc[df["Is Returned"], "Order ID"].nunique())

    return {
        "total_sales": total_sales,
        "total_profit": total_profit,
        "profit_margin_pct": (total_profit / total_sales * 100.0) if total_sales else 0.0,
        "total_orders": total_orders,
        "total_quantity": total_quantity,
        "avg_order_value": (total_sales / total_orders) if total_orders else 0.0,
        "unique_customers": int(df["Customer ID"].nunique()),
        "return_rate_orders_pct": (returned_orders / total_orders * 100.0) if total_orders else 0.0,
        "return_rate_items_pct": float(df["Is Returned"].mean() * 100.0),
        "avg_shipping_days": float(df["Shipping Days"].mean()),
        "net_sales": float(df["Net Sales"].sum()),
        "net_profit": float(df["Net Profit"].sum()),
    }


def compute_latest_year_deltas(df: pd.DataFrame) -> dict[str, float | None]:
    """Compare the latest Order Year in df against the prior year for metric deltas."""
    if df.empty or df["Order Year"].nunique() < 2:
        return {
            "sales_delta_pct": None,
            "profit_delta_pct": None,
            "margin_delta_pts": None,
            "orders_delta_pct": None,
            "qty_delta_pct": None,
            "aov_delta_pct": None,
            "latest_year": None,
            "prev_year": None,
        }

    years = sorted(df["Order Year"].unique())
    latest_yr, prev_yr = int(years[-1]), int(years[-2])
    curr = compute_kpis(df[df["Order Year"] == latest_yr])
    prev = compute_kpis(df[df["Order Year"] == prev_yr])

    def _pct_change(c: float, p: float) -> float | None:
        return ((c - p) / p * 100.0) if p else None

    return {
        "sales_delta_pct": _pct_change(curr["total_sales"], prev["total_sales"]),
        "profit_delta_pct": _pct_change(curr["total_profit"], prev["total_profit"]),
        "margin_delta_pts": curr["profit_margin_pct"] - prev["profit_margin_pct"],
        "orders_delta_pct": _pct_change(curr["total_orders"], prev["total_orders"]),
        "qty_delta_pct": _pct_change(curr["total_quantity"], prev["total_quantity"]),
        "aov_delta_pct": _pct_change(curr["avg_order_value"], prev["avg_order_value"]),
        "latest_year": latest_yr,
        "prev_year": prev_yr,
    }


def format_currency(value: float, decimals: int = 0) -> str:
    """Format a number as USD currency with thousands separators."""
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.{decimals}f}"


def render_download_button(df: pd.DataFrame, filename: str = "retailpulse_filtered.csv") -> None:
    """Render a CSV download button for the currently filtered dataset."""
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download filtered data as CSV",
        data=csv_bytes,
        file_name=filename,
        mime="text/csv",
    )
