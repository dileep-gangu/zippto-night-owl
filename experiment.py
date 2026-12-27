import duckdb, numpy as np, pandas as pd
from scipy import stats
c=duckdb.connect('zippto.duckdb',read_only=True)
u=c.sql("""
WITH o AS (SELECT customer_id,
 count(*) FILTER(since_launch AND band='night') n_night,
 count(*) FILTER(since_launch AND band='day') n_day,
 avg(gmv) FILTER(since_launch AND band='night') aov_night,
 coalesce(sum(net_revenue-rc.rider_cost_per_order-7) FILTER(since_launch AND band='night'),0) cm_night,
 coalesce(sum(net_revenue-rc.rider_cost_per_order-7) FILTER(since_launch),0) cm_all,
 count(*) FILTER(NOT since_launch) pre_orders, avg(gmv) FILTER(NOT since_launch) pre_aov
 FROM margin m JOIN rider_cost rc ON rc.hour=hour(m.ts) GROUP BY 1)
SELECT a.experiment_group g, cu.city, cu.signup_date, o.* EXCLUDE(customer_id),
 FROM assign a JOIN 'data/customers.csv' cu USING(customer_id) LEFT JOIN o USING(customer_id)""").df()
for k in ['n_night','n_day','cm_night','cm_all','pre_orders']: u[k]=u[k].fillna(0)
u['converted']=(u.n_night>0).astype(float)
u['signup_days']=(pd.Timestamp('2026-09-28')-pd.to_datetime(u.signup_date)).dt.days
f,ct=u[u.g=='free_delivery'],u[u.g=='control']
def row(name,col):
    a,b=f[col].dropna(),ct[col].dropna(); d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    print(f"{name}: free {a.mean():.4f} control {b.mean():.4f} diff {d:.4f} CI [{d-1.96*se:.4f},{d+1.96*se:.4f}] p {stats.ttest_ind(a,b,equal_var=False).pvalue:.3g}")
print('SRM p',stats.chisquare([len(f),len(ct)]).pvalue,len(f),len(ct))
print('city p',stats.chi2_contingency(pd.crosstab(u.g,u.city))[1])
for n,k in [('pre_orders','pre_orders'),('pre_aov','pre_aov'),('signup_days','signup_days')]: row('BAL '+n,k)
for n,k in [('conversion','converted'),('night_freq','n_night'),('night_aov','aov_night'),('day_freq','n_day'),('night_cm_user','cm_night'),('all_cm_user','cm_all')]: row(n,k)
m=c.sql("""SELECT experiment_group g, count(*) orders, avg(cm+CASE WHEN since_launch AND band='night' THEN (SELECT total FROM night_cost)/29343 ELSE 0 END) before_store, avg(cm) after_store
 FROM margin JOIN assign USING(customer_id) WHERE since_launch AND band='night' GROUP BY 1""").df();print(m)
w=c.sql("""SELECT experiment_group g, date_diff('day',DATE '2026-09-28',ts::DATE)//7+1 wk, customer_id, count(*) n FROM orders JOIN assign USING(customer_id)
 WHERE since_launch AND band='night' GROUP BY ALL""").df()
W=[]
for k in range(1,9):
    s={}
    for g,N in [('free_delivery',len(f)),('control',len(ct))]:
        x=w[(w.g==g)&(w.wk==k)].n.values; mean=x.sum()/N; var=(x**2).sum()/N-mean**2; s[g]=(mean,var/N)
    (a,va),(b,vb)=s['free_delivery'],s['control']; r=a/b; se=r*np.sqrt(va/a**2+vb/b**2)
    W.append((k,a,b,100*(r-1),100*(r-1.96*se-1),100*(r+1.96*se-1)))
W=pd.DataFrame(W,columns=['week','free','control','lift_pct','ci_lo','ci_hi']);print(W.round(4).to_string(index=False));W.to_csv('weekly_lift.csv',index=False)
print('slope',stats.linregress(W.week,W.lift_pct))
