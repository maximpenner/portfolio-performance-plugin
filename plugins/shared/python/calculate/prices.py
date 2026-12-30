"""The prices Portfolio Performance knows of a security."""

from datetime import date
from decimal import Decimal
from typing import List, Tuple

from parse import Security


def prices_of(security: Security) -> List[Tuple[date, Decimal]]:
    """The history, and the price fetched last unless the history is newer. Oldest first."""
    prices = [(quote.date, quote.value) for quote in security.prices]
    latest = security.latest

    if latest is not None and (not prices or latest.date >= prices[-1][0]):
        prices.append((latest.date, latest.value))

    return prices
