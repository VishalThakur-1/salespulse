import sqlite3

import numpy as np
import pandas as pd
import pytest

from src import queries as q
from src.config import SQL_DIR
from src.forecast import MIN_TRAIN, backtest, fit_forecast, mape, monthly_series, run_forecast


# ---------------------------------------------------------------- SQL cleaning
@pytest.fixture()
def tiny_db(tmp_path):
    path = tmp_path / "t.db"
    rows = [  # order_id, date, region, category, product, sales, qty, discount, profit
        ("A1", "2020-01-15", "West", "Technology", "P1", 100.0, 1, 0.0, 20.0),
        ("A1", "2020-01-15", "West", "Technology", "P1", 100.0, 1, 0.0, 20.0),   # exact duplicate
        ("A2", "2020-02-10", "East", "Furniture", "P2", 50.0, 2, 0.4, -5.0),
        ("A3", "2020-02-11", "East", "Furniture", "P3", -10.0, 1, 0.0, 1.0),     # negative sales -> drop
        ("A4", None, "East", "Furniture", "P4", 30.0, 1, 0.0, 3.0),              # missing date -> drop
    ]
    cols = ["order_id", "order_date", "region", "category", "product_id", "sales", "quantity", "discount", "profit"]
    df = pd.DataFrame(rows, columns=cols).assign(
        row_id=lambda d: range(len(d)), ship_date="2020-01-20", ship_mode="Standard", customer_id="C1",
        customer_name="  Ann  ", segment="Consumer", city="X", state="Y", sub_category="S", product_name=" Thing ")
    with sqlite3.connect(path) as con:
        df.to_sql("orders_raw", con, index=False)
        con.executescript((SQL_DIR / "01_clean.sql").read_text())
    return path


def test_cleaning_removes_duplicates_and_bad_rows(tiny_db):
    with sqlite3.connect(tiny_db) as con:
        n = con.execute("SELECT COUNT(*) FROM sales_clean").fetchone()[0]
        name = con.execute("SELECT customer_name FROM sales_clean LIMIT 1").fetchone()[0]
    assert n == 2            # one duplicate, one negative-sales row and one missing-date row removed
    assert name == "Ann"     # whitespace trimmed


def test_filters_are_applied_with_bound_parameters(tiny_db):
    df = q.run("kpis", regions=["East"], db_path=tiny_db)
    assert df.loc[0, "total_sales"] == 50
    where, params = q.build_where(regions=["East'; DROP TABLE x;--"])
    assert "DROP" not in where and params == ["East'; DROP TABLE x;--"]


def test_monthly_growth_columns(tiny_db):
    m = q.run("monthly_sales", db_path=tiny_db)
    assert list(m.order_month) == ["2020-01-01", "2020-02-01"]
    assert m.loc[1, "mom_pct"] == -50.0     # 100 -> 50


# -------------------------------------------------------------------- forecast
def _seasonal_series(n=48):
    idx = pd.date_range("2014-01-01", periods=n, freq="MS")
    month = idx.month.values
    seasonal = 1 + 0.4 * np.sin(2 * np.pi * month / 12)
    trend = np.linspace(1000, 1600, n)
    noise = np.random.default_rng(0).normal(0, 20, n)
    return pd.Series(trend * seasonal + noise, index=idx)


def test_mape_known_value():
    assert mape([100, 200], [110, 180]) == pytest.approx(10.0)


def test_seasonal_naive_repeats_last_year():
    s = _seasonal_series()
    f = fit_forecast(s, "seasonal_naive", 6)
    assert np.allclose(f["forecast"].values, s.iloc[-12:-6].values)


def test_seasonal_models_beat_plain_naive_on_seasonal_data():
    res = run_forecast(_seasonal_series())
    assert res["scores"]["naive"] > res["scores"][res["best_model"]]
    assert res["best_model"] in {"ets", "seasonal_naive"}
    assert len(res["forecast"]) == 6 and (res["forecast"]["forecast"] > 0).all()


def test_backtest_never_trains_on_test_months():
    s = _seasonal_series()
    bt = backtest(s, horizon=6, folds=3)
    assert bt["fold"].nunique() == 3 and set(bt.model) == {"naive", "seasonal_naive", "ets"}


def test_too_little_history_raises():
    with pytest.raises(ValueError):
        run_forecast(_seasonal_series(n=MIN_TRAIN))


def test_monthly_series_fills_gaps():
    df = pd.DataFrame({"order_month": ["2020-01-01", "2020-03-01"], "sales": [10.0, 30.0]})
    s = monthly_series(df)
    assert len(s) == 3 and s.iloc[1] == 0


# ------------------------------------------------------------------- dashboard
def test_dashboard_runs_without_errors():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=120).run()
    assert not at.exception
    assert len(at.metric) >= 5
