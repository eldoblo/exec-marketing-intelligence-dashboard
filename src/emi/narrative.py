"""Short readings shared by the overview and the assistant.

The wording describes the synthetic series in view. It does not describe a
real market outcome.
"""

from __future__ import annotations

from emi.format import STATUS_LABEL, fmt_value, versus_goal
from emi.kpis import Metric


def reading(metrics: list[Metric], risks: list[dict] | None = None) -> list[str]:
    if not metrics:
        return []
    ranked = sorted(metrics, key=lambda item: _achievement(item))
    worst = ranked[0]
    best = ranked[-1]
    lines = [
        (
            f"{worst.label} is {STATUS_LABEL[worst.status].lower()} at "
            f"{fmt_value(worst.unit, worst.actual)} versus a goal of "
            f"{fmt_value(worst.unit, worst.target)} ({versus_goal(worst.actual, worst.target, worst.higher_is_better)})."
        )
    ]
    if best.key != worst.key:
        lines.append(
            f"The strongest seeded KPI in this view is {best.label}, "
            f"{versus_goal(best.actual, best.target, best.higher_is_better)}."
        )
    if risks:
        open_items = [item for item in risks if item.get("status") != "Cleared"]
        open_items.sort(key=lambda item: ({"high": 0, "medium": 1, "low": 2}.get(item["severity"], 9), item["title"]))
        if open_items:
            top = open_items[0]
            lines.append(
                f"Open {top['domain'].lower()} item: {top['title']} "
                f"({top['status'].lower()}, {top['severity']}). {top['summary']}"
            )
    return lines


def _achievement(metric: Metric) -> float:
    from emi.format import achievement

    return achievement(metric.actual, metric.target, metric.higher_is_better)
