"""Monthly sales forecasting: 3 models, honest backtesting, MAPE.

Models
  naive           next months = last observed month          (weakest baseline)
  seasonal_naive  next months = same month one year earlier  (strong baseline for seasonal data)
  ets             Holt-Winters style exponential smoothing: level + damped trend + additive yearly seasonality

Accuracy is measured with rolling-origin backtesting: fit on the past, forecast the next
`horizon` months, compare with what really happened, slide the cut-off forward, repeat.
Metric: MAPE = mean(|actual - forecast| / actual) * 100.
"""
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.exponential_smoothing.ets import ETSModel

from .config import FORECAST_HORIZON

MIN_TRAIN = 24          # need two full years to learn yearly seasonality
MODELS = ("naive", "seasonal_naive", "ets")


def monthly_series(monthly_df: pd.DataFrame, value_col="sales") -> pd.Series:
    """Turn the SQL monthly result into a gap-free monthly pandas Series."""
    s = pd.Series(monthly_df[value_col].values, index=pd.to_datetime(monthly_df["order_month"]))
    return s.asfreq("MS", fill_value=0.0)


def mape(actual, forecast) -> float:
    actual, forecast = np.asarray(actual, float), np.asarray(forecast, float)
    mask = actual != 0
    return float(np.mean(np.abs(actual[mask] - forecast[mask]) / np.abs(actual[mask])) * 100)


def _future_index(series, horizon):
    return pd.date_range(series.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")


def fit_forecast(series: pd.Series, model: str, horizon=FORECAST_HORIZON) -> pd.DataFrame:
    """Return DataFrame[forecast, lower, upper] indexed by future month. lower/upper are NaN for naive models."""
    idx = _future_index(series, horizon)
    if model == "naive":
        f = np.repeat(series.iloc[-1], horizon)
        return pd.DataFrame({"forecast": f, "lower": np.nan, "upper": np.nan}, index=idx)
    if model == "seasonal_naive":
        f = [series.iloc[-12 + (i % 12)] for i in range(horizon)]
        return pd.DataFrame({"forecast": f, "lower": np.nan, "upper": np.nan}, index=idx)
    if model == "ets":
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit = ETSModel(series, error="add", trend="add", damped_trend=True,
                           seasonal="add", seasonal_periods=12).fit(disp=False)
            frame = fit.get_prediction(start=len(series), end=len(series) + horizon - 1).summary_frame(alpha=0.2)
        # 80% prediction interval; sales can't be negative so clip at 0
        return pd.DataFrame({"forecast": frame["mean"].values, "lower": frame["pi_lower"].values,
                             "upper": frame["pi_upper"].values}, index=idx).clip(lower=0)
    raise ValueError(f"unknown model {model}")


def backtest(series: pd.Series, horizon=FORECAST_HORIZON, folds=3) -> pd.DataFrame:
    """Rolling-origin evaluation. Returns one row per (model, fold) with its MAPE."""
    rows = []
    for k in range(folds, 0, -1):
        cut = len(series) - k * horizon
        if cut < MIN_TRAIN:
            continue
        train, test = series.iloc[:cut], series.iloc[cut:cut + horizon]
        for m in MODELS:
            pred = fit_forecast(train, m, horizon)["forecast"].values[:len(test)]
            rows.append({"model": m, "fold": folds - k + 1, "test_start": test.index[0].strftime("%Y-%m"),
                         "mape": mape(test.values, pred)})
    return pd.DataFrame(rows)


def run_forecast(series: pd.Series, horizon=FORECAST_HORIZON, folds=3) -> dict:
    """Backtest all models, pick the lowest mean MAPE, forecast the future with it."""
    if len(series) < MIN_TRAIN + horizon:
        raise ValueError(f"Need at least {MIN_TRAIN + horizon} months of history, got {len(series)}.")
    bt = backtest(series, horizon, folds)
    scores = bt.groupby("model")["mape"].mean().sort_values()
    best = scores.index[0]
    return {"best_model": best, "scores": scores.round(1).to_dict(), "backtest": bt,
            "forecast": fit_forecast(series, best, horizon), "horizon": horizon}
