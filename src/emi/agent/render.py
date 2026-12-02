"""Template answers. Every number comes from a tool payload."""

from __future__ import annotations

from emi.agent.parse import Plan
from emi.branding import scrub
from emi.catalog import AS_OF, DISCLAIMER
from emi.format import STATUS_LABEL, fmt_date, fmt_value

_CLOCK = (
    f"Demo clock {fmt_date(AS_OF)}. Words like \"this quarter\" use that clock, "
    "not the date on the machine running the demo."
)


def render(plan: Plan, results: dict) -> str:
    if plan.is_report:
        text = _report(plan, results)
    else:
        text = _brief(plan, results)
    return scrub(text)


def _brief(plan: Plan, results: dict) -> str:
    blocks = [
        DISCLAIMER,
        "",
        f"**{plan.scope.label()} · {plan.period_label}**",
        "",
        _intro(plan, results),
        "",
    ]
    order = [name for name in ("scorecard", "demand", "acquisition", "media", "competitors", "risks") if name in results]
    for name in order:
        compact = plan.focus == "scorecard" and name in {"competitors", "risks"}
        blocks.append(_section(name, results[name], compact=compact))
        blocks.append("")
    blocks.append(_footnote(plan))
    return "\n".join(blocks).strip() + "\n"


def _report(plan: Plan, results: dict) -> str:
    span_days = (plan.scope.end - plan.scope.start).days
    title = "One-page weekly brief" if span_days <= 7 else "Executive brief"
    blocks = [
        f"# {title}",
        "",
        f"**{plan.scope.label()} · {plan.period_label}**",
        "",
        DISCLAIMER,
        "",
        "## Scorecard vs goal",
        "",
        _section("scorecard", results.get("scorecard", {}), compact=False),
        "",
        "## Demand",
        "",
        _section("demand", results.get("demand", {}), compact=False),
        "",
        "## Acquisition",
        "",
        _section("acquisition", results.get("acquisition", {}), compact=False),
        "",
        "## Reputation",
        "",
        _section("media", results.get("media", {}), compact=False),
        "",
        "## Competitors",
        "",
        _section("competitors", results.get("competitors", {}), compact=True),
        "",
        "## Compliance and risk",
        "",
        _section("risks", results.get("risks", {}), compact=False),
        "",
        "## Notes",
        "",
        "New customers are the first revenue event in the synthetic app funnel: onboarded users who go on to transact. "
        "Campaign rows are program extracts and do not tie out to the weekly email totals, which include always-on sends.",
        "",
        _footnote(plan),
    ]
    return "\n".join(blocks).strip() + "\n"


def _intro(plan: Plan, results: dict) -> str:
    if plan.focus == "competitors":
        return "Competitor notes below are fictional placeholders from the seeded log, summarised for the markets in view."
    if plan.focus == "risks":
        return "This is the seeded ad-claim, regulatory and brand-safety register for the selection. The items are fictional."
    if plan.focus == "media":
        return "Reputation figures come from the mock Meltwater connector: mentions, sentiment and share of voice."
    if plan.focus == "acquisition":
        return "Acquisition figures come from the mock Adjust connector. Blended CPI is paid installs only."
    if plan.focus == "demand":
        return "Demand figures come from the mock Marketo connector: funnel counts and email performance."
    if plan.focus in {"scorecard", "overview", "mixed"}:
        return (
            "The table compares seeded actuals with seeded goals. "
            "On track means at least 97% of the goal, watch means at least 90%, and off track is below that. "
            "For cost per install, lower than the goal is better, and the same bands are applied to the inverse."
        )
    return "Here is the seeded view for the selection."


def _section(name: str, payload: dict, *, compact: bool) -> str:
    if not payload or payload.get("empty"):
        return "_No seeded rows for this section in the current selection._"
    if name == "scorecard":
        return _scorecard(payload)
    if name == "demand":
        return _demand(payload, compact=compact)
    if name == "acquisition":
        return _acquisition(payload, compact=compact)
    if name == "media":
        return _media(payload, compact=compact)
    if name == "competitors":
        return _competitors(payload, compact=compact)
    if name == "risks":
        return _risks(payload, compact=compact)
    return ""


def _scorecard(payload: dict) -> str:
    rows = payload.get("rows") or []
    if not rows:
        return "_No scorecard rows._"
    weeks = payload.get("weeks") or 0
    week_line = "One seeded week." if weeks == 1 else f"{weeks} seeded weeks."
    lines = [
        week_line,
        "",
        "| KPI | Actual | Goal | Status | Vs prior week |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['label']} | {row['actual_fmt']} | {row['target_fmt']} | {row['status_label']} | {row['wow_fmt']} |"
        )
    reading = payload.get("reading") or []
    if len(reading) > 1:
        lines.append("")
        lines.append("**Reading**")
        for line in reading:
            lines.append(f"- {line}")
    return "\n".join(lines)


def _demand(payload: dict, *, compact: bool) -> str:
    status = STATUS_LABEL.get(payload["ctr_status"], payload["ctr_status"])
    text = (
        f"Leads {payload['leads']:,}, MQLs {payload['mqls']:,} "
        f"({payload['mql_rate'] * 100:.0f}% of leads), SQLs {payload['sqls']:,} "
        f"({payload['sql_rate'] * 100:.0f}% of MQLs). "
        f"Email sent {payload['sends']:,}, open rate {payload['open_rate'] * 100:.1f}%, "
        f"CTR {payload['ctr'] * 100:.1f}% versus a goal of {payload['ctr_target'] * 100:.1f}% ({status.lower()})."
    )
    lines = [text]
    campaigns = payload.get("campaigns") or []
    if campaigns and not compact:
        lines.append("")
        lines.append("Largest programs overlapping the window:")
        for row in campaigns[:4]:
            lines.append(
                f"- {row['name']} ({row['program_type']}, {row['status']}, {row['market']}): "
                f"{row['sends']:,} sends, CTR {row['ctr'] * 100:.1f}%, {row['mqls']:,} MQLs."
            )
    return "\n".join(lines)


def _acquisition(payload: dict, *, compact: bool) -> str:
    text = (
        f"Installs {payload['installs']:,} versus a goal of {payload['installs_target']:,} "
        f"({STATUS_LABEL[payload['installs_status']].lower()}). "
        f"Blended paid CPI {fmt_value('money', payload['cpi'])} versus {fmt_value('money', payload['cpi_target'])} "
        f"({STATUS_LABEL[payload['cpi_status']].lower()}). "
        f"Retention D1 / D7 / D30 is {payload['d1'] * 100:.1f}% / {payload['d7'] * 100:.1f}% / {payload['d30'] * 100:.1f}%. "
        f"D7 versus a goal of {payload['d7_target'] * 100:.1f}% ({STATUS_LABEL[payload['d7_status']].lower()}). "
        f"Onboarded {payload['onboarded']:,}, of which {payload['transacting']:,} transacted "
        f"({payload['o2t'] * 100:.1f}% versus a goal of {payload['o2t_target'] * 100:.1f}%, "
        f"{STATUS_LABEL[payload['o2t_status']].lower()}). "
        f"In-app events {payload['events']:,}."
    )
    lines = [text]
    channels = payload.get("channels") or []
    if channels:
        top = channels[0]
        cpi = "organic, so no CPI" if top["cpi"] is None else f"CPI {fmt_value('money', top['cpi'])}"
        lines.append(
            f"Largest channel by installs: {top['channel']} with {top['installs']:,} installs ({cpi})."
        )
        if not compact:
            lines.append("")
            lines.append("| Channel | Installs | CPI | D7 | Onboarded → transacting |")
            lines.append("| --- | --- | --- | --- | --- |")
            for row in channels:
                cpi_cell = "n/a" if row["cpi"] is None else fmt_value("money", row["cpi"])
                lines.append(
                    f"| {row['channel']} | {row['installs']:,} | {cpi_cell} | {row['d7'] * 100:.1f}% | {row['o2t'] * 100:.1f}% |"
                )
    return "\n".join(lines)


def _media(payload: dict, *, compact: bool) -> str:
    text = (
        f"Mentions {payload['mentions']:,} versus a goal of {payload['mentions_target']:,} "
        f"({STATUS_LABEL[payload['mentions_status']].lower()}). "
        f"Net sentiment {payload['sentiment']:.0f} versus a goal of {payload['sentiment_target']:.0f} "
        f"({STATUS_LABEL[payload['sentiment_status']].lower()})."
    )
    lines = [text]
    sov = payload.get("sov") or {}
    if sov.get("kind") == "single":
        lines.append(
            f"Share of voice {sov['actual'] * 100:.1f}% versus a goal of {sov['target'] * 100:.1f}% "
            f"({STATUS_LABEL[sov['status']].lower()}). "
            "Share of voice is mention-weighted across the weeks in view."
        )
    elif sov.get("kind") == "split":
        bits = [f"{row['label']} {row['sov'] * 100:.1f}%" for row in sov.get("rows", [])[:6]]
        if bits:
            lines.append(
                "Share of voice is not averaged across brands or markets. "
                "Mention-weighted shares in view: " + "; ".join(bits) + "."
            )
    outlets = payload.get("outlets") or []
    if outlets and not compact:
        top = outlets[0]
        lines.append(
            f"Top seeded outlet: {top['outlet']} with {top['mentions']:,} mentions "
            f"(average tone {top['sentiment']:.0f}). Outlet names are fictional."
        )
    return "\n".join(lines)


def _competitors(payload: dict, *, compact: bool) -> str:
    lines = [payload.get("note") or "Competitor log."]
    moves = payload.get("moves") or []
    limit = 3 if compact else 6
    if not moves:
        lines.append("No placeholder moves are seeded for the markets in view.")
    else:
        lines.append("")
        for row in moves[:limit]:
            lines.append(
                f"- **{row['competitor']}** · {row['market']} · {row['kind']} · {row['week']}: {row['headline']}"
            )
    summary = payload.get("summary") or []
    if summary and not compact:
        lines.append("")
        lines.append("Average share of voice and social activity in the window (synthetic):")
        lines.append("")
        lines.append("| Competitor | Market | Avg. share of voice | Posts | Engagement |")
        lines.append("| --- | --- | --- | --- | --- |")
        for row in summary[:8]:
            lines.append(
                f"| {row['competitor']} | {row['market']} | {row['sov'] * 100:.1f}% | {row['posts']:,} | {row['engagement']:,} |"
            )
    return "\n".join(lines)


def _risks(payload: dict, *, compact: bool) -> str:
    items = payload.get("items") or []
    if not items:
        return "No fictional register items match this brand and market."
    open_items = [item for item in items if item["status"] != "Cleared"]
    cleared = [item for item in items if item["status"] == "Cleared"]
    if not open_items:
        lines = [f"Nothing in the seeded register is still open ({len(cleared)} cleared item{'s' if len(cleared) != 1 else ''})."]
    else:
        lines = [f"{len(open_items)} open item{'s' if len(open_items) != 1 else ''} in the seeded register."]
        lines.append("")
        shown = open_items if not compact else open_items[:3]
        for item in shown:
            lines.append(
                f"- **{item['title']}** · {item['brand']} · {item['market']} · {item['domain']} · "
                f"{item['severity']} · {item['status']}. {item['summary']}"
            )
        if compact and len(open_items) > len(shown):
            lines.append(f"- {len(open_items) - len(shown)} further open item{'s' if len(open_items) - len(shown) != 1 else ''} not listed.")
    if cleared and not compact:
        lines.append("")
        lines.append(f"Cleared in the same register: {len(cleared)}.")
    return "\n".join(lines)


def _footnote(plan: Plan) -> str:
    tools = ", ".join(plan.tools)
    return (
        f"Sources: mock connectors via tools ({tools}). "
        "Not a Beyond ONE, Virgin Mobile, Friendi or Friendi Pay report. "
        + _CLOCK
    )
