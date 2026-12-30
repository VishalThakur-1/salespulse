-- Every product ranked by sales (RANK window function). Slice top / bottom in Python.
SELECT RANK() OVER (ORDER BY SUM(sales) DESC) AS sales_rank,
       product_id, product_name, category, sub_category,
       ROUND(SUM(sales), 0)   AS sales,
       ROUND(SUM(profit), 0)  AS profit,
       SUM(quantity)          AS units
FROM sales_clean
{where}
GROUP BY product_id, product_name, category, sub_category
ORDER BY sales_rank;
