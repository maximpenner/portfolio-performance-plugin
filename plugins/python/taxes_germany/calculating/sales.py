"""The sales of the past: which shares each one took, and what it brought."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Mapping, Optional, Tuple

from calculate import Currencies, taxes_of
from parse import Transaction, TransactionKind

from parsing import Acquisition

from .lots import Lot, lots_of
from .tranches import Booking, Step


@dataclass(frozen=True)
class PastSale:
    transaction: Transaction
    # what it took, the oldest shares first
    lots: Tuple[Lot, ...]
    # for one share: after the fees of the sale, before taxes. In the base currency with the exchange rate
    # of the day; None without one
    proceeds: Optional[Decimal]
    # the taxes booked with it, in the base currency; None without an exchange rate
    taxes: Optional[Decimal]

    @property
    def is_covered(self) -> bool:
        """False if the securities account held fewer shares than were sold."""
        return sum((lot.shares for lot in self.lots), Decimal(0)) == self.transaction.shares


def past_sales_of(
    booking: Booking, year: int, currencies: Currencies, acquired: Mapping[str, Acquisition]
) -> Tuple[PastSale, ...]:
    """In the order of booking.

    :param year: the running one: a sale can be dated later, but no Vorabpauschale is known for later years
    :param acquired: what is entered for inbound deliveries, by their uuid
    """
    return tuple(
        _past_sale(step, year, currencies, acquired)
        for step in booking.steps
        if step.transaction.kind is TransactionKind.SALE
    )


def _past_sale(
    step: Step, year: int, currencies: Currencies, acquired: Mapping[str, Acquisition]
) -> PastSale:
    transaction = step.transaction
    amount = transaction.amount
    taxes = taxes_of(transaction)

    return PastSale(
        transaction=transaction,
        # none for the year of the sale: at its end the shares are not held any more
        lots=lots_of(step.taken, min(transaction.date.year, year + 1), currencies, acquired),
        # booked is what arrived; the fees were taken off before, and so were the taxes
        proceeds=currencies.to_base(
            (amount.amount + taxes) / transaction.shares, amount.currency, transaction.date
        ),
        taxes=currencies.to_base(taxes, amount.currency, transaction.date),
    )
