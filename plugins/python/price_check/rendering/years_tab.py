"""Tab 2: how many prices every security has in every year, as one table with a column per year."""

from typing import Any

from render import Cell, Column, Formatter, Markup, element, markup, paragraph, table

from calculating import Coverage, Results

from . import labels
from .cells import average, count


def years_tab(results: Results, formatter: Formatter) -> Markup:
    years = results.years
    if not years:
        return paragraph(labels.NO_YEARS, muted=True)

    columns = [
        Column(labels.SECURITY),
        Column(labels.ALL_YEARS, numeric=True),
        Column(labels.AVERAGE_PER_YEAR, numeric=True),
    ]
    columns.extend(Column(str(year), numeric=True) for year in years)
    rows = [
        [coverage.security.name, count(coverage.prices, formatter), average(coverage.average_per_year, formatter)]
        + [_prices_of_year(coverage, year, formatter) for year in years]
        for coverage in results.securities
    ]

    return markup(
        *(paragraph(text, muted=True) for text in labels.YEARS_INTRODUCTION),
        table(columns, rows, sortable=True),
    )


def _prices_of_year(coverage: Coverage, year: int, formatter: Formatter) -> Any:
    """The number of prices. Without one: a zero that stands out if shares miss the prices, else nothing."""
    if year in coverage.years_without_prices:
        return Cell(element("span", 0, class_="pp-negative"), sort=0)
    return count(coverage.prices_per_year.get(year), formatter)
