# RetailPulse — Power BI Data Model & Dashboard Guide

## 1. Import Data
In **Power BI Desktop**, go to **Get Data → Text/CSV** and import the 5 star-schema tables from `data/processed/`:
- `fact_orders.csv`
- `dim_customers.csv`
- `dim_products.csv`
- `dim_geography.csv`
- `dim_date.csv`

Mark `dim_date` as a **Date Table** (`Table tools → Mark as date table → Date`).

---

## 2. Star Schema Relationships

| From (Many) | To (One) | Cardinality | Cross-Filter |
|---|---|---|---|
| `fact_orders[Order Date]` | `dim_date[Date]` | Many-to-One (`*:1`) | Single |
| `fact_orders[Customer ID]` | `dim_customers[Customer ID]` | Many-to-One (`*:1`) | Single |
| `fact_orders[Product ID]` | `dim_products[Product ID]` | Many-to-One (`*:1`) | Single |
| `fact_orders[Geo Key]` | `dim_geography[Geo Key]` | Many-to-One (`*:1`) | Single |

---

## 3. Core DAX Measures

Create a dedicated `_Measures` table (or place these in `fact_orders`):

```dax
Total Sales = SUM(fact_orders[Sales])

Total Profit = SUM(fact_orders[Profit])

Net Sales = SUM(fact_orders[Net Sales])

Net Profit = SUM(fact_orders[Net Profit])

Profit Margin % =
DIVIDE([Total Profit], [Total Sales], 0)

Total Orders =
DISTINCTCOUNT(fact_orders[Order ID])

Total Quantity =
SUM(fact_orders[Quantity])

Avg Order Value =
DIVIDE([Total Sales], [Total Orders], 0)

Return Rate % =
DIVIDE(
    CALCULATE(DISTINCTCOUNT(fact_orders[Order ID]), fact_orders[Is Returned] = TRUE()),
    [Total Orders],
    0
)

Avg Shipping Days =
AVERAGE(fact_orders[Shipping Days])

Sales YoY % =
VAR PrevYearSales =
    CALCULATE([Total Sales], SAMEPERIODLASTYEAR(dim_date[Date]))
RETURN
    DIVIDE([Total Sales] - PrevYearSales, PrevYearSales, 0)
```

---

## 4. Recommended 4-Page Dashboard Layout

### Page 1: Executive Overview
- **KPI Cards:** Total Sales, Total Profit, Profit Margin %, Total Orders, Return Rate %
- **Line Chart:** Monthly Sales & Profit (`dim_date[Year-Month]`)
- **Bar Chart:** Sales & Profit by Category / Sub-Category
- **Map / Bar:** Sales by Region & Country/Region (`United States` & `Canada`)
- **Slicers:** Year, Region, Category, Segment

### Page 2: Product & Discount Profitability
- **Horizontal Bar Chart:** Profit by Sub-Category (conditional formatting: red for negative)
- **Column Chart:** Average Profit & Margin by `Discount Band`
- **Table:** Top 10 Most Profitable Products & Bottom 10 Loss-Making Products

### Page 3: Customer & Shipping Analysis
- **Donut / Bar Chart:** Sales & Profit by Customer Segment (`Consumer`, `Corporate`, `Home Office`)
- **Top N Table:** Top 15 Customers by Sales, Profit, and Order Count
- **Bar Chart:** Orders & Avg Shipping Days by `Ship Mode`

### Page 4: Regional Managers & Returns
- **Matrix:** `Regional Manager` × `Region` showing Sales, Profit, Margin %, and Return Rate %
- **Bar Chart:** Return Rate % by Category & Sub-Category
- **Detail Table:** Returned Orders (`Is Returned = TRUE`) with Sales & Profit impact
