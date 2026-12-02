"""In-memory store over the seeded frames.

Connectors and the agent read through this object. Frames are treated as
immutable; filters return copies.
"""

from __future__ import annotations

from functools import lru_cache

import pandas as pd

from emi.catalog import BRANDS, COVERAGE, MARKETS
from emi.generate import generate
from emi.scope import Scope

DATE_COLUMNS = ("week_start", "start_date", "end_date", "opened_on", "updated_on")


class Store:
    def __init__(self, frames: dict[str, pd.DataFrame]):
        self.weekly_all = frames["weekly"]
        self.channels_all = frames["channels"]
        self.campaigns_all = frames["campaigns"]
        self.outlets_all = frames["outlets"]
        self.competitor_sov_all = frames["competitor_sov"]
        self.moves_all = frames["moves"]
        self.risks_all = frames["risks"]

    def weekly(self, scope: Scope) -> pd.DataFrame:
        return _filter_frame(self.weekly_all, scope, "week_start")

    def history(self, scope: Scope) -> pd.DataFrame:
        return _filter_frame(self.weekly_all, scope, None)

    def channels(self, scope: Scope) -> pd.DataFrame:
        return _filter_frame(self.channels_all, scope, "week_start")

    def campaigns(self, scope: Scope) -> pd.DataFrame:
        return _filter_overlap(self.campaigns_all, scope)

    def outlets(self, scope: Scope) -> pd.DataFrame:
        return _filter_frame(self.outlets_all, scope, "week_start")

    def competitor_sov(self, scope: Scope) -> pd.DataFrame:
        narrowed = self._competitor_scope(scope)
        return _filter_frame(self.competitor_sov_all, narrowed, "week_start")

    def moves(self, scope: Scope) -> pd.DataFrame:
        narrowed = self._competitor_scope(scope)
        return _filter_frame(self.moves_all, narrowed, "week_start")

    def risks(self, scope: Scope) -> pd.DataFrame:
        return _filter_frame(self.risks_all, scope, None)

    def markets_in_view(self, scope: Scope) -> list[str]:
        frame = self.history(scope)
        present = set(frame["market"].unique()) if not frame.empty else set()
        return [market for market in MARKETS if market in present]

    def brands_in_view(self, scope: Scope) -> list[str]:
        frame = self.history(scope)
        present = set(frame["brand"].unique()) if not frame.empty else set()
        return [brand for brand in BRANDS if brand in present]

    def _competitor_scope(self, scope: Scope) -> Scope:
        """Competitor rows have no brand. Limit them to markets the brand filter actually covers."""
        markets = self.markets_in_view(scope)
        if scope.markets is not None:
            markets = [market for market in markets if market in scope.markets]
        return Scope(brands=None, markets=tuple(markets), start=scope.start, end=scope.end)


def _filter_frame(frame: pd.DataFrame, scope: Scope, date_col: str | None) -> pd.DataFrame:
    out = frame
    if scope.brands is not None and "brand" in out.columns:
        out = out[out["brand"].isin(scope.brands)]
    if scope.markets is not None and "market" in out.columns:
        out = out[out["market"].isin(scope.markets)]
    if date_col is not None and date_col in out.columns:
        start = pd.Timestamp(scope.start)
        end = pd.Timestamp(scope.end)
        out = out[(out[date_col] >= start) & (out[date_col] <= end)]
    return out.copy()


def _filter_overlap(frame: pd.DataFrame, scope: Scope) -> pd.DataFrame:
    out = frame
    if scope.brands is not None and "brand" in out.columns:
        out = out[out["brand"].isin(scope.brands)]
    if scope.markets is not None and "market" in out.columns:
        out = out[out["market"].isin(scope.markets)]
    start = pd.Timestamp(scope.start)
    end = pd.Timestamp(scope.end)
    out = out[(out["end_date"] >= start) & (out["start_date"] <= end)]
    return out.copy()


def coverage_pairs(brands: tuple[str, ...] | None, markets: tuple[str, ...] | None) -> list[tuple[str, str]]:
    brand_list = brands or BRANDS
    market_list = markets or MARKETS
    return [(brand, market) for brand in brand_list for market in market_list if market in COVERAGE[brand]]


def empty_reason(scope: Scope, store: Store) -> str | None:
    """Return a user-facing explanation when the scope has no weekly rows."""
    ranged = store.weekly(scope)
    if not ranged.empty:
        return None
    pairs = coverage_pairs(scope.brands, scope.markets)
    if not pairs:
        lines = [
            "No synthetic series is seeded for this brand and market selection.",
            _coverage_hint(scope),
            "Zeros are not shown. A zero would look like a result, and this view has no seeded series.",
        ]
        return " ".join(lines)
    return (
        "This brand and market are in the demo footprint, but no seeded week falls inside the date range. "
        "The series runs from 2 Jun 2025 through the week of 23 Nov 2026."
    )


def _coverage_hint(scope: Scope) -> str:
    if scope.brands and len(scope.brands) == 1:
        brand = scope.brands[0]
        markets = ", ".join(COVERAGE[brand])
        hint = f"Seeded markets for {brand}: {markets}."
    elif scope.markets and len(scope.markets) == 1:
        market = scope.markets[0]
        brands = [brand for brand, markets in COVERAGE.items() if market in markets]
        hint = f"Seeded brands in {market}: {', '.join(brands)}."
    else:
        hint = "Pick a single brand to see which markets are seeded for it."
    if scope.brands and scope.markets and len(scope.brands) == 1 and len(scope.markets) == 1:
        market = scope.markets[0]
        brands = [brand for brand, markets in COVERAGE.items() if market in markets]
        if brands and scope.brands[0] not in brands:
            hint += f" Seeded brands in {market}: {', '.join(brands)}."
    return hint


@lru_cache(maxsize=1)
def get_store() -> Store:
    return Store(generate())
