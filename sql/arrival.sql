-- Counterfactual for the four numbered sample files, one version per order
-- in each file. How much would last-batch-wins understate delivered value?
WITH last_arrival AS (
    SELECT order_id, version, status, batch FROM events
    QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY batch DESC, version DESC) = 1
)
SELECT f.order_id, f.city, f.version AS current_version, f.status AS current_status,
       a.version AS late_version, a.status AS late_status, a.batch,
       f.delivered_inr - CASE WHEN NOT f.scheduled AND a.status = 'Delivered'
                             THEN f.gross_inr ELSE 0 END AS difference_inr
FROM fact_orders f JOIN last_arrival a USING (order_id)
WHERE f.version > a.version
ORDER BY f.order_id;
