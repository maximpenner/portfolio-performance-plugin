"""First in, first out: the shares that leave are the oldest ones."""

from dataclasses import replace
from decimal import Decimal
from typing import List, Sequence, Tuple, TypeVar

_ZERO = Decimal(0)

# a dataclass with the field "shares": shares that were acquired together
Lot = TypeVar("Lot")


def take(lots: Sequence[Lot], shares: Decimal) -> Tuple[Tuple[Lot, ...], Tuple[Lot, ...], Decimal]:
    """Takes the oldest shares.

    :param lots: oldest first
    :return: what was taken, what is left, and the shares that could not be
        taken because there were not enough. A lot of which only a part is
        taken is split in two, which are the same but for their shares.
    """
    taken: List[Lot] = []
    left: List[Lot] = list(lots)
    missing = shares

    while left and missing > _ZERO:
        oldest = left[0]

        if oldest.shares <= missing:
            taken.append(left.pop(0))
            missing -= oldest.shares
        else:
            taken.append(replace(oldest, shares=missing))
            left[0] = replace(oldest, shares=oldest.shares - missing)
            missing = _ZERO

    return tuple(taken), tuple(left), max(missing, _ZERO)
