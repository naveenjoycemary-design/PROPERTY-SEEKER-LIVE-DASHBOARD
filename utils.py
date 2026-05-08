"""
utils.py
Utility helpers: formatting, alert generation, sidebar config.
"""

import pandas as pd
from datetime import datetime


def fmt_inr(value: float, decimals: int = 1) -> str:
    """Format a float as Indian Rupee Lakhs string."""
    if value >= 100:
        return f"₹{value/100:.1f} Cr"
    return f"₹{value:.{decimals}f} L"


def compute_alerts(kpis: dict, leads_df: pd.DataFrame) -> list[dict]:
    """Return a list of alert dicts based on current KPIs."""
    alerts = []

    if kpis["available_props"] < 15:
        alerts.append({
            "level": "🔴 CRITICAL",
            "msg":   f"Low inventory! Only {kpis['available_props']} properties available.",
        })

    cancel_rate = (
        (leads_df["status"] == "Cancelled").sum() / len(leads_df) * 100
        if len(leads_df) else 0
    )
    if cancel_rate > 12:
        alerts.append({
            "level": "🟠 WARNING",
            "msg":   f"High cancellation rate: {cancel_rate:.1f}% of leads cancelled.",
        })

    if kpis["occupancy_rate"] >= 85:
        alerts.append({
            "level": "🟡 NOTICE",
            "msg":   f"Occupancy at {kpis['occupancy_rate']}% — near capacity.",
        })

    if kpis["revenue"] >= 5000:
        alerts.append({
            "level": "🟢 MILESTONE",
            "msg":   f"Revenue milestone reached: {fmt_inr(kpis['revenue'])}!",
        })

    if kpis["conversion_rate"] < 5:
        alerts.append({
            "level": "🟠 WARNING",
            "msg":   f"Conversion rate is low at {kpis['conversion_rate']}%.",
        })

    if not alerts:
        alerts.append({
            "level": "🟢 ALL CLEAR",
            "msg":   "No critical alerts at this time. Operations running smoothly.",
        })

    return alerts


ALERT_COLORS = {
    "🔴 CRITICAL":  "#EF476F",
    "🟠 WARNING":   "#F8961E",
    "🟡 NOTICE":    "#FFD166",
    "🟢 MILESTONE": "#00C9A7",
    "🟢 ALL CLEAR": "#00C9A7",
}
