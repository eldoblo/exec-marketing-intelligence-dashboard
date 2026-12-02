from datetime import date

import pytest

from emi.agent.service import ask
from emi.branding import canonical_brand, label_brand, scrub
from emi.catalog import DATA_THROUGH, DISCLAIMER
from emi.connectors import hub_for
from emi.scope import Scope, scope_from_sidebar


def _sidebar() -> Scope:
    return Scope(brands=("Virgin Mobile",), markets=("UAE",), start=date(2026, 9, 7), end=DATA_THROUGH)


def test_default_labels_are_unchanged():
    assert label_brand("Friendi Pay") == "Friendi Pay"
    assert label_brand("Virgin Mobile") == "Virgin Mobile"
    assert "Beyond ONE" in DISCLAIMER
    assert scrub(DISCLAIMER) == DISCLAIMER
    scope = scope_from_sidebar("Virgin Mobile", "UAE", date(2026, 9, 7), DATA_THROUGH)
    assert scope.brands == ("Virgin Mobile",)
    assert scope.brand_label() == "Virgin Mobile"


def test_neutral_labels_hide_real_names(monkeypatch, store):
    monkeypatch.setenv("DEMO_NEUTRAL_BRANDING", "1")
    assert label_brand("Friendi Pay") == "Brand C (Fintech)"
    assert label_brand("Friendi") == "Brand B (Mobile)"
    assert label_brand("Virgin Mobile") == "Brand A (Telecom)"
    assert canonical_brand("Brand C (Fintech)") == "Friendi Pay"
    assert canonical_brand("Brand B (Mobile)") == "Friendi"
    assert scrub("Not a Beyond ONE system") == "Not a company system"
    hidden = scrub(
        "Beyond ONE, Virgin Mobile, Friendi Pay, Friendi, Marketo, Adjust and Meltwater."
    )
    for banned in ("Beyond", "Virgin", "Friendi", "Marketo", "Meltwater", "Adjust"):
        assert banned not in hidden
    assert "Brand C (Fintech)" in hidden
    assert "Brand B (Mobile)" in hidden
    assert "Brand A (Telecom)" in hidden
    assert "Marketing automation" in hidden
    assert "Mobile attribution" in hidden
    assert "Media monitoring" in hidden

    scope = scope_from_sidebar("Brand C (Fintech)", "KSA", date(2026, 10, 1), DATA_THROUGH)
    assert scope.brands == ("Friendi Pay",)
    assert scope.brand_label() == "Brand C (Fintech)"
    assert not store.weekly(scope).empty

    reply = ask("Give me a one-page weekly report for Brand A (Telecom) UAE", _sidebar(), store)
    assert reply.plan.scope.brands == ("Virgin Mobile",)
    assert "Brand A (Telecom)" in reply.markdown
    for banned in ("Virgin", "Friendi", "Beyond", "Marketo", "Meltwater"):
        assert banned not in reply.markdown
    assert "Adjust" not in reply.markdown

    systems = {connector.health()["system"] for connector in hub_for(store).all()}
    assert "Marketing automation" in systems
    assert "Marketo" not in systems


def test_neutral_friendi_pay_question_is_not_brand_b(monkeypatch, store):
    monkeypatch.setenv("DEMO_NEUTRAL_BRANDING", "1")
    reply = ask("How is Brand C (Fintech) doing vs goal in KSA this quarter?", _sidebar(), store)
    assert reply.plan.scope.brands == ("Friendi Pay",)
    assert "Brand C (Fintech)" in reply.markdown
    assert "Friendi" not in reply.markdown
    assert "KSA" in reply.markdown
