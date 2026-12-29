-- One row per customer, using only data before the cutoff (2011-09-10).
-- Invoices starting with 'C' are cancellations.
SELECT
    customer_id,
    DATEDIFF('2011-09-10',
        MAX(CASE WHEN invoice NOT LIKE 'C%' THEN invoice_date END)) AS days_since_last_purchase,
    COUNT(DISTINCT CASE WHEN invoice NOT LIKE 'C%' THEN invoice END) AS total_orders,
    SUM(quantity * price) AS total_spent,  -- cancelled rows are negative, so they are subtracted
    COUNT(DISTINCT CASE WHEN invoice LIKE 'C%' THEN invoice END) AS cancellations
    -- YOUR TURN: add average_order_value (put a comma after cancellations first)
FROM transactions
WHERE invoice_date < '2011-09-10'
GROUP BY customer_id
-- Keep only customers who bought in the 12 months before the cutoff
HAVING MAX(CASE WHEN invoice NOT LIKE 'C%' THEN invoice_date END) >= '2010-09-10';
