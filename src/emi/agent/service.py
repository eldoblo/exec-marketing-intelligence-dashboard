"""Ask the desk a question. Tools always run locally."""

from __future__ import annotations

from dataclasses import dataclass

from emi.agent.llm import rephrase
from emi.branding import scrub
from emi.agent.parse import Plan, plan_question
from emi.agent.render import render
from emi.catalog import DISCLAIMER
from emi.connectors import Hub, hub_for
from emi.scope import Scope
from emi.store import Store, empty_reason, get_store
from emi.agent.tools import run_tools


@dataclass(frozen=True)
class Reply:
    markdown: str
    engine: str
    tools: tuple[str, ...]
    scope_label: str
    period_label: str
    is_report: bool
    plan: Plan


def ask(question: str, sidebar: Scope, store: Store | None = None, complete=None) -> Reply:
    store = store or get_store()
    planned = plan_question(question, sidebar)
    reason = empty_reason(planned.scope, store)
    if reason:
        draft = f"{DISCLAIMER}\n\n{reason}\n"
        text, engine = rephrase(question, draft, complete=complete)
        text = scrub(text)
        return Reply(
            markdown=text,
            engine=engine,
            tools=(),
            scope_label=planned.scope.label(),
            period_label=planned.period_label,
            is_report=planned.is_report,
            plan=planned,
        )
    hub: Hub = hub_for(store)
    results = run_tools(planned.tools, hub, store, planned.scope)
    draft = render(planned, results)
    text, engine = rephrase(question, draft, complete=complete)
    text = scrub(text)
    return Reply(
        markdown=text,
        engine=engine,
        tools=planned.tools,
        scope_label=planned.scope.label(),
        period_label=planned.period_label,
        is_report=planned.is_report,
        plan=planned,
    )
