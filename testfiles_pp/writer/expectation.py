"""Writes what must come out of a story: the bookings a plugin must be handed, the tranches left, losses and taxes.

``verify.py`` compares this with what Portfolio Performance hands to a plugin
after it has read the file, and with what the plugin calculates from it.
"""

from dataclasses import asdict
from datetime import date
from decimal import Decimal
from typing import Any, Dict

from .story import Booking, Story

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
            "entered": [_fields(entered) for entered in story.entered_losses],
            "years": [_fields(year) for year in story.loss_years],
        }
    if story.sale_taxes:
        # besides what is entered for the losses
        expectation["taxes"] = {
            "payments": [_fields(entered) for entered in story.entered_payments],
            "entered": [_fields(entered) for entered in story.entered_taxes],
            "sales": [_fields(sale) for sale in story.sale_taxes],
        }
    return expectation


def _fields(entry: Any) -> Dict[str, Any]:
    """Of a dataclass of the story. An amount that is not entered is left out."""

    def written(value: Any) -> Any:
        return "%.2f" % value if isinstance(value, Decimal) else str(value) if isinstance(value, date) else value

    return {name: written(value) for name, value in asdict(entry).items() if value is not None}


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
