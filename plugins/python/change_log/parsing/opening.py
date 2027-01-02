"""The section "atOpening": the transactions as they were when the file was opened."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple

from parse import Document, Transaction, parse_document


@dataclass(frozen=True)
class Opening:
    opened_at: datetime
    # oldest first; what they refer to has the name it had then
    transactions: Tuple[Transaction, ...]


def parse_opening(document: Document) -> Optional[Opening]:
    """The file when it was opened; None if Portfolio Performance could not hand it over."""
    section = document.raw.get("atOpening")
    if section is None:
        return None

    # its parts have the names and the form they have in the document itself
    before = parse_document({**document.raw, **section})

    return Opening(opened_at=datetime.fromisoformat(section["openedAt"]), transactions=before.transactions)
