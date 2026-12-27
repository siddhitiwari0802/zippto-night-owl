-- Full assignment spine. One observation per person, even with zero orders.
CREATE TABLE users AS
WITH by_user AS (
  SELECT customer_id,
    countif(week<9) AS pre, sum(gmv) FILTER(week<9) AS pre_gmv,
    countif(week>=9 AND band='Day') AS daytime,
    countif(week>=9 AND band='Night') AS nights,
    sum(gmv) FILTER(band='Night') AS basket,
    sum(cm) FILTER(band='Night') AS margin,
    sum(variable_cm) FILTER(band='Night') AS variable,
    sum(variable_cm) FILTER(week>=9) AS all_variable
  FROM economics GROUP BY 1
)
SELECT a.customer_id, a.experiment_group AS arm, c.city,
       DATE '2026-09-28' - c.signup_date AS tenure,
       coalesce(pre,0) AS pre,coalesce(pre_gmv,0) AS pre_gmv,
       coalesce(daytime,0) AS daytime,coalesce(nights,0) AS nights,
       coalesce(basket,0) AS basket,coalesce(margin,0) AS margin,
       coalesce(variable,0) AS variable,coalesce(all_variable,0) AS all_variable
FROM assignment a JOIN customers c USING(customer_id)
LEFT JOIN by_user b USING(customer_id);

CREATE VIEW weekly_users AS
SELECT a.customer_id,a.experiment_group AS arm,w.week,count(e.order_id) AS orders
FROM assignment a CROSS JOIN range(9,17) w(week)
LEFT JOIN economics e ON a.customer_id=e.customer_id AND w.week=e.week AND e.band='Night'
GROUP BY 1,2,3;
