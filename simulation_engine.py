"""
simulation_engine.py
Handles live simulation updates — advances leads, adds new ones,
updates properties, and logs activity events.
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from faker import Faker
from zoneinfo import ZoneInfo

fake = Faker('en_IN')

from data_generator import (
    CITIES, PROPERTY_TYPES, LEAD_SOURCES, AGENTS,
    CITY_BUDGET, PROPERTY_PRICE_MULT, PROPERTY_STATUSES
)

FUNNEL_ORDER = [
    "New Lead", "Contacted", "Visit Scheduled",
    "Negotiation", "Booked", "Moved In"
]


def _next_status(current: str) -> str:
    """Advance a lead one step in the funnel."""
    if current in FUNNEL_ORDER:
        idx = FUNNEL_ORDER.index(current)
        if idx < len(FUNNEL_ORDER) - 1:
            return FUNNEL_ORDER[idx + 1]
    return current


def advance_leads(leads_df: pd.DataFrame) -> pd.DataFrame:
    """
    Simulate funnel progression:
    - Some New/Contacted leads advance
    - Some leads get cancelled
    - A few new leads are injected
    """
    df = leads_df.copy()
    now = datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)

    # Advance probabilities by stage
    advance_prob = {
        "New Lead":       0.20,
        "Contacted":      0.18,
        "Visit Scheduled":0.15,
        "Negotiation":    0.12,
        "Booked":         0.10,
    }
    cancel_prob = {
        "New Lead":       0.04,
        "Contacted":      0.03,
        "Visit Scheduled":0.03,
        "Negotiation":    0.05,
        "Booked":         0.02,
    }

    for idx in df.index:
        status = df.at[idx, "status"]
        if status in ("Moved In", "Cancelled"):
            continue
        r = random.random()
        if r < cancel_prob.get(status, 0):
            df.at[idx, "status"] = "Cancelled"
            df.at[idx, "last_updated"] = now
        elif r < cancel_prob.get(status, 0) + advance_prob.get(status, 0):
            df.at[idx, "status"] = _next_status(status)
            df.at[idx, "last_updated"] = now

    # Inject 2-6 new leads each refresh
    new_count = random.randint(2, 6)
    new_rows = []
    max_id = int(df["lead_id"].str[2:].astype(int).max()) + 1
    for i in range(new_count):
        city = random.choice(CITIES)
        low, high = CITY_BUDGET[city]
        new_rows.append({
            "lead_id":                f"LD{max_id + i:04d}",
            "customer_name":          fake.name(),
            "age":                    random.randint(24, 58),
            "city":                   city,
            "budget":                 round(random.uniform(low, high), 1),
            "preferred_property_type": random.choice(PROPERTY_TYPES),
            "lead_source":            random.choice(LEAD_SOURCES),
            "status":                 "New Lead",
            "assigned_agent":         random.choice(AGENTS),
            "created_time":           now,
            "last_updated":           now,
        })
    df = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
    return df


def update_properties(properties_df: pd.DataFrame,
                       leads_df: pd.DataFrame) -> pd.DataFrame:
    """Sync property statuses with lead funnel outcomes."""
    df = properties_df.copy()
    booked_count = int((leads_df["status"] == "Booked").sum())
    moved_in_count = int((leads_df["status"] == "Moved In").sum())

    total = len(df)
    # Recalculate available and occupied proportionally
    target_occupied = min(int(moved_in_count / max(len(leads_df), 1) * total * 1.2), total - 5)
    target_occupied = max(target_occupied, 10)

    current_occupied = int((df["status"] == "Occupied").sum())
    diff = target_occupied - current_occupied

    if diff > 0:
        avail_idx = df[df["status"] == "Available"].index.tolist()
        to_occupy = random.sample(avail_idx, min(diff, len(avail_idx)))
        df.loc[to_occupy, "status"] = "Occupied"
        df.loc[to_occupy, "occupancy"] = [random.randint(80, 100) for _ in to_occupy]

    # Randomly flip a few to maintenance
    occ_idx = df[df["status"] == "Occupied"].index.tolist()
    if len(occ_idx) > 5:
        flip = random.sample(occ_idx, random.randint(0, 2))
        df.loc[flip, "status"] = "Maintenance"

    return df


def generate_activity_events(leads_df: pd.DataFrame,
                               existing_events: list) -> list:
    """Generate new live activity events based on recent lead changes."""
    now = datetime.now(ZoneInfo("Asia/Kolkata")).replace(tzinfo=None)
    events = existing_events[-50:] if len(existing_events) > 50 else existing_events

    recent = leads_df[
        leads_df["last_updated"] >= (now - timedelta(minutes=2))
    ].copy()

    event_map = {
        "New Lead":       ("🟢", "New lead registered"),
        "Contacted":      ("📞", "Lead contacted by agent"),
        "Visit Scheduled":("📅", "Site visit scheduled"),
        "Negotiation":    ("💬", "Negotiation started"),
        "Booked":         ("✅", "Booking confirmed"),
        "Moved In":       ("🏠", "Move-in completed"),
        "Cancelled":      ("❌", "Lead cancelled"),
    }

    new_events = []
    for _, row in recent.iterrows():
        icon, label = event_map.get(row["status"], ("ℹ️", "Status updated"))
        new_events.append({
            "time":    now.strftime("%H:%M:%S"),
            "icon":    icon,
            "event":   f"{label} — {row['customer_name']} ({row['city']})",
            "agent":   row["assigned_agent"],
            "status":  row["status"],
        })

    # Always add at least 1 synthetic event so the feed feels alive
    if not new_events:
        sample = leads_df.sample(1).iloc[0]
        icon, label = random.choice(list(event_map.values()))
        new_events.append({
            "time":  now.strftime("%H:%M:%S"),
            "icon":  icon,
            "event": f"{label} — {sample['customer_name']} ({sample['city']})",
            "agent": sample["assigned_agent"],
            "status": sample["status"],
        })

    return new_events + events
