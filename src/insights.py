"""Generate reports/business_insights.md straight from the data (no hand-typed numbers).

Run:  python -m src.insights
"""
import numpy as np

from . import queries as q
from .config import REPORT_DIR
from .forecast import monthly_series, run_forecast

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def money(x):
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def build_report() -> str:
    source = q.data_source()
    kpi = q.run("kpis").iloc[0]
    monthly = q.run("monthly_sales")
    cat_reg = q.run("category_region")
    sub = q.run("subcategory")
    disc = q.run("discount_impact")
    seas = q.run("seasonality")
    prod = q.run("top_products")

    L, rec = [], []
    L.append("# SalesPulse: Business Insights\n")
    L.append(f"*Data source: **{source}**. Every number below is computed by `src/insights.py` from this data.*\n")
    if source.startswith("synthetic"):
        L.append("> **Demo data warning:** these findings describe generated data, not a real business. "
                 "Re-run after loading the real Superstore CSV and rewrite the takeaways in your own words.\n")

    # 1. Headline
    L.append("## 1. Headline numbers")
    L.append(f"- Total sales {money(kpi.total_sales)}, profit {money(kpi.total_profit)} "
             f"(margin {kpi.profit_margin_pct}%) across {int(kpi.orders):,} orders; average order {money(kpi.avg_order_value)}.")
    yearly = monthly.assign(year=monthly.order_month.str[:4]).groupby("year")["sales"].sum()
    if len(yearly) >= 2:
        growth = (yearly.pct_change().dropna() * 100).round(1)
        L.append("- Year-over-year sales growth: " + ", ".join(f"{y}: {g:+.1f}%" for y, g in growth.items()) + ".")

    # 2. Seasonality
    peak = seas.sort_values("avg_sales", ascending=False).head(3).month_num.tolist()
    low = seas.sort_values("avg_sales").head(2).month_num.tolist()
    share = seas.set_index("month_num").loc[[11, 12], "avg_sales"].sum() / seas.avg_sales.sum() * 100
    L.append("\n## 2. Seasonality")
    L.append(f"- Strongest months: {', '.join(MONTHS[m-1] for m in peak)}; weakest: {', '.join(MONTHS[m-1] for m in low)}.")
    L.append(f"- November and December together bring {share:.0f}% of a typical year's sales.")
    rec.append(f"Plan inventory, staffing and marketing around the {MONTHS[peak[0]-1]} peak; "
               f"build stock ahead of {MONTHS[min(peak)-1]}-{MONTHS[max(peak)-1]}.")

    # 3. Category / region
    cat = cat_reg.groupby("category")[["sales", "profit"]].sum()
    cat["margin"] = cat.profit / cat.sales * 100
    reg = cat_reg.groupby("region")[["sales", "profit"]].sum()
    reg["margin"] = reg.profit / reg.sales * 100
    L.append("\n## 3. Where the money is made")
    L.append(f"- Top category by sales: **{cat.sales.idxmax()}** ({money(cat.sales.max())}); most profitable: "
             f"**{cat.profit.idxmax()}** ({money(cat.profit.max())}, {cat.loc[cat.profit.idxmax(), 'margin']:.1f}% margin).")
    L.append(f"- Best region by margin: **{reg.margin.idxmax()}** ({reg.margin.max():.1f}%); "
             f"weakest: **{reg.margin.idxmin()}** ({reg.margin.min():.1f}%).")

    # 4. Loss makers
    losers = sub[sub.profit < 0]
    L.append("\n## 4. Loss-making areas")
    if len(losers):
        names = ", ".join(f"{r.sub_category} ({money(r.profit)})" for r in losers.itertuples())
        L.append(f"- Sub-categories losing money overall: {names}.")
        rec.append(f"Review pricing and supplier cost for {', '.join(losers.sub_category.head(3))}: "
                   "they sell but lose money overall.")
    else:
        L.append("- No sub-category loses money overall.")
    neg_prod = prod[prod.profit < 0]
    L.append(f"- {len(neg_prod)} of {len(prod)} products ({len(neg_prod)/len(prod)*100:.0f}%) have negative total profit.")

    # 5. Discounts
    L.append("\n## 5. Discounts")
    for r in disc.itertuples():
        L.append(f"- {r.discount_band}: {r.lines:,} lines, profit {money(r.profit)}, margin {r.margin_pct}%.")
    bad = disc[disc.margin_pct < 0]
    if len(bad):
        first = bad.iloc[0]
        rec.append(f"Require approval for discounts in the '{first.discount_band}' band: "
                   f"lines in loss-making discount bands lost {money(-bad.profit.sum())} in total.")

    # 6. Forecast
    L.append("\n## 6. Forecast")
    try:
        res = run_forecast(monthly_series(monthly))
        f = res["forecast"]
        L.append("- Backtest MAPE (lower is better): " + ", ".join(f"{m} {v}%" for m, v in res["scores"].items()) + ".")
        L.append(f"- Chosen model: **{res['best_model']}**. Forecast for the next {res['horizon']} months "
                 f"({f.index[0]:%b %Y} to {f.index[-1]:%b %Y}): {money(f.forecast.sum())} in total.")
        prev = monthly_series(monthly).iloc[-12:][:res["horizon"]].sum()
        change = (f.forecast.sum() / prev - 1) * 100
        L.append(f"- Compared with the same {res['horizon']} months a year earlier ({money(prev)}), that is {change:+.1f}%.")
        rec.append("Use the forecast for stock planning, but check it monthly: it only knows the past pattern, "
                   "not promotions or market changes.")
    except ValueError as e:
        L.append(f"- Forecast skipped: {e}")

    L.append("\n## Recommendations")
    L += [f"{i}. {r}" for i, r in enumerate(rec, 1)]
    return "\n".join(L) + "\n"


def main():
    REPORT_DIR.mkdir(exist_ok=True)
    text = build_report()
    (REPORT_DIR / "business_insights.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
