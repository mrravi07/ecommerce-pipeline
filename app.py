"""Read one verified release at a time. No database writes from the dashboard."""
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
pointer = ROOT / "runtime/current.txt"
folder = pointer.parent / pointer.read_text(encoding="utf-8") if pointer.exists() else ROOT / "reports"
st.set_page_config(page_title="Order fulfilment | Warehouse audit", layout="wide")


@st.cache_data
def read(path, modified):
    return pd.read_csv(path)


def report(name):
    path = folder / f"{name}.csv"
    return read(path, path.stat().st_mtime_ns)


def money(value):
    return f"₹{value:,.0f}"


def metrics(items):
    for column, (label, value) in zip(st.columns(len(items)), items):
        column.metric(label, value, border=True)


st.html("""
<style>
.stMainBlockContainer {max-width: 1260px; padding: 3.6rem 2rem 3rem}
.eyebrow {font-size:12px; font-weight:750;letter-spacing:1.8px;color:#3553b3}
.stMain h1 {font-size:2.45rem; letter-spacing:-1.5px; padding:.2rem 0 .4rem}
.stMain h3 {font-size:1.2rem; letter-spacing:-.45px; padding-top:0}
[data-testid=stMetricValue]{font-weight:650;letter-spacing:-.8px}
[data-testid=stMetricLabel] p {color:#465876}
.step {display:flex; align-items:center; gap:13px;padding:11px 0;border-bottom:1px solid #e4e8ef}
.step:last-child {border:none}
.step b {font-size:15px}
.step small {color:#54647e;font-size:13px}
.version {background:#edf1fb;border-radius:8px;padding:9px 12px;color:#3451b2;font-weight:700}
.note {font-size:14px;padding:13px 16px;background:#e6f7f2;border-radius:9px;color:#07594c}
</style>
<div class="eyebrow">COMMERCE &nbsp; / &nbsp; DATA ENGINEERING</div>
""")
st.title("Order fulfilment audit")
st.caption("21 December 2026  ·  Synthetic order snapshot  ·  Simulated status updates  ·  "
           + ("Local release" if folder.parent == pointer.parent else "Published sample"))

orders = report("orders")
late = report("late_orders")
view = st.segmented_control("Report", ["Late updates", "Order value", "Pipeline quality"],
                            default="Late updates", label_visibility="collapsed")
if view == "Pipeline quality":
    batches, checks, rejects = report("batches"), report("checks"), report("rejects")
    metrics([("Messages received", f"{batches.received.sum():,}"),
             ("Unique versions", f"{batches.accepted.sum():,}"),
             ("Duplicates", f"{batches.duplicates.sum():,}"),
             ("Quarantined", f"{len(rejects):,}")])
    st.subheader("Batch ledger")
    st.caption("Accepted versions split into updates to current orders and older versions kept in history.")
    st.dataframe(batches.drop(columns="digest"), hide_index=True, width="stretch")
    a, b = st.columns([2, 3])
    with a:
        st.subheader("SQL reconciliation")
        st.dataframe(checks, hide_index=True, width="stretch")
        st.caption("The publisher also checks every Parquet order against the input CSV with PyArrow.")
    with b:
        st.subheader("Quarantined messages")
        reason = st.selectbox("Reason", ["All reasons", *sorted(rejects.reason.unique())],
                              label_visibility="collapsed")
        if reason != "All reasons":
            rejects = rejects[rejects.reason == reason]
        st.dataframe(rejects.drop(columns="batch"), hide_index=True, width="stretch")
        st.download_button("Download rejects", rejects.to_csv(index=False), "rejects.csv", "text/csv")
elif view == "Order value":
    a, b = st.columns(2)
    city = a.selectbox("City", ["All cities", *sorted(orders.city.unique())])
    category = b.selectbox("Category", ["All categories", *sorted(orders.category.unique())])
    part = orders
    if city != "All cities":
        part = part[part.city == city]
    if category != "All categories":
        part = part[part.category == category]
    metrics([("Orders", f"{len(part):,}"), ("Total order value", money(part.gross_inr.sum())),
             ("Delivered orders", f"{(part.bucket == 'Delivered').sum():,}"),
             ("Delivered value", money(part.delivered_inr.sum()))])
    st.subheader("Which orders count as delivered?")
    st.caption("Scheduled takes priority over status. Open includes placed and shipped orders. Amounts are in INR.")
    rollup = part.groupby("bucket").agg(orders=("order_id", "size"),
                                        order_value=("gross_inr", "sum"),
                                        delivered_value=("delivered_inr", "sum")).reset_index()
    st.dataframe(rollup, hide_index=True, width="stretch", column_config={
        "bucket": "Group", "orders": "Orders",
        "delivered_value": st.column_config.NumberColumn("Delivered value", format="localized"),
        "order_value": st.column_config.ProgressColumn("Order value", min_value=0,
                                                       max_value=int(part.gross_inr.sum()), format="localized")})
    with st.expander("Inspect orders"):
        st.dataframe(part, hide_index=True, width="stretch")
    st.download_button("Download selected orders", part.to_csv(index=False), "orders.csv", "text/csv")
else:
    total = orders.delivered_inr.sum()
    diff = late.difference_inr.sum()
    metrics([("Delivered value", money(total)), ("By arrival order", money(total - diff)),
             ("Understatement", money(diff)), ("Late updates", f"{len(late):,}")])
    st.markdown(f"After deduplication, applying updates in file order would understate delivered value "
                f"by **{diff / total:.1%}**. The warehouse keeps the highest version for each order.")
    left, right = st.columns([1.5, 1], gap="medium")
    with left, st.container(border=True):
        st.subheader("Delivered value by city")
        cities = orders.groupby("city").delivered_inr.sum().sort_values()
        lost = late.groupby("city").difference_inr.sum().reindex(cities.index, fill_value=0)
        fig = go.Figure()
        for series, label, color in [(cities - lost, "By arrival order", "#3657B6"),
                                     (lost, "Missed value", "#F0A151")]:
            fig.add_bar(y=cities.index, x=series, orientation="h", name=label, marker_color=color,
                        hovertemplate="%{y}<br>" + label + "  ₹%{x:,.0f}<extra></extra>")
        fig.update_layout(barmode="stack", bargap=.43, height=365, margin=dict(l=86,r=20,t=38,b=36),
                          font=dict(color="#324664", size=13), plot_bgcolor="#fff",
                          legend=dict(orientation="h", x=0, y=1.16, traceorder="normal"),
                          yaxis=dict(showticklabels=True, tickfont_color="#324664"),
                          xaxis=dict(tickprefix="₹", tickformat="~s", gridcolor="#ECF0F6",
                                     tickfont_color="#324664", rangemode="tozero"))
        st.plotly_chart(fig, theme=None, config={"displayModeBar": False}, width="stretch")
    with right, st.container(border=True):
        st.subheader("Trace a late update")
        key = st.selectbox("Affected order", late.order_id.tolist(),
                           format_func=lambda x: f"Order #{x}   ·   {late.loc[late.order_id == x, 'city'].iloc[0]}",
                           label_visibility="collapsed")
        history = report("history")
        steps = history[history.order_id == key].sort_values("batch")
        value = orders.loc[orders.order_id == key, "delivered_inr"].iloc[0]
        timeline = ""
        for row in steps.itertuples():
            note = "Kept in history" if row.version < steps.version.max() and row.Index == steps.index[-1] else escape(row.batch)
            timeline += (f'<div class="step"><span class="version">v{row.version}</span>'
                         f'<div><b>{escape(row.status)}</b><br><small>{note}</small></div></div>')
        st.html(timeline)
        st.html(f'<div class="note"><b>{money(value)} stays delivered.</b><br>'
                'The shipping update arrived last, but its version is older.</div>')
    st.download_button("Download late orders", late.to_csv(index=False), "late_orders.csv", "text/csv")
