# RetailPulse — Retail Sales Performance & Business Intelligence Dashboard

RetailPulse is an end-to-end data analytics and business intelligence project built with **Python** (Pandas, NumPy, Matplotlib, Seaborn) and **Microsoft Power BI**. It transforms raw Sample Superstore retail transaction records (`Orders`, `People`, `Returns`) into a star-schema data model, exploratory visualizations, and an interactive 4-page executive dashboard.

## Key Business Insights (2023–2026)

- **Overall Performance:** \$2,326,534.35 in gross sales and \$292,296.81 in gross profit (**12.56%** profit margin) across **5,111** unique orders and **804** customers.
- **Product Profitability:** **Copiers** is the most profitable sub-category, while **Tables** and **Bookcases** generate negative total profit—heavily driven by aggressive discounting (**>30% discount** orders are net loss-making).
- **Regional & Manager Performance:** **West** (Sadie Pawthorne) leads in both revenue (\$739,813.41) and margin (14.98%), but also carries the highest order return rate (11.56% vs. 5.79% overall).
- **Customer & Shipping:** **Consumer** accounts for 50.32% of total sales, followed by **Corporate** (30.77%) and **Home Office** (18.91%), with an average shipping lead time of **3.96 days**.

---

## Power BI Dashboard

### 1. Executive Overview
![Executive Overview](reports/powerbi/page1_executive_overview.jpg)

### 2. Product & Discount Profitability
![Product & Discount](reports/powerbi/page2_product_discount.jpg)

### 3. Customer & Shipping Analysis
![Customer & Shipping](reports/powerbi/page3_customer_shipping.jpg)

### 4. Regional Managers & Returns
![Managers & Returns](reports/powerbi/page4_managers_returns.jpg)

---

## Python EDA Visualizations

| Monthly Sales & Profit Trend | Category & Sub-Category Performance |
|---|---|
| ![Monthly Trend](reports/figures/01_monthly_sales_profit_trend.png) | ![Category & Sub-Category](reports/figures/02_category_subcategory_performance.png) |

| Discount Impact on Profit | Returns by Category & Region |
|---|---|
| ![Discount Impact](reports/figures/05_discount_impact_on_profit.png) | ![Returns Analysis](reports/figures/06_returns_by_category_region.png) |

---

## Project Structure

```text
RetailPulse/
├── data/
│   ├── raw/                  # Raw Sample Superstore .xls/.xlsx workbook
│   └── processed/            # Cleaned CSVs & Star Schema for Power BI
├── notebooks/
│   └── 01_eda_retailpulse.ipynb
├── powerbi/
│   ├── POWERBI_GUIDE.md      # Star schema, DAX measures & dashboard layout
│   └── RetailPulse.pbix      # Interactive 4-page Power BI Desktop dashboard
├── reports/
│   ├── figures/              # Generated Matplotlib/Seaborn EDA charts (.png)
│   ├── powerbi/              # Power BI dashboard screenshots (.jpg)
│   └── eda_summary.txt       # Automated KPI & insight summary
├── src/
│   ├── clean_data.py         # Data cleaning, validation & star-schema export
│   └── eda_charts.py         # Automated EDA chart & summary report generator
├── tests/
│   └── test_pipeline.py      # Unit & integration tests for the pipeline
├── requirements.txt
└── README.md
```

## Live Demo

- **Streamlit Web App:** [Launch RetailPulse Live Demo](https://your-app-name.streamlit.app) *(replace with your Streamlit Community Cloud URL after deploying via [docs/deployment_guide.md](docs/deployment_guide.md))*

## Run the Website

**Option 1: Modern HTML / CSS / JavaScript Web App (Zero-build static site)**
```bash
python -m http.server 8000
```
Then open `http://localhost:8000/web/` in your browser.

**Option 2: Streamlit Web App**
```bash
streamlit run app/Home.py
```

### Website Screenshots

- **Home (Executive Overview):** KPIs with YoY deltas, monthly trend, and global sidebar filters
- **Sales Performance / Product / Customer / Regional / Profitability / Returns & Insights:** 6 interactive Plotly pages powered by `data/processed/orders_cleaned.csv`

## Quick Start

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Add the dataset**
   Place your Sample Superstore Excel workbook (`Orders`, `People`, and `Returns` sheets) inside `data/raw/`.

3. **Run the data cleaning & star-schema pipeline**
   ```bash
   python -m src.clean_data
   ```

4. **Generate EDA charts & insights summary**
   ```bash
   python -m src.eda_charts
   ```

5. **Open or rebuild the Power BI Dashboard**
   Open `powerbi/RetailPulse.pbix` in Power BI Desktop, or follow [powerbi/POWERBI_GUIDE.md](powerbi/POWERBI_GUIDE.md).

## Running Tests

```bash
pytest
```
