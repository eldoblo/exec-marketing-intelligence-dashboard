"""Turn a natural-language question into a scope and a tool plan.

The planner is deterministic. It does not call a model.
"""

from __future__ import annotations

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

from emi.branding import canonicalize_question
from emi.catalog import AS_OF, DATA_START, DATA_THROUGH, GCC, MARKET_ALIASES
from emi.format import fmt_date
from emi.scope import Scope

_MONTHS = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}

_REPORT_HINTS = (
    "one-page",
    "one page",
    "weekly report",
    "weekly brief",
    "board brief",
    "write a report",
    "write me a report",
    "brief me",
    "one-pager",
    "one pager",
)


@dataclass(frozen=True)
class Plan:
    scope: Scope
    period_label: str
    tools: tuple[str, ...]
    focus: str
    is_report: bool


def plan_question(question: str, sidebar: Scope) -> Plan:
    text = canonicalize_question(question).lower().strip()
    is_report = any(hint in text for hint in _REPORT_HINTS)
    brands, brands_mentioned = _brands(text)
    markets, markets_mentioned = _markets(text)
    period = _period(text)
    focus, tools = _tools(text, is_report)
    if brands_mentioned:
        chosen_brands = brands
    elif focus == "competitors":
        # A competitor question follows the market. The sidebar brand must not
        # hide a market where that brand was never seeded.
        chosen_brands = None
    else:
        chosen_brands = sidebar.brands
    if markets_mentioned:
        chosen_markets = markets
    else:
        chosen_markets = sidebar.markets
    if period is not None:
        start, end, label = period
    elif is_report:
        start, end = DATA_THROUGH, DATA_THROUGH
        label = f"week of {fmt_date(DATA_THROUGH)}"
    else:
        start, end = sidebar.start, sidebar.end
        label = f"{fmt_date(start)} to {fmt_date(end)}"
    start = max(start, DATA_START)
    end = min(end, DATA_THROUGH)
    if start > end:
        start, end = DATA_START, DATA_THROUGH
        label = f"{label}, clipped to the seeded range"
    return Plan(
        scope=Scope(brands=chosen_brands, markets=chosen_markets, start=start, end=end),
        period_label=label,
        tools=tools,
        focus=focus,
        is_report=is_report,
    )


def _brands(text: str) -> tuple[tuple[str, ...] | None, bool]:
    if any(phrase in text for phrase in ("all brands", "every brand", "portfolio", "across brands")):
        return None, True
    found: list[str] = []
    remaining = text
    if "friendi pay" in remaining:
        found.append("Friendi Pay")
        remaining = remaining.replace("friendi pay", " ")
    if "virgin" in remaining:
        found.append("Virgin Mobile")
    if re.search(r"\bfriendi\b", remaining):
        found.append("Friendi")
    if not found:
        return None, False
    return tuple(found), True


def _markets(text: str) -> tuple[tuple[str, ...] | None, bool]:
    if any(phrase in text for phrase in ("all markets", "every market", "across markets")):
        return None, True
    if re.search(r"\bgcc\b", text):
        return GCC, True
    found: list[str] = []
    # Longer aliases first so "saudi arabia" wins over a partial.
    for alias, market in sorted(MARKET_ALIASES.items(), key=lambda item: len(item[0]), reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", text) and market not in found:
            found.append(market)
    if not found:
        return None, False
    return tuple(found), True


def _period(text: str) -> tuple[date, date, str] | None:
    quarter = re.search(r"\bq([1-4])(?:\s*(20\d{2}))?\b", text)
    if "this quarter" in text or "current quarter" in text:
        return _quarter_span(*_quarter_of(AS_OF))
    if "last quarter" in text or "previous quarter" in text:
        year, quarter_number = _quarter_of(AS_OF)
        quarter_number -= 1
        if quarter_number == 0:
            quarter_number = 4
            year -= 1
        return _quarter_span(year, quarter_number)
    if quarter:
        year = int(quarter.group(2) or AS_OF.year)
        return _quarter_span(year, int(quarter.group(1)))
    if "year to date" in text or re.search(r"\bytd\b", text) or "this year" in text:
        start = date(AS_OF.year, 1, 1)
        return start, AS_OF, f"{AS_OF.year} year to date"
    if "this month" in text:
        start = date(AS_OF.year, AS_OF.month, 1)
        return start, AS_OF, AS_OF.strftime("%B %Y")
    if "last month" in text or "previous month" in text:
        year, month = AS_OF.year, AS_OF.month - 1
        if month == 0:
            month = 12
            year -= 1
        start = date(year, month, 1)
        end = date(year, month, monthrange(year, month)[1])
        return start, end, start.strftime("%B %Y")
    if any(phrase in text for phrase in ("this week", "last week", "past week", "latest week")):
        return DATA_THROUGH, DATA_THROUGH, f"week of {fmt_date(DATA_THROUGH)}"
    weeks = re.search(r"last\s+(\d+)\s+weeks?", text)
    if weeks:
        count = max(1, int(weeks.group(1)))
        start = DATA_THROUGH - timedelta(days=7 * (count - 1))
        return start, DATA_THROUGH, f"last {count} weeks"
    month_hit = _month_mention(text)
    if month_hit:
        return month_hit
    return None


def _month_mention(text: str) -> tuple[date, date, str] | None:
    for name, month in sorted(_MONTHS.items(), key=lambda item: len(item[0]), reverse=True):
        match = re.search(rf"\b{name}\b(?:\s+(20\d{{2}}))?", text)
        if not match:
            continue
        year = int(match.group(1) or AS_OF.year)
        start = date(year, month, 1)
        end = date(year, month, monthrange(year, month)[1])
        return start, end, start.strftime("%B %Y")
    return None


def _quarter_of(day: date) -> tuple[int, int]:
    return day.year, (day.month - 1) // 3 + 1


def _quarter_span(year: int, quarter_number: int) -> tuple[date, date, str]:
    start_month = (quarter_number - 1) * 3 + 1
    end_month = start_month + 2
    start = date(year, start_month, 1)
    end = date(year, end_month, monthrange(year, end_month)[1])
    return start, end, f"Q{quarter_number} {year}"


def _hit(text: str, phrases: tuple[str, ...]) -> bool:
    for phrase in phrases:
        if " " in phrase or len(phrase) > 4:
            if phrase in text:
                return True
        elif re.search(rf"\b{re.escape(phrase)}\b", text):
            return True
    return False


def _tools(text: str, is_report: bool) -> tuple[str, tuple[str, ...]]:
    wants: list[str] = []
    if _hit(text, ("competitor", "competitors", "rival")):
        wants.append("competitors")
    if _hit(text, ("risk", "risks", "compliance", "brand safety", "brand-safety", "regulatory", "ad claim", "escalat")):
        wants.append("risks")
    if _hit(text, ("sentiment", "mention", "mentions", "share of voice", "sov", "meltwater", "media", "outlet", "reputation")):
        wants.append("media")
    if _hit(text, ("install", "installs", "cpi", "retention", "adjust", "acquisition", "channel", "channels", "onboard", "transact")):
        wants.append("acquisition")
    if _hit(text, ("marketo", "mql", "mqls", "sql", "sqls", "email", "funnel", "lead", "leads", "campaign", "campaigns", "ctr", "open rate")):
        wants.append("demand")
    if _hit(text, ("goal", "goals", "target", "on track", "how is", "how are", "performance", "kpi", "kpis", "scorecard")):
        wants.append("scorecard")
    if is_report:
        return "report", ("scorecard", "demand", "acquisition", "media", "competitors", "risks")
    if not wants:
        return "overview", ("scorecard", "risks")
    tools: list[str] = []
    for name in ("scorecard", "demand", "acquisition", "media", "competitors", "risks"):
        if name in wants:
            tools.append(name)
    if wants == ["scorecard"]:
        tools.extend(["risks", "competitors"])
    focus = wants[0] if len(wants) == 1 else "mixed"
    return focus, tuple(tools)
