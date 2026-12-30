"""For the tests of what is calculated day by day: short ways to make securities, transactions and exchange rates.

The test that imports this has the shared library on its path.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional, Tuple

from parse import Account, ExchangeRates, Money, Portfolio, Quote, Security, Transaction, TransactionKind

EURO = Account(uuid="A", name="Cash EUR", currency="EUR", retired=False)
DOLLAR = Account(uuid="B", name="Cash USD", currency="USD", retired=False)
DEPOT = Portfolio(uuid="P", name="Depot", retired=False, reference_account=None)


def quotes(*values: Tuple[str, str]) -> Tuple[Quote, ...]:
    return tuple(Quote(date.fromisoformat(day), Decimal(value)) for day, value in values)


def security(
    *prices: Tuple[str, str],
    name: str = "Example ETF",
    currency: Optional[str] = "EUR",
    latest: Optional[Tuple[str, str]] = None,
) -> Security:
    """:param prices: each a day and the price of one share"""
    return Security(
        uuid=name,
        name=name,
        currency=currency,
        isin=None,
        wkn=None,
        ticker=None,
        retired=False,
        prices=quotes(*prices),
        latest=quotes(latest)[0] if latest else None,
    )


def booking(
    kind: TransactionKind,
    when: str,
    amount: str,
    account: Optional[Account] = None,
    shares: Optional[str] = None,
    of: Optional[Security] = None,
    currency: str = "EUR",
    **others: Any,
) -> Transaction:
    """:param when: a day, or a day with a time of day: "2024-03-01T09:30:00" """
    return Transaction(
        uuid="%s %s" % (kind.value, when),
        kind=kind,
        date_time=datetime.fromisoformat(when),
        amount=Money(Decimal(amount), account.currency if account else currency),
        account=account,
        shares=Decimal(shares) if shares else None,
        security=of,
        portfolio=DEPOT if of else None,
        **others,
    )


def dollars(*values: Tuple[str, str]) -> Tuple[ExchangeRates, ...]:
    """What one euro costs in dollars, from each day on."""
    return (ExchangeRates(base="EUR", term="USD", rates=quotes(*values)),)
