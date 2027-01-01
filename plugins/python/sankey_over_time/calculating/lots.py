"""The way of the shares from the end of one year to the end of the next, first in, first out."""

from collections import defaultdict
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from calculate import Key, in_booking_order, take
from parse import Transaction, TransactionKind

_ZERO = Decimal(0)
_DELIVERIES = (TransactionKind.INBOUND_DELIVERY, TransactionKind.OUTBOUND_DELIVERY)
_COMING = (TransactionKind.PURCHASE, TransactionKind.INBOUND_DELIVERY)

# what a transaction was booked with, in the currency of the file
Worth = Callable[[Transaction], Decimal]


@dataclass(frozen=True)
class Lot:
    """Shares that came together."""

    shares: Decimal
    # for one of them, with fees and taxes, in the currency of the file
    paid_per_share: Decimal
    # the securities account they were in on the day before; None if they came after it
    origin: Optional[str]
    is_delivery: bool

    @property
    def paid(self) -> Decimal:
        return self.shares * self.paid_per_share


@dataclass
class Amounts:
    """What several lots add up to."""

    shares: Decimal = _ZERO
    paid: Decimal = _ZERO
    # for those that left, after fees and taxes
    received: Decimal = _ZERO
    # some of them were not bought or sold but delivered
    has_deliveries: bool = False

    def add(self, lot: Lot, received: Decimal = _ZERO, is_delivery: bool = False) -> None:
        self.shares += lot.shares
        self.paid += lot.paid
        self.received += received
        self.has_deliveries = self.has_deliveries or is_delivery


def _amounts() -> Dict:
    return defaultdict(Amounts)


@dataclass
class Step:
    """One day, and what happened after the day before it. Securities accounts and securities by uuid."""

    # held at the end of the day
    held: Dict[Key, Amounts] = field(default_factory=_amounts)
    # by the securities account on the day before, the one on this day, and the security
    stayed: Dict[Tuple[str, str, str], Amounts] = field(default_factory=_amounts)
    # came after the day before and are still there
    came: Dict[Key, Amounts] = field(default_factory=_amounts)
    # were there on the day before and have left
    left: Dict[Key, Amounts] = field(default_factory=_amounts)
    # came and left, so that they were there on neither day; by the securities account they left
    passed: Dict[Key, Amounts] = field(default_factory=_amounts)


class _Books:
    def __init__(self, worth: Worth):
        self._worth = worth
        self._lots: Dict[Key, Tuple[Lot, ...]] = defaultdict(tuple)
        # shares that left although they were not there: what comes next makes up for them
        self._owed: Dict[Key, Decimal] = defaultdict(lambda: _ZERO)
        # securities of which more shares left than were there
        self.short: Set[str] = set()
        self.step = Step()

    def book(self, transaction: Transaction) -> None:
        key = (transaction.portfolio.uuid, transaction.security.uuid)
        is_delivery = transaction.kind in _DELIVERIES
        per_share = self._worth(transaction) / transaction.shares

        if transaction.kind in _COMING:
            self._bring(key, [Lot(transaction.shares, per_share, None, is_delivery)])
            return

        taken, self._lots[key], missing = take(self._lots[key], transaction.shares)
        if missing:
            self._owed[key] += missing
            self.short.add(transaction.security.uuid)

        if transaction.kind is TransactionKind.SECURITY_TRANSFER:
            if transaction.target_portfolio is not None:
                # also the shares that were not there arrive
                unknown = [Lot(missing, per_share, None, True)] if missing else []
                self._bring((transaction.target_portfolio.uuid, key[1]), [*taken, *unknown])
            return

        for lot in taken:
            amounts = self.step.passed[key] if lot.origin is None else self.step.left[(lot.origin, key[1])]
            amounts.add(lot, lot.shares * per_share, is_delivery or (lot.origin is None and lot.is_delivery))

    def _bring(self, key: Key, lots: Iterable[Lot]) -> None:
        for lot in lots:
            made_up = min(lot.shares, self._owed[key])
            self._owed[key] -= made_up
            if lot.shares > made_up:
                self._lots[key] += (replace(lot, shares=lot.shares - made_up),)

    def close(self) -> Step:
        """The end of a day: what is held now is the origin of everything that follows."""
        step, self.step = self.step, Step()

        for (account, security), lots in self._lots.items():
            for lot in lots:
                step.held[(account, security)].add(lot)
                if lot.origin is None:
                    step.came[(account, security)].add(lot, is_delivery=lot.is_delivery)
                else:
                    step.stayed[(lot.origin, account, security)].add(lot)
            self._lots[(account, security)] = tuple(replace(lot, origin=account) for lot in lots)

        return step


def follow(transactions: Iterable[Transaction], days: Sequence[date], worth: Worth) -> Tuple[List[Step], Set[str]]:
    """One step for each of the days, and the securities of which more shares left than were there.

    Within a day shares come before they leave, as in ``calculate.in_booking_order``.

    :param days: oldest first; what is dated after the last one is left out
    """
    books = _Books(worth)
    waiting = in_booking_order(transactions)
    steps = []

    for day in days:
        while waiting and waiting[0].date <= day:
            books.book(waiting.pop(0))
        steps.append(books.close())

    return steps, books.short
