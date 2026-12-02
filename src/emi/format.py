"""Display formatters shared by the dashboard and the agent."""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd

STATUS_LABEL = {
    "on_track": "On track",
    "watch": "Watch",
    "off_track": "Off track",
}


def fmt_date(value) -> str:
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, pd.Timestamp):
        value = value.date()
    if isinstance(value, date):
        return f"{value.day} {value.strftime('%b %Y')}"
    return str(value)


def fmt_value(unit: str, value: float | None) -> str:
    if value is None:
        return "n/a"
    if unit == "count":
        return f"{value:,.0f}"
    if unit in {"rate", "share"}:
        return f"{value * 100:.1f}%"
    if unit == "money":
        return f"${value:,.2f}"
    if unit == "index":
        return f"{value:.0f}"
    return f"{value:,.2f}"


def fmt_delta(unit: str, delta: float | None) -> str:
    if delta is None:
        return "no prior week"
    if unit in {"rate", "share"}:
        return f"{delta * 100:+.1f} pp vs prior week"
    if unit == "money":
        return f"{delta:+.2f} USD vs prior week"
    if unit == "index":
        return f"{delta:+.0f} vs prior week"
    return f"{delta:+,.0f} vs prior week"


def versus_goal(actual: float, target: float, higher_is_better: bool) -> str:
    if target == 0:
        return "no goal seeded"
    if higher_is_better:
        return f"{actual / target * 100:.0f}% of goal"
    gap = (actual - target) / target * 100
    if gap <= 0:
        return f"{abs(gap):.0f}% under the cost goal"
    return f"{gap:.0f}% over the cost goal"


def achievement(actual: float, target: float, higher_is_better: bool) -> float:
    if target == 0:
        return 0.0
    if higher_is_better:
        return actual / target
    if actual == 0:
        return 1.0
    return target / actual
