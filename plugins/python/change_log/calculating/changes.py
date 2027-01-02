"""Compares the transactions of a file with those it had earlier.

A transaction is known by its ``uuid``, which Portfolio Performance never
changes. A security or an account is as well, so a new name is no change of
the transactions that refer to it.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Sequence, Tuple

from parse import Transaction, UnitKind


class Field(Enum):
    """What can differ in a transaction, in the order in which it is shown. The values name its attributes, except
    for the three kinds of parts and the date."""

    KIND = "kind"
    DATE = "date"
    SECURITY = "security"
    SHARES = "shares"
    AMOUNT = "amount"
    TARGET_AMOUNT = "target_amount"
    FEES = "fees"
    TAXES = "taxes"
    GROSS_VALUE = "gross_value"
    PORTFOLIO = "portfolio"
    TARGET_PORTFOLIO = "target_portfolio"
    ACCOUNT = "account"
    TARGET_ACCOUNT = "target_account"
    EX_DATE = "ex_date"
    NOTE = "note"
    SOURCE = "source"


_UNITS = {Field.FEES: UnitKind.FEE, Field.TAXES: UnitKind.TAX, Field.GROSS_VALUE: UnitKind.GROSS_VALUE}

# these are compared by what they refer to, whatever its name
_REFERENCES = (Field.SECURITY, Field.PORTFOLIO, Field.TARGET_PORTFOLIO, Field.ACCOUNT, Field.TARGET_ACCOUNT)


@dataclass(frozen=True)
class Change:
    """A transaction that is there before and now, with at least one difference."""

    before: Transaction
    now: Transaction
    fields: Tuple[Field, ...]


@dataclass(frozen=True)
class Changes:
    """Each list has the latest transaction first."""

    added: Tuple[Transaction, ...]
    deleted: Tuple[Transaction, ...]
    changed: Tuple[Change, ...]

    @property
    def is_empty(self) -> bool:
        return not (self.added or self.deleted or self.changed)


def compare(before: Sequence[Transaction], now: Sequence[Transaction]) -> Changes:
    """
    :param before: the transactions as they were, oldest first
    :param now: the transactions as they are, oldest first
    """
    earlier = {transaction.uuid: transaction for transaction in before}
    present = {transaction.uuid for transaction in now}

    changes = []
    for transaction in now:
        if transaction.uuid in earlier:
            fields = _differences(earlier[transaction.uuid], transaction)
            if fields:
                changes.append(Change(before=earlier[transaction.uuid], now=transaction, fields=fields))

    return Changes(
        added=tuple(transaction for transaction in reversed(now) if transaction.uuid not in earlier),
        deleted=tuple(transaction for transaction in reversed(before) if transaction.uuid not in present),
        changed=tuple(reversed(changes)),
    )


def value_of(field: Field, transaction: Transaction) -> Any:
    """What the transaction has in this field; None or an empty tuple if it has nothing."""
    if field in _UNITS:
        return transaction.units_of(_UNITS[field])
    # with its time
    if field is Field.DATE:
        return transaction.date_time
    return getattr(transaction, field.value)


def _differences(before: Transaction, now: Transaction) -> Tuple[Field, ...]:
    return tuple(field for field in Field if _compared(field, before) != _compared(field, now))


def _compared(field: Field, transaction: Transaction) -> Any:
    value = value_of(field, transaction)
    if field in _REFERENCES:
        # apart from one the transaction does not name: one the file does not have
        return value.uuid if value else field.value in transaction.dangling
    return value
