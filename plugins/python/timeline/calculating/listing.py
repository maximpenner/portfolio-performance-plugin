"""Every transaction of the file, with or without a security, oldest first."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Iterable, Optional, Tuple

from calculate import Reference, References, fees_of, taxes_of
from parse import Transaction, TransactionKind

# the order in which the types are shown: what is traded, what it earns, what
# is paid in and out, what it costs, and what only moves
KIND_ORDER = (
    TransactionKind.PURCHASE,
    TransactionKind.SALE,
    TransactionKind.DIVIDEND,
    TransactionKind.INTEREST,
    TransactionKind.INTEREST_CHARGE,
    TransactionKind.DEPOSIT,
    TransactionKind.REMOVAL,
    TransactionKind.FEE,
    TransactionKind.FEE_REFUND,
    TransactionKind.TAX,
    TransactionKind.TAX_REFUND,
    TransactionKind.CASH_TRANSFER,
    TransactionKind.SECURITY_TRANSFER,
    TransactionKind.INBOUND_DELIVERY,
    TransactionKind.OUTBOUND_DELIVERY,
)


@dataclass(frozen=True)
class Entry:
    transaction: Transaction
    # contained in the amount of the transaction, in its currency
    fees: Decimal
    taxes: Decimal
    # the code that stands for the transaction
    reference: str
    # the transactions its note refers to
    refers_to: Tuple[Reference, ...]


@dataclass(frozen=True)
class Listing:
    # oldest first
    entries: Tuple[Entry, ...]
    # the types that occur, in the order of KIND_ORDER
    kinds: Tuple[TransactionKind, ...]
    first: Optional[date]
    last: Optional[date]


def calculate_listing(transactions: Iterable[Transaction]) -> Listing:
    ordered = sorted(transactions, key=lambda t: t.date_time)
    references = References(ordered)

    entries = tuple(
        Entry(
            transaction=transaction,
            fees=fees_of(transaction),
            taxes=taxes_of(transaction),
            reference=references.code_of(transaction),
            refers_to=references.found_in(transaction.note),
        )
        for transaction in ordered
    )

    occurring = {entry.transaction.kind for entry in entries}

    return Listing(
        entries=entries,
        kinds=tuple(kind for kind in KIND_ORDER if kind in occurring),
        first=entries[0].transaction.date if entries else None,
        last=entries[-1].transaction.date if entries else None,
    )
