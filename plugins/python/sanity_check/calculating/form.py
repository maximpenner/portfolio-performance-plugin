"""The checks of one transaction by itself: does it have what its type needs, and do its figures fit?"""

from datetime import date
from decimal import Decimal
from typing import Iterator, Tuple

from calculate import fees_of, taxes_of
from parse import Transaction, TransactionKind

from .finding import Check, Finding, Part

_ZERO = Decimal(0)

_TRADE = (Part.SECURITY, Part.SHARES, Part.PORTFOLIO, Part.ACCOUNT)
_DELIVERY = (Part.SECURITY, Part.SHARES, Part.PORTFOLIO)
_CASH = (Part.ACCOUNT,)

# what a transaction of a type must have
NEEDED = {
    TransactionKind.PURCHASE: _TRADE,
    TransactionKind.SALE: _TRADE,
    TransactionKind.INBOUND_DELIVERY: _DELIVERY,
    TransactionKind.OUTBOUND_DELIVERY: _DELIVERY,
    TransactionKind.SECURITY_TRANSFER: _DELIVERY + (Part.TARGET_PORTFOLIO,),
    TransactionKind.CASH_TRANSFER: _CASH + (Part.TARGET_ACCOUNT,),
    TransactionKind.DIVIDEND: (Part.SECURITY,) + _CASH,
    TransactionKind.DEPOSIT: _CASH,
    TransactionKind.REMOVAL: _CASH,
    TransactionKind.INTEREST: _CASH,
    TransactionKind.INTEREST_CHARGE: _CASH,
    TransactionKind.FEE: _CASH,
    TransactionKind.FEE_REFUND: _CASH,
    TransactionKind.TAX: _CASH,
    TransactionKind.TAX_REFUND: _CASH,
}

# types whose amount contains the fees and taxes, so that they cannot be more than it
_COSTS_IN_AMOUNT = (TransactionKind.PURCHASE, TransactionKind.INBOUND_DELIVERY)

# types that only move shares: an amount of zero says nothing against them
_WITHOUT_MONEY = (
    TransactionKind.SECURITY_TRANSFER,
    TransactionKind.INBOUND_DELIVERY,
    TransactionKind.OUTBOUND_DELIVERY,
)

# the parts that refer to something of the file, by the name of their field in a transaction
_REFERENCES = (Part.SECURITY, Part.PORTFOLIO, Part.ACCOUNT, Part.TARGET_PORTFOLIO, Part.TARGET_ACCOUNT)


def check_form(transaction: Transaction, today: date) -> Iterator[Finding]:
    """What is wrong with the transaction, seen without the others."""
    unknown = tuple(part for part in _REFERENCES if part.value in transaction.dangling)
    if unknown:
        yield Finding(Check.UNKNOWN_REFERENCE, transaction, parts=unknown)

    # what refers to nothing of the file is listed above, not as missing
    missing = tuple(
        part for part in NEEDED[transaction.kind] if part not in unknown and not _value_of(transaction, part)
    )
    if missing:
        yield Finding(Check.MISSING_PART, transaction, parts=missing)

    same = _same_accounts(transaction)
    if same:
        yield Finding(Check.SAME_ACCOUNT, transaction, parts=same)

    below_zero = _below_zero(transaction)
    if below_zero:
        yield Finding(Check.BELOW_ZERO, transaction, parts=below_zero)

    wrong_currency = _wrong_currencies(transaction)
    if wrong_currency:
        yield Finding(Check.WRONG_CURRENCY, transaction, parts=wrong_currency)

    costs = fees_of(transaction) + taxes_of(transaction)
    # without fees and taxes there is nothing to be more than the amount, also not if that is below zero
    if transaction.kind in _COSTS_IN_AMOUNT and costs > max(transaction.amount.amount, _ZERO):
        yield Finding(Check.COSTS_EXCEED_AMOUNT, transaction, costs=costs)

    if transaction.date > today:
        yield Finding(Check.IN_THE_FUTURE, transaction)

    if transaction.kind not in _WITHOUT_MONEY and transaction.amount.amount == _ZERO:
        yield Finding(Check.NOTHING_BOOKED, transaction)


def _value_of(transaction: Transaction, part: Part):
    return getattr(transaction, part.value)


def _same_accounts(transaction: Transaction) -> Tuple[Part, ...]:
    """A transfer that leads to the account it comes from."""
    parts = []
    if transaction.portfolio and transaction.portfolio == transaction.target_portfolio:
        parts.append(Part.PORTFOLIO)
    if transaction.account and transaction.account == transaction.target_account:
        parts.append(Part.ACCOUNT)
    return tuple(parts)


def _below_zero(transaction: Transaction) -> Tuple[Part, ...]:
    parts = []
    if transaction.shares is not None and transaction.shares < _ZERO:
        parts.append(Part.SHARES)
    if transaction.amount.amount < _ZERO or (transaction.target_amount and transaction.target_amount.amount < _ZERO):
        parts.append(Part.AMOUNT)
    if any(unit.amount.amount < _ZERO for unit in transaction.units):
        parts.append(Part.UNIT)
    return tuple(parts)


def _wrong_currencies(transaction: Transaction) -> Tuple[Part, ...]:
    """Money is booked in a cash account in the currency of that account."""
    parts = []
    if transaction.account and transaction.amount.currency != transaction.account.currency:
        parts.append(Part.ACCOUNT)

    received = transaction.target_amount or transaction.amount
    if transaction.target_account and received.currency != transaction.target_account.currency:
        parts.append(Part.TARGET_ACCOUNT)

    return tuple(parts)
