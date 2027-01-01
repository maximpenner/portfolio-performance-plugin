"""The days on which shares of a security were held, in all securities accounts together."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, Iterable, List, Optional, Tuple

from calculate import changes_of, in_booking_order
from parse import Transaction

_ZERO = Decimal(0)
_DAY = timedelta(days=1)


@dataclass(frozen=True)
class Period:
    """Days in a row that ended with shares."""

    # the day the shares came
    start: date
    # the first day after it that ended without shares: the day the last share left, or tomorrow
    end: date


@dataclass(frozen=True)
class Holding:
    """When shares of one security were held. A security that never had any has no periods."""

    # held today
    shares: Decimal = _ZERO
    # oldest first
    periods: Tuple[Period, ...] = ()

    @property
    def first_day(self) -> Optional[date]:
        """The day the first shares came."""
        return self.periods[0].start if self.periods else None

    @property
    def last_day(self) -> Optional[date]:
        """The last day that ended with shares: today while shares are held."""
        return self.periods[-1].end - _DAY if self.periods else None

    @property
    def sold_out(self) -> Optional[date]:
        """The day the last shares left. None while shares are held, and without shares at any time."""
        return self.periods[-1].end if self.periods and not self.shares else None

    def days_with_shares(self, first: date, last: date) -> int:
        """How many days from ``first`` to ``last``, both included, ended with shares."""
        return sum(
            max((min(period.end - _DAY, last) - max(period.start, first)).days + 1, 0) for period in self.periods
        )


def holdings_of(transactions: Iterable[Transaction], today: date) -> Dict[str, Holding]:
    """The holding of every security that shares were booked for, by its uuid.

    The shares are booked in the order that "sanity_check" uses: within a day
    they come before they go. A transaction dated after today is left out.
    """
    shares: Dict[str, Decimal] = defaultdict(lambda: _ZERO)
    periods: Dict[str, List[Period]] = defaultdict(list)
    # security -> the day the shares came that are there now
    held_since: Dict[str, date] = {}

    for transaction in in_booking_order(transactions):
        if transaction.date > today:
            continue

        # a transfer takes from one securities account what it brings into the other
        change = sum((change.shares for change in changes_of(transaction)), _ZERO)
        if not change:
            continue

        uuid = transaction.security.uuid
        before = shares[uuid]
        shares[uuid] = before + change

        if before <= _ZERO < shares[uuid]:
            held_since[uuid] = transaction.date
        elif shares[uuid] <= _ZERO < before:
            start = held_since.pop(uuid)
            # shares that left on the day they came were held at the end of no day
            if start < transaction.date:
                periods[uuid].append(Period(start, transaction.date))

    for uuid, start in held_since.items():
        periods[uuid].append(Period(start, today + _DAY))

    return {uuid: Holding(max(shares[uuid], _ZERO), tuple(periods[uuid])) for uuid in shares}
