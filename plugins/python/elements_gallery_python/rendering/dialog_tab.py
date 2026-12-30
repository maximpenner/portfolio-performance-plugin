"""Tab "Dialog"."""

from decimal import Decimal

from render import Column, Formatter, Markup, dialog, paragraph, table

from .example import example, tab


def dialog_tab(formatter: Formatter) -> Markup:
    return tab(
        example(
            "Dialog",
            dialog(
                "Show the details",
                "Details of Example AG",
                paragraph("Content that is needed only now and then, and that would be in the way in the page."),
                table(
                    [Column("Year"), Column("Dividend", numeric=True)],
                    [["2024", formatter.amount(Decimal(45), "EUR")], ["2023", formatter.amount(Decimal(40), "EUR")]],
                ),
            ),
            "A button that shows its content in a window above the page. The window is closed with its "
            "button or with a click beside it.",
        ),
    )
