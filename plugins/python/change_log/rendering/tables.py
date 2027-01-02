"""The lists of the page: whole transactions, and what was changed in one."""

from typing import Any, Iterable, List, Sequence

from parse import Transaction, Unit
from render import Column, Formatter, Markup, element, table
from render import transaction_cells as cells

from calculating import Change, Field, value_of

from . import labels

_TRANSACTION_COLUMNS = (
    Column(cells.DATE),
    Column(cells.TYPE),
    Column(cells.SECURITY),
    Column(cells.SHARES, numeric=True),
    Column(cells.AMOUNT, numeric=True),
    Column(cells.PORTFOLIO),
    Column(cells.ACCOUNT),
    Column(cells.NOTE),
)

_CHANGE_COLUMNS = (
    Column(cells.DATE),
    Column(cells.TYPE),
    Column(cells.SECURITY),
    Column(cells.PORTFOLIO),
    Column(cells.ACCOUNT),
    Column(labels.COLUMN_FIELD),
    Column(labels.COLUMN_BEFORE),
    Column(labels.COLUMN_NOW),
)


def transactions_table(transactions: Sequence[Transaction], formatter: Formatter) -> Markup:
    return table(_TRANSACTION_COLUMNS, [_transaction(one, formatter) for one in transactions], sortable=True)


def changes_table(changes: Sequence[Change], formatter: Formatter) -> Markup:
    """One row for each difference; the transaction itself is named in the first of its rows, as it is now."""
    return table(_CHANGE_COLUMNS, [row for change in changes for row in _change(change, formatter)])


def _transaction(transaction: Transaction, formatter: Formatter) -> List[Any]:
    return [
        cells.date(transaction, formatter),
        cells.kind(transaction),
        cells.security(transaction),
        cells.shares(transaction, formatter),
        cells.amount(transaction, formatter),
        cells.portfolio(transaction),
        cells.account(transaction),
        transaction.note or "",
    ]


def _change(change: Change, formatter: Formatter) -> Iterable[List[Any]]:
    name = [
        formatter.date_time(change.now.date_time),
        cells.kind(change.now),
        cells.security(change.now),
        cells.portfolio(change.now),
        cells.account(change.now),
    ]

    for field in change.fields:
        before, now = (_value(field, one, formatter) for one in (change.before, change.now))
        yield [*name, labels.FIELDS[field], before, now]
        name = [""] * len(name)


def _value(field: Field, transaction: Transaction, formatter: Formatter) -> Any:
    value = value_of(field, transaction)
    if value is None or value == ():
        return element("span", labels.NO_VALUE, class_="pp-muted")

    if field is Field.KIND:
        return cells.KIND_LABELS[value]
    if field is Field.DATE:
        return formatter.date_time(value)
    if field is Field.EX_DATE:
        return formatter.date(value)
    if field is Field.SHARES:
        return formatter.shares(value)
    if field in (Field.AMOUNT, Field.TARGET_AMOUNT):
        return cells.money(value, formatter)
    if field in (Field.FEES, Field.TAXES, Field.GROSS_VALUE):
        return ", ".join(_unit(unit, formatter) for unit in value)
    if field in (Field.NOTE, Field.SOURCE):
        return value

    # a security or an account
    return value.name


def _unit(unit: Unit, formatter: Formatter) -> str:
    amount = cells.money(unit.amount, formatter)
    if unit.forex is None or unit.exchange_rate is None:
        return amount

    # the rate with as many decimals as it has, like shares
    return labels.CONVERTED % (amount, cells.money(unit.forex, formatter), formatter.shares(unit.exchange_rate))
