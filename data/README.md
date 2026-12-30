# Data

This folder already contains `Sample - Superstore.csv` (the public Superstore retail dataset), so the project
uses real data. If the file is missing, SalesPulse builds a **synthetic Superstore-style dataset**
(`src/data_gen.py`) so it still runs. To restore the real data:

1. Download "Superstore" (also called "Sample - Superstore") from Kaggle, e.g. search
   *"Superstore dataset"* on https://www.kaggle.com/datasets (free account needed).
2. Save the CSV in this folder as `Sample - Superstore.csv` (also accepted: `Sample-Superstore.csv`,
   `Superstore.csv`, `train.csv`).
3. Rebuild: `python -m src.load_db`, then `python -m src.insights`, then `streamlit run app.py`.

The loader reads the file as Windows-1252 (how the Kaggle copy is saved) and expects these columns:
Row ID, Order ID, Order Date, Ship Date, Ship Mode, Customer ID, Customer Name, Segment, Country, City,
State, Postal Code, Region, Product ID, Category, Sub-Category, Product Name, Sales, Quantity, Discount, Profit.
If your copy uses different column names, adjust `RENAME_MAP` in `src/config.py`.
