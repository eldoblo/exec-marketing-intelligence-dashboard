"""Streamlit presentation. Data access goes through the mock connectors."""

from __future__ import annotations

import html
import re
from datetime import date, datetime

import pandas as pd
import streamlit as st

from emi.agent.pdf import build_pdf
from emi.agent.service import ask
from emi.agent.tools import tool_scorecard
from emi.branding import canonical_brand, display_brand_choices, label_brand, label_vendor, neutral, scrub
from emi.catalog import (
    AS_OF,
    DATA_START,
    DATA_THROUGH,
    DEFAULT_RANGE_START,
    DISCLAIMER,
    SEVERITY_ORDER,
    STATUS_ORDER,
)
from emi.charts import funnel, horizontal_bars, line_vs_goal, sov_bars, stacked_sentiment
from emi.connectors import hub_for
from emi.format import fmt_date
from emi.scope import Scope, market_choices, scope_from_sidebar
from emi.store import empty_reason, get_store
from emi.theme import CSS

SECTIONS = (
    "Overview",
    "Demand",
    "Acquisition",
    "Reputation",
    "Competitors",
    "Risk",
    "Assistant",
    "Sources",
)
SECTION_KEYS = {
    "overview": "Overview",
    "demand": "Demand",
    "acquisition": "Acquisition",
    "reputation": "Reputation",
    "competitors": "Competitors",
    "risk": "Risk",
    "assistant": "Assistant",
    "sources": "Sources",
}
PROMPTS = (
    "How is Friendi Pay doing vs goal in KSA this quarter?",
    "What are competitors doing in Mexico?",
    "Give me a one-page weekly report for Virgin Mobile UAE",
    "Which compliance items are still open for Friendi Pay?",
    "How does email performance look for Friendi in the UAE?",
)


def main() -> None:
    st.set_page_config(
        page_title="Marketing Intelligence Desk",
        page_icon="◆",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _boot()
    st.markdown(CSS, unsafe_allow_html=True)
    _header()
    scope = _sidebar()
    st.radio("Section", SECTIONS, horizontal=True, key="section", label_visibility="collapsed")
    section = st.session_state.section
    store = get_store()
    hub = hub_for(store)
    _scope_line(scope, store)
    if section == "Overview":
        _overview(store, hub, scope)
    elif section == "Demand":
        _demand(hub, scope, store)
    elif section == "Acquisition":
        _acquisition(hub, scope, store)
    elif section == "Reputation":
        _reputation(hub, scope, store)
    elif section == "Competitors":
        _competitors(hub, scope, store)
    elif section == "Risk":
        _risk(hub, scope, store)
    elif section == "Assistant":
        _assistant(store, scope)
    else:
        _sources(hub)
    if neutral():
        foot = (
            "Marketing Intelligence Desk is a synthetic reference build by Ahmed Abdelghani. "
            "Every figure on this page is synthetic."
        )
    else:
        foot = (
            "Marketing Intelligence Desk is a reference build by Ahmed Abdelghani, "
            "inspired by marketing intelligence work he led at Beyond ONE (Virgin Mobile, Friendi, Friendi Pay). "
            "It is not that company's system. Every figure on this page is synthetic."
        )
    st.markdown(f'<p class="foot-note">{html.escape(foot)}</p>', unsafe_allow_html=True)


def _boot() -> None:
    if st.session_state.get("_booted"):
        return
    choices = display_brand_choices()
    requested = _qp("brand", label_brand("Virgin Mobile"))
    resolved = canonical_brand(requested)
    brand = label_brand(resolved) if resolved in choices or resolved in {"Virgin Mobile", "Friendi", "Friendi Pay"} else requested
    if brand not in choices:
        brand = label_brand("Virgin Mobile")
    market = _qp("market", "UAE")
    if market not in market_choices():
        market = "UAE"
    start = _parse_date(_qp("start", ""), DEFAULT_RANGE_START)
    end = _parse_date(_qp("end", ""), DATA_THROUGH)
    st.session_state.brand = brand
    st.session_state.market = market
    st.session_state.dates = (start, end)
    section = SECTION_KEYS.get(_qp("section", "overview").lower(), "Overview")
    question = _qp("ask", "")
    if question:
        st.session_state.pending_question = question
        section = "Assistant"
    st.session_state.section = section
    st.session_state.messages = []
    st.session_state._booted = True


def _qp(name: str, default: str) -> str:
    value = st.query_params.get(name, default)
    if isinstance(value, list):
        return value[0] if value else default
    return value or default


def _parse_date(value: str, fallback: date) -> date:
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return fallback
    return min(max(parsed, DATA_START), DATA_THROUGH)


def _header() -> None:
    st.markdown(
        """
<div class="top">
  <div class="lockup">
    <div class="mark">MI</div>
    <div>
      <p class="eyebrow">Reference build · not a company system</p>
      <p class="title">Marketing Intelligence Desk</p>
      <p class="who">Ahmed Abdelghani · marketing, PR and social · Dubai</p>
    </div>
  </div>
  <div class="top-meta">
    <span class="badge">Synthetic demo data</span>
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def _sidebar() -> Scope:
    st.sidebar.markdown('<span class="side-badge">Synthetic demo data</span>', unsafe_allow_html=True)
    st.sidebar.markdown("**Filters**")
    st.sidebar.selectbox("Brand", display_brand_choices(), key="brand")
    st.sidebar.selectbox("Market", market_choices(), key="market")
    picked = st.sidebar.date_input(
        "Date range",
        key="dates",
        min_value=DATA_START,
        max_value=DATA_THROUGH,
        format="YYYY-MM-DD",
    )
    st.sidebar.caption(
        "Filters apply everywhere, including the assistant when a question does not name a brand, market or period. "
        f"Demo clock {fmt_date(AS_OF)}. Series through the week of {fmt_date(DATA_THROUGH)}."
    )
    st.sidebar.caption(
        "The brand-market map is an illustrative footprint so the filters have something to show. "
        "It is not a statement of where the brands operate."
    )
    if isinstance(picked, tuple) and len(picked) == 2:
        start, end = picked
    else:
        st.sidebar.info("Select both a start and an end date.")
        st.stop()
    return scope_from_sidebar(st.session_state.brand, st.session_state.market, start, end)


def _scope_line(scope: Scope, store) -> None:
    weeks = store.weekly(scope)["week_start"].nunique() if empty_reason(scope, store) is None else 0
    st.markdown(
        f'<p class="scope-line"><strong>{html.escape(scrub(scope.brand_label()))}</strong> · '
        f"{html.escape(scope.market_label())} · {fmt_date(scope.start)} – {fmt_date(scope.end)}"
        f" · {weeks} seeded week{'s' if weeks != 1 else ''}</p>",
        unsafe_allow_html=True,
    )


def _guard(store, scope) -> bool:
    reason = empty_reason(scope, store)
    if reason is None:
        return True
    st.markdown(
        f'<div class="empty"><p class="eyebrow">Nothing seeded here</p><p>{html.escape(scrub(reason))}</p></div>',
        unsafe_allow_html=True,
    )
    return False


def _overview(store, hub, scope: Scope) -> None:
    if not _guard(store, scope):
        _prompt_row("Ask about a seeded combination")
        return
    payload = tool_scorecard(store, scope)
    reading = payload["reading"]
    if reading:
        items = "".join(f"<p>{html.escape(scrub(line))}</p>" for line in reading)
        st.markdown(
            f'<div class="callout"><p class="eyebrow">Desk reading</p>{items}</div>',
            unsafe_allow_html=True,
        )
    _cards(payload["rows"])
    st.caption(
        "New customers are the first revenue event in the synthetic app funnel. "
        "Rates are weighted. Share of voice is shown as one number only when a single brand is in view. "
        "Goals for volume metrics use the same seasonal shape as the series."
    )
    weekly = store.weekly(scope)
    demand = hub.marketo.fetch(scope)["performance"]
    left, right = st.columns((1.25, 0.85))
    with left:
        st.plotly_chart(
            line_vs_goal(weekly, "new_customers", "new_customers_target", "New customers vs goal"),
            use_container_width=True,
            config={"displayModeBar": False},
        )
    with right:
        st.plotly_chart(
            funnel(int(demand["leads"].sum()), int(demand["mqls"].sum()), int(demand["sqls"].sum())),
            use_container_width=True,
            config={"displayModeBar": False},
        )
    media_col, risk_col = st.columns(2)
    with media_col:
        _sov_block(hub, scope)
    with risk_col:
        _risk_preview(hub, scope)
        _move_preview(hub, scope)
    st.markdown(
        '<div class="src-row">'
        f'<span class="src">{html.escape(label_vendor("Marketo"))} · mock</span>'
        f'<span class="src">{html.escape(label_vendor("Adjust"))} · mock</span>'
        f'<span class="src">{html.escape(label_vendor("Meltwater"))} · mock</span>'
        '<span class="src">Competitor log · fictional brands</span>'
        '<span class="src">Compliance register · fictional items</span>'
        "</div>",
        unsafe_allow_html=True,
    )
    _prompt_row("Ask the desk")


def _cards(rows: list[dict]) -> None:
    for start in range(0, len(rows), 4):
        columns = st.columns(4)
        for column, row in zip(columns, rows[start : start + 4]):
            with column:
                st.markdown(
                    f'<div class="kpi {row["status"]}">'
                    f'<div class="label">{html.escape(row["label"])}</div>'
                    f'<div class="value">{html.escape(row["actual_fmt"])}</div>'
                    f'<div class="foot"><span class="pill {row["status"]}">{html.escape(row["status_label"])}</span>'
                    f'{html.escape(row["versus"])}</div></div>',
                    unsafe_allow_html=True,
                )


def _sov_block(hub, scope: Scope) -> None:
    coverage = hub.meltwater.fetch(scope)["coverage"]
    competitors = hub.competitors.fetch(scope)["sov"]
    if coverage.empty or coverage["market"].nunique() != 1:
        st.markdown('<p class="section-title">Share of voice</p>', unsafe_allow_html=True)
        st.caption("Pick one market to see our seeded share next to the fictional competitors. Shares are not averaged across markets.")
        return
    labels: list[str] = []
    values: list[float] = []
    if coverage["brand"].nunique() == 1:
        weight = coverage["mentions"].sum()
        labels.append(label_brand(str(coverage["brand"].iloc[0])))
        values.append(float((coverage["sov"] * coverage["mentions"]).sum() / weight) if weight else 0)
    else:
        for brand, part in coverage.groupby("brand"):
            weight = part["mentions"].sum()
            labels.append(label_brand(str(brand)))
            values.append(float((part["sov"] * part["mentions"]).sum() / weight) if weight else 0)
    if not competitors.empty:
        for name, part in competitors.groupby("competitor"):
            labels.append(str(name))
            values.append(float(part["sov"].mean()))
    order = sorted(range(len(values)), key=lambda index: values[index], reverse=True)
    st.plotly_chart(
        sov_bars([labels[i] for i in order], [values[i] for i in order]),
        use_container_width=True,
        config={"displayModeBar": False},
    )


def _risk_preview(hub, scope: Scope) -> None:
    frame = hub.compliance.fetch(scope)["risks"]
    st.markdown('<p class="section-title">Open risks</p>', unsafe_allow_html=True)
    if frame.empty:
        st.caption("No fictional register items for this selection.")
        return
    open_items = frame[frame["status"] != "Cleared"].copy()
    if open_items.empty:
        st.caption("Nothing in the seeded register is still open for this selection.")
        return
    open_items["severity_rank"] = open_items["severity"].map(SEVERITY_ORDER)
    open_items = open_items.sort_values(["severity_rank", "title"]).head(3)
    chunks = []
    for _, row in open_items.iterrows():
        chunks.append(
            "<div class='risk-line'><strong>"
            + html.escape(f"{row['title']} · {row['status']}")
            + "</strong><br/>"
            + html.escape(scrub(f"{label_brand(row['brand'])} · {row['market']} · {row['domain']} · {row['severity']}. {row['summary']}"))
            + "</div>"
        )
    st.markdown("".join(chunks), unsafe_allow_html=True)


def _move_preview(hub, scope: Scope) -> None:
    moves = hub.competitors.fetch(scope)["moves"]
    st.markdown('<p class="section-title">Competitor notes</p>', unsafe_allow_html=True)
    st.caption("Fictional placeholder brands. Not observed activity and not scraped.")
    if moves.empty:
        st.caption("No placeholder moves in this window.")
        return
    ordered = moves.sort_values("week_start", ascending=False).head(3)
    lines = []
    for _, row in ordered.iterrows():
        lines.append(
            f"<div class='risk-line'><strong>{html.escape(row['competitor'])}</strong> · "
            f"{html.escape(row['market'])} · {html.escape(row['kind'])}<br/>{html.escape(row['headline'])}</div>"
        )
    st.markdown("".join(lines), unsafe_allow_html=True)


def _prompt_row(title: str) -> None:
    st.markdown(f'<p class="section-title">{html.escape(title)}</p>', unsafe_allow_html=True)
    columns = st.columns(3)
    for index, prompt in enumerate(suggested_prompts()[:3]):
        columns[index].button(prompt, on_click=_queue, args=(prompt,), use_container_width=True, key=f"prompt-{title}-{index}")


def _queue(question: str) -> None:
    st.session_state.pending_question = question
    st.session_state.section = "Assistant"


def _demand(hub, scope: Scope, store) -> None:
    _section("Demand", "Mock Marketo connector: leads, MQL, SQL and email. Campaigns are program extracts and do not tie out to weekly sends.")
    if not _guard(store, scope):
        return
    frames = hub.marketo.fetch(scope)
    weekly = frames["performance"]
    left, right = st.columns(2)
    with left:
        st.plotly_chart(line_vs_goal(weekly, "mqls", "mqls_target", "MQLs vs goal"), use_container_width=True, config={"displayModeBar": False})
    with right:
        st.plotly_chart(
            funnel(int(weekly["leads"].sum()), int(weekly["mqls"].sum()), int(weekly["sqls"].sum())),
            use_container_width=True,
            config={"displayModeBar": False},
        )
    sends = int(weekly["sends"].sum())
    clicks = int(weekly["clicks"].sum())
    opens = int(weekly["opens"].sum())
    c1, c2, c3 = st.columns(3)
    c1.metric("Sends", f"{sends:,}")
    c2.metric("Open rate", f"{(opens / sends * 100) if sends else 0:.1f}%")
    c3.metric("CTR", f"{(clicks / sends * 100) if sends else 0:.1f}%")
    campaigns = frames["campaigns"].sort_values("sends", ascending=False)
    if campaigns.empty:
        st.caption("No programs overlap this date range.")
        return
    show = pd.DataFrame(
        {
            "Program": campaigns["name"],
            "Market": campaigns["market"],
            "Type": campaigns["program_type"],
            "Status": campaigns["status"],
            "Start": campaigns["start_date"].dt.strftime("%Y-%m-%d"),
            "End": campaigns["end_date"].dt.strftime("%Y-%m-%d"),
            "Sends": campaigns["sends"].map(lambda value: f"{int(value):,}"),
            "Open rate": (campaigns["opens"] / campaigns["sends"]).map(lambda value: f"{value * 100:.1f}%"),
            "CTR": (campaigns["clicks"] / campaigns["sends"]).map(lambda value: f"{value * 100:.1f}%"),
            "MQLs": campaigns["mqls"].map(lambda value: f"{int(value):,}"),
            "SQLs": campaigns["sqls"].map(lambda value: f"{int(value):,}"),
        }
    )
    st.dataframe(show, hide_index=True, use_container_width=True)


def _acquisition(hub, scope: Scope, store) -> None:
    _section("Acquisition", "Mock Adjust connector: installs, paid CPI, retention, in-app events and onboarded-to-transacting conversion.")
    if not _guard(store, scope):
        return
    frames = hub.adjust.fetch(scope)
    weekly = frames["performance"]
    left, right = st.columns(2)
    with left:
        st.plotly_chart(line_vs_goal(weekly, "installs", "installs_target", "Installs vs goal"), use_container_width=True, config={"displayModeBar": False})
    with right:
        st.plotly_chart(line_vs_goal(_weekly_cpi(weekly), "cpi", "cpi_target", "Blended CPI vs goal"), use_container_width=True, config={"displayModeBar": False})
    channels = frames["channels"]
    grouped = channels.groupby("channel", as_index=False).sum(numeric_only=True).sort_values("installs", ascending=False)
    grouped = grouped[grouped["installs"] > 0]
    st.plotly_chart(
        horizontal_bars(grouped["channel"].tolist(), grouped["installs"].tolist(), "Installs by channel"),
        use_container_width=True,
        config={"displayModeBar": False},
    )
    show = pd.DataFrame(
        {
            "Channel": grouped["channel"],
            "Installs": grouped["installs"].map(lambda value: f"{int(value):,}"),
            "Spend": grouped["spend"].map(lambda value: "n/a" if value == 0 else f"${value:,.0f}"),
            "CPI": [
                "n/a" if row.channel == "Organic" or row.installs == 0 else f"${row.spend / row.installs:.2f}"
                for row in grouped.itertuples()
            ],
            "D1": (grouped["d1_retained"] / grouped["installs"]).map(lambda value: f"{value * 100:.1f}%"),
            "D7": (grouped["d7_retained"] / grouped["installs"]).map(lambda value: f"{value * 100:.1f}%"),
            "D30": (grouped["d30_retained"] / grouped["installs"]).map(lambda value: f"{value * 100:.1f}%"),
            "Onboarded → transacting": (grouped["transacting"] / grouped["onboarded"].where(grouped["onboarded"] > 0)).map(
                lambda value: "n/a" if pd.isna(value) else f"{value * 100:.1f}%"
            ),
            "In-app events": grouped["inapp_events"].map(lambda value: f"{int(value):,}"),
        }
    )
    st.dataframe(show, hide_index=True, use_container_width=True)
    st.caption("CPI is blank for Organic. Blended CPI on the scorecard uses paid installs only. Spend is synthetic USD.")


def _reputation(hub, scope: Scope, store) -> None:
    _section("Reputation", "Mock Meltwater connector: mentions, tone, share of voice and fictional outlets.")
    if not _guard(store, scope):
        return
    frames = hub.meltwater.fetch(scope)
    coverage = frames["coverage"]
    left, right = st.columns(2)
    with left:
        st.plotly_chart(line_vs_goal(coverage, "mentions", "mentions_target", "Mentions vs goal"), use_container_width=True, config={"displayModeBar": False})
    with right:
        st.plotly_chart(stacked_sentiment(coverage), use_container_width=True, config={"displayModeBar": False})
    _sov_block(hub, scope)
    outlets = frames["outlets"]
    grouped = outlets.groupby("outlet", as_index=False).agg(mentions=("mentions", "sum"), sentiment=("sentiment", "mean"))
    grouped = grouped.sort_values("mentions", ascending=False)
    show = pd.DataFrame(
        {
            "Outlet": grouped["outlet"],
            "Mentions": grouped["mentions"].map(lambda value: f"{int(value):,}"),
            "Average tone": grouped["sentiment"].map(lambda value: f"{value:.0f}"),
        }
    )
    st.markdown('<p class="section-title">Outlets</p>', unsafe_allow_html=True)
    st.caption("Outlet names are fictional. They are not real publications.")
    st.dataframe(show, hide_index=True, use_container_width=True)


def _competitors(hub, scope: Scope, store) -> None:
    _section(
        "Competitors",
        "A mock research log. Names such as Competitor A Telecom are placeholders, not real companies, and nothing here is scraped.",
    )
    if not _guard(store, scope):
        return
    frames = hub.competitors.fetch(scope)
    summary = frames["sov"]
    if summary.empty:
        st.caption("No competitor rows for the markets in this selection.")
    else:
        grouped = summary.groupby(["competitor", "market"], as_index=False).agg(
            sov=("sov", "mean"),
            posts=("social_posts", "sum"),
            engagement=("social_engagement", "sum"),
        )
        grouped = grouped.sort_values(["market", "sov"], ascending=[True, False])
        show = pd.DataFrame(
            {
                "Competitor": grouped["competitor"],
                "Market": grouped["market"],
                "Avg. share of voice": grouped["sov"].map(lambda value: f"{value * 100:.1f}%"),
                "Social posts": grouped["posts"].map(lambda value: f"{int(value):,}"),
                "Social engagement": grouped["engagement"].map(lambda value: f"{int(value):,}"),
            }
        )
        st.dataframe(show, hide_index=True, use_container_width=True)
    moves = frames["moves"].sort_values("week_start", ascending=False)
    st.markdown('<p class="section-title">Offers, pricing, campaigns, social</p>', unsafe_allow_html=True)
    if moves.empty:
        st.caption("No placeholder moves in this window.")
        return
    show = pd.DataFrame(
        {
            "Week": moves["week_start"].dt.strftime("%Y-%m-%d"),
            "Competitor": moves["competitor"],
            "Market": moves["market"],
            "Kind": moves["kind"],
            "Note": moves["headline"],
        }
    )
    st.dataframe(show, hide_index=True, use_container_width=True)


def _risk(hub, scope: Scope, store) -> None:
    _section("Risk and compliance", "A fictional ad-claim, regulatory and brand-safety register. Not a live legal log.")
    if not _guard(store, scope):
        return
    frame = hub.compliance.fetch(scope)["risks"].copy()
    if frame.empty:
        st.caption("No fictional register items for this selection.")
        return
    counts = frame["status"].value_counts()
    columns = st.columns(5)
    for column, status in zip(columns, ("Escalated", "Open", "Changes requested", "In review", "Cleared")):
        column.metric(status, int(counts.get(status, 0)))
    frame["status_rank"] = frame["status"].map(STATUS_ORDER)
    frame["severity_rank"] = frame["severity"].map(SEVERITY_ORDER)
    frame = frame.sort_values(["status_rank", "severity_rank", "title"])
    show = pd.DataFrame(
        {
            "ID": frame["risk_id"],
            "Brand": frame["brand"].map(label_brand),
            "Market": frame["market"],
            "Domain": frame["domain"],
            "Severity": frame["severity"],
            "Status": frame["status"],
            "Title": frame["title"],
            "Summary": frame["summary"],
            "Updated": pd.to_datetime(frame["updated_on"]).dt.strftime("%Y-%m-%d"),
        }
    )
    st.dataframe(show, hide_index=True, use_container_width=True)


def _assistant(store, scope: Scope) -> None:
    _section(
        "Exec assistant",
        "Questions are answered from the same mock connectors as the dashboard. "
        "With no API key the reply is a deterministic brief. If OPENAI_API_KEY is set, a model may rephrase that brief and is not allowed to add figures.",
    )
    pending = st.session_state.pop("pending_question", None)
    typed = st.chat_input("Ask about a goal, a competitor, a risk, or request a weekly brief")
    question = pending or typed
    if question:
        _exchange(question, scope, store)
    for index, message in enumerate(st.session_state.get("messages", [])):
        with st.chat_message(message["role"]):
            if message["role"] != "assistant":
                st.markdown(message["content"])
                continue
            st.caption(message["caption"])
            left, right = st.columns(2)
            left.download_button(
                "Download Markdown",
                data=message["content"].encode("utf-8"),
                file_name=f"{message['stem']}.md",
                mime="text/markdown",
                key=f"md-{index}",
                use_container_width=True,
            )
            right.download_button(
                "Download PDF",
                data=message["pdf"],
                file_name=f"{message['stem']}.pdf",
                mime="application/pdf",
                key=f"pdf-{index}",
                use_container_width=True,
            )
            st.markdown(message["content"])
    if st.session_state.get("messages"):
        st.button("Clear conversation", on_click=_clear)
    st.markdown('<p class="section-help">Suggested questions</p>', unsafe_allow_html=True)
    for index, prompt in enumerate(suggested_prompts()):
        st.button(prompt, key=f"suggest-{index}", on_click=_queue, args=(prompt,), use_container_width=True)


def _exchange(question: str, scope: Scope, store) -> None:
    reply = ask(question, scope, store)
    if reply.engine == "llm":
        engine = "Phrased by the optional model from the tool draft. New figures were rejected."
    else:
        engine = "Answered by the deterministic desk agent. No API key in use."
    tools = ", ".join(reply.tools) if reply.tools else "none (nothing seeded for that selection)"
    caption = f"{engine} Tools: {tools}. Scope: {reply.scope_label}. Period: {reply.period_label}."
    stem = re.sub(r"[^a-z0-9]+", "-", f"{reply.scope_label}-{reply.period_label}".lower()).strip("-")[:80] or "brief"
    shown = scrub(reply.markdown)
    st.session_state.messages.append({"role": "user", "content": scrub(question)})
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": shown,
            "caption": scrub(caption),
            "pdf": build_pdf(shown),
            "stem": stem,
        }
    )


def _clear() -> None:
    st.session_state.messages = []


def _sources(hub) -> None:
    _section("Sources and method", DISCLAIMER)
    st.markdown(
        '<div class="note"><p class="eyebrow">How to read this</p>'
        "<p>The dashboard and the assistant call the same five connectors. "
        "Each connector has a <strong>fetch(scope)</strong> method. A production version of that method "
        "would call the vendor and map the response onto these tables. Here, fetch reads a store generated "
        "in memory from a fixed seed. No live key is required, and none is stored in the repo.</p></div>",
        unsafe_allow_html=True,
    )
    columns = st.columns(2)
    for index, connector in enumerate(hub.all()):
        with columns[index % 2]:
            health = connector.health()
            st.markdown(
                "<div class='source-card'>"
                f"<span class='mode'>{html.escape(health['mode'])}</span>"
                f"<h3>{html.escape(health['system'])}</h3>"
                f"<p>{html.escape(health['summary'])}</p>"
                "</div>",
                unsafe_allow_html=True,
            )
    st.markdown(
        '<div class="note"><p class="eyebrow">What is deliberately not here</p>'
        f"<p>{html.escape(_honesty_note())}</p></div>",
        unsafe_allow_html=True,
    )


def _honesty_note() -> str:
    if neutral():
        return (
            "No real company figures, customers, budgets or confidential material. "
            "No claim about commercial performance. Competitor brands are fictional. "
            "The seeded footprint is illustrative, not a map of where the brands operate. "
            f"Generator seed 20261129. {scrub(DISCLAIMER)}"
        )
    return (
        "No real Beyond ONE, Virgin Mobile or Friendi figures, customers, budgets or confidential material. "
        "No claim about commercial performance. Competitor brands are fictional. "
        "The seeded footprint is illustrative, not a map of where the brands operate. "
        f"Generator seed 20261129. {DISCLAIMER}"
    )


def _section(title: str, help_text: str) -> None:
    st.markdown(
        f'<p class="section-title">{html.escape(scrub(title))}</p><p class="section-help">{html.escape(scrub(help_text))}</p>',
        unsafe_allow_html=True,
    )


def suggested_prompts() -> tuple[str, ...]:
    return tuple(scrub(prompt) for prompt in PROMPTS)


def _weekly_cpi(weekly: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for week, part in weekly.groupby("week_start"):
        paid = float(part["paid_installs"].sum())
        spend = float(part["spend"].sum())
        target = float((part["cpi_target"] * part["paid_installs"]).sum() / paid) if paid else 0.0
        rows.append(
            {
                "brand": "Selection",
                "market": "Selection",
                "week_start": week,
                "cpi": (spend / paid) if paid else 0.0,
                "cpi_target": target,
            }
        )
    return pd.DataFrame(rows)
