"""The check for transactions that were entered twice."""

from collections import defaultdict
from typing import Dict, Iterable, Iterator, List, Optional

from parse import Transaction

from .finding import Check, Finding


def check_duplicates(transactions: Iterable[Transaction]) -> Iterator[Finding]:
    """Transactions of one day that are the same in type, security, accounts, shares and amount.

    The time of day does not count: an import of the bank has one, the same
    transaction entered by hand has none.
    """
    same: Dict[tuple, List[Transaction]] = defaultdict(list)
    for transaction in transactions:
        same[_looks(transaction)].append(transaction)

    for group in same.values():
        if len(group) > 1:
            for transaction in group:
                yield Finding(Check.DUPLICATE, transaction, count=len(group))


def _looks(transaction: Transaction) -> tuple:
    return (
        transaction.kind,
        transaction.date,
        transaction.amount,
        transaction.target_amount,
        transaction.shares,
        _uuid(transaction.security),
        _uuid(transaction.portfolio),
        _uuid(transaction.account),
        _uuid(transaction.target_portfolio),
        _uuid(transaction.target_account),
    )


def _uuid(named) -> Optional[str]:
    return named.uuid if named else None
