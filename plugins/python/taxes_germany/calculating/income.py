"""Dividends, distributions of funds and interest: what a bank taxes besides the sales and the Vorabpauschale.

They matter for the losses: a bank sets them off against every gain of the year,
see ``loss_pots.js``. The tax on them is listed too, see ``events.js``.
"""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, List, Optional, Sequence, Tuple

from calculate import Currencies, fees_of, taxes_of
from parse import Portfolio, Transaction, TransactionKind

from .accounts import is_booked_beside
from .tranches import Booking

# Interest that is charged is no income below zero: it cannot be set off
_KINDS = (TransactionKind.DIVIDEND, TransactionKind.INTEREST)


@dataclass(frozen=True)
class Income:
    transaction: Transaction
    # the bank that paid it
    portfolio: Portfolio
    # before fees and taxes, in the base currency; None without an exchange rate
    amount: Optional[Decimal]
    # the taxes booked with it, in the base currency; None without an exchange rate
    taxes: Optional[Decimal]


def gross_of(transaction: Transaction, currencies: Currencies) -> Optional[Decimal]:
    """What was paid out, in the base currency; None without an exchange rate."""
    # booked is what arrived; fees and taxes were taken off before
    booked = transaction.amount.amount + fees_of(transaction) + taxes_of(transaction)
    return currencies.to_base(booked, transaction.amount.currency, transaction.date)


def income_of(
    transactions: Sequence[Transaction], booking: Booking, portfolios: Sequence[Portfolio], currencies: Currencies
) -> Tuple[Income, ...]:
    """By day. What cannot belong to a securities account is left out.

    :param portfolios: those that ever held shares, in the order of the file
    """
    held: Dict[Tuple[str, str], Decimal] = defaultdict(Decimal)
    steps = iter(booking.steps)
    step = next(steps, None)
    found: List[Income] = []

    paid = [transaction for transaction in transactions if transaction.kind in _KINDS]
    for transaction in sorted(paid, key=lambda one: one.date_time):
        while step is not None and step.transaction.date <= transaction.date:
            for position in step.positions:
                held[(position.portfolio.uuid, position.security.uuid)] = position.shares
            step = next(steps, None)

        portfolio = _portfolio_of(transaction, portfolios, held)
        if portfolio is not None:
            taxes = currencies.to_base(taxes_of(transaction), transaction.amount.currency, transaction.date)
            found.append(Income(transaction, portfolio, gross_of(transaction, currencies), taxes))
    return tuple(found)


def _portfolio_of(
    transaction: Transaction, portfolios: Sequence[Portfolio], held: Dict[Tuple[str, str], Decimal]
) -> Optional[Portfolio]:
    """The securities account that uses the cash account; among several of them the one with the most shares."""
    using = [portfolio for portfolio in portfolios if is_booked_beside(transaction, portfolio)]
    security = transaction.security

    if security is None:
        return using[0] if using else None

    def shares_in(portfolio: Portfolio) -> Decimal:
        return held.get((portfolio.uuid, security.uuid), Decimal(0))

    # a cash account that belongs to none of them: the one that holds the security
    choices = using or [portfolio for portfolio in portfolios if shares_in(portfolio) > 0]
    return max(choices, key=shares_in, default=None)
