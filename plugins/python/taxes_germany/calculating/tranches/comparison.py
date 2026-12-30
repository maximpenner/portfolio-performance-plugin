"""The tranches against what Portfolio Performance counts itself."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Tuple

from calculate import Key
from parse import Portfolio, Security, StatementOfAssets

from .booking import Booking

_ZERO = Decimal(0)


@dataclass(frozen=True)
class Comparison:
    """A security in a securities account: the shares of its tranches and of Portfolio Performance."""

    portfolio: Portfolio
    security: Security
    # the sum of the tranches
    tranches: Decimal
    # what Portfolio Performance says
    stated: Decimal

    @property
    def is_ok(self) -> bool:
        return self.tranches == self.stated


def compare(booking: Booking, statement: StatementOfAssets) -> Tuple[Comparison, ...]:
    """Every security in every securities account that holds shares on either side.

    Portfolio Performance counts for the day of its statement. The tranches
    are counted for the same day, so a transaction dated later does not make
    a difference.
    """
    owners: Dict[Key, Tuple[Portfolio, Security]] = {}
    tranches: Dict[Key, Decimal] = {}
    for held in booking.positions_on(statement.date):
        key = (held.portfolio.uuid, held.security.uuid)
        owners[key] = (held.portfolio, held.security)
        tranches[key] = held.shares

    stated: Dict[Key, Decimal] = {}
    for position in statement.positions:
        key = (position.portfolio.uuid, position.security.uuid)
        owners[key] = (position.portfolio, position.security)
        stated[key] = stated.get(key, _ZERO) + position.shares

    return tuple(
        Comparison(
            portfolio=portfolio,
            security=security,
            tranches=tranches.get(key, _ZERO),
            stated=stated.get(key, _ZERO),
        )
        for key, (portfolio, security) in owners.items()
        if tranches.get(key, _ZERO) != _ZERO or stated.get(key, _ZERO) != _ZERO
    )
