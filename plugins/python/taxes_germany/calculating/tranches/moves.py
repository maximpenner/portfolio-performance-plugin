"""The transactions that do not say everything about the shares they move: what can be entered for them.

- An inbound delivery does not say where its shares were before.
- A transfer and an outbound delivery do not say which shares they took, if
  only a part of them left.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, Optional, Tuple

from parse import Transaction, TransactionKind

from .booking import Booking
from .tranche import Tranches, shares_of

_ZERO = Decimal(0)

_LEAVING = (TransactionKind.SECURITY_TRANSFER, TransactionKind.OUTBOUND_DELIVERY)

# a bank takes some weeks to move shares to another one
_LONGEST_WAY = timedelta(days=90)


@dataclass(frozen=True)
class Arrival:
    """An inbound delivery."""

    transaction: Transaction
    # the outbound deliveries with which its shares can have left another securities account
    sources: Tuple[Transaction, ...]

    @property
    def likely_source(self) -> Optional[Transaction]:
        """The last one with the same number of shares, if it was not long before."""
        likely = [
            source
            for source in self.sources
            if source.shares == self.transaction.shares and self.transaction.date - source.date <= _LONGEST_WAY
        ]
        return likely[-1] if likely else None


@dataclass(frozen=True)
class Choice:
    """Shares that a transaction could have taken."""

    # the transaction that had brought them
    acquisition: Transaction
    # when they were bought
    acquired: date
    held: Decimal
    taken: Decimal


@dataclass(frozen=True)
class Departure:
    """A transfer or an outbound delivery that took only a part of the shares."""

    transaction: Transaction
    # the oldest shares first
    choices: Tuple[Choice, ...]


def arrivals_of(booking: Booking) -> Tuple[Arrival, ...]:
    """In the order of booking."""
    transactions = [step.transaction for step in booking.steps]
    left = [t for t in transactions if t.kind is TransactionKind.OUTBOUND_DELIVERY]

    return tuple(
        Arrival(
            transaction=transaction,
            sources=tuple(t for t in left if t.security == transaction.security and t.date <= transaction.date),
        )
        for transaction in transactions
        if transaction.kind is TransactionKind.INBOUND_DELIVERY
    )


def departures_of(booking: Booking) -> Tuple[Departure, ...]:
    """In the order of booking. Not those that took everything, or that found the shares of one transaction only."""
    result = []

    for step in booking.steps:
        if step.transaction.kind not in _LEAVING or shares_of(step.before) <= step.transaction.shares:
            continue

        taken = _by_acquisition(step.taken)
        choices = tuple(
            Choice(acquisition, acquired, held, taken[acquisition.uuid][2] if acquisition.uuid in taken else _ZERO)
            for acquisition, acquired, held in _by_acquisition(step.before).values()
        )
        if len(choices) > 1:
            result.append(Departure(step.transaction, choices))

    return tuple(result)


def _by_acquisition(tranches: Tranches) -> Dict[str, Tuple[Transaction, date, Decimal]]:
    """The shares of each transaction that had brought some of them, by its uuid."""
    found: Dict[str, Tuple[Transaction, date, Decimal]] = {}

    for tranche in tranches:
        for part in tranche.parts:
            shares = found[part.acquisition.uuid][2] if part.acquisition.uuid in found else _ZERO
            found[part.acquisition.uuid] = (part.acquisition, tranche.acquired.date(), shares + part.shares)

    return found
