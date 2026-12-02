"""Mock Meltwater connector.

A production connector would export a saved search from Meltwater's listening
API: mention counts, sentiment and a source breakdown. This mock returns a
weekly coverage table and an outlet table from the seeded store.
"""

from __future__ import annotations

import pandas as pd

from emi.connectors.base import Connector
from emi.scope import Scope

WEEKLY_COLUMNS = [
    "brand",
    "market",
    "week_start",
    "mentions",
    "mentions_target",
    "positive",
    "neutral",
    "negative",
    "sentiment_target",
    "sov",
    "sov_target",
]


class MeltwaterConnector(Connector):
    system = "Meltwater"
    real_api = (
        "Meltwater's listening and export APIs return mentions, sentiment and "
        "source breakdowns for a saved search. This mock does not call them."
    )

    def fetch(self, scope: Scope) -> dict[str, pd.DataFrame]:
        weekly = self.store.weekly(scope)
        columns = [column for column in WEEKLY_COLUMNS if column in weekly.columns]
        return {
            "coverage": weekly[columns].copy(),
            "outlets": self.store.outlets(scope),
        }
