"""
app.py
Real Estate Conversion Analytics Live Dashboard
Run: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import time
from datetime import datetime

# ── Module imports ────────────────────────────────────────────────────────
from data_generator   import generate_leads, generate_properties, generate_transactions
from simulation_engine import advance_leads, update_properties, generate_activity_events
from kpi_logic        import (compute_kpis, compute_funnel_data, compute_revenue_trend,
                               compute_city_metrics, compute_agent_performance)
from charts           import (funnel_chart, revenue_trend_chart, city_conversion_bar,
                               occupancy_gauge, property_type_donut, lead_source_donut,
                               property_status_bar, agent_performance_bar, agent_revenue_bar,
                               city_occupancy_heatmap, conversion_rate_gauge, cancellation_trend)
from utils            import fmt_inr, compute_alerts, ALERT_COLORS

# ── Page config ───────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RE Analytics Dashboard",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

  html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
    background-color: #0E1117;
    color: #E8ECF0;
  }
  .main { background-color: #0E1117; }

  /* KPI cards */
  .kpi-card {
    background: linear-gradient(135deg,#1A1F2E 0%,#141828 100%);
    border: 1px solid #232B3E;
    border-radius: 14px;
    padding: 18px 20px 14px;
    margin-bottom: 4px;
    position: relative;
    overflow: hidden;
  }
  .kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg,#00C9A7,#118AB2);
    border-radius: 14px 14px 0 0;
  }
  .kpi-label { font-size: 11px; font-weight: 600; letter-spacing: .08em;
               text-transform: uppercase; color: #8892A4; margin-bottom: 6px; }
  .kpi-value { font-size: 26px; font-weight: 800; color: #E8ECF0; line-height: 1; }
  .kpi-delta { font-size: 12px; margin-top: 6px; color: #00C9A7; }
  .kpi-delta.neg { color: #EF476F; }

  /* Section headers */
  .section-title {
    font-size: 15px; font-weight: 700; letter-spacing: .05em;
    text-transform: uppercase; color: #00C9A7;
    border-left: 3px solid #00C9A7;
    padding-left: 10px; margin: 16px 0 10px;
  }

  /* Alert box */
  .alert-box {
    border-radius: 10px; padding: 12px 16px;
    margin-bottom: 8px; font-size: 13px; font-weight: 500;
    border-left: 4px solid;
  }

  /* Activity feed */
  .feed-item {
    background: #141828; border-radius: 10px;
    padding: 10px 14px; margin-bottom: 6px;
    border: 1px solid #1E2740;
    font-size: 13px;
  }
  .feed-time { color: #8892A4; font-size: 11px; }

  /* Sidebar */
  section[data-testid="stSidebar"] {
    background: #0B0F1A;
    border-right: 1px solid #1A2030;
  }

  /* Tabs */
  .stTabs [data-baseweb="tab-list"] { gap: 4px; }
  .stTabs [data-baseweb="tab"] {
    background: #141828; border-radius: 8px 8px 0 0;
    color: #8892A4; font-weight: 600; font-size: 13px;
    padding: 10px 20px;
  }
  .stTabs [aria-selected="true"] {
    background: #1A1F2E; color: #00C9A7;
    border-bottom: 2px solid #00C9A7;
  }

  /* Divider */
  hr { border-color: #1A2030; }

  /* Dataframe */
  .stDataFrame { background: #141828; }

  /* Walkthrough cards */
  .walk-card {
    background: #141828; border: 1px solid #232B3E;
    border-radius: 14px; padding: 20px 22px;
    margin-bottom: 14px;
  }
  .walk-card h4 { color: #00C9A7; margin-top: 0; font-size: 15px; }
  .walk-card p, .walk-card li { color: #B0B8C8; font-size: 13.5px; line-height: 1.7; }

  /* Badge */
  .badge {
    display: inline-block; padding: 3px 10px;
    border-radius: 20px; font-size: 11px; font-weight: 700;
    margin: 2px 3px;
  }
  .badge-teal  { background: rgba(0,201,167,.15); color: #00C9A7; border: 1px solid #00C9A7; }
  .badge-gold  { background: rgba(255,209,102,.15); color: #FFD166; border: 1px solid #FFD166; }
  .badge-blue  { background: rgba(17,138,178,.15); color: #118AB2; border: 1px solid #118AB2; }
  .badge-coral { background: rgba(239,71,111,.15); color: #EF476F; border: 1px solid #EF476F; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
# Session-state initialisation
# ══════════════════════════════════════════════════════════════════════════
def _init_state():
    if "leads" not in st.session_state:
        st.session_state.leads      = generate_leads(350)
        st.session_state.properties = generate_properties(120)
        st.session_state.transactions = generate_transactions(
            st.session_state.leads, st.session_state.properties
        )
        st.session_state.events        = []
        st.session_state.last_refresh  = datetime.now()
        st.session_state.auto_refresh  = True
        st.session_state.refresh_count = 0

_init_state()


# ══════════════════════════════════════════════════════════════════════════
# Sidebar
# ══════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🏢 RE Analytics")
    st.markdown("---")

    # Auto-refresh toggle
    st.session_state.auto_refresh = st.toggle(
        "⚡ Auto-Refresh (60s)", value=st.session_state.auto_refresh
    )
    if st.button("🔄 Refresh Now", use_container_width=True):
        st.session_state.leads = advance_leads(st.session_state.leads)
        st.session_state.properties = update_properties(
            st.session_state.properties, st.session_state.leads
        )
        st.session_state.transactions = generate_transactions(
            st.session_state.leads, st.session_state.properties
        )
        st.session_state.events = generate_activity_events(
            st.session_state.leads, st.session_state.events
        )
        st.session_state.last_refresh  = datetime.now()
        st.session_state.refresh_count += 1
        st.rerun()

    st.markdown("---")
    st.markdown("### 🔍 Filters")

    all_cities = ["All"] + sorted(st.session_state.leads["city"].unique().tolist())
    sel_city = st.selectbox("City", all_cities)

    all_sources = ["All"] + sorted(st.session_state.leads["lead_source"].unique().tolist())
    sel_source = st.selectbox("Lead Source", all_sources)

    all_agents = ["All"] + sorted(st.session_state.leads["assigned_agent"].unique().tolist())
    sel_agent = st.selectbox("Agent", all_agents)

    st.markdown("---")
    ts = st.session_state.last_refresh.strftime("%d %b %Y  %H:%M:%S")
    st.markdown(f"**Last Refresh:** `{ts}`")
    st.markdown(f"**Refresh #:** `{st.session_state.refresh_count}`")
    st.markdown("---")
    st.markdown(
        "<div style='font-size:11px;color:#555;text-align:center'>"
        "Real Estate Analytics v1.0<br>Simulated Live Data"
        "</div>", unsafe_allow_html=True
    )


# ══════════════════════════════════════════════════════════════════════════
# Apply filters
# ══════════════════════════════════════════════════════════════════════════
leads_f = st.session_state.leads.copy()
props_f = st.session_state.properties.copy()
txns_f  = st.session_state.transactions.copy()

if sel_city   != "All": leads_f = leads_f[leads_f["city"]           == sel_city]
if sel_source != "All": leads_f = leads_f[leads_f["lead_source"]    == sel_source]
if sel_agent  != "All": leads_f = leads_f[leads_f["assigned_agent"] == sel_agent]
if sel_city   != "All": props_f = props_f[props_f["city"]           == sel_city]

# Re-filter transactions based on filtered leads
if not txns_f.empty:
    txns_f = txns_f[txns_f["customer_id"].isin(leads_f["lead_id"])]

kpis       = compute_kpis(leads_f, props_f, txns_f)
funnel_df  = compute_funnel_data(leads_f)
trend_df   = compute_revenue_trend(txns_f)
city_df    = compute_city_metrics(leads_f, props_f)
agent_df   = compute_agent_performance(leads_f, txns_f)
alerts     = compute_alerts(kpis, leads_f)


# ══════════════════════════════════════════════════════════════════════════
# Header
# ══════════════════════════════════════════════════════════════════════════
st.markdown("""
<div style="background:linear-gradient(135deg,#0B1120 0%,#111827 100%);
     border:1px solid #1A2740;border-radius:16px;padding:20px 28px;margin-bottom:20px;">
  <div style="display:flex;align-items:center;gap:16px;">
    <div style="font-size:42px;">🏢</div>
    <div>
      <div style="font-size:22px;font-weight:800;color:#E8ECF0;letter-spacing:-.5px;">
        Real Estate Conversion Analytics
      </div>
      <div style="font-size:13px;color:#8892A4;margin-top:3px;">
        Live simulation dashboard · Tracks lead-to-move-in funnel performance
      </div>
    </div>
    <div style="margin-left:auto;text-align:right;">
      <div style="font-size:11px;color:#8892A4;">LIVE</div>
      <div style="width:8px;height:8px;border-radius:50%;background:#00C9A7;
           display:inline-block;animation:pulse 2s infinite;"></div>
    </div>
  </div>
</div>
<style>@keyframes pulse{0%,100%{opacity:1}50%{opacity:.4}}</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
# Tabs
# ══════════════════════════════════════════════════════════════════════════
tabs = st.tabs([
    "📊 Overview",
    "🔻 Funnel",
    "💰 Revenue",
    "🗺️ Regional",
    "🏠 Properties",
    "👤 Agents",
    "📡 Live Feed",
    "🚨 Alerts",
    "📖 Walkthrough",
])

# ══════════════════════════════════════════════════════════════════════════
# TAB 1 — Overview KPIs
# ══════════════════════════════════════════════════════════════════════════
with tabs[0]:
    st.markdown('<div class="section-title">Executive KPI Overview</div>', unsafe_allow_html=True)

    def kpi_card(label, value, delta="", neg=False):
        delta_class = "kpi-delta neg" if neg else "kpi-delta"
        return f"""
        <div class="kpi-card">
          <div class="kpi-label">{label}</div>
          <div class="kpi-value">{value}</div>
          {"<div class='" + delta_class + "'>" + delta + "</div>" if delta else ""}
        </div>"""

    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: st.markdown(kpi_card("Total Leads",     kpis["total_leads"],     f"↑ {kpis['new_today']} today"), unsafe_allow_html=True)
    with c2: st.markdown(kpi_card("Active Leads",    kpis["active_leads"],    "In pipeline"), unsafe_allow_html=True)
    with c3: st.markdown(kpi_card("Site Visits Today", kpis["visits_today"],  "↑ live"), unsafe_allow_html=True)
    with c4: st.markdown(kpi_card("Bookings Confirmed", kpis["bookings"],     "Confirmed"), unsafe_allow_html=True)
    with c5: st.markdown(kpi_card("Successful Move-Ins", kpis["moved_in"],    "Completed"), unsafe_allow_html=True)

    c6,c7,c8,c9 = st.columns(4)
    with c6: st.markdown(kpi_card("Conversion Rate", f"{kpis['conversion_rate']}%", "Lead→Move-In"), unsafe_allow_html=True)
    with c7: st.markdown(kpi_card("Revenue Generated", fmt_inr(kpis['revenue']), "Completed payments"), unsafe_allow_html=True)
    with c8: st.markdown(kpi_card("Available Properties", kpis["available_props"], "Ready to sell"), unsafe_allow_html=True)
    with c9: st.markdown(kpi_card("Occupancy Rate", f"{kpis['occupancy_rate']}%", "of total inventory"), unsafe_allow_html=True)

    st.markdown('<div class="section-title" style="margin-top:24px;">Gauges</div>', unsafe_allow_html=True)
    gc1, gc2, gc3 = st.columns(3)
    with gc1:
        st.caption("Occupancy Rate")
        st.plotly_chart(occupancy_gauge(kpis["occupancy_rate"]), use_container_width=True, key="occ_g")
    with gc2:
        st.caption("Conversion Rate")
        st.plotly_chart(conversion_rate_gauge(kpis["conversion_rate"]), use_container_width=True, key="conv_g")
    with gc3:
        st.caption("Lead Source Distribution")
        st.plotly_chart(lead_source_donut(leads_f), use_container_width=True, key="src_d")

    st.markdown('<div class="section-title">Cancellation Trend (30d)</div>', unsafe_allow_html=True)
    st.plotly_chart(cancellation_trend(leads_f), use_container_width=True, key="cancel_t")


# ══════════════════════════════════════════════════════════════════════════
# TAB 2 — Funnel
# ══════════════════════════════════════════════════════════════════════════
with tabs[1]:
    st.markdown('<div class="section-title">Conversion Funnel</div>', unsafe_allow_html=True)
    fc1, fc2 = st.columns([1.4, 1])
    with fc1:
        st.plotly_chart(funnel_chart(funnel_df), use_container_width=True, key="funnel_main")
    with fc2:
        st.markdown("**Stage Summary**")
        for _, row in funnel_df.iterrows():
            pct = row["conversion_pct"]
            bar_w = int(pct * 2)
            st.markdown(f"""
            <div style="margin-bottom:10px;">
              <div style="display:flex;justify-content:space-between;font-size:13px;">
                <span>{row['stage']}</span>
                <span style="color:#00C9A7;font-weight:700">{int(row['count'])} &nbsp; {pct:.1f}%</span>
              </div>
              <div style="background:#1A2535;height:6px;border-radius:4px;margin-top:4px;">
                <div style="background:#00C9A7;height:6px;border-radius:4px;width:{min(bar_w,200)}px;"></div>
              </div>
            </div>""", unsafe_allow_html=True)

    st.markdown('<div class="section-title">Drop-off Analysis</div>', unsafe_allow_html=True)
    st.dataframe(
        funnel_df[["stage","count","drop_off","conversion_pct"]]
          .rename(columns={"stage":"Stage","count":"Count",
                            "drop_off":"Drop-off","conversion_pct":"Conv %"}),
        use_container_width=True, hide_index=True
    )


# ══════════════════════════════════════════════════════════════════════════
# TAB 3 — Revenue
# ══════════════════════════════════════════════════════════════════════════
with tabs[2]:
    st.markdown('<div class="section-title">Revenue & Booking Trends</div>', unsafe_allow_html=True)
    st.plotly_chart(revenue_trend_chart(trend_df), use_container_width=True, key="rev_t")

    rc1, rc2 = st.columns(2)
    with rc1:
        st.markdown("**Payment Status Breakdown**")
        if not txns_f.empty:
            ps = txns_f["payment_status"].value_counts().reset_index()
            ps.columns = ["Status","Count"]
            st.dataframe(ps, use_container_width=True, hide_index=True)
        else:
            st.info("No transaction data for current filter.")
    with rc2:
        st.markdown("**Recent Transactions**")
        if not txns_f.empty:
            cols_show = ["transaction_id","property_id","final_price","payment_status","booking_date"]
            st.dataframe(
                txns_f[cols_show].sort_values("booking_date", ascending=False).head(10),
                use_container_width=True, hide_index=True
            )
        else:
            st.info("No transactions found.")


# ══════════════════════════════════════════════════════════════════════════
# TAB 4 — Regional
# ══════════════════════════════════════════════════════════════════════════
with tabs[3]:
    st.markdown('<div class="section-title">City-wise Performance</div>', unsafe_allow_html=True)
    st.plotly_chart(city_conversion_bar(city_df), use_container_width=True, key="city_bar")

    rg1, rg2 = st.columns(2)
    with rg1:
        st.markdown('<div class="section-title">Occupancy Heatmap</div>', unsafe_allow_html=True)
        st.plotly_chart(city_occupancy_heatmap(city_df, props_f), use_container_width=True, key="heat")
    with rg2:
        st.markdown('<div class="section-title">City Metrics Table</div>', unsafe_allow_html=True)
        disp = city_df[["city","total","moved_in","conversion","occ_rate"]].rename(columns={
            "city":"City","total":"Leads","moved_in":"Move-ins",
            "conversion":"Conv %","occ_rate":"Occ %"
        })
        st.dataframe(disp, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════
# TAB 5 — Properties
# ══════════════════════════════════════════════════════════════════════════
with tabs[4]:
    st.markdown('<div class="section-title">Property Analytics</div>', unsafe_allow_html=True)
    pa1, pa2 = st.columns(2)
    with pa1:
        st.caption("Property Status Distribution")
        st.plotly_chart(property_status_bar(props_f), use_container_width=True, key="prop_status")
    with pa2:
        st.caption("Preferred Property Types (Leads)")
        st.plotly_chart(property_type_donut(leads_f), use_container_width=True, key="prop_donut")

    st.markdown('<div class="section-title">Property Listings</div>', unsafe_allow_html=True)
    show_cols = ["property_id","property_name","city","property_type","price","status","occupancy","agent_name"]
    st.dataframe(
        props_f[show_cols].sort_values("price", ascending=False),
        use_container_width=True, hide_index=True
    )


# ══════════════════════════════════════════════════════════════════════════
# TAB 6 — Agents
# ══════════════════════════════════════════════════════════════════════════
with tabs[5]:
    st.markdown('<div class="section-title">Agent Performance</div>', unsafe_allow_html=True)
    ag1, ag2 = st.columns(2)
    with ag1:
        st.caption("Deals Closed vs Move-ins")
        st.plotly_chart(agent_performance_bar(agent_df), use_container_width=True, key="ag_bar")
    with ag2:
        st.caption("Revenue by Agent (₹ Lakhs)")
        st.plotly_chart(agent_revenue_bar(agent_df), use_container_width=True, key="ag_rev")

    st.markdown('<div class="section-title">Agent Leaderboard</div>', unsafe_allow_html=True)
    disp_ag = agent_df[["assigned_agent","total_leads","deals_closed","moved_in","conv_pct","revenue"]].rename(columns={
        "assigned_agent":"Agent","total_leads":"Leads","deals_closed":"Deals Closed",
        "moved_in":"Move-Ins","conv_pct":"Conv %","revenue":"Revenue (₹L)"
    })
    st.dataframe(disp_ag, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════
# TAB 7 — Live Feed
# ══════════════════════════════════════════════════════════════════════════
with tabs[6]:
    st.markdown('<div class="section-title">Live Activity Feed</div>', unsafe_allow_html=True)
    events_to_show = st.session_state.events[:30]
    if not events_to_show:
        st.info("Activity feed will populate on next refresh.")
    for ev in events_to_show:
        st.markdown(f"""
        <div class="feed-item">
          <span style="font-size:16px">{ev['icon']}</span>
          &nbsp; <strong>{ev['event']}</strong>
          <span style="float:right;color:#8892A4;font-size:11px">
            🕐 {ev['time']} &nbsp; 👤 {ev['agent']}
          </span>
        </div>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
# TAB 8 — Alerts
# ══════════════════════════════════════════════════════════════════════════
with tabs[7]:
    st.markdown('<div class="section-title">Alerts & Notifications</div>', unsafe_allow_html=True)
    for a in alerts:
        color = ALERT_COLORS.get(a["level"], "#8892A4")
        st.markdown(f"""
        <div class="alert-box" style="background:rgba(0,0,0,.2);border-left-color:{color};color:{color};">
          <strong>{a['level']}</strong> &nbsp; {a['msg']}
        </div>""", unsafe_allow_html=True)

    st.markdown('<div class="section-title" style="margin-top:20px;">Lead Status Overview</div>', unsafe_allow_html=True)
    status_counts = leads_f["status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Count"]
    st.dataframe(status_counts, use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════════
# TAB 9 — Walkthrough
# ══════════════════════════════════════════════════════════════════════════
with tabs[8]:
    st.markdown("""
    <div style="text-align:center;padding:20px 0 10px;">
      <div style="font-size:44px;margin-bottom:8px;">📖</div>
      <div style="font-size:24px;font-weight:800;color:#E8ECF0;">Dashboard Walkthrough</div>
      <div style="font-size:14px;color:#8892A4;margin-top:6px;">
        Everything you need to understand this Real Estate Analytics Dashboard
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Section 1: Overview ──────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-title">🎯 Project Objective</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="walk-card">
      <h4>What does this dashboard do?</h4>
      <p>
        This is a <strong style="color:#E8ECF0">Real Estate Conversion Analytics Dashboard</strong>
        that simulates a <em>live production environment</em> for a real estate business.
        It tracks how prospective home buyers move through the complete sales funnel —
        from the moment they are first captured as a lead, all the way to a successful move-in.
      </p>
      <p>
        The dashboard gives sales managers, directors, and executives a single pane of glass to:
      </p>
      <ul>
        <li>Monitor lead generation and funnel health in real time</li>
        <li>Track agent performance and identify top/bottom performers</li>
        <li>Understand regional demand patterns across 5 major Indian metros</li>
        <li>Watch revenue accumulation and booking velocity</li>
        <li>React to alerts such as low inventory or high cancellation rates</li>
      </ul>
    </div>
    """, unsafe_allow_html=True)

    # ── Section 2: Business Flow ─────────────────────────────────────────
    st.markdown('<div class="section-title">🔄 Customer Conversion Funnel</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="walk-card">
      <h4>6-Stage Funnel</h4>
      <p>Every customer follows this journey:</p>
      <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin:12px 0;">
        <span class="badge badge-teal">1. Lead Generated</span>
        <span style="color:#555">→</span>
        <span class="badge badge-blue">2. Contacted</span>
        <span style="color:#555">→</span>
        <span class="badge badge-gold">3. Site Visit Scheduled</span>
        <span style="color:#555">→</span>
        <span class="badge badge-gold">4. Negotiation</span>
        <span style="color:#555">→</span>
        <span class="badge badge-teal">5. Booking Confirmed</span>
        <span style="color:#555">→</span>
        <span class="badge badge-teal">6. Move-In Completed ✓</span>
      </div>
      <p>Leads can also exit the funnel at any stage via <span class="badge badge-coral">Cancelled</span> status.
      The funnel naturally narrows — not every lead converts, and the dashboard
      quantifies each stage's drop-off rate.</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Section 3: Dataset Simulation ───────────────────────────────────
    st.markdown('<div class="section-title">🗄️ Dataset Simulation (No Database)</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="walk-card">
      <h4>Three in-memory datasets power the entire dashboard</h4>
      <p>All data is generated dynamically using Python — no database, no external API.</p>
      <ul>
        <li>
          <strong style="color:#00C9A7">Leads Dataset</strong> — 350+ records with realistic attributes:
          customer name, age, city, budget (city-calibrated), preferred property type,
          lead source, funnel stage, assigned agent, and timestamps.
          <br><em style="color:#8892A4">Source: <code>data_generator.py → generate_leads()</code></em>
        </li>
        <li>
          <strong style="color:#FFD166">Properties Dataset</strong> — 120 listings with property name,
          city, type, price (calculated using city budget ranges × property type multipliers),
          current status, and occupancy %.
          <br><em style="color:#8892A4">Source: <code>data_generator.py → generate_properties()</code></em>
        </li>
        <li>
          <strong style="color:#118AB2">Transactions Dataset</strong> — Auto-generated for all Booked
          and Moved-In leads, linking customers to properties with booking amounts,
          final prices, payment status, and move-in dates.
          <br><em style="color:#8892A4">Source: <code>data_generator.py → generate_transactions()</code></em>
        </li>
      </ul>
    </div>
    """, unsafe_allow_html=True)

    # ── Section 4: Live Simulation ───────────────────────────────────────
    st.markdown('<div class="section-title">⚡ Live Simulation Logic</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="walk-card">
      <h4>How the "live" simulation works</h4>
      <p>On every refresh (manual or auto every 60 seconds), the simulation engine runs:</p>
      <ul>
        <li>
          <strong style="color:#00C9A7">Lead Progression</strong> — Each active lead has a
          stage-specific probability of advancing (20% for New Lead, 18% for Contacted, etc.)
          or being cancelled. This creates realistic funnel attrition.
        </li>
        <li>
          <strong style="color:#FFD166">New Lead Injection</strong> — 2–6 fresh leads arrive
          per refresh, simulating continuous marketing activity.
        </li>
        <li>
          <strong style="color:#118AB2">Property Sync</strong> — Available properties get
          updated to Occupied as more leads complete Move-In, reducing inventory naturally.
        </li>
        <li>
          <strong style="color:#EF476F">Activity Events</strong> — Real-time events are logged
          for every lead status change and displayed in the Live Feed tab.
        </li>
      </ul>
      <p style="margin-top:10px;">
        <strong>Continuity is maintained via <code>st.session_state</code></strong> — the datasets
        persist between re-renders, so the simulation doesn't reset on every interaction.
      </p>
      <p><em style="color:#8892A4">Source: <code>simulation_engine.py</code></em></p>
    </div>
    """, unsafe_allow_html=True)

    # ── Section 5: KPI Logic ─────────────────────────────────────────────
    st.markdown('<div class="section-title">📐 KPI Definitions & Logic</div>', unsafe_allow_html=True)
    kpi_rows = [
        ("Total Leads",          "Count of all lead records regardless of stage"),
        ("Active Leads",         "Leads in Contacted + Visit Scheduled + Negotiation stages"),
        ("Site Visits Today",    "Leads that moved to 'Visit Scheduled' with today's timestamp"),
        ("Bookings Confirmed",   "Count of leads in 'Booked' status"),
        ("Successful Move-Ins",  "Count of leads in 'Moved In' status"),
        ("Conversion Rate %",    "Moved-In ÷ Total Leads × 100"),
        ("Revenue Generated",    "Sum of final_price for Completed payment transactions (₹ Lakhs)"),
        ("Available Properties", "Count of properties with 'Available' status"),
        ("Occupancy Rate %",     "Occupied properties ÷ Total properties × 100"),
    ]
    col_k, col_v = st.columns([1, 2])
    for k, v in kpi_rows:
        with col_k:
            st.markdown(f"<div style='background:#141828;border-radius:8px;padding:8px 12px;"
                        f"margin-bottom:6px;font-weight:600;color:#00C9A7;font-size:13px'>{k}</div>",
                        unsafe_allow_html=True)
        with col_v:
            st.markdown(f"<div style='background:#0F1320;border-radius:8px;padding:8px 12px;"
                        f"margin-bottom:6px;color:#B0B8C8;font-size:13px'>{v}</div>",
                        unsafe_allow_html=True)

    # ── Section 6: Charts ────────────────────────────────────────────────
    st.markdown('<div class="section-title">📊 Charts & Visualizations</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="walk-card">
      <h4>Chart inventory</h4>
      <ul>
        <li><strong style="color:#00C9A7">Funnel Chart</strong> (Funnel tab) — Shows absolute counts
            and % of initial at each conversion stage. Highlights biggest drop-off points.</li>
        <li><strong style="color:#FFD166">Revenue + Booking Trend</strong> (Revenue tab) — Dual-axis
            chart combining a filled area line (revenue) with bar overlay (booking count) over 30 days.</li>
        <li><strong style="color:#118AB2">City Conversion Bar</strong> (Regional tab) — Grouped bars
            comparing Total Leads vs Booked vs Moved-In per city.</li>
        <li><strong style="color:#EF476F">Occupancy Heatmap</strong> (Regional tab) — City × Property-Type
            grid showing average occupancy %, surfacing supply gaps.</li>
        <li><strong style="color:#00C9A7">Occupancy Gauge</strong> (Overview tab) — Animated dial
            with colour-coded thresholds (green < 70%, amber < 85%, red ≥ 85%).</li>
        <li><strong style="color:#FFD166">Conversion Rate Gauge</strong> (Overview tab) — Mirrors
            occupancy gauge logic for the lead-to-move-in conversion rate.</li>
        <li><strong style="color:#118AB2">Property Status Bar</strong> (Properties tab) — Counts
            per status category using a colour-coded bar chart.</li>
        <li><strong style="color:#EF476F">Property Type Donut</strong> (Properties tab) — Lead
            demand distribution across Apartment, Villa, Studio, Duplex, Penthouse.</li>
        <li><strong style="color:#00C9A7">Agent Performance Bar</strong> (Agents tab) — Horizontal
            overlay bar comparing Deals Closed vs Move-Ins per agent.</li>
        <li><strong style="color:#FFD166">Agent Revenue Bar</strong> (Agents tab) — Horizontal bar
            with gradient colour scale showing revenue contribution per agent.</li>
        <li><strong style="color:#EF476F">Cancellation Trend</strong> (Overview tab) — 30-day
            filled area sparkline showing daily cancellation volume.</li>
      </ul>
    </div>
    """, unsafe_allow_html=True)

    # ── Section 7: Tabs Guide ────────────────────────────────────────────
    st.markdown('<div class="section-title">🗂️ Navigation Guide</div>', unsafe_allow_html=True)
    tab_guide = [
        ("📊 Overview",    "9 KPI metric cards + 3 gauges + source donut + cancellation trend"),
        ("🔻 Funnel",      "Funnel chart + stage bars + drop-off table"),
        ("💰 Revenue",     "Dual-axis revenue/booking trend + payment breakdown + recent transactions"),
        ("🗺️ Regional",   "City bar chart + occupancy heatmap + city metrics table"),
        ("🏠 Properties",  "Status distribution + property type demand + full property listing"),
        ("👤 Agents",      "Performance overlay bar + revenue bar + full leaderboard"),
        ("📡 Live Feed",   "Real-time event stream with timestamps and agent attribution"),
        ("🚨 Alerts",      "Auto-generated alerts with severity levels + lead status summary"),
        ("📖 Walkthrough", "This page — complete guide to the dashboard"),
    ]
    for tab_name, description in tab_guide:
        st.markdown(f"""
        <div style="display:flex;gap:16px;background:#141828;border-radius:10px;
             padding:10px 16px;margin-bottom:6px;border:1px solid #1E2740;">
          <div style="font-weight:700;color:#00C9A7;min-width:140px;font-size:13px">{tab_name}</div>
          <div style="color:#B0B8C8;font-size:13px">{description}</div>
        </div>""", unsafe_allow_html=True)

    # ── Section 8: Filters & Controls ───────────────────────────────────
    st.markdown('<div class="section-title">🔧 Filters & Controls</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="walk-card">
      <h4>Sidebar controls</h4>
      <ul>
        <li><strong style="color:#00C9A7">Auto-Refresh Toggle</strong> — Turns on/off the
            60-second automatic simulation cycle. When ON, the dashboard advances the
            simulation and re-renders all charts.</li>
        <li><strong style="color:#FFD166">Refresh Now</strong> — Immediately runs one
            simulation cycle regardless of the toggle state.</li>
        <li><strong style="color:#118AB2">City Filter</strong> — Scopes all charts and KPIs
            to a specific metro: Chennai, Bangalore, Hyderabad, Mumbai, or Pune.</li>
        <li><strong style="color:#EF476F">Lead Source Filter</strong> — Filter by acquisition
            channel: Website, Instagram, Facebook, Referral, Walk-In, Google Ads.</li>
        <li><strong style="color:#00C9A7">Agent Filter</strong> — Isolate one agent's
            entire book of business across all charts and KPIs.</li>
      </ul>
      <p style="margin-top:8px;">All filters are applied simultaneously and affect every tab.</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Section 9: Tech Stack ────────────────────────────────────────────
    st.markdown('<div class="section-title">🛠️ Technologies Used</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="walk-card">
      <h4>Python stack</h4>
      <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:12px;">
        <span class="badge badge-teal">Streamlit</span>
        <span class="badge badge-blue">Plotly</span>
        <span class="badge badge-gold">Pandas</span>
        <span class="badge badge-gold">NumPy</span>
        <span class="badge badge-coral">Faker</span>
      </div>
      <ul>
        <li><strong style="color:#00C9A7">Streamlit</strong> — App framework, session state,
            sidebar, tabs, metric widgets, dataframes, auto-rerun</li>
        <li><strong style="color:#118AB2">Plotly</strong> — All interactive charts:
            Funnel, Scatter/Line, Bar, Pie, Heatmap, Indicator (Gauge)</li>
        <li><strong style="color:#FFD166">Pandas & NumPy</strong> — Data generation,
            aggregation, filtering, time-series calculations</li>
        <li><strong style="color:#EF476F">Faker (en_IN locale)</strong> — Realistic Indian
            names for customers and agents</li>
      </ul>
      <h4 style="margin-top:14px;">Project file structure</h4>
      <pre style="background:#0B0F1A;padding:12px;border-radius:8px;
           font-size:12px;color:#B0B8C8;border:1px solid #1A2030;">
project/
├── app.py                 ← Main Streamlit application
├── data_generator.py      ← Initial dataset generation
├── simulation_engine.py   ← Live simulation logic
├── kpi_logic.py           ← KPI computation functions
├── charts.py              ← All Plotly chart builders
├── utils.py               ← Formatting, alerts, helpers
└── requirements.txt       ← Python dependencies
      </pre>
    </div>
    """, unsafe_allow_html=True)

    # ── Section 10: Quick Start ──────────────────────────────────────────
    st.markdown('<div class="section-title">🚀 Quick Start</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="walk-card">
      <h4>Run locally in 3 steps</h4>
      <pre style="background:#0B0F1A;padding:12px;border-radius:8px;
           font-size:13px;color:#B0B8C8;border:1px solid #1A2030;">
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the dashboard
streamlit run app.py

# 3. Open in browser
# Streamlit will automatically open http://localhost:8501
      </pre>
      <p style="margin-top:12px;">
        <strong>Tip:</strong> Use the <span class="badge badge-teal">Refresh Now</span> button
        in the sidebar to immediately simulate a new data cycle without waiting 60 seconds.
      </p>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
# Auto-refresh logic
# ══════════════════════════════════════════════════════════════════════════
if st.session_state.auto_refresh:
    elapsed = (datetime.now() - st.session_state.last_refresh).total_seconds()
    remaining = max(0, 60 - int(elapsed))

    with st.sidebar:
        st.markdown(f"""
        <div style="background:#0B1120;border:1px solid #1A2740;border-radius:8px;
             padding:8px 12px;margin-top:8px;text-align:center;">
          <div style="font-size:11px;color:#8892A4">Next refresh in</div>
          <div style="font-size:22px;font-weight:800;color:#00C9A7">{remaining}s</div>
        </div>""", unsafe_allow_html=True)

    if elapsed >= 60:
        st.session_state.leads = advance_leads(st.session_state.leads)
        st.session_state.properties = update_properties(
            st.session_state.properties, st.session_state.leads
        )
        st.session_state.transactions = generate_transactions(
            st.session_state.leads, st.session_state.properties
        )
        st.session_state.events = generate_activity_events(
            st.session_state.leads, st.session_state.events
        )
        st.session_state.last_refresh  = datetime.now()
        st.session_state.refresh_count += 1
        st.rerun()

    time.sleep(1)
    st.rerun()
