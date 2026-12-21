CREATE TABLE IF NOT EXISTS source_snapshot (
    digest VARCHAR PRIMARY KEY,
    cutoff DATE NOT NULL
);

-- One product per order in this extract. Price is in whole rupees.
CREATE TABLE IF NOT EXISTS order_details (
    order_id BIGINT PRIMARY KEY CHECK (order_id > 0),
    customer_id BIGINT NOT NULL CHECK (customer_id > 0),
    product VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    city VARCHAR NOT NULL,
    order_date DATE NOT NULL,
    scheduled BOOLEAN NOT NULL,
    source_status VARCHAR NOT NULL CHECK (source_status IN ('Placed','Shipped','Delivered','Cancelled')),
    price BIGINT NOT NULL CHECK (price > 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0)
);

CREATE TABLE IF NOT EXISTS batches (
    batch VARCHAR PRIMARY KEY,
    digest VARCHAR NOT NULL,
    received INTEGER NOT NULL,
    accepted INTEGER NOT NULL,
    duplicates INTEGER NOT NULL,
    rejected INTEGER NOT NULL,
    stale INTEGER NOT NULL,
    changed INTEGER NOT NULL,
    CHECK (received = accepted + duplicates + rejected),
    CHECK (accepted = changed + stale)
);

CREATE TABLE IF NOT EXISTS rejects (
    batch VARCHAR, record_no INTEGER, raw_id VARCHAR, raw_version VARCHAR,
    raw_status VARCHAR, reason VARCHAR NOT NULL,
    PRIMARY KEY (batch, record_no)
);

CREATE TABLE IF NOT EXISTS events (
    order_id BIGINT REFERENCES order_details(order_id),
    version BIGINT CHECK (version > 0),
    status VARCHAR NOT NULL CHECK (status IN ('Placed','Shipped','Delivered','Cancelled')),
    batch VARCHAR NOT NULL,
    PRIMARY KEY (order_id, version)
);

CREATE TABLE IF NOT EXISTS current_status (
    order_id BIGINT PRIMARY KEY,
    version BIGINT NOT NULL,
    status VARCHAR NOT NULL
);

CREATE OR REPLACE VIEW fact_orders AS
WITH classified AS (
    SELECT d.*, s.version, s.status, d.price * d.quantity AS gross_inr,
           CASE WHEN scheduled THEN 'Scheduled'
                WHEN s.status IN ('Placed','Shipped') THEN 'Open'
                ELSE s.status END AS bucket
    FROM order_details d JOIN current_status s USING (order_id)
)
SELECT *, CASE WHEN bucket = 'Delivered' THEN gross_inr ELSE 0 END AS delivered_inr
FROM classified;

CREATE OR REPLACE VIEW daily_city AS
SELECT order_date, city, count(*) AS orders, sum(gross_inr) AS gross_inr,
       count(*) FILTER (WHERE bucket = 'Delivered') AS delivered_orders,
       sum(delivered_inr) AS delivered_inr
FROM fact_orders GROUP BY order_date, city;
