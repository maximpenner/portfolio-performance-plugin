"""Shared by the tests: the import paths, the sample document and short ways to make objects."""

import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

# plugins/python/<plugin>/tests/support.py
PLUGIN = Path(__file__).resolve().parents[1]
SHARED = Path(__file__).resolve().parents[3] / "shared"

# the plugin's own stages, the library shared by all plugins, and what their tests share
for folder in (PLUGIN, SHARED / "python", SHARED / "testing"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from builders import booking, security  # noqa: E402

from parse import Document, Portfolio, Security, Transaction, TransactionKind, read_document  # noqa: E402

OTHER_DEPOT = Portfolio(uuid="Q", name="Other depot", retired=False, reference_account=None)


def load_document() -> Document:
    """One security with 4 prices in 2023 and 2024, bought in 2023; the day the plugin was run is 2024-12-31."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)


def document_with(securities, transactions=(), today: str = "2024-12-31") -> Document:
    """The sample document with other securities and transactions, run on another day."""
    sample = load_document()
    return replace(
        sample,
        securities=tuple(securities),
        transactions=tuple(transactions),
        gui=replace(sample.gui, today=date.fromisoformat(today)),
    )


def priced(*days: str, name: str = "Example ETF", latest: str = "") -> Security:
    """A security with a price on each of the days, and one fetched last on ``latest``."""
    return security(*((day, "10") for day in days), name=name, latest=(latest, "10") if latest else None)


def buy(when: str, shares: str, of: Security) -> Transaction:
    return booking(TransactionKind.PURCHASE, when, "100", shares=shares, of=of)


def sell(when: str, shares: str, of: Security) -> Transaction:
    return booking(TransactionKind.SALE, when, "100", shares=shares, of=of)


def example_of_the_document() -> Document:
    """The example of docs/price-check.md: six prices, three transactions, run on 2024-06-30."""
    fund = priced("2024-01-02", "2024-01-03", "2024-01-05", "2024-01-19", "2024-03-28", latest="2024-06-21")
    transactions = [buy("2023-12-20", "10", fund), sell("2024-01-19", "10", fund), buy("2024-06-03", "4", fund)]
    return document_with([fund], transactions, today="2024-06-30")


def transfer(when: str, shares: str, of: Security) -> Transaction:
    """From the one securities account into the other."""
    return booking(TransactionKind.SECURITY_TRANSFER, when, "0", shares=shares, of=of, target_portfolio=OTHER_DEPOT)
