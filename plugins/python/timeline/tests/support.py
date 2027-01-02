"""Shared by the tests: the import paths, the sample document and a short way to make a transaction."""

import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

# plugins/python/<plugin>/tests/support.py
PLUGIN = Path(__file__).resolve().parents[1]
SHARED = Path(__file__).resolve().parents[3] / "shared"

# the plugin's own stages, and the library shared by all plugins
for folder in (PLUGIN, SHARED / "python"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from parse import Document, Money, Transaction, TransactionKind, read_document  # noqa: E402


def load_document() -> Document:
    """9 transactions in 2023 and 2024, which Portfolio Performance stores as 12 records."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)


def booking(kind: TransactionKind, when: str, amount: str = "0") -> Transaction:
    """A transaction with nothing but its type, day and amount; the uuid is made up from them."""
    return Transaction(
        uuid="%s %s" % (kind.value, when),
        kind=kind,
        date_time=datetime.fromisoformat(when),
        amount=Money(Decimal(amount), "EUR"),
    )
