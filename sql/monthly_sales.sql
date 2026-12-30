-- Monthly totals with month-over-month and year-over-year growth (window functions).
WITH monthly AS (
    SELECT order_month,
           SUM(sales)                AS sales,
           SUM(profit)               AS profit,
           COUNT(DISTINCT order_id)  AS orders
    FROM sales_clean
    {where}
    GROUP BY order_month
)
SELECT order_month, ROUND(sales, 2) AS sales, ROUND(profit, 2) AS profit, orders,
       ROUND(100.0 * (sales - LAG(sales, 1)  OVER w) / LAG(sales, 1)  OVER w, 1) AS mom_pct,
       ROUND(100.0 * (sales - LAG(sales, 12) OVER w) / LAG(sales, 12) OVER w, 1) AS yoy_pct
FROM monthly
WINDOW w AS (ORDER BY order_month)
ORDER BY order_month;
