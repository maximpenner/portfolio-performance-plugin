"""Tab 2: every transaction as a row of one table."""

from typing import Any, List

from render import Cell, Column, Formatter, Markup, copy_text, element, markup, paragraph, table
from render import transaction_cells as cells

from calculating import Entry, Listing

from . import labels
from .wording import meant_by

_COLUMNS = (
    Column(cells.DATE),
    Column(cells.TYPE),
    Column(cells.SECURITY),
    Column(cells.SHARES, numeric=True),
    Column(cells.AMOUNT, numeric=True),
    Column(cells.FEES, numeric=True),
    Column(cells.TAXES, numeric=True),
    Column(cells.PORTFOLIO),
    Column(cells.ACCOUNT),
    Column(cells.NOTE),
    Column(cells.REFERENCE),
)


def table_tab(listing: Listing, formatter: Formatter) -> Markup:
    return markup(
        *(paragraph(text, muted=True) for text in labels.TABLE_INTRODUCTION),
        table(_COLUMNS, [_row(entry, formatter) for entry in reversed(listing.entries)], sortable=True),
    )


def _row(entry: Entry, formatter: Formatter) -> List[Any]:
    """Figures carry what they are sorted by: as they are written, they do not sort by their text."""
    transaction = entry.transaction
    currency = transaction.amount.currency

    return [
        cells.date(transaction, formatter),
        cells.kind(transaction),
        cells.security(transaction),
        cells.shares(transaction, formatter),
        cells.amount(transaction, formatter),
        Cell(formatter.amount(entry.fees, currency), sort=entry.fees) if entry.fees else "",
        Cell(formatter.amount(entry.taxes, currency), sort=entry.taxes) if entry.taxes else "",
        cells.portfolio(transaction),
        cells.account(transaction),
        _note(entry, formatter),
        copy_text(entry.reference),
    ]


def _note(entry: Entry, formatter: Formatter) -> Any:
    """The note; below it, for each reference in it, which transaction is meant."""
    note = entry.transaction.note or ""
    if not entry.refers_to:
        return note

    meant = (element("div", cells.TO.lstrip() + meant_by(reference, formatter)) for reference in entry.refers_to)
    return Cell(markup(note, element("div", *meant, class_="pp-muted")), sort=note)
