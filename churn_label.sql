-- One row per customer: past behaviour + whether they churned.
-- churned = 1: no purchase from 2011-09-10 to the end of the data (2011-12-09)
-- churned = 0: bought again in that period

WITH features AS (
    -- What we know BEFORE the cutoff (features.sql plus buying rhythm)
    SELECT
        customer_id,
        DATEDIFF('2011-09-10',
            MAX(CASE WHEN invoice NOT LIKE 'C%' THEN invoice_date END)) AS days_since_last_purchase,
        COUNT(DISTINCT CASE WHEN invoice NOT LIKE 'C%' THEN invoice END) AS total_orders,
        SUM(quantity * price) AS total_spent,  -- cancelled rows are negative, so they are subtracted
        COUNT(DISTINCT CASE WHEN invoice LIKE 'C%' THEN invoice END) AS cancellations,

        -- Buying rhythm
        DATEDIFF('2011-09-10',
            MIN(CASE WHEN invoice NOT LIKE 'C%' THEN invoice_date END)) AS days_since_first_purchase,
        -- Average days between purchase days. NULL if they bought on only one day.
        CAST(DATEDIFF(
                MAX(CASE WHEN invoice NOT LIKE 'C%' THEN invoice_date END),
                MIN(CASE WHEN invoice NOT LIKE 'C%' THEN invoice_date END))
            / NULLIF(COUNT(DISTINCT CASE WHEN invoice NOT LIKE 'C%' THEN DATE(invoice_date) END) - 1, 0)
            AS DOUBLE) AS avg_gap_days,
        -- Orders in the same 3 months one year earlier
        COUNT(DISTINCT CASE WHEN invoice NOT LIKE 'C%'
            AND invoice_date >= '2010-09-10' AND invoice_date < '2010-12-10'
            THEN invoice END) AS orders_same_season_last_year
    FROM transactions
    WHERE invoice_date < '2011-09-10'
    GROUP BY customer_id
    HAVING MAX(CASE WHEN invoice NOT LIKE 'C%' THEN invoice_date END) >= '2010-09-10'
),
came_back AS (
    -- Who bought AFTER the cutoff (cancellations do not count)
    SELECT DISTINCT customer_id
    FROM transactions
    WHERE invoice_date >= '2011-09-10'
      AND invoice NOT LIKE 'C%'
)
SELECT
    f.*,
    -- NULL means the LEFT JOIN found no purchase after the cutoff
    CASE WHEN b.customer_id IS NULL THEN 1 ELSE 0 END AS churned
FROM features f
LEFT JOIN came_back b ON f.customer_id = b.customer_id;
