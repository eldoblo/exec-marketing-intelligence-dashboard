"""Mock connectors wired to one store."""

from __future__ import annotations

from dataclasses import dataclass

from emi.connectors.adjust import AdjustConnector
from emi.connectors.base import Connector
from emi.connectors.competitors import CompetitorConnector
from emi.connectors.compliance import ComplianceConnector
from emi.connectors.marketo import MarketoConnector
from emi.connectors.meltwater import MeltwaterConnector
from emi.store import Store


@dataclass
class Hub:
    marketo: MarketoConnector
    adjust: AdjustConnector
    meltwater: MeltwaterConnector
    competitors: CompetitorConnector
    compliance: ComplianceConnector

    def all(self) -> list[Connector]:
        return [self.marketo, self.adjust, self.meltwater, self.competitors, self.compliance]


def hub_for(store: Store) -> Hub:
    return Hub(
        marketo=MarketoConnector(store),
        adjust=AdjustConnector(store),
        meltwater=MeltwaterConnector(store),
        competitors=CompetitorConnector(store),
        compliance=ComplianceConnector(store),
    )
