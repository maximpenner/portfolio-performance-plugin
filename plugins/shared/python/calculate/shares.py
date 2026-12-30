"""What a transaction does to the shares that a securities account holds."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Tuple

from parse import Portfolio, Security, Transaction, TransactionKind

from .order import INCOMING, moves_shares

# securities account and security, by uuid
Key = Tuple[str, str]


@dataclass(frozen=True)
class Change:
    """Shares of a security that come into a securities account or leave it."""

    portfolio: Portfolio
    security: Security
    # above zero: they come; below zero: they leave
    shares: Decimal

    @property
    def key(self) -> Key:
        return (self.portfolio.uuid, self.security.uuid)


def changes_of(transaction: Transaction) -> Tuple[Change, ...]:
    """One change per securities account the transaction touches; the sending one first.

    A transfer has two, unless the receiving securities account is missing.
    A transaction that moves no shares has none.
    """
    if not moves_shares(transaction):
        return ()

    security = transaction.security

    if transaction.kind in INCOMING:
        return (Change(transaction.portfolio, security, transaction.shares),)

    leaving = Change(transaction.portfolio, security, -transaction.shares)

    if transaction.kind is TransactionKind.SECURITY_TRANSFER and transaction.target_portfolio is not None:
        return (leaving, Change(transaction.target_portfolio, security, transaction.shares))

    return (leaving,)
