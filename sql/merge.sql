-- Input: one row per new, validated (order_id, version) in incoming.
INSERT INTO events SELECT order_id, version, status, batch FROM incoming;

CREATE OR REPLACE TEMP TABLE winners AS
SELECT i.* FROM incoming i LEFT JOIN current_status c USING (order_id)
WHERE c.version IS NULL OR i.version > c.version
QUALIFY row_number() OVER (PARTITION BY i.order_id ORDER BY i.version DESC) = 1;

MERGE INTO current_status AS c
USING winners AS w ON c.order_id = w.order_id
WHEN MATCHED THEN UPDATE SET version = w.version, status = w.status
WHEN NOT MATCHED THEN INSERT VALUES (w.order_id, w.version, w.status);
