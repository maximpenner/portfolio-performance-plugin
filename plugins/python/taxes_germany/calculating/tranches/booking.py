"""Books every transaction with a security, one after the other, and checks the tranches after each one.

German banks sell the shares of a securities account in the order in which
they were acquired (first in, first out). A transfer to another securities
account moves the oldest shares, and they keep the day and the price of their
purchase. Every tranche remembers what the transactions did to it: its
history, and where its shares were.
"""

from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date, datetime, time
from decimal import Decimal
from typing import Dict, Iterable, List, Optional, Tuple

from calculate import Key, changes_of, fees_of, in_booking_order, taxes_of
from parse import Portfolio, Security, Transaction, TransactionKind

from parsing import Acquisition, Arrangements

from .tranche import (
    Event,
    Origin,
    Part,
    Stay,
    Tranche,
    Tranches,
    add,
    record,
    shares_like,
    shares_of,
    take_chosen,
)

_ZERO = Decimal(0)

# what brings shares into a securities account
_ORIGINS = {
    TransactionKind.PURCHASE: Origin.PURCHASE,
    TransactionKind.INBOUND_DELIVERY: Origin.DELIVERY,
}


@dataclass(frozen=True)
class Check:
    """After a transaction: do the tranches of a security in a securities account add up?"""

    portfolio: Portfolio
    security: Security
    # the shares of all transactions so far, added and subtracted
    expected: Decimal
    # the shares of the tranches
    actual: Decimal

    @property
    def is_ok(self) -> bool:
        return self.expected == self.actual


@dataclass(frozen=True)
class Position:
    """A security in a securities account."""

    portfolio: Portfolio
    security: Security
    # in the order in which they are sold
    tranches: Tranches

    @property
    def shares(self) -> Decimal:
        return shares_of(self.tranches)


@dataclass(frozen=True)
class Step:
    """One booked transaction, with every securities account it changed."""

    transaction: Transaction
    checks: Tuple[Check, ...]
    # the securities accounts of the checks, as they are after the transaction
    positions: Tuple[Position, ...]
    # for a transaction that takes shares out of a securities account: what was there, and what it took
    before: Tranches = ()
    taken: Tranches = ()

    @property
    def is_ok(self) -> bool:
        return all(check.is_ok for check in self.checks)


@dataclass(frozen=True)
class Booking:
    # in the order in which the transactions were booked
    steps: Tuple[Step, ...]

    @property
    def positions(self) -> Tuple[Position, ...]:
        """After the last transaction; only what still holds shares."""
        return self._after(self.steps)

    def positions_on(self, day: date) -> Tuple[Position, ...]:
        """What held shares at the end of a day."""
        return self._after(step for step in self.steps if step.transaction.date <= day)

    @staticmethod
    def _after(steps: Iterable[Step]) -> Tuple[Position, ...]:
        latest: Dict[Key, Position] = {}
        for step in steps:
            for position in step.positions:
                latest[(position.portfolio.uuid, position.security.uuid)] = position
        return tuple(position for position in latest.values() if position.tranches)


def book(transactions: Iterable[Transaction], arrangements: Arrangements = Arrangements()) -> Booking:
    """
    :param arrangements: what is known beyond the transactions; without them every
        delivery is a purchase of its day, and every transfer takes the oldest shares
    """
    tranches: Dict[Key, Tranches] = defaultdict(tuple)
    expected: Dict[Key, Decimal] = defaultdict(lambda: _ZERO)
    # what an outbound delivery took until the inbound one brings it, by the uuid of the outbound one
    under_way: Dict[str, Tranches] = {}

    steps: List[Step] = []

    for number, transaction in enumerate(in_booking_order(transactions, arrangements.arrivals), start=1):
        # counted apart from the tranches: this is what the tranches are checked against
        changes = changes_of(transaction)
        for change in changes:
            expected[change.key] += change.shares

        before: Tranches = ()
        taken: Tranches = ()
        if transaction.kind in _ORIGINS:
            _bring(number, transaction, tranches, under_way, arrangements)
        else:
            before = tranches[changes[0].key]
            taken = _take(number, transaction, tranches, under_way, arrangements)

        steps.append(
            Step(
                transaction=transaction,
                checks=tuple(
                    Check(
                        portfolio=change.portfolio,
                        security=change.security,
                        expected=expected[change.key],
                        actual=shares_of(tranches[change.key]),
                    )
                    for change in changes
                ),
                positions=tuple(
                    Position(portfolio=change.portfolio, security=change.security, tranches=tranches[change.key])
                    for change in changes
                ),
                before=before,
                taken=taken,
            )
        )

    return Booking(steps=tuple(steps))


def _bring(
    number: int,
    transaction: Transaction,
    tranches: Dict[Key, Tranches],
    under_way: Dict[str, Tranches],
    arrangements: Arrangements,
) -> None:
    """A purchase or an inbound delivery.

    :param number: place of the transaction in the order of booking
    """
    key = (transaction.portfolio.uuid, transaction.security.uuid)
    stay = Stay(transaction.date, transaction.portfolio)

    arrived: Tranches = ()
    missing = transaction.shares
    left_with = arrangements.arrivals.get(transaction.uuid)
    if left_with in under_way:
        arrived, under_way[left_with], missing = take_chosen(under_way[left_with], {}, missing)

    coming = [_moved(tranche, stay) for tranche in arrived]
    if missing > _ZERO:
        coming.append(_acquired(transaction, missing, stay, arrangements.acquired.get(transaction.uuid)))

    for tranche in coming:
        event = Event(
            number, transaction, shares=tranche.shares, held=shares_like(tranches[key], tranche) + tranche.shares
        )
        tranches[key] = add(tranches[key], [record(tranche, event)])


def _take(
    number: int,
    transaction: Transaction,
    tranches: Dict[Key, Tranches],
    under_way: Dict[str, Tranches],
    arrangements: Arrangements,
) -> Tranches:
    """What goes out, to nowhere or to another securities account.

    :return: what was taken
    """
    key = (transaction.portfolio.uuid, transaction.security.uuid)
    chosen = arrangements.chosen.get(transaction.uuid, {})
    taken, tranches[key], missing = take_chosen(tranches[key], chosen, transaction.shares)

    target: Optional[Key] = None
    if transaction.kind is TransactionKind.SECURITY_TRANSFER and transaction.target_portfolio is not None:
        target = (transaction.target_portfolio.uuid, transaction.security.uuid)

    def event_of(tranche: Tranche) -> Event:
        return Event(
            number,
            transaction,
            shares=tranche.shares,
            held=shares_like(tranches[key], tranche),
            arrived=None if target is None else shares_like(tranches[target], tranche) + tranche.shares,
        )

    gone: List[Tranche] = []
    for tranche in taken:
        event = event_of(tranche)
        # told to the shares that go, and to the shares of the same tranche that stay
        gone.append(record(tranche, event))
        tranches[key] = tuple(record(t, event) if t.is_same_acquisition(tranche) else t for t in tranches[key])

    if transaction.uuid in arrangements.arrivals.values():
        under_way[transaction.uuid] = tuple(_moved(tranche, Stay(transaction.date, None)) for tranche in gone)

    if target is not None:
        stay = Stay(transaction.date, transaction.target_portfolio)
        arriving = [_moved(tranche, stay) for tranche in gone]

        # Portfolio Performance lets the receiving account have all shares of a transfer, also
        # those the sending one never held. Nothing is known about them but this moment.
        if missing > _ZERO:
            unknown = _unknown(transaction, missing, stay)
            arriving.append(record(unknown, event_of(unknown)))

        tranches[target] = add(tranches[target], arriving)

    return tuple(gone)


def _moved(tranche: Tranche, stay: Stay) -> Tranche:
    return replace(tranche, parts=tuple(part.moved(stay) for part in tranche.parts))


def _acquired(transaction: Transaction, shares: Decimal, stay: Stay, known: Optional[Acquisition]) -> Tranche:
    """
    :param known: when the shares were bought, if that was before the transaction
    """
    on = transaction.date_time if known is None else datetime.combine(known.on, time.min)
    if known is None or known.cost is None:
        price, cost, currency = price_per_share(transaction), cost_per_share(transaction), transaction.amount.currency
    else:
        price, cost, currency = known.cost, known.cost, known.currency

    return Tranche(
        acquired=on,
        parts=(Part(shares, transaction, cost, (stay,)),),
        price=price,
        currency=currency,
        origin=_ORIGINS[transaction.kind],
    )


def _unknown(transaction: Transaction, shares: Decimal, stay: Stay) -> Tranche:
    return Tranche(
        acquired=transaction.date_time,
        parts=(Part(shares, transaction, None, (stay,)),),
        price=None,
        currency=None,
        origin=Origin.UNKNOWN,
    )


def price_per_share(transaction: Transaction) -> Decimal:
    """What one share cost, without the fees and taxes that the booked total contains."""
    costs = fees_of(transaction) + taxes_of(transaction)
    return (transaction.amount.amount - costs) / transaction.shares


def cost_per_share(transaction: Transaction) -> Decimal:
    """What one share cost with the fees and taxes of the purchase: these are part of what counts for the tax."""
    return transaction.amount.amount / transaction.shares
