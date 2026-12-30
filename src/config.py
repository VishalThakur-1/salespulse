"""Paths and constants shared by every module."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_CSV = DATA_DIR / "Sample - Superstore.csv"   # Kaggle "Superstore" file (any of the common names works)
DB_PATH = DATA_DIR / "salespulse.db"
SQL_DIR = ROOT / "sql"
REPORT_DIR = ROOT / "reports"
RANDOM_STATE = 42

# Kaggle Superstore column -> snake_case column used in SQL
RENAME_MAP = {
    "Row ID": "row_id", "Order ID": "order_id", "Order Date": "order_date", "Ship Date": "ship_date",
    "Ship Mode": "ship_mode", "Customer ID": "customer_id", "Customer Name": "customer_name",
    "Segment": "segment", "Country": "country", "City": "city", "State": "state",
    "Postal Code": "postal_code", "Region": "region", "Product ID": "product_id",
    "Category": "category", "Sub-Category": "sub_category", "Product Name": "product_name",
    "Sales": "sales", "Quantity": "quantity", "Discount": "discount", "Profit": "profit",
}
CSV_CANDIDATES = ["Sample - Superstore.csv", "Sample-Superstore.csv", "Superstore.csv", "train.csv"]
FORECAST_HORIZON = 6   # months
