-- Q01 | Delivered orders after cleaning, all 16 weeks
SELECT count(*) AS orders FROM delivered;

-- Q02 | Net GMV by city since launch, ranked
SELECT rank() OVER (ORDER BY sum(net_gmv) DESC) AS position,
       city, sum(net_gmv) AS net_gmv_inr
FROM launch GROUP BY city ORDER BY position;

-- Q03 | Night share of delivered orders (%)
SELECT round(100.0 * countif(band='Night') / count(*), 4) AS night_pct
FROM launch;

-- Q04 | Average gross order value (INR)
SELECT band, round(avg(gmv), 2) AS aov
FROM launch GROUP BY band ORDER BY band DESC;

-- Q05 | Delivered within promise (%)
SELECT band, round(100 * avg(on_time), 4) AS on_time_pct
FROM launch GROUP BY band ORDER BY band DESC;

-- Q06 | Contribution per delivered order (INR)
SELECT band, round(sum(cm)/sum(units), 2) AS cm_per_order
FROM ledger GROUP BY band ORDER BY band DESC;

-- Q07 | Lowest night contribution per order (INR)
SELECT city, round(sum(cm)/sum(units), 2) AS cm_per_order
FROM ledger WHERE band='Night' GROUP BY city
ORDER BY sum(cm)/sum(units) LIMIT 1;

-- Q08 | Night buyers with at least two night orders (%)
WITH buyers AS (
  SELECT customer_id, count(*) AS n FROM launch
  WHERE band='Night' GROUP BY customer_id
)
SELECT countif(n>=2) AS repeaters, count(*) AS buyers,
       round(100.0*countif(n>=2)/count(*),4) AS repeat_pct FROM buyers;

-- Q09 | Refunded GMV as a share of gross GMV (%)
SELECT band, round(100.0*sum(refund)/sum(gmv),4) AS refund_pct
FROM launch GROUP BY band ORDER BY band DESC;

-- Q10 | Duplicate order rows removed, all statuses
SELECT count(*) - count(DISTINCT order_id) AS duplicate_rows
FROM raw_orders;

-- Q11 | Raw rows marked UTC before cleaning
SELECT count(*) AS utc_rows FROM raw_orders
WHERE ends_with(created_at,'Z');

-- Q12 | Night orders per assigned user and relative lift
WITH arms AS (
  SELECT a.experiment_group, count(o.order_id)::DOUBLE /
         count(DISTINCT a.customer_id) AS rate
  FROM assignment a LEFT JOIN launch o
    ON a.customer_id=o.customer_id AND o.band='Night'
  GROUP BY 1
), rates AS (
  SELECT max(rate) FILTER (experiment_group='free_delivery') AS f,
         max(rate) FILTER (experiment_group='control') AS c FROM arms
)
SELECT round(f,6) AS free_delivery, round(c,6) AS control,
       round(100*(f/c-1),4) AS lift_pct FROM rates;
