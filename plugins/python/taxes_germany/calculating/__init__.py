"""Stage 2: the tranches, the Vorabpauschale they carry, the tax payments and the sales.

Works on parsed objects only and returns plain result objects. No JSON, no
HTML and no formatting: a module here can be tested without a page.

- ``tranches/``   which shares are where, when they were bought and for how much
- ``lump_sum/``   the Vorabpauschale of each year
- ``lots.py``     what the shares of a tranche cost, and which years count for them
- ``payments/``   the transactions that can have paid a tax
- ``sales.py``    what the sales of the past took and brought
- ``income.py``   dividends, distributions and interest, which are set off against losses
- ``accounts.py`` which securities account a cash account belongs to
- ``optimizer/``  which shares to sell when cash is needed
- ``listing.py``  the order in which accounts and securities are listed

What depends on what is entered in the page is calculated in the page, by the
scripts of this folder: ``results.js`` calls them one after the other.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Dict, List, Mapping, Optional, Set, Tuple

from calculate import Currencies
from parse import Document, Portfolio, Security

from parsing import Arrangements

from .income import Income, income_of
from .listing import accounts_by_name, in_listing_order, securities_by_name
from .lots import Lot, lots_of
from .lump_sum import LumpSum, calculate_lump_sum, rules
from .payments import Payment, payments_of
from .sales import PastSale, past_sales_of
from .tranches import (
    Arrival,
    Booking,
    Comparison,
    Departure,
    Position,
    arrivals_of,
    book,
    compare,
    departures_of,
)


@dataclass(frozen=True)
class HeldPosition:
    """A security in a securities account after the last transaction."""

    position: Position
    # its shares with what counts for the tax on them, in the order in which they are sold
    lots: Tuple[Lot, ...]

    @property
    def portfolio(self) -> Portfolio:
        return self.position.portfolio

    @property
    def security(self) -> Security:
        return self.position.security


@dataclass(frozen=True)
class HeldPortfolio:
    portfolio: Portfolio
    # by name of the security
    positions: Tuple[HeldPosition, ...]


@dataclass(frozen=True)
class Results:
    """Everything the page shows."""

    booking: Booking
    # every securities account that ever held shares, by name
    accounts: Tuple[Portfolio, ...]
    # what holds shares after the last transaction, in the same order
    portfolios: Tuple[HeldPortfolio, ...]
    # against Portfolio Performance; empty if it handed over no figures of its own
    comparisons: Tuple[Comparison, ...]
    # the day for which Portfolio Performance counted; None if it handed over no figures
    compared_on: Optional[date]
    # what can be entered for the transactions that do not say everything about the shares they move
    arrivals: Tuple[Arrival, ...]
    departures: Tuple[Departure, ...]
    # of every year since the Vorabpauschale exists, up to this one; None if it is not known
    base_rates: Mapping[int, Optional[Decimal]]
    lump_sum: LumpSum
    payments: Tuple[Payment, ...]
    sales: Tuple[PastSale, ...]
    income: Tuple[Income, ...]
    # of the file
    currencies: Currencies

    @property
    def first_years(self) -> Dict[str, int]:
        """From which year on each securities account sets off losses, by its uuid: that of its first transaction."""
        years: Dict[str, int] = {}
        dated = [(step.transaction.date.year, position.portfolio) for step in self.booking.steps
                 for position in step.positions]
        for year, portfolio in dated + [(income.transaction.date.year, income.portfolio) for income in self.income]:
            years[portfolio.uuid] = max(rules.FIRST_YEAR_OF_LOSSES, min(year, years.get(portfolio.uuid, year)))
        return years

    @property
    def taxed_years(self) -> Set[Tuple[int, str]]:
        """Each year in which something of a securities account can be taxed, with the uuid of the account.

        A Vorabpauschale is taxed in the year of its virtual gain, the one after its base rate. So the year after
        the running one is one of them if the account holds anything, and so can be the year of a transaction that
        is later than today.
        """
        lump_sums = {
            (year.received_on.year, held.portfolio.uuid) for year in self.lump_sum.years for held in year.portfolios
        }
        sold = {(sale.transaction.date.year, sale.transaction.portfolio.uuid) for sale in self.sales}
        received = {(income.transaction.date.year, income.portfolio.uuid) for income in self.income}
        # no losses were set off before the flat tax
        return {taxed for taxed in lump_sums | sold | received if taxed[0] >= rules.FIRST_YEAR_OF_LOSSES}

    @property
    def positions(self) -> Tuple[HeldPosition, ...]:
        return tuple(position for portfolio in self.portfolios for position in portfolio.positions)

    @property
    def securities(self) -> Tuple[Security, ...]:
        """Every one that was ever held, or that paid something, by name."""
        paying = [income.transaction for income in self.income if income.transaction.security]
        return securities_by_name([*(step.transaction for step in self.booking.steps), *paying])

    @property
    def held_securities(self) -> Tuple[Security, ...]:
        """Those that are held after the last transaction, by name."""
        return securities_by_name(self.positions)

    @property
    def failed_steps(self) -> int:
        return sum(1 for step in self.booking.steps if not step.is_ok)

    @property
    def failed_comparisons(self) -> int:
        return sum(1 for comparison in self.comparisons if not comparison.is_ok)


def calculate(document: Document, arrangements: Arrangements = Arrangements()) -> Results:
    """
    :param arrangements: what is entered about the transactions that move shares, and the base rates that are entered
    """
    today = document.gui.today
    base_rates = {
        year: rules.base_rate(year, arrangements.base_rates) for year in range(rules.FIRST_YEAR, today.year + 1)
    }
    currencies = Currencies(document.file.base_currency, document.exchange_rates)
    booking = book(document.transactions, arrangements)
    lump_sum = calculate_lump_sum(document, booking, currencies, base_rates)
    statement = document.statement_of_assets

    booked = {position.portfolio.uuid for step in booking.steps for position in step.positions}
    accounts = tuple(portfolio for portfolio in document.portfolios if portfolio.uuid in booked)
    listed = accounts_by_name(document.portfolios)
    held: List[HeldPosition] = [
        HeldPosition(
            position, lots_of(position.tranches, today.year, currencies, arrangements.acquired, running=today.year)
        )
        for position in in_listing_order(booking.positions, listed)
    ]

    return Results(
        booking=booking,
        accounts=accounts_by_name(accounts),
        portfolios=_by_portfolio(held),
        comparisons=tuple(in_listing_order(compare(booking, statement), listed)) if statement else (),
        compared_on=statement.date if statement else None,
        arrivals=arrivals_of(booking),
        departures=departures_of(booking),
        base_rates=base_rates,
        lump_sum=lump_sum,
        payments=payments_of(document.transactions, lump_sum, currencies),
        sales=past_sales_of(booking, today.year, currencies, arrangements.acquired),
        income=income_of(document.transactions, booking, accounts, currencies),
        currencies=currencies,
    )


def _by_portfolio(held: List[HeldPosition]) -> Tuple[HeldPortfolio, ...]:
    portfolios = {position.portfolio.uuid: position.portfolio for position in held}
    return tuple(
        HeldPortfolio(portfolio, tuple(position for position in held if position.portfolio.uuid == uuid))
        for uuid, portfolio in portfolios.items()
    )
