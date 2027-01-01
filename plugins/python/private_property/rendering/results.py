"""What follows from the entries: the tiles, and the tabs with the summary, the charts and the table of the years.

Every figure is an empty cell, every chart is made without figures and the
table without rows: ``cells.js`` fills them.
"""

import re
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
    CHART_MONTH,
    CHART_PURCHASE,
    CHART_RATES,
    ROW_FIGURES,
    ROW_SUMS,
    TABLE_YEARS,
    YEAR_COLUMNS,
    cell,
)

# the element around the table of the years, which page.css lets scroll sideways
TABLE_CLASS = "property-table"

# the steps to the highest purchase price: the name of each, its rule in words and with the figures of the page,
# and the figure of budgetOf() that it gives
_STEPS: Sequence[Tuple[str, str, str, str]] = (
    (labels.STEP_PAYMENT, labels.STEP_PAYMENT_RULE, labels.STEP_PAYMENT_FIGURES, "payment"),
    (labels.STEP_LOAN, labels.STEP_LOAN_RULE, labels.STEP_LOAN_FIGURES, "loan"),
    (labels.STEP_PRICE, labels.STEP_PRICE_RULE, labels.STEP_PRICE_FIGURES, "price"),
)
# a figure that a text of labels.py names in braces
_FIGURE = re.compile(r"\{(\w+)\}")

# the summary: each heading with its lines, a line being its name and the figure of budgetOf() in budget.js
_SUMMARY: Sequence[Tuple[str, Sequence[Tuple[str, str]]]] = (
    (
        labels.SUMMARY_MONTH,
        (
            (labels.INCOME, "income"),
            (labels.LIVING, "living"),
            (labels.RUNNING, "running"),
            (labels.LEFT_FOR_LOAN, "payment"),
            (labels.SHARE_OF_INCOME, "paymentShare"),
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
            (labels.REMAINING_DEBT, "remainingDebt"),
            (labels.REMAINING_SHARE, "remainingShare"),
            (labels.INTEREST_WHILE_FIXED, "interestWhileFixed"),
            (labels.PAID_BACK_AFTER, "paidBackAfter"),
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
                (labels.TILE_PAID_BACK, cell(ROW_FIGURES, "paidBackAfter")),
            ]
        ),
        tabs(
            [
                (labels.TAB_SUMMARY, _summary()),
                (
                    labels.TAB_MONTH,
                    _chart(
                        CHART_MONTH,
                        "doughnut",
                        labels.MONTH_TITLE,
                        labels.MONTH_INTRODUCTION,
                        [labels.MONTH_SERIES],
                        number_format,
                        currency,
                        categories=[labels.LIVING, labels.RUNNING, labels.INTEREST, labels.REPAYMENT_SERIES],
                    ),
                ),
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
                (
                    labels.TAB_RATES,
                    _chart(
                        CHART_RATES,
                        "line",
                        labels.RATES_TITLE,
                        labels.RATES_INTRODUCTION,
                        [labels.RATES_SERIES, labels.RATES_ENTERED],
                        number_format,
                        currency,
                        x_label=labels.RATES_X,
                        y_label=labels.RATES_Y,
                    ),
                ),
                (labels.TAB_YEARS, _years(currency)),
            ]
        ),
    )


def _summary() -> Markup:
    return markup(
        _rule(),
        *(
            markup(heading(title, 2), key_values([(label, cell(ROW_FIGURES, figure)) for label, figure in lines]))
            for title, lines in _SUMMARY
        ),
    )


def _rule() -> Markup:
    """How the highest purchase price follows from the entries, step by step and with their figures."""
    return markup(
        heading(labels.RULE_TITLE, 2),
        paragraph(labels.RULE_INTRODUCTION),
        *(
            paragraph(
                element("strong", name),
                element("br"),
                rule,
                element("br"),
                _with_figures(figures),
                labels.IS,
                element("strong", cell(ROW_FIGURES, result)),
            )
            for name, rule, figures, result in _STEPS
        ),
        paragraph(_with_figures(labels.RULE_CHECKS), muted=True),
    )


def _with_figures(text: str) -> Markup:
    """A text with a cell in the place of every figure that it names in braces."""
    parts = _FIGURE.split(text)
    return markup(*(cell(ROW_FIGURES, part) if index % 2 else part for index, part in enumerate(parts)))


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
    :param series: the names of the lines, bars or the ring, in the order in which budgetOf() hands over their figures
    :param categories: what stands along the axis or names the parts of the ring, if that does not follow the entries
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
