"""SalesPulse dashboard.  Run:  streamlit run app.py"""
import altair as alt
import pandas as pd
import streamlit as st

from src import queries as q
from src.config import DB_PATH
from src.forecast import MIN_TRAIN, monthly_series, run_forecast
from src.load_db import build_database

st.set_page_config(page_title="SalesPulse", page_icon="📈", layout="wide")

if not DB_PATH.exists():                       # first run: build the SQLite database
    with st.spinner("Building database for the first time..."):
        build_database()


@st.cache_data(show_spinner=False)
def cached(name, regions, categories, years):
    return q.run(name, list(regions) or None, list(categories) or None, list(years) or None)


@st.cache_data(show_spinner=False)
def cached_forecast(regions, categories):
    monthly = cached("monthly_sales", regions, categories, ())      # forecast uses ALL years
    return run_forecast(monthly_series(monthly))


# ------------------------------------------------------------------ sidebar
all_regions, all_cats, all_years = q.filter_options()
st.sidebar.header("Filters")
regions = tuple(st.sidebar.multiselect("Region", all_regions, default=all_regions))
categories = tuple(st.sidebar.multiselect("Category", all_cats, default=all_cats))
years = tuple(st.sidebar.multiselect("Year (charts only; forecast uses all years)", all_years, default=all_years))
st.sidebar.caption(f"Data source: {q.data_source()}")

st.title("📈 SalesPulse: Sales Analytics & Forecast")
if q.data_source().startswith("synthetic"):
    st.warning("Demo mode: this dashboard is showing synthetic data. Add the real Superstore CSV to `data/` "
               "and run `python -m src.load_db` to switch.")

kpi = cached("kpis", regions, categories, years)
if kpi.empty or pd.isna(kpi.loc[0, "total_sales"]):
    st.info("No data for these filters. Pick at least one region, category and year.")
    st.stop()
k = kpi.iloc[0]

# change of the latest selected year against the year before it
latest = max(years or all_years)
now = cached("kpis", regions, categories, (latest,)).iloc[0]
before = cached("kpis", regions, categories, (latest - 1,)).iloc[0]


def change(col):
    if pd.isna(now[col]) or pd.isna(before[col]) or before[col] <= 0:
        return None
    return f"{(now[col] / before[col] - 1) * 100:+.1f}% ({latest} vs {latest - 1})"


cards = [("Total sales", f"${k.total_sales:,.0f}", "total_sales"),
         ("Total profit", f"${k.total_profit:,.0f}", "total_profit"),
         ("Profit margin", f"{k.profit_margin_pct}%", None),
         ("Orders", f"{int(k.orders):,}", "orders"),
         ("Avg order value", f"${k.avg_order_value:,.0f}", "avg_order_value")]
for box, (label, value, col) in zip(st.columns(5), cards):
    box.metric(label, value, change(col) if col else None, border=True)

# highlights that follow the filters
by_sub = cached("subcategory", regions, categories, years)
best, worst = by_sub.loc[by_sub.profit.idxmax()], by_sub.loc[by_sub.profit.idxmin()]
h1, h2 = st.columns(2)
h1.success(f"**Top earner:** {best.sub_category}, profit ${best.profit:,.0f}")
if worst.profit < 0:
    h2.error(f"**Losing money:** {worst.sub_category}, loss ${-worst.profit:,.0f}")
else:
    h2.info(f"**Lowest profit:** {worst.sub_category}, ${worst.profit:,.0f}")

tab_trend, tab_prod, tab_profit, tab_fc = st.tabs(["Sales trends", "Products", "Profitability", "Forecast"])

# ------------------------------------------------------------------- trends
with tab_trend:
    monthly = cached("monthly_sales", regions, categories, years)
    monthly["order_month"] = pd.to_datetime(monthly["order_month"])
    measure = st.radio("Show", ["Sales", "Profit", "Orders"], horizontal=True)
    col = measure.lower()
    st.subheader(f"Monthly {col}")
    st.altair_chart(alt.Chart(monthly).mark_area(
        line={"color": "#8b7dff"}, color="#8b7dff", opacity=0.3, point=True).encode(
        x=alt.X("order_month:T", title="Month"), y=alt.Y(f"{col}:Q", title=measure, stack=None),
        tooltip=[alt.Tooltip("order_month:T", format="%b %Y"), "sales:Q", "profit:Q", "orders:Q", "yoy_pct:Q"]
    ).interactive(bind_y=False), width="stretch")
    st.caption("Scroll to zoom, drag to pan, hover for details.")
    st.download_button("Download monthly data (CSV)", monthly.to_csv(index=False), "monthly_sales.csv", "text/csv")
    seas = cached("seasonality", regions, categories, years)
    st.subheader("Seasonality: average sales by calendar month")
    st.altair_chart(alt.Chart(seas).mark_bar().encode(
        x=alt.X("month_num:O", title="Month (1 = Jan)"), y=alt.Y("avg_sales:Q", title="Average sales ($)")), width="stretch")
    st.caption("Growth by month (MoM = vs previous month, YoY = vs same month last year)")
    st.dataframe(monthly.tail(12).assign(order_month=lambda d: d.order_month.dt.strftime("%b %Y")),
                 hide_index=True, width="stretch")

# ----------------------------------------------------------------- products
with tab_prod:
    prods = cached("top_products", regions, categories, years)
    left, right = st.columns(2)
    with left:
        st.subheader("Top 10 products by sales")
        top = prods.head(10)
        st.altair_chart(alt.Chart(top).mark_bar().encode(
            y=alt.Y("product_name:N", sort="-x", title=None), x=alt.X("sales:Q", title="Sales ($)"),
            color=alt.Color("profit:Q", title="Profit", scale=alt.Scale(scheme="redyellowgreen", domainMid=0)),
            tooltip=["product_name", "category", "sales", "profit", "units"]), width="stretch")
    with right:
        st.subheader("10 biggest money-losers")
        st.dataframe(prods.sort_values("profit").head(10)[["product_name", "sub_category", "sales", "profit", "units"]],
                     hide_index=True, width="stretch")

# ------------------------------------------------------------ profitability
with tab_profit:
    cr = cached("category_region", regions, categories, years)
    st.subheader("Profit margin (%) by category and region")
    heat = alt.Chart(cr).mark_rect().encode(
        x="region:N", y="category:N",
        color=alt.Color("margin_pct:Q", title="Margin %", scale=alt.Scale(scheme="redyellowgreen", domainMid=0)),
        tooltip=["category", "region", "sales", "profit", "margin_pct"])
    text = alt.Chart(cr).mark_text().encode(x="region:N", y="category:N", text=alt.Text("margin_pct:Q", format=".1f"))
    st.altair_chart(heat + text, width="stretch")

    a, b = st.columns(2)
    with a:
        st.subheader("Profit by sub-category")
        sub = cached("subcategory", regions, categories, years)
        st.altair_chart(alt.Chart(sub).mark_bar().encode(
            y=alt.Y("sub_category:N", sort="x", title=None), x=alt.X("profit:Q", title="Profit ($)"),
            color=alt.condition(alt.datum.profit < 0, alt.value("#c62828"), alt.value("#2e7d32")),
            tooltip=["sub_category", "sales", "profit", "margin_pct"]), width="stretch")
    with b:
        st.subheader("Does discounting hurt profit?")
        disc = cached("discount_impact", regions, categories, years)
        st.altair_chart(alt.Chart(disc).mark_bar().encode(
            x=alt.X("discount_band:N", sort=None, title="Discount band"), y=alt.Y("margin_pct:Q", title="Profit margin (%)"),
            color=alt.condition(alt.datum.margin_pct < 0, alt.value("#c62828"), alt.value("#2e7d32")),
            tooltip=["discount_band", "lines", "sales", "profit", "margin_pct"]), width="stretch")

# ----------------------------------------------------------------- forecast
with tab_fc:
    st.subheader("6-month sales forecast")
    st.caption("Uses the full history of the selected regions and categories. The model with the lowest "
               "backtest error is chosen automatically.")
    try:
        res = cached_forecast(regions, categories)
    except ValueError as e:
        st.info(f"Not enough history to forecast for this selection. {e}")
    else:
        hist = monthly_series(cached("monthly_sales", regions, categories, ())).rename("sales").reset_index()
        hist.columns = ["month", "sales"]
        fc = res["forecast"].reset_index().rename(columns={"index": "month"})
        base = alt.Chart().encode(x=alt.X("month:T", title="Month"))
        layers = [alt.Chart(hist).mark_line(color="#1f77b4").encode(x="month:T", y=alt.Y("sales:Q", title="Sales ($)")),
                  alt.Chart(fc).mark_line(color="#ff7f0e", strokeDash=[5, 4], point=True).encode(x="month:T", y="forecast:Q")]
        if fc["lower"].notna().all():
            layers.append(alt.Chart(fc).mark_area(opacity=0.2, color="#ff7f0e").encode(x="month:T", y="lower:Q", y2="upper:Q"))
        st.altair_chart(alt.layer(*layers), width="stretch")

        m1, m2 = st.columns(2)
        m1.metric("Chosen model", res["best_model"])
        m2.metric("Backtest MAPE", f"{res['scores'][res['best_model']]}%")
        st.write("**Forecast accuracy by model** (average MAPE over rolling backtests; lower is better)")
        st.dataframe(pd.Series(res["scores"], name="MAPE %").rename_axis("model").reset_index(), hide_index=True, width="stretch")
        st.write("**Target planner**")
        lift = st.slider("What if sales beat or miss the forecast by (%)", -30, 30, 0)
        total = res["forecast"]["forecast"].sum()
        st.metric("6-month total in this scenario", f"${total * (1 + lift / 100):,.0f}",
                  f"{total * lift / 100:+,.0f} vs forecast" if lift else None, border=True)
        st.write("**Forecast values**")
        out = res["forecast"].round(0).reset_index().rename(columns={"index": "month"})
        out["month"] = out["month"].dt.strftime("%b %Y")
        st.dataframe(out, hide_index=True, width="stretch")
        st.caption("Shaded band = 80% prediction interval (shown for the ETS model). MAPE = mean absolute % error.")
