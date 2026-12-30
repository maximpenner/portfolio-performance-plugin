"""Tab "Tiles": a row of boxes with one prominent value each."""

from decimal import Decimal

from render import Formatter, Markup, tiles

from .example import example, tab


def tiles_tab(formatter: Formatter) -> Markup:
    return tab(
        example(
            "Tiles",
            tiles([("Entries", 3), ("Sum", formatter.amount(Decimal(150), "EUR")), ("Year", 2024)]),
            "For the few figures a page leads with. The tiles wrap if the window is narrow.",
        )
    )
