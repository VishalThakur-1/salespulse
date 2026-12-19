-- How does discounting affect profit? Bucket each line by its discount level.
SELECT CASE WHEN discount = 0    THEN '0%  (no discount)'
            WHEN discount <= 0.2 THEN '1-20%'
            WHEN discount <= 0.4 THEN '21-40%'
            ELSE                      'Over 40%' END AS discount_band,
       COUNT(*)                                   AS lines,
       ROUND(SUM(sales), 0)                       AS sales,
       ROUND(SUM(profit), 0)                      AS profit,
       ROUND(100.0 * SUM(profit) / SUM(sales), 1) AS margin_pct
FROM sales_clean
{where}
GROUP BY discount_band
ORDER BY MIN(discount);
