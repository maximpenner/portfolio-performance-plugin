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
    """Since it was opened, t12 was added, t0 deleted and t3 changed, and the account A1 has another name."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)


def deposit(uuid: str, when: str = "2024-01-01", amount: str = "1", **values) -> Transaction:
    return Transaction(
        uuid=uuid,
        kind=TransactionKind.DEPOSIT,
        date_time=datetime.fromisoformat(when),
        amount=Money(Decimal(amount), "EUR"),
        **values,
    )
