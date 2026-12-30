"""The checks that need the transactions before: are the shares there that leave, or that pay a dividend?"""

from collections import defaultdict
from datetime import date
from decimal import Decimal
from typing import Dict, Iterable, Iterator, List

from calculate import Key, changes_of, in_booking_order
from parse import Transaction, TransactionKind

from .finding import Check, Finding

_ZERO = Decimal(0)


def check_holdings(transactions: Iterable[Transaction]) -> Iterator[Finding]:
    """Books the shares one transaction after the other, in the order that "taxes_germany" uses.

    Within a day shares come before they go, whatever the time of day says. So
    a sale is not reported because of the order in which a day was entered,
    and a sale before the purchase of the same day is not found.
    """
    transactions = list(transactions)

    held: Dict[Key, Decimal] = defaultdict(lambda: _ZERO)
    # security, by uuid -> the day its first shares came into a securities account
    first_shares: Dict[str, date] = {}

    for transaction in in_booking_order(transactions):
        for change in changes_of(transaction):
            before = held[change.key]
            held[change.key] = before + change.shares

            if change.shares > _ZERO:
                first_shares.setdefault(change.security.uuid, transaction.date)
            elif held[change.key] < _ZERO:
                # the count stays below zero, as Portfolio Performance counts it too: only the
                # shares that this transaction takes without their being there are missing here
                yield Finding(
                    Check.MORE_SHARES_THAN_HELD,
                    transaction,
                    held=max(before, _ZERO),
                    missing=min(-change.shares, -held[change.key]),
                )

    yield from _dividends_without_shares(transactions, first_shares)


def _dividends_without_shares(transactions: List[Transaction], first_shares: Dict[str, date]) -> Iterator[Finding]:
    """A dividend that was paid before the first share of its security came.

    A dividend after the last share was sold is not found: it is paid some
    days after the day that counts, and that day is often not in the file.
    """
    for transaction in transactions:
        if transaction.kind is not TransactionKind.DIVIDEND or transaction.security is None:
            continue

        first = first_shares.get(transaction.security.uuid)
        if first is None or transaction.date < first:
            yield Finding(Check.DIVIDEND_WITHOUT_SHARES, transaction)
