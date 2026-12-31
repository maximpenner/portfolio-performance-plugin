"""The three charts. They are made without figures; ``figure_cells.js`` hands them theirs."""

from typing import Optional, Sequence

from parse import Format
from render import ChartSeries, Markup, chart, element, markup, paragraph

from . import labels
from .figure_cells import CHART_LEVERAGE, CHART_LIQUIDITY, CHART_PARTS


def parts_chart(number_format: Format) -> Markup:
    """What the value of the securities is made of, once for each of the two margins."""
    return _chart(
        CHART_PARTS,
        "bar",
        labels.PARTS_TITLE,
        labels.PARTS_INTRODUCTION,
        [labels.PARTS_LOAN, labels.PARTS_MARGIN, labels.PARTS_FREE],
        labels.PARTS_X,
        labels.PARTS_Y,
        number_format,
        categories=[labels.PARTS_KEEP, labels.PARTS_OPEN],
        stacked=True,
    )


def liquidity_charts(number_format: Format) -> Markup:
    """What a fall of prices does: to what is left, and to the leverage."""
    return markup(
        _chart(
            CHART_LIQUIDITY,
            "line",
            labels.LIQUIDITY_TITLE,
            labels.LIQUIDITY_INTRODUCTION,
            [labels.EXCESS_LIQUIDITY, labels.AVAILABLE_FUNDS],
            labels.FALL_X,
            labels.LIQUIDITY_Y,
            number_format,
        ),
        _chart(
            CHART_LEVERAGE,
            "line",
            labels.LEVERAGE_TITLE,
            labels.LEVERAGE_INTRODUCTION,
            [labels.LEVERAGE, labels.LEVERAGE_LIMIT],
            labels.FALL_X,
            labels.LEVERAGE,
            number_format,
        ),
    )


def _chart(
    name: str,
    kind: str,
    title: str,
    introduction: Sequence[str],
    series: Sequence[str],
    x_label: str,
    y_label: str,
    number_format: Format,
    categories: Optional[Sequence[str]] = None,
    stacked: bool = False,
) -> Markup:
    """
    :param name: tells ``figure_cells.js`` which figures belong here
    :param introduction: its paragraphs
    :param series: the names of the lines or parts, in the order in which the script fills them
    :param x_label: what stands along the lower axis, with its unit
    :param y_label: what the values are; an amount gets its currency from the script
    :param categories: what stands along the lower axis, if that does not follow what is entered
    """
    return element(
        "div",
        chart(
            kind,
            categories=categories or [],
            series=[ChartSeries(label, []) for label in series],
            title=title,
            x_label=x_label,
            y_label=y_label,
            number_format=number_format,
            stacked=stacked,
        ),
        *(paragraph(text, muted=True) for text in introduction),
        data_margin_chart=name,
    )
