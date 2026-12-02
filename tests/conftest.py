import pytest

from emi.store import Store, get_store


@pytest.fixture(autouse=True)
def _no_live_model(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("EMI_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("DEMO_NEUTRAL_BRANDING", raising=False)


@pytest.fixture(scope="session")
def store() -> Store:
    return get_store()
