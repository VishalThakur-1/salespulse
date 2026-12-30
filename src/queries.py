"""Run the .sql files and return pandas DataFrames.

Filters are turned into a WHERE clause made only of `?` placeholders, so user-chosen
values are always bound as parameters (never pasted into the SQL text).
"""
import sqlite3
from contextlib import closing

import pandas as pd

from .config import DB_PATH, SQL_DIR


def build_where(regions=None, categories=None, years=None):
    clauses, params = [], []
    for column, values in (("region", regions), ("category", categories), ("order_year", years)):
        if values:
            clauses.append(f"{column} IN ({','.join('?' * len(values))})")
            params.extend(values)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    return where, params


def run(name, regions=None, categories=None, years=None, db_path=DB_PATH) -> pd.DataFrame:
    where, params = build_where(regions, categories, years)
    sql = (SQL_DIR / f"{name}.sql").read_text().format(where=where)
    with closing(sqlite3.connect(db_path)) as con:
        return pd.read_sql_query(sql, con, params=params)


def data_source(db_path=DB_PATH) -> str:
    with closing(sqlite3.connect(db_path)) as con:
        row = con.execute("SELECT value FROM meta WHERE key='data_source'").fetchone()
    return row[0] if row else "unknown"


def filter_options(db_path=DB_PATH):
    with closing(sqlite3.connect(db_path)) as con:
        regions = [r[0] for r in con.execute("SELECT DISTINCT region FROM sales_clean ORDER BY 1")]
        cats = [r[0] for r in con.execute("SELECT DISTINCT category FROM sales_clean ORDER BY 1")]
        years = [r[0] for r in con.execute("SELECT DISTINCT order_year FROM sales_clean ORDER BY 1")]
    return regions, cats, years
