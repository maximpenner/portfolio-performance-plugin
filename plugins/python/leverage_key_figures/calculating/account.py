"""What is entered about the account, and the example the page starts with."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Account:
    # what all positions are worth together
    securities: Decimal
    # cash that is owed
    loan: Decimal
    # of the value of the securities, in percent: the equity needed to open a position
    initial_rate: Decimal
    # the same, to keep a position
    maintenance_rate: Decimal
    # of the two amounts, and with them of every amount; only shown
    currency: str
    # of the prices, in percent: the page also shows the figures after it
    fall: Decimal


EXAMPLE = Account(
    securities=Decimal("100000"),
    loan=Decimal("40000"),
    initial_rate=Decimal("50"),
    maintenance_rate=Decimal("25"),
    currency="EUR",
    fall=Decimal("20"),
)
