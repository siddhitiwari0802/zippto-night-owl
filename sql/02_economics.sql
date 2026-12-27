-- The last observation date comes from deliveries, never the later refund postings.
CREATE TABLE store_nights AS
WITH calendar AS (
    SELECT d::DATE AS service_date FROM generate_series(
        DATE '2026-09-28', (SELECT max(service_date) FROM launch), INTERVAL 1 DAY
    ) cal(d)
), volumes AS (
    SELECT store_id, service_date, count(*) AS orders
    FROM launch WHERE band='Night' GROUP BY 1,2
)
SELECT s.city,s.store_id,c.service_date, coalesce(v.orders,0) AS orders,
       k.night_store_cost_per_store_per_night_inr AS cost
FROM stores s CROSS JOIN calendar c CROSS JOIN costs k
LEFT JOIN volumes v ON v.store_id=s.store_id AND v.service_date=c.service_date
WHERE s.night_enabled;

CREATE TABLE economics AS
WITH priced AS (
    SELECT d.*, k.gross_margin_on_goods * (gmv-discount) AS goods,
           h.rider_cost_per_order AS rider, k.packaging_cost_per_order AS pack,
           coalesce(n.cost/nullif(n.orders,0),0) AS store_cost
    FROM delivered d CROSS JOIN costs k
    JOIN hourly h ON d.hr=h.hour
    LEFT JOIN store_nights n ON d.band='Night' AND n.store_id=d.store_id
                            AND n.service_date=d.service_date
)
SELECT *, goods+delivery_fee AS revenue, goods+delivery_fee-rider-pack AS variable_cm,
       goods+delivery_fee-rider-pack-store_cost AS cm
FROM priced;

-- A zero-order night has no order to carry its cost. Book it as one expense
-- with zero volume. The question-level and city totals always include it.
CREATE VIEW ledger AS
SELECT city,band,1 AS units,cm FROM economics WHERE week>=9
UNION ALL
SELECT city,'Night',0,-cost FROM store_nights WHERE orders=0;
