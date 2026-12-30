-- Average sales per calendar month across years (seasonal pattern).
SELECT CAST(strftime('%m', order_month) AS INTEGER) AS month_num,
       ROUND(AVG(monthly_sales), 0)                 AS avg_sales
FROM (
    SELECT order_month, SUM(sales) AS monthly_sales
    FROM sales_clean
    {where}
    GROUP BY order_month
)
GROUP BY month_num
ORDER BY month_num;
