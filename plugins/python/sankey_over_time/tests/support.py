"""Shared by the tests: the import paths, and short ways to make transactions and documents."""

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
from parse import Document, Portfolio, TransactionKind, read_document  # noqa: E402

OLD = Portfolio(uuid="O", name="Old Bank", retired=False, reference_account=None)
NEW = Portfolio(uuid="N", name="New Bank", retired=False, reference_account=None)


def load_document() -> Document:
    """9 transactions from 2023-01-02 to 2024-08-01, with one security and two cash accounts."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)


def document(*transactions, today="2024-06-30", rates=()) -> Document:
    """A file in euros with these transactions, opened on this day."""
    sample = load_document()
    return replace(
        sample,
        gui=replace(sample.gui, today=date.fromisoformat(today)),
        file=replace(sample.file, base_currency="EUR"),
        transactions=tuple(sorted(transactions, key=lambda entry: entry.date_time)),
        exchange_rates=tuple(rates),
    )


def move(kind, when, shares, amount, of, portfolio=OLD, **others):
    """A transaction with shares."""
    return replace(booking(kind, when, amount, shares=shares, of=of, **others), portfolio=portfolio)


def buy(when, shares, amount, of, portfolio=OLD, **others):
    return move(TransactionKind.PURCHASE, when, shares, amount, of, portfolio, **others)


def sell(when, shares, amount, of, portfolio=OLD, **others):
    return move(TransactionKind.SALE, when, shares, amount, of, portfolio, **others)


def transfer(when, shares, amount, of, source=OLD, target=NEW):
    return move(TransactionKind.SECURITY_TRANSFER, when, shares, amount, of, source, target_portfolio=target)


def example() -> Document:
    """The example of docs/sankey-over-time.md, opened on 2024-06-30."""
    fund = security(("2022-12-30", "10"), ("2023-12-29", "12"), ("2024-06-28", "15"), name="Example Fund")
    share = security(("2022-12-30", "20"), ("2023-12-29", "30"), name="Example AG")

    return document(
        buy("2022-03-01", "100", "900", fund),
        buy("2022-05-02", "10", "180", share),
        buy("2023-02-01", "20", "220", fund),
        transfer("2023-06-01", "40", "440", fund),
        sell("2023-09-01", "10", "260", share),
        buy("2024-02-01", "5", "150", share),
        sell("2024-03-01", "5", "170", share),
        sell("2024-04-02", "70", "980", fund),
    )
