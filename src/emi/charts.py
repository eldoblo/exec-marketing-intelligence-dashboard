"""Plotly figures. Colours stay in the desk palette."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from emi.branding import label_brand
from emi.catalog import BRAND_COLORS

_INK = "#1c1915"
_GOAL = "#8f4d32"
_GRID = "#efe8dc"
_AXIS = "#e3dacb"
_MUTED = ("#1f4b6e", "#1f6f66", "#c46b3a", "#5c564c", "#8f4d32", "#7d8b74")


def _fit_y(fig: go.Figure) -> None:
    """Keep both the actual and the goal inside the frame."""
    values: list[float] = []
    for trace in fig.data:
        raw_y = getattr(trace, "y", None)
        if raw_y is None:
            continue
        for raw in list(raw_y):
            try:
                number = float(raw)
            except (TypeError, ValueError):
                continue
            if number == number:
                values.append(number)
    if len(values) < 2:
        return
    low, high = min(values), max(values)
    span = high - low
    if span == 0:
        span = max(abs(high) * 0.08, 1.0)
    fig.update_yaxes(range=[low - span * 0.35, high + span * 0.25])


def _style(fig: go.Figure, height: int = 320) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=4, r=8, t=56, b=8),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Outfit, Inter, sans-serif", color=_INK, size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
        title=dict(font=dict(size=16)),
    )
    fig.update_xaxes(showgrid=False, linecolor=_AXIS, tickfont=dict(size=11))
    fig.update_yaxes(gridcolor=_GRID, zeroline=False, tickfont=dict(size=11))
    return fig


def line_vs_goal(frame: pd.DataFrame, actual: str, target: str, title: str) -> go.Figure:
    fig = go.Figure()
    if frame.empty:
        fig.update_layout(title=title)
        return _style(fig)
    working = frame.copy()
    if working["brand"].nunique() == 1 and working["market"].nunique() == 1:
        grouped = working.groupby("week_start", as_index=False)[[actual, target]].sum().sort_values("week_start")
        fig.add_trace(go.Scatter(x=grouped["week_start"], y=grouped[actual], name="Actual", mode="lines+markers", line=dict(color=_INK, width=2.4)))
        fig.add_trace(go.Scatter(x=grouped["week_start"], y=grouped[target], name="Goal", mode="lines", line=dict(color=_GOAL, width=2, dash="dash")))
    else:
        key = "brand" if working["brand"].nunique() > 1 else "market"
        for index, (name, part) in enumerate(working.groupby(key)):
            part = part.groupby("week_start", as_index=False)[actual].sum().sort_values("week_start")
            color = BRAND_COLORS.get(name, _MUTED[index % len(_MUTED)])
            fig.add_trace(
                go.Scatter(
                    x=part["week_start"],
                    y=part[actual],
                    name=label_brand(str(name)) if key == "brand" else str(name),
                    mode="lines",
                    line=dict(color=color, width=2.2),
                )
            )
    fig.update_layout(title=title)
    fig.update_xaxes(tickformat="%d %b %y")
    fig = _style(fig)
    _fit_y(fig)
    return fig


def funnel(leads: int, mqls: int, sqls: int) -> go.Figure:
    fig = go.Figure(
        go.Funnel(
            y=["Leads", "MQLs", "SQLs"],
            x=[leads, mqls, sqls],
            textinfo="value+percent initial",
            marker={"color": ["#1f4b6e", "#1f6f66", "#c46b3a"]},
        )
    )
    fig.update_layout(title="Demand funnel")
    return _style(fig, height=300)


def horizontal_bars(labels: list[str], values: list[float], title: str, suffix: str = "") -> go.Figure:
    fig = go.Figure(
        go.Bar(
            y=labels,
            x=values,
            orientation="h",
            marker_color="#1f4b6e",
            text=[f"{value:,.0f}{suffix}" if suffix != "%" else f"{value:.1f}%" for value in values],
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.update_layout(title=title, yaxis=dict(autorange="reversed"))
    return _style(fig, height=max(260, 46 * len(labels) + 80))


def sov_bars(labels: list[str], values: list[float], title: str = "Share of voice") -> go.Figure:
    colors = []
    for label in labels:
        colors.append(BRAND_COLORS.get(label, "#c4b8a5"))
    fig = go.Figure(
        go.Bar(
            y=labels,
            x=[value * 100 for value in values],
            orientation="h",
            marker_color=colors,
            text=[f"{value * 100:.1f}%" for value in values],
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.update_layout(title=title, xaxis_title="Share of voice %", yaxis=dict(autorange="reversed"))
    return _style(fig, height=max(260, 42 * max(len(labels), 1) + 90))


def stacked_sentiment(frame: pd.DataFrame) -> go.Figure:
    grouped = frame.groupby("week_start", as_index=False)[["positive", "neutral", "negative"]].sum().sort_values("week_start")
    fig = go.Figure()
    fig.add_bar(x=grouped["week_start"], y=grouped["positive"], name="Positive", marker_color="#1f6b45")
    fig.add_bar(x=grouped["week_start"], y=grouped["neutral"], name="Neutral", marker_color="#d9d0c1")
    fig.add_bar(x=grouped["week_start"], y=grouped["negative"], name="Negative", marker_color="#8e2f2f")
    fig.update_xaxes(tickformat="%d %b %y")
    fig.update_layout(barmode="stack", title="Mentions by tone")
    return _style(fig)
