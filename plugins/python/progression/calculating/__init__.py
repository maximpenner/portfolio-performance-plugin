"""Stage 2: the net worth, day by day, as ``plugins/shared/python/calculate`` calculates it.

Works on parsed objects only and returns plain result objects. No JSON, no
HTML and no formatting: it can be tested without a page.

One step cannot be done here: the period is entered in the page, so what is
found in it is calculated in the page, by ``extremes.js`` and
``exponential.js`` of this folder.
"""

from dataclasses import dataclass
from datetime import date
from typing import Iterable, Optional, Sequence, Tuple

from calculate import Currencies, DailyRates, NetWorth, calculate_net_worth, days_of
from parse import Document, Transaction


@dataclass(frozen=True)
class Results:
    """Everything the page shows before a period is entered."""

    # of the file; the net worth is in it
    currency: str
    # every day from the first to the last transaction; none without a transaction
    days: Tuple[date, ...]
    # those with a transaction, counted from 0, the first of the days
    booked: Tuple[int, ...]
    # set if the first transaction is too long ago to begin with it
    left_out_since: Optional[date]
    net_worth: NetWorth


def calculate(document: Document) -> Results:
    days, left_out_since = days_of(document.transactions)
    currencies = Currencies(document.file.base_currency, document.exchange_rates)

    return Results(
        currency=currencies.base_currency,
        days=days,
        booked=_booked(document.transactions, days),
        left_out_since=left_out_since,
        net_worth=calculate_net_worth(document.transactions, days, currencies, DailyRates(currencies, days)),
    )


def _booked(transactions: Iterable[Transaction], days: Sequence[date]) -> Tuple[int, ...]:
    return tuple(sorted({(entry.date - days[0]).days for entry in transactions if entry.date >= days[0]}))
