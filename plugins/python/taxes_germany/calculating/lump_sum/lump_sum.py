"""The Vorabpauschale per securities account, security and year.

Section 18 of the Investment Tax Act, per share:

    base income      = first price of the year x 70 % x base rate of the year
    gain             = last price of the year - first price of the year + distributions
    Vorabpauschale   = the smaller of base income and gain, less the distributions; never below zero

It is owed for the shares held at the end of the year. Shares bought during
the year count with one twelfth less for each full month before the purchase.

What counts of it and the tax on that depend on what is entered in the page and
are calculated there, see ``lump_sum.js``.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Mapping, Optional, Tuple

from calculate import Currencies
from parse import Document, Portfolio, Quote, Security

from ..listing import accounts_by_name, in_listing_order
from ..tranches import Booking, Position
from . import rules
from .distributions import Distributions, calculate_distributions
from .prices import first_price_of_year, last_price_of_year

_ZERO = Decimal(0)


class Reason(Enum):
    """Why a Vorabpauschale is zero or missing."""

    NONE = "none"
    # zero
    NEGATIVE_BASE_RATE = "negative_base_rate"
    NO_GAIN = "no_gain"
    COVERED_BY_DISTRIBUTIONS = "covered_by_distributions"
    # missing
    NO_BASE_RATE = "no_base_rate"
    NO_FIRST_PRICE = "no_first_price"
    NO_LAST_PRICE = "no_last_price"


@dataclass(frozen=True)
class PerShare:
    """The Vorabpauschale of one share held for the whole year, in the base currency."""

    first_price: Optional[Decimal] = None
    last_price: Optional[Decimal] = None
    distributions: Decimal = _ZERO
    base_rate: Optional[Decimal] = None
    base_income: Optional[Decimal] = None
    gain: Optional[Decimal] = None
    # None if it cannot be calculated
    lump_sum: Optional[Decimal] = None
    reason: Reason = Reason.NONE


@dataclass(frozen=True)
class SharesByMonths:
    """The shares that count for the same number of months of the year."""

    shares: Decimal
    # 12: held since before the year, or bought in January
    months: int


@dataclass(frozen=True)
class Row:
    """A security in a securities account at the end of a year. Each one is calculated on its own."""

    year: int
    portfolio: Portfolio
    security: Security
    # held at the end of the year
    shares: Decimal
    # the same shares by the months they count for, most months first
    by_months: Tuple[SharesByMonths, ...]
    per_share: PerShare
    # the year is not over: the last price is the latest one
    is_preliminary: bool
    # a distribution could not be counted
    has_incomplete_distributions: bool

    @property
    def id(self) -> str:
        return row_id(self.year, self.portfolio, self.security)

    @property
    def counted_shares(self) -> Decimal:
        """Three shares that count for eight months are two."""
        return sum((held.shares * rules.share_of_year(held.months) for held in self.by_months), _ZERO)

    @property
    def lump_sum(self) -> Optional[Decimal]:
        """For all shares; None if it cannot be calculated."""
        return None if self.per_share.lump_sum is None else self.per_share.lump_sum * self.counted_shares

    @property
    def is_reduced(self) -> bool:
        """Some of the shares were bought during the year and count for a part of it."""
        return any(held.months < rules.MONTHS for held in self.by_months)


@dataclass(frozen=True)
class PortfolioYear:
    portfolio: Portfolio
    # by name of the security
    rows: Tuple[Row, ...]


@dataclass(frozen=True)
class Year:
    year: int
    # None if it is not known
    base_rate: Optional[Decimal]
    # the day of the virtual gain. A bank in Germany takes the tax then
    received_on: date
    # for a bank abroad: the year in which the tax is paid, with the tax return
    return_paid_in: int
    # the year is not over
    is_preliminary: bool
    # only the securities accounts that held something at the end of the year, by name
    portfolios: Tuple[PortfolioYear, ...]


@dataclass(frozen=True)
class LumpSum:
    # by year, then by securities account in the order of the file, then by name. In this order losses lower the tax
    rows: Tuple[Row, ...]

    @property
    def years(self) -> Tuple[Year, ...]:
        """The same rows by year, oldest first: what was held where at its end."""
        by_year: Dict[int, List[Row]] = {}
        for row in self.rows:
            by_year.setdefault(row.year, []).append(row)

        return tuple(_year(year, rows) for year, rows in by_year.items())


def _year(year: int, rows: List[Row]) -> Year:
    portfolios = accounts_by_name({row.portfolio.uuid: row.portfolio for row in rows}.values())

    return Year(
        year=year,
        # the same for all of them
        base_rate=rows[0].per_share.base_rate,
        received_on=rules.received_on(year),
        return_paid_in=rules.return_paid_in(year),
        is_preliminary=any(row.is_preliminary for row in rows),
        portfolios=tuple(
            PortfolioYear(portfolio, tuple(row for row in rows if row.portfolio.uuid == portfolio.uuid))
            for portfolio in portfolios
        ),
    )


def row_id(year: int, portfolio: Portfolio, security: Security) -> str:
    """Names a security in a securities account at the end of a year. What is entered for it is kept under this name."""
    return "%d/%s/%s" % (year, portfolio.uuid, security.uuid)


def lump_sum_per_share(
    first_price: Optional[Decimal],
    last_price: Optional[Decimal],
    distributions: Decimal,
    base_rate: Optional[Decimal],
) -> PerShare:
    known = dict(
        first_price=first_price, last_price=last_price, distributions=distributions, base_rate=base_rate
    )

    if base_rate is None:
        return PerShare(**known, reason=Reason.NO_BASE_RATE)
    if base_rate <= _ZERO:
        return PerShare(**known, lump_sum=_ZERO, reason=Reason.NEGATIVE_BASE_RATE)
    if first_price is None:
        return PerShare(**known, reason=Reason.NO_FIRST_PRICE)

    base_income = first_price * rules.BASE_INCOME_SHARE * base_rate
    known["base_income"] = base_income

    if last_price is None:
        return PerShare(**known, reason=Reason.NO_LAST_PRICE)

    gain = last_price - first_price + distributions
    known["gain"] = gain

    if gain <= _ZERO:
        return PerShare(**known, lump_sum=_ZERO, reason=Reason.NO_GAIN)

    lump_sum = min(base_income, gain) - distributions
    if lump_sum <= _ZERO:
        return PerShare(**known, lump_sum=_ZERO, reason=Reason.COVERED_BY_DISTRIBUTIONS)

    return PerShare(**known, lump_sum=lump_sum)


def calculate_lump_sum(
    document: Document, booking: Booking, currencies: Currencies, base_rates: Mapping[int, Optional[Decimal]]
) -> LumpSum:
    """
    :param booking: of the transactions of the document
    :param base_rates: of every year; None if it is not known
    """
    today = document.gui.today
    distributions = calculate_distributions(document.transactions, currencies)
    first = booking.steps[0].transaction.date.year if booking.steps else today.year

    return LumpSum(
        rows=tuple(
            _row(year, position, base_rates[year], distributions, currencies, today)
            for year in range(max(first, rules.FIRST_YEAR), today.year + 1)
            for position in in_listing_order(booking.positions_on(date(year, 12, 31)), document.portfolios)
        )
    )


def _row(
    year: int,
    position: Position,
    base_rate: Optional[Decimal],
    distributions: Distributions,
    currencies: Currencies,
    today: date,
) -> Row:
    security = position.security

    return Row(
        year=year,
        portfolio=position.portfolio,
        security=security,
        shares=position.shares,
        by_months=_by_months(position, year),
        per_share=lump_sum_per_share(
            first_price=_in_base(first_price_of_year(security, year), security, currencies),
            last_price=_in_base(last_price_of_year(security, year, today), security, currencies),
            distributions=distributions.of(security.uuid, year),
            base_rate=base_rate,
        ),
        is_preliminary=year >= today.year,
        has_incomplete_distributions=(security.uuid, year) in distributions.incomplete,
    )


def _by_months(position: Position, year: int) -> Tuple[SharesByMonths, ...]:
    shares: Dict[int, Decimal] = {}
    for tranche in position.tranches:
        months = rules.months_counted(tranche.acquired.date(), year)
        shares[months] = shares.get(months, _ZERO) + tranche.shares

    return tuple(SharesByMonths(shares[months], months) for months in sorted(shares, reverse=True))


def _in_base(quote: Optional[Quote], security: Security, currencies: Currencies) -> Optional[Decimal]:
    return None if quote is None else currencies.to_base(quote.value, security.currency, quote.date)
