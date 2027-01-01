"""The prices of one security: the days that have one, the gaps between them, and what is missing."""

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from enum import Enum
from typing import FrozenSet, List, Mapping, Optional, Tuple

from parse import Security

from .holdings import Holding

# above this many days a gap is long, and shares that are further from the first or the last price, or that
# are held on more days of a year without a price, have prices missing
LONG_GAP_DAYS = 7

# of the long gaps of one security, this many are listed
MOST_GAPS = 10

_DAY = timedelta(days=1)

# the days of a year, a leap year every fourth
_DAYS_OF_A_YEAR = Decimal("365.25")


class Missing(Enum):
    """Where prices are missing, in the order in which the page names it."""

    # the security has no price
    ALL = "all"
    # shares were held more than LONG_GAP_DAYS before the first price
    AT_THE_START = "at_the_start"
    # shares were held on a day in a long gap
    IN_BETWEEN = "in_between"
    # shares were held more than LONG_GAP_DAYS after the last price
    AT_THE_END = "at_the_end"


@dataclass(frozen=True)
class Gap:
    """The time from one price to the next."""

    # the day of the price before, and the day of the next price
    start: date
    end: date
    # a day between the two ended with shares
    held: bool

    @property
    def days(self) -> int:
        """From the one price to the next: 1 for two days in a row, 3 over a weekend."""
        return (self.end - self.start).days


@dataclass(frozen=True)
class Coverage:
    security: Security
    # held today, in all securities accounts together
    shares: Decimal
    # the day the first shares came; None if there never were any
    held_from: Optional[date]
    # the day the last shares left; None while shares are held, and if there never were any
    held_until: Optional[date]
    # the years without a price in which more than LONG_GAP_DAYS days ended with shares
    years_without_prices: FrozenSet[int]
    # how many days have a price
    prices: int
    first_price: Optional[date]
    last_price: Optional[date]
    # from the last price to today, 0 for a price dated after today; None without a price
    days_since_last_price: Optional[int]
    # year -> how many of its days have a price; a year without one is left out
    prices_per_year: Mapping[int, int]
    # how many prices a year has on average from the first price to the last; None with fewer than two prices
    average_per_year: Optional[Decimal]
    # the longest gap, of several the latest; None with fewer than two prices
    largest_gap: Optional[Gap]
    # how many gaps are long, and how many of them have shares
    long_gaps: int
    long_gaps_with_shares: int
    # the longest of the long gaps, at most MOST_GAPS, the longest first
    longest_gaps: Tuple[Gap, ...]
    missing: Tuple[Missing, ...]


def coverage_of(security: Security, holding: Holding, today: date) -> Coverage:
    days = _days_with_a_price(security)
    pairs = list(zip(days, days[1:]))
    # of gaps that are equally long the latest comes first
    largest = max(pairs, key=lambda pair: ((pair[1] - pair[0]).days, pair[0]), default=None)
    long_gaps = sorted(
        (_gap(start, end, holding) for start, end in pairs if (end - start).days > LONG_GAP_DAYS),
        key=lambda gap: (gap.days, gap.start),
        reverse=True,
    )
    prices_per_year = Counter(day.year for day in days)
    years = range(holding.first_day.year, holding.last_day.year + 1) if holding.periods else ()

    return Coverage(
        security=security,
        shares=holding.shares,
        held_from=holding.first_day,
        held_until=holding.sold_out,
        years_without_prices=frozenset(
            year
            for year in years
            if year not in prices_per_year
            and holding.days_with_shares(date(year, 1, 1), date(year, 12, 31)) > LONG_GAP_DAYS
        ),
        prices=len(days),
        first_price=days[0] if days else None,
        last_price=days[-1] if days else None,
        days_since_last_price=max((today - days[-1]).days, 0) if days else None,
        prices_per_year=dict(prices_per_year),
        average_per_year=_average_per_year(days),
        largest_gap=_gap(largest[0], largest[1], holding) if largest else None,
        long_gaps=len(long_gaps),
        long_gaps_with_shares=sum(1 for gap in long_gaps if gap.held),
        longest_gaps=tuple(long_gaps[:MOST_GAPS]),
        missing=tuple(_missing(days, long_gaps, holding)),
    )


def _days_with_a_price(security: Security) -> List[date]:
    """Oldest first. The price fetched last counts for its day, like one of the history."""
    days = {quote.date for quote in security.prices}
    if security.latest is not None:
        days.add(security.latest.date)
    return sorted(days)


def _average_per_year(days: List[date]) -> Optional[Decimal]:
    """The days of a year divided by the average gap: 52 for a price per week, 365.25 for one on every day."""
    if len(days) < 2:
        return None
    return _DAYS_OF_A_YEAR * (len(days) - 1) / (days[-1] - days[0]).days


def _gap(start: date, end: date, holding: Holding) -> Gap:
    return Gap(start, end, held=holding.days_with_shares(start + _DAY, end - _DAY) > 0)


def _missing(days: List[date], long_gaps: List[Gap], holding: Holding) -> List[Missing]:
    if not days:
        return [Missing.ALL]
    if not holding.periods:
        return []

    found = []
    if (days[0] - holding.first_day).days > LONG_GAP_DAYS:
        found.append(Missing.AT_THE_START)
    if any(gap.held for gap in long_gaps):
        found.append(Missing.IN_BETWEEN)
    if (holding.last_day - days[-1]).days > LONG_GAP_DAYS:
        found.append(Missing.AT_THE_END)
    return found
