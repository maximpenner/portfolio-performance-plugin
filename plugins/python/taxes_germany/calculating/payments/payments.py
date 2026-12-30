"""The transactions that can have paid the tax on a Vorabpauschale, a sale, or a dividend or interest.

- Taxes and tax refunds: what a bank took or gave back, or what the tax
  office got with the tax return.
- Withdrawals and deposits: a file in which the payment to the tax office is
  booked like that.

Portfolio Performance knows taxes, but not what they are for. ``assignment.py``
finds out what the transaction itself says; everything else is entered in the
page, by the reference of the transaction, see docs/references.md.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Mapping, Optional, Sequence, Tuple

from calculate import Currencies, References, fees_of, taxes_of
from parse import Transaction, TransactionKind

from ..lump_sum import LumpSum
from .assignment import Assignment, assign

# what is paid counts above zero, what comes back below it
_SIGNS: Mapping[TransactionKind, int] = {
    TransactionKind.TAX: 1,
    TransactionKind.TAX_REFUND: -1,
    TransactionKind.REMOVAL: 1,
    TransactionKind.DEPOSIT: -1,
}


@dataclass(frozen=True)
class Payment:
    transaction: Transaction
    # the code that stands for the transaction
    reference: str
    # contained in the amount of the transaction, in its currency
    fees: Decimal
    taxes: Decimal
    # what was paid, below zero if it came back; in the base currency with the exchange rate of the day,
    # None without one
    amount: Optional[Decimal]
    # what the transaction says itself; None if it says nothing
    assignment: Optional[Assignment]
    # the same if the bank is abroad: it is another year if none is written in the transaction
    assignment_abroad: Optional[Assignment]

    @property
    def is_tax(self) -> bool:
        """Booked as a tax, and not as a withdrawal or a deposit."""
        return self.transaction.kind in (TransactionKind.TAX, TransactionKind.TAX_REFUND)


def payments_of(
    transactions: Sequence[Transaction], lump_sum: LumpSum, currencies: Currencies
) -> Tuple[Payment, ...]:
    """
    :param transactions: all of the file: a code is as long as it takes to tell them apart
    """
    references = References(transactions)

    return tuple(
        Payment(
            transaction=transaction,
            reference=references.code_of(transaction),
            fees=fees_of(transaction),
            taxes=taxes_of(transaction),
            amount=currencies.to_base(
                transaction.amount.amount * _SIGNS[transaction.kind], transaction.amount.currency, transaction.date
            ),
            assignment=assign(transaction, lump_sum),
            assignment_abroad=assign(transaction, lump_sum, is_abroad=True),
        )
        for transaction in transactions
        if transaction.kind in _SIGNS
    )
