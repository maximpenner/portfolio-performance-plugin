"""What follows from the entries: the tiles, and the tabs with the summary, the charts and the table of the years.

Every figure is an empty cell, every chart is made without figures and the
table without rows: ``cells.js`` fills them.
"""

from typing import Optional, Sequence, Tuple

from parse import Format
from render import (
    ChartSeries,
    Column,
    Markup,
    chart,
    element,
    heading,
    key_values,
    markup,
    paragraph,
    table,
    tabs,
    tiles,
)

from . import labels
from .cells import (
    CHART_CASH_FLOW,
    CHART_FLOWS,
    CHART_LOAN,
    CHART_VALUE,
    ROW_FIGURES,
    ROW_SUMS,
    TABLE_YEARS,
    YEAR_COLUMNS,
    cell,
)

# the element around the table of the years, which page.css lets scroll sideways
TABLE_CLASS = "property-table"

# the summary: each heading with its lines, a line being its name and the figure of planOf() in plan.js
_SUMMARY: Sequence[Tuple[str, Sequence[Tuple[str, str]]]] = (
    (
        labels.SUMMARY_PURCHASE,
        (
            (labels.PRICE, "price"),
            (labels.PURCHASE_COSTS, "purchaseCosts"),
            (labels.TOTAL_COST, "totalCost"),
            (labels.EQUITY, "equity"),
            (labels.EQUITY_SHARE, "equityShare"),
            (labels.LOAN, "loan"),
            (labels.LOAN_SHARE, "loanShare"),
        ),
    ),
    (
        labels.SUMMARY_LOAN,
        (
            (labels.PAYMENT_PER_MONTH, "paymentPerMonth"),
            (labels.PAYMENT_PER_YEAR, "paymentPerYear"),
            (labels.REMAINING_DEBT, "remainingDebt"),
            (labels.REMAINING_SHARE, "remainingShare"),
        ),
    ),
    (
        labels.SUMMARY_FIRST_YEAR,
        (
            (labels.RENT_OF_YEAR, "rent"),
            (labels.UPKEEP_OF_YEAR, "upkeep"),
            (labels.DEPRECIATION_OF_YEAR, "depreciation"),
            (labels.GROSS_YIELD, "grossYield"),
            (labels.NET_YIELD, "netYield"),
            (labels.PRICE_TO_RENT, "priceToRent"),
        ),
    ),
    (
        labels.SUMMARY_SALE,
        (
            (labels.SALE_PRICE, "salePrice"),
            (labels.VALUE_RISE, "valueRise"),
            (labels.REMAINING_DEBT, "remainingDebt"),
            (labels.SALE_TAX, "saleTax"),
            (labels.PAYOUT, "payout"),
        ),
    ),
    (
        labels.SUMMARY_RESULT,
        (
            (labels.PAYOUT, "payout"),
            (labels.CASH_FLOWS, "cashFlows"),
            (labels.EQUITY, "equity"),
            (labels.GAIN, "gain"),
            (labels.GAIN_PER_YEAR, "gainPerYear"),
            (labels.GAIN_PER_MONTH, "gainPerMonth"),
            (labels.RETURN, "returnOnEquity"),
        ),
    ),
)

# what stands in the heading of each column of the table, in the order of YEAR_COLUMNS
_YEAR_HEADINGS = (
    labels.COLUMN_YEAR,
    labels.COLUMN_VALUE,
    labels.COLUMN_DEBT,
    labels.RENT_SERIES,
    labels.UPKEEP_SERIES,
    labels.INTEREST,
    labels.REPAYMENT_SERIES,
    labels.COLUMN_TAXABLE,
    labels.TAX_SERIES,
    labels.CASH_FLOW,
)
# the columns without a sum: the year, and the two figures of the start of a year
_WITHOUT_SUM = ("year", "value", "debt")


def results(number_format: Format, currency: str) -> Markup:
    """
    :param currency: of every amount
    """
    return markup(
        tiles(
            [
                (labels.TILE_GAIN, cell(ROW_FIGURES, "gain")),
                (labels.TILE_RETURN, cell(ROW_FIGURES, "returnOnEquity")),
                (labels.TILE_CASH_FLOW, cell(ROW_FIGURES, "cashFlowPerMonth")),
                (labels.TILE_PAYMENT, cell(ROW_FIGURES, "paymentPerMonth")),
            ]
        ),
        tabs(
            [
                (labels.TAB_SUMMARY, _summary()),
                (
                    labels.TAB_VALUE,
                    _chart(
                        CHART_VALUE,
                        "line",
                        labels.VALUE_TITLE,
                        labels.VALUE_INTRODUCTION,
                        [labels.VALUE_SERIES, labels.DEBT_SERIES],
                        number_format,
                        currency,
                        x_label=labels.VALUE_X,
                    ),
                ),
                (
                    labels.TAB_LOAN,
                    _chart(
                        CHART_LOAN,
                        "bar",
                        labels.LOAN_TITLE,
                        labels.LOAN_INTRODUCTION,
                        [labels.INTEREST, labels.REPAYMENT_SERIES],
                        number_format,
                        currency,
                        stacked=True,
                    ),
                ),
                (
                    labels.TAB_FLOWS,
                    _chart(
                        CHART_FLOWS,
                        "line",
                        labels.FLOWS_TITLE,
                        labels.FLOWS_INTRODUCTION,
                        [labels.RENT_SERIES, labels.PAYMENT_SERIES, labels.UPKEEP_SERIES, labels.TAX_SERIES],
                        number_format,
                        currency,
                    ),
                ),
                (
                    labels.TAB_CASH_FLOW,
                    _chart(
                        CHART_CASH_FLOW,
                        "bar",
                        labels.CASH_FLOW_TITLE,
                        labels.CASH_FLOW_INTRODUCTION,
                        [labels.CASH_FLOW],
                        number_format,
                        currency,
                    ),
                ),
                (labels.TAB_YEARS, _years(currency)),
            ]
        ),
    )


def _summary() -> Markup:
    return markup(
        *(
            markup(heading(title, 2), key_values([(label, cell(ROW_FIGURES, figure)) for label, figure in lines]))
            for title, lines in _SUMMARY
        ),
        *(paragraph(text, muted=True) for text in labels.RESULT),
        paragraph(labels.YIELDS, muted=True),
    )


def _chart(
    name: str,
    kind: str,
    title: str,
    introduction: str,
    series: Sequence[str],
    number_format: Format,
    currency: str,
    x_label: Optional[str] = None,
    stacked: bool = False,
) -> Markup:
    """
    :param name: tells ``cells.js`` which figures of planOf() belong here
    :param series: the names of the lines or bars, in the order in which planOf() hands over their figures
    """
    return element(
        "div",
        chart(
            kind,
            categories=[],
            series=[ChartSeries(label, []) for label in series],
            title=title,
            x_label=x_label or labels.YEAR_AXIS,
            y_label=labels.AMOUNT,
            unit=currency,
            number_format=number_format,
            stacked=stacked,
        ),
        paragraph(introduction, muted=True),
        data_property_chart=name,
    )


def _years(currency: str) -> Markup:
    names = [column["name"] for column in YEAR_COLUMNS]
    footer = [labels.ALL_YEARS] + ["" if name in _WITHOUT_SUM else cell(ROW_SUMS, name) for name in names[1:]]

    return markup(
        paragraph(labels.YEARS_INTRODUCTION % currency, muted=True),
        element(
            "div",
            table(
                [Column(label, numeric=index > 0) for index, label in enumerate(_YEAR_HEADINGS)],
                [],
                footer=footer,
            ),
            class_=TABLE_CLASS,
            data_property_table=TABLE_YEARS,
        ),
    )
