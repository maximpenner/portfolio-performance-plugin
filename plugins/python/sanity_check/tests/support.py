"""Shared by the tests: the import paths, the sample document and short ways to make objects."""

import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Optional

# plugins/python/<plugin>/tests/support.py
PLUGIN = Path(__file__).resolve().parents[1]
SHARED = Path(__file__).resolve().parents[3] / "shared"

# the plugin's own stages, and the library shared by all plugins
for folder in (PLUGIN, SHARED / "python"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from parse import (  # noqa: E402
    Account,
    Document,
    Money,
    Portfolio,
    Security,
    Transaction,
    TransactionKind,
    Unit,
    UnitKind,
    read_document,
)

Kind = TransactionKind

SECURITY = Security(uuid="S", name="Example ETF", currency="EUR", isin=None, wkn=None, ticker=None, retired=False)
OTHER_SECURITY = Security(uuid="T", name="Other ETF", currency="EUR", isin=None, wkn=None, ticker=None, retired=False)
CASH = Account(uuid="A", name="Cash", currency="EUR", retired=False)
SAVINGS = Account(uuid="B", name="Savings", currency="EUR", retired=False)
DOLLARS = Account(uuid="D", name="Dollars", currency="USD", retired=False)
DEPOT = Portfolio(uuid="P", name="Depot P", retired=False, reference_account=CASH)
OTHER_DEPOT = Portfolio(uuid="Q", name="Depot Q", retired=False, reference_account=CASH)


def load_document() -> Document:
    """9 transactions in 2023 and 2024 with nothing wrong; the day the plugin was run is 2024-12-31."""
    with open(SHARED.parents[1] / "docs" / "api" / "input.example.json", encoding="utf-8") as stream:
        return read_document(stream)


def booking(kind: TransactionKind, when: str, amount: str = "100", currency: str = "EUR", **parts) -> Transaction:
    """A transaction with the parts given by the name of their field; the uuid is made up.

    :param when: a day, or a day with a time of day: "2024-03-01T09:30:00"
    """
    return Transaction(
        uuid="%s %s %s" % (kind.value, when, sorted(parts)),
        kind=kind,
        date_time=datetime.fromisoformat(when),
        amount=Money(Decimal(amount), currency),
        **parts,
    )


def buy(when: str, shares: str, at: Portfolio = DEPOT, of: Security = SECURITY, amount: str = "100") -> Transaction:
    return booking(Kind.PURCHASE, when, amount, shares=Decimal(shares), security=of, portfolio=at, account=CASH)


def sell(when: str, shares: str, at: Portfolio = DEPOT, of: Security = SECURITY, amount: str = "100") -> Transaction:
    return booking(Kind.SALE, when, amount, shares=Decimal(shares), security=of, portfolio=at, account=CASH)


def transfer(when: str, shares: str, at: Portfolio, to: Optional[Portfolio], of: Security = SECURITY) -> Transaction:
    return booking(
        Kind.SECURITY_TRANSFER, when, shares=Decimal(shares), security=of, portfolio=at, target_portfolio=to
    )


def dividend(when: str, of: Optional[Security] = SECURITY) -> Transaction:
    return booking(Kind.DIVIDEND, when, "5", security=of, account=CASH)


def fee(amount: str) -> Unit:
    return Unit(UnitKind.FEE, Money(Decimal(amount), "EUR"))


def tax(amount: str) -> Unit:
    return Unit(UnitKind.TAX, Money(Decimal(amount), "EUR"))
