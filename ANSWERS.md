# Twelve answers and the SQL behind them

DuckDB · Zippto v1.1 · IST · INR. Run `build.py` to reproduce the table. Definitions are in `sql/01_clean.sql` and `sql/02_economics.sql`. Unless indicated, the window is 28 Sep to 22 Nov 2026.

| # | Question | Result | SQL |
|---|---|---|---|
| 1 | Delivered orders after cleaning, all 16 weeks | orders = 316981 | <code>SELECT count(*) AS orders FROM delivered;</code> |
| 2 | Net GMV by city since launch, ranked | position = 1, city = Bengaluru, net_gmv_inr = 32123771.74<br>position = 2, city = Mumbai, net_gmv_inr = 29164027.49<br>position = 3, city = Gurugram, net_gmv_inr = 17017372.66<br>position = 4, city = Hyderabad, net_gmv_inr = 16815852.52 | <code>SELECT rank() OVER (ORDER BY sum(net_gmv) DESC) AS position,<br>       city, sum(net_gmv) AS net_gmv_inr<br>FROM launch GROUP BY city ORDER BY position;</code> |
| 3 | Night share of delivered orders (%) | night_pct = 16.8904 | <code>SELECT round(100.0 * countif(band='Night') / count(*), 4) AS night_pct<br>FROM launch;</code> |
| 4 | Average gross order value (INR) | band = Night, aov = 475.08<br>band = Day, aov = 575.3 | <code>SELECT band, round(avg(gmv), 2) AS aov<br>FROM launch GROUP BY band ORDER BY band DESC;</code> |
| 5 | Delivered within promise (%) | band = Night, on_time_pct = 80.3122<br>band = Day, on_time_pct = 66.584 | <code>SELECT band, round(100 * avg(on_time), 4) AS on_time_pct<br>FROM launch GROUP BY band ORDER BY band DESC;</code> |
| 6 | Contribution per delivered order (INR) | band = Night, cm_per_order = -21.52<br>band = Day, cm_per_order = 97.17 | <code>SELECT band, round(sum(cm)/sum(units), 2) AS cm_per_order<br>FROM ledger GROUP BY band ORDER BY band DESC;</code> |
| 7 | Lowest night contribution per order (INR) | city = Hyderabad, cm_per_order = -52.14 | <code>SELECT city, round(sum(cm)/sum(units), 2) AS cm_per_order<br>FROM ledger WHERE band='Night' GROUP BY city<br>ORDER BY sum(cm)/sum(units) LIMIT 1;</code> |
| 8 | Night buyers with at least two night orders (%) | repeaters = 7687, buyers = 8968, repeat_pct = 85.7159 | <code>WITH buyers AS (<br>  SELECT customer_id, count(*) AS n FROM launch<br>  WHERE band='Night' GROUP BY customer_id<br>)<br>SELECT countif(n>=2) AS repeaters, count(*) AS buyers,<br>       round(100.0*countif(n>=2)/count(*),4) AS repeat_pct FROM buyers;</code> |
| 9 | Refunded GMV as a share of gross GMV (%) | band = Night, refund_pct = 2.7188<br>band = Day, refund_pct = 1.8104 | <code>SELECT band, round(100.0*sum(refund)/sum(gmv),4) AS refund_pct<br>FROM launch GROUP BY band ORDER BY band DESC;</code> |
| 10 | Duplicate order rows removed, all statuses | duplicate_rows = 3702 | <code>SELECT count(*) - count(DISTINCT order_id) AS duplicate_rows<br>FROM raw_orders;</code> |
| 11 | Raw rows marked UTC before cleaning | utc_rows = 102224 | <code>SELECT count(*) AS utc_rows FROM raw_orders<br>WHERE ends_with(created_at,'Z');</code> |
| 12 | Night orders per assigned user and relative lift | free_delivery = 0.746706, control = 0.650129, lift_pct = 14.855 | <code>WITH arms AS (<br>  SELECT a.experiment_group, count(o.order_id)::DOUBLE /<br>         count(DISTINCT a.customer_id) AS rate<br>  FROM assignment a LEFT JOIN launch o<br>    ON a.customer_id=o.customer_id AND o.band='Night'<br>  GROUP BY 1<br>), rates AS (<br>  SELECT max(rate) FILTER (experiment_group='free_delivery') AS f,<br>         max(rate) FILTER (experiment_group='control') AS c FROM arms<br>)<br>SELECT round(f,6) AS free_delivery, round(c,6) AS control,<br>       round(100*(f/c-1),4) AS lift_pct FROM rates;</code> |
