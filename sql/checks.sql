-- Run only at the final snapshot boundary. Earlier deliveries are incomplete.
WITH latest AS (
    SELECT order_id, version, status FROM events
    QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY version DESC) = 1
), expected AS (
    SELECT order_date, city, count(*) AS orders, sum(price * quantity) AS gross_inr,
           count(*) FILTER (WHERE NOT scheduled AND source_status = 'Delivered') AS delivered_orders,
           sum(CASE WHEN NOT scheduled AND source_status = 'Delivered'
                    THEN price * quantity ELSE 0 END) AS delivered_inr
    FROM order_details GROUP BY order_date, city
), ledger AS (
    SELECT batch, count(*) AS n FROM events GROUP BY batch
), rejected AS (
    SELECT batch, count(*) AS n FROM rejects GROUP BY batch
)
SELECT 'Latest version' AS check_name, count(*) AS mismatches
FROM latest l FULL JOIN current_status c USING (order_id)
WHERE l.version IS DISTINCT FROM c.version OR l.status IS DISTINCT FROM c.status
UNION ALL
SELECT 'Snapshot status', count(*) FROM order_details d FULL JOIN current_status c USING (order_id)
WHERE d.source_status IS DISTINCT FROM c.status
UNION ALL
SELECT 'Delivered value', count(*) FROM fact_orders
WHERE delivered_inr <> CASE WHEN NOT scheduled AND source_status = 'Delivered'
                            THEN price * quantity ELSE 0 END
UNION ALL
SELECT 'Daily city totals', count(*) FROM expected e FULL JOIN daily_city m USING (order_date, city)
WHERE (e.orders, e.gross_inr, e.delivered_orders, e.delivered_inr)
   IS DISTINCT FROM (m.orders, m.gross_inr, m.delivered_orders, m.delivered_inr)
UNION ALL
SELECT 'Batch accounting', count(*) FROM batches b
FULL JOIN ledger l USING (batch) FULL JOIN rejected r USING (batch)
WHERE b.batch IS NULL OR b.accepted <> coalesce(l.n, 0) OR b.rejected <> coalesce(r.n, 0)
   OR b.received <> b.accepted + b.duplicates + b.rejected
ORDER BY check_name;
