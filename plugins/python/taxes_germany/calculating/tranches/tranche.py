"""The tranches of a security in a securities account: what they consist of, and what happens to them.

A tranche is the shares that were acquired at the same time for the same
price. They can have come with several transactions, and they can have been in
different securities accounts since: a tranche consists of parts, which know
both. Shares are sold first in, first out, tranche by tranche.
"""

from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Iterable, List, Mapping, Optional, Tuple

from calculate import take
from parse import Portfolio, Transaction

_ZERO = Decimal(0)


class Origin(Enum):
    """How the shares of a tranche were acquired."""

    PURCHASE = "purchase"
    DELIVERY = "delivery"
    # they arrived by a transfer from a securities account that did not hold them
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Event:
    """What one transaction did to the shares of a tranche."""

    # place of the transaction in the order of booking
    number: int
    transaction: Transaction
    # the shares of the tranche that the transaction brought, took or moved
    shares: Decimal
    # the shares of the tranche in the securities account of the transaction afterwards
    held: Decimal
    # after a transfer: the shares of the tranche in the receiving securities account
    arrived: Optional[Decimal] = None


@dataclass(frozen=True)
class Stay:
    """From a day on, shares are in a securities account."""

    since: date
    # None: in none, between two deliveries that belong together
    portfolio: Optional[Portfolio]


@dataclass(frozen=True)
class Part:
    """Shares of a tranche that came with the same transaction and were in the same securities accounts since."""

    shares: Decimal
    # the transaction that brought them: a purchase or a delivery, for shares of unknown origin the transfer
    acquisition: Transaction
    # of one share with the fees and taxes of the purchase, in the currency of the tranche; None if unknown
    cost: Optional[Decimal]
    # one after the other, the first one from the acquisition on
    stays: Tuple[Stay, ...]

    def portfolio_on(self, day: date) -> Optional[Portfolio]:
        """The securities account in which the shares were at the end of a day. None if in none."""
        found = None
        for stay in self.stays:
            if stay.since > day:
                break
            found = stay.portfolio
        return found

    def moved(self, stay: Stay) -> "Part":
        return replace(self, stays=self.stays + (stay,))

    def went_the_same_way(self, other: "Part") -> bool:
        return (self.acquisition.uuid, self.cost, self.stays) == (other.acquisition.uuid, other.cost, other.stays)


@dataclass(frozen=True)
class Tranche:
    """Shares of a security that were acquired at the same time for the same price."""

    acquired: datetime
    # in the order in which they are sold
    parts: Tuple[Part, ...]
    # of one share, without fees and taxes; None if unknown
    price: Optional[Decimal]
    # of the price
    currency: Optional[str]
    origin: Origin
    # How these shares came to be where and what they are, in the order of booking: the
    # acquisition, then every transaction that took shares of the tranche or moved them.
    # What happened later to shares that went elsewhere is not part of it.
    history: Tuple[Event, ...] = ()

    @property
    def shares(self) -> Decimal:
        return sum((part.shares for part in self.parts), _ZERO)

    @property
    def value(self) -> Optional[Decimal]:
        """What the shares cost, without fees and taxes."""
        return None if self.price is None else self.price * self.shares

    def is_same_acquisition(self, other: "Tranche") -> bool:
        return (self.acquired, self.price, self.currency, self.origin) == (
            other.acquired,
            other.price,
            other.currency,
            other.origin,
        )


# the tranches of one security in one securities account, in the order in which they are sold
Tranches = Tuple[Tranche, ...]


def add(tranches: Tranches, added: Iterable[Tranche]) -> Tranches:
    """The tranches with further ones, first in, first out.

    The oldest tranche comes first. Tranches acquired at the same moment stay
    in the order in which they were booked. Shares of the same acquisition
    become one tranche again, for example the two halves of a tranche that
    was moved to another securities account in two transfers. The tranche
    then has the parts and the history of both.
    """
    result: List[Tranche] = list(tranches)

    for tranche in added:
        for position, existing in enumerate(result):
            if existing.is_same_acquisition(tranche):
                result[position] = replace(
                    existing,
                    parts=_joined_parts(existing.parts, tranche.parts),
                    history=_joined(existing.history, tranche.history),
                )
                break
        else:
            result.append(tranche)

    # stable: tranches of the same moment keep their order
    result.sort(key=lambda tranche: tranche.acquired)
    return tuple(result)


def take_oldest(tranches: Tranches, shares: Decimal) -> Tuple[Tranches, Tranches, Decimal]:
    """Takes the oldest shares, like ``take``.

    :return: what was taken, what is left, and the shares that could not be
        taken because there were not enough. A tranche of which only a part is
        taken is in both.
    """
    taken: List[Tranche] = []
    left: List[Tranche] = []
    missing = shares

    for tranche in tranches:
        gone, stayed, missing = take(tranche.parts, missing)
        if gone:
            taken.append(replace(tranche, parts=gone))
        if stayed:
            left.append(replace(tranche, parts=stayed))

    return tuple(taken), tuple(left), missing


def take_chosen(
    tranches: Tranches, chosen: Mapping[str, Decimal], shares: Decimal
) -> Tuple[Tranches, Tranches, Decimal]:
    """Takes shares by the transaction that brought them, and the oldest for what is then missing.

    :param chosen: the uuid of that transaction, and how many of its shares
    :param shares: how many are taken in all, whatever was chosen
    :return: the same as for ``take_oldest``
    """
    wanted = dict(chosen)
    missing = shares
    taken: List[Tranche] = []
    left: List[Tranche] = []

    for tranche in tranches:
        gone: List[Part] = []
        stayed: List[Part] = []

        for part in tranche.parts:
            origin = part.acquisition.uuid
            of_part, rest, _ = take((part,), min(wanted.get(origin, _ZERO), missing))
            gone.extend(of_part)
            stayed.extend(rest)
            if of_part:
                wanted[origin] -= of_part[0].shares
                missing -= of_part[0].shares

        if gone:
            taken.append(replace(tranche, parts=tuple(gone)))
        if stayed:
            left.append(replace(tranche, parts=tuple(stayed)))

    oldest, remaining, missing = take_oldest(tuple(left), missing)
    return add(tuple(taken), oldest), remaining, missing


def shares_of(tranches: Tranches) -> Decimal:
    return sum((tranche.shares for tranche in tranches), _ZERO)


def shares_like(tranches: Tranches, tranche: Tranche) -> Decimal:
    """The shares among the tranches that are of the same acquisition as the given tranche."""
    return shares_of(tuple(other for other in tranches if other.is_same_acquisition(tranche)))


def record(tranche: Tranche, event: Event) -> Tranche:
    """The tranche with one more event at the end of its history."""
    return replace(tranche, history=tranche.history + (event,))


def _joined(first: Tuple[Event, ...], second: Tuple[Event, ...]) -> Tuple[Event, ...]:
    """Two histories as one, in the order of booking. What both tell is told once."""
    events = {event.number: event for event in first + second}
    return tuple(events[number] for number in sorted(events))


def _joined_parts(first: Tuple[Part, ...], second: Tuple[Part, ...]) -> Tuple[Part, ...]:
    """The parts of both; those that went the same way are one part again."""
    result: List[Part] = list(first)

    for part in second:
        for position, existing in enumerate(result):
            if existing.went_the_same_way(part):
                result[position] = replace(existing, shares=existing.shares + part.shares)
                break
        else:
            result.append(part)

    return tuple(result)
