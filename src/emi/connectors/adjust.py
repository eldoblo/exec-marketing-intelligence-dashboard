"""Mock Adjust connector.

A production connector would query Adjust's Report Service API for KPIs by
app, network and period: installs, cost, retention cohorts and in-app events.
This mock returns those ideas as a weekly rollup and a channel breakdown.
"""

from __future__ import annotations

import pandas as pd

from emi.connectors.base import Connector
from emi.scope import Scope

WEEKLY_COLUMNS = [
    "brand",
    "market",
    "week_start",
    "installs",
    "installs_target",
    "paid_installs",
    "spend",
    "cpi_target",
    "onboarded",
    "transacting",
    "o2t_target",
    "d1_retained",
    "d7_retained",
    "d30_retained",
    "d7_target",
    "inapp_events",
    "new_customers",
    "new_customers_target",
]


class AdjustConnector(Connector):
    system = "Adjust"
    real_api = (
        "Adjust's Report Service API returns KPI queries by app, tracker and "
        "network, including installs, cost, cohort retention and events. "
        "This mock does not call it."
    )

    def fetch(self, scope: Scope) -> dict[str, pd.DataFrame]:
        weekly = self.store.weekly(scope)
        columns = [column for column in WEEKLY_COLUMNS if column in weekly.columns]
        return {
            "performance": weekly[columns].copy(),
            "channels": self.store.channels(scope),
        }
