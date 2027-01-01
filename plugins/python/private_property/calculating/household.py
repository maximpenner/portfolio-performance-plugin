"""What is entered for a household that wants to buy a property to live in, and the example the page starts with."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Household:
    # per month: what comes in after taxes, what living costs without housing, and what the property will cost to run
    income: Decimal
    living: Decimal
    running: Decimal
    # what the buyers pay without the loan
    equity: Decimal
    # the costs of the purchase, each in percent of the purchase price
    transfer_tax: Decimal
    notary: Decimal
    agent: Decimal
    # after how many years the loan is paid back
    debt_free: int
    # the interest of the loan per year, in percent
    rate: Decimal
    # how long the interest is fixed
    years: int
    # the interest per year after that time, in percent
    later_rate: Decimal


# made up, with round figures
EXAMPLE = Household(
    income=Decimal("5000"),
    living=Decimal("2800"),
    running=Decimal("500"),
    equity=Decimal("100000"),
    transfer_tax=Decimal("5"),
    notary=Decimal("2"),
    agent=Decimal("3"),
    debt_free=30,
    rate=Decimal("3.5"),
    years=15,
    later_rate=Decimal("5"),
)
