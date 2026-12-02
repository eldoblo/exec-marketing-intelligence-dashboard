from datetime import date

from emi.connectors import hub_for
from emi.scope import Scope


def test_connectors_are_mocks_and_respect_scope(store):
    hub = hub_for(store)
    scope = Scope(brands=("Virgin Mobile",), markets=("UAE",), start=date(2026, 9, 7), end=date(2026, 11, 23))
    for connector in hub.all():
        health = connector.health()
        assert health["mode"] == "mock"
        assert health["status"] == "ok"
        assert health["summary"]
        frames = connector.fetch(scope)
        assert frames
        for frame in frames.values():
            if "brand" in frame.columns and not frame.empty:
                assert set(frame["brand"]) == {"Virgin Mobile"}
            if "market" in frame.columns and not frame.empty:
                assert set(frame["market"]) <= {"UAE"}


def test_marketo_campaign_funnel(store):
    scope = Scope(brands=("Friendi Pay",), markets=("Mexico",), start=date(2025, 6, 2), end=date(2026, 11, 23))
    campaigns = hub_for(store).marketo.fetch(scope)["campaigns"]
    assert not campaigns.empty
    assert (campaigns["leads"] >= campaigns["mqls"]).all()
    assert (campaigns["mqls"] >= campaigns["sqls"]).all()


def test_compliance_items_are_labelled(store):
    scope = Scope(brands=("Friendi Pay",), markets=("KSA",), start=date(2026, 1, 1), end=date(2026, 11, 23))
    risks = hub_for(store).compliance.fetch(scope)["risks"]
    assert set(risks["status"]) <= {"Open", "In review", "Changes requested", "Escalated", "Cleared"}
    assert "Guaranteed cashback wording" in set(risks["title"])
