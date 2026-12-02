"""Mock competitor feed.

This is a stand-in for a competitive-intelligence log an analyst would keep.
It is not a scraper. The brand names are fictional placeholders.
"""

from __future__ import annotations

import pandas as pd

from emi.connectors.base import Connector
from emi.scope import Scope


class CompetitorConnector(Connector):
    system = "Competitor log"
    real_api = (
        "In a live desk this would be a maintained research log of offers, "
        "pricing notes, campaigns and social activity. The names in this demo "
        "are fictional placeholders, not real companies, and nothing is scraped."
    )

    def fetch(self, scope: Scope) -> dict[str, pd.DataFrame]:
        return {
            "sov": self.store.competitor_sov(scope),
            "moves": self.store.moves(scope),
        }
