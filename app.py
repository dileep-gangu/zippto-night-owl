import pandas as pd, streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    d = pd.read_parquet("dash.parquet")
    d["band"] = pd.cut(d.hour, [-1, 3, 9, 15, 19, 23], labels=["00-04 night", "04-10", "10-16", "16-20", "20-24"]).astype(str)
    d["week"] = pd.to_datetime(d.week).dt.strftime("%Y-%m-%d")
    return d

d = load()
st.title("Zippto Night Owl: do late-night orders make money?")
for col, label in [("city", "City"), ("band", "Hour band"), ("week", "Week starting"), ("grp", "Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()), help="Empty means all")
    if pick:
        d = d[d[col].isin(pick)]
if st.sidebar.checkbox("Since night launch only (28 Sep)", value=True):
    d = d[d.week >= "2026-09-28"]
if d.empty:
    st.warning("No orders match these filters.")
    st.stop()

repeat = (d.customer_id.value_counts() >= 2).mean()
k = st.columns(3) + st.columns(3)
k[0].metric("Orders", f"{len(d):,}")
k[1].metric("GMV (INR)", f"{d.gmv.sum()/1e7:.2f} cr")
k[2].metric("AOV (INR)", f"{d.gmv.mean():.0f}")
k[3].metric("Margin / order (INR)", f"{d.cm.mean():.2f}")
k[4].metric("Repeat rate", f"{repeat:.1%}")
k[5].metric("On-time", f"{d.ontime.mean():.1%}")

def summary(by):
    g = d.groupby(by)
    t = pd.DataFrame({"orders": g.size(), "gmv": g.gmv.sum(), "aov": g.gmv.mean(),
                      "margin_per_order": g.cm.mean(), "on_time_pct": g.ontime.mean() * 100})
    n = d.groupby([by, "customer_id"]).size()
    t["repeat_pct"] = (n >= 2).groupby(level=0).mean() * 100
    return t.round(2)

left, right = st.columns(2)
left.subheader("Orders by week")
left.line_chart(d.groupby(["week", "grp"]).size().unstack())
right.subheader("Margin per order by hour (INR)")
right.bar_chart(d.groupby("hour").cm.mean())

st.subheader("Drill down")
level = st.radio("Group by", ["city", "store_id", "band", "hour", "week", "grp"], horizontal=True)
st.dataframe(summary(level))
st.caption("Margin = 22% of (GMV - discount) + delivery fee - rider - packaging - night store cost. "
           "Store cost is spread over each city-week's night orders. Refunds are not deducted.")
