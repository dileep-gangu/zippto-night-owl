-- Step 1: typed rows, IST timestamps, one city spelling, refund ids linked to parent
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true,
  types={'created_at':'VARCHAR'});

CREATE OR REPLACE TABLE std AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  -- legacy_pos stamps UTC (trailing Z): add 5h30m. app is already IST.
  CASE WHEN created_at LIKE '%Z'
       THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
       ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ts,
  status, gmv, discount, delivery_fee, promised_minutes, delivered_minutes, is_test
FROM raw;

-- Step 2: drop duplicates first (same order and status after standardising), then test orders
CREATE OR REPLACE TABLE nodup AS
SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY ts) = 1;
CREATE OR REPLACE TABLE dedup AS SELECT * FROM nodup WHERE NOT is_test;

-- Step 3: one row per delivered order, refunds attached
CREATE OR REPLACE TABLE orders AS
WITH r AS (SELECT order_id, -sum(gmv) AS refund FROM dedup WHERE status='REFUNDED' GROUP BY 1)
SELECT d.*, coalesce(r.refund,0) AS refund,
  CASE WHEN hour(d.ts) < 4 THEN 'night' ELSE 'day' END AS band,
  d.ts >= TIMESTAMP '2026-09-28' AS since_launch
FROM dedup d LEFT JOIN r USING (order_id)
WHERE d.status='DELIVERED';

-- Step 4: contribution margin. Night store cost covers EVERY night-enabled store-night since launch.
CREATE OR REPLACE TABLE stores AS SELECT * FROM 'data/stores.csv';
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM 'data/cost_rider_by_hour.csv';
CREATE OR REPLACE TABLE assign AS SELECT * FROM 'data/experiment_assignment.csv';
CREATE OR REPLACE TABLE night_cost AS
SELECT (SELECT count(*) FROM stores WHERE night_enabled)
     * (SELECT date_diff('day', DATE '2026-09-28', max(ts)::DATE) + 1 FROM orders) * 2300.0 AS total;

CREATE OR REPLACE TABLE margin AS
SELECT o.*, 0.22*(gmv-discount) + delivery_fee AS net_revenue,
  0.22*(gmv-discount) + delivery_fee - c.rider_cost_per_order - 7
  - CASE WHEN band='night' AND since_launch THEN (SELECT total FROM night_cost)
         / count(*) FILTER (WHERE band='night' AND since_launch) OVER () ELSE 0 END AS cm
FROM orders o JOIN rider_cost c ON c.hour = hour(o.ts);
