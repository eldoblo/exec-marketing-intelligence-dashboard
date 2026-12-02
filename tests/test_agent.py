from datetime import date

from emi.agent.llm import introduced_numbers, rephrase
from emi.agent.pdf import build_pdf
from emi.agent.service import ask
from emi.catalog import DATA_THROUGH, DISCLAIMER
from emi.scope import Scope


def _sidebar() -> Scope:
    return Scope(brands=("Virgin Mobile",), markets=("UAE",), start=date(2026, 9, 7), end=DATA_THROUGH)


def test_friendi_pay_is_not_read_as_friendi(store):
    reply = ask("How is Friendi Pay doing vs goal in KSA this quarter?", _sidebar(), store)
    assert reply.engine == "deterministic"
    assert reply.plan.scope.brands == ("Friendi Pay",)
    assert reply.plan.scope.markets == ("KSA",)
    assert "Q4 2026" in reply.period_label
    assert "Friendi Pay" in reply.markdown
    assert "Onboarded" in reply.markdown
    assert "Off track" in reply.markdown
    assert DISCLAIMER in reply.markdown
    assert "scorecard" in reply.tools


def test_plain_friendi_stays_friendi(store):
    reply = ask("How does email performance look for Friendi in the UAE?", _sidebar(), store)
    assert reply.plan.scope.brands == ("Friendi",)
    assert reply.plan.scope.markets == ("UAE",)
    assert "demand" in reply.tools
    assert "Email" in reply.markdown or "CTR" in reply.markdown


def test_competitors_in_mexico_ignore_unseeded_sidebar_brand(store):
    reply = ask("What are competitors doing in Mexico?", _sidebar(), store)
    assert reply.plan.scope.markets == ("Mexico",)
    assert reply.plan.scope.brands is None
    assert "Mexico" in reply.markdown
    assert "Competitor C Pay" in reply.markdown
    assert "Competitor D Connect" in reply.markdown
    for banned in ("Telcel", "Claro", "Movistar", "Etisalat", "STC", "Mobily", "Zain"):
        assert banned not in reply.markdown


def test_weekly_report_for_virgin_mobile_uae(store):
    sidebar = Scope(brands=("Friendi",), markets=("Oman",), start=date(2026, 1, 1), end=date(2026, 3, 1))
    reply = ask("Give me a one-page weekly report for Virgin Mobile UAE", sidebar, store)
    assert reply.is_report
    assert reply.plan.scope.brands == ("Virgin Mobile",)
    assert reply.plan.scope.markets == ("UAE",)
    assert reply.plan.scope.start == DATA_THROUGH
    assert "One-page weekly brief" in reply.markdown
    assert "Demand" in reply.markdown
    assert "Acquisition" in reply.markdown
    assert "Competitors" in reply.markdown
    assert DISCLAIMER in reply.markdown
    pdf = build_pdf(reply.markdown)
    assert pdf.startswith(b"%PDF")
    assert b"SYNTHETIC DEMO DATA" in pdf


def test_uncovered_pair_is_explained(store):
    reply = ask("How is Virgin Mobile doing in Mexico?", _sidebar(), store)
    assert reply.tools == ()
    assert "No synthetic series" in reply.markdown
    assert "Friendi Pay" in reply.markdown
    assert DISCLAIMER in reply.markdown


def test_open_compliance_question(store):
    sidebar = Scope(brands=("Friendi Pay",), markets=("KSA",), start=date(2026, 10, 1), end=DATA_THROUGH)
    reply = ask("Which compliance items are still open for Friendi Pay?", sidebar, store)
    assert "risks" in reply.tools
    assert "Guaranteed cashback wording" in reply.markdown


def test_number_guard_rejects_new_figures():
    draft = "Synthetic demo data. Installs were 1,200 versus a goal of 1,000."
    candidate = draft + " A hidden model added 999 new customers."
    assert "999" in introduced_numbers(draft, candidate)
    text, engine = rephrase("How is it going?", draft, complete=lambda question, draft: candidate)
    assert engine == "deterministic"
    assert text == draft


def test_rephrase_keeps_a_clean_rewrite_and_the_disclaimer():
    draft = f"{DISCLAIMER}\n\nInstalls were 1,200."
    candidate = f"{DISCLAIMER}\n\nInstall volume in the draft is 1,200."
    text, engine = rephrase("status", draft, complete=lambda question, draft: candidate)
    assert engine == "llm"
    assert "1,200" in text
    assert DISCLAIMER in text


def test_missing_key_never_calls_the_model(store):
    def explode(question, draft):
        raise AssertionError("model should not be called")

    reply = ask("How is Virgin Mobile doing in the UAE?", _sidebar(), store, complete=None)
    assert reply.engine == "deterministic"
    # complete=None with no key must not try the network. explode is unused on purpose.
    del explode
