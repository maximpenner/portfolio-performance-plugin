"""Tab 1: the figures at the top, and every security as a row of one table."""

from typing import Any, List

from render import Cell, Column, Formatter, Markup, element, markup, notice, paragraph, table, tiles

from calculating import Coverage, Missing, Results

from . import labels
from .cells import average, count, day

# the table of the overview is inside an element of this class, which page.css gives its looks
OVERVIEW_CLASS = "price-check-overview"

# what is missing stands near the front: the table can be wider than the page
_COLUMNS = (
    Column(labels.SECURITY),
    Column(labels.WHAT_IS_MISSING),
    Column(labels.SHARES, numeric=True),
    Column(labels.PRICES, numeric=True),
    Column(labels.AVERAGE_PER_YEAR, numeric=True),
    Column(labels.FIRST_PRICE),
    Column(labels.LAST_PRICE),
    Column(labels.DAYS_SINCE_LAST_PRICE, numeric=True),
    Column(labels.LARGEST_GAP, numeric=True),
    Column(labels.GAP_FROM),
    Column(labels.GAP_TO),
    Column(labels.LONG_GAPS, numeric=True),
)


def overview_tab(results: Results, formatter: Formatter) -> Markup:
    return markup(
        tiles(
            [
                (labels.SECURITIES, count(len(results.securities), formatter).content),
                (labels.PRICES, count(results.prices, formatter).content),
                (labels.WITH_MISSING_PRICES, _standing_out(results.with_missing_prices)),
            ]
        ),
        notice(labels.NOTHING_MISSING) if not results.with_missing_prices else "",
        *(paragraph(text, muted=True) for text in labels.OVERVIEW_INTRODUCTION),
        element(
            "div",
            table(_COLUMNS, [_row(coverage, formatter) for coverage in results.securities], sortable=True),
            class_=OVERVIEW_CLASS,
        ),
    )


def _standing_out(number: int) -> Any:
    """A count that stands out unless it is zero."""
    return element("span", number, class_="pp-negative") if number else number


def _row(coverage: Coverage, formatter: Formatter) -> List[Any]:
    gap = coverage.largest_gap

    return [
        coverage.security.name,
        what_is_missing(coverage, formatter),
        Cell(formatter.shares(coverage.shares), sort=coverage.shares) if coverage.shares else "",
        count(coverage.prices, formatter),
        average(coverage.average_per_year, formatter),
        day(coverage.first_price, formatter),
        day(coverage.last_price, formatter),
        count(coverage.days_since_last_price, formatter),
        count(gap.days if gap else None, formatter),
        day(gap.start if gap else None, formatter),
        day(gap.end if gap else None, formatter),
        count(coverage.long_gaps, formatter),
    ]


def what_is_missing(coverage: Coverage, formatter: Formatter) -> str:
    """One sentence for each place where prices are missing; empty if none are."""
    return " ".join(_sentence(missing, coverage, formatter) for missing in coverage.missing)


def _sentence(missing: Missing, coverage: Coverage, formatter: Formatter) -> str:
    if missing is Missing.ALL:
        return labels.NO_PRICES if coverage.held_from is None else labels.NO_PRICES_WITH_SHARES
    if missing is Missing.AT_THE_START:
        return labels.MISSING_AT_THE_START % (formatter.date(coverage.held_from), formatter.date(coverage.first_price))
    if missing is Missing.IN_BETWEEN:
        return labels.MISSING_IN_BETWEEN % coverage.long_gaps_with_shares

    last_price = formatter.date(coverage.last_price)
    if coverage.held_until is None:
        return labels.MISSING_AT_THE_END_HELD % last_price
    return labels.MISSING_AT_THE_END_SOLD % (formatter.date(coverage.held_until), last_price)
