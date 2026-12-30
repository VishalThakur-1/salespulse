"""Load raw data into SQLite, then run sql/01_clean.sql to build the clean table.

Run:  python -m src.load_db
"""
import sqlite3

import pandas as pd

from .config import CSV_CANDIDATES, DATA_DIR, DB_PATH, RENAME_MAP, SQL_DIR
from .data_gen import generate_superstore


def read_raw():
    """Return (raw dataframe, source label). Real CSV wins over synthetic."""
    for name in CSV_CANDIDATES:
        path = DATA_DIR / name
        if path.exists():
            # The Kaggle Superstore file is Windows-1252 encoded, not UTF-8
            df = pd.read_csv(path, encoding="cp1252")
            return df, f"Superstore CSV ({name})"
    return generate_superstore(), "synthetic (demo data)"


def build_database():
    raw, source = read_raw()
    df = raw.rename(columns=RENAME_MAP)
    # Dates in the file are m/d/Y text -> store as ISO yyyy-mm-dd so SQL date functions work
    for c in ("order_date", "ship_date"):
        df[c] = pd.to_datetime(df[c], format="mixed", errors="coerce").dt.strftime("%Y-%m-%d")

    DATA_DIR.mkdir(exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        df.to_sql("orders_raw", con, if_exists="replace", index=False)
        con.executescript((SQL_DIR / "01_clean.sql").read_text())
        con.execute("DROP TABLE IF EXISTS meta")
        con.execute("CREATE TABLE meta (key TEXT, value TEXT)")
        con.execute("INSERT INTO meta VALUES ('data_source', ?)", (source,))
        n_raw = con.execute("SELECT COUNT(*) FROM orders_raw").fetchone()[0]
        n_clean = con.execute("SELECT COUNT(*) FROM sales_clean").fetchone()[0]
    print(f"Source: {source}\nRaw rows: {n_raw:,} -> clean rows: {n_clean:,} (removed {n_raw - n_clean:,})\nDB: {DB_PATH}")
    return source


if __name__ == "__main__":
    build_database()
