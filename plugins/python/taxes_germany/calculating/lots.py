"""What the shares of a tranche bring along: what they cost, and the years whose Vorabpauschale counts for them.

Both belong to the shares, whatever happens to them. A transfer to another
securities account changes neither, and when some of the shares are sold, the
others keep what they had. Everything is therefore said of one share.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Mapping, Optional, Tuple

from calculate import Currencies
from parse import Portfolio

from parsing import Acquisition

from .lump_sum import rules
from .tranches import Part, Tranche, Tranches

_ZERO = Decimal(0)


@dataclass(frozen=True)
class YearHeld:
    """A year at whose end the shares were held."""

    year: int
    # the securities account in which they were then
    portfolio: Portfolio
    # of the year that count: 12 if they were bought before it
    months: int


@dataclass(frozen=True)
class Lot:
    """The shares of a tranche that were always in the same securities accounts."""

    tranche: Tranche
    part: Part
    # of one share with the fees and taxes of the purchase, in the base currency; None if unknown
    cost: Optional[Decimal]
    # oldest first
    years: Tuple[YearHeld, ...]
    # years at whose end the shares were in no securities account, between two deliveries that belong together
    years_under_way: Tuple[int, ...]
    # the running year, as if they are kept until its end; None for shares that were sold
    running: Optional[YearHeld] = None
    # the Vorabpauschale of one share from before the file, as entered for a delivery, in the base currency
    earlier_lump_sums: Decimal = _ZERO

    @property
    def shares(self) -> Decimal:
        return self.part.shares

    @property
    def is_from_before_2018(self) -> bool:
        """The tax on such shares follows further rules, section 56 of the Investment Tax Act."""
        return self.tranche.acquired.year < rules.FIRST_YEAR


def lots_of(
    tranches: Tranches,
    before: int,
    currencies: Currencies,
    acquired: Mapping[str, Acquisition],
    running: Optional[int] = None,
) -> Tuple[Lot, ...]:
    """In the order in which the shares are sold.

    :param before: only years before this one count: there is no Vorabpauschale
        for the year of a sale, and none yet for the running year
    :param acquired: what is entered for inbound deliveries, by their uuid
    :param running: the running year, for shares that are still held
    """
    return tuple(
        _lot(tranche, part, before, currencies, acquired.get(part.acquisition.uuid), running)
        for tranche in tranches
        for part in tranche.parts
    )


def _lot(
    tranche: Tranche,
    part: Part,
    before: int,
    currencies: Currencies,
    known: Optional[Acquisition],
    running: Optional[int],
) -> Lot:
    bought = tranche.acquired.date()
    came = part.stays[0].since
    by_year = {year: _held(part, bought, year) for year in range(max(rules.FIRST_YEAR, came.year), before)}

    return Lot(
        tranche=tranche,
        part=part,
        # the law wants the exchange rate of the day of the purchase, section 20 (4) of the Income Tax Act
        cost=None if part.cost is None else currencies.to_base(part.cost, tranche.currency, bought),
        years=tuple(held for held in by_year.values() if held),
        years_under_way=tuple(year for year, held in by_year.items() if not held),
        running=_held(part, bought, running) if running else None,
        earlier_lump_sums=known.lump_sums if known else _ZERO,
    )


def _held(part: Part, bought: date, year: int) -> Optional[YearHeld]:
    """None if the shares were in no securities account at the end of the year."""
    portfolio = part.portfolio_on(date(year, 12, 31))
    return YearHeld(year, portfolio, rules.months_counted(bought, year)) if portfolio else None
