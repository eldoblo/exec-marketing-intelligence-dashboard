"""Tools the assistant can call. Each one reads mock connectors only."""

from __future__ import annotations

from datetime import timedelta

import pandas as pd

from emi.catalog import SEVERITY_ORDER, STATUS_ORDER
from emi.connectors import Hub
from emi.format import STATUS_LABEL, fmt_date, fmt_delta, fmt_value, versus_goal
from emi.kpis import Metric, rag, scorecard
from emi.narrative import reading
from emi.scope import Scope
from emi.store import Store

TOOL_NAMES = ("scorecard", "demand", "acquisition", "media", "competitors", "risks")


def run_tools(names: tuple[str, ...], hub: Hub, store: Store, scope: Scope) -> dict:
    runners = {
        "scorecard": lambda: tool_scorecard(store, scope),
        "demand": lambda: tool_demand(hub, scope),
        "acquisition": lambda: tool_acquisition(hub, scope),
        "media": lambda: tool_media(hub, scope),
        "competitors": lambda: tool_competitors(hub, store, scope),
        "risks": lambda: tool_risks(hub, scope),
    }
    return {name: runners[name]() for name in names}


def metric_payload(metric: Metric) -> dict:
    return {
        "key": metric.key,
        "label": metric.label,
        "unit": metric.unit,
        "actual": metric.actual,
        "target": metric.target,
        "status": metric.status,
        "status_label": STATUS_LABEL[metric.status],
        "actual_fmt": fmt_value(metric.unit, metric.actual),
        "target_fmt": fmt_value(metric.unit, metric.target),
        "versus": versus_goal(metric.actual, metric.target, metric.higher_is_better),
        "wow": None if metric.wow is None else metric.wow,
        "wow_fmt": fmt_delta(metric.unit, metric.wow),
        "higher_is_better": metric.higher_is_better,
    }


def tool_scorecard(store: Store, scope: Scope) -> dict:
    frame = store.weekly(scope)
    history = store.history(scope)
    metrics = scorecard(frame, history)
    weeks = int(frame["week_start"].nunique()) if not frame.empty else 0
    return {
        "rows": [metric_payload(metric) for metric in metrics],
        "reading": reading(metrics, _risk_dicts(store.risks(scope))),
        "weeks": weeks,
        "brands": sorted(frame["brand"].unique()) if not frame.empty else [],
        "markets": sorted(frame["market"].unique()) if not frame.empty else [],
    }


def tool_demand(hub: Hub, scope: Scope) -> dict:
    frames = hub.marketo.fetch(scope)
    weekly = frames["performance"]
    campaigns = frames["campaigns"]
    if weekly.empty:
        return {"empty": True}
    sends = int(weekly["sends"].sum())
    clicks = int(weekly["clicks"].sum())
    opens = int(weekly["opens"].sum())
    leads = int(weekly["leads"].sum())
    mqls = int(weekly["mqls"].sum())
    sqls = int(weekly["sqls"].sum())
    ctr = clicks / sends if sends else 0
    target = float((weekly["email_ctr_target"] * weekly["sends"]).sum() / sends) if sends else 0
    campaign_rows = []
    if not campaigns.empty:
        ordered = campaigns.sort_values("sends", ascending=False).head(5)
        for _, row in ordered.iterrows():
            campaign_rows.append(
                {
                    "name": row["name"],
                    "market": row["market"],
                    "program_type": row["program_type"],
                    "status": row["status"],
                    "sends": int(row["sends"]),
                    "ctr": float(row["clicks"] / row["sends"]) if row["sends"] else 0,
                    "mqls": int(row["mqls"]),
                }
            )
    return {
        "empty": False,
        "leads": leads,
        "mqls": mqls,
        "sqls": sqls,
        "mql_rate": mqls / leads if leads else 0,
        "sql_rate": sqls / mqls if mqls else 0,
        "sends": sends,
        "opens": opens,
        "clicks": clicks,
        "open_rate": opens / sends if sends else 0,
        "ctr": ctr,
        "ctr_target": target,
        "ctr_status": rag(ctr, target, True) if target else "watch",
        "campaigns": campaign_rows,
    }


def tool_acquisition(hub: Hub, scope: Scope) -> dict:
    frames = hub.adjust.fetch(scope)
    weekly = frames["performance"]
    channels = frames["channels"]
    if weekly.empty:
        return {"empty": True}
    installs = int(weekly["installs"].sum())
    installs_target = int(weekly["installs_target"].sum())
    paid = int(weekly["paid_installs"].sum())
    spend = float(weekly["spend"].sum())
    cpi = spend / paid if paid else 0
    cpi_target = float((weekly["cpi_target"] * weekly["paid_installs"]).sum() / paid) if paid else 0
    onboarded = int(weekly["onboarded"].sum())
    transacting = int(weekly["transacting"].sum())
    o2t = transacting / onboarded if onboarded else 0
    o2t_target = float((weekly["o2t_target"] * weekly["onboarded"]).sum() / onboarded) if onboarded else 0
    d7 = int(weekly["d7_retained"].sum()) / installs if installs else 0
    d1 = int(weekly["d1_retained"].sum()) / installs if installs else 0
    d30 = int(weekly["d30_retained"].sum()) / installs if installs else 0
    d7_target = float((weekly["d7_target"] * weekly["installs"]).sum() / installs) if installs else 0
    channel_rows = []
    if not channels.empty:
        grouped = channels.groupby("channel", as_index=False).sum(numeric_only=True)
        grouped = grouped.sort_values("installs", ascending=False)
        for _, row in grouped.iterrows():
            channel_paid = row["installs"] if row["channel"] != "Organic" else 0
            channel_cpi = (row["spend"] / row["installs"]) if row["channel"] != "Organic" and row["installs"] else None
            onboard = row["onboarded"]
            channel_rows.append(
                {
                    "channel": row["channel"],
                    "installs": int(row["installs"]),
                    "spend": float(row["spend"]),
                    "cpi": None if channel_cpi is None else float(channel_cpi),
                    "d7": float(row["d7_retained"] / row["installs"]) if row["installs"] else 0,
                    "o2t": float(row["transacting"] / onboard) if onboard else 0,
                    "events": int(row["inapp_events"]),
                }
            )
    return {
        "empty": False,
        "installs": installs,
        "installs_target": installs_target,
        "installs_status": rag(installs, installs_target, True),
        "cpi": cpi,
        "cpi_target": cpi_target,
        "cpi_status": rag(cpi, cpi_target, False) if cpi_target else "watch",
        "d1": d1,
        "d7": d7,
        "d30": d30,
        "d7_target": d7_target,
        "d7_status": rag(d7, d7_target, True) if d7_target else "watch",
        "onboarded": onboarded,
        "transacting": transacting,
        "o2t": o2t,
        "o2t_target": o2t_target,
        "o2t_status": rag(o2t, o2t_target, True) if o2t_target else "watch",
        "events": int(weekly["inapp_events"].sum()),
        "channels": channel_rows,
    }


def tool_media(hub: Hub, scope: Scope) -> dict:
    frames = hub.meltwater.fetch(scope)
    coverage = frames["coverage"]
    outlets = frames["outlets"]
    if coverage.empty:
        return {"empty": True}
    mentions = int(coverage["mentions"].sum())
    mentions_target = int(coverage["mentions_target"].sum())
    sentiment = float((coverage["positive"].sum() - coverage["negative"].sum()) / mentions * 100) if mentions else 0
    sentiment_target = float((coverage["sentiment_target"] * coverage["mentions"]).sum() / mentions) if mentions else 0
    sov_block = _sov_block(coverage)
    outlet_rows = []
    if not outlets.empty:
        grouped = outlets.groupby("outlet", as_index=False).agg(mentions=("mentions", "sum"), sentiment=("sentiment", "mean"))
        grouped = grouped.sort_values("mentions", ascending=False).head(5)
        for _, row in grouped.iterrows():
            outlet_rows.append(
                {"outlet": row["outlet"], "mentions": int(row["mentions"]), "sentiment": float(row["sentiment"])}
            )
    return {
        "empty": False,
        "mentions": mentions,
        "mentions_target": mentions_target,
        "mentions_status": rag(mentions, mentions_target, True) if mentions_target else "watch",
        "sentiment": sentiment,
        "sentiment_target": sentiment_target,
        "sentiment_status": rag(sentiment, sentiment_target, True) if sentiment_target else "watch",
        "sov": sov_block,
        "outlets": outlet_rows,
    }


def _sov_block(coverage: pd.DataFrame) -> dict:
    brands = coverage["brand"].nunique()
    markets = coverage["market"].nunique()
    if brands == 1 and markets == 1:
        weight = coverage["mentions"].sum()
        actual = float((coverage["sov"] * coverage["mentions"]).sum() / weight) if weight else 0
        target = float((coverage["sov_target"] * coverage["mentions"]).sum() / weight) if weight else 0
        return {
            "kind": "single",
            "actual": actual,
            "target": target,
            "status": rag(actual, target, True) if target else "watch",
        }
    rows = []
    group_cols = ["brand", "market"] if brands > 1 and markets > 1 else (["brand"] if brands > 1 else ["market"])
    for keys, part in coverage.groupby(group_cols):
        if not isinstance(keys, tuple):
            keys = (keys,)
        weight = part["mentions"].sum()
        actual = float((part["sov"] * part["mentions"]).sum() / weight) if weight else 0
        label = " · ".join(str(key) for key in keys)
        rows.append({"label": label, "sov": actual, "mentions": int(weight)})
    rows.sort(key=lambda item: item["sov"], reverse=True)
    return {"kind": "split", "rows": rows[:8]}


def tool_competitors(hub: Hub, store: Store, scope: Scope) -> dict:
    frames = hub.competitors.fetch(scope)
    moves = frames["moves"]
    note = "Moves inside the selected dates."
    if moves.empty:
        widened = Scope(
            brands=scope.brands,
            markets=scope.markets,
            start=scope.start - timedelta(days=28),
            end=scope.end,
        )
        moves = hub.competitors.fetch(widened)["moves"]
        note = "No move fell in the exact window. Showing the prior four weeks as well."
    move_rows = []
    if not moves.empty:
        ordered = moves.sort_values("week_start", ascending=False).head(6)
        for _, row in ordered.iterrows():
            move_rows.append(
                {
                    "competitor": row["competitor"],
                    "market": row["market"],
                    "week": fmt_date(row["week_start"]),
                    "kind": row["kind"],
                    "headline": row["headline"],
                }
            )
    sov = frames["sov"]
    summary = []
    if not sov.empty:
        grouped = sov.groupby(["competitor", "market"], as_index=False).agg(
            sov=("sov", "mean"),
            posts=("social_posts", "sum"),
            engagement=("social_engagement", "sum"),
        )
        grouped = grouped.sort_values(["market", "sov"], ascending=[True, False])
        for _, row in grouped.iterrows():
            summary.append(
                {
                    "competitor": row["competitor"],
                    "market": row["market"],
                    "sov": float(row["sov"]),
                    "posts": int(row["posts"]),
                    "engagement": int(row["engagement"]),
                }
            )
    return {"note": note, "moves": move_rows, "summary": summary}


def tool_risks(hub: Hub, scope: Scope) -> dict:
    frame = hub.compliance.fetch(scope)["risks"]
    items = _risk_dicts(frame)
    items.sort(key=lambda item: (STATUS_ORDER.get(item["status"], 9), SEVERITY_ORDER.get(item["severity"], 9)))
    open_count = sum(1 for item in items if item["status"] != "Cleared")
    return {"items": items, "open_count": open_count}


def _risk_dicts(frame: pd.DataFrame) -> list[dict]:
    if frame is None or frame.empty:
        return []
    rows = []
    for _, row in frame.iterrows():
        rows.append(
            {
                "risk_id": row["risk_id"],
                "brand": row["brand"],
                "market": row["market"],
                "domain": row["domain"],
                "severity": row["severity"],
                "status": row["status"],
                "title": row["title"],
                "summary": row["summary"],
            }
        )
    return rows
