"""Optional phrasing pass. The draft already contains every figure.

If ``OPENAI_API_KEY`` or ``EMI_OPENAI_API_KEY`` is set, a model may rewrite
the prose. Any rewrite that introduces a number is discarded, and the
deterministic draft is shown instead. With no key, this module does nothing.
"""

from __future__ import annotations

import os
import re

from emi.catalog import DISCLAIMER

_SYSTEM = (
    "You are rewriting a marketing desk brief for an executive. "
    "Use only figures that already appear in the draft. Do not add, round into a new figure, "
    "or invent a comparison. Keep the synthetic-data disclaimer sentence verbatim. "
    "Do not say the figures are real, and do not attribute them to a company result. "
    "Keep the answer in markdown. If you cannot comply, return the draft unchanged."
)


def api_key() -> str:
    return os.environ.get("OPENAI_API_KEY") or os.environ.get("EMI_OPENAI_API_KEY") or ""


def number_tokens(text: str) -> set[str]:
    found = re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|\d+(?:\.\d+)?%?", text)
    tokens: set[str] = set()
    for token in found:
        tokens.add(token)
        tokens.add(token.replace(",", ""))
        tokens.add(token.replace(",", "").rstrip("%"))
    return tokens


def introduced_numbers(source: str, candidate: str) -> set[str]:
    return number_tokens(candidate) - number_tokens(source)


def rephrase(question: str, draft: str, complete=None) -> tuple[str, str]:
    """Return ``(text, engine)`` where engine is ``deterministic`` or ``llm``."""
    if complete is None:
        if not api_key():
            return draft, "deterministic"
        complete = openai_complete
    try:
        candidate = complete(question, draft)
    except Exception:
        return draft, "deterministic"
    if not candidate or not str(candidate).strip():
        return draft, "deterministic"
    candidate = str(candidate).strip()
    if introduced_numbers(draft, candidate):
        return draft, "deterministic"
    if DISCLAIMER not in candidate:
        candidate = f"{DISCLAIMER}\n\n{candidate}"
    if not candidate.endswith("\n"):
        candidate += "\n"
    return candidate, "llm"


def openai_complete(question: str, draft: str) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=api_key(), timeout=20.0)
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    response = client.chat.completions.create(
        model=model,
        temperature=0.2,
        messages=[
            {"role": "system", "content": _SYSTEM},
            {
                "role": "user",
                "content": f"Question:\n{question}\n\nDraft grounded in tool output:\n{draft}",
            },
        ],
    )
    return response.choices[0].message.content or ""
