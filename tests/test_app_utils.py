"""Unit tests for Streamlit app KPI and filter utilities."""

from __future__ import annotations

import datetime as dt
import pandas as pd

from app.utils.filters import apply_filters
from app.utils.kpis import compute_kpis, compute_latest_year_deltas, format_currency


def _sample_orders() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Order ID": "ORD-1",
                "Order Date": pd.Timestamp("2023-03-10"),
                "Order Year": 2023,
                "Customer ID": "C-1",
                "Region": "West",
                "Category": "Technology",
                "Segment": "Consumer",
                "Sales": 100.0,
                "Profit": 25.0,
                "Quantity": 2,
                "Shipping Days": 3,
                "Is Returned": False,
                "Net Sales": 100.0,
                "Net Profit": 25.0,
            },
            {
                "Order ID": "ORD-2",
                "Order Date": pd.Timestamp("2024-05-15"),
                "Order Year": 2024,
                "Customer ID": "C-2",
                "Region": "East",
                "Category": "Furniture",
                "Segment": "Corporate",
                "Sales": 200.0,
                "Profit": -20.0,
                "Quantity": 4,
                "Shipping Days": 5,
                "Is Returned": True,
                "Net Sales": 0.0,
                "Net Profit": 0.0,
            },
            {
                "Order ID": "ORD-2",
                "Order Date": pd.Timestamp("2024-05-15"),
                "Order Year": 2024,
                "Customer ID": "C-2",
                "Region": "East",
                "Category": "Office Supplies",
                "Segment": "Corporate",
                "Sales": 50.0,
                "Profit": 15.0,
                "Quantity": 1,
                "Shipping Days": 5,
                "Is Returned": True,
                "Net Sales": 0.0,
                "Net Profit": 0.0,
            },
        ]
    )


def test_compute_kpis_metrics_and_empty() -> None:
    df = _sample_orders()
    kpis = compute_kpis(df)

    assert kpis["total_sales"] == 350.0
    assert kpis["total_profit"] == 20.0
    assert round(kpis["profit_margin_pct"], 2) == 5.71
    assert kpis["total_orders"] == 2
    assert kpis["total_quantity"] == 7
    assert kpis["avg_order_value"] == 175.0
    assert kpis["unique_customers"] == 2
    assert kpis["return_rate_orders_pct"] == 50.0
    assert kpis["net_sales"] == 100.0

    empty_kpis = compute_kpis(df.iloc[0:0])
    assert empty_kpis["total_sales"] == 0.0
    assert empty_kpis["total_orders"] == 0


def test_compute_latest_year_deltas() -> None:
    df = _sample_orders()
    deltas = compute_latest_year_deltas(df)
    assert deltas["latest_year"] == 2024
    assert deltas["prev_year"] == 2023
    assert deltas["sales_delta_pct"] == 150.0

    single_year = compute_latest_year_deltas(df[df["Order Year"] == 2023])
    assert single_year["latest_year"] is None


def test_apply_filters_and_format_currency() -> None:
    df = _sample_orders()

    filtered = apply_filters(
        df,
        start_date=dt.date(2024, 1, 1),
        end_date=dt.date(2024, 12, 31),
        regions=["East"],
        categories=["Furniture"],
        segments=["Corporate"],
    )
    assert len(filtered) == 1
    assert filtered.iloc[0]["Sales"] == 200.0

    empty = apply_filters(
        df,
        start_date=dt.date(2023, 1, 1),
        end_date=dt.date(2024, 12, 31),
        regions=[],
        categories=["Technology"],
        segments=["Consumer"],
    )
    assert empty.empty

    assert format_currency(1234.56) == "$1,235"
    assert format_currency(-42.5, decimals=2) == "-$42.50"
