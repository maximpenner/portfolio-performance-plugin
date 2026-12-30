"""What is agreed when a box spread is sold, and the example the page starts with."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Conditions:
    # the two strike prices of the box, in points of the price
    upper_strike: Decimal
    lower_strike: Decimal
    # what one point of the price is worth in money
    multiplier: Decimal
    # of the whole trade, in money
    fees: Decimal
    # of the multiplier and the fees, and with them of every amount; only shown
    currency: str
    # the day the amount is received
    start: date
    # the day the amount is paid back
    expiry: date
    # the price the box is sold for, in points
    fill_price: Decimal
    # the page also shows one step below and one step above the fill price
    price_step: Decimal


EXAMPLE = Conditions(
    upper_strike=Decimal("5200"),
    lower_strike=Decimal("4200"),
    multiplier=Decimal("10"),
    fees=Decimal("6"),
    currency="EUR",
    start=date(2027, 1, 15),
    expiry=date(2027, 6, 18),
    fill_price=Decimal("987.5"),
    price_step=Decimal("0.1"),
)
