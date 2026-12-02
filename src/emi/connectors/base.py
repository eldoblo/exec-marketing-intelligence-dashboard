"""Connector seam.

A live connector would implement ``fetch`` by calling the vendor and mapping
the response onto the frames documented on each subclass. These classes are
mocks: ``mode`` is always ``mock``, and ``fetch`` reads the seeded store.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

from emi.branding import label_vendor, scrub
from emi.scope import Scope
from emi.store import Store


class Connector(ABC):
    system: str
    mode: str = "mock"
    # General description of the real product API. Not a request recipe.
    real_api: str

    def __init__(self, store: Store):
        self.store = store

    @abstractmethod
    def fetch(self, scope: Scope) -> dict[str, pd.DataFrame]:
        """Return named frames already limited to ``scope``."""

    def health(self) -> dict[str, str]:
        return {
            "system": label_vendor(self.system),
            "mode": self.mode,
            "status": "ok",
            "summary": scrub(self.real_api),
        }
