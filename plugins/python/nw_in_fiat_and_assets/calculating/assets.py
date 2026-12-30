"""What one unit of an asset costs on each day: a share of a fund, or whatever its prices are for."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Iterable, List, Optional, Sequence, Tuple

from calculate import DailyRates, latest_on, prices_of
from parse import Security


@dataclass(frozen=True)
class Asset:
    """A security of the file, held or not, into which the net worth can be converted."""

    uuid: str
    name: str
    # the first and the last day of its prices, which can be outside of the days of the chart
    first_price: date
    last_price: date
    # the day of the chart on which "prices" begin, counted from 0
    start: int
    # in the currency of the file, for each day from there to the last one with a price known
    prices: Tuple[Decimal, ...]


def calculate_assets(
    securities: Iterable[Security], days: Sequence[date], rates: DailyRates
) -> Tuple[Tuple[Asset, ...], Tuple[str, ...]]:
    """The assets in the order of their names, and the names of the securities that have no price on any of the days."""
    assets: List[Asset] = []
    without_price: List[str] = []

    for security in sorted(securities, key=lambda entry: entry.name.casefold()):
        asset = _asset(security, days, rates)
        if asset is None:
            without_price.append(security.name)
        else:
            assets.append(asset)

    return tuple(assets), tuple(without_price)


def _asset(security: Security, days: Sequence[date], rates: DailyRates) -> Optional[Asset]:
    # a price of zero says that there is none; nothing can be converted with it
    prices = [(day, price) for day, price in prices_of(security) if price > 0]
    rate = rates.of(security.currency)
    if not prices or not days or rate is None:
        return None

    first, last = prices[0][0], prices[-1][0]
    start = max(0, (first - days[0]).days)
    end = min(len(days), (last - days[0]).days + 1)
    if start >= end:
        return None

    return Asset(
        uuid=security.uuid,
        name=security.name,
        first_price=first,
        last_price=last,
        start=start,
        prices=tuple(
            price * rate[index] for index, price in enumerate(latest_on(prices, days[start:end]), start=start)
        ),
    )
