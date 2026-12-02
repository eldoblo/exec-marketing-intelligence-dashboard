"""Shared filter object for the dashboard, connectors and agent."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from emi.catalog import BRANDS, MARKETS


@dataclass(frozen=True)
class Scope:
    """Brand and market tuples are None when the filter means 'all covered'."""

    brands: tuple[str, ...] | None
    markets: tuple[str, ...] | None
    start: date
    end: date

    def brand_label(self) -> str:
        if not self.brands:
            return "All covered brands"
        if len(self.brands) == 1:
            return self.brands[0]
        return ", ".join(self.brands)

    def market_label(self) -> str:
        if not self.markets:
            return "All covered markets"
        if len(self.markets) == 1:
            return self.markets[0]
        return ", ".join(self.markets)

    def label(self) -> str:
        return f"{self.brand_label()} · {self.market_label()}"


def scope_from_sidebar(
    brand_choice: str,
    market_choice: str,
    start: date,
    end: date,
) -> Scope:
    brands = None if brand_choice.startswith("All") else (brand_choice,)
    if market_choice.startswith("All"):
        markets = None
    elif market_choice == "GCC":
        markets = ("UAE", "KSA", "Kuwait", "Oman")
    else:
        markets = (market_choice,)
    if start > end:
        start, end = end, start
    return Scope(brands=brands, markets=markets, start=start, end=end)


def brand_choices() -> list[str]:
    return ["All covered brands", *BRANDS]


def market_choices() -> list[str]:
    return ["All covered markets", "GCC", *MARKETS]
