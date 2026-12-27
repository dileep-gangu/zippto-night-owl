import duckdb
c=duckdb.connect('zippto.duckdb',read_only=True)
# Projection: everyone behaves like the control group (pays the fee) in weeks 5-8
print(c.sql("""WITH n AS (SELECT m.city, count(*) n, avg(net_revenue-r.rider_cost_per_order-7) per FROM margin m
 JOIN assign a USING(customer_id) JOIN rider_cost r ON r.hour=hour(ts)
 WHERE a.experiment_group='control' AND band='night' AND ts>=TIMESTAMP '2026-10-26' GROUP BY 1),
 s AS (SELECT city, count(*) FILTER(night_enabled) k FROM stores GROUP BY 1)
 SELECT city, round(n*(SELECT count(*) FROM assign)/(SELECT count(*) FROM assign WHERE experiment_group='control')) proj_orders,
 round(per,2) before_store, round(k*28*2300/per) breakeven_orders,
 round(per - k*28*2300/(n*(SELECT count(*) FROM assign)/(SELECT count(*) FROM assign WHERE experiment_group='control')),2) proj_cm_per_order
 FROM n JOIN s USING(city) ORDER BY proj_cm_per_order DESC""").df().to_string(index=False))
