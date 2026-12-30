"""Tab "Key and values": a list of labels with their values."""

from datetime import date
from decimal import Decimal

from render import Formatter, Markup, key_values

from .example import example, tab

_BOUGHT = date(2024, 3, 9)


def key_values_tab(formatter: Formatter) -> Markup:
    return tab(
        example(
            "Key and values",
            key_values(
                [
                    ("Security", "Example AG"),
                    ("ISIN", "DE0000000001"),
                    ("Shares", formatter.shares(Decimal("10.5"))),
                    ("Bought on", formatter.date(_BOUGHT)),
                ]
            ),
            "For the details of one thing.",
        )
    )
