"""The chart of the fill price for an interest rate. It is made without figures; ``loan_cells.js`` hands it its own."""

from parse import Format
from render import ChartSeries, Markup, chart, element, paragraph

from . import labels


def curve(number_format: Format) -> Markup:
    return element(
        "div",
        chart(
            "line",
            categories=[],
            # filled by the script in this order
            series=[ChartSeries(labels.CURVE_SERIES, []), ChartSeries(labels.CURVE_ENTERED, [])],
            title=labels.CURVE_TITLE,
            x_label=labels.CURVE_X,
            y_label=labels.CURVE_Y,
            unit=labels.POINTS,
            number_format=number_format,
        ),
        paragraph(labels.CURVE_INTRODUCTION, muted=True),
        data_loan="curve",
    )
