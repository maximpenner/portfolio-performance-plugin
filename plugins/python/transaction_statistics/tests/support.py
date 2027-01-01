"""Shared by the tests: the import paths, the sample document, and a short way to make others."""

import sys
from dataclasses import replace
from pathlib import Path

# plugins/python/<plugin>/tests/support.py
PLUGIN = Path(__file__).resolve().parents[1]
SHARED = Path(__file__).resolve().parents[3] / "shared"

# the plugin's own stages, the library shared by all plugins, and what their tests share
for folder in (PLUGIN, SHARED / "python", SHARED / "testing"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from parse import Document, read_document  # noqa: E402


def load_document() -> Document:
    """9 transactions from 2023-01-02 to 2024-08-01, with one security and two cash accounts."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)


def document(*transactions, rates=()) -> Document:
    """A file in euros with these transactions."""
    sample = load_document()
    return replace(
        sample,
        file=replace(sample.file, base_currency="EUR"),
        transactions=tuple(transactions),
        exchange_rates=tuple(rates),
    )
