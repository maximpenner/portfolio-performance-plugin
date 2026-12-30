"""Tab "Table"."""

from decimal import Decimal

from render import Cell, Column, Formatter, Markup, table

from .example import example, tab

_ROWS = (
    ("2024", "Sample Inc.", Decimal("49.75")),
    ("2023", "Example AG", Decimal("100.25")),
    ("2022", "Demo SE", Decimal("1075.50")),
)


def table_tab(formatter: Formatter) -> Markup:
    columns = [Column("Year"), Column("Security"), Column("Amount", numeric=True)]
    rows = [[year, name, formatter.amount(amount, "EUR")] for year, name, amount in _ROWS]
    total = formatter.amount(sum((amount for _, _, amount in _ROWS), Decimal(0)), "EUR")
    sorted_rows = [[year, name, Cell(formatter.amount(amount, "EUR"), sort=amount)] for year, name, amount in _ROWS]

    return tab(
        example("Table", table(columns, rows), "Columns of numbers are right-aligned, with digits of equal width."),
        example("Table with a total", table(columns, rows, footer=["Total", "", total])),
        example(
            "Table that can be sorted",
            table(columns, sorted_rows, sortable=True),
            "A click on a heading sorts the rows by that column: upwards, with the next click downwards, and the "
            "third click puts them back. The amounts carry their number, as their text does not sort by size.",
        ),
    )
