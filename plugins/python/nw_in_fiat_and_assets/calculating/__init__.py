"""Stage 2: the net worth and the prices of the assets, day by day.

The net worth itself is calculated by ``plugins/shared/python/calculate``.

Works on parsed objects only and returns plain result objects. No JSON, no
HTML and no formatting: a module here can be tested without a page.

One step cannot be done here: the asset is chosen in the page, so the net worth
is converted in the page, by ``conversion.js`` of this folder.
"""

from dataclasses import dataclass
from datetime import date
from typing import Optional, Tuple

from calculate import Currencies, DailyRates, NetWorth, calculate_net_worth, days_of
from parse import Document

from .assets import Asset, calculate_assets


@dataclass(frozen=True)
class Results:
    """Everything the page shows."""

    # of the file; the net worth and the prices of the assets are in it
    currency: str
    # every day from the first to the last transaction; none without a transaction
    days: Tuple[date, ...]
    # set if the first transaction is too long ago to begin with it
    left_out_since: Optional[date]
    net_worth: NetWorth
    # those that have a price on at least one of the days, by name
    assets: Tuple[Asset, ...]
    # names of the other securities, which cannot be chosen
    without_price: Tuple[str, ...]


def calculate(document: Document) -> Results:
    days, left_out_since = days_of(document.transactions)
    currencies = Currencies(document.file.base_currency, document.exchange_rates)
    rates = DailyRates(currencies, days)
    assets, without_price = calculate_assets(document.securities, days, rates)

    return Results(
        currency=currencies.base_currency,
        days=days,
        left_out_since=left_out_since,
        net_worth=calculate_net_worth(document.transactions, days, currencies, rates),
        assets=assets,
        without_price=without_price,
    )
