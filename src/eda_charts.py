"""Automated Exploratory Data Analysis (EDA) charts & summary for RetailPulse."""

from __future__ import annotations

import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_CSV = PROJECT_ROOT / "data" / "processed" / "orders_cleaned.csv"
DEFAULT_FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
DEFAULT_SUMMARY_PATH = PROJECT_ROOT / "reports" / "eda_summary.txt"

sns.set_theme(style="whitegrid", context="notebook")
PALETTE_PRIMARY = "#1f4e79"
PALETTE_ACCENT = "#2e8b57"
PALETTE_DANGER = "#c0392b"


def load_cleaned_orders(csv_path: Path = DEFAULT_INPUT_CSV) -> pd.DataFrame:
    """Load the cleaned orders dataset."""
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at '{csv_path}'. Run 'python -m src.clean_data' first."
        )
    df = pd.read_csv(csv_path, parse_dates=["Order Date", "Ship Date"])
    return df


def plot_monthly_trend(df: pd.DataFrame, out_dir: Path) -> Path:
    """Plot monthly sales and profit trend."""
    monthly = (
        df.groupby("Order Year-Month", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Order Year-Month")
    )

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(monthly["Order Year-Month"], monthly["Sales"], marker="o", label="Sales", color=PALETTE_PRIMARY, linewidth=2.2)
    ax.plot(monthly["Order Year-Month"], monthly["Profit"], marker="s", label="Profit", color=PALETTE_ACCENT, linewidth=2.0)
    ax.set_title("Monthly Sales & Profit Trend", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Order Month")
    ax.set_ylabel("Amount ($)")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    step = max(1, len(monthly) // 12)
    ax.set_xticks(range(0, len(monthly), step))
    ax.set_xticklabels(monthly["Order Year-Month"].iloc[::step], rotation=45, ha="right")
    ax.legend()
    plt.tight_layout()
    out_path = out_dir / "01_monthly_sales_profit_trend.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_category_subcategory(df: pd.DataFrame, out_dir: Path) -> Path:
    """Plot Sales by Category and Profit by Sub-Category."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    cat = df.groupby("Category", as_index=False)[["Sales", "Profit"]].sum().sort_values("Sales", ascending=False)
    sns.barplot(data=cat, x="Category", y="Sales", ax=axes[0], color=PALETTE_PRIMARY)
    axes[0].set_title("Total Sales by Category", fontsize=12, fontweight="bold")
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    sub = df.groupby("Sub-Category", as_index=False)["Profit"].sum().sort_values("Profit")
    colors = [PALETTE_DANGER if val < 0 else PALETTE_ACCENT for val in sub["Profit"]]
    axes[1].barh(sub["Sub-Category"], sub["Profit"], color=colors)
    axes[1].axvline(0, color="black", linewidth=0.8)
    axes[1].set_title("Total Profit by Sub-Category", fontsize=12, fontweight="bold")
    axes[1].xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    plt.tight_layout()
    out_path = out_dir / "02_category_subcategory_performance.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_regional_performance(df: pd.DataFrame, out_dir: Path) -> Path:
    """Plot Sales and Profit by Region with Regional Manager."""
    reg = (
        df.groupby(["Region", "Regional Manager"], as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Sales", ascending=False)
    )
    reg["Label"] = reg["Region"] + "\n(" + reg["Regional Manager"] + ")"

    melted = reg.melt(id_vars="Label", value_vars=["Sales", "Profit"], var_name="Metric", value_name="Amount")
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(data=melted, x="Label", y="Amount", hue="Metric", ax=ax, palette=[PALETTE_PRIMARY, PALETTE_ACCENT])
    ax.set_title("Regional Sales & Profit Performance", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("Region (Regional Manager)")
    ax.set_ylabel("Amount ($)")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    plt.tight_layout()
    out_path = out_dir / "03_regional_performance.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_customer_analysis(df: pd.DataFrame, out_dir: Path) -> Path:
    """Plot Sales by Segment and Top 10 Customers."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    seg = df.groupby("Segment", as_index=False)[["Sales", "Profit"]].sum().sort_values("Sales", ascending=False)
    sns.barplot(data=seg, x="Segment", y="Sales", ax=axes[0], color=PALETTE_PRIMARY)
    axes[0].set_title("Sales by Customer Segment", fontsize=12, fontweight="bold")
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    top_cust = (
        df.groupby("Customer Name", as_index=False)["Sales"]
        .sum()
        .sort_values("Sales", ascending=False)
        .head(10)
        .sort_values("Sales")
    )
    axes[1].barh(top_cust["Customer Name"], top_cust["Sales"], color=PALETTE_ACCENT)
    axes[1].set_title("Top 10 Customers by Sales", fontsize=12, fontweight="bold")
    axes[1].xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))

    plt.tight_layout()
    out_path = out_dir / "04_customer_segment_and_top_customers.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_discount_impact(df: pd.DataFrame, out_dir: Path) -> Path:
    """Plot average profit by Discount Band."""
    band_order = ["No Discount", "Low (1-15%)", "Medium (16-30%)", "High (>30%)"]
    disc = (
        df.groupby("Discount Band", as_index=False)[["Profit", "Profit Margin %"]]
        .mean()
    )
    disc["Discount Band"] = pd.Categorical(disc["Discount Band"], categories=band_order, ordered=True)
    disc = disc.sort_values("Discount Band").dropna(subset=["Discount Band"])

    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [PALETTE_DANGER if v < 0 else PALETTE_PRIMARY for v in disc["Profit"]]
    ax.bar(disc["Discount Band"].astype(str), disc["Profit"], color=colors)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Average Profit per Line Item by Discount Band", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Discount Band")
    ax.set_ylabel("Average Profit ($)")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    plt.tight_layout()
    out_path = out_dir / "05_discount_impact_on_profit.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_returns_analysis(df: pd.DataFrame, out_dir: Path) -> Path:
    """Plot return rate by Category and Region."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    cat_ret = df.groupby("Category", as_index=False)["Is Returned"].mean()
    cat_ret["Return Rate %"] = cat_ret["Is Returned"] * 100
    sns.barplot(data=cat_ret, x="Category", y="Return Rate %", ax=axes[0], color=PALETTE_DANGER)
    axes[0].set_title("Return Rate (%) by Category", fontsize=12, fontweight="bold")
    axes[0].yaxis.set_major_formatter(mtick.PercentFormatter())

    reg_ret = df.groupby("Region", as_index=False)["Is Returned"].mean()
    reg_ret["Return Rate %"] = reg_ret["Is Returned"] * 100
    sns.barplot(data=reg_ret, x="Region", y="Return Rate %", ax=axes[1], color=PALETTE_PRIMARY)
    axes[1].set_title("Return Rate (%) by Region", fontsize=12, fontweight="bold")
    axes[1].yaxis.set_major_formatter(mtick.PercentFormatter())

    plt.tight_layout()
    out_path = out_dir / "06_returns_by_category_region.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def write_summary_report(df: pd.DataFrame, summary_path: Path) -> Path:
    """Write a concise text summary of key business metrics and insights."""
    total_sales = df["Sales"].sum()
    total_profit = df["Profit"].sum()
    margin = (total_profit / total_sales * 100) if total_sales else 0.0
    total_orders = df["Order ID"].nunique()
    total_customers = df["Customer ID"].nunique()
    return_rate = df["Is Returned"].mean() * 100
    avg_ship_days = df["Shipping Days"].mean()

    top_sub = df.groupby("Sub-Category")["Profit"].sum().idxmax()
    worst_sub = df.groupby("Sub-Category")["Profit"].sum().idxmin()
    top_region = df.groupby("Region")["Sales"].sum().idxmax()

    lines = [
        "RetailPulse — Exploratory Data Analysis Summary",
        "=" * 48,
        f"Date Range:          {df['Order Date'].min().date()} to {df['Order Date'].max().date()}",
        f"Total Line Items:    {len(df):,}",
        f"Unique Orders:       {total_orders:,}",
        f"Unique Customers:    {total_customers:,}",
        f"Gross Sales:         ${total_sales:,.2f}",
        f"Gross Profit:        ${total_profit:,.2f}",
        f"Overall Margin:      {margin:.2f}%",
        f"Return Rate (Items): {return_rate:.2f}%",
        f"Avg Shipping Days:   {avg_ship_days:.2f} days",
        "",
        "Key Highlights:",
        f"- Top Revenue Region:         {top_region}",
        f"- Most Profitable Sub-Cat:    {top_sub}",
        f"- Least Profitable Sub-Cat:   {worst_sub}",
    ]
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text("\n".join(lines), encoding="utf-8")
    return summary_path


def generate_all_eda(
    input_csv: Path = DEFAULT_INPUT_CSV,
    figures_dir: Path = DEFAULT_FIGURES_DIR,
    summary_path: Path = DEFAULT_SUMMARY_PATH,
) -> list[Path]:
    """Generate all EDA charts and the summary report."""
    df = load_cleaned_orders(input_csv)
    figures_dir.mkdir(parents=True, exist_ok=True)
    outputs = [
        plot_monthly_trend(df, figures_dir),
        plot_category_subcategory(df, figures_dir),
        plot_regional_performance(df, figures_dir),
        plot_customer_analysis(df, figures_dir),
        plot_discount_impact(df, figures_dir),
        plot_returns_analysis(df, figures_dir),
        write_summary_report(df, summary_path),
    ]
    print(f"Generated {len(outputs) - 1} charts in {figures_dir} and summary at {summary_path}")
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate RetailPulse EDA charts and summary.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT_CSV)
    parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR)
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY_PATH)
    args = parser.parse_args()
    generate_all_eda(input_csv=args.input, figures_dir=args.figures_dir, summary_path=args.summary)


if __name__ == "__main__":
    main()
