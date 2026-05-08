"""
kpi_logic.py
Computes all KPIs from the current in-memory datasets.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def compute_kpis(leads_df: pd.DataFrame,
                  properties_df: pd.DataFrame,
                  transactions_df: pd.DataFrame) -> dict:
    """Return a dictionary of all dashboard KPIs."""
    now = datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)
    today = now.date()

    total_leads     = len(leads_df)
    active_statuses = ["Contacted", "Visit Scheduled", "Negotiation"]
    active_leads    = int((leads_df["status"].isin(active_statuses)).sum())

    # Site visits today — leads that moved to Visit Scheduled today
    visits_today = int(
        (
            (leads_df["status"] == "Visit Scheduled") &
            (pd.to_datetime(leads_df["last_updated"]).dt.date == today)
        ).sum()
    )

    bookings      = int((leads_df["status"] == "Booked").sum())
    moved_in      = int((leads_df["status"] == "Moved In").sum())
    cancelled     = int((leads_df["status"] == "Cancelled").sum())
    new_today     = int(
        (pd.to_datetime(leads_df["created_time"]).dt.date == today).sum()
    )

    conversion_rate = round(moved_in / total_leads * 100, 1) if total_leads else 0.0

    revenue = 0.0
    if not transactions_df.empty:
        completed = transactions_df[transactions_df["payment_status"] == "Completed"]
        revenue = float(completed["final_price"].sum())

    # Properties
    available   = int((properties_df["status"] == "Available").sum())
    occupied    = int((properties_df["status"] == "Occupied").sum())
    total_props = len(properties_df)
    occ_rate    = round(occupied / total_props * 100, 1) if total_props else 0.0

    return {
        "total_leads":      total_leads,
        "active_leads":     active_leads,
        "visits_today":     visits_today,
        "bookings":         bookings,
        "moved_in":         moved_in,
        "cancelled":        cancelled,
        "new_today":        new_today,
        "conversion_rate":  conversion_rate,
        "revenue":          revenue,
        "available_props":  available,
        "occupied_props":   occupied,
        "total_props":      total_props,
        "occupancy_rate":   occ_rate,
    }


def compute_funnel_data(leads_df: pd.DataFrame) -> pd.DataFrame:
    """Return properly ordered cumulative funnel data."""

    order = [
        "New Lead",
        "Contacted",
        "Visit Scheduled",
        "Negotiation",
        "Booked",
        "Moved In"
    ]

    # Stage hierarchy
    stage_rank = {
        "New Lead": 0,
        "Contacted": 1,
        "Visit Scheduled": 2,
        "Negotiation": 3,
        "Booked": 4,
        "Moved In": 5,
        "Cancelled": -1
    }

    # Map status ranks
    leads_df = leads_df.copy()
    leads_df["stage_rank"] = leads_df["status"].map(stage_rank)

    funnel_counts = []

    # cumulative funnel logic
    for i, stage in enumerate(order):
        count = (leads_df["stage_rank"] >= i).sum()
        funnel_counts.append(count)

    df = pd.DataFrame({
        "stage": order,
        "count": funnel_counts
    })

    # Proper drop-off
    df["drop_off"] = (
        df["count"] - df["count"].shift(-1)
    ).fillna(0).astype(int)

    # Proper conversion %
    top = df["count"].iloc[0]

    df["conversion_pct"] = (
        df["count"] / top * 100
    ).round(1)

    return df


def compute_revenue_trend(transactions_df: pd.DataFrame,
                            days: int = 30) -> pd.DataFrame:
    """Return daily revenue for trend chart."""
    if transactions_df.empty:
        return pd.DataFrame(columns=["date", "revenue", "bookings"])

    df = transactions_df.copy()
    df["booking_date"] = pd.to_datetime(df["booking_date"])
    cutoff = datetime.now() - timedelta(days=days)
    df = df[df["booking_date"] >= cutoff]

    daily = (
        df.groupby(df["booking_date"].dt.date)
          .agg(revenue=("final_price", "sum"),
               bookings=("transaction_id", "count"))
          .reset_index()
          .rename(columns={"booking_date": "date"})
          .sort_values("date")
    )
    return daily


def compute_city_metrics(leads_df: pd.DataFrame,
                          properties_df: pd.DataFrame) -> pd.DataFrame:
    """City-wise conversion and occupancy metrics."""
    lead_grp = (
        leads_df.groupby("city")
                .agg(total=("lead_id", "count"),
                     moved_in=("status", lambda x: (x == "Moved In").sum()),
                     booked=("status", lambda x: (x == "Booked").sum()))
                .reset_index()
    )
    lead_grp["conversion"] = (lead_grp["moved_in"] / lead_grp["total"] * 100).round(1)

    prop_grp = (
        properties_df.groupby("city")
                     .agg(available=("status", lambda x: (x == "Available").sum()),
                          occupied=("status",  lambda x: (x == "Occupied").sum()),
                          total_props=("property_id", "count"))
                     .reset_index()
    )
    prop_grp["occ_rate"] = (prop_grp["occupied"] / prop_grp["total_props"] * 100).round(1)

    return lead_grp.merge(prop_grp, on="city", how="left")


def compute_agent_performance(leads_df: pd.DataFrame,
                               transactions_df: pd.DataFrame) -> pd.DataFrame:
    """Agent-level KPIs."""
    lead_grp = (
        leads_df.groupby("assigned_agent")
                .agg(total_leads=("lead_id", "count"),
                     booked=("status", lambda x: (x == "Booked").sum()),
                     moved_in=("status", lambda x: (x == "Moved In").sum()),
                     cancelled=("status", lambda x: (x == "Cancelled").sum()))
                .reset_index()
    )
    lead_grp["deals_closed"] = lead_grp["booked"] + lead_grp["moved_in"]
    lead_grp["conv_pct"] = (
        lead_grp["moved_in"] / lead_grp["total_leads"] * 100
    ).round(1)

    if not transactions_df.empty:
        tx_grp = (
            transactions_df.merge(
                leads_df[["lead_id", "assigned_agent"]],
                left_on="customer_id", right_on="lead_id", how="left"
            )
            .groupby("assigned_agent")
            .agg(revenue=("final_price", "sum"))
            .reset_index()
        )
        lead_grp = lead_grp.merge(tx_grp, on="assigned_agent", how="left")
        lead_grp["revenue"] = lead_grp["revenue"].fillna(0)
    else:
        lead_grp["revenue"] = 0.0

    return lead_grp.sort_values("deals_closed", ascending=False)
