-- DuckDB. build.py registers the six raw tables, preserving timestamp text.
-- The POS suffix is UTC. App values already represent India wall time.
CREATE TABLE normalized AS
SELECT o.* EXCLUDE (city, source_system, created_at), s.city,
       strptime(replace(replace(created_at, 'T', ' '), 'Z', ''), '%Y-%m-%d %H:%M:%S')
       + CASE WHEN ends_with(created_at,'Z') THEN INTERVAL 330 MINUTE
              ELSE INTERVAL 0 MINUTE END AS placed
FROM raw_orders o LEFT JOIN stores s USING (store_id);

-- Deduplicate after normalization. The build fails if an ID still has conflicting facts.
CREATE TABLE events AS SELECT DISTINCT * FROM normalized;

CREATE VIEW refunds AS
SELECT regexp_replace(order_id, '-R$', '') AS order_id, -sum(gmv) AS refund
FROM events WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;

CREATE TABLE delivered AS
SELECT e.*, coalesce(r.refund,0) AS refund,
       e.gmv - coalesce(r.refund,0) AS net_gmv,
       e.placed::DATE AS service_date, hour(e.placed) AS hr,
       CASE WHEN hour(e.placed)<4 THEN 'Night' ELSE 'Day' END AS band,
       (delivered_minutes <= promised_minutes)::INT AS on_time,
       1 + ((e.placed::DATE - DATE '2026-08-03') // 7) AS week,
       a.experiment_group AS arm
FROM events e LEFT JOIN refunds r USING(order_id)
LEFT JOIN assignment a USING(customer_id)
WHERE status='DELIVERED' AND NOT is_test;

CREATE VIEW launch AS
SELECT * FROM delivered WHERE placed >= TIMESTAMP '2026-09-28 00:00:00';
