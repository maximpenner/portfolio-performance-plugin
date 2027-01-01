"""Stage 2: the holdings at the end of every year and today, and the way of the shares between them.

Works on parsed objects only and returns plain result objects. No JSON, no
HTML and no formatting: a module here can be tested without a page.

One step cannot be done here: the page lets its reader choose what the blocks
show and which securities are combined, so they are put together in the page,
by ``diagram.js`` of this folder.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Dict, Iterable, List, Optional, Tuple

from calculate import Currencies, moves_shares, price_on
from parse import Document, Portfolio, Security, Transaction

from .lots import Amounts, Step, follow

__all__ = ["MOST_YEARS", "Flow", "Holding", "Passed", "Results", "calculate"]

# a date with a mistyped year would otherwise make hundreds of columns
MOST_YEARS = 100

_ZERO = Decimal(0)
_CENT = Decimal("0.01")


@dataclass(frozen=True)
class Holding:
    """One security in one securities account at the end of one of the days. Amounts in the currency of the file."""

    # all three counted from 0, in the lists of ``Results``
    day: int
    account: int
    security: int
    shares: Decimal
    price: Decimal
    value: Decimal
    # for the shares that are there, with fees and taxes
    paid: Decimal


@dataclass(frozen=True)
class Flow:
    """Shares of a security on their way from the day before to one of the days."""

    day: int
    security: int
    # the securities account on the day before; None if the shares came after it
    source: Optional[int]
    # the one on the day; None if the shares have left
    target: Optional[int]
    shares: Decimal
    # what they were worth on the day before and on the day, as far as they were there
    value_before: Optional[Decimal]
    value_after: Optional[Decimal]
    paid: Decimal
    # for the shares that have left, after fees and taxes
    received: Optional[Decimal]
    has_deliveries: bool


@dataclass(frozen=True)
class Passed:
    """Shares that came and left between two of the days, so that no column has them."""

    day: int
    # the one they left
    account: int
    security: int
    shares: Decimal
    paid: Decimal
    received: Decimal
    has_deliveries: bool


@dataclass(frozen=True)
class Results:
    # of the file; all amounts are in it
    currency: str
    # the last day of each year, and today as the last one; none if no shares were ever booked
    days: Tuple[date, ...]
    # the year of the first transaction, if the days do not go back to it
    left_out_since: Optional[int]
    # by name
    accounts: Tuple[str, ...]
    # the one that was worth most at the end of any of the days comes first
    securities: Tuple[str, ...]
    holdings: Tuple[Holding, ...]
    flows: Tuple[Flow, ...]
    # the latest first
    passed: Tuple[Passed, ...]
    # names of the securities that are left out, because no exchange rate is known
    not_counted: Tuple[str, ...]
    # names of those of which more shares left than were there
    short: Tuple[str, ...]


def calculate(document: Document) -> Results:
    today = document.gui.today
    currencies = Currencies(document.file.base_currency, document.exchange_rates)
    moving = [entry for entry in document.transactions if moves_shares(entry) and entry.date <= today]

    unknown = {entry.security.uuid: entry.security.name for entry in moving if not _has_rates(entry, currencies)}
    counted = [entry for entry in moving if entry.security.uuid not in unknown]
    days, left_out_since = _days_of(counted, today)
    steps, short = follow(counted, days, lambda entry: _worth(entry, currencies))

    securities = {entry.security.uuid: entry.security for entry in counted}
    prices = _prices(securities, counted, days, currencies)
    order = _by_value(securities, steps, prices)
    accounts = _by_name(counted)
    found = _Found(steps, prices, {account.uuid: place for place, account in enumerate(accounts)}, order)

    return Results(
        currency=currencies.base_currency,
        days=days,
        left_out_since=left_out_since,
        accounts=tuple(account.name for account in accounts),
        securities=tuple(securities[uuid].name for uuid in order),
        holdings=tuple(found.holdings()),
        flows=tuple(found.flows()),
        passed=tuple(found.passed()),
        not_counted=_sorted(unknown.values()),
        short=_sorted(securities[uuid].name for uuid in short),
    )


def _sorted(names: Iterable[str]) -> Tuple[str, ...]:
    return tuple(sorted(names, key=str.casefold))


def _has_rates(transaction: Transaction, currencies: Currencies) -> bool:
    return None not in (
        currencies.to_base(_ZERO, transaction.amount.currency),
        currencies.to_base(_ZERO, transaction.security.currency),
    )


def _worth(transaction: Transaction, currencies: Currencies) -> Decimal:
    """The amount it was booked with, at the exchange rate of its day."""
    return currencies.to_base(transaction.amount.amount, transaction.amount.currency, transaction.date) or _ZERO


def _days_of(moving: List[Transaction], today: date) -> Tuple[Tuple[date, ...], Optional[int]]:
    """The last day of each year from the first transaction on, and today; the year of the first one if it is
    too long ago to begin with it."""
    if not moving:
        return (), None

    first = min(entry.date for entry in moving).year
    start = max(first, today.year - MOST_YEARS + 1)
    ends = [date(year, 12, 31) for year in range(start, today.year)]
    return (*ends, today), first if start > first else None


def _prices(
    securities: Dict[str, Security], moving: Iterable[Transaction], days: Tuple[date, ...], currencies: Currencies
) -> Dict[str, List[Decimal]]:
    """What one share is worth on each of the days, in the currency of the file."""
    movements: Dict[str, List[Transaction]] = defaultdict(list)
    for transaction in sorted(moving, key=lambda entry: entry.date_time):
        movements[transaction.security.uuid].append(transaction)

    return {
        uuid: [
            currencies.to_base(price, security.currency, day) or _ZERO
            for price, day in zip(price_on(security, movements[uuid], days, currencies), days)
        ]
        for uuid, security in securities.items()
    }


def _by_value(securities: Dict[str, Security], steps: List[Step], prices: Dict[str, List[Decimal]]) -> Dict[str, int]:
    """The place of each security by its uuid: by the most it was worth in all securities accounts together."""
    most: Dict[str, Decimal] = defaultdict(lambda: _ZERO)
    for day, step in enumerate(steps):
        shares: Dict[str, Decimal] = defaultdict(lambda: _ZERO)
        for (_, security), amounts in step.held.items():
            shares[security] += amounts.shares
        for security, held in shares.items():
            most[security] = max(most[security], held * prices[security][day])

    ordered = sorted(securities, key=lambda uuid: (-most[uuid], securities[uuid].name.casefold(), uuid))
    return {uuid: place for place, uuid in enumerate(ordered)}


def _by_name(moving: Iterable[Transaction]) -> List[Portfolio]:
    accounts = {}
    for transaction in moving:
        for account in (transaction.portfolio, transaction.target_portfolio):
            if account is not None:
                accounts[account.uuid] = account
    return sorted(accounts.values(), key=lambda account: (account.name.casefold(), account.uuid))


class _Found:
    """What the steps hold, with places in lists instead of uuids, and with values."""

    def __init__(
        self, steps: List[Step], prices: Dict[str, List[Decimal]], accounts: Dict[str, int], securities: Dict[str, int]
    ):
        self._steps = steps
        self._prices = prices
        self._accounts = accounts
        self._securities = securities

    def holdings(self) -> Iterable[Holding]:
        found = []
        for day, step in enumerate(self._steps):
            for (account, security), amounts in step.held.items():
                price = self._prices[security][day]
                found.append(
                    Holding(
                        day=day,
                        account=self._accounts[account],
                        security=self._securities[security],
                        shares=amounts.shares,
                        price=price,
                        value=amounts.shares * price,
                        paid=amounts.paid,
                    )
                )
        return sorted(found, key=lambda entry: (entry.day, entry.account, entry.security))

    def flows(self) -> Iterable[Flow]:
        for day, step in enumerate(self._steps):
            for (source, target, security), amounts in step.stayed.items():
                yield self._flow(day, security, source, target, amounts)
            for (target, security), amounts in step.came.items():
                yield self._flow(day, security, None, target, amounts)
            for (source, security), amounts in step.left.items():
                yield self._flow(day, security, source, None, amounts)

    def _flow(
        self, day: int, security: str, source: Optional[str], target: Optional[str], amounts: Amounts
    ) -> Flow:
        prices = self._prices[security]
        return Flow(
            day=day,
            security=self._securities[security],
            source=None if source is None else self._accounts[source],
            target=None if target is None else self._accounts[target],
            shares=amounts.shares,
            value_before=None if source is None else amounts.shares * prices[day - 1],
            value_after=None if target is None else amounts.shares * prices[day],
            paid=amounts.paid,
            received=amounts.received if target is None else None,
            has_deliveries=amounts.has_deliveries,
        )

    def passed(self) -> Iterable[Passed]:
        found = [
            Passed(
                day=day,
                account=self._accounts[account],
                security=self._securities[security],
                shares=amounts.shares,
                # a part of a purchase or sale can have a fraction of a cent
                paid=amounts.paid.quantize(_CENT),
                received=amounts.received.quantize(_CENT),
                has_deliveries=amounts.has_deliveries,
            )
            for day, step in enumerate(self._steps)
            for (account, security), amounts in step.passed.items()
        ]
        return sorted(found, key=lambda entry: (-entry.day, entry.security, entry.account))
