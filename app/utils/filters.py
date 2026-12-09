"""Shared global sidebar filters backed by st.session_state."""

from __future__ import annotations

import datetime as dt
import pandas as pd
import streamlit as st


def apply_filters(
    df: pd.DataFrame,
    start_date: dt.date,
    end_date: dt.date,
    regions: list[str],
    categories: list[str],
    segments: list[str],
) -> pd.DataFrame:
    """Filter the orders DataFrame by date range, region, category, and segment."""
    if df.empty:
        return df.copy()

    mask = (
        (df["Order Date"].dt.date >= start_date)
        & (df["Order Date"].dt.date <= end_date)
    )
    if regions:
        mask &= df["Region"].isin(regions)
    else:
        return df.iloc[0:0].copy()

    if categories:
        mask &= df["Category"].isin(categories)
    else:
        return df.iloc[0:0].copy()

    if segments:
        mask &= df["Segment"].isin(segments)
    else:
        return df.iloc[0:0].copy()

    return df.loc[mask].copy()


def _init_filter_state(df: pd.DataFrame) -> tuple[dt.date, dt.date, list[str], list[str], list[str]]:
    min_date = df["Order Date"].min().date()
    max_date = df["Order Date"].max().date()
    all_regions = sorted(df["Region"].dropna().unique().tolist())
    all_categories = sorted(df["Category"].dropna().unique().tolist())
    all_segments = sorted(df["Segment"].dropna().unique().tolist())

    if "filter_date_range" not in st.session_state:
        st.session_state["filter_date_range"] = (min_date, max_date)
    if "filter_regions" not in st.session_state:
        st.session_state["filter_regions"] = all_regions
    if "filter_categories" not in st.session_state:
        st.session_state["filter_categories"] = all_categories
    if "filter_segments" not in st.session_state:
        st.session_state["filter_segments"] = all_segments

    return min_date, max_date, all_regions, all_categories, all_segments


def _reset_filters(
    min_date: dt.date,
    max_date: dt.date,
    all_regions: list[str],
    all_categories: list[str],
    all_segments: list[str],
) -> None:
    st.session_state["filter_date_range"] = (min_date, max_date)
    st.session_state["filter_regions"] = all_regions
    st.session_state["filter_categories"] = all_categories
    st.session_state["filter_segments"] = all_segments


def render_sidebar_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render shared sidebar filters and return the filtered DataFrame."""
    min_date, max_date, all_regions, all_categories, all_segments = _init_filter_state(df)

    st.sidebar.header("Global Filters")

    date_val = st.sidebar.date_input(
        "Order Date Range",
        min_value=min_date,
        max_value=max_date,
        key="filter_date_range",
    )
    if isinstance(date_val, tuple) and len(date_val) == 2:
        start_date, end_date = date_val
    else:
        start_date = end_date = date_val if isinstance(date_val, dt.date) else min_date

    regions = st.sidebar.multiselect("Region", options=all_regions, key="filter_regions")
    categories = st.sidebar.multiselect("Category", options=all_categories, key="filter_categories")
    segments = st.sidebar.multiselect("Customer Segment", options=all_segments, key="filter_segments")

    st.sidebar.button(
        "Reset filters",
        on_click=_reset_filters,
        args=(min_date, max_date, all_regions, all_categories, all_segments),
        use_container_width=True,
    )

    filtered = apply_filters(df, start_date, end_date, regions, categories, segments)
    st.sidebar.caption(f"Showing **{len(filtered):,}** of **{len(df):,}** line items")

    if filtered.empty:
        st.warning(
            "No records match your current filter selection. "
            "Try widening the date range or clicking **Reset filters** in the sidebar."
        )
        st.stop()

    return filtered
