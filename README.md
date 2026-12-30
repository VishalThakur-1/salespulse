# SalesPulse: Sales Forecasting & Analytics Dashboard

Retail sales analytics built on **SQL (SQLite)** and **Python**: SQL cleans and aggregates the
transactions, a **time-series model** forecasts monthly demand (accuracy measured with **MAPE** via
backtesting), a **Streamlit dashboard** shows trends, top products, profitability and the forecast,
and a script writes **business insights and recommendations** straight from the data.

> **Data:** the Kaggle **Superstore** sales dataset (9,994 order lines, 2014-2017) is included in `data/`.
> If that file is ever removed, the project falls back to synthetic demo data (the dashboard shows a banner).

## Dashboard features

- KPI cards with year-on-year change and live highlights
- Zoomable trend chart for sales, profit or orders, with CSV download
- Product and profitability views
- 6-month forecast with a simple target planner

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m src.load_db        # raw data -> SQLite -> clean table (runs sql/01_clean.sql)
python -m src.insights       # writes reports/business_insights.md
streamlit run app.py         # dashboard at http://localhost:8501
pytest -q                    # 10 tests
```

## Layout

```
sql/01_clean.sql         dedupe, drop invalid rows, trim text, add month/year/margin columns
sql/monthly_sales.sql    monthly totals + MoM and YoY growth (LAG window function)
sql/top_products.sql     product ranking (RANK window function)
sql/category_region.sql, subcategory.sql, discount_impact.sql, seasonality.sql, kpis.sql
src/load_db.py           CSV (or synthetic) -> SQLite -> clean table
src/queries.py           runs the .sql files; filters use bound ? parameters (no SQL injection)
src/forecast.py          naive / seasonal-naive / ETS models, rolling backtest, MAPE
src/insights.py          builds reports/business_insights.md from the data
app.py                   Streamlit dashboard (filters, 4 tabs)
tests/                   SQL cleaning, forecasting and dashboard smoke tests
```

## How the forecast works

1. SQL produces a monthly sales total; Python fills any empty months with 0.
2. Three models compete: **naive** (repeat last month), **seasonal naive** (repeat same month last year),
   **ETS** (exponential smoothing with damped trend and yearly seasonality).
3. **Rolling-origin backtest**: fit on the past, predict the next 6 months, compare with reality,
   move the cut-off forward 3 times. Average **MAPE** per model decides the winner.
4. The winner forecasts the next 6 months; ETS also gives an 80% prediction band.

## Limitations

- The forecast only knows past patterns: it cannot anticipate promotions, price changes or shocks.
- About 48 months of data allows only a few backtest folds, so the MAPE itself is a rough estimate.
- MAPE is unstable when actual values are near zero (not an issue for company-wide monthly totals,
  but it can be for tiny region/category selections).
- Insights describe correlation in this dataset, not proven causes (e.g. discounts and losses).

## Author

Vishal Thakur

## Dashboard

![SalesPulse dashboard](Img/dashboard.png)