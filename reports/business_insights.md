# SalesPulse: Business Insights

*Data source: **Superstore CSV (Sample - Superstore.csv)**. Every number below is computed by `src/insights.py` from this data.*

## 1. Headline numbers
- Total sales $2,296,919, profit $286,409 (margin 12.5%) across 5,009 orders; average order $459.
- Year-over-year sales growth: 2015: -2.8%, 2016: +29.5%, 2017: +20.4%.

## 2. Seasonality
- Strongest months: Nov, Dec, Sep; weakest: Feb, Jan.
- November and December together bring 30% of a typical year's sales.

## 3. Where the money is made
- Top category by sales: **Technology** ($836,154); most profitable: **Technology** ($145,456, 17.4% margin).
- Best region by margin: **West** (14.9%); weakest: **Central** (7.9%).

## 4. Loss-making areas
- Sub-categories losing money overall: Tables (-$17,726), Bookcases (-$3,473), Supplies (-$1,189).
- 302 of 1894 products (16%) have negative total profit.

## 5. Discounts
- 0%  (no discount): 4,798 lines, profit $320,987, margin 29.5%.
- 1-20%: 3,803 lines, profit $100,786, margin 11.9%.
- 21-40%: 459 lines, profit -$35,806, margin -15.3%.
- Over 40%: 933 lines, profit -$99,559, margin -77.4%.

## 6. Forecast
- Backtest MAPE (lower is better): ets 22.8%, seasonal_naive 23.7%, naive 74.7%.
- Chosen model: **ets**. Forecast for the next 6 months (Jan 2018 to Jun 2018): $296,681 in total.
- Compared with the same 6 months a year earlier ($256,909), that is +15.5%.

## Recommendations
1. Plan inventory, staffing and marketing around the Nov peak; build stock ahead of Sep-Dec.
2. Review pricing and supplier cost for Tables, Bookcases, Supplies: they sell but lose money overall.
3. Require approval for discounts in the '21-40%' band: lines in loss-making discount bands lost $135,365 in total.
4. Use the forecast for stock planning, but check it monthly: it only knows the past pattern, not promotions or market changes.
