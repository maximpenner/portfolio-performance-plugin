"""What a reference in a note stands for, as text."""

from calculate import Reference
from render import Formatter
from render import transaction_cells as cells

from . import labels


def meant_by(reference: Reference, formatter: Formatter) -> str:
    """What a code in a note stands for, in one line."""
    transaction = reference.transaction

    if transaction:
        return labels.REFERS_TO % (
            formatter.date(transaction.date),
            cells.kind(transaction),
            cells.subject(transaction),
            cells.amount(transaction, formatter).content,
        )
    if reference.transactions:
        return labels.REFERS_TO_SEVERAL % (reference.code, len(reference.transactions))

    return labels.REFERS_TO_NOTHING % reference.code
