"""What a security paid out per share in each year, before taxes, in the base currency of the file."""

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, FrozenSet, Iterable, List, Optional, Tuple

from calculate import Currencies
from parse import Transaction, TransactionKind

from ..income import gross_of

_ZERO = Decimal(0)

# Banks book the same payment of a fund some days apart. Hardly a fund pays more often than once a month
_SAME_PAYMENT = timedelta(days=10)

# security by uuid, year
Key = Tuple[str, int]


@dataclass(frozen=True)
class Distributions:
    per_share: Dict[Key, Decimal]
    # payments that could not be counted: no number of shares, or no exchange rate
    incomplete: FrozenSet[Key]

    def of(self, security_uuid: str, year: int) -> Decimal:
        return self.per_share.get((security_uuid, year), _ZERO)


@dataclass
class _Payment:
    """What a fund paid out at one time, as one or several banks booked it."""

    # the first booking
    day: date
    # cash accounts by uuid, each with the day of its bookings
    booked: Dict[Optional[str], date] = field(default_factory=dict)
    amount: Decimal = _ZERO
    shares: Decimal = _ZERO

    def includes(self, account: Optional[str], day: date) -> bool:
        """A booking in another account a few days later is the same payment, one in the same account is the next."""
        return day - self.day <= _SAME_PAYMENT and self.booked.get(account, day) == day


def calculate_distributions(transactions: Iterable[Transaction], currencies: Currencies) -> Distributions:
    """
    :param transactions: oldest first
    """
    payments: Dict[str, List[_Payment]] = defaultdict(list)
    incomplete = set()

    for transaction in transactions:
        if transaction.kind is not TransactionKind.DIVIDEND or transaction.security is None:
            continue

        gross = gross_of(transaction, currencies)

        if gross is None or not transaction.shares:
            incomplete.add((transaction.security.uuid, transaction.date.year))
            continue

        of_security = payments[transaction.security.uuid]
        account = transaction.account.uuid if transaction.account else None

        if not of_security or not of_security[-1].includes(account, transaction.date):
            of_security.append(_Payment(transaction.date))

        payment = of_security[-1]
        payment.booked[account] = transaction.date
        payment.amount += gross
        payment.shares += transaction.shares

    per_share: Dict[Key, Decimal] = defaultdict(lambda: _ZERO)

    for security, of_security in payments.items():
        for payment in of_security:
            per_share[(security, payment.day.year)] += payment.amount / payment.shares

    return Distributions(per_share=dict(per_share), incomplete=frozenset(incomplete))
