"""The days from the first to the last transaction, and what holds on each of them."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Iterable, List, Optional, Sequence, Tuple

from parse import Transaction

# 100 years. A date with a mistyped year would otherwise make centuries of days.
MOST_DAYS = 36525


def days_of(transactions: Iterable[Transaction]) -> Tuple[Tuple[date, ...], Optional[date]]:
    """Every day from the first to the last transaction, at most the last ``MOST_DAYS`` of them.

    :return: the days, and the day of the first transaction if they do not go back to it
    """
    booked = [transaction.date for transaction in transactions]
    if not booked:
        return (), None

    first, last = min(booked), max(booked)
    count = (last - first).days + 1
    shown = min(count, MOST_DAYS)
    start = last - timedelta(days=shown - 1)

    return (
        tuple(start + timedelta(days=index) for index in range(shown)),
        first if count > MOST_DAYS else None,
    )


def latest_on(values: Sequence[Tuple[date, Decimal]], days: Sequence[date]) -> List[Optional[Decimal]]:
    """The value of each day or, if it has none, of the last day before. None before the first value.

    :param values: oldest first; of several values of one day the last one counts
    """
    result: List[Optional[Decimal]] = []
    current: Optional[Decimal] = None
    place = 0

    for day in days:
        while place < len(values) and values[place][0] <= day:
            current = values[place][1]
            place += 1
        result.append(current)

    return result


def sums_on(changes: Iterable[Tuple[date, Decimal]], days: Sequence[date]) -> List[Decimal]:
    """What the changes up to the end of each day add up to, those before the first day included."""
    total = Decimal(0)
    totals = []

    for day, change in sorted(changes, key=lambda entry: entry[0]):
        total += change
        totals.append((day, total))

    return [Decimal(0) if value is None else value for value in latest_on(totals, days)]
