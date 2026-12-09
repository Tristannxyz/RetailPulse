"""Data cleaning, validation, and star-schema export for RetailPulse."""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW_DIR = PROJECT_ROOT / "data" / "raw"
DEFAULT_PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

REQUIRED_ORDERS_COLS = [
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "Country/Region",
    "City",
    "State/Province",
    "Postal Code",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
]


def find_raw_workbook(raw_dir: Path = DEFAULT_RAW_DIR) -> Path:
    """Return the first Excel workbook found in data/raw/."""
    candidates = sorted(
        list(raw_dir.glob("*.xlsx")) + list(raw_dir.glob("*.xls"))
    )
    if not candidates:
        raise FileNotFoundError(
            f"No .xlsx or .xls file found in '{raw_dir}'. "
            "Place your Sample Superstore workbook in data/raw/ or pass --input."
        )
    return candidates[0]


def _normalize_postal_code(series: pd.Series) -> pd.Series:
    """Preserve US numeric ZIP codes (5 digits) and Canadian alphanumeric codes."""
    def _fmt(val: object) -> str:
        if pd.isna(val):
            return "Unknown"
        text = str(val).strip()
        if text.endswith(".0"):
            text = text[:-2]
        if text.isdigit() and len(text) < 5:
            return text.zfill(5)
        return text if text else "Unknown"

    return series.apply(_fmt)


def _assign_discount_band(discount: pd.Series) -> pd.Series:
    """Categorize discount rates into business-friendly bands."""
    conditions = [
        discount <= 0,
        (discount > 0) & (discount <= 0.15),
        (discount > 0.15) & (discount <= 0.30),
        discount > 0.30,
    ]
    labels = ["No Discount", "Low (1-15%)", "Medium (16-30%)", "High (>30%)"]
    return pd.Series(
        np.select(conditions, labels, default="Unknown"),
        index=discount.index,
    )


def load_raw_sheets(workbook_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load Orders, People, and Returns sheets from the Superstore workbook."""
    excel = pd.ExcelFile(workbook_path)
    orders = pd.read_excel(excel, sheet_name="Orders")
    people = (
        pd.read_excel(excel, sheet_name="People")
        if "People" in excel.sheet_names
        else pd.DataFrame(columns=["Regional Manager", "Region"])
    )
    returns = (
        pd.read_excel(excel, sheet_name="Returns")
        if "Returns" in excel.sheet_names
        else pd.DataFrame(columns=["Order ID", "Returned"])
    )
    return orders, people, returns


def clean_and_enrich(
    orders: pd.DataFrame,
    people: pd.DataFrame,
    returns: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean raw sheets, join People & Returns, and engineer analytical features."""
    orders = orders.copy()
    orders.columns = [str(c).strip() for c in orders.columns]

    missing_cols = [c for c in REQUIRED_ORDERS_COLS if c not in orders.columns]
    if missing_cols:
        raise ValueError(f"Orders sheet is missing expected columns: {missing_cols}")

    raw_rows = len(orders)

    # Trim whitespace on object columns
    for col in orders.select_dtypes(include="object").columns:
        orders[col] = orders[col].astype(str).str.strip()

    # Parse dates & numeric fields
    orders["Order Date"] = pd.to_datetime(orders["Order Date"], errors="coerce")
    orders["Ship Date"] = pd.to_datetime(orders["Ship Date"], errors="coerce")
    for num_col in ["Sales", "Quantity", "Discount", "Profit"]:
        orders[num_col] = pd.to_numeric(orders[num_col], errors="coerce")

    orders["Postal Code"] = _normalize_postal_code(orders["Postal Code"])

    # Drop rows missing critical identifiers/dates/sales and exact duplicates
    orders = orders.dropna(subset=["Order ID", "Order Date", "Sales", "Profit"])
    before_dedup = len(orders)
    orders = orders.drop_duplicates().reset_index(drop=True)
    duplicates_removed = before_dedup - len(orders)

    # Clean & join People
    if not people.empty:
        people = people.copy()
        people.columns = [str(c).strip() for c in people.columns]
        people = people.drop_duplicates(subset=["Region"])
        orders = orders.merge(people[["Region", "Regional Manager"]], on="Region", how="left")
    else:
        orders["Regional Manager"] = "Unassigned"
    orders["Regional Manager"] = orders["Regional Manager"].fillna("Unassigned")

    # Clean & join Returns
    if not returns.empty:
        returns = returns.copy()
        returns.columns = [str(c).strip() for c in returns.columns]
        returns["Order ID"] = returns["Order ID"].astype(str).str.strip()
        returns = returns.drop_duplicates(subset=["Order ID"])
        orders = orders.merge(returns[["Order ID", "Returned"]], on="Order ID", how="left")
        orders["Is Returned"] = orders["Returned"].astype(str).str.lower().eq("yes")
        orders = orders.drop(columns=["Returned"])
    else:
        orders["Is Returned"] = False

    # Feature engineering
    orders["Shipping Days"] = (orders["Ship Date"] - orders["Order Date"]).dt.days
    orders["Profit Margin %"] = np.where(
        orders["Sales"] != 0, (orders["Profit"] / orders["Sales"]) * 100, 0.0
    ).round(2)
    orders["Is Profitable"] = orders["Profit"] > 0
    orders["Discount Band"] = _assign_discount_band(orders["Discount"])

    orders["Order Year"] = orders["Order Date"].dt.year
    orders["Order Month"] = orders["Order Date"].dt.month
    orders["Order Month Name"] = orders["Order Date"].dt.strftime("%b")
    orders["Order Year-Month"] = orders["Order Date"].dt.strftime("%Y-%m")
    orders["Order Quarter"] = (
        orders["Order Date"].dt.year.astype(str)
        + "-Q"
        + orders["Order Date"].dt.quarter.astype(str)
    )

    orders["Net Sales"] = np.where(orders["Is Returned"], 0.0, orders["Sales"])
    orders["Net Profit"] = np.where(orders["Is Returned"], 0.0, orders["Profit"])

    stats = {
        "raw_rows": raw_rows,
        "cleaned_rows": len(orders),
        "duplicates_removed": duplicates_removed,
        "returned_line_items": int(orders["Is Returned"].sum()),
    }
    return orders, stats


def build_star_schema(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Split enriched orders into Power BI-ready fact and dimension tables."""
    dim_customers = (
        df[["Customer ID", "Customer Name", "Segment"]]
        .drop_duplicates(subset=["Customer ID"])
        .sort_values("Customer ID")
        .reset_index(drop=True)
    )

    dim_products = (
        df[["Product ID", "Category", "Sub-Category", "Product Name"]]
        .drop_duplicates(subset=["Product ID"])
        .sort_values("Product ID")
        .reset_index(drop=True)
    )

    geo_cols = [
        "Country/Region",
        "Region",
        "Regional Manager",
        "State/Province",
        "City",
        "Postal Code",
    ]
    dim_geography = (
        df[geo_cols]
        .drop_duplicates()
        .sort_values(["Country/Region", "Region", "State/Province", "City", "Postal Code"])
        .reset_index(drop=True)
    )
    dim_geography.insert(0, "Geo Key", range(1, len(dim_geography) + 1))

    df_with_geo = df.merge(dim_geography, on=geo_cols, how="left")

    fact_cols = [
        "Row ID",
        "Order ID",
        "Order Date",
        "Ship Date",
        "Ship Mode",
        "Customer ID",
        "Product ID",
        "Geo Key",
        "Sales",
        "Quantity",
        "Discount",
        "Discount Band",
        "Profit",
        "Profit Margin %",
        "Shipping Days",
        "Is Returned",
        "Is Profitable",
        "Net Sales",
        "Net Profit",
    ]
    fact_orders = df_with_geo[fact_cols].copy()

    min_date = df["Order Date"].min()
    max_date = max(df["Order Date"].max(), df["Ship Date"].max())
    dates = pd.date_range(min_date, max_date, freq="D")
    dim_date = pd.DataFrame(
        {
            "Date": dates,
            "Year": dates.year,
            "Quarter": "Q" + dates.quarter.astype(str),
            "Year-Quarter": dates.year.astype(str) + "-Q" + dates.quarter.astype(str),
            "Month Number": dates.month,
            "Month Name": dates.strftime("%b"),
            "Year-Month": dates.strftime("%Y-%m"),
            "Day of Week": dates.strftime("%A"),
        }
    )

    return {
        "orders_cleaned": df,
        "fact_orders": fact_orders,
        "dim_customers": dim_customers,
        "dim_products": dim_products,
        "dim_geography": dim_geography,
        "dim_date": dim_date,
    }


def run_pipeline(input_path: Path | None = None, output_dir: Path = DEFAULT_PROCESSED_DIR) -> dict[str, int]:
    """Execute the full cleaning & export pipeline."""
    workbook_path = input_path or find_raw_workbook()
    orders, people, returns = load_raw_sheets(workbook_path)
    cleaned_df, stats = clean_and_enrich(orders, people, returns)
    tables = build_star_schema(cleaned_df)

    output_dir.mkdir(parents=True, exist_ok=True)
    for name, table in tables.items():
        table.to_csv(output_dir / f"{name}.csv", index=False)

    print(f"Processed workbook: {workbook_path.name}")
    print(f"  Raw rows:           {stats['raw_rows']:,}")
    print(f"  Cleaned rows:       {stats['cleaned_rows']:,}")
    print(f"  Duplicates removed: {stats['duplicates_removed']:,}")
    print(f"  Returned items:     {stats['returned_line_items']:,}")
    print(f"Exported {len(tables)} CSV files to {output_dir}")
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean and model RetailPulse Superstore data.")
    parser.add_argument("--input", type=Path, default=None, help="Path to Superstore .xlsx/.xls file")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_PROCESSED_DIR, help="Output directory")
    args = parser.parse_args()
    run_pipeline(input_path=args.input, output_dir=args.output_dir)


if __name__ == "__main__":
    main()
