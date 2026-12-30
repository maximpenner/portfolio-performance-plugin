"""The check of the references in the notes: does each one stand for one transaction?"""

from typing import Iterable, Iterator

from calculate import References
from parse import Transaction

from .finding import Check, Finding


def check_references(transactions: Iterable[Transaction], references: References) -> Iterator[Finding]:
    """A reference to a transaction that was deleted, that lost some of its signs, or that fits several."""
    for transaction in transactions:
        broken = tuple(found for found in references.found_in(transaction.note) if not found.transaction)
        if broken:
            yield Finding(Check.BROKEN_REFERENCE, transaction, references=broken)
