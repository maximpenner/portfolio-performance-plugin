"""What is entered for a property that is bought to be rented out, and the example the page starts with."""

from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal

# whether a loss from renting lowers the tax on other income, as plan.js reads it
LOSS_COUNTED = "counted"
LOSS_IGNORED = "ignored"

# how often interest is calculated and a payment made, as plan.js reads it
PAYMENTS_MONTHLY = "monthly"
PAYMENTS_YEARLY = "yearly"


@dataclass(frozen=True)
class Purchase:
    # the year the property is bought in; the years of the page are counted from it
    year: int
    # the two parts of the purchase price
    land: Decimal
    building: Decimal
    # the costs of the purchase, each in percent of the purchase price
    transfer_tax: Decimal
    notary: Decimal
    agent: Decimal
    # what the buyer pays without the loan
    equity: Decimal
    # what is rented out, in square metres, and the rent for one of them per month
    area: Decimal
    rent: Decimal
    # the costs of the owner per year, in percent of the purchase price
    upkeep: Decimal
    # of the building per year, in percent
    depreciation: Decimal
    # the tax on each further unit of income, in percent
    tax_rate: Decimal
    # LOSS_COUNTED or LOSS_IGNORED
    loss: str
    # of the loan per year, in percent: the interest, and what is paid back in the first year
    rate: Decimal
    repayment: Decimal
    # how long the interest is fixed; the property is sold at the end
    years: int
    # PAYMENTS_MONTHLY or PAYMENTS_YEARLY
    payments: str
    # from one year to the next, in percent
    rent_change: Decimal
    upkeep_change: Decimal
    value_change: Decimal


# made up, with round figures
EXAMPLE = Purchase(
    year=2027,
    land=Decimal("100000"),
    building=Decimal("300000"),
    transfer_tax=Decimal("5"),
    notary=Decimal("2"),
    agent=Decimal("3"),
    equity=Decimal("100000"),
    area=Decimal("100"),
    rent=Decimal("12"),
    upkeep=Decimal("1"),
    depreciation=Decimal("2"),
    tax_rate=Decimal("42"),
    loss=LOSS_COUNTED,
    rate=Decimal("3.5"),
    repayment=Decimal("2"),
    years=15,
    payments=PAYMENTS_MONTHLY,
    rent_change=Decimal("1"),
    upkeep_change=Decimal("1"),
    value_change=Decimal("1"),
)


def example_for(today: date) -> Purchase:
    """The example, bought in the running year."""
    return replace(EXAMPLE, year=today.year)
