"""Read one verified release at a time. No database writes from the dashboard."""
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
pointer = ROOT / "runtime/current.txt"
folder = pointer.parent / pointer.read_text(encoding="utf-8").strip() if pointer.exists() else ROOT / "reports"

st.set_page_config(
    page_title="Order Fulfilment Audit | Ecommerce Warehouse",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Vibrant jewel-tone palette
INDIGO = "#4F46E5"
BLUE = "#2563EB"
SKY = "#0EA5E9"
CYAN = "#06B6D4"
VIOLET = "#8B5CF6"
PURPLE = "#A855F7"
PINK = "#EC4899"
ORANGE = "#F97316"
AMBER = "#F59E0B"
EMERALD = "#10B981"
TEAL = "#14B8A6"
ROSE = "#F43F5E"

CATEGORY_PALETTE = [INDIGO, PINK, ORANGE, EMERALD, CYAN, VIOLET, BLUE, ROSE]
BUCKET_COLORS = {
    "Delivered": EMERALD,
    "Open": SKY,
    "Scheduled": VIOLET,
    "Cancelled": ROSE,
}


@st.cache_data
def read(path: Path, modified: int) -> pd.DataFrame:
    return pd.read_csv(path)


def report(name: str) -> pd.DataFrame:
    path = folder / f"{name}.csv"
    return read(path, path.stat().st_mtime_ns)


def money(value: float) -> str:
    return f"₹{value:,.0f}"


def money_compact(value: float) -> str:
    if abs(value) >= 1e7:
        return f"₹{value / 1e7:.2f}Cr"
    if abs(value) >= 1e5:
        return f"₹{value / 1e5:.1f}L"
    if abs(value) >= 1e3:
        return f"₹{value / 1e3:.0f}K"
    return f"₹{value:,.0f}"


def render_metrics(items):
    cols = st.columns(len(items), gap="medium")
    for col, item in zip(cols, items):
        label, value = item[0], item[1]
        delta = item[2] if len(item) > 2 else None
        delta_color = item[3] if len(item) > 3 else "off"
        col.metric(label, value, delta=delta, delta_color=delta_color, border=True)


# Load core reports upfront
orders = report("orders")
late = report("late_orders")
checks = report("checks")

# Top control bar state for theme toggle
if "dark_mode" not in st.session_state:
    st.session_state["dark_mode"] = False

dark = st.session_state["dark_mode"]
TEXT_MAIN = "#F8FAFC" if dark else "#0F172A"
TEXT_MUTED = "#94A3B8" if dark else "#475569"
GRID_COLOR = "rgba(148, 163, 184, 0.16)" if dark else "#E2E8F0"
CARD_BG = "#13141F" if dark else "#FFFFFF"
CARD_BORDER = "rgba(148, 163, 184, 0.18)" if dark else "rgba(148, 163, 184, 0.24)"
APP_BG = (
    "radial-gradient(circle at 12% 8%, rgba(79, 70, 229, 0.20), transparent 34%),"
    "radial-gradient(circle at 88% 14%, rgba(236, 72, 153, 0.16), transparent 32%),"
    "radial-gradient(circle at 50% 95%, rgba(6, 182, 212, 0.14), transparent 38%),"
    "#090A10"
    if dark
    else
    "radial-gradient(circle at 10% 6%, rgba(79, 70, 229, 0.11), transparent 34%),"
    "radial-gradient(circle at 90% 12%, rgba(236, 72, 153, 0.09), transparent 32%),"
    "radial-gradient(circle at 50% 96%, rgba(6, 182, 212, 0.10), transparent 38%),"
    "#F3F6FC"
)


def base_chart_layout(height: int = 365, margin: dict | None = None) -> dict:
    return dict(
        height=height,
        margin=margin or dict(l=52, r=24, t=42, b=32),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Plus Jakarta Sans, Inter, sans-serif", color=TEXT_MAIN, size=12),
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor=CYAN,
            font=dict(color="#FFFFFF", size=12, family="Plus Jakarta Sans, Inter, sans-serif"),
        ),
    )


st.html(f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
html, body, [class*="css"] {{
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    color: {TEXT_MAIN};
}}
header[data-testid="stHeader"], #MainMenu, footer {{
    display: none !important;
}}
.stApp {{
    background: {APP_BG};
    color: {TEXT_MAIN};
}}
.stMainBlockContainer {{
    max-width: 100% !important;
    width: 100% !important;
    padding: 1.0rem 1.7rem 2.2rem !important;
}}

/* Vibrant Multi-Stop Hero Banner */
.hero-banner {{
    position: relative;
    overflow: hidden;
    background: linear-gradient(115deg, #0F172A 0%, #3730A3 32%, #7C3AED 62%, #EC4899 86%, #F97316 100%);
    border-radius: 18px;
    padding: 20px 26px;
    margin-bottom: 14px;
    color: #FFFFFF;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
    box-shadow: 0 14px 36px rgba(124, 58, 237, 0.28);
}}
.hero-banner::before {{
    content: "";
    position: absolute;
    width: 320px; height: 320px;
    right: 12%; top: -150px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(56, 189, 248, 0.35), transparent 68%);
    pointer-events: none;
}}
.hero-eyebrow {{
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1.8px;
    text-transform: uppercase;
    color: #FDE68A;
    margin-bottom: 4px;
}}
.hero-title {{
    font-size: 1.95rem;
    font-weight: 800;
    letter-spacing: -0.7px;
    color: #FFFFFF;
    line-height: 1.15;
    margin: 0;
}}
.hero-sub {{
    font-size: 13px;
    color: rgba(255, 255, 255, 0.90);
    margin-top: 5px;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}}
.hero-badges {{
    display: flex;
    align-items: center;
    gap: 9px;
    flex-wrap: wrap;
    z-index: 1;
}}
.glass-pill {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 7px 14px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 700;
    backdrop-filter: blur(12px);
}}
.glass-pill.emerald {{
    background: rgba(16, 185, 129, 0.28);
    border: 1px solid rgba(110, 231, 183, 0.70);
    color: #ECFDF5;
}}
.glass-pill.amber {{
    background: rgba(245, 158, 11, 0.28);
    border: 1px solid rgba(253, 224, 71, 0.70);
    color: #FEF3C7;
}}
.glass-pill.sky {{
    background: rgba(255, 255, 255, 0.18);
    border: 1px solid rgba(255, 255, 255, 0.40);
    color: #FFFFFF;
}}

/* Segmented Navigation Bar */
div[data-testid="stSegmentedControl"] {{
    margin-bottom: 10px;
}}
div[data-testid="stSegmentedControl"] button {{
    border-radius: 10px !important;
    font-weight: 700 !important;
    font-size: 13px !important;
    padding: 7px 16px !important;
}}
div[data-testid="stSegmentedControl"] button[data-testid="stBaseButton-segmented_controlActive"],
div[data-testid="stSegmentedControl"] button[aria-pressed="true"],
div[data-testid="stSegmentedControl"] button[aria-checked="true"] {{
    background: linear-gradient(90deg, #4F46E5 0%, #9333EA 60%, #EC4899 100%) !important;
    color: #FFFFFF !important;
    border-color: transparent !important;
    box-shadow: 0 6px 16px rgba(147, 51, 234, 0.35) !important;
}}

/* FULL-COLOR VIBRANT GRADIENT KPI CARDS */
[data-testid="stMetric"] {{
    border: none !important;
    border-radius: 16px !important;
    padding: 16px 20px !important;
    position: relative;
    overflow: hidden;
    transition: transform 0.16s ease, box-shadow 0.16s ease;
}}
[data-testid="stMetric"]:hover {{
    transform: translateY(-3px);
}}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) [data-testid="stMetric"] {{
    background: linear-gradient(135deg, #4338CA 0%, #2563EB 100%) !important;
    box-shadow: 0 10px 24px rgba(37, 99, 235, 0.28);
}}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) [data-testid="stMetric"] {{
    background: linear-gradient(135deg, #9333EA 0%, #EC4899 100%) !important;
    box-shadow: 0 10px 24px rgba(236, 72, 153, 0.26);
}}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) [data-testid="stMetric"] {{
    background: linear-gradient(135deg, #EA580C 0%, #F59E0B 100%) !important;
    box-shadow: 0 10px 24px rgba(245, 158, 11, 0.26);
}}
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(4) [data-testid="stMetric"] {{
    background: linear-gradient(135deg, #0D9488 0%, #10B981 100%) !important;
    box-shadow: 0 10px 24px rgba(16, 185, 129, 0.26);
}}
[data-testid="stMetricLabel"] p {{
    color: rgba(255, 255, 255, 0.88) !important;
    font-size: 11.5px !important;
    font-weight: 800 !important;
    text-transform: uppercase;
    letter-spacing: 0.7px;
}}
[data-testid="stMetricValue"] {{
    color: #FFFFFF !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 1.9rem !important;
    font-weight: 700 !important;
    letter-spacing: -0.9px !important;
    padding-top: 2px;
}}
[data-testid="stMetricDelta"] {{
    background: rgba(255, 255, 255, 0.18) !important;
    color: #FFFFFF !important;
    padding: 3px 9px !important;
    border-radius: 999px !important;
    font-size: 11.5px !important;
    font-weight: 700 !important;
    width: fit-content !important;
    margin-top: 4px;
}}
[data-testid="stMetricDelta"] svg {{
    fill: #FFFFFF !important;
    color: #FFFFFF !important;
}}

/* Elevated Cards */
div[data-testid="stVerticalBlockBorderWrapper"] {{
    background: {CARD_BG};
    border: 1px solid {CARD_BORDER} !important;
    border-radius: 16px !important;
    padding: 8px 12px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06);
}}

.card-head {{
    display: flex;
    align-items: center;
    gap: 9px;
    margin: 2px 0 2px 0;
}}
.card-dot {{
    width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0;
}}
.card-title {{
    font-size: 1.06rem;
    font-weight: 800;
    color: {TEXT_MAIN};
    letter-spacing: -0.3px;
    margin: 0;
}}
.card-sub {{
    font-size: 12.5px;
    color: {TEXT_MUTED};
    margin: 2px 0 12px 0;
}}

/* Callout Banner */
.insight-banner {{
    background: {"linear-gradient(90deg, rgba(79,70,229,0.22), rgba(236,72,153,0.16), rgba(245,158,11,0.14))" if dark else "linear-gradient(90deg, #EEF2FF 0%, #FDF2F8 52%, #FFFBEB 100%)"};
    border: 1px solid {"rgba(139,92,246,0.40)" if dark else "#C7D2FE"};
    border-left: 5px solid #8B5CF6;
    border-radius: 12px;
    padding: 12px 18px;
    margin: 12px 0 16px 0;
    font-size: 13.5px;
    color: {TEXT_MAIN};
    line-height: 1.5;
}}
.insight-banner b {{ color: {"#FDE68A" if dark else "#4338CA"}; }}

/* Pipeline Flow Strip */
.flow-strip {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin-top: 10px;
}}
.flow-box {{
    border-radius: 12px;
    padding: 11px 13px;
    color: #FFFFFF;
}}
.flow-box.indigo {{ background: linear-gradient(135deg, #4338CA, #2563EB); }}
.flow-box.amber {{ background: linear-gradient(135deg, #EA580C, #F59E0B); }}
.flow-box.sky {{ background: linear-gradient(135deg, #0284C7, #06B6D4); }}
.flow-box.rose {{ background: linear-gradient(135deg, #BE123C, #F43F5E); }}
.flow-num {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.15rem;
    font-weight: 700;
    color: #FFFFFF;
}}
.flow-lbl {{
    font-size: 10.5px;
    font-weight: 700;
    color: rgba(255, 255, 255, 0.88);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-top: 2px;
}}

/* Reject Summary Pills */
.pill-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin: 0 0 10px 0;
}}
.reason-pill {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 11px;
    border-radius: 999px;
    font-size: 11.5px;
    font-weight: 700;
    background: {"rgba(244,63,94,0.18)" if dark else "#FFF1F2"};
    color: {"#FDA4AF" if dark else "#BE123C"};
    border: 1px solid {"rgba(244,63,94,0.45)" if dark else "#FECDD3"};
}}
.reason-pill span {{
    background: #F43F5E;
    color: #FFFFFF;
    padding: 1px 6px;
    border-radius: 999px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px;
}}

/* Order Trace Timeline */
.trace-meta {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin: 8px 0 12px 0;
}}
.trace-chip {{
    font-size: 11.5px;
    font-weight: 700;
    color: #FFFFFF;
    background: linear-gradient(135deg, #4F46E5, #2563EB);
    padding: 4px 11px;
    border-radius: 999px;
}}
.trace-chip.pink {{ background: linear-gradient(135deg, #DB2777, #EC4899); }}
.trace-chip.teal {{ background: linear-gradient(135deg, #0D9488, #14B8A6); }}

.timeline {{ margin: 6px 0 12px 0; }}
.step {{
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 10px 0;
    border-bottom: 1px dashed {GRID_COLOR};
}}
.step:last-child {{ border-bottom: none; }}
.version-badge {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 12px;
    font-weight: 700;
    background: {"rgba(79,70,229,0.25)" if dark else "#EEF2FF"};
    color: {"#A5B4FC" if dark else "#4338CA"};
    border: 1px solid {"rgba(129,140,248,0.45)" if dark else "#C7D2FE"};
    border-radius: 8px;
    padding: 4px 10px;
    min-width: 40px;
    text-align: center;
    flex-shrink: 0;
}}
.version-badge.active {{ background: #10B981; color: #FFFFFF; border-color: #10B981; }}
.version-badge.late {{ background: #F59E0B; color: #FFFFFF; border-color: #F59E0B; }}
.step-body {{ flex: 1; min-width: 0; }}
.step-top {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
.step-status {{ font-size: 14px; font-weight: 700; color: {TEXT_MAIN}; }}
.step-tag {{
    font-size: 10px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.45px;
    padding: 3px 9px;
    border-radius: 999px;
}}
.step-tag.active {{ background: #10B981; color: #FFFFFF; }}
.step-tag.late {{ background: #F59E0B; color: #FFFFFF; }}
.step-batch {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 11.5px;
    color: {TEXT_MUTED};
    margin-top: 2px;
}}
.trace-outcome {{
    font-size: 13px;
    line-height: 1.45;
    padding: 12px 15px;
    background: {"linear-gradient(135deg, rgba(16,185,129,0.22), rgba(6,182,212,0.18))" if dark else "linear-gradient(135deg, #D1FAE5 0%, #CFFAFE 100%)"};
    border: 1px solid #10B981;
    border-radius: 12px;
    color: {"#ECFDF5" if dark else "#065F46"};
}}
.trace-outcome b {{ color: {"#6EE7B7" if dark else "#064E3B"}; }}

.check-ok {{
    background: {"linear-gradient(135deg, rgba(16,185,129,0.20), rgba(14,165,233,0.18))" if dark else "linear-gradient(135deg, #D1FAE5 0%, #E0F2FE 100%)"};
    border: 1px solid #10B981;
    border-radius: 12px;
    padding: 11px 14px;
    font-size: 12.5px;
    color: {"#ECFDF5" if dark else "#065F46"};
    margin-top: 10px;
}}

.sim-box {{
    background: linear-gradient(135deg, #312E81 0%, #7C3AED 55%, #EC4899 100%);
    border-radius: 14px;
    padding: 16px 20px;
    color: #FFFFFF;
    margin-top: 10px;
}}
.sim-val {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.7rem;
    font-weight: 800;
    color: #FDE68A;
}}

.dash-footer {{
    margin-top: 22px;
    padding-top: 12px;
    border-top: 1px solid {GRID_COLOR};
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
    font-size: 12px;
    color: {TEXT_MUTED};
}}
</style>
""")

source_label = "Local release" if folder.parent == pointer.parent else "Published sample"
all_checks_ok = int(checks["mismatches"].sum()) == 0
check_badge_cls = "emerald" if all_checks_ok else "amber"
check_badge_text = (
    f"✓ {len(checks)}/{len(checks)} SQL Checks Passed"
    if all_checks_ok
    else f"⚠ {int(checks['mismatches'].sum())} Check Mismatches"
)

st.html(f"""
<div class="hero-banner">
    <div>
        <div class="hero-eyebrow">Commerce &nbsp;·&nbsp; Data Engineering &nbsp;·&nbsp; Live Warehouse Audit</div>
        <h1 class="hero-title">Order Fulfilment Audit Dashboard</h1>
        <div class="hero-sub">
            <span><b>{len(orders):,}</b> orders</span>
            <span>•</span>
            <span><b>{orders['city'].nunique()}</b> cities</span>
            <span>•</span>
            <span><b>{orders['category'].nunique()}</b> categories</span>
            <span>•</span>
            <span>Version-aware DuckDB &amp; Parquet replay (INR)</span>
        </div>
    </div>
    <div class="hero-badges">
        <span class="glass-pill {check_badge_cls}">{check_badge_text}</span>
        <span class="glass-pill amber">Cutoff: 21 Dec 2026</span>
        <span class="glass-pill sky">Release: {escape(source_label)}</span>
    </div>
</div>
""")

# Navigation Bar + Live Dark Mode Toggle
nav_col, theme_col = st.columns([5.2, 1], gap="medium")
with nav_col:
    view = st.segmented_control(
        "Report",
        ["Late updates", "Order value", "Daily trends", "City & Products", "Pipeline quality"],
        default="Late updates",
        label_visibility="collapsed",
    )
with theme_col:
    toggled = st.toggle("🌙 Midnight Dark", value=st.session_state["dark_mode"], key="theme_switch")
    if toggled != st.session_state["dark_mode"]:
        st.session_state["dark_mode"] = toggled
        st.rerun()

# ==============================================================================
# VIEW 1: LATE UPDATES (DEFAULT)
# ==============================================================================
if view == "Late updates":
    total = float(orders["delivered_inr"].sum())
    diff = float(late["difference_inr"].sum())
    naive_total = total - diff
    understatement_pct = (diff / total) if total else 0.0
    delivered_count = int((orders["bucket"] == "Delivered").sum())
    affected_pct = (len(late) / delivered_count) if delivered_count else 0.0

    # Keep exact metric ordering: metric[2] == "₹4,875,799"
    render_metrics([
        ("Delivered value", money(total), "Highest-version merge", "normal"),
        ("By arrival order", money(naive_total), f"-{understatement_pct:.1%} if naive", "inverse"),
        ("Understatement", money(diff), "Protected by version key", "normal"),
        ("Late updates", f"{len(late):,}", f"{affected_pct:.1%} of delivered orders", "off"),
    ])

    st.html(f"""
    <div class="insight-banner">
        <b>Why version ordering matters:</b> After deduplication, applying status updates strictly in file arrival order would
        understate delivered order value by <b>{money(diff)} ({understatement_pct:.1%})</b> across <b>{len(late):,} orders</b>.
        The warehouse retains every historical event while keeping the highest version as current state.
    </div>
    """)

    left, right = st.columns([1.5, 1], gap="medium")
    with left, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#4F46E5"></span><div class="card-title">Delivered value by city</div></div>'
                '<div class="card-sub">Naive arrival-order revenue vs. value protected from late shipping updates</div>')
        cities = orders.groupby("city")["delivered_inr"].sum().sort_values()
        lost = late.groupby("city")["difference_inr"].sum().reindex(cities.index, fill_value=0)
        arrival = cities - lost
        lost_pct = (lost / cities.replace(0, pd.NA)).fillna(0) * 100

        fig = go.Figure()
        fig.add_bar(
            y=cities.index,
            x=arrival,
            orientation="h",
            name="By arrival order",
            marker=dict(color=INDIGO, cornerradius=6),
            hovertemplate="<b>%{y}</b><br>Arrival order: ₹%{x:,.0f}<extra></extra>",
        )
        fig.add_bar(
            y=cities.index,
            x=lost,
            orientation="h",
            name="Protected late value",
            marker=dict(color=ORANGE, cornerradius=6),
            text=[f"  {money_compact(t)} ({p:.0f}% late)" for t, p in zip(cities, lost_pct)],
            textposition="outside",
            textfont=dict(color=TEXT_MAIN, size=11.5),
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Protected late value: ₹%{x:,.0f}<extra></extra>",
        )
        layout = base_chart_layout(height=365, margin=dict(l=92, r=125, t=42, b=30))
        layout.update(
            barmode="stack",
            bargap=0.35,
            legend=dict(orientation="h", x=0, y=1.13, traceorder="normal", font=dict(size=12)),
            yaxis=dict(showticklabels=True, automargin=True, tickfont=dict(color=TEXT_MAIN, size=12.5)),
            xaxis=dict(
                tickprefix="₹",
                tickformat="~s",
                gridcolor=GRID_COLOR,
                tickfont=dict(color=TEXT_MUTED),
                rangemode="tozero",
                zeroline=False,
                automargin=True,
            ),
        )
        fig.update_layout(**layout)
        st.plotly_chart(fig, theme=None, config={"displayModeBar": False}, width="stretch")

    with right, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#EC4899"></span><div class="card-title">Trace a late update</div></div>'
                '<div class="card-sub">Inspect arrival sequence vs. version precedence for any affected order</div>')
        # selectbox[0] must remain late.order_id.tolist()
        late_lookup = late.set_index("order_id")
        key = st.selectbox(
            "Affected order",
            late["order_id"].tolist(),
            format_func=lambda x: f"Order #{x}  ·  {late_lookup.loc[x, 'city']}  ·  {money(late_lookup.loc[x, 'difference_inr'])}",
            label_visibility="collapsed",
        )
        order_row = orders.loc[orders["order_id"] == key].iloc[0]
        history = report("history")
        steps = history[history["order_id"] == key].sort_values("batch")
        max_ver = int(steps["version"].max())
        value = float(order_row["delivered_inr"])

        st.html(
            f'<div class="trace-meta">'
            f'<span class="trace-chip">{escape(str(order_row["city"]))}</span>'
            f'<span class="trace-chip pink">{escape(str(order_row["category"]))}</span>'
            f'<span class="trace-chip teal">{escape(str(order_row["product"]))}</span>'
            f'</div>'
        )

        timeline_html = ['<div class="timeline">']
        for idx, row in enumerate(steps.itertuples()):
            is_last_arrival = idx == len(steps) - 1
            is_late_event = row.version < max_ver and is_last_arrival
            is_winner = row.version == max_ver

            badge_cls = "late" if is_late_event else ("active" if is_winner else "")
            tag_html = ""
            if is_late_event:
                tag_html = '<span class="step-tag late">Late · Kept in history</span>'
            elif is_winner:
                tag_html = '<span class="step-tag active">Current state</span>'

            timeline_html.append(
                f'<div class="step">'
                f'<span class="version-badge {badge_cls}">v{row.version}</span>'
                f'<div class="step-body">'
                f'<div class="step-top"><span class="step-status">{escape(str(row.status))}</span>{tag_html}</div>'
                f'<div class="step-batch">{escape(str(row.batch))}</div>'
                f'</div></div>'
            )
        timeline_html.append("</div>")
        st.html("".join(timeline_html))

        st.html(
            f'<div class="trace-outcome"><b>{money(value)} stays delivered.</b><br>'
            f'The shipping update arrived last, but v{int(steps.iloc[-1]["version"])} is older than v{max_ver}.</div>'
        )

    b_left, b_right = st.columns([1, 1.5], gap="medium")
    late_enriched = late.merge(orders[["order_id", "category", "product", "order_date"]], on="order_id", how="left")

    with b_left, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#F59E0B"></span><div class="card-title">Protected value by category</div></div>'
                '<div class="card-sub">Product lines with the highest late-update exposure</div>')
        cat_late = (
            late_enriched.groupby("category", as_index=False)
            .agg(protected_inr=("difference_inr", "sum"), orders=("order_id", "count"))
            .sort_values("protected_inr")
        )
        bar_colors = [CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)] for i in range(len(cat_late))]
        fig_cat = go.Figure(
            go.Bar(
                y=cat_late["category"],
                x=cat_late["protected_inr"],
                orientation="h",
                marker=dict(color=bar_colors, cornerradius=6),
                text=[f"  {money_compact(v)} ({c})" for v, c in zip(cat_late["protected_inr"], cat_late["orders"])],
                textposition="outside",
                textfont=dict(color=TEXT_MAIN, size=11.5),
                cliponaxis=False,
                hovertemplate="<b>%{y}</b><br>Protected value: ₹%{x:,.0f}<extra></extra>",
            )
        )
        cat_layout = base_chart_layout(height=310, margin=dict(l=98, r=96, t=12, b=28))
        cat_layout.update(
            bargap=0.38,
            xaxis=dict(tickprefix="₹", tickformat="~s", gridcolor=GRID_COLOR, tickfont=dict(color=TEXT_MUTED), zeroline=False, automargin=True),
            yaxis=dict(tickfont=dict(color=TEXT_MAIN, size=12), automargin=True),
        )
        fig_cat.update_layout(**cat_layout)
        st.plotly_chart(fig_cat, theme=None, config={"displayModeBar": False}, width="stretch")

    with b_right, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#10B981"></span><div class="card-title">Affected late orders explorer</div></div>'
                '<div class="card-sub">Search by order #, city, category, or filter by minimum protected value</div>')
        s1, s2 = st.columns([1.4, 1], gap="small")
        q_late = s1.text_input("Search late orders", placeholder="🔍 Search Order #, city, category, product…", label_visibility="collapsed")
        min_val = s2.slider("Min protected ₹", 0, int(late["difference_inr"].max()), 0, step=5000, label_visibility="collapsed")

        late_view = late_enriched[late_enriched["difference_inr"] >= min_val]
        if q_late.strip():
            ql = q_late.strip().lower()
            late_view = late_view[
                late_view["order_id"].astype(str).str.contains(ql)
                | late_view["city"].str.lower().str.contains(ql)
                | late_view["category"].str.lower().str.contains(ql)
                | late_view["product"].str.lower().str.contains(ql)
            ]

        late_display = late_view[
            ["order_id", "city", "category", "current_status", "late_status", "difference_inr"]
        ].sort_values("difference_inr", ascending=False)
        st.dataframe(
            late_display,
            hide_index=True,
            height=225,
            width="stretch",
            column_config={
                "order_id": st.column_config.NumberColumn("Order #", format="%d"),
                "city": "City",
                "category": "Category",
                "current_status": "Kept",
                "late_status": "Late event",
                "difference_inr": st.column_config.ProgressColumn(
                    "Protected (₹)",
                    min_value=0,
                    max_value=int(late["difference_inr"].max()),
                    format="₹%d",
                ),
            },
        )
        st.download_button(
            f"⬇ Download late orders CSV ({len(late_display)} rows)",
            late_view.to_csv(index=False),
            "late_orders.csv",
            "text/csv",
        )


# ==============================================================================
# VIEW 2: ORDER VALUE
# ==============================================================================
elif view == "Order value":
    f1, f2, f3, f4 = st.columns([1.1, 1.1, 1.3, 1.2], gap="medium")
    # selectbox[0] = City, selectbox[1] = Category
    city = f1.selectbox("City", ["All cities", *sorted(orders["city"].unique())])
    category = f2.selectbox("Category", ["All categories", *sorted(orders["category"].unique())])
    bucket_filter = f3.multiselect(
        "Fulfilment groups",
        ["Delivered", "Open", "Scheduled", "Cancelled"],
        default=["Delivered", "Open", "Scheduled", "Cancelled"],
    )
    order_search = f4.text_input("Search product / order #", placeholder="🔍 Product or #ID…")

    part = orders
    if city != "All cities":
        part = part[part["city"] == city]
    if category != "All categories":
        part = part[part["category"] == category]
    if bucket_filter and len(bucket_filter) < 4:
        part = part[part["bucket"].isin(bucket_filter)]
    if order_search.strip():
        qs = order_search.strip().lower()
        part = part[
            part["order_id"].astype(str).str.contains(qs)
            | part["product"].str.lower().str.contains(qs)
        ]

    gross_sum = float(part["gross_inr"].sum())
    deliv_sum = float(part["delivered_inr"].sum())
    deliv_cnt = int((part["bucket"] == "Delivered").sum())
    aov = (gross_sum / len(part)) if len(part) else 0.0
    deliv_rate = (deliv_cnt / len(part)) if len(part) else 0.0
    deliv_val_share = (deliv_sum / gross_sum) if gross_sum else 0.0

    # Keep exact metric ordering: metric[0] = Orders count, metric[3] = Delivered value
    render_metrics([
        ("Orders", f"{len(part):,}", f"AOV {money(aov)}", "off"),
        ("Total order value", money(gross_sum), f"{len(part) / len(orders):.1%} of catalog", "off"),
        ("Delivered orders", f"{deliv_cnt:,}", f"{deliv_rate:.1%} fulfilment rate", "normal"),
        ("Delivered value", money(deliv_sum), f"{deliv_val_share:.1%} of gross value", "normal"),
    ])

    st.write("")
    c_left, c_right = st.columns([1.15, 1], gap="medium")

    rollup = (
        part.groupby("bucket", as_index=False)
        .agg(orders=("order_id", "size"), order_value=("gross_inr", "sum"), delivered_value=("delivered_inr", "sum"))
        .sort_values("order_value", ascending=False)
    )
    rollup["share_pct"] = (rollup["order_value"] / gross_sum * 100).round(1) if gross_sum else 0.0

    with c_left, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#8B5CF6"></span><div class="card-title">Which orders count as delivered?</div></div>'
                '<div class="card-sub">Scheduled takes priority over status. Open includes placed &amp; shipped orders (INR).</div>')
        st.dataframe(
            rollup,
            hide_index=True,
            height=178,
            width="stretch",
            column_config={
                "bucket": "Fulfilment Group",
                "orders": st.column_config.NumberColumn("Orders", format="%d"),
                "share_pct": st.column_config.NumberColumn("Share", format="%.1f%%"),
                "delivered_value": st.column_config.NumberColumn("Delivered (₹)", format="₹%d"),
                "order_value": st.column_config.ProgressColumn(
                    "Gross Value (₹)",
                    min_value=0,
                    max_value=max(int(gross_sum), 1),
                    format="₹%d",
                ),
            },
        )
        d1, d2 = st.columns([1.15, 1], gap="small")
        with d1:
            fig_b = go.Figure(
                go.Bar(
                    x=rollup["bucket"],
                    y=rollup["order_value"],
                    marker=dict(color=[BUCKET_COLORS.get(b, INDIGO) for b in rollup["bucket"]], cornerradius=7),
                    text=[money_compact(v) for v in rollup["order_value"]],
                    textposition="outside",
                    textfont=dict(color=TEXT_MAIN, size=11),
                    cliponaxis=False,
                    hovertemplate="<b>%{x}</b><br>Gross: ₹%{y:,.0f}<extra></extra>",
                )
            )
            b_layout = base_chart_layout(height=230, margin=dict(l=48, r=14, t=26, b=28))
            b_layout.update(
                bargap=0.38,
                yaxis=dict(tickprefix="₹", tickformat="~s", gridcolor=GRID_COLOR, tickfont=dict(color=TEXT_MUTED), zeroline=False, automargin=True),
                xaxis=dict(tickfont=dict(color=TEXT_MAIN, size=11.5), automargin=True),
            )
            fig_b.update_layout(**b_layout)
            st.plotly_chart(fig_b, theme=None, config={"displayModeBar": False}, width="stretch")
        with d2:
            fig_donut = go.Figure(
                go.Pie(
                    labels=rollup["bucket"],
                    values=rollup["order_value"],
                    hole=0.58,
                    marker=dict(colors=[BUCKET_COLORS.get(b, INDIGO) for b in rollup["bucket"]]),
                    textinfo="percent",
                    textfont=dict(color="#FFFFFF", size=11),
                    hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>",
                )
            )
            dn_layout = base_chart_layout(height=230, margin=dict(l=10, r=10, t=20, b=20))
            dn_layout.update(
                showlegend=True,
                legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center", font=dict(size=10.5)),
            )
            fig_donut.update_layout(**dn_layout)
            st.plotly_chart(fig_donut, theme=None, config={"displayModeBar": False}, width="stretch")

    with c_right, st.container(border=True):
        if category == "All categories":
            group_col, chart_heading = "category", "Gross vs. delivered value by category"
        elif city == "All cities":
            group_col, chart_heading = "city", f"{category}: gross vs. delivered by city"
        else:
            group_col, chart_heading = "product", f"Top products in {city} · {category}"

        st.html(f'<div class="card-head"><span class="card-dot" style="background:#06B6D4"></span><div class="card-title">{escape(chart_heading)}</div></div>'
                '<div class="card-sub">Comparing total booked order value against realized delivered value</div>')

        grp = (
            part.groupby(group_col, as_index=False)
            .agg(gross_inr=("gross_inr", "sum"), delivered_inr=("delivered_inr", "sum"))
            .sort_values("gross_inr", ascending=True)
            .tail(8)
        )
        fig_g = go.Figure()
        fig_g.add_bar(
            y=grp[group_col],
            x=grp["gross_inr"],
            orientation="h",
            name="Gross value",
            marker=dict(color="rgba(139, 92, 246, 0.35)", cornerradius=5),
            hovertemplate="<b>%{y}</b><br>Gross: ₹%{x:,.0f}<extra></extra>",
        )
        fig_g.add_bar(
            y=grp[group_col],
            x=grp["delivered_inr"],
            orientation="h",
            name="Delivered value",
            marker=dict(color=CYAN, cornerradius=5),
            hovertemplate="<b>%{y}</b><br>Delivered: ₹%{x:,.0f}<extra></extra>",
        )
        g_layout = base_chart_layout(height=410, margin=dict(l=115, r=24, t=40, b=28))
        g_layout.update(
            barmode="overlay",
            bargap=0.35,
            legend=dict(orientation="h", x=0, y=1.11, font=dict(size=12)),
            xaxis=dict(tickprefix="₹", tickformat="~s", gridcolor=GRID_COLOR, tickfont=dict(color=TEXT_MUTED), zeroline=False, automargin=True),
            yaxis=dict(tickfont=dict(color=TEXT_MAIN, size=11.5), automargin=True),
        )
        fig_g.update_layout(**g_layout)
        st.plotly_chart(fig_g, theme=None, config={"displayModeBar": False}, width="stretch")

    # Last dataframe on page MUST be `part` (verified by test_dashboard.py)
    with st.expander(f"Inspect filtered orders ({len(part):,} rows)"):
        st.dataframe(part, hide_index=True, width="stretch")
    st.download_button("⬇ Download selected orders CSV", part.to_csv(index=False), "orders.csv", "text/csv")


# ==============================================================================
# VIEW 3: DAILY TRENDS
# ==============================================================================
elif view == "Daily trends":
    daily = report("daily_city")
    daily["order_date"] = pd.to_datetime(daily["order_date"])

    tc1, tc2 = st.columns([3.5, 1], gap="medium")
    selected_cities = tc1.multiselect(
        "Filter cities",
        sorted(daily["city"].unique()),
        default=sorted(daily["city"].unique()),
        placeholder="Select one or more cities",
    )
    show_ma = tc2.checkbox("Show 7-day rolling avg", value=True)
    d_part = daily[daily["city"].isin(selected_cities)] if selected_cities else daily

    by_day = (
        d_part.groupby("order_date", as_index=False)
        .agg(orders=("orders", "sum"), gross_inr=("gross_inr", "sum"),
             delivered_orders=("delivered_orders", "sum"), delivered_inr=("delivered_inr", "sum"))
        .sort_values("order_date")
    )
    by_day["gross_ma7"] = by_day["gross_inr"].rolling(7, min_periods=1).mean()
    peak_row = by_day.loc[by_day["gross_inr"].idxmax()] if len(by_day) else None
    pre_cutoff = by_day[by_day["order_date"] <= pd.Timestamp("2026-12-21")]

    render_metrics([
        ("City-day groups", f"{len(d_part):,}", f"{by_day['order_date'].nunique()} active dates", "off"),
        ("Peak daily gross", money(peak_row["gross_inr"]) if peak_row is not None else "₹0",
         peak_row["order_date"].strftime("%d %b %Y") if peak_row is not None else "", "off"),
        ("Avg daily delivered", money(pre_cutoff["delivered_inr"].mean()) if len(pre_cutoff) else "₹0",
         "Up to 21 Dec cutoff", "normal"),
        ("Scheduled tail", money(by_day[by_day["order_date"] > pd.Timestamp("2026-12-21")]["gross_inr"].sum()),
         "Post-cutoff orders (₹0 delivered)", "off"),
    ])

    st.write("")
    with st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#06B6D4"></span><div class="card-title">Daily gross vs. delivered order value</div></div>'
                '<div class="card-sub">Orders dated after the 21 Dec 2026 cutoff are classified as Scheduled with ₹0 delivered value</div>')
        fig_ts = go.Figure()
        fig_ts.add_trace(
            go.Scatter(
                x=by_day["order_date"],
                y=by_day["gross_inr"],
                name="Gross order value",
                mode="lines",
                line=dict(color=VIOLET, width=2.2),
                fill="tozeroy",
                fillcolor="rgba(139, 92, 246, 0.16)",
                hovertemplate="<b>%{x|%d %b %Y}</b><br>Gross: ₹%{y:,.0f}<extra></extra>",
            )
        )
        fig_ts.add_trace(
            go.Scatter(
                x=by_day["order_date"],
                y=by_day["delivered_inr"],
                name="Delivered value",
                mode="lines+markers",
                line=dict(color=CYAN, width=2.8),
                marker=dict(size=6, color=INDIGO, line=dict(width=1.5, color="#FFFFFF")),
                fill="tozeroy",
                fillcolor="rgba(6, 182, 212, 0.18)",
                hovertemplate="<b>%{x|%d %b %Y}</b><br>Delivered: ₹%{y:,.0f}<extra></extra>",
            )
        )
        if show_ma:
            fig_ts.add_trace(
                go.Scatter(
                    x=by_day["order_date"],
                    y=by_day["gross_ma7"],
                    name="7-day rolling avg (Gross)",
                    mode="lines",
                    line=dict(color=PINK, width=2.5, dash="dot"),
                    hovertemplate="<b>%{x|%d %b %Y}</b><br>7d Avg: ₹%{y:,.0f}<extra></extra>",
                )
            )
        fig_ts.add_vline(
            x=pd.Timestamp("2026-12-21").timestamp() * 1000,
            line_dash="dash",
            line_color=ORANGE,
            line_width=2,
            annotation_text="21 Dec Cutoff",
            annotation_position="top right",
            annotation_font=dict(color=ORANGE, size=12),
        )
        ts_layout = base_chart_layout(height=355, margin=dict(l=56, r=24, t=42, b=32))
        ts_layout.update(
            legend=dict(orientation="h", x=0, y=1.12, font=dict(size=12)),
            xaxis=dict(gridcolor=GRID_COLOR, tickfont=dict(color=TEXT_MUTED), showgrid=False, automargin=True),
            yaxis=dict(tickprefix="₹", tickformat="~s", gridcolor=GRID_COLOR, tickfont=dict(color=TEXT_MUTED), zeroline=False, automargin=True),
        )
        fig_ts.update_layout(**ts_layout)
        st.plotly_chart(fig_ts, theme=None, config={"displayModeBar": False}, width="stretch")

    with st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#EC4899"></span><div class="card-title">Daily delivered value by city</div></div>'
                '<div class="card-sub">Plasma heatmap of realized delivered revenue across cities and dates</div>')
        piv = d_part.pivot_table(index="city", columns="order_date", values="delivered_inr", aggfunc="sum", fill_value=0)
        fig_hm = go.Figure(
            go.Heatmap(
                z=piv.values,
                x=[d.strftime("%d %b") for d in piv.columns],
                y=piv.index,
                colorscale=[[0, "#1E293B" if dark else "#F1F5F9"], [0.25, "#38BDF8"], [0.55, "#6366F1"], [0.80, "#C026D3"], [1.0, "#F97316"]],
                hovertemplate="<b>%{y} · %{x}</b><br>Delivered: ₹%{z:,.0f}<extra></extra>",
                colorbar=dict(title="INR", tickprefix="₹", tickformat="~s", thickness=12),
            )
        )
        hm_layout = base_chart_layout(height=285, margin=dict(l=92, r=24, t=12, b=42))
        hm_layout.update(
            xaxis=dict(tickfont=dict(color=TEXT_MUTED, size=10.5), automargin=True),
            yaxis=dict(tickfont=dict(color=TEXT_MAIN, size=12), automargin=True),
        )
        fig_hm.update_layout(**hm_layout)
        st.plotly_chart(fig_hm, theme=None, config={"displayModeBar": False}, width="stretch")


# ==============================================================================
# VIEW 4: CITY & PRODUCTS (NEW DEEP-DIVE LEADERBOARD + SUNBURST + SIMULATOR)
# ==============================================================================
elif view == "City & Products":
    city_perf = (
        orders.groupby("city", as_index=False)
        .agg(
            orders=("order_id", "count"),
            gross_inr=("gross_inr", "sum"),
            delivered_orders=("bucket", lambda s: int((s == "Delivered").sum())),
            delivered_inr=("delivered_inr", "sum"),
        )
    )
    late_by_city = late.groupby("city", as_index=False).agg(protected_inr=("difference_inr", "sum"))
    city_perf = city_perf.merge(late_by_city, on="city", how="left").fillna({"protected_inr": 0})
    city_perf["aov"] = city_perf["gross_inr"] / city_perf["orders"]
    city_perf["deliv_rate"] = city_perf["delivered_orders"] / city_perf["orders"] * 100
    city_perf["late_share"] = city_perf["protected_inr"] / city_perf["delivered_inr"].replace(0, pd.NA) * 100
    city_perf = city_perf.sort_values("delivered_inr", ascending=False)

    top_city = city_perf.iloc[0]
    top_cat = orders.groupby("category")["delivered_inr"].sum().idxmax()
    top_prod = orders.groupby("product")["gross_inr"].sum().idxmax()

    render_metrics([
        ("Top delivered city", str(top_city["city"]), money(top_city["delivered_inr"]), "normal"),
        ("Leading category", str(top_cat), money(orders[orders["category"] == top_cat]["delivered_inr"].sum()), "normal"),
        ("Unique products", f"{orders['product'].nunique():,}", f"Top: {top_prod}", "off"),
        ("Avg order value", money(orders["gross_inr"].mean()), f"Median {money(orders['gross_inr'].median())}", "off"),
    ])

    st.write("")
    cp_left, cp_right = st.columns([1.15, 1], gap="medium")

    with cp_left, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#EC4899"></span><div class="card-title">Interactive City → Category Revenue Sunburst</div></div>'
                '<div class="card-sub">Click any city wedge to zoom into its category mix (Gross INR)</div>')
        sb = orders.groupby(["city", "category"], as_index=False)["gross_inr"].sum()
        labels = ["All India"] + sorted(sb["city"].unique().tolist()) + [f"{r.city} · {r.category}" for r in sb.itertuples()]
        parents = [""] + ["All India"] * sb["city"].nunique() + sb["city"].tolist()
        values = [float(sb["gross_inr"].sum())] + [
            float(sb.loc[sb["city"] == c, "gross_inr"].sum()) for c in sorted(sb["city"].unique())
        ] + sb["gross_inr"].astype(float).tolist()

        fig_sb = go.Figure(
            go.Sunburst(
                labels=labels,
                parents=parents,
                values=values,
                branchvalues="total",
                marker=dict(colors=[INDIGO] + CATEGORY_PALETTE[:sb["city"].nunique()] + [CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)] for i in range(len(sb))]),
                hovertemplate="<b>%{label}</b><br>Gross: ₹%{value:,.0f}<extra></extra>",
            )
        )
        sb_layout = base_chart_layout(height=385, margin=dict(l=8, r=8, t=8, b=8))
        fig_sb.update_layout(**sb_layout)
        st.plotly_chart(fig_sb, theme=None, config={"displayModeBar": False}, width="stretch")

    with cp_right, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#F97316"></span><div class="card-title">Top Products Leaderboard</div></div>'
                '<div class="card-sub">Rank catalog winners by Gross Value, Delivered Value, or Order Count</div>')
        p1, p2 = st.columns([1.2, 1], gap="small")
        rank_metric = p1.radio("Rank by", ["Gross INR", "Delivered INR", "Orders"], horizontal=True, label_visibility="collapsed")
        top_n = p2.slider("Top N", 5, 15, 10, label_visibility="collapsed")

        metric_col = {"Gross INR": "gross_inr", "Delivered INR": "delivered_inr", "Orders": "order_id"}[rank_metric]
        agg_fn = "count" if metric_col == "order_id" else "sum"
        top_prods = orders.groupby("product", as_index=False).agg(val=(metric_col, agg_fn)).sort_values("val", ascending=True).tail(top_n)

        fig_p = go.Figure(
            go.Bar(
                y=top_prods["product"],
                x=top_prods["val"],
                orientation="h",
                marker=dict(color=[CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)] for i in range(len(top_prods))], cornerradius=6),
                text=[f"  {v:,}" if agg_fn == "count" else f"  {money_compact(v)}" for v in top_prods["val"]],
                textposition="outside",
                textfont=dict(color=TEXT_MAIN, size=11),
                cliponaxis=False,
            )
        )
        pl = base_chart_layout(height=320, margin=dict(l=125, r=75, t=12, b=24))
        pl.update(
            bargap=0.35,
            xaxis=dict(gridcolor=GRID_COLOR, tickfont=dict(color=TEXT_MUTED), zeroline=False, automargin=True,
                       tickprefix="" if agg_fn == "count" else "₹", tickformat=",d" if agg_fn == "count" else "~s"),
            yaxis=dict(tickfont=dict(color=TEXT_MAIN, size=11), automargin=True),
        )
        fig_p.update_layout(**pl)
        st.plotly_chart(fig_p, theme=None, config={"displayModeBar": False}, width="stretch")

    st.write("")
    m_left, m_right = st.columns([1.55, 1], gap="medium")
    with m_left, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#10B981"></span><div class="card-title">City Performance Matrix</div></div>'
                '<div class="card-sub">Full comparison across all 7 cities: fulfilment rate, AOV, and late-update risk</div>')
        st.dataframe(
            city_perf[["city", "orders", "gross_inr", "delivered_inr", "aov", "deliv_rate", "late_share"]],
            hide_index=True,
            width="stretch",
            column_config={
                "city": "City",
                "orders": st.column_config.NumberColumn("Orders", format="%d"),
                "gross_inr": st.column_config.NumberColumn("Gross (₹)", format="₹%d"),
                "delivered_inr": st.column_config.ProgressColumn("Delivered (₹)", min_value=0, max_value=int(city_perf["delivered_inr"].max()), format="₹%d"),
                "aov": st.column_config.NumberColumn("AOV (₹)", format="₹%d"),
                "deliv_rate": st.column_config.NumberColumn("Deliv %", format="%.1f%%"),
                "late_share": st.column_config.NumberColumn("Late Risk %", format="%.1f%%"),
            },
        )

    with m_right, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#8B5CF6"></span><div class="card-title">What-If Late-Event Simulator</div></div>'
                '<div class="card-sub">Estimate revenue understatement risk if late carrier webhooks increase</div>')
        sim_rate = st.slider("Simulated late shipping-update rate (%)", 5, 50, 24, format="%d%%")
        total_deliv = float(orders["delivered_inr"].sum())
        sim_risk = total_deliv * (sim_rate / 100.0)
        st.html(f"""
        <div class="sim-box">
            <div style="font-size:11.5px; font-weight:700; text-transform:uppercase; letter-spacing:0.8px; opacity:0.88;">
                Revenue Protected by Version-Aware Merge
            </div>
            <div class="sim-val">{money(sim_risk)}</div>
            <div style="font-size:12.5px; opacity:0.9; margin-top:4px;">
                At a <b>{sim_rate}%</b> out-of-order webhook rate, a naive arrival-order pipeline would only report
                <b>{money(total_deliv - sim_risk)}</b> out of <b>{money(total_deliv)}</b> delivered.
            </div>
        </div>
        """)


# ==============================================================================
# VIEW 5: PIPELINE QUALITY
# ==============================================================================
else:
    batches, rejects = report("batches"), report("rejects")
    received_sum = int(batches["received"].sum())
    accepted_sum = int(batches["accepted"].sum())
    dupes_sum = int(batches["duplicates"].sum())
    stale_sum = int(batches["stale"].sum())
    changed_sum = int(batches["changed"].sum())

    render_metrics([
        ("Messages received", f"{received_sum:,}", f"{len(batches)} ingested batches", "off"),
        ("Unique versions", f"{accepted_sum:,}", f"{accepted_sum / received_sum:.1%} acceptance rate", "normal"),
        ("Duplicates", f"{dupes_sum:,}", "Deduplicated safely", "off"),
        ("Quarantined", f"{len(rejects):,}", f"{len(rejects) / received_sum:.2%} invalid payload", "off"),
    ])

    st.write("")
    # Signature Sankey Data Flow Diagram
    with st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#8B5CF6"></span><div class="card-title">End-to-End Message Accounting Flow (Sankey)</div></div>'
                '<div class="card-sub">Every incoming event accounted for from raw CSV ingestion to current orders, history, dedup &amp; quarantine</div>')
        fig_sankey = go.Figure(
            go.Sankey(
                arrangement="snap",
                node=dict(
                    pad=18,
                    thickness=20,
                    line=dict(color="rgba(255,255,255,0.4)", width=1),
                    label=[
                        f"Ingested ({received_sum:,})",
                        f"Accepted ({accepted_sum:,})",
                        f"Duplicates ({dupes_sum:,})",
                        f"Quarantined ({len(rejects):,})",
                        f"State Updates ({changed_sum:,})",
                        f"Late History ({stale_sum:,})",
                    ],
                    color=[INDIGO, EMERALD, CYAN, ROSE, BLUE, ORANGE],
                ),
                link=dict(
                    source=[0, 0, 0, 1, 1],
                    target=[1, 2, 3, 4, 5],
                    value=[accepted_sum, dupes_sum, len(rejects), changed_sum, stale_sum],
                    color=[
                        "rgba(16, 185, 129, 0.32)",
                        "rgba(6, 182, 212, 0.35)",
                        "rgba(244, 63, 94, 0.40)",
                        "rgba(37, 99, 235, 0.32)",
                        "rgba(249, 115, 22, 0.42)",
                    ],
                ),
            )
        )
        sk_layout = base_chart_layout(height=210, margin=dict(l=16, r=16, t=10, b=10))
        fig_sankey.update_layout(**sk_layout)
        st.plotly_chart(fig_sankey, theme=None, config={"displayModeBar": False}, width="stretch")

    st.write("")
    p_left, p_right = st.columns([1.15, 1.35], gap="medium")

    with p_left, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#4F46E5"></span><div class="card-title">Message disposition by batch</div></div>'
                '<div class="card-sub">Incoming CSV events split across state updates, late history, duplicates &amp; rejects</div>')
        fig_batch = go.Figure()
        for col_name, label, color in [
            ("changed", "Updated current", INDIGO),
            ("stale", "Late (history only)", ORANGE),
            ("duplicates", "Duplicates", CYAN),
            ("rejected", "Quarantined", ROSE),
        ]:
            fig_batch.add_bar(
                x=batches["batch"],
                y=batches[col_name],
                name=label,
                marker=dict(color=color, cornerradius=5),
                hovertemplate="<b>%{x}</b><br>" + label + ": %{y:,}<extra></extra>",
            )
        fig_batch.add_trace(
            go.Scatter(
                x=batches["batch"],
                y=batches["received"],
                mode="text",
                text=[f"<b>{v:,}</b>" for v in batches["received"]],
                textposition="top center",
                textfont=dict(color=TEXT_MAIN, size=11.5),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        bl = base_chart_layout(height=300, margin=dict(l=54, r=20, t=44, b=34))
        bl.update(
            barmode="stack",
            bargap=0.38,
            legend=dict(orientation="h", x=0, y=1.16, font=dict(size=11.5)),
            xaxis=dict(tickfont=dict(color=TEXT_MAIN, size=11.5), automargin=True),
            yaxis=dict(
                gridcolor=GRID_COLOR,
                tickfont=dict(color=TEXT_MUTED),
                zeroline=False,
                automargin=True,
                range=[0, int(batches["received"].max() * 1.16)],
            ),
        )
        fig_batch.update_layout(**bl)
        st.plotly_chart(fig_batch, theme=None, config={"displayModeBar": False}, width="stretch")

    with p_right, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#0EA5E9"></span><div class="card-title">Batch ledger</div></div>'
                '<div class="card-sub">SHA-256 digest guards prevent double-loading on replay</div>')
        ledger = batches.copy()
        ledger["digest"] = ledger["digest"].str.slice(0, 10) + "…"
        st.dataframe(
            ledger,
            hide_index=True,
            height=182,
            width="stretch",
            column_config={
                "batch": "Batch file",
                "digest": "SHA-256",
                "received": st.column_config.NumberColumn("Received", format="%d"),
                "accepted": st.column_config.NumberColumn("Accepted", format="%d"),
                "duplicates": st.column_config.NumberColumn("Dupes", format="%d"),
                "rejected": st.column_config.NumberColumn("Rejected", format="%d"),
                "stale": st.column_config.NumberColumn("Stale", format="%d"),
                "changed": st.column_config.NumberColumn("Changed", format="%d"),
            },
        )
        st.html(f"""
        <div class="flow-strip">
            <div class="flow-box indigo">
                <div class="flow-num">{changed_sum:,}</div>
                <div class="flow-lbl">State updates</div>
            </div>
            <div class="flow-box amber">
                <div class="flow-num">{stale_sum:,}</div>
                <div class="flow-lbl">Late history</div>
            </div>
            <div class="flow-box sky">
                <div class="flow-num">{dupes_sum:,}</div>
                <div class="flow-lbl">Duplicates</div>
            </div>
            <div class="flow-box rose">
                <div class="flow-num">{len(rejects):,}</div>
                <div class="flow-lbl">Quarantined</div>
            </div>
        </div>
        """)

    st.write("")
    a, b = st.columns([2, 3], gap="medium")
    with a, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#10B981"></span><div class="card-title">SQL reconciliation</div></div>'
                '<div class="card-sub">Automated post-merge integrity checks</div>')
        checks_display = checks.copy()
        checks_display["status"] = checks_display["mismatches"].apply(lambda m: "✅ PASS" if m == 0 else "❌ FAIL")
        st.dataframe(
            checks_display,
            hide_index=True,
            height=215,
            width="stretch",
            column_config={
                "check_name": "Verification rule",
                "mismatches": st.column_config.NumberColumn("Mismatches", format="%d"),
                "status": "Status",
            },
        )
        st.html(
            '<div class="check-ok"><b>Parquet verified:</b> PyArrow independently checked every partitioned Parquet order '
            'against the source CSV before switching the active release pointer.</div>'
        )

    with b, st.container(border=True):
        st.html('<div class="card-head"><span class="card-dot" style="background:#F43F5E"></span><div class="card-title">Quarantined messages</div></div>'
                '<div class="card-sub">Malformed or invalid events isolated without blocking valid batch rows</div>')
        reason_counts = rejects["reason"].value_counts()
        pills_html = "".join(
            f'<span class="reason-pill">{escape(str(r))} <span>{int(cnt)}</span></span>'
            for r, cnt in reason_counts.items()
        )
        st.html(f'<div class="pill-row">{pills_html}</div>')

        reason = st.selectbox(
            "Reason",
            ["All reasons", *sorted(rejects["reason"].unique())],
            label_visibility="collapsed",
        )
        filtered_rejects = rejects if reason == "All reasons" else rejects[rejects["reason"] == reason]
        st.dataframe(
            filtered_rejects.drop(columns="batch"),
            hide_index=True,
            height=215,
            width="stretch",
            column_config={
                "record_no": st.column_config.NumberColumn("Row #", format="%d"),
                "raw_id": "Raw ID",
                "raw_version": "Raw ver",
                "raw_status": "Raw status",
                "reason": "Rejection reason",
            },
        )
        st.download_button(
            "⬇ Download rejects CSV",
            filtered_rejects.to_csv(index=False),
            "rejects.csv",
            "text/csv",
        )

st.html("""
<div class="dash-footer">
    <span><b>Ecommerce Order Warehouse</b> · DuckDB · PyArrow · Plotly</span>
    <span>Read-only release audit · Zero database writes</span>
</div>
""")
