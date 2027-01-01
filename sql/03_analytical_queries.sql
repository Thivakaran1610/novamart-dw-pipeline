
USE novamart_dw;

-- QUERY 1: MONTHLY REVENUE GROWTH

WITH monthly_revenue AS (
    SELECT
        dd.calendar_year,
        dd.month_number,
        dd.month_name,
        SUM(fs.total_revenue) AS revenue
    FROM Fact_Sales fs
    JOIN Dim_Date dd
        ON fs.date_key = dd.date_key
    GROUP BY
        dd.calendar_year,
        dd.month_number,
        dd.month_name
),
revenue_with_previous AS (
    SELECT
        calendar_year,
        month_number,
        month_name,
        revenue,
        LAG(revenue) OVER (
            ORDER BY calendar_year, month_number
        ) AS previous_month_revenue
    FROM monthly_revenue
)
SELECT
    calendar_year,
    month_name,
    ROUND(revenue, 2) AS monthly_revenue,
    ROUND(previous_month_revenue, 2) AS previous_month_revenue,
    ROUND(
        (revenue - previous_month_revenue)
        / NULLIF(previous_month_revenue, 0) * 100,
        2
    ) AS revenue_growth_percentage
FROM revenue_with_previous
ORDER BY calendar_year, month_number;

-- QUERY 2: TOP 3 BEST-SELLING PRODUCTS PER CATEGORY

WITH product_sales AS (
    SELECT
        ds.region,
        dp.category_name,
        dp.product_name,
        SUM(fs.quantity_sold) AS total_units_sold,
        SUM(fs.total_revenue) AS total_revenue
    FROM Fact_Sales fs
    JOIN Dim_Product dp
        ON fs.product_sk = dp.product_sk
    JOIN Dim_Store ds
        ON fs.store_sk = ds.store_sk
    GROUP BY
        ds.region,
        dp.category_name,
        dp.product_name
),
ranked_products AS (
    SELECT
        region,
        category_name,
        product_name,
        total_units_sold,
        total_revenue,
        DENSE_RANK() OVER (
            PARTITION BY region, category_name
            ORDER BY total_units_sold DESC
        ) AS product_rank
    FROM product_sales
)
SELECT
    region,
    category_name,
    product_name,
    total_units_sold,
    ROUND(total_revenue, 2) AS total_revenue,
    product_rank
FROM ranked_products
WHERE product_rank <= 3
ORDER BY
    region,
    category_name,
    product_rank,
    product_name;

-- QUERY 3: CUSTOMER SPENDING TIERS

WITH customer_spending AS (
    SELECT
        dc.customer_sk,
        dc.customer_id,
        dc.full_name,
        COALESCE(SUM(fs.total_revenue), 0) AS total_spending
    FROM Dim_Customer dc
    LEFT JOIN Fact_Sales fs
        ON dc.customer_sk = fs.customer_sk
    WHERE dc.is_current = 1
    GROUP BY
        dc.customer_sk,
        dc.customer_id,
        dc.full_name
),
customer_tiers AS (
    SELECT
        customer_sk,
        customer_id,
        full_name,
        total_spending,
        CASE
            WHEN total_spending >= 50000 THEN 'Gold'
            WHEN total_spending >= 20000 THEN 'Silver'
            ELSE 'Bronze'
        END AS spending_tier
    FROM customer_spending
)
SELECT
    spending_tier,
    COUNT(*) AS customer_count,
    ROUND(SUM(total_spending), 2) AS total_tier_spending,
    ROUND(AVG(total_spending), 2) AS average_customer_spending,
    SUM(CASE WHEN total_spending > 0 THEN 1 ELSE 0 END)
        AS active_customer_count
FROM customer_tiers
GROUP BY spending_tier
ORDER BY
    CASE spending_tier
        WHEN 'Gold' THEN 1
        WHEN 'Silver' THEN 2
        WHEN 'Bronze' THEN 3
    END;

-- QUERY 4: WEEKEND VS WEEKDAY SALES COMPARISON

SELECT
    CASE
        WHEN dd.is_weekend = 1 THEN 'Weekend'
        ELSE 'Weekday'
    END AS day_type,

    COUNT(DISTINCT fs.order_id) AS total_orders,

    SUM(fs.quantity_sold) AS total_units_sold,

    ROUND(SUM(fs.total_revenue), 2) AS total_revenue,

    ROUND(
        SUM(fs.total_revenue)
        / NULLIF(COUNT(DISTINCT fs.order_id), 0),
        2
    ) AS average_order_value

FROM Fact_Sales fs
JOIN Dim_Date dd
    ON fs.date_key = dd.date_key

GROUP BY dd.is_weekend

ORDER BY dd.is_weekend;