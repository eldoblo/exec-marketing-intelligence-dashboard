"""Display labels only. Data keys stay canonical.

Set DEMO_NEUTRAL_BRANDING=1 to hide real brand, company and vendor names.
The default, with the variable unset, is unchanged.
"""

from __future__ import annotations

import os
import re

from emi.catalog import BRANDS

_BRAND_LABELS = {
    "Virgin Mobile": "Brand A (Telecom)",
    "Friendi": "Brand B (Mobile)",
    "Friendi Pay": "Brand C (Fintech)",
}

_VENDOR_LABELS = {
    "Marketo": "Marketing automation",
    "Adjust": "Mobile attribution",
    "Meltwater": "Media monitoring",
}

# Longest phrases first so "Friendi Pay" is not partly rewritten as "Friendi".
_SCRUB = (
    (r"Beyond ONE", "company"),
    (r"Friendi Pay", "Brand C (Fintech)"),
    (r"Virgin Mobile", "Brand A (Telecom)"),
    (r"Friendi", "Brand B (Mobile)"),
    (r"\bVirgin\b", "Brand A"),
    (r"Marketo", "Marketing automation"),
    (r"Meltwater", "Media monitoring"),
    (r"\bAdjust\b", "Mobile attribution"),
)

_CANONICAL_QUESTION = (
    (r"brand c \(fintech\)", "Friendi Pay"),
    (r"brand a \(telecom\)", "Virgin Mobile"),
    (r"brand b \(mobile\)", "Friendi"),
    (r"\bbrand c\b", "Friendi Pay"),
    (r"\bbrand a\b", "Virgin Mobile"),
    (r"\bbrand b\b", "Friendi"),
)


def neutral() -> bool:
    return os.environ.get("DEMO_NEUTRAL_BRANDING", "").strip().lower() in {"1", "true", "yes", "on"}


def label_brand(name: str) -> str:
    if not neutral():
        return name
    return _BRAND_LABELS.get(name, name)


def label_vendor(name: str) -> str:
    if not neutral():
        return name
    return _VENDOR_LABELS.get(name, name)


def canonical_brand(name: str) -> str:
    if name in BRANDS:
        return name
    folded = name.casefold()
    for brand, label in _BRAND_LABELS.items():
        if folded == label.casefold():
            return brand
    return name


def display_brand_choices() -> list[str]:
    return ["All covered brands", *[label_brand(brand) for brand in BRANDS]]


def scrub(text: str) -> str:
    """Rewrite visible copy. No effect unless neutral branding is on."""
    if not neutral() or not text:
        return text
    for pattern, replacement in _SCRUB:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text


def canonicalize_question(text: str) -> str:
    """Map placeholder brand names back to data keys before the planner runs."""
    if not neutral():
        return text
    for pattern, replacement in _CANONICAL_QUESTION:
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    return text
