SELECT category, sub_category,
       ROUND(SUM(sales), 0)                       AS sales,
       ROUND(SUM(profit), 0)                      AS profit,
       ROUND(100.0 * SUM(profit) / SUM(sales), 1) AS margin_pct
FROM sales_clean
{where}
GROUP BY category, sub_category
ORDER BY profit;
