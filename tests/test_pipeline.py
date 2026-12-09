"""Unit and integration tests for the RetailPulse data & EDA pipeline."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.clean_data import build_star_schema, clean_and_enrich
from src.eda_charts import generate_all_eda


def _sample_raw_frames() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    orders = pd.DataFrame(
        [
            {
                "Row ID": 1,
                "Order ID": "US-2023-103800",
                "Order Date": "01/03/2023",
                "Ship Date": "01/07/2023",
                "Ship Mode": "Standard Class",
                "Customer ID": "DP-13000",
                "Customer Name": "Darren Powers",
                "Segment": "Consumer",
                "Country/Region": "United States",
                "City": "Houston",
                "State/Province": "Texas",
                "Postal Code": 77095,
                "Region": "Central",
                "Product ID": "OFF-PA-10000174",
                "Category": "Office Supplies",
                "Sub-Category": "Paper",
                "Product Name": "Message Book",
                "Sales": 16.448,
                "Quantity": 2,
                "Discount": 0.2,
                "Profit": 5.5512,
            },
            {
                "Row ID": 2,
                "Order ID": "US-2023-112326",
                "Order Date": "01/04/2023",
                "Ship Date": "01/08/2023",
                "Ship Mode": "Standard Class",
                "Customer ID": "PO-19195",
                "Customer Name": "Phillina Ober",
                "Segment": "Home Office",
                "Country/Region": "United States",
                "City": "Naperville",
                "State/Province": "Illinois",
                "Postal Code": 60540,
                "Region": "Central",
                "Product ID": "OFF-BI-10004094",
                "Category": "Office Supplies",
                "Sub-Category": "Binders",
                "Product Name": "GBC Binding Combs",
                "Sales": 3.54,
                "Quantity": 2,
                "Discount": 0.8,
                "Profit": -5.487,
            },
            {
                "Row ID": 62,
                "Order ID": "CA-2023-115238",
                "Order Date": "01/21/2023",
                "Ship Date": "01/24/2023",
                "Ship Mode": "Standard Class",
                "Customer ID": "JW-15220",
                "Customer Name": "Jane Waco",
                "Segment": "Corporate",
                "Country/Region": "Canada",
                "City": "Toronto",
                "State/Province": "Ontario",
                "Postal Code": "M7A",
                "Region": "East",
                "Product ID": "FUR-FU-10001025",
                "Category": "Furniture",
                "Sub-Category": "Furnishings",
                "Product Name": "Eldon Desk Accessories",
                "Sales": 24.3,
                "Quantity": 5,
                "Discount": 0.0,
                "Profit": 10.45,
            },
        ]
    )
    people = pd.DataFrame(
        [
            {"Regional Manager": "Roxanne Rodriguez", "Region": "Central"},
            {"Regional Manager": "Chuck Magee", "Region": "East"},
        ]
    )
    returns = pd.DataFrame(
        [
            {"Order ID": "US-2023-112326", "Returned": "Yes"},
        ]
    )
    return orders, people, returns


def test_clean_and_enrich_joins_and_features() -> None:
    orders, people, returns = _sample_raw_frames()
    cleaned, stats = clean_and_enrich(orders, people, returns)

    assert stats["raw_rows"] == 3
    assert stats["cleaned_rows"] == 3
    assert stats["returned_line_items"] == 1

    assert list(cleaned["Regional Manager"]) == [
        "Roxanne Rodriguez",
        "Roxanne Rodriguez",
        "Chuck Magee",
    ]
    assert list(cleaned["Is Returned"]) == [False, True, False]
    assert list(cleaned["Shipping Days"]) == [4, 4, 3]
    assert list(cleaned["Postal Code"]) == ["77095", "60540", "M7A"]
    assert list(cleaned["Discount Band"]) == [
        "Medium (16-30%)",
        "High (>30%)",
        "No Discount",
    ]
    assert cleaned.loc[1, "Net Sales"] == 0.0


def test_build_star_schema_and_eda_outputs(tmp_path: Path) -> None:
    orders, people, returns = _sample_raw_frames()
    cleaned, _ = clean_and_enrich(orders, people, returns)
    tables = build_star_schema(cleaned)

    assert set(tables.keys()) == {
        "orders_cleaned",
        "fact_orders",
        "dim_customers",
        "dim_products",
        "dim_geography",
        "dim_date",
    }
    assert len(tables["dim_customers"]) == 3
    assert len(tables["dim_geography"]) == 3
    assert len(tables["fact_orders"]) == 3

    cleaned_csv = tmp_path / "orders_cleaned.csv"
    cleaned.to_csv(cleaned_csv, index=False)
    figures_dir = tmp_path / "figures"
    summary_path = tmp_path / "eda_summary.txt"

    outputs = generate_all_eda(
        input_csv=cleaned_csv,
        figures_dir=figures_dir,
        summary_path=summary_path,
    )
    assert len(outputs) == 7
    for path in outputs:
        assert path.exists()
        assert path.stat().st_size > 0
