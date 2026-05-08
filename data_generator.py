"""
data_generator.py
Generates initial realistic datasets for the Real Estate Dashboard.
"""

import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
import random

fake = Faker('en_IN')

# ── Constants ──────────────────────────────────────────────────────────────
CITIES = ["Chennai", "Bangalore", "Hyderabad", "Mumbai", "Pune"]
PROPERTY_TYPES = ["Apartment", "Villa", "Studio", "Duplex", "Penthouse"]
LEAD_SOURCES = ["Website", "Instagram", "Facebook", "Referral", "Walk-In", "Google Ads"]
LEAD_STATUSES = ["New Lead", "Contacted", "Visit Scheduled", "Negotiation", "Booked", "Moved In", "Cancelled"]
PROPERTY_STATUSES = ["Available", "Reserved", "Sold", "Occupied", "Maintenance"]
PAYMENT_STATUSES = ["Pending", "Partial", "Completed"]

AGENTS = [
    "Ramesh Kumar", "Priya Nair", "Arun Sharma", "Deepa Menon",
    "Karthik Reddy", "Sunitha Rao", "Vijay Patel", "Ananya Singh",
    "Mohammed Ali", "Lakshmi Iyer"
]

# City-wise budget ranges (INR in lakhs)
CITY_BUDGET = {
    "Mumbai":    (80, 500),
    "Bangalore": (50, 350),
    "Hyderabad": (40, 280),
    "Pune":      (35, 220),
    "Chennai":   (30, 200),
}

# Property type price multipliers
PROPERTY_PRICE_MULT = {
    "Studio":    0.6,
    "Apartment": 1.0,
    "Duplex":    1.4,
    "Villa":     2.0,
    "Penthouse": 2.8,
}


def generate_leads(n: int = 350) -> pd.DataFrame:
    """Generate n realistic leads."""
    now = datetime.now()
    rows = []
    status_weights = [0.15, 0.22, 0.18, 0.15, 0.12, 0.10, 0.08]  # realistic funnel shape

    for i in range(1, n + 1):
        city = random.choice(CITIES)
        low, high = CITY_BUDGET[city]
        budget = round(random.uniform(low, high), 1)
        status = random.choices(LEAD_STATUSES, weights=status_weights, k=1)[0]
        created = now - timedelta(days=random.randint(1, 180),
                                   hours=random.randint(0, 23),
                                   minutes=random.randint(0, 59))
        # last_updated closer to now for later-stage leads
        stage_idx = LEAD_STATUSES.index(status)
        delta_days = max(0, random.randint(0, 30 - stage_idx * 4))
        last_updated = now - timedelta(days=delta_days,
                                        hours=random.randint(0, 23))
        rows.append({
            "lead_id":               f"LD{i:04d}",
            "customer_name":         fake.name(),
            "age":                   random.randint(24, 58),
            "city":                  city,
            "budget":                budget,
            "preferred_property_type": random.choice(PROPERTY_TYPES),
            "lead_source":           random.choice(LEAD_SOURCES),
            "status":                status,
            "assigned_agent":        random.choice(AGENTS),
            "created_time":          created,
            "last_updated":          last_updated,
        })
    return pd.DataFrame(rows)


def generate_properties(n: int = 120) -> pd.DataFrame:
    """Generate n realistic property listings."""
    now = datetime.now()
    rows = []
    prop_status_weights = [0.35, 0.15, 0.20, 0.25, 0.05]

    for i in range(1, n + 1):
        city = random.choice(CITIES)
        ptype = random.choice(PROPERTY_TYPES)
        low, high = CITY_BUDGET[city]
        base_price = round(random.uniform(low, high) * PROPERTY_PRICE_MULT[ptype], 1)
        status = random.choices(PROPERTY_STATUSES, weights=prop_status_weights, k=1)[0]
        occupancy = (
            random.randint(75, 100) if status == "Occupied"
            else random.randint(0, 40)   if status == "Available"
            else random.randint(40, 75)
        )
        rows.append({
            "property_id":    f"PR{i:04d}",
            "property_name":  f"{fake.last_name()} {ptype} {random.randint(1, 9)}",
            "city":           city,
            "property_type":  ptype,
            "price":          base_price,
            "status":         status,
            "occupancy":      occupancy,
            "agent_name":     random.choice(AGENTS),
            "listing_date":   (now - timedelta(days=random.randint(10, 365))).date(),
        })
    return pd.DataFrame(rows)


def generate_transactions(leads_df: pd.DataFrame,
                           properties_df: pd.DataFrame) -> pd.DataFrame:
    """Generate transactions for Booked / Moved In leads."""
    booked = leads_df[leads_df["status"].isin(["Booked", "Moved In"])].copy()
    avail_props = properties_df[properties_df["status"].isin(
        ["Reserved", "Sold", "Occupied"])].copy()

    rows = []
    prop_pool = avail_props["property_id"].tolist()
    random.shuffle(prop_pool)

    for idx, (_, lead) in enumerate(booked.iterrows()):
        prop_id = prop_pool[idx % len(prop_pool)] if prop_pool else "PR0001"
        prop_row = properties_df[properties_df["property_id"] == prop_id]
        final_price = (float(prop_row["price"].iloc[0])
                       if not prop_row.empty else lead["budget"])
        booking_amount = round(final_price * random.uniform(0.05, 0.15), 1)
        booking_date = lead["last_updated"] - timedelta(days=random.randint(1, 15))
        move_in_date = (booking_date + timedelta(days=random.randint(15, 60))
                        if lead["status"] == "Moved In" else None)
        pay_status = ("Completed" if lead["status"] == "Moved In"
                      else random.choice(["Pending", "Partial"]))
        rows.append({
            "transaction_id":  f"TX{idx + 1:04d}",
            "customer_id":     lead["lead_id"],
            "property_id":     prop_id,
            "booking_amount":  booking_amount,
            "final_price":     final_price,
            "payment_status":  pay_status,
            "booking_date":    booking_date.date(),
            "move_in_date":    move_in_date.date() if move_in_date else None,
        })
    return pd.DataFrame(rows)
