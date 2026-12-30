-- Build the clean analytics table from the raw load.
-- Steps: drop exact duplicates, remove unusable rows, trim text, add helper columns.
DROP TABLE IF EXISTS sales_clean;

CREATE TABLE sales_clean AS
SELECT
    order_id,
    order_date,
    ship_date,
    ship_mode,
    customer_id,
    TRIM(customer_name)             AS customer_name,
    segment,
    TRIM(region)                    AS region,
    state,
    city,
    product_id,
    category,
    sub_category,
    TRIM(product_name)              AS product_name,
    ROUND(sales, 2)                 AS sales,
    quantity,
    discount,
    ROUND(profit, 2)                AS profit,
    strftime('%Y-%m-01', order_date)           AS order_month,   -- first day of the month
    CAST(strftime('%Y', order_date) AS INTEGER) AS order_year,
    ROUND(profit / sales, 4)        AS margin
FROM (
    -- DISTINCT over every column except row_id removes exact duplicate lines
    SELECT DISTINCT
        order_id, order_date, ship_date, ship_mode, customer_id, customer_name, segment,
        city, state, region, product_id, category, sub_category, product_name,
        sales, quantity, discount, profit
    FROM orders_raw
)
WHERE sales > 0
  AND quantity > 0
  AND order_date IS NOT NULL;

CREATE INDEX idx_sales_month  ON sales_clean (order_month);
CREATE INDEX idx_sales_region ON sales_clean (region, category);
