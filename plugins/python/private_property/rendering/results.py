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
    CHART_LOAN,
    CHART_PAYMENTS,
    CHART_PURCHASE,
    ROW_FIGURES,
    ROW_SUMS,
    TABLE_YEARS,
    YEAR_COLUMNS,
    cell,
)

# the element around the table of the years, which page.css lets scroll sideways
TABLE_CLASS = "property-table"

# the summary: each heading with its lines, a line being its name and the figure of budgetOf() in budget.js
_SUMMARY: Sequence[Tuple[str, Sequence[Tuple[str, str]]]] = (
    (
        # the lowest of the three is the highest purchase price
        labels.SUMMARY_RULES,
        (
            (labels.RULE_BUDGET, "budgetPrice"),
            (labels.RULE_INCOME, "incomePrice"),
            (labels.RULE_EQUITY, "equityPrice"),
        ),
    ),
    (
        labels.SUMMARY_MONTH,
        (
            (labels.INCOME, "income"),
            (labels.LIVING, "living"),
            (labels.RUNNING, "running"),
            (labels.LEFT, "left"),
            (labels.PAYMENT, "payment"),
            (labels.SHARE_OF_INCOME, "paymentShare"),
            (labels.NOT_SPENT, "notSpent"),
        ),
    ),
    (
        labels.SUMMARY_PURCHASE,
        (
            (labels.LOAN, "loan"),
            (labels.EQUITY, "equity"),
            (labels.BUDGET, "budget"),
            (labels.PURCHASE_COSTS, "purchaseCosts"),
            (labels.PRICE, "price"),
            (labels.EQUITY_SHARE, "equityShare"),
            (labels.LOAN_SHARE, "loanShare"),
        ),
    ),
    (
        labels.SUMMARY_COSTS,
        (
            (labels.TRANSFER_TAX_AMOUNT, "transferTax"),
            (labels.NOTARY_AMOUNT, "notary"),
            (labels.AGENT_AMOUNT, "agent"),
            (labels.ALL_COSTS, "purchaseCosts"),
        ),
    ),
    (
        labels.SUMMARY_LOAN,
        (
            (labels.FIRST_INTEREST, "firstInterest"),
            (labels.FIRST_REPAYMENT, "firstRepayment"),
            (labels.REPAYMENT_RATE, "repaymentRate"),
            (labels.REMAINING_DEBT, "remainingDebt"),
            (labels.REMAINING_SHARE, "remainingShare"),
            (labels.INTEREST_WHILE_FIXED, "interestWhileFixed"),
            (labels.INTEREST_OF_ALL_YEARS, "interestOfAllYears"),
        ),
    ),
)

# what stands in the heading of each column of the table, in the order of YEAR_COLUMNS
_YEAR_HEADINGS = (
    labels.COLUMN_YEAR,
    labels.COLUMN_RATE,
    labels.COLUMN_DEBT,
    labels.INTEREST,
    labels.REPAYMENT_SERIES,
    labels.COLUMN_REMAINING,
)
# the columns with a sum
_WITH_SUM = ("interest", "repayment")


def results(number_format: Format, currency: str) -> Markup:
    """
    :param currency: of every amount
    """
    return markup(
        tiles(
            [
                (labels.TILE_PRICE, cell(ROW_FIGURES, "price")),
                (labels.TILE_LOAN, cell(ROW_FIGURES, "loan")),
                (labels.TILE_PAYMENT, cell(ROW_FIGURES, "payment")),
                (labels.TILE_SHARE, cell(ROW_FIGURES, "paymentShare")),
                (labels.TILE_DEBT_FREE, cell(ROW_FIGURES, "debtFree")),
            ]
        ),
        tabs(
            [
                (labels.TAB_SUMMARY, _summary()),
                (
                    labels.TAB_PURCHASE,
                    _chart(
                        CHART_PURCHASE,
                        "bar",
                        labels.PURCHASE_TITLE,
                        labels.PURCHASE_INTRODUCTION,
                        [
                            labels.EQUITY,
                            labels.LOAN,
                            labels.PURCHASE_PRICE,
                            labels.TRANSFER_TAX_AMOUNT,
                            labels.NOTARY_AMOUNT,
                            labels.AGENT_AMOUNT,
                        ],
                        number_format,
                        currency,
                        categories=[labels.MONEY_FROM, labels.MONEY_FOR],
                        y_label=labels.AMOUNT,
                        stacked=True,
                    ),
                ),
                (
                    labels.TAB_PAYMENTS,
                    _chart(
                        CHART_PAYMENTS,
                        "bar",
                        labels.PAYMENTS_TITLE,
                        labels.PAYMENTS_INTRODUCTION,
                        [labels.REPAYMENT_SERIES, labels.INTEREST],
                        number_format,
                        currency,
                        x_label=labels.PAYMENTS_X,
                        y_label=labels.PAYMENTS_Y,
                        stacked=True,
                    ),
                ),
                (
                    labels.TAB_LOAN,
                    _chart(
                        CHART_LOAN,
                        "line",
                        labels.LOAN_TITLE,
                        labels.LOAN_INTRODUCTION,
                        [labels.DEBT_SERIES, labels.INTEREST_SO_FAR],
                        number_format,
                        currency,
                        x_label=labels.LOAN_X,
                        y_label=labels.AMOUNT,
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
        )
    )


def _chart(
    name: str,
    kind: str,
    title: str,
    introduction: str,
    series: Sequence[str],
    number_format: Format,
    currency: str,
    categories: Sequence[str] = (),
    x_label: Optional[str] = None,
    y_label: Optional[str] = None,
    stacked: bool = False,
) -> Markup:
    """
    :param name: tells ``cells.js`` which figures of budgetOf() belong here
    :param series: the names of the lines or bars, in the order in which budgetOf() hands over their figures
    :param categories: what stands along the axis, if that does not follow the entries
    """
    return element(
        "div",
        chart(
            kind,
            categories=categories,
            series=[ChartSeries(label, []) for label in series],
            title=title,
            x_label=x_label,
            y_label=y_label,
            unit=currency,
            number_format=number_format,
            stacked=stacked,
        ),
        paragraph(introduction, muted=True),
        data_property_chart=name,
    )


def _years(currency: str) -> Markup:
    names = [column["name"] for column in YEAR_COLUMNS]
    footer = [labels.ALL_YEARS] + [cell(ROW_SUMS, name) if name in _WITH_SUM else "" for name in names[1:]]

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
