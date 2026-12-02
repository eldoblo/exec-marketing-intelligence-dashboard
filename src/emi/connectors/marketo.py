"""Mock Marketo connector.

A production connector would use Marketo's REST API for programs, leads and
activities, or the Bulk Extract API for large activity pulls, with client
credentials. It would land program performance and email totals in the same
two frames this mock returns: a weekly performance table and a campaign table.
"""

from __future__ import annotations

import pandas as pd

from emi.connectors.base import Connector
from emi.scope import Scope

WEEKLY_COLUMNS = [
    "brand",
    "market",
    "week_start",
    "leads",
    "leads_target",
    "mqls",
    "mqls_target",
    "sqls",
    "sqls_target",
    "sends",
    "opens",
    "clicks",
    "unsubscribes",
    "email_ctr_target",
]


class MarketoConnector(Connector):
    system = "Marketo"
    real_api = (
        "Marketo's REST API exposes programs, leads and activities. "
        "Bulk Extract is the usual path for email and program performance. "
        "This mock does not call it."
    )

    def fetch(self, scope: Scope) -> dict[str, pd.DataFrame]:
        weekly = self.store.weekly(scope)
        columns = [column for column in WEEKLY_COLUMNS if column in weekly.columns]
        return {
            "performance": weekly[columns].copy(),
            "campaigns": self.store.campaigns(scope),
        }
