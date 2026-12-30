"""The net worth on each day: the money in the cash accounts and the securities at their price of the day.

The rules are those of the statement of assets of Portfolio Performance.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from parse import Account, Security, Transaction, TransactionKind

from .amounts import fees_of, taxes_of
from .currencies import Currencies
from .daily_rates import DailyRates
from .days import latest_on, sums_on
from .prices import prices_of
from .shares import changes_of

_ZERO = Decimal(0)
_CENT = Decimal("0.01")

_INTO_CASH = (
    TransactionKind.DEPOSIT,
    TransactionKind.INTEREST,
    TransactionKind.DIVIDEND,
    TransactionKind.FEE_REFUND,
    TransactionKind.TAX_REFUND,
    TransactionKind.SALE,
)
_OUT_OF_CASH = (
    TransactionKind.REMOVAL,
    TransactionKind.INTEREST_CHARGE,
    TransactionKind.FEE,
    TransactionKind.TAX,
    TransactionKind.PURCHASE,
    TransactionKind.CASH_TRANSFER,
)
_LEAVING = (TransactionKind.SALE, TransactionKind.OUTBOUND_DELIVERY)

Changes = List[Tuple[date, Decimal]]


@dataclass(frozen=True)
class NetWorth:
    # at the end of each day, in the currency of the file
    values: Tuple[Decimal, ...]
    # names of the cash accounts and securities that are not in it, because no exchange rate is known
    not_counted: Tuple[str, ...]


def calculate_net_worth(
    transactions: Sequence[Transaction], days: Sequence[date], currencies: Currencies, rates: DailyRates
) -> NetWorth:
    totals = [_ZERO] * len(days)
    not_counted = []

    for account, changes in _changes_of_cash(transactions):
        rate = rates.of(account.currency)
        if rate is None:
            not_counted.append(account.name)
        else:
            _add(totals, sums_on(changes, days), rate)

    for security, movements in _movements(transactions):
        rate = rates.of(security.currency)
        if rate is None:
            not_counted.append(security.name)
        else:
            shares = sums_on(_changes_of_shares(movements), days)
            _add(totals, shares, rate, _price_on(security, movements, days, currencies))

    return NetWorth(values=tuple(total.quantize(_CENT) for total in totals), not_counted=tuple(not_counted))


def _add(
    totals: List[Decimal],
    amounts: Sequence[Decimal],
    rates: Sequence[Decimal],
    prices: Optional[Sequence[Decimal]] = None,
) -> None:
    for index, amount in enumerate(amounts):
        if amount:
            value = amount * prices[index] if prices else amount
            totals[index] += value * rates[index]


# -------------------------------------------------------------------- cash


def _changes_of_cash(transactions: Iterable[Transaction]) -> List[Tuple[Account, Changes]]:
    """What comes into each cash account and what leaves it."""
    accounts: Dict[str, Account] = {}
    changes: Dict[str, Changes] = defaultdict(list)

    def book(account: Optional[Account], day: date, amount: Decimal) -> None:
        if account is not None:
            accounts[account.uuid] = account
            changes[account.uuid].append((day, amount))

    for transaction in transactions:
        if transaction.kind in _INTO_CASH:
            book(transaction.account, transaction.date, transaction.amount.amount)
        elif transaction.kind in _OUT_OF_CASH:
            book(transaction.account, transaction.date, -transaction.amount.amount)

        if transaction.kind is TransactionKind.CASH_TRANSFER:
            arrived = transaction.target_amount or transaction.amount
            book(transaction.target_account, transaction.date, arrived.amount)

    return [(accounts[uuid], changes[uuid]) for uuid in accounts]


# -------------------------------------------------------------- securities


def _movements(transactions: Iterable[Transaction]) -> List[Tuple[Security, List[Transaction]]]:
    """The transactions that move shares, per security and in the order of their time."""
    securities: Dict[str, Security] = {}
    movements: Dict[str, List[Transaction]] = defaultdict(list)

    for transaction in sorted(transactions, key=lambda entry: entry.date_time):
        if changes_of(transaction):
            securities[transaction.security.uuid] = transaction.security
            movements[transaction.security.uuid].append(transaction)

    return [(securities[uuid], movements[uuid]) for uuid in securities]


def _changes_of_shares(movements: Iterable[Transaction]) -> Changes:
    """A transfer to another securities account is there twice: its shares leave and come."""
    return [(transaction.date, change.shares) for transaction in movements for change in changes_of(transaction)]


def _price_on(
    security: Security, movements: Sequence[Transaction], days: Sequence[date], currencies: Currencies
) -> List[Decimal]:
    """The price on each day or the last one before. Before the first price that one counts, and a
    security without a price is worth what was paid or received for a share the last time."""
    known = prices_of(security)
    first = known[0][1] if known else _ZERO
    prices = [first if price is None else price for price in latest_on(known, days)]

    if all(prices):
        return prices

    paid = latest_on([(transaction.date, _paid(transaction, currencies)) for transaction in movements], days)
    return [price or instead or _ZERO for price, instead in zip(prices, paid)]


def _paid(transaction: Transaction, currencies: Currencies) -> Decimal:
    """Per share, without fees and taxes, in the currency of the security."""
    costs = fees_of(transaction) + taxes_of(transaction)
    if transaction.kind is TransactionKind.SECURITY_TRANSFER:
        costs = _ZERO

    amount = transaction.amount.amount + (costs if transaction.kind in _LEAVING else -costs)
    rate = currencies.rate(transaction.amount.currency, transaction.security.currency, transaction.date)
    return _ZERO if rate is None else amount * rate / transaction.shares
