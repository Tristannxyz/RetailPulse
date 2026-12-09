"""Data loading utilities for the RetailPulse Streamlit app."""

from __future__ import annotations

from pathlib import Path
import sys
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.clean_data import DEFAULT_PROCESSED_DIR

DATA_FILE = DEFAULT_PROCESSED_DIR / "orders_cleaned.csv"
DISCOUNT_BAND_ORDER = ["No Discount", "Low (1-15%)", "Medium (16-30%)", "High (>30%)"]


@st.cache_data(show_spinner="Loading RetailPulse dataset...")
def load_orders_data(csv_path: Path = DATA_FILE) -> pd.DataFrame:
    """Load and validate the cleaned orders dataset from data/processed/orders_cleaned.csv."""
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at '{csv_path}'. "
            "Run 'python -m src.clean_data' first to generate data/processed/orders_cleaned.csv."
        )

    df = pd.read_csv(
        csv_path,
        parse_dates=["Order Date", "Ship Date"],
        dtype={"Postal Code": str},
    )
    df["Discount Band"] = pd.Categorical(
        df["Discount Band"], categories=DISCOUNT_BAND_ORDER, ordered=True
    )
    return df


def get_orders_or_stop() -> pd.DataFrame:
    """Load orders data for a Streamlit page, showing a friendly error if missing."""
    try:
        return load_orders_data()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()
