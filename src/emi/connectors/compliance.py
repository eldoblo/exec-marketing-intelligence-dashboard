"""Mock compliance and brand-safety register.

A live desk would read the ad-claim and brand-safety log kept with legal and
communications. These rows are fictional review items for the demo.
"""

from __future__ import annotations

import pandas as pd

from emi.connectors.base import Connector
from emi.scope import Scope


class ComplianceConnector(Connector):
    system = "Compliance register"
    real_api = (
        "A live source would be the ad-claim, regulatory and brand-safety "
        "register kept with legal and communications. These items are fictional."
    )

    def fetch(self, scope: Scope) -> dict[str, pd.DataFrame]:
        return {"risks": self.store.risks(scope)}
