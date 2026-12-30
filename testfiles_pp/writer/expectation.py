"""Writes what must come out of a story: the bookings a plugin must be handed, the tranches left, and the losses.

``verify.py`` compares this with what Portfolio Performance hands to a plugin
after it has read the file, and with what the plugin calculates from it.
"""

from dataclasses import asdict
from decimal import Decimal
from typing import Any, Dict, Union

from .story import Booking, EnteredLosses, LossYear, Story

# the decimals of a price; a price can be a division that never ends
PRICE_DECIMALS = Decimal("0.00000001")


def to_expectation(story: Story) -> Dict[str, Any]:
    expectation: Dict[str, Any] = {
        "file": story.file_name,
        "title": story.title,
        "purpose": story.purpose,
        "bookings": [_booking(booking) for booking in story.bookings],
        "failing_steps": list(story.failing_steps),
        "failing_comparisons": [
            {"securities_account": depot, "security": security} for depot, security in story.failing_comparisons
        ],
        "tranches": [
            {
                "securities_account": depot,
                "security": security,
                "tranches": [
                    {
                        "acquired": tranche.acquired.isoformat(),
                        "shares": _number(tranche.shares),
                        "price": _number(tranche.price.quantize(PRICE_DECIMALS)),
                    }
                    for tranche in tranches
                ],
            }
            for (depot, security), tranches in story.tranches.items()
        ],
    }
    if story.loss_years:
        expectation["losses"] = {
            "company_shares": story.company_shares,
            "abroad": story.abroad,
            "entered": [_losses(entered) for entered in story.entered_losses],
            "years": [_losses(year) for year in story.loss_years],
        }
    return expectation


def _losses(losses: Union[EnteredLosses, LossYear]) -> Dict[str, Any]:
    """An amount that is not entered is left out. A bank that is null is the tax return."""
    return {
        name: "%.2f" % value if isinstance(value, Decimal) else value
        for name, value in asdict(losses).items()
        if value is not None or name == "bank"
    }


def _booking(booking: Booking) -> Dict[str, Any]:
    result: Dict[str, Any] = {"date": booking.when.isoformat(timespec="minutes"), "kind": booking.kind.value}
    if booking.security:
        result["security"] = booking.security.name
    if booking.depot:
        result["securities_account"] = booking.depot.name
    if booking.target:
        result["target"] = booking.target.name
    if booking.shares:
        result["shares"] = _number(booking.shares)
    result["amount"] = "%.2f" % booking.amount
    result["currency"] = booking.currency
    return result


def _number(value: Decimal) -> str:
    """Without zeros at the end: 2.50 as 2.5, 10.00 as 10."""
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text
