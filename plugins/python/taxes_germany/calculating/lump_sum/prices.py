"""Prices of a security at the start and at the end of a year."""

from bisect import bisect_right
from datetime import date
from typing import Optional, Sequence

from calculate import prices_of
from parse import Quote, Security

_JANUARY = 1
_DECEMBER = 12


def first_price_of_year(security: Security, year: int) -> Optional[Quote]:
    """The first price in January. Without one, the last price of the December before."""
    end_of_last_year = date(year - 1, 12, 31)
    position = _count_until(security.prices, end_of_last_year)

    if position < len(security.prices):
        first = security.prices[position]
        if (first.date.year, first.date.month) == (year, _JANUARY):
            return first

    before = security.prices[position - 1] if position else None
    if before is not None and (before.date.year, before.date.month) == (year - 1, _DECEMBER):
        return before
    return None


def last_price_of_year(security: Security, year: int, today: date) -> Optional[Quote]:
    """The last price in December. In the running year, the latest price of the year, also if it was only fetched yet
    and is not in the history."""
    prices = [Quote(day, value) for day, value in prices_of(security)]
    position = _count_until(prices, min(date(year, 12, 31), today))
    last = prices[position - 1] if position else None

    if last is None or last.date.year != year:
        return None
    if year < today.year and last.date.month != _DECEMBER:
        return None
    return last


def _count_until(quotes: Sequence[Quote], day: date) -> int:
    """How many quotes there are up to a day."""
    return bisect_right([quote.date for quote in quotes], day)
