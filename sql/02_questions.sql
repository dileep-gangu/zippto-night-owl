-- Q1
SELECT count(*) AS delivered_orders FROM orders;
-- Q2
SELECT city, round(sum(gmv-refund),2) AS net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3
SELECT round(100.0*avg((band='night')::INT),2) AS night_share_pct FROM orders WHERE since_launch;
-- Q4
SELECT band, round(avg(gmv),2) AS aov FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q5
SELECT band, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) AS on_time_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q6
SELECT band, round(avg(cm),2) AS cm_per_order FROM margin WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q7 (each city carries its own store-night cost, including empty nights)
WITH n AS (SELECT date_diff('day', DATE '2026-09-28', max(ts)::DATE)+1 AS nights FROM orders),
s AS (SELECT city, count(*) FILTER (WHERE night_enabled) AS k FROM stores GROUP BY 1),
o AS (SELECT o.city, count(*) AS orders, sum(0.22*(gmv-discount)+delivery_fee-c.rider_cost_per_order-7) AS before_store
      FROM orders o JOIN rider_cost c ON c.hour=hour(o.ts) WHERE since_launch AND band='night' GROUP BY 1)
SELECT city, orders, round((before_store - k*nights*2300.0)/orders,2) AS night_cm_per_order
FROM o JOIN s USING(city), n ORDER BY 3;
-- Q8
SELECT count(*) AS night_customers, round(100.0*avg((n>=2)::INT),2) AS repeat_pct FROM
(SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND band='night' GROUP BY 1);
-- Q9
SELECT band, round(100*sum(refund)/sum(gmv),3) AS refund_rate_pct FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q10
SELECT (SELECT count(*) FROM std) - (SELECT count(*) FROM nodup) AS duplicates_removed;
-- Q11
SELECT count(*) AS utc_rows FROM raw WHERE created_at LIKE '%Z';
-- Q12
WITH u AS (SELECT a.customer_id, a.experiment_group AS g, count(o.order_id) AS n FROM assign a
  LEFT JOIN orders o ON o.customer_id=a.customer_id AND o.since_launch AND o.band='night' GROUP BY 1,2),
x AS (SELECT g, count(*) AS users, sum(n) AS orders, avg(n) AS per_user FROM u GROUP BY 1)
SELECT g, users, orders, round(per_user,4) AS per_user,
  round(100*(per_user/max(per_user) FILTER (WHERE g='control') OVER () - 1),2) AS lift_pct FROM x ORDER BY g;
