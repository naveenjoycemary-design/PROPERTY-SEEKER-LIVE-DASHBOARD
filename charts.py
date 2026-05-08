"""
charts.py
All Plotly chart builders for the dashboard.
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# ── Color palette ──────────────────────────────────────────────────────────
TEAL   = "#00C9A7"
GOLD   = "#FFD166"
CORAL  = "#EF476F"
BLUE   = "#118AB2"
PURPLE = "#7B5EA7"
DARK   = "#0E1117"
CARD   = "#1A1F2E"
TEXT   = "#E8ECF0"

CITY_COLORS  = [TEAL, GOLD, CORAL, BLUE, PURPLE]
FUNNEL_COLORS = ["#00C9A7", "#06A77D", "#057A55", "#EF476F", "#FFD166", "#118AB2"]


def funnel_chart(funnel_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure(go.Funnel(
        y=funnel_df["stage"].tolist(),
        x=funnel_df["count"].tolist(),
        textinfo="value+percent initial",
        marker=dict(color=FUNNEL_COLORS,
                    line=dict(width=2, color=DARK)),
        connector=dict(line=dict(color=CARD, width=3)),
        textfont=dict(color=TEXT, size=13),
    ))
    fig.update_layout(
        paper_bgcolor=DARK, plot_bgcolor=DARK,
        font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=380,
    )
    return fig


def revenue_trend_chart(trend_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    if not trend_df.empty:
        fig.add_trace(go.Scatter(
            x=trend_df["date"], y=trend_df["revenue"],
            mode="lines+markers",
            name="Revenue (₹L)",
            line=dict(color=TEAL, width=2.5),
            fill="tozeroy",
            fillcolor="rgba(0,201,167,0.12)",
            marker=dict(size=5),
        ))
        fig.add_trace(go.Bar(
            x=trend_df["date"], y=trend_df["bookings"],
            name="Bookings",
            yaxis="y2",
            marker_color=GOLD,
            opacity=0.55,
        ))
    fig.update_layout(
        paper_bgcolor=DARK, plot_bgcolor=DARK,
        font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=340,
        yaxis=dict(title="Revenue (₹ Lakhs)", gridcolor="#232B3E"),
        yaxis2=dict(title="Bookings", overlaying="y", side="right"),
        legend=dict(bgcolor=CARD, bordercolor="#333"),
        hovermode="x unified",
    )
    return fig


def city_conversion_bar(city_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=city_df["city"], y=city_df["total"],
        name="Total Leads", marker_color=BLUE, opacity=0.75,
    ))
    fig.add_trace(go.Bar(
        x=city_df["city"], y=city_df["moved_in"],
        name="Moved In", marker_color=TEAL,
    ))
    fig.add_trace(go.Bar(
        x=city_df["city"], y=city_df["booked"],
        name="Booked", marker_color=GOLD,
    ))
    fig.update_layout(
        barmode="group",
        paper_bgcolor=DARK, plot_bgcolor=DARK,
        font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=320,
        yaxis=dict(gridcolor="#232B3E"),
        legend=dict(bgcolor=CARD),
    )
    return fig


def occupancy_gauge(rate: float) -> go.Figure:
    color = TEAL if rate < 70 else GOLD if rate < 85 else CORAL
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=rate,
        delta={"reference": 75, "valueformat": ".1f"},
        number={"suffix": "%", "font": {"size": 36, "color": TEXT}},
        gauge=dict(
            axis=dict(range=[0, 100], tickcolor=TEXT),
            bar=dict(color=color),
            bgcolor=CARD,
            bordercolor=CARD,
            steps=[
                dict(range=[0, 50],  color="#1A2535"),
                dict(range=[50, 75], color="#1E3040"),
                dict(range=[75, 100],color="#1E2D20"),
            ],
            threshold=dict(line=dict(color=CORAL, width=3), value=85),
        ),
    ))
    fig.update_layout(
        paper_bgcolor=DARK, font=dict(color=TEXT),
        margin=dict(l=20, r=20, t=30, b=10),
        height=240,
    )
    return fig


def property_type_donut(leads_df: pd.DataFrame) -> go.Figure:
    counts = leads_df["preferred_property_type"].value_counts().reset_index()
    counts.columns = ["type", "count"]
    fig = px.pie(
        counts, names="type", values="count",
        hole=0.55,
        color_discrete_sequence=[TEAL, GOLD, CORAL, BLUE, PURPLE],
    )
    fig.update_traces(textfont_color=TEXT, textinfo="percent+label")
    fig.update_layout(
        paper_bgcolor=DARK, font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=280,
        showlegend=False,
    )
    return fig


def lead_source_donut(leads_df: pd.DataFrame) -> go.Figure:
    counts = leads_df["lead_source"].value_counts().reset_index()
    counts.columns = ["source", "count"]
    fig = px.pie(
        counts, names="source", values="count",
        hole=0.55,
        color_discrete_sequence=[BLUE, TEAL, GOLD, CORAL, PURPLE, "#F8961E"],
    )
    fig.update_traces(textfont_color=TEXT, textinfo="percent+label")
    fig.update_layout(
        paper_bgcolor=DARK, font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=280,
        showlegend=False,
    )
    return fig


def property_status_bar(properties_df: pd.DataFrame) -> go.Figure:
    counts = properties_df["status"].value_counts().reset_index()
    counts.columns = ["status", "count"]
    color_map = {
        "Available":   TEAL,
        "Occupied":    GOLD,
        "Reserved":    BLUE,
        "Sold":        CORAL,
        "Maintenance": PURPLE,
    }
    colors = [color_map.get(s, BLUE) for s in counts["status"]]
    fig = go.Figure(go.Bar(
        x=counts["status"], y=counts["count"],
        marker_color=colors,
        text=counts["count"],
        textposition="outside",
        textfont=dict(color=TEXT),
    ))
    fig.update_layout(
        paper_bgcolor=DARK, plot_bgcolor=DARK,
        font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=280,
        yaxis=dict(gridcolor="#232B3E"),
    )
    return fig


def agent_performance_bar(agent_df: pd.DataFrame) -> go.Figure:
    top10 = agent_df.head(10).sort_values("deals_closed")
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=top10["assigned_agent"], x=top10["deals_closed"],
        orientation="h", name="Deals Closed",
        marker_color=TEAL,
    ))
    fig.add_trace(go.Bar(
        y=top10["assigned_agent"], x=top10["moved_in"],
        orientation="h", name="Moved In",
        marker_color=GOLD,
    ))
    fig.update_layout(
        barmode="overlay",
        paper_bgcolor=DARK, plot_bgcolor=DARK,
        font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=340,
        xaxis=dict(gridcolor="#232B3E"),
        legend=dict(bgcolor=CARD),
    )
    return fig


def agent_revenue_bar(agent_df: pd.DataFrame) -> go.Figure:
    top10 = agent_df.head(10).sort_values("revenue")
    fig = go.Figure(go.Bar(
        y=top10["assigned_agent"],
        x=top10["revenue"],
        orientation="h",
        marker=dict(
            color=top10["revenue"],
            colorscale=[[0, BLUE], [0.5, TEAL], [1, GOLD]],
        ),
        text=[f"₹{v:,.0f}L" for v in top10["revenue"]],
        textposition="outside",
        textfont=dict(color=TEXT, size=11),
    ))
    fig.update_layout(
        paper_bgcolor=DARK, plot_bgcolor=DARK,
        font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=340,
        xaxis=dict(gridcolor="#232B3E", title="Revenue (₹ Lakhs)"),
    )
    return fig


def city_occupancy_heatmap(city_df: pd.DataFrame,
                            properties_df: pd.DataFrame) -> go.Figure:
    pivot = properties_df.groupby(["city", "property_type"])["occupancy"].mean().unstack(fill_value=0)
    fig = go.Figure(go.Heatmap(
        z=pivot.values,
        x=pivot.columns.tolist(),
        y=pivot.index.tolist(),
        colorscale=[[0, DARK], [0.5, BLUE], [1, TEAL]],
        text=pivot.values.round(0).astype(int),
        texttemplate="%{text}%",
        textfont=dict(color=TEXT, size=11),
        hoverongaps=False,
    ))
    fig.update_layout(
        paper_bgcolor=DARK, font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=30, b=10),
        height=280,
        xaxis=dict(title="Property Type"),
        yaxis=dict(title="City"),
    )
    return fig


def conversion_rate_gauge(rate: float) -> go.Figure:
    color = CORAL if rate < 5 else GOLD if rate < 10 else TEAL
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=rate,
        number={"suffix": "%", "font": {"size": 32, "color": TEXT}},
        gauge=dict(
            axis=dict(range=[0, 25], tickcolor=TEXT),
            bar=dict(color=color),
            bgcolor=CARD,
            bordercolor=CARD,
            steps=[
                dict(range=[0, 5],   color="#1A2535"),
                dict(range=[5, 15],  color="#1E3040"),
                dict(range=[15, 25], color="#1E2D20"),
            ],
        ),
    ))
    fig.update_layout(
        paper_bgcolor=DARK, font=dict(color=TEXT),
        margin=dict(l=20, r=20, t=30, b=10),
        height=200,
    )
    return fig


def cancellation_trend(leads_df: pd.DataFrame) -> go.Figure:
    """Daily cancellations sparkline."""
    df = leads_df[leads_df["status"] == "Cancelled"].copy()
    df["date"] = pd.to_datetime(df["last_updated"]).dt.date
    daily = df.groupby("date").size().reset_index(name="cancellations")
    daily = daily.sort_values("date").tail(30)
    fig = go.Figure(go.Scatter(
        x=daily["date"], y=daily["cancellations"],
        mode="lines+markers",
        line=dict(color=CORAL, width=2),
        fill="tozeroy",
        fillcolor="rgba(239,71,111,0.12)",
    ))
    fig.update_layout(
        paper_bgcolor=DARK, plot_bgcolor=DARK,
        font=dict(color=TEXT, family="Segoe UI"),
        margin=dict(l=10, r=10, t=10, b=10),
        height=200,
        yaxis=dict(gridcolor="#232B3E"),
    )
    return fig
