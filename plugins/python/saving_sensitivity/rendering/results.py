"""What follows from the entries: the tiles, and the tabs with the summary, the table of the years and the charts.

Every figure is an empty cell, every chart is made without figures and the
table without rows: ``cells.js`` fills them.
"""

from typing import Any, Optional, Sequence, Tuple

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
    CHART_CREDITING,
    CHART_GROWTH,
    CHART_INCREASE,
    CHART_INITIAL,
    CHART_INTEREST,
    CHART_SAVING,
    CHART_TIMING,
    CHART_YEARS,
    ROW_FIGURES,
    ROW_SUMS,
    TABLE_YEARS,
    YEAR_COLUMNS,
    cell,
)

# the element around the table of the years, which page.css lets scroll sideways
TABLE_CLASS = "saving-table"

# the summary: each heading with its lines, a line being its name and the figure of planOf() in savings.js
_SUMMARY: Sequence[Tuple[str, Sequence[Tuple[str, str]]]] = (
    (
        labels.SUMMARY_PAID,
        (
            (labels.INITIAL, "initial"),
            (labels.PAYMENTS, "payments"),
            (labels.LAST_SAVING, "lastSaving"),
            (labels.ALL_SAVINGS, "savings"),
            (labels.PAID_IN, "paidIn"),
        ),
    ),
    (
        labels.SUMMARY_INTEREST,
        (
            (labels.INTEREST_PER_PERIOD, "interestPerPeriod"),
            (labels.EFFECTIVE_RATE, "effectiveRate"),
        ),
    ),
    (
        labels.SUMMARY_RESULT,
        (
            (labels.PAID_IN, "paidIn"),
            (labels.INTEREST_EARNED, "interest"),
            (labels.FINAL_SUM, "finalSum"),
            (labels.INTEREST_SHARE, "interestShare"),
        ),
    ),
)

# what stands in the heading of each column of the table, in the order of YEAR_COLUMNS
_YEAR_HEADINGS = (
    labels.COLUMN_YEAR,
    labels.SAVING,
    labels.COLUMN_SAVINGS,
    labels.COLUMN_INTEREST,
    labels.COLUMN_SUM,
)
# the columns with a sum
_WITH_SUM = ("savings", "interest")

# the intervals along the axis, in the order of savings.js
_INTERVALS = (labels.MONTHLY, labels.QUARTERLY, labels.YEARLY)


def results(number_format: Format, currency: str) -> Markup:
    """
    :param currency: of every amount
    """

    def drawn(name: str, kind: str, title: str, introduction: Optional[str], series: Sequence[str], **options: Any):
        """
        :param name: tells ``cells.js`` which figures of planOf() belong here
        :param series: the names of the lines or bars, in the order in which planOf() hands over their figures
        :param options: for ``chart``, where they differ from a chart without categories
        """
        options.setdefault("categories", ())
        return element(
            "div",
            chart(
                kind,
                series=[ChartSeries(label, []) for label in series],
                title=title,
                unit=currency,
                number_format=number_format,
                **options,
            ),
            paragraph(introduction, muted=True) if introduction else "",
            data_saving_chart=name,
        )

    def varied(name: str, title: str, introduction: str, x_label: str) -> Markup:
        """The final sum over the figures of one entry."""
        return drawn(
            name,
            "line",
            title,
            introduction,
            [labels.FINAL_SUM, labels.PAID_IN],
            x_label=x_label,
            y_label=labels.GROWTH_Y,
            start_at_zero=True,
        )

    def amount(label: str) -> str:
        return labels.WITH_CURRENCY % (label, currency)

    growth = drawn(
        CHART_GROWTH,
        "bar",
        labels.GROWTH_TITLE,
        None,
        [labels.INITIAL, labels.SAVINGS_SERIES, labels.COLUMN_INTEREST],
        x_label=labels.GROWTH_X,
        y_label=labels.GROWTH_Y,
        stacked=True,
    )
    timing = markup(
        drawn(
            CHART_TIMING,
            "bar",
            labels.TIMING_TITLE,
            labels.TIMING_INTRODUCTION,
            [labels.IN_ADVANCE, labels.IN_ARREARS],
            categories=_INTERVALS,
            y_label=labels.TIMING_Y,
        ),
        drawn(
            CHART_CREDITING,
            "bar",
            labels.CREDITING_TITLE,
            labels.CREDITING_INTRODUCTION,
            [labels.FINAL_SUM],
            categories=_INTERVALS,
            y_label=labels.TIMING_Y,
        ),
    )

    sensitivity = (
        (
            labels.TAB_SAVING,
            varied(CHART_SAVING, labels.SAVING_TITLE, labels.SAVING_INTRODUCTION, amount(labels.SAVING)),
        ),
        (
            labels.TAB_INTEREST,
            varied(CHART_INTEREST, labels.INTEREST_TITLE, labels.INTEREST_INTRODUCTION, labels.INTEREST),
        ),
        (
            labels.TAB_INITIAL,
            varied(CHART_INITIAL, labels.INITIAL_TITLE, labels.INITIAL_INTRODUCTION, amount(labels.INITIAL)),
        ),
        (
            labels.TAB_DURATION,
            varied(CHART_YEARS, labels.DURATION_TITLE, labels.DURATION_INTRODUCTION, labels.DURATION_X),
        ),
        (
            labels.TAB_INCREASE,
            varied(CHART_INCREASE, labels.INCREASE_TITLE, labels.INCREASE_INTRODUCTION, labels.INCREASE_X),
        ),
        (labels.TAB_TIMING, timing),
    )

    return markup(
        tiles(
            [
                (labels.FINAL_SUM, cell(ROW_FIGURES, "finalSum")),
                (labels.PAID_IN, cell(ROW_FIGURES, "paidIn")),
                (labels.INTEREST_EARNED, cell(ROW_FIGURES, "interest")),
                (labels.TILE_SHARE, cell(ROW_FIGURES, "interestShare")),
                (labels.EFFECTIVE_RATE, cell(ROW_FIGURES, "effectiveRate")),
            ]
        ),
        tabs(
            [
                (labels.TAB_SUMMARY, markup(growth, _summary())),
                (labels.TAB_YEARS, _years(currency)),
                *((label, content, labels.GROUP_SENSITIVITY) for label, content in sensitivity),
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
            data_saving_table=TABLE_YEARS,
        ),
    )
